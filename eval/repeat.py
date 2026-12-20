"""Does the second version give the same result in another session? Repeats search and screening on both locked sets.
Code picks the listed rules from the screening grades, so the written explanations are not needed.
The official score does not change. Nothing was tuned on this.

Usage: python eval/repeat.py run | show
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "eval")]
from run_eval import OUT, folder, load_cases, rows

FILE = OUT / "repeat.json"


def run():
    import preread as P
    from search import Search
    s, out = Search(), {}
    for name in ("golden", "fresh"):
        for c in load_cases(name=name):
            h = s.run(c["request"], "split", top_k=P.SCREEN_K, budget=P.SCREEN_BUDGET, log=False)
            g = P.screen(c["request"], h["results"])
            covered = h["covered"] and g.count("direct") >= P.MIN_DIRECT
            out[c["id"]] = {"searched": [x["id"] for x in h["results"]], "grades": g, "covered": bool(covered),
                            "listed": [x["id"] for x in P.arrange(h["results"], g, most=P.MAX_LISTED)] if covered else []}
            print(c["id"], out[c["id"]]["covered"], len(out[c["id"]]["listed"]), flush=True)
    FILE.write_text(json.dumps(out), encoding="utf-8", newline="\n")


def show():
    new = json.loads(FILE.read_text(encoding="utf-8"))
    for name in ("golden", "fresh"):
        cases = {c["id"]: c for c in load_cases(name=name)}
        old = {r["case"]: r for r in rows(folder(name, "after") / "answers.jsonl") if r["pass"] == "main" and r["model"] == "14b"}
        ids = {i: [p["id"] for p in r["answer"]["provisions"]] if r["answer"] else [] for i, r in old.items()}
        core = lambda got: sum(bool(set(x["any_of"]) & set(got[i])) for i, c in cases.items() for x in c["core"])
        again = {i: new[i]["listed"] for i in cases}
        both = [len(set(ids[i]) & set(again[i])) / len(set(ids[i]) | set(again[i])) for i in cases if ids[i] or again[i]]
        print(f"\n{name}: {len(cases)} cases")
        print("  core rules listed, official and repeat:", core(ids), core(again), "of", sum(len(c["core"]) for c in cases.values()))
        print("  same paragraphs searched:", sum(set(old[i]["searched"]) == set(new[i]["searched"]) for i in cases))
        print("  same rules listed:", sum(set(ids[i]) == set(again[i]) for i in cases), f"average overlap {100 * sum(both) / len(both):.0f}%")
        for label, want in (("uncovered", True), ("covered", False)):
            pick = [i for i, c in cases.items() if (c["coverage"] == "none") == want]
            print(f"  {label} refused, official {[i for i in pick if old[i]['covered'] is False]} repeat {[i for i in pick if not new[i]['covered']]}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    run() if sys.argv[1] == "run" else show()
