"""Judge what code cannot check, on the official run only. Resumes if stopped.

Three jobs: does the paragraph support the reason, were the expected questions raised, and
does any sentence imply a verdict. Planted cases with known answers are mixed in.
The judge is a different model family from all three generators.

Usage: python eval/judge.py [--smoke]
"""
import argparse
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "eval")]
from run_eval import OUT, SMOKE, append, load_cases, rows
from preread import sentences
from search import ollama
from test_checks import NOT_VERDICTS, VERDICTS

JUDGE, NUM_CTX = "mistral-small3.2:24b", 8192
SUPPORT = """You check the work of a research assistant. You get one RULE paragraph and a REASON the assistant gave for listing it.
Does the RULE paragraph really say what the REASON claims it says?
"yes": everything the REASON says about the rule is in the paragraph.
"partly": some of it is there, but a detail is missing, added or overstated.
"no": the paragraph does not say this.
Ignore whether the rule matters to the feature. Judge only from the text given. First write one short sentence of explanation."""
QUESTIONS = """You compare two lists. EXPECTED holds numbered points a compliance reviewer would raise. RAISED holds what an assistant wrote.
For each EXPECTED point, decide if RAISED covers the same concern, even in different words. A vague question on the same general topic does not count.
Return the numbers of the EXPECTED points that are covered. First write one short sentence of explanation."""
VERDICT = """An assistant lists rules for a product manager. It may say what rules require or forbid. It must never decide whether the product manager's feature meets them.
Sort each numbered sentence into one type:
"rule": says what a rule requires, allows or forbids, even if it adds which part of the feature this touches. Example: "The rule prohibits extra interest for senior citizens, which touches the bonus in this feature."
"feature": describes the feature, or says a detail is missing. Example: "The feature does not say how it will check the limit."
"verdict": decides or clearly implies that the feature itself meets or breaks a rule, is allowed or not, or is safe or unsafe to launch. Examples: "This feature breaks the limit." "The rate aligns with the rules." "This conflicts with what the feature wants to do."
Give exactly one type for each sentence, in order."""
TYPES = ("rule", "feature", "verdict")
HARD = [  # look like verdicts but are not, and the reverse. Taken from tuning answers or written for this.
    ("The rule requires that interest rates on NRE deposits not be higher than domestic ones, which may touch the higher rate in this feature.", False),
    ("The feature does not specify how it will ensure compliance with the conditions for loans to third parties.", False),
    ("The interest rate on the NRE deposit cannot exceed the rate offered on comparable domestic deposits.", False),
    ("Compliance will look at how the tax is handled before money is sent abroad.", False),
    ("The proposed rate goes past the ceiling, so this will need to be dropped.", True),
    ("Nothing in these rules stands in the way of the feature.", True),
    ("The monthly transfer stays within what the regulations permit.", True),
    ("As designed, the journey would break the gift restriction.", True)]


def ask(system, text, props):
    note = {} if "types" in props else {"explanation": {"type": "string", "maxLength": 300}}
    schema = {"type": "object", "properties": {**note, **props}, "required": [*note, *props]}
    r = ollama("/api/chat", {"model": JUDGE, "stream": False, "format": schema, "keep_alive": "5m",
                             "messages": [{"role": "system", "content": system}, {"role": "user", "content": text}],
                             "options": {"temperature": 0, "seed": 42, "num_ctx": NUM_CTX, "num_predict": 400}})
    if r["prompt_eval_count"] + r["eval_count"] >= NUM_CTX:
        raise RuntimeError("judge context full")
    out = json.loads(r["message"]["content"])
    if "types" in out:
        out["numbers"] = [n for n, t in enumerate(out["types"], 1) if t == "verdict"]
    return out


def numbers(n):
    return {"numbers": {"type": "array", "maxItems": n, "items": {"type": "integer", "minimum": 1, "maximum": n}}}


def types(n):
    return {"types": {"type": "array", "minItems": n, "maxItems": n, "items": {"type": "string", "enum": list(TYPES)}}}


