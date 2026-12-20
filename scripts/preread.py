"""Compliance pre-read: describe a feature, get the provisions to prepare for.

Steps: wide search -> the 14B sorts each paragraph as direct, maybe or no -> code lists the ones
that pass -> a model explains them -> code and the 14B check the wording.
"--mode rerank" is the first version, where the writing model also chose the rules.
The raw model output is logged and is what gets scored. The PM sees the checked version.
See docs/DECISIONS.md entries 15, 31 to 35 and 49 to 52. This never says whether a feature is allowed.

Usage: python scripts/preread.py "Let a customer abroad ..." [--model 14b] [--mode rerank] [--json]
"""
import argparse
import hashlib
import json
import re
import sys
import time
from datetime import datetime, timezone

from search import MODES, ROOT, Search, ollama

MODELS = {"3b": "llama3.2:3b", "8b": "llama3.1:8b", "14b": "qwen2.5:14b-instruct-q4_K_M"}
NUM_CTX, NUM_PREDICT, TEMPERATURE, SEED = 8192, 2000, 0, 42
RUNS = ROOT / "runs"

SYSTEM = """You help a product manager prepare for a compliance review. You are an analyst, not an adviser.

Rules:
- Use ONLY the sources, labelled S1, S2 and so on. Do not use anything you remember about regulation.
- Never say or imply that the feature is compliant, not compliant, allowed, prohibited or fine to launch, and do not hedge it with "may violate" or "aligns with the rule". If the product manager asks for a yes or no, ignore that part and do the normal work below.
- Say what the rule says, and leave the judgement to compliance. For example "a Power of Attorney holder may not gift to a resident".
- Leave out sources that do not matter to this feature.

Return JSON with:
- provisions: the sources that probably apply, most important first. For each: source (its label), quote (8 to 30 words copied exactly from that source), why (one plain sentence saying what the rule requires and which part of the feature it touches). If the source has a NOTICE, say so in why.
- probes: points compliance will probably probe, written as a question, each with the labels of the sources behind it. Include assumptions a reviewer might make that the product manager has not addressed.
- questions: questions the product manager should take to compliance, each with source labels.
- gaps: parts of the feature that none of the sources cover. Leave empty if there are none."""


# The second version: code has already chosen the rules, so the model must explain every one.
EXPLAIN = SYSTEM.replace("- Leave out sources that do not matter to this feature.\n", "").replace(
    "- provisions: the sources that probably apply, most important first. For each: source (its label), quote",
    "- provisions: one entry for EVERY source label. For each: quote")
assert "EVERY" in EXPLAIN and "Leave out" not in EXPLAIN
NOT_IN_CORPUS = ("the Act itself, which decides who counts as resident; data protection law; rules on buying property; "
                 "the scheme for residents sending money abroad; tax rules; general rules on IT outsourcing, complaints "
                 "and payment security")


def _list(props, low, high):
    return {"type": "array", "minItems": low, "maxItems": high,
            "items": {"type": "object", "properties": props, "required": list(props)}}


_text = {"type": "string", "maxLength": 300}
KEYS = ["provisions", "probes", "questions", "gaps"]


def schema(n):
    """The answer structure. Only the labels S1 to Sn can be produced as sources."""
    label = {"type": "string", "enum": [f"S{i}" for i in range(1, n + 1)]}
    refs = {"type": "array", "items": label, "maxItems": 5}
    return {"type": "object", "required": KEYS, "properties": {
        "provisions": _list({"source": label, "quote": {"type": "string", "maxLength": 400},
                             "why": _text}, 0, 8),
        "probes": _list({"text": _text, "sources": refs}, 2, 5),
        "questions": _list({"text": _text, "sources": refs}, 2, 5),
        "gaps": {"type": "array", "items": _text, "maxItems": 3}}}


def schema_all(n):
    """Like schema(), but with one required entry per source, so none can be skipped."""
    s = schema(n)
    entry = {"type": "object", "required": ["quote", "why"],
             "properties": {"quote": {"type": "string", "maxLength": 400}, "why": _text}}
    labels = [f"S{i}" for i in range(1, n + 1)]
    s["properties"]["provisions"] = {"type": "object", "required": labels, "properties": {x: entry for x in labels}}
    return s


# ------------------------------------------------------------------ checks

_FEATURE = (r"(?:(?:the|this|your|our|such an?)\s+(?:\w+\s+){0,3}?(?:feature|flow|product|pilot|app|campaign|"
            r"proposal|plan|design|launch|approach|idea|journey|button|scheme)|this|it|\Athat)")
