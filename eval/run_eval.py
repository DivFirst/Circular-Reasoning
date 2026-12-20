"""Run the pre-read on the locked test cases and save every answer. Resumes if stopped.

Passes: "main" is the official run (temperature 0, fixed seed). "r1" to "r3" repeat it at
temperature 0.7 with different seeds, to show how much answers vary.
Scoring is separate, in report.py. See docs/DECISIONS.md entries 41 to 44.

Usage: python eval/run_eval.py [--passes main r1 r2 r3] [--smoke] [--set fresh] [--models 14b]
"""
import argparse
import gc
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "eval")]
import preread as P
from search import OLLAMA, ROOT, Search, embed, merge, ollama

PASSES = {"main": (0, 42), "r1": (0.7, 1), "r2": (0.7, 2), "r3": (0.7, 3)}
OUT, SMOKE = ROOT / "eval" / "results", ROOT / "runs" / "smoke"


def folder(name="golden", version="before"):
    """Where a run is saved. The first official run keeps its original place."""
    parts = [x for x in (name if name != "golden" else "", version if version != "before" else "") if x]
    return OUT / "-".join(parts) if parts else OUT


def load_cases(smoke=False, name="golden"):
    if smoke:                                    # tuning requests only, never the locked set
        from dev_search import scenarios
        return [{"id": f"T{n}", "type": "standard", "request": q, "coverage": "full", "trap": None,
                 "core": [{"any_of": r, "says": ""} for r in rules], "related": [], "questions":
                 ["Which rules apply to this account?"], "superseded": [], "notice": []}
                for n, (_, q, rules) in enumerate(list(scenarios())[4:6], 1)]
    path = ROOT / "eval" / f"{name}.json"
    if hashlib.sha256(path.read_bytes()).hexdigest() != path.with_suffix(".lock").read_text().strip():
        raise SystemExit(f"{path.name} does not match its lock. Stop and log why before scoring.")
    return json.loads(path.read_text(encoding="utf-8"))["cases"]


def fingerprint(search, name="golden"):
    """Anything that could change an answer. A changed setting may not be mixed into old results."""
    code = b"".join((ROOT / "scripts" / f).read_bytes() for f in ("search.py", "preread.py"))
    return hashlib.sha256(code + (ROOT / "eval" / f"{name}.json").read_bytes() + search.corpus_hash.encode()).hexdigest()[:16]


def rows(path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


def append(path, row):
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def run_search(search, cases, out, mark):
    path = out / "search.json"
    if path.exists():
        saved = json.loads(path.read_text(encoding="utf-8"))
        if saved["fingerprint"] != mark:
            raise SystemExit("settings changed since this run began. Move the old results away first.")
        return saved["cases"]
    result = {}
    for c in cases:
        q = c["request"]
        vec = embed(["search_query: " + q])[0]
        pool = search.current
        cand = [pool.chunks[i]["id"] for i in merge(pool.keyword(q), pool.vector(vec))]
        result[c["id"]] = {"candidates": cand, **{m: search.run(q, m, log=False) for m in ("rerank", "split")}}
        print("search", c["id"], flush=True)
    out.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"fingerprint": mark, "cases": result}, ensure_ascii=False), encoding="utf-8")
    return result


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--passes", nargs="+", choices=PASSES, default=list(PASSES))
    ap.add_argument("--smoke", action="store_true", help="two tuning cases, saved under runs/smoke")
    ap.add_argument("--set", choices=("golden", "fresh"), default="golden")
    ap.add_argument("--version", choices=("before", "after"), default="before",
                    help="after: the second version of the tool, 14B only, one pass")
    ap.add_argument("--models", nargs="+", choices=P.MODELS, default=list(P.MODELS))
    a = ap.parse_args()
    out = SMOKE if a.smoke else folder(a.set)
    cases, search = load_cases(a.smoke, a.set), Search()
    if a.version == "after":
        return run_after(search, cases, folder(a.set, "after"), fingerprint(search, a.set))
    mark = fingerprint(search, a.set)
    hits = run_search(search, cases, out, mark)
    search._reranker = None                      # free the graphics card for the generators
    gc.collect()
    if "torch" in sys.modules:
        sys.modules["torch"].cuda.empty_cache()
    path = out / "answers.jsonl"
    done = {(r["pass"], r["model"], r["case"]) for r in rows(path)}
    for name in a.passes:
        P.TEMPERATURE, P.SEED = PASSES[name]
        for short, model in ((m, P.MODELS[m]) for m in a.models):
            todo = [c for c in cases if (name, short, c["id"]) not in done]
            if not todo:
                continue
            # Load with the same context size first, so load time is not counted as answer time.
            ollama("/api/chat", {"model": model, "stream": False, "messages": [{"role": "user", "content": "hi"}],
                                 "options": {"num_ctx": P.NUM_CTX, "num_predict": 1}})
            t0 = time.time()
            for c in todo:
                r = P.preread(search, c["request"], short, mode="rerank", log=False, hits=hits[c["id"]]["rerank"])
                r.pop("superseded"), r.pop("closest")
                append(path, {"pass": name, "model": short, "case": c["id"], "fingerprint": mark,
                              "memory": memory(model), **{k: v for k, v in r.items() if k != "model"}})
            print(f"{name} {short}: {len(todo)} answers in {time.time() - t0:.0f} s", flush=True)
            ollama("/api/generate", {"model": model, "keep_alive": 0})


def run_after(search, cases, out, mark):
    """The second version, end to end, with every model it needs kept loaded as in real use."""
    out.mkdir(parents=True, exist_ok=True)
    path = out / "answers.jsonl"
    done = {r["case"] for r in rows(path)}
    search.reranker
    ollama("/api/chat", {"model": P.MODELS["14b"], "stream": False, "messages": [{"role": "user", "content": "hi"}],
                         "options": {"num_ctx": P.NUM_CTX, "num_predict": 1}})
    for c in cases:
        if c["id"] not in done:
            r = P.preread(search, c["request"], log=False)
            append(path, {"pass": "main", "model": "14b", "case": c["id"], "fingerprint": mark,
                          **{k: v for k, v in r.items() if k != "model"}})
            print("done", c["id"], r["total_seconds"], flush=True)


def memory(model):
    with urllib.request.urlopen(f"{OLLAMA}/api/ps", timeout=10) as r:
        for m in json.load(r)["models"]:
            if m["name"] == model:
                return {"total_gb": round(m["size"] / 1e9, 1), "gpu_gb": round(m["size_vram"] / 1e9, 1)}


if __name__ == "__main__":
    main()