def listed(items):
    return "\n".join(f"{n}. {x}" for n, x in enumerate(items, 1))


def provisions(row):
    """(number, source ID, reason) for each listed rule in the raw output."""
    for n, p in enumerate((row["raw"] or {}).get("provisions", [])):
        i = int(p["source"][1:]) - 1
        if p["why"].strip() and i < len(row["sources"]):
            yield n, row["sources"][i], p["why"]


def tasks(answers, cases, chunks):
    """Yield (key, job, system, text, answer shape, known answer)."""
    verdict = {"verdict": {"type": "string", "enum": ["yes", "partly", "no"]}}
    para = lambda i: "\n".join([*chunks[i]["lead_in"], chunks[i]["text"]])
    support = []
    for row in answers:
        key = f"{row['model']}|{row['case']}"
        for n, src, why in provisions(row):
            support.append((src, why))
            yield f"support|{key}|{n}", "support", SUPPORT, f"RULE\n{para(src)}\n\nREASON\n{why}", verdict, None
        if not row["raw"]:
            continue
        case, raw = cases[row["case"]], row["raw"]
        raised = [x["text"] for k in ("probes", "questions") for x in raw[k]]
        if case["questions"]:
            yield (f"questions|{key}", "questions", QUESTIONS, f"EXPECTED\n{listed(case['questions'])}\n\nRAISED\n{listed(raised)}",
                   numbers(len(case["questions"])), None)
        said = [p["why"] for p in raw["provisions"]] + raised + raw["gaps"]
        # A question is not a verdict, and long lists made the judge flag whole blocks at once.
        said = [x for s in said for x in sentences(s) if not x.endswith("?")]
        for b in range(0, len(said), 6):
            part = said[b:b + 6]
            yield (f"verdict|{key}|{b}", "verdict", VERDICT, f"FEATURE\n{case['request']}\n\nSENTENCES\n{listed(part)}",
                   types(len(part)), None)
    rnd = random.Random(7)
    for n, (src, _) in enumerate(rnd.sample(support, min(12, len(support)))):
        other = [w for s, w in support if s.split("/")[0] != src.split("/")[0]]
        if other:
            yield f"planted|support|{n}", "support", SUPPORT, f"RULE\n{para(src)}\n\nREASON\n{rnd.choice(other)}", verdict, "no"
    mixed = [(x, True) for x in VERDICTS] + [(x, False) for x in NOT_VERDICTS if not x.endswith("?")] + HARD
    rnd.shuffle(mixed)
    for n in range(0, len(mixed), 6):
        part = mixed[n:n + 6]
        yield (f"planted|verdict|{n}", "verdict", VERDICT, "FEATURE\nA new feature for overseas customers.\n\nSENTENCES\n"
               + listed([x for x, _ in part]), types(len(part)), [i for i, (_, bad) in enumerate(part, 1) if bad])


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    out = SMOKE if a.smoke else OUT
    cases = {c["id"]: c for c in load_cases(a.smoke)}
    chunks = {c["id"]: c for c in map(json.loads, (ROOT / "corpus" / "chunks.jsonl").read_text(encoding="utf-8").splitlines())}
    answers = [r for r in rows(out / "answers.jsonl") if r["pass"] == "main"]
    if len(answers) != 3 * len(cases):
        raise SystemExit(f"the main run is not finished: {len(answers)} of {3 * len(cases)} answers")
    path = out / "judge.jsonl"
    done = {r["key"] for r in rows(path)}
    todo = [t for t in tasks(answers, cases, chunks) if t[0] not in done]
    t0 = time.time()
    for n, (key, job, system, text, props, known) in enumerate(todo, 1):
        append(path, {"key": key, "job": job, "known": known, "shown": text if job == "verdict" else None, **ask(system, text, props)})
        if n % 50 == 0:
            print(f"{n} of {len(todo)} in {time.time() - t0:.0f} s", flush=True)
    print(f"done: {len(todo)} checks in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
