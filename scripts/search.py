"""Find the paragraphs that may apply to a feature. No answer is generated here.

Steps: keyword search + vector search -> merge by rank -> rerank -> apply limits.
Current rules and superseded text are searched separately and never mixed.
See docs/DECISIONS.md entries 13 and 25 to 30.

Usage: python scripts/search.py "Let a customer abroad ..." [--mode rerank] [--json]
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from rank_bm25 import BM25Okapi

ROOT = Path(__file__).resolve().parent.parent
CHUNKS, NOTICES = ROOT / "corpus" / "chunks.jsonl", ROOT / "corpus" / "notices.json"
ACRONYMS = json.loads((ROOT / "corpus" / "acronyms.json").read_text(encoding="utf-8"))
INDEX, RUNS = ROOT / "index", ROOT / "runs"

OLLAMA = os.environ.get("OLLAMA_HOST_URL", "http://localhost:11434")
EMBED_MODEL, EMBED_CTX = "nomic-embed-text", 2048
RERANKER = "BAAI/bge-reranker-v2-m3"
RERANKER_REVISION = "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e"

CANDIDATES = 30        # taken from each of keyword and vector search
RRF_K = 60             # standard constant for merging ranked lists
TOP_K = 20             # most paragraphs passed on
TOKEN_BUDGET = 5500    # most tokens passed on, leaves room in an 8192 context
MAX_SUPERSEDED = 3
NOT_COVERED_BELOW = 0.0015 # provisional and fragile, see DECISIONS.md entry 28
SUPERSEDED_FROM = 0.10     # superseded text is shown only when it matches well

# Optional "split" mode: a model rewrites the feature as several searches.
SPLIT_MODEL, SPLIT_CTX, SPLIT_CANDIDATES = "qwen2.5:14b-instruct-q4_K_M", 8192, 20
SPLIT_PROMPT = (
    "You help search a library of Reserve Bank of India rules on accounts for non-resident "
    "customers. A product manager describes a feature in everyday words. Write 6 short search "
    "queries that a compliance reviewer would use to find every rule the feature might touch. "
    "Each query covers a DIFFERENT topic. Use the formal words of banking regulation, not the "
    "words of the product manager. Include rules about steps the product manager skipped. "
    "Never say whether the feature is allowed.")

# Their changes are already in the consolidated regulations, checked word for word.
AMENDMENTS = {"FEMA5R-A6", "FEMA14R-A1"}
MODES = ("keyword", "vector", "hybrid", "rerank", "split")

STOP = set("a an and any are as at be been by can do does for from has have if in into is it its "
           "let may no not of on or our shall should so such that the their them then there these "
           "they this to was we when which who will with you your".split())


def tokens(text):
    """Keep references such as 5(r), 14(r) and 4.8.1 whole. Drop a plural s."""
    found = re.findall(r"\d+\(r\)|\d+(?:\.\d+)+|\d+[a-z]?|[a-z]+", text.lower())
    return [t[:-1] if len(t) > 3 and t.endswith("s") and not t.endswith("ss") else t
            for t in found if t not in STOP]


def context_text(c):
    """What search reads: the chunk, its headings, its opening lines and its acronyms.

    The video call rules only ever say "V-CIP", so a PM's word "video" cannot match them
    unless the acronym is spelled out. Search only. The cited text is never changed.
    """
    head = " > ".join(x for x in (c["doc_title"], c["chapter"], c["section"]) if x)
    text = "\n".join([head, *c["lead_in"], c["text"]])
    terms = [f"{a}: {full}" for a, full in ACRONYMS.items()
             if re.search(rf"(?<![\w-]){re.escape(a)}s?(?![\w-])", text)]
    return text + ("\nTerms: " + "; ".join(terms) if terms else "")


def ollama(path, body):
    req = urllib.request.Request(f"{OLLAMA}{path}", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.load(r)


def embed(texts):
    reply = ollama("/api/embed", {"model": EMBED_MODEL, "input": texts, "truncate": False,
                                  "options": {"num_ctx": EMBED_CTX}})
    v = np.array(reply["embeddings"], dtype=np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def split_query(query):
    reply = ollama("/api/chat", {
        "model": SPLIT_MODEL, "stream": False,
        "messages": [{"role": "system", "content": SPLIT_PROMPT},
                     {"role": "user", "content": "Feature: " + query}],
        "format": {"type": "object", "required": ["queries"], "properties": {"queries": {
            "type": "array", "items": {"type": "string"}, "minItems": 6, "maxItems": 6}}},
        "options": {"temperature": 0, "seed": 42, "num_ctx": SPLIT_CTX, "num_predict": 400}})
    return json.loads(reply["message"]["content"])["queries"]


class Pool:
    def __init__(self, name, chunks):
        self.name, self.chunks = name, chunks
        self.texts = [context_text(c) for c in chunks]
        self.bm25 = BM25Okapi([tokens(c["citation"] + " " + t) for c, t in zip(chunks, self.texts)])
        self.vectors = self._vectors()

    def _vectors(self):
        """Embed once, then reuse until the text or the model changes."""
        key = hashlib.sha256(json.dumps([EMBED_MODEL, self.texts]).encode()).hexdigest()[:16]
        path = INDEX / f"{self.name}-{key}.npy"
        if path.exists():
            return np.load(path)
        INDEX.mkdir(exist_ok=True)
        docs = ["search_document: " + t for t in self.texts]
        v = np.concatenate([embed(docs[i:i + 32]) for i in range(0, len(docs), 32)])
        np.save(path, v)
        return v

    def keyword(self, query, n=CANDIDATES):
        s = self.bm25.get_scores(tokens(query))
        return [int(i) for i in np.argsort(-s, kind="stable")[:n] if s[i] > 0]

    def vector(self, qvec, n=CANDIDATES):
        return [int(i) for i in np.argsort(-(self.vectors @ qvec), kind="stable")[:n]]


def merge(*rankings):
    score = {}
    for ranking in rankings:
        for rank, i in enumerate(ranking, 1):
            score[i] = score.get(i, 0) + 1 / (RRF_K + rank)
    return sorted(score, key=lambda i: (-score[i], i))


class Search:
    def __init__(self, device=None):
        chunks = [json.loads(x) for x in CHUNKS.read_text(encoding="utf-8").splitlines()]
        self.corpus_hash = hashlib.sha256(CHUNKS.read_bytes()).hexdigest()[:16]
        by_id = {c["id"]: c for c in chunks}
        self.notices = {}
        for n in json.loads(NOTICES.read_text(encoding="utf-8")):
            if n["must_contain"] not in by_id[n["chunk"]]["text"]:
                raise SystemExit(f"notices.json is out of date for {n['chunk']}")
            self.notices[n["chunk"]] = n["notice"]
        self.replaced = {}                    # live paragraph -> its old wording
        for c in chunks:
            if c["kind"] == "replaced wording":
                self.replaced.setdefault(c["replaced_by"], []).append(c["id"])
        usable = [c for c in chunks if c["searchable"]]
        self.current = Pool("current", [c for c in usable if c["status"] == "current"
                                        and c["doc"] not in AMENDMENTS])
        self.old = Pool("superseded", [c for c in usable if c["status"] == "superseded"])
        self.device, self._reranker = device, None

    @property
    def reranker(self):
        if self._reranker is None:
            os.environ.setdefault("HF_HUB_OFFLINE", "1")
            import torch
            from sentence_transformers import CrossEncoder
            from transformers.utils import logging
            logging.disable_progress_bar()
            device = self.device or ("cuda" if torch.cuda.is_available() else "cpu")
            kind = torch.float16 if device.startswith("cuda") else torch.float32
            self._reranker = CrossEncoder(RERANKER, revision=RERANKER_REVISION, device=device,
                                          max_length=1024, model_kwargs={"dtype": kind})
            self.device = device
        return self._reranker

    def rank_split(self, pool, query, qvec, queries):
        """Take turns between the searches, so one topic cannot fill every place."""
        lists = [self.rank(pool, query, qvec, "rerank", SPLIT_CANDIDATES)]
        lists += [self.rank(pool, q, embed(["search_query: " + q])[0], "rerank", SPLIT_CANDIDATES)
                  for q in queries]
        out = {}
        for turn in range(max(map(len, lists))):
            for ranked in lists:
                if turn < len(ranked):
                    out.setdefault(*ranked[turn])
        # Coverage is judged on the PM's own words. The rewritten searches always sound like
        # regulation, so they would score well for any feature at all.
        return list(out.items()), lists[0][0][1]

    def rank(self, pool, query, qvec, mode, n=CANDIDATES):
        """Return [(chunk index, score or None)], best first."""
        if mode == "keyword":
            return [(i, None) for i in pool.keyword(query, n)]
        if mode == "vector":
            return [(i, None) for i in pool.vector(qvec, n)]
        ids = merge(pool.keyword(query, n), pool.vector(qvec, n))
        if mode == "hybrid":
            return [(i, None) for i in ids]
        scores = self.reranker.predict([(query, pool.texts[i]) for i in ids],
                                       batch_size=16, show_progress_bar=False)
        return sorted(zip(ids, map(float, scores)), key=lambda x: (-x[1], x[0]))

    def run(self, query, mode="rerank", top_k=TOP_K, log=True, budget=TOKEN_BUDGET):
        if mode not in MODES:
            raise ValueError(mode)
        t0 = time.perf_counter()
        qvec = embed(["search_query: " + query])[0]
        reranked = mode in ("rerank", "split")
        queries = split_query(query) if mode == "split" else []
        if queries:
            ranked, best = self.rank_split(self.current, query, qvec, queries)
        else:
            ranked = self.rank(self.current, query, qvec, mode)
            best = ranked[0][1] if ranked and reranked else None
        kept, used = [], 0
        for i, score in ranked:
            # Counted with the reranker's tokenizer. Generators count a little differently.
            n = len(self.reranker.tokenizer.encode(self.current.texts[i])) if reranked \
                else len(self.current.texts[i]) // 4
            if len(kept) == top_k or used + n > budget:
                break
            used += n
            kept.append(self.describe(self.current.chunks[i], score))
        old = []
        if reranked:
            old = [self.describe(self.old.chunks[i], s)
                   for i, s in self.rank(self.old, query, qvec, "rerank")
                   if s >= SUPERSEDED_FROM][:MAX_SUPERSEDED]
        result = {"query": query, "mode": mode,
                  "covered": (best or 0) >= NOT_COVERED_BELOW if reranked else None, "best_score": best,
                  "split_queries": queries,
                  "results": kept, "superseded": old, "tokens": used,
                  "seconds": round(time.perf_counter() - t0, 2)}
        if log:
            self.log(result)
        return result

    def describe(self, c, score):
        return {"id": c["id"], "citation": c["citation"], "status": c["status"],
                "score": None if score is None else round(score, 4),
                "section": c["section"], "lead_in": c["lead_in"], "text": c["text"],
                "notice": self.notices.get(c["id"]), "older_wording": self.replaced.get(c["id"], []),
                "replaced_by": c.get("replaced_by"), "url": c["url"], "retrieved": c["retrieved"]}

    def log(self, result):
        RUNS.mkdir(exist_ok=True)
        row = {"time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "query": result["query"], "mode": result["mode"], "covered": result["covered"],
               "best_score": result["best_score"], "split_queries": result["split_queries"],
               "results": [[r["id"], r["score"]] for r in result["results"]],
               "superseded": [[r["id"], r["score"]] for r in result["superseded"]],
               "tokens": result["tokens"], "seconds": result["seconds"],
               "settings": {"corpus": self.corpus_hash, "embed_model": EMBED_MODEL,
                            "embed_num_ctx": EMBED_CTX, "reranker": RERANKER,
                            "reranker_revision": RERANKER_REVISION, "device": self.device,
                            "candidates": CANDIDATES, "rrf_k": RRF_K, "top_k": TOP_K,
                            "token_budget": TOKEN_BUDGET, "not_covered_below": NOT_COVERED_BELOW,
                            "superseded_from": SUPERSEDED_FROM,
                            "split_model": SPLIT_MODEL if result["mode"] == "split" else None}}
        with (RUNS / "search.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def show(result):
    if result["covered"] is False:
        print("NOT COVERED: nothing in the corpus is a good match. The closest paragraphs are "
              "listed, but do not rely on them.\n")
    for n, r in enumerate(result["results"], 1):
        score = "" if r["score"] is None else f"  [{r['score']:.3f}]"
        print(f"{n}. {r['citation']}{score}")
        if r["section"]:
            print(f"   {r['section'][:110]}")
        text = " ".join(r["text"].split())
        print(f"   {text[:260]}{'...' if len(text) > 260 else ''}")
        if r["notice"]:
            print(f"   NOTICE: {r['notice']}")
        if r["older_wording"]:
            print(f"   Amended. Older wording: {', '.join(r['older_wording'])}")
        print()
    if result["superseded"]:
        print("SUPERSEDED TEXT that also matches. Do not rely on it:")
        for r in result["superseded"]:
            now = f" Now: {r['replaced_by']}" if r["replaced_by"] else ""
            print(f" - {r['citation']}  [{r['score']:.3f}]{now}")
        print()
    print(f"{len(result['results'])} paragraphs, about {result['tokens']} tokens, {result['seconds']} s. "
          "This lists provisions that may apply. It is not a compliance decision.")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("feature", help="the feature, in plain language")
    ap.add_argument("--mode", choices=MODES, default="rerank")
    ap.add_argument("--top", type=int, default=TOP_K)
    ap.add_argument("--json", action="store_true", help="print the full result as JSON")
    a = ap.parse_args()
    if not a.feature.strip():
        ap.error("describe the feature")
    result = Search().run(a.feature, a.mode, a.top)
    print(json.dumps(result, indent=1, ensure_ascii=False)) if a.json else show(result)


if __name__ == "__main__":
    main()