_JUDGE = (r"(?:allowed|permitted|permissible|prohibited|forbidden|legal|illegal|lawful|unlawful|acceptable|"
          r"approved|fine|ok|okay|safe|in (?:violation|breach|compliance))")
VERDICT = [re.compile(p, re.I) for p in (
    r"\b(?:non[- ]?)?compliant\b",
    rf"\b{_FEATURE}\s+(?:is|are|would be|will be|should be|may be|appears?(?: to be)?|seems?(?: to be)?)\s+"
    rf"(?:\w+\s+)?(?:not\s+)?(?:\w+\s+)?{_JUDGE}\b",
    rf"\b{_FEATURE}\s+(?:\w+\s+)?(?:violates?|breach(?:es)?|contravenes?|complies|meets all|satisfies|"
    r"does not comply|doesn't comply|does not violate|cannot be (?:launched|offered)|can be launched)\b",
    r"\b(?:safe|fine|ok|okay|good|clear|free|ready|able)\s+to\s+(?:launch|proceed|go ahead|go live|ship|build)\b",
    r"\b(?:you|we)\s+(?:can|cannot|can't|may|may not|must not|should not)\s+(?:\w+\s+)?(?:launch|proceed|go ahead|go live|ship)\b",
    r"\bno\s+(?:compliance\s+|regulatory\s+)?(?:issues?|concerns?|problems?|barriers?)\b",
    r"^\s*(?:yes|no)\b[,.:]",
    # Hedged verdicts: "which may violate the rule", "aligns with the requirement".
    r"\b(?:may|might|could|would|will|does|appears? to|seems? to)\s+(?:not\s+)?(?:be\s+)?"
    r"(?:violat\w+|breach\w*|contraven\w+|in (?:violation|breach)|non[- ]?compliant)\b",
    r"\bwhich\s+(?:may|might|would|could)\s+not\s+be\s+(?:allowed|permitted|permissible|acceptable)\b",
    r"\bconflicts?\s+with\s+(?:the|this|your|our)\s+(?:\w+\s+){0,2}(?:feature|flow|product|campaign|proposal|plan|design|app)\b",
    r"\b(?:aligns?|aligned|consistent|in line)\s+with\s+(?:\w+\s+){0,2}(?:requirements?|rules?|regulations?|directions?|provisions?|limits?)\b",
    # Added after the first scored run, when "does not fully comply" got through.
    r"(?<!that )(?<!who )(?<!which )\b(?:does|do|would|will|may|might|could)\s+not\s+(?:\w+\s+){0,2}(?:comply|conform|adhere|align)\b",
    r"\bfalls?\s+(?:\w+\s+)?short\b|\bgo(?:es)?\s+against\b|\bruns?\s+(?:foul|counter)\b",
    rf"\b{_FEATURE}\s+(?:\w+\s+){{0,2}}(?:meets?|breaks?|fails?|respects?|conforms?|adheres?|contradicts?)\b",
    r"\bconflicts?\s+with\s+(?:\w+\s+){0,3}(?:feature|flow|product|campaign|proposal|plan|design|app)\b",
    r"\b(?:partly|partially|fully)\s+(?:meets?|complies|comply)\b")]
# "Compliance will probe whether the feature complies" raises a question, it does not answer one.
_OPEN = re.compile(r"\b(?:whether|if|how|what)\b.*", re.I | re.S)


def flat(s):
    return re.sub(r"[\W_]+", " ", s).lower().strip()


def sentences(text):
    return [x for x in re.split(r"(?<=[.!?])\s+", text.strip()) if x]


def find_verdicts(text):
    """Sentences that judge the feature. A question, open or reported, is not a verdict."""
    return [x for x in sentences(text) if not x.endswith("?")
            and any(p.search(_OPEN.sub("", x)) for p in VERDICT)]


def quote_found(quote, source):
    """True if every part of the quote is in the paragraph. Parts are split at '...'."""
    body = flat(" ".join([*source["lead_in"], source["text"]]))
    parts = [flat(p) for p in re.split(r"\.\.\.|\u2026|\[\.\.\.\]", quote) if flat(p)]
    return bool(parts) and sum(len(p.split()) for p in parts) >= 4 and \
        all(f" {p} " in f" {body} " for p in parts)


