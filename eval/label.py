"""Label 30 reasons by hand, to check the judge. Saves after each answer, so you can stop any time.

You see a rule and the reason a model gave. Decide: does the paragraph say what the reason claims?
The model's name and the judge's answer stay hidden until you finish.

Usage: python eval/label.py
"""
import json
import random
import re
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "eval")]
from judge import provisions
from run_eval import OUT, load_cases, rows

LABELS, PER_MODEL = OUT / "labels.json", 10


def sample():
    rnd, items = random.Random(11), []
    done = sum(r["pass"] == "main" for r in rows(OUT / "answers.jsonl"))
    if done != 3 * len(load_cases(False)):       # a half-finished run would give a different sample
        raise SystemExit(f"The main run is not finished yet ({done} answers so far). Try again later.")
    for m in ("3b", "8b", "14b"):
        pool = [(f"support|{m}|{r['case']}|{n}", src, why) for r in rows(OUT / "answers.jsonl")
                if r["pass"] == "main" and r["model"] == m for n, src, why in provisions(r)]
        items += rnd.sample(pool, PER_MODEL)
    rnd.shuffle(items)
    return items


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    chunks = {c["id"]: c for c in map(json.loads, (ROOT / "corpus" / "chunks.jsonl").read_text(encoding="utf-8").splitlines())}
    labels = json.loads(LABELS.read_text(encoding="utf-8")) if LABELS.exists() else {}
    items = sample()
    wrap = lambda s: "\n".join(textwrap.fill(x, 100) for x in s.split("\n"))
    print("\nDoes the RULE say what the REASON claims it says?\n"
          "  y = yes, all of it    p = partly, a detail is missing, added or overstated    n = no\n"
          "  q = stop, your answers are saved\n"
          "Ignore whether the rule matters to the feature. Judge only from the text shown.")
    for n, (key, src, why) in enumerate(items, 1):
        if key in labels:
            continue
        c = chunks[src]
        print("\n" + "=" * 100 + f"\n{n} of {len(items)}   {c['citation']}\n\nRULE\n" + wrap("\n".join([*c["lead_in"], c["text"]])))
        print("\nREASON\n" + wrap(re.sub(r"\s+", " ", why)))
        while True:
            try:
                x = input("\ny / p / n / q: ").strip().lower()
            except EOFError:
                x = "q"
            if x in ("y", "p", "n", "q"):
                break
        if x == "q":
            break
        labels[key] = {"y": "yes", "p": "partly", "n": "no"}[x]
        LABELS.write_text(json.dumps(labels, indent=1), encoding="utf-8")
    left = len(items) - len(labels)
    print(f"\n{len(labels)} of {len(items)} labelled." + (" Run this again to continue." if left else " Finished, thank you."))


if __name__ == "__main__":
    main()
