"""Small tests that prove or disprove the suspected cause of each failure. Run after the
official score. Results are for diagnosis and never change a score.

Usage: python eval/teardown_tests.py supply | supply-first | short | control | gap | context
"""
import json
import sys
import urllib.request
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent.parent / p) for p in ("scripts", "eval")]
import preread as P
from run_eval import OUT, load_cases
from search import OLLAMA, ROOT, Search, ollama


def listed(raw, sources):
    return {sources[int(p["source"][1:]) - 1]["id"] for p in raw["provisions"]} if raw else set()


def save(name, rows):
    path = OUT / "teardown.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    data[name] = rows
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")


def setup():
    s = Search()
    by = {c["id"]: c for c in s.current.chunks}
    hits = json.loads((OUT / "search.json").read_text(encoding="utf-8"))["cases"]
    return s, by, hits, load_cases(False)


def supply(first=False):
    """Hand the 14B the rules search lost, in place of the lowest ranked paragraphs. Does it list them?
    They go last, or first with supply-first, to see if position is the reason."""
    s, by, hits, cases = setup()
    rows = []
    for c in cases:
        got = hits[c["id"]]["rerank"]["results"]
        lost = [r for r in c["core"] if not {x["id"] for x in got} & set(r["any_of"])]
        if not lost:
            continue
        extra = [s.describe(by[r["any_of"][0]], None) for r in lost]
        size = lambda xs: sum(len(x["text"]) for x in xs)
        keep, room = list(got), size(got)
        while len(keep) > 5 and size(keep) + size(extra) > room:
            keep.pop()
        sources = extra + keep if first else keep + extra
        raw, tries = P.ask(P.MODELS["14b"], P.prompt_for(c["request"], sources), len(sources))
        have = listed(raw, sources)
        for r in lost:
            rows.append([c["id"], r["any_of"][0], r["any_of"][0] in have])
            print(*rows[-1], f"{len(sources)} sources", tries[-1]["prompt_tokens"], flush=True)
    save("supply first" if first else "supply last", rows)
    print(sum(r[2] for r in rows), "of", len(rows), "listed once supplied")


def control():
    """The check on supply-first and short: unrelated paragraphs in the same places. A model that
    reads would leave these out."""
    import random
    s, by, hits, cases = setup()
    rnd, rows = random.Random(5), []
    for c in cases:
        got = hits[c["id"]]["rerank"]["results"]
        lost = [r for r in c["core"] if not {x["id"] for x in got} & set(r["any_of"])]
        known = {x["id"] for x in got} | set(c["related"]) | {i for r in c["core"] for i in r["any_of"]}
        odd = [s.describe(by[i], None) for i in rnd.sample(sorted(set(by) - known), max(1, len(lost)))]
        tests = [("3b", "in five", got[:2] + odd[:1] + got[2:4]), ("8b", "in five", got[:2] + odd[:1] + got[2:4])]
        if lost:
            size = lambda xs: sum(len(x["text"]) for x in xs)
            keep, room = list(got), size(got)
            while len(keep) > 5 and size(keep) + size(odd) > room:
                keep.pop()
            tests.append(("14b", "first", odd + keep))
        for m, where, sources in tests:
            rows.append((m, where, c, odd if where == "first" else odd[:1], sources))
    out = []
    for m, where, c, odd, sources in sorted(rows, key=lambda x: x[0]):
        raw, _ = P.ask(P.MODELS[m], P.prompt_for(c["request"], sources), len(sources))
        have = listed(raw, sources)
        out += [[m, where, c["id"], x["id"], x["id"] in have] for x in odd]
    save("control", out)
    for m, where in (("3b", "in five"), ("8b", "in five"), ("14b", "first")):
        x = [r for r in out if r[0] == m]
        print(m, where, sum(r[4] for r in x), "of", len(x), "unrelated paragraphs listed", [(r[2], r[3]) for r in x if r[4]])