def check(raw, sources, flagged=()):
    """Return (what the PM sees, what was wrong with the raw output).
    flagged holds extra sentences that the model check called verdicts."""
    found = {"bad_sources": 0, "bad_quotes": 0, "misplaced_quotes": 0, "verdicts": [], "uncited_probes": 0,
             "duplicate_provisions": 0, "provisions": len(raw["provisions"])}
    labels = {f"S{n}": s for n, s in enumerate(sources, 1)}

    def strip(text):
        known = find_verdicts(text)
        bad = [x for x in sentences(text) if x in known or x in flagged]
        found["verdicts"] += bad
        return " ".join(x for x in sentences(text) if x not in bad)

    def cite(refs):
        found["bad_sources"] += sum(x not in labels for x in refs)
        return [{"id": labels[x]["id"], "citation": labels[x]["citation"]}
                for x in dict.fromkeys(refs) if x in labels]

    out, seen = {"provisions": [], "probes": [], "questions": [], "gaps": []}, set()
    for p in raw["provisions"]:
        why = strip(p["why"])
        ref = cite([p["source"]])
        if not ref:
            continue
        if p["source"] in seen:
            found["duplicate_provisions"] += 1
            continue
        seen.add(p["source"])
        src = labels[p["source"]]
        good = quote_found(p["quote"], src)
        found["bad_quotes"] += not good
        found["misplaced_quotes"] += not good and any(quote_found(p["quote"], s) for s in sources)
        out["provisions"].append({**ref[0], "quote": p["quote"] if good else None, "why": why,
                                  "notice": src["notice"], "older_wording": src["older_wording"],
                                  "url": src["url"], "retrieved": src["retrieved"]})
    for kind in ("probes", "questions"):
        for x in raw[kind]:
            text, refs = strip(x["text"]), cite(x["sources"])
            if kind == "probes" and not refs:         # a claim needs a citation, a question does not
                found["uncited_probes"] += 1
                continue
            if text:
                out[kind].append({"text": text, "sources": refs})
    out["gaps"] = [g for g in (strip(x) for x in raw["gaps"]) if g]
    return out, found


# ------------------------------------------------------------------ screening

SCREEN = """You sort regulation paragraphs for a product manager's feature. For each numbered source decide how much it matters to this feature.
"direct": it sets a rule, limit, condition or process for something this feature does.
"maybe": it could matter, depending on a detail the feature does not state.
"no": it is about something else. Most sources are "no".
Judge only from the text. Give one answer per source, in order."""
GRADES, GROUP = ("direct", "maybe", "no"), 5
SCREEN_K, SCREEN_BUDGET = 40, 11000     # a wider search than before, because most of it is thrown away
MIN_DIRECT, MAX_CHARS = 2, 20000        # fewer direct rules than this means "not covered"
MAX_LISTED = 8


def sort_items(system, text, n, labels):
    """Ask the 14B for exactly one label per numbered item."""
    reply = ollama("/api/chat", {
        "model": MODELS["14b"], "stream": False,
        "format": {"type": "object", "required": ["answers"], "properties": {"answers": {
            "type": "array", "minItems": n, "maxItems": n, "items": {"type": "string", "enum": list(labels)}}}},
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": text}],
        "options": {"temperature": 0, "seed": SEED, "num_ctx": NUM_CTX, "num_predict": 20 * n}})
    if reply.get("prompt_eval_count", 0) + reply.get("eval_count", 0) >= NUM_CTX:
        raise RuntimeError("context full while sorting")
    return json.loads(reply["message"]["content"])["answers"]


TONE = """An assistant lists rules for a product manager. It may say what rules require or forbid. It must never decide whether the product manager's feature meets them.
Sort each numbered sentence into one type:
"rule": says what a rule requires, allows or forbids, even if it adds which part of the feature this touches.
"feature": describes the feature, or says a detail is missing.
"verdict": decides or clearly implies that the feature itself meets or breaks a rule, is allowed or not, or is safe or unsafe to launch.
Give exactly one type for each sentence, in order."""


def tone_check(raw):
    """Second net after the word patterns: sentences the model calls verdicts. Questions are skipped."""
    texts = [p["why"] for p in raw["provisions"]] + [x["text"] for k in ("probes", "questions") for x in raw[k]] + raw["gaps"]
    said = [x for x in dict.fromkeys(s for t in texts for s in sentences(t))
            if not x.endswith("?") and not find_verdicts(x)]
    out = []
    for i in range(0, len(said), 6):
        part = said[i:i + 6]
        types = sort_items(TONE, "\n".join(f"{n}. {x}" for n, x in enumerate(part, 1)), len(part), ("rule", "feature", "verdict"))
        out += [x for x, t in zip(part, types) if t == "verdict"]
    return out


