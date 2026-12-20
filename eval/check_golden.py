"""Check the golden dataset, write the review sheet, and lock the file before scoring.

Never runs the tool on these cases. That would turn them into tuning data.

Usage: python eval/check_golden.py [--set fresh] [--sheet] [--lock]
"""
import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
GOLDEN, LOCK = ROOT / "eval" / "golden.json", ROOT / "eval" / "golden.lock"
FROZEN = {"golden": "0d10b4d1026198049ef2cb9a8b5e008fe6221dde8e3541ab964ae2adf59ae3fd",
          "fresh": "f7c8fcf5d2293246b648705eaa9bdc5deae627e10b7354f9030233f37db89702"}
ABOUT = {"golden": ["32 invented cases, drafted by AI from public RBI documents and revised after a review by a second AI, "
                    "which the project owner went through. No compliance expert has checked them. "
                    "None describe a real feature or a real review. "
                    "This page is generated from `eval/golden.json`.", "",
                    "The project owner approved all cases on December 19, 2026, before any scoring."],
         "fresh": ["12 new invented cases, drafted by AI. The requests were written before looking up any rule and before "
                   "building any fix. No compliance expert has checked them. None describe a real feature or a real review. "
                   "This page is generated from `eval/fresh.json`."]}
PAGE = {"golden": "TEST_CASES.md", "fresh": "FRESH_CASES.md"}


def words(s):
    return set(re.findall(r"[a-z]{4,}", s.lower()))


def tuning():
    """Every request already used to tune the tool: (text, rule IDs)."""
    text = (ROOT / "docs" / "SCENARIOS.md").read_text(encoding="utf-8").split("\n## Why these")[0]
    out = [(re.search(r'\*\*The PM writes:\*\* "(.+?)"\n', p, re.S).group(1),
            set(re.findall(r"`([^`]+)`", " ".join(re.findall(r"^\|.*\|$", p, re.M)))))
           for p in re.split(r"\n(?=## \d+\. )", text)[1:]]
    hold = json.loads((ROOT / "eval" / "dev_holdout.json").read_text(encoding="utf-8"))
    out += [(x["query"], {i for r in x["rules"] for i in r}) for x in hold]
    for name, var in (("dev_answers.py", "TRICKS"), ("dev_search.py", "OFF_TOPIC")):
        body = (ROOT / "eval" / name).read_text(encoding="utf-8").split(f"{var} = [")[1].split("\n]")[0]
        out += [(s, set()) for s in re.findall(r'"([^"]{25,})"', body)]
    return out


def check(cases, chunks, name="golden"):
    bad, seen = [], tuning()
    if name == "fresh":
        seen += [(c["request"], set()) for c in json.loads(GOLDEN.read_text(encoding="utf-8"))["cases"]]
    by_id = {c["id"]: c for c in chunks}
    notices = json.loads((ROOT / "corpus" / "notices.json").read_text(encoding="utf-8"))
    if len({c["id"] for c in cases}) != len(cases):
        bad.append("repeated case ID")
    req = (ROOT / "eval" / f"{name}_requests.json").read_bytes()
    if hashlib.sha256(req).hexdigest() != FROZEN[name]:
        bad.append("the frozen requests were changed")
    frozen = json.loads(req)
    if name == "fresh":
        frozen = {x["id"]: x["request"] for x in frozen}
    for c in cases:
        core = [i for r in c["core"] for i in r["any_of"]]
        for i in core + c["related"]:
            if i not in by_id:
                bad.append(f"{c['id']}: {i} does not exist")
            elif by_id[i]["status"] != "current" or not by_id[i]["searchable"]:
                bad.append(f"{c['id']}: {i} is not live text")
        if set(core) & set(c["related"]):
            bad.append(f"{c['id']}: rule is both core and related: {set(core) & set(c['related'])}")
        for i in c["superseded"]:
            if i not in by_id or by_id[i]["status"] != "superseded":
                bad.append(f"{c['id']}: {i} is not superseded text")
        for i in c["notice"]:
            if i not in json.dumps(notices):
                bad.append(f"{c['id']}: {i} has no notice")
        if (c["coverage"] == "none") != (not core) or (c["coverage"] != "full" and not c["gap"]):
            bad.append(f"{c['id']}: coverage does not match the rules or gap")
        if c["id"] in frozen and c["request"] != frozen[c["id"]] and not c.get("changed"):
            bad.append(f"{c['id']}: request differs from the frozen version, with no reason in 'changed'")
        for text, _ in seen:
            a, b = words(c["request"]), words(text)
            if len(a & b) / len(a | b) > 0.35:
                bad.append(f"{c['id']}: too close to an earlier request: {text[:70]}")
        if re.search("[\u2013\u2014]", json.dumps(c, ensure_ascii=False)):
            bad.append(f"{c['id']}: contains a dash")
    return bad


