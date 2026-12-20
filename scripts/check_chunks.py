"""Check corpus/chunks.jsonl against the source files. Exit code 1 on any failure.

The source text here comes from a different extractor than the chunker uses, so a
parsing bug in chunk_corpus.py cannot hide itself.

Usage: python scripts/check_chunks.py
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fetch_corpus import body_text, visible_text

ROOT = Path(__file__).resolve().parent.parent
HARD_LIMIT = 2000        # characters in a searchable chunk
OLD_PHRASE = re.compile(r"(?i)prior\s+to\s+(its\s+|the\s+)?(modification|deletion|insertion|"
                        r"substitution|amendment)[^.]{0,80}read")
# Last paragraph number in each numbered run, read off the source pages by hand.
LAST = {("KYC", ""): 83, ("INT", ""): 48, ("KYC-2016", ""): 74, ("FEMA5R", ""): 9,
        ("FEMA13R", ""): 8, ("FEMA14R", ""): 3, ("FEMA5R-A6", ""): 9, ("FEMA14R-A1", ""): 2,
        ("ROA-MD", ""): 5, ("DEP-MD", "PartI"): 5, ("DEP-MD", "PartII"): 15, ("DEP-MD", "PartIII"): 3,
        ("BL-MD", "PartI"): 7, ("BL-MD", "PartII"): 8, ("FEMA5R", "Sch1"): 9, ("FEMA5R", "Sch2"): 13,
        ("FEMA5R", "Sch3"): 11, ("FEMA5R", "Sch4"): 16, ("FEMA5R", "Sch5"): 9}
FIRST = {("BL-MD", "PartII"): 8, ("KYC-2016", "AnnexII"): 2}    # runs that do not start at 1
# Old wording that is also live wording. Each was read against the source.
SAME_WORDS_OK = {
    "DEP-MD/old/15": "the sentence left paragraph 4.2 but is still live in 4.3",
    "DEP-MD/old/28": "amended by adding to the paragraph, so the old text is still in it",
    "FEMA5R/old/28": "replaced for SNRR accounts, still live for NRO accounts in Schedule 3",
}
NAV = ("FAQs of RBI Reporting Portals Home Notifications Master Directions New Act Notification "
       "Corrigendum Amended up to")                                # site furniture, not document text
words = lambda s: re.findall(r"[a-z]{3,}", s.lower())


def source_text(entry):
    path = ROOT / entry["file"]
    if path.suffix.lower() == ".pdf":
        import pymupdf
        return "\n".join(p.get_text() for p in pymupdf.open(path))
    return body_text(visible_text(path.read_text(encoding="utf-8", errors="replace")))


def main() -> int:
    chunks = [json.loads(x) for x in (ROOT / "corpus/chunks.jsonl").read_text(encoding="utf-8").splitlines()]
    report = json.loads((ROOT / "corpus/chunk_report.json").read_text(encoding="utf-8"))
    entries = {e["id"]: e for e in json.loads((ROOT / "corpus/manifest.json").read_text(encoding="utf-8"))
               if e.get("use_for_index", True)}
    failed = 0

    def check(name, bad, show=8):
        nonlocal failed
        failed += bool(bad)
        print(f"{'FAIL' if bad else 'pass'}  {name}" + (f": {len(bad)}" if bad else ""))
        for b in bad[:show]:
            print("        ", b)

    ids = Counter(c["id"] for c in chunks)
    check("every chunk ID is unique", [i for i, n in ids.items() if n > 1])
    cites = defaultdict(list)
    for c in chunks:
        if c["searchable"]:
            cites[c["citation"]].append(c["id"])
    check("every document has chunks", [d for d in entries if not any(c["doc"] == d for c in chunks)])
    check("no empty text or missing citation", [c["id"] for c in chunks if not c["text"].strip() or not c["citation"]])
    check(f"no searchable chunk over {HARD_LIMIT} characters",
          [f"{c['id']} {len(c['text'])}" for c in chunks if c["searchable"] and len(c["text"]) > HARD_LIMIT])

    gaps, seen = [], defaultdict(list)
    for c in chunks:
        for lab in c["labels"]:
            m = re.match(r"(\d+)", lab)
            if m and c["kind"] != "publication note":
                key = (c["doc"], c["id"].split("/")[1] if re.match(r"Part|Sch|Annex|Cover|Introduction", c["id"].split("/")[1]) else "")
                seen[key].append(int(m.group(1)))
    for key, nums in seen.items():
        if nums != sorted(nums):
            gaps.append(f"{key} out of order")
        # The first paragraph of a covering letter or introduction has no number.
        first = FIRST.get(key, 2 if key[1] in ("Cover", "Introduction") else 1)
        missing = set(range(first, max(nums) + 1)) - set(nums)
        if missing:
            gaps.append(f"{key} missing {sorted(missing)}")
    check("no gaps in paragraph numbers", gaps)
    check("every document runs to its last paragraph",
          [f"{k} ends at {max(seen.get(k, [0]))}, expected {n}" for k, n in LAST.items() if max(seen.get(k, [0])) != n])

    live = [c for c in chunks if c["status"] == "current"]
    check("no replaced wording announced inside a current chunk",
          [c["id"] for c in live if OLD_PHRASE.search(c["text"])])
    flat = lambda s: re.sub(r"\W+", " ", s).lower().strip()
    old = [c for c in chunks if c["kind"] == "replaced wording"]
    check("no replaced paragraph repeated in full in a current chunk",
          [f"{o['id']} in {c['id']}" for o in old if len(o["text"]) >= 40 and o["id"] not in SAME_WORDS_OK
           for c in live if c["doc"] == o["doc"] and flat(o["text"]) in flat(c["text"])])
    announced = sum(len(OLD_PHRASE.findall(t)) for r in report.values() for t in r["footnotes"].values())
    made = len(old)
    check("every footnote announcing old wording produced a chunk",
          [f"{announced} announced, {made} made"] if made < announced else [])
    check("replaced wording is linked to the paragraph it came from",
          [f"{o['id']} -> {o['replaced_by']}" for o in old if o["replaced_by"] not in ids])
    check("KYC-2016 is labelled superseded throughout",
          [c["id"] for c in chunks if c["doc"] == "KYC-2016" and c["status"] != "superseded"])
    check("no parser control characters left", [c["id"] for c in chunks if re.search(r"[\x00-\x09\x0b-\x1f]", c["text"])])

    lost = []
    for d, e in entries.items():
        src = Counter(words(source_text(e)))
        out = Counter()
        for c in chunks:
            if c["doc"] == d and c["kind"] != "replaced wording":
                out += Counter(words(c["text"]))
        for x in report[d]["not_in_chunks"]:
            out += Counter(words(x["text"]))
        for t in report[d]["footnotes"].values():
            out += Counter(words(t))
        missing, extra = src - out - Counter(words(NAV + " " + e["title"]) * 2), out - src
        total = sum(src.values())
        m, x = sum(missing.values()), sum(extra.values())
        print(f"      {d:11} {total:6} source words, {m} missing, {x} extra  {missing.most_common(6)}")
        if m > 0.005 * total and m > 15 or x > 0.005 * total and x > 15:
            lost.append(f"{d}: missing {missing.most_common(15)} extra {extra.most_common(15)}")
    check("source words all accounted for (within 0.5%)", lost)
    print(f"\n{len(chunks)} chunks, {sum(c['searchable'] for c in chunks)} searchable, {len(live)} current")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