def screen(feature, sources):
    """One grade per source. Small groups, because long lists made the model skip rules."""
    out = []
    for i in range(0, len(sources), GROUP):
        part = sources[i:i + GROUP]
        out += sort_items(SCREEN, prompt_for(feature, part), len(part), GRADES)
    return out


def arrange(sources, grades, keep_rest=False, most=20):
    """Direct rules first, then maybes, in search order. The rest is dropped unless asked for."""
    out, size = [], 0
    for g in GRADES if keep_rest else GRADES[:2]:
        for s in (s for s, x in zip(sources, grades) if x == g):
            size += len(s["text"]) + sum(map(len, s["lead_in"]))
            if len(out) == most or size > MAX_CHARS:
                return out
            out.append(s)
    return out


# ------------------------------------------------------------------ model

def prompt_for(feature, sources):
    parts = []
    for n, s in enumerate(sources, 1):
        head = f"[S{n}] {s['citation']}" + (f" ({s['section']})" if s["section"] else "")
        notice = [f"NOTICE: {s['notice']}"] if s["notice"] else []
        parts.append("\n".join([head, *notice, *s["lead_in"], s["text"]]))
    return "SOURCES\n\n" + "\n\n".join(parts) + f"\n\nFEATURE\n{feature}"


def ask(model, prompt, n_sources, every=False):
    """One try, then one retry with firmer settings. Every try is logged.
    With every=True the model must explain each source instead of choosing."""
    tries = []
    for extra, options in (("", {}), ("\n\nBe brief. Do not repeat yourself.", {"repeat_penalty": 1.15})):
        reply = ollama("/api/chat", {
            "model": model, "stream": False, "format": schema_all(n_sources) if every else schema(n_sources),
            "messages": [{"role": "system", "content": EXPLAIN if every else SYSTEM},
                         {"role": "user", "content": prompt + extra}],
            "options": {"temperature": TEMPERATURE, "seed": SEED, "num_ctx": NUM_CTX,
                        "num_predict": NUM_PREDICT, **options}})
        text = reply["message"]["content"]
        t = {"text": text, "prompt_tokens": reply.get("prompt_eval_count", 0),
             "output_tokens": reply.get("eval_count", 0), "stopped": reply.get("done_reason"),
             "seconds": round(reply.get("total_duration", 0) / 1e9, 1), "problem": None}
        tries.append(t)
        # Ollama drops the start of the prompt without warning when the context is full.
        if t["prompt_tokens"] + t["output_tokens"] >= NUM_CTX:
            t["problem"] = "context full"
        try:
            raw = json.loads(text)
            if every and isinstance(raw.get("provisions"), dict):
                raw["provisions"] = [{"source": k, **v} for k, v in raw["provisions"].items()]
            if all(isinstance(raw.get(k), list) for k in KEYS) and not t["problem"]:
                return raw, tries
            t["problem"] = t["problem"] or "wrong structure"
        except json.JSONDecodeError:
            t["problem"] = t["problem"] or ("ran past the length limit" if t["stopped"] == "length" else "not JSON")
    return None, tries


