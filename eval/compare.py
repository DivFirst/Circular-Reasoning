"""Compare the first and second versions of the tool (14B only) on both test sets.
Never calls a model. Written before either "after" run.

Usage: python eval/compare.py [--show]
"""
import argparse
import json
import statistics as st
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent.parent / p) for p in ("scripts", "eval")]
from report import margin, table
from run_eval import folder, load_cases, rows


def facts(row, case, before_hits=None):
    """What a PM sees, reduced to numbers. The cleaned answer is used, for both versions."""
    a = row["answer"]
    ids = [p["id"] for p in a["provisions"]] if a else []
    core = [set(r["any_of"]) for r in case["core"]]
    looked = row.get("searched") or row["sources"]
    seconds = row.get("total_seconds") if before_hits is None else before_hits["seconds"] + sum(t["seconds"] for t in row["tries"])
    known = set().union(*core) | set(case["related"])
    return {"core": len(core), "looked": sum(bool(c & set(looked)) for c in core), "listed": sum(bool(c & set(ids)) for c in core),
            "rules": len(ids), "known": len(set(ids) & known), "refused": row["covered"] is False, "failed": row["failed"],
            "quotes": sum(bool(p["quote"]) for p in a["provisions"]) if a else 0, "seconds": seconds}


def load(name, version):
    cases = {c["id"]: c for c in load_cases(name=name)}
    got = {r["case"]: r for r in rows(folder(name, version) / "answers.jsonl") if r["pass"] == "main" and r["model"] == "14b"}
    if set(got) != set(cases):
        raise SystemExit(f"{name} {version}: {len(got)} of {len(cases)} answers")
    hits = json.loads((folder(name) / "search.json").read_text(encoding="utf-8"))["cases"]
    return cases, got, hits, {i: facts(got[i], c, hits[i]["rerank"] if version == "before" else None) for i, c in cases.items()}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--show", action="store_true", help="list every case")
    a = ap.parse_args()
    D = {(n, v): load(n, v) for n in ("golden", "fresh") for v in ("before", "after")}
    cols = list(D)
    total = lambda k, f, only=lambda c: True: sum(x[f] for i, x in D[k][3].items() if only(D[k][0][i]))
    count = lambda k, only: sum(bool(only(c)) for c in D[k][0].values())
    none, real = (lambda c: c["coverage"] == "none"), (lambda c: c["coverage"] != "none")

    def plain(k):
        """No language model: the top results of the first version's search, the same number per case."""
        cases, _, hits, f = D[k]
        return sum(bool(set(r["any_of"]) & {x["id"] for x in hits[i]["rerank"]["results"][:f[i]["rules"]]})
                   for i, c in cases.items() for r in c["core"])
    table("First and second version, 14B", ["", "32 cases, before", "32 cases, after", "12 new, before", "12 new, after"], [
        ["Core rules among the paragraphs searched", *[margin(total(k, "looked"), total(k, "core")) for k in cols]],
        ["**Core rules listed**", *[margin(total(k, "listed"), total(k, "core")) for k in cols]],
        ["Same number of top search results, no language model", *[margin(plain(k), total(k, "core")) for k in cols]],
        ["Rules listed per covered feature", *[f"{total(k, 'rules', real) / count(k, real):.1f}" for k in cols]],
        ["Listed rules that are in the answer key", *[margin(total(k, "known"), total(k, "rules")) for k in cols]],
        ["Quotes found in the cited paragraph", *[margin(total(k, "quotes"), total(k, "rules")) for k in cols]],
        ["**Uncovered features refused**", *[f"{total(k, 'refused', none)} of {count(k, none)}" for k in cols]],
        ["Covered features wrongly refused", *[f"{total(k, 'refused', real)} of {count(k, real)}" for k in cols]],
        ["Broken answers", *[total(k, "failed") for k in cols]],
        ["Median seconds, slowest", *["{:.0f}, {:.0f}".format(st.median(v), max(v)) for v in ([x["seconds"] for x in D[k][3].values()] for k in cols)]]])
    for name in ("golden", "fresh"):
        b, f = D[name, "before"][3], D[name, "after"][3]
        up = [i for i in b if f[i]["listed"] > b[i]["listed"]]
        down = [i for i in b if f[i]["listed"] < b[i]["listed"]]
        print(f"\n{name}: more core rules in {len(up)} cases {up}, fewer in {len(down)} {down}")
        if a.show:
            for i in b:
                print(i, "before", b[i], "\n    after", f[i])
    print("\nEvery sentence the first version's filter would have let through and a person should read: see the saved answers.")


if __name__ == "__main__":
    main()
