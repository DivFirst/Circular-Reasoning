"""For every core rule that search lost, show how far down it came. Diagnosis only, after the
official score. Usage: python eval/trace_misses.py
"""
import json
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent.parent / p) for p in ("scripts", "eval")]
from run_eval import OUT, load_cases
from search import Search, embed


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    hits = json.loads((OUT / "search.json").read_text(encoding="utf-8"))["cases"]
    s = Search()
    pool = s.current
    at = {c["id"]: i for i, c in enumerate(pool.chunks)}
    print(f"{len(pool.chunks)} current paragraphs. Best place of any accepted paragraph for each lost rule.")
    print("case | rule | keyword | vector | reranker if given every paragraph | places that fitted | split found it")
    for c in load_cases(False):
        given = {m: {r["id"] for r in hits[c["id"]][m]["results"]} for m in ("rerank", "split")}
        lost = [r for r in c["core"] if not given["rerank"] & set(r["any_of"])]
        if not lost:
            continue
        q = c["request"]
        kw = pool.keyword(q, len(pool.chunks))
        vec = pool.vector(embed(["search_query: " + q])[0], len(pool.chunks))
        scores = s.reranker.predict([(q, t) for t in pool.texts], batch_size=16, show_progress_bar=False)
        rr = sorted(range(len(scores)), key=lambda i: -scores[i])
        for r in lost:
            ids = [at[i] for i in r["any_of"] if i in at]
            place = lambda order: min((order.index(i) + 1 for i in ids if i in order), default="none")
            print(f"{c['id']} | {r['any_of'][0]} | {place(kw)} | {place(vec)} | {place(rr)} | {len(given['rerank'])} | "
                  f"{'yes' if given['split'] & set(r['any_of']) else 'no'}", flush=True)


if __name__ == "__main__":
    main()