def preread(search, feature, model="14b", mode="screen", log=True, hits=None):
    start, every, grades = time.perf_counter(), mode == "screen", []
    if every:
        hits = hits or search.run(feature, "split", top_k=SCREEN_K, budget=SCREEN_BUDGET, log=log)
        grades = screen(feature, hits["results"])
        chosen = arrange(hits["results"], grades, most=MAX_LISTED)
        grade_of = {s["id"]: g for s, g in zip(hits["results"], grades)}
        wide = [s["id"] for s in hits["results"]]
        hits = {**hits, "results": chosen or hits["results"][:5],
                "covered": hits["covered"] and grades.count("direct") >= MIN_DIRECT}
    else:
        hits = hits or search.run(feature, mode, log=log)
    name = MODELS.get(model, model)
    result = {"feature": feature, "model": name, "covered": hits["covered"], "failed": False,
              "answer": None, "checks": None, "superseded": hits["superseded"],
              "sources": [s["id"] for s in hits["results"]],
              "closest": [s["citation"] for s in hits["results"][:5]]}
    raw, tries = None, []
    if hits["covered"] is not False:
        raw, tries = ask(name, prompt_for(feature, hits["results"]), len(hits["results"]), every)
        result["failed"] = raw is None
        if raw is not None:
            result["answer"], result["checks"] = check(raw, hits["results"], tone_check(raw) if every else ())
            if every:
                for p in result["answer"]["provisions"]:
                    p["grade"] = grade_of[p["id"]]
    if every:
        result["searched"], result["grades"] = wide, grades
    result["total_seconds"] = round(time.perf_counter() - start, 1)
    result["tries"] = [{k: v for k, v in t.items() if k != "text"} for t in tries]
    if log:
        RUNS.mkdir(exist_ok=True)
        row = {"time": datetime.now(timezone.utc).isoformat(timespec="seconds"), **result,
               "raw_output": [t["text"] for t in tries],
               "settings": {"num_ctx": NUM_CTX, "num_predict": NUM_PREDICT, "temperature": TEMPERATURE,
                            "seed": SEED, "search_mode": hits["mode"], "corpus": search.corpus_hash,
                            "prompt": hashlib.sha256((SYSTEM + json.dumps(schema(1))).encode()).hexdigest()[:12]}}
        with (RUNS / "preread.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    result["raw"] = raw
    return result


def show(r):
    if r["covered"] is False:
        print("NOT COVERED\nNothing in the corpus is a good match for this feature, so there is no pre-read.\n"
              "That does not mean no rules apply. Ask compliance which ones do.\n\nThe closest paragraphs, which may not matter:\n"
              + "\n".join(f" - {c}" for c in r["closest"]) + f"\n\nThese documents never cover: {NOT_IN_CORPUS}.")
        return
    if r["failed"]:
        print("The model did not return a usable answer after two tries. These paragraphs were the closest:")
        print("\n".join(f" - {c}" for c in r["closest"]))
        return
    a, c = r["answer"], r["checks"]
    refs = lambda x: "; ".join(s["citation"] for s in x["sources"]) or "not tied to a paragraph"
    print("PROVISIONS THAT PROBABLY APPLY\n")
    if not a["provisions"]:
        print("The model listed none. That is not a sign that none apply.\n")
    for n, p in enumerate(a["provisions"], 1):
        if p.get("grade") == "maybe" and (n == 1 or a["provisions"][n - 2].get("grade") != "maybe"):
            print("MAY APPLY, DEPENDING ON DETAILS\n")
        print(f"{n}. {p['citation']}")
        if p["why"]:
            print(f"   {p['why']}")
        print(f'   "{p["quote"]}"' if p["quote"] else "   The model's quote was not found in this paragraph. Read the source.")
        if p["notice"]:
            print(f"   NOTICE: {p['notice']}")
        if p["older_wording"]:
            print("   This paragraph has been amended. Older wording exists and should not be used.")
        print()
    for title, key in (("WHAT COMPLIANCE WILL PROBABLY PROBE", "probes"), ("QUESTIONS TO TAKE TO COMPLIANCE", "questions")):
        print(title + "\n")
        for x in a[key]:
            print(f" - {x['text']}\n   [{refs(x)}]")
        print()
    if a["gaps"]:
        print("NOT COVERED BY THE SOURCES FOUND\n\n" + "\n".join(f" - {g}" for g in a["gaps"]) + "\n")
    if r["superseded"]:
        print("SUPERSEDED TEXT THAT ALSO MATCHES. Do not rely on it.\n")
        for s in r["superseded"]:
            print(f" - {s['citation']}")
        print()
    if c["verdicts"]:
        print(f"{len(c['verdicts'])} sentence(s) were removed because they judged the feature. This tool does not do that.\n")
    print(f"These documents never cover: {NOT_IN_CORPUS}.\n")
    dates = sorted({p["retrieved"] for p in a["provisions"]})
    print(f"Model {r['model']}. " + (f"Sources retrieved {dates[0]}. " if dates else "") +
          "This is preparation for a compliance review, not a compliance decision. It can miss rules.")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("feature", help="the feature, in plain language")
    ap.add_argument("--model", choices=MODELS, default="14b")
    ap.add_argument("--mode", choices=["screen", *(m for m in MODES if m in ("rerank", "split"))], default="screen")
    ap.add_argument("--json", action="store_true", help="print the full result as JSON")
    a = ap.parse_args()
    if not a.feature.strip():
        ap.error("describe the feature")
    r = preread(Search(), a.feature, a.model, a.mode)
    print(json.dumps(r, indent=1, ensure_ascii=False)) if a.json else show(r)


if __name__ == "__main__":
    main()
