"""Compare search modes on invented requests. A development check, NOT an eval result.

The same author wrote the requests and picked the expected rules, so these numbers only
show whether search works and which mode is weaker. Do not quote them as accuracy.
A rule counts as found if any one of the paragraphs listed for it is returned.

Usage: python eval/dev_search.py [--modes rerank split] [--misses]
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from search import MODES, NOT_COVERED_BELOW, Search

# Nothing in the corpus answers these, so search should say "not covered".
OFF_TOPIC = [
    "Add dark mode and larger fonts to the app settings page.",
    "Let customers in Dubai trade US stocks under DFSA rules.",
    "Let customers book airport lounge access and concierge services.",
    "Let customers split a restaurant bill with friends.",
    "Let resident customers apply for a home loan top-up in the app.",
    "Show customers the carbon footprint of their card spending.",
    "Let customers buy travel insurance when they book a flight.",
    "Let customers trade bitcoin from the app.",
    "Translate the app into Arabic and French.",
    "Let customers file their income tax return from the app.",
]


def scenarios():
    """Yield (title, request, [paragraph IDs for each rule]) from docs/SCENARIOS.md."""
    text = (ROOT / "docs" / "SCENARIOS.md").read_text(encoding="utf-8").split("\n## Why these")[0]
    for part in re.split(r"\n(?=## \d+\. )", text)[1:]:
        query = re.search(r'\*\*The PM writes:\*\* "(.+?)"\n', part, re.S).group(1)
        rows = [re.findall(r"`([^`]+)`", row) for row in re.findall(r"^\|.*\|$", part, re.M)]
        yield part.split("\n")[0][3:], query, [r for r in rows if r]


def holdout():
    for x in json.loads((ROOT / "eval" / "dev_holdout.json").read_text(encoding="utf-8")):
        yield x["query"], x["query"], x["rules"]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--modes", nargs="+", choices=MODES, default=["keyword", "vector", "hybrid", "rerank"])
    ap.add_argument("--misses", action="store_true")
    a = ap.parse_args()
    s = Search()
    known = {c["id"] for c in s.current.chunks}
    s.reranker                                # load before timing
    for name, cases in (("scenarios", list(scenarios())), ("holdout", list(holdout()))):
        bad = [i for _, _, rules in cases for r in rules for i in r if i not in known]
        if bad:
            raise SystemExit(f"unknown paragraph IDs: {bad}")
        total, sums, missed = sum(len(r) for _, _, r in cases), dict.fromkeys(a.modes, 0), []
        print(f"\n{name}: rules found".ljust(45) + "".join(f"{m:>9}" for m in a.modes) + "   best    tok   sec")
        for title, query, rules in cases:
            row = title[:42].ljust(44)
            for m in a.modes:
                r = s.run(query, m, log=False)
                got = {x["id"] for x in r["results"]}
                hit = [any(i in got for i in rule) for rule in rules]
                sums[m] += sum(hit)
                row += f"{sum(hit):>6}/{len(rules)}"
            missed += [(title[:12], rule) for rule, h in zip(rules, hit) if not h]
            best = r["best_score"]
            print(row + (f"{best:8.4f}" if best is not None else " " * 8) + f"{r['tokens']:6} {r['seconds']:5}")
        print("total".ljust(44) + "".join(f"{sums[m]:>6}/{total}" for m in a.modes))
        if a.misses:
            print("missed by", a.modes[-1], missed)
    if "rerank" in a.modes:
        print(f"\noff topic, should score under {NOT_COVERED_BELOW}")
        for q in OFF_TOPIC:
            r = s.run(q, log=False)
            print(f"  {r['best_score']:.4f} {'WRONG: shown as covered' if r['covered'] else 'ok':24} {q}")


if __name__ == "__main__":
    main()
