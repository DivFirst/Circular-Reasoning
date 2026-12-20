"""Tune the fixes on the old tuning requests only. Never touches the two test sets.

Usage: python eval/dev_fixes.py screen | answer old | answer drop | answer keep | final
"""
import json
import sys
import time
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent.parent / p) for p in ("scripts", "eval")]
import preread as P
from dev_search import OFF_TOPIC, holdout, scenarios
from search import ROOT, Search

OUT = ROOT / "runs" / "dev_screen.json"


def items():
    return ([("scenario", q, r) for _, q, r in scenarios()] + [("holdout", q, r) for _, q, r in holdout()]
            + [("off topic", q, []) for q in OFF_TOPIC])


def free(s):
    import gc
    import torch
    s._reranker = None
    gc.collect(), torch.cuda.empty_cache()


def grade():
    s, rows = Search(), []
    work = [(kind, q, rules, s.run(q, "split", top_k=40, budget=11000, log=False)) for kind, q, rules in items()]
    free(s)
    for kind, q, rules, h in work:
        t = time.time()
        rows.append({"kind": kind, "query": q, "rules": [list(r) for r in rules], "sources": h["results"],
                     "superseded": h["superseded"], "tokens": h["tokens"],
                     "grades": P.screen(q, h["results"]), "seconds": time.time() - t})
    OUT.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")


def show():
    rows = json.loads(OUT.read_text(encoding="utf-8"))
    for n in (20, 30, 40):
        for kind in ("scenario", "holdout", "off topic"):
            x = [r for r in rows if r["kind"] == kind]
            has = lambda r, ok: sum(any(s["id"] in rule and g in ok for s, g in list(zip(r["sources"], r["grades"]))[:n]) for rule in r["rules"])
            kept = [sum(g != "no" for g in r["grades"][:n]) for r in x]
            direct = [r["grades"][:n].count("direct") for r in x]
            print(f"first {n} {kind}: rules {sum(len(r['rules']) for r in x)}, offered {sum(has(r, P.GRADES) for r in x)}, "
                  f"kept {sum(has(r, P.GRADES[:2]) for r in x)}, direct {sum(has(r, P.GRADES[:1]) for r in x)} | "
                  f"kept per request {sorted(kept)}, direct {sorted(direct)}")
    print("seconds per request", round(sum(r["seconds"] for r in rows) / len(rows), 1), "sources", [len(r["sources"]) for r in rows])


def answer(way):
    """Full answers on the 22 real tuning requests, from one way of choosing the sources."""
    rows = [r for r in json.loads(OUT.read_text(encoding="utf-8")) if r["kind"] != "off topic"]
    if way == "old":
        s = Search()
        for r in rows:
            r["use"] = s.run(r["query"], "rerank", log=False)["results"]
        free(s)
    else:
        for r in rows:
            r["use"] = P.arrange(r["sources"], r["grades"], way == "keep")
    done = []
    for r in rows:
        raw, tries = P.ask(P.MODELS["14b"], P.prompt_for(r["query"], r["use"]), len(r["use"]))
        have = {r["use"][int(p["source"][1:]) - 1]["id"] for p in raw["provisions"]} if raw else set()
        known = {i for x in r["rules"] for i in x}
        offered = {s["id"] for s in r["use"]}
        done.append([r["kind"], r["query"], len(r["rules"]), sum(bool(set(x) & offered) for x in r["rules"]),
                     sum(bool(set(x) & have) for x in r["rules"]), len(have), len(have & known), tries[-1]["prompt_tokens"],
                     sum(t["seconds"] for t in tries), raw])
    (ROOT / "runs" / f"dev_answer_{way}.json").write_text(json.dumps(done, ensure_ascii=False), encoding="utf-8")
    for kind in ("scenario", "holdout"):
        x = [d for d in done if d[0] == kind]
        t = lambda n: sum(d[n] for d in x)
        print(f"{way} {kind}: rules {t(2)}, in the list {t(3)}, listed {t(4)}, rules per answer {t(5) / len(x):.1f}, "
              f"expected among them {t(6)}, most tokens {max(d[7] for d in x)}, seconds {t(8) / len(x):.0f}", flush=True)


def final():
    """The finished second version, end to end, on every tuning request."""
    s, done = Search(), []
    for kind, q, rules in items():
        r = P.preread(s, q, log=False)
        ids = [p["id"] for p in r["answer"]["provisions"]] if r["answer"] else []
        done.append([kind, q, len(rules), sum(bool(set(x) & set(ids)) for x in rules), len(ids), r["covered"],
                     r["failed"], r["checks"] and r["checks"]["bad_quotes"], r["total_seconds"], r])
        print(*done[-1][:9], sep=" | ", flush=True)
    (ROOT / "runs" / "dev_final.json").write_text(json.dumps(done, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1] == "final":
        final()
    elif sys.argv[1] == "answer":
        answer(sys.argv[2])
    else:
        grade()
        show()