def short():
    """A rule the model was given but did not list: try it alone, and in a list of five."""
    s, by, hits, cases = setup()
    done = {(r["model"], r["case"]): r for r in map(json.loads, (OUT / "answers.jsonl").read_text(encoding="utf-8").splitlines())
            if r["pass"] == "main"}
    rows = []
    for m in P.MODELS:
        for c in cases:
            got = hits[c["id"]]["rerank"]["results"]
            a = done[m, c["id"]]
            have = listed(a["raw"], got)
            for r in c["core"]:
                ids = set(r["any_of"])
                mine = [x for x in got if x["id"] in ids]
                if not mine or ids & have:
                    continue
                place = got.index(mine[0]) + 1
                others = [x for x in got if x["id"] not in ids][:4]
                res = []
                for sources in ([mine[0]], others[:2] + [mine[0]] + others[2:]):
                    raw, _ = P.ask(P.MODELS[m], P.prompt_for(c["request"], sources), len(sources))
                    res.append(mine[0]["id"] in listed(raw, sources))
                rows.append([m, c["id"], mine[0]["id"], place, len(got), *res])
                print(m, c["id"], mine[0]["id"], f"was source {place} of {len(got)}", "alone", res[0], "in five", res[1], flush=True)
    save("short", rows)


def gap():
    """Can the 14B say what the sources lack, if asked that and nothing else?"""
    _, _, hits, cases = setup()
    rows = []
    for c in cases:
        if c["coverage"] != "partial":
            continue
        sources = hits[c["id"]]["rerank"]["results"]
        text = P.prompt_for(c["request"], sources) + (
            "\n\nTASK\nIgnore the JSON instructions. Which laws, rules or definitions would a reviewer need for this feature "
            "that are NOT in the sources above? Do not comment on missing details in the feature. Name at most three, one per line.")
        r = ollama("/api/chat", {"model": P.MODELS["14b"], "stream": False, "messages": [{"role": "user", "content": text}],
                                 "options": {"temperature": 0, "seed": 42, "num_ctx": P.NUM_CTX, "num_predict": 200}})
        rows.append([c["id"], c["gap"], r["message"]["content"]])
        print("\n" + c["id"], "KEY:", c["gap"], "\nMODEL:", r["message"]["content"], flush=True)
    save("gap", rows)


def context():
    """The same tuning requests with num_ctx set, and with Ollama's default. Tuning cases only."""
    from dev_search import scenarios
    s = Search()
    cases = list(scenarios())[:6]
    hits = [s.run(q, log=False) for _, q, _ in cases]
    s._reranker = None
    import gc, torch
    gc.collect(), torch.cuda.empty_cache()
    rows = []
    for label, ctx in (("8192", {"num_ctx": P.NUM_CTX}), ("default", {})):
        for (name, q, rules), h in zip(cases, hits):
            src = h["results"]
            r = ollama("/api/chat", {"model": P.MODELS["14b"], "stream": False, "format": P.schema(len(src)),
                                     "messages": [{"role": "system", "content": P.SYSTEM}, {"role": "user", "content": P.prompt_for(q, src)}],
                                     "options": {"temperature": 0, "seed": 42, "num_predict": P.NUM_PREDICT, **ctx}})
            with urllib.request.urlopen(f"{OLLAMA}/api/ps", timeout=10) as x:
                size = [m.get("context_length") for m in json.load(x)["models"] if m["name"] == P.MODELS["14b"]]
            try:
                raw = json.loads(r["message"]["content"])
            except json.JSONDecodeError:
                raw = None
            have = listed(raw, src)
            offered = [x for x in rules if set(x) & {y["id"] for y in src}]
            bad = P.check(raw, src)[1] if raw else {}
            rows.append([label, str(name), size, r["prompt_eval_count"], r["eval_count"], r["done_reason"], raw is not None,
                         sum(bool(set(x) & have) for x in offered), len(offered), bad.get("provisions"), bad.get("bad_quotes")])
            print(*rows[-1], flush=True)
        ollama("/api/generate", {"model": P.MODELS["14b"], "keep_alive": 0})
    save("context", rows)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    {"supply": supply, "supply-first": lambda: supply(True), "short": short, "control": control, "gap": gap, "context": context}[sys.argv[1]]()