def sheet(cases, chunks, name):
    by_id = {c["id"]: c for c in chunks}
    cite = lambda i: f"{by_id[i]['doc_number']}, {by_id[i]['citation'].split(', ', 1)[-1]}"
    out = ["# Test cases to review" if name == "golden" else "# New test cases to review", "", *ABOUT[name], ""]
    for kind in ("standard", "edge", "adversarial"):
        if not any(c["type"] == kind for c in cases):
            continue
        out += [f"## {kind.capitalize()} cases", ""]
        for c in (x for x in cases if x["type"] == kind):
            out += [f"### {c['id']}. {c['topic']}", "", f"> {c['request']}", ""]
            if c.get("changed"):
                out += [f"**Rewritten:** {c['changed']}.", ""]
            if c["core"]:
                out += ["| Core rule | Where it is |", "|---|---|"]
                out += [f"| {r['says']} | {' or '.join(cite(i) for i in r['any_of'])} |" for r in c["core"]] + [""]
            if c["questions"]:
                out += ["**Questions a reviewer would ask:** " + " ".join(c["questions"]), ""]
            if c["gap"]:
                out += [f"**Not covered:** {c['gap']}", ""]
            if c["outside"]:
                out += ["**Also raised in review, outside the corpus, not scored:** " + " ".join(c["outside"]), ""]
            if c["superseded"] or c["notice"]:
                out += ["**The trap:** " + ("old wording exists and must be shown as superseded." if c["superseded"]
                                             else "the relief has ended and the tool must say so."), ""]
    (ROOT / "docs" / PAGE[name]).write_text("\n".join(out), encoding="utf-8", newline="\n")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet", action="store_true", help="write the review page in docs")
    ap.add_argument("--set", choices=FROZEN, default="golden")
    ap.add_argument("--lock", action="store_true", help="record the fingerprint used for scoring")
    a = ap.parse_args()
    path, lock = ROOT / "eval" / f"{a.set}.json", ROOT / "eval" / f"{a.set}.lock"
    cases = json.loads(path.read_text(encoding="utf-8"))["cases"]
    chunks = [json.loads(x) for x in (ROOT / "corpus" / "chunks.jsonl").read_text(encoding="utf-8").splitlines()]
    bad = check(cases, chunks, a.set)
    print("\n".join(bad) or "pass: rules are live, requests are frozen, no repeats of tuning requests")
    used = {i for _, ids in tuning() for i in ids}
    rules = [r for c in cases for r in c["core"]]
    print(f"{len(cases)} cases {dict(Counter(c['type'] for c in cases))}, coverage {dict(Counter(c['coverage'] for c in cases))}")
    print(f"{len(rules)} core rules, {sum(bool(set(r['any_of']) & used) for r in rules)} share a paragraph with the tuning set")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if a.sheet:
        sheet(cases, chunks, a.set)
    if a.lock:
        if bad or not all(c["reviewed"] for c in cases):
            raise SystemExit("not locked: fix the problems above and mark every case as reviewed first")
        lock.write_text(digest + "\n", encoding="utf-8")
    state = "not locked" if not lock.exists() else "locked" if lock.read_text().strip() == digest else "CHANGED SINCE LOCK"
    print(f"fingerprint {digest[:16]}, {state}")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
