"""Split the corpus into citable chunks: corpus/raw -> corpus/chunks.jsonl

One chunk is one numbered legal paragraph. Long paragraphs split at sub-clauses.
Replaced wording, which RBI prints in footnotes, becomes separate chunks marked
"superseded". See docs/DECISIONS.md entries 7, 8, 9, 14 and 20 to 23.

Three steps:
  1. read_html / read_pdf turn a file into a flat list of blocks.
  2. Builder turns blocks into a tree: container > paragraph > clause.
  3. emit turns each paragraph tree into one or more chunks.

Usage: python scripts/chunk_corpus.py
"""
import json
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "corpus" / "chunks.jsonl"
REPORT = ROOT / "corpus" / "chunk_report.json"
MAX_CHARS = 1500     # a paragraph longer than this is split at its clauses
LEAD_CHARS = 300     # how much of a parent's opening line is repeated as context
MIN_OLD_CHARS = 40   # replaced fragments like "should" are kept but not searched

# Documents that number paragraphs 3.1, 4.8.1. The rest number 1, 2, 3.
DOTTED = {"DEP-MD", "ROA-MD", "BL-MD"}
# What the document calls its numbered units, for readable citations.
UNIT = {"FEMA5R": "regulation", "FEMA13R": "regulation", "FEMA14R": "regulation"}

REF = re.compile(r"\x01([^\x02]*)\x02")                 # footnote marker inside text
REF_TOKEN = re.compile(r"\s*(\d{1,3}|[ivx]+)\s*$")
OLD = re.compile(r"(?i)(?:prior\s+to\s+(?:its\s+|the\s+)?\w+[^.]{0,160}?|"
                 r"(?:deleted|shifted|substituted|earlier)[\w/ ]{0,40}?portion(?:\s+of)?\s*)"
                 r"\bread(?:s)?\s+(?:as|follows)(?:\s+follows|\s+under)?\s*[:,\-]*\s*")
AMEND_START = re.compile(r"(?i)\s*(inserted|substituted|amended|deleted|modified|added|prior)\b")


def clean(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


# ---------------------------------------------------------------- 1. readers

def layout_tables(html: str) -> set:
    """Indexes of tables that only lay out the page: they hold many paragraphs."""
    stack, found, n = [], set(), 0
    for m in re.finditer(r"(?i)<(/?)(table|p)\b", html):
        if m.group(2).lower() == "p":
            for t in stack:
                t[1] += not m.group(1)
        elif not m.group(1):
            stack.append([n, 0])
            n += 1
        elif stack:
            i, paras = stack.pop()
            if paras >= 10:
                found.add(i)
    return found | {i for i, paras in stack if paras >= 10}


class Html(HTMLParser):
    """Blocks: dict(kind=text|row|ol|/ol, text, head, foot, li)."""
    BLOCK = {"p", "li", "h1", "h2", "h3", "h4", "div"}

    def __init__(self, layout):
        super().__init__(convert_charrefs=True)
        self.layout, self.tables, self.open = layout, 0, []
        self.blocks, self.buf, self.sup = [], "", None
        self.cls, self.li, self.skip = "", False, 0
        self.started, self.in_title, self.depth, self.cells = False, False, 0, []

    def flush(self):
        text = clean(self.buf)
        self.buf = ""
        if text and self.started:
            self.blocks.append(dict(kind="text", text=text, li=self.li,
                                    head="head" in self.cls.split(),
                                    foot="footnote" in self.cls))
            self.li = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get("class") or ""
        if tag in ("script", "style"):
            self.skip += 1
        elif tag == "td" and "tableheader" in cls:      # document title cell
            self.blocks, self.buf, self.started, self.in_title = [], "", False, True
            self.depth = 0
        elif tag == "table":
            data = self.started and self.tables not in self.layout
            self.tables += 1
            self.open.append(data)
            if self.depth == 0:
                self.flush()
            self.depth += data
        elif tag == "tr" and self.depth == 1:
            self.cells, self.buf = [], ""
        elif tag == "sup":
            self.sup = ""
        elif tag == "br":
            self.buf += " "
        elif self.depth:
            self.buf += " "
        elif tag in self.BLOCK:
            self.flush()
            self.cls = cls
            if tag == "li":
                self.li = True
        elif tag == "ol":
            self.flush()
            self.blocks.append(dict(kind="ol", type=a.get("type") or "1",
                                    start=int(a.get("start") or 1)))

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip -= 1
        elif tag == "td" and self.in_title:
            self.in_title, self.started, self.buf = False, True, ""
        elif tag == "sup" and self.sup is not None:
            m = REF_TOKEN.match(self.sup)
            self.buf += f"\x01{m.group(1)}\x02" if m else self.sup
            self.sup = None
        elif tag == "table":
            if self.open and self.open.pop():
                self.depth -= 1
                if self.depth == 0:
                    self.buf = ""
                    self.blocks.append(dict(kind="/table"))
            elif self.depth == 0:
                self.flush()
        elif self.depth:
            if tag in ("td", "th") and self.depth == 1:
                self.cells.append(clean(self.buf))
                self.buf = ""
            elif tag == "tr" and self.depth == 1 and any(self.cells):
                self.blocks.append(dict(kind="row", text=" | ".join(self.cells),
                                        li=False, head=False, foot=False))
                self.cells = []
        elif tag in self.BLOCK:
            self.flush()
            self.cls = ""
        elif tag == "ol":
            self.flush()
            self.blocks.append(dict(kind="/ol"))

    def handle_data(self, data):
        if self.skip:
            return
        if self.sup is not None:
            self.sup += data
        else:
            self.buf += data


def read_html(path: Path):
    """Return (body blocks, {footnote number: text})."""
    source = path.read_text(encoding="utf-8", errors="replace")
    p = Html(layout_tables(source))
    p.feed(source)
    p.flush()
    blocks = []
    for b in p.blocks:                                  # stop at the archive menu
        if b["kind"] == "text" and re.fullmatch(r"20\d\d", b["text"]):
            break
        blocks.append(b)
    while blocks and blocks[-1]["kind"] in ("ol", "/ol") :
        blocks.pop()
    cut = next((i for i, b in enumerate(blocks) if b.get("foot")), len(blocks))
    notes, cur = {}, None
    for b in blocks[cut:]:
        if b["kind"] not in ("text", "row"):
            continue
        m = REF.match(b["text"])
        if m:
            cur = m.group(1)
            notes[cur] = clean(b["text"][m.end():])
        elif cur:
            notes[cur] += " " + b["text"]
        else:
            notes["*"] = clean(notes.get("*", "") + " " + b["text"])
    return blocks[:cut], notes


def read_pdf(path: Path):
    import pymupdf
    blocks, notes, cur = [], {}, None
    new_para = re.compile(r"\s*(\d+[A-Z]?\.|[a-z]{1,5}\)|\d+\)|[A-Za-z]\)|[a-z]{1,4}\.\s|"
                          r"SCHEDULE\b|Provided\b|Note\b|Explanation\b|NOTE\b)")
    for page in pymupdf.open(path):
        lines = []
        for blk in page.get_text("dict")["blocks"]:
            for ln in blk.get("lines", []):
                text = "".join(
                    f"\x01{s['text'].strip()}\x02" if s["size"] <= 7 and s["text"].strip().isdigit()
                    else s["text"] for s in ln["spans"])
                if text.strip():
                    x, y = ln["bbox"][0], ln["bbox"][1]
                    bold = any(s["flags"] & 16 and s["size"] > 7 for s in ln["spans"])
                    if lines and abs(lines[-1][1] - y) < 3:
                        lines[-1][2] += " " + text      # marker and text share a line
                    else:
                        lines.append([x, y, text, bold])
        in_notes, prev_y, gap = False, None, 17.5
        for x, y, text, bold in lines:
            m = REF.match(text.strip())
            if m and AMEND_START.match(text.strip()[m.end():]):
                in_notes, cur = True, m.group(1)
                notes[cur] = clean(text.strip()[m.end():])
                continue
            if in_notes:
                notes[cur] += " " + clean(text)
                continue
            bare = REF.sub("", text)
            step = None if prev_y is None else y - prev_y
            prev_y = y
            start = (not blocks or blocks[-1]["head"] != bold or new_para.match(bare)
                     or (step is not None and step > gap + 5))
            if start:
                blocks.append(dict(kind="text", text=clean(text), li=False, head=bold, foot=False))
            else:
                last = blocks[-1]["text"]
                blocks[-1]["text"] = last + ("" if last.endswith("-") else " ") + clean(text)
    return blocks, notes


# ------------------------------------------------------------------- 2. tree

ROMAN = {"i": 1, "v": 5, "x": 10, "l": 50, "c": 100}


def roman(s: str):
    if not s or any(c not in ROMAN for c in s):
        return None
    total = 0
    for a, b in zip(s, s[1:] + " "):
        total += -ROMAN[a] if ROMAN.get(b, 0) > ROMAN[a] else ROMAN[a]
    return total if to_roman(total) == s else None


def to_roman(n: int) -> str:
    out = ""
    for v, s in ((100, "c"), (90, "xc"), (50, "l"), (40, "xl"), (10, "x"), (9, "ix"),
                 (5, "v"), (4, "iv"), (1, "i")):
        while n >= v:
            out, n = out + s, n - v
    return out


def readings(tok: str):
    """Ways to read a clause marker: (kind, value, is_insert). "i" is roman 1 or letter 9."""
    if tok.isdigit():
        return [("1", int(tok), False)]
    case, low, out = ("a" if tok.islower() else "A"), tok.lower(), []
    if roman(low):
        out.append((case + "r", roman(low), False))
    if len(low) == 1:
        out.append((case, ord(low) - 96, False))
    if len(low) > 1 and roman(low[:-1]) and not roman(low):      # (via), (viia)
        out.append((case + "r", roman(low[:-1]) + (ord(low[-1]) - 96) / 100, True))
    if len(low) == 2 and not out:                                  # (ab)
        out.append((case, ord(low[0]) - 96 + (ord(low[1]) - 96) / 100, True))
    return out


MARK = re.compile(r"(?:\((?P<b>\d{1,2}|[A-Za-z]{1,6})\)|(?P<c>\d{1,2}|[A-Za-z]{1,5})\)|"
                  r"(?P<d>[a-z]{1,5}|[A-Z])\.(?=\s))\s*")


class Node:
    def __init__(self, label, marker=""):
        self.label, self.marker = label, marker
        self.items = []                       # str or Node, in reading order

    def lines(self):
        first = True
        for it in self.items:
            if isinstance(it, Node):
                yield from it.lines()
            else:
                yield (self.marker + " " + it).strip() if first and self.marker else it
            first = False
        if not self.items and self.marker:
            yield self.marker

    def labels(self):
        out = [self.label]
        for it in self.items:
            if isinstance(it, Node):
                out += it.labels()
        return out


class Para(Node):
    def __init__(self, num, container, chapter, section, kind):
        super().__init__(num)
        self.container, self.chapter, self.section, self.kind = container, chapter, section, kind


class Builder:
    def __init__(self, doc):
        self.doc, self.paras, self.dropped, self.warn = doc, [], [], []
        self.container = self.chapter = self.section = ""
        self.kind = "body"
        self.counter = {}                     # last paragraph number per container
        self.titles = {}                      # (container, number) -> heading text
        self.para, self.stack, self.ols = None, [], []
        self.pending_contents = False

    def new_para(self, num):
        self.para = Para(num, self.container, self.chapter, self.parent_titles(num), self.kind)
        self.paras.append(self.para)
        self.stack, self.ols = [], []

    def parent_titles(self, num):
        parts, out = num.split("."), [self.section] if self.section else []
        for i in range(1, len(parts)):
            t = self.titles.get((self.container, ".".join(parts[:i])))
            if t:
                out.append(t)
        return " > ".join(out)

    def node(self):
        return self.stack[-1][3] if self.stack else self.para

    def add_text(self, text):
        if self.para is None:
            self.new_para("")
        self.node().items.append(text)

    def child(self, delim, kind, value, tok, marker, parent):
        label = f"{parent.label}({tok})"
        seen = [it.label for it in parent.items if isinstance(it, Node)]
        if label in seen:                     # a list that restarts in one paragraph
            n = 2 + sum(s.startswith(label + "[list ") for s in seen)
            label = f"{label}[list {n}]"
            self.warn.append(f"repeated clause {label} in {self.container} {self.para.label}".strip())
        node = Node(label, marker)
        parent.items.append(node)
        self.stack.append((delim, kind, value, node))

    def explicit(self, delim, tok, marker, head=False):
        floor = self.ols[-1][0] + 1 if self.ols else 0
        options = readings(tok)
        for tolerance in (1, 3):
            for i in range(len(self.stack) - 1, floor - 1, -1):
                d, k, v, _ = self.stack[i]
                for kind, value, _ins in options:
                    if d == delim and k == kind and 0 < value - v <= tolerance:
                        if value - v > 1:
                            self.warn.append(f"gap before ({tok}) in {self.container} {self.para.label}")
                        del self.stack[i:]
                        self.child(delim, kind, value, tok, marker, self.node())
                        return
        # RBI mixes "(a)" and "b)" in one list. Accept that only for the exact next value.
        for i in range(len(self.stack) - 1, floor - 1, -1):
            d, k, v, _ = self.stack[i]
            for kind, value, _ins in options:
                if {d, delim} == {"b", "c"} and k == kind and value == v + 1:
                    del self.stack[i:]
                    self.child(delim, kind, value, tok, marker, self.node())
                    return
        if head and delim == "b":             # a bold "(a) Title" starts a top-level clause
            self.stack = []
        kind, value, _ = next((o for o in options if o[1] == 1), options[0])
        if value != 1:
            self.warn.append(f"({tok}) has no earlier sibling in {self.container} {self.para.label}")
        # A fresh "(1)" list cannot sit inside a list of the same style.
        same = [i for i in range(floor, len(self.stack)) if self.stack[i][:2] == (delim, kind)]
        if same:
            del self.stack[same[0]:]
        self.child(delim, kind, value, tok, marker, self.node())

    def number(self, text):
        """Paragraph number at the start of text, or None."""
        last = self.counter.get(self.container, (0, ""))
        if self.doc in DOTTED:
            m = re.match(r"(\d{1,2}(?:\.\d{1,2})+)\.?(?=\s|$|[^\d.%])", text)
            if m:
                top = int(m.group(1).split(".")[0])
                if last[0] <= top <= last[0] + 1:
                    return m.group(1), (top, ""), text[m.end():].strip()
        m = re.match(r"(\d{1,3})([A-Z]{0,2})\.(?!\d)\s*", text)
        if m and (int(m.group(1)), m.group(2)) > last and int(m.group(1)) <= last[0] + 4:
            n = int(m.group(1))
            if last[0] and n > last[0] + 1:
                self.warn.append(f"paragraph number jumps {last[0]} to {n} in {self.container or 'main'}")
            return m.group(1) + m.group(2), (n, m.group(2)), text[m.end():].strip()
        return None

    def run(self, blocks):
        i = 0
        while i < len(blocks):
            b = blocks[i]
            following = next((x for x in blocks[i + 1:] if x["kind"] in ("text", "row")), None)
            self.step(b, following)
            i += 1
        return self

    def step(self, b, following):
        kind = b["kind"]
        if kind == "/table":
            self.pending_contents = False
            return
        if kind == "ol":
            if self.para is None:
                self.new_para("")
            self.ols.append([len(self.stack), b["type"], b["start"] - 1])
            return
        if kind == "/ol":
            if self.ols:
                del self.stack[self.ols.pop()[0]:]
            return

        raw = b["text"]
        text = clean(REF.sub("", raw))
        lead = "".join(m.group(0) for m in REF.finditer(raw[:len(raw) - len(REF.sub("", raw)) + 40])
                       if not clean(REF.sub("", raw[:m.start()])))

        if kind == "row":
            if self.pending_contents:
                self.dropped.append(("contents table", text))
            elif re.match(r"(?i)(table of )?contents\b|(part i$)|sr\. no\.? \| contents", text) \
                    and not self.counter.get(self.container):
                self.pending_contents = True
                self.dropped.append(("contents table", text))
            else:
                self.add_text(raw)
            return
        if re.fullmatch(r"(?i)\W*(index|table of contents|contents)\W*", text):
            self.pending_contents = True
            self.dropped.append(("contents heading", text))
            return
        if re.match(r"(?i)yours faithfully", text) or re.match(
                r"\([^)]{4,60}\)\s*(chief general manager|principal|deputy)", text, re.I):
            self.dropped.append(("signature", text))
            if re.match(r"(?i)yours faithfully", text):           # covering letter ends
                for p in self.paras:
                    p.kind, p.container = "cover letter", "Covering letter"
                self.counter, self.titles = {}, {}
                self.container = self.section = ""
                self.para = None
            elif self.doc.startswith("FEMA"):
                self.kind, self.container, self.para = "publication note", "Publication note", None
            return
        if self.para is None and not self.counter and re.match(
                r"(?i)(RBI/|(notification )?no\. FEMA|reserve bank of india \(?foreign|to,?$|to, all|"
                r"all authorised dealer|madam|previous versions|(january|february|march|april|may|"
                r"june|july|august|september|october|november|december) \d)", text):
            self.dropped.append(("document header", text))
            return

        if re.match(r"(?i)foot ?note\s*:", text):
            self.kind, self.container, self.para = "publication note", "Publication note", None
            return self.add_text(raw)
        if re.fullmatch(r"(?i)notes?\s*:?", text) and self.para is not None:
            node = Node(f"{self.para.label} Note".strip())
            node.items.append(raw)
            self.para.items.append(node)
            self.stack = [("note", "note", 1, node)]
            return

        # Containers: numbering restarts inside these.
        m = re.match(r"(?i)(appendix)\b", text) if b["head"] else None
        if m:
            self.kind, self.container, self.section, self.para = "appendix", "Appendix", "", None
            self.chapter = ""
            return self.dropped.append(("heading", text))
        m = re.match(r"(?i)(schedule|annex)\s*[-\u2013]?\s*(\d+|[IVX]+)\b", text)
        if m and (b["head"] or raw.startswith("\x01")) and len(text) < 400:
            self.container, self.kind = f"{m.group(1).title()} {m.group(2)}", "body"
            self.section, self.para, self.chapter = clean(text[m.end():]), None, ""
            self.note_refs(lead)
            return self.dropped.append(("heading", text))
        m = re.match(r"(?i)part\s+([IVX]+)\b\s*[-\u2013]?\s*", text)
        if m and len(text) < 160 and (b["head"] or raw.startswith("\x01")):
            if self.doc in DOTTED:
                self.container = f"Part {m.group(1).upper()}"
                if self.doc == "BL-MD":                        # numbering runs on across Parts
                    prev = [v for k, v in self.counter.items() if k.startswith("Part")]
                    self.counter[self.container] = max(prev, default=(0, ""))
            self.section, self.para = text, None
            self.note_refs(lead)
            return self.dropped.append(("heading", text))
        m = re.match(r"(?i)chapter\s+([IVX]+)\b", text)
        if m and b["head"]:
            if m.group(1).upper() == "I" and any(p.label for p in self.paras):
                for p in self.paras:              # the introduction numbers its own paragraphs
                    p.container = "Introduction"
                self.counter = {}
            self.container, self.section, self.para, self.chapter = "", "", None, text
            return self.dropped.append(("heading", text))

        num = None if b["li"] else self.number(text)
        if num:
            label, state, rest = num
            if self.para is None or self.para.label != label:
                self.counter[self.container] = state
                self.new_para(label)
            if b["head"] or (len(rest) <= 90 and not rest.endswith(";")):
                self.titles[(self.container, label)] = f"{label}. {rest}"
            self.para.bare_head = b["head"]
            m = MARK.match(rest)
            if m and readings(m.group("b") or m.group("c") or m.group("d")):
                self.mark(m, rest, raw)
            else:
                refs = REF.findall(raw)
                self.node().items.append(self.with_refs(raw, label, rest, refs))
            return

        if b["head"] and following and (following.get("head") or (
                following["kind"] == "text" and self.number(clean(REF.sub("", following["text"]))))):
            # A heading followed by a numbered paragraph is a section title. Keep it out
            # of the paragraph before it.
            m = MARK.match(text)
            sibling = m and m.group("d") and any(
                d == "d" and (k, v + 1) in [o[:2] for o in readings(m.group("d"))]
                for d, k, v, _ in self.stack)
            if not m or (text[0].isupper() and not sibling):
                self.section, self.para = text, None
                self.note_refs(lead)
                return self.dropped.append(("heading", text))
        if b["head"] and self.para is None:
            self.section = text
            self.note_refs(lead)
            return self.dropped.append(("heading", text))

        if b["li"] and self.ols:
            base, typ, n = self.ols[-1]
            self.ols[-1][2] = n = n + 1
            del self.stack[base:]
            tok = {"a": chr(96 + n) if n <= 26 else f"a{chr(70 + n)}", "i": to_roman(n),
                   "A": chr(64 + min(n, 26)), "I": to_roman(n).upper()}.get(typ, str(n))
            self.child("ol", typ, n, tok, f"({tok})", self.node())
            self.node().items.append(raw)
            return
        m = MARK.match(text)
        if m and self.para is not None or m and self.container:
            tok = m.group("b") or m.group("c") or m.group("d")
            if readings(tok):
                if self.para is None:
                    self.new_para("")
                self.mark(m, text, raw, b["head"])
                return
        self.add_text(raw)

    def note_refs(self, lead):
        """Footnotes attached to a heading: keep them for the next paragraph."""
        self.carry = getattr(self, "carry", []) + REF.findall(lead)

    def mark(self, m, text, raw, head=False):
        tok = m.group("b") or m.group("c") or m.group("d")
        delim = "b" if m.group("b") else "c" if m.group("c") else "d"
        self.explicit(delim, tok, f"({tok})", head)
        self.node().items.append(self.with_refs(raw, m.group(0), text[m.end():].strip(),
                                                REF.findall(raw)))

    @staticmethod
    def with_refs(raw, marker, rest, refs):
        """Body text after its marker, with footnote markers still in place."""
        pos, want = 0, len(re.sub(r"\s", "", rest))
        for pos in range(len(raw) + 1):       # longest tail that holds exactly `rest`
            if len(re.sub(r"\s", "", REF.sub("", raw[pos:]))) == want and not (
                    pos and raw.rfind("\x01", 0, pos) > raw.rfind("\x02", 0, pos)):
                break
        tail = raw[pos:]
        missing = [r for r in refs if f"\x01{r}\x02" not in tail]
        return "".join(f"\x01{r}\x02" for r in missing) + clean(tail)


# ------------------------------------------------------------------- 3. emit

def size(node):
    return sum(len(REF.sub("", x)) + 1 for x in node.lines())


def split(node, leads):
    """Yield (labels, lines, leads). Labels are the clauses the piece covers."""
    if size(node) <= MAX_CHARS or len(node.items) <= 1:
        yield node.labels(), list(node.lines()), leads
        return
    group, labels, used, first = [], [], 0, True
    opening = next((i for i in node.items if isinstance(i, str)), "")
    opening = clean(REF.sub("", (node.marker + " " + opening)))
    if len(opening) > LEAD_CHARS:
        opening = opening[:LEAD_CHARS].rsplit(" ", 1)[0] + " [...]"
    inner = leads + ([opening] if opening else [])
    for it in node.items:
        lines = list(it.lines()) if isinstance(it, Node) else \
            [(node.marker + " " + it).strip() if first and node.marker else it]
        names = it.labels() if isinstance(it, Node) else ([node.label] if first else [])
        n = sum(len(REF.sub("", x)) + 1 for x in lines)
        if group and used + n > MAX_CHARS:
            yield labels or [node.label + " (continued)"], group, leads if node.label in labels else inner
            group, labels, used = [], [], 0
        if isinstance(it, Node) and n > MAX_CHARS:
            yield from split(it, inner)
        else:
            group, labels, used = group + lines, labels + names, used + n
        first = False
    if group:
        yield labels or [node.label + " (continued)"], group, leads if node.label in labels else inner


def short(container):
    return container.replace("Schedule ", "Sch").replace("Part ", "Part").replace("Annex ", "Annex") \
        .replace("Covering letter", "Cover").replace("Publication note", "Note")


def emit(entry, builder, notes):
    doc, base = entry["id"], {"doc": entry["id"], "doc_title": entry["title"],
                              "doc_number": entry["number"], "doc_status": entry["status"],
                              "retrieved": entry["retrieved"], "url": entry["page_url"]}
    chunks, used_ids, home = [], Counter(), {}
    for p in builder.paras:
        refs_in_para = REF.findall("".join(p.lines()))
        body = clean(REF.sub("", " ".join(p.lines())))
        title_only = (getattr(p, "bare_head", False) and len(p.items) == 1 and
                      any(q is not p and q.container == p.container and
                          q.label.startswith(p.label + ".") for q in builder.paras))
        if title_only:
            builder.dropped.append(("heading", f"{p.label}. {body}"))
            for r in refs_in_para:
                home.setdefault(r, None)
            continue
        unit = UNIT.get(doc, "paragraph")
        if p.container:
            unit = "paragraph"
        for labels, lines, leads in split(p, []):
            first, last = labels[0], labels[-1]
            # cite the outermost clauses the piece spans
            depth = min(x.count("(") for x in labels)
            tops = [x for x in labels if x.count("(") == depth]
            span = tops[0] if len(tops) == 1 else f"{tops[0]} to {tops[-1]}"
            refs = [r for ln in lines for r in REF.findall(ln)]
            text = "\n".join(
                clean(REF.sub(lambda m: f" [Note {m.group(1)}] " if m.group(1) not in notes else "", ln))
                for ln in lines)
            text = re.sub(r" +([.,;:])", r"\1", text)
            cid = "/".join(x for x in (doc, short(p.container), span.replace(" to ", "-")
                                       .replace(" (continued)", "+")) if x)
            if not span:
                cid += "/intro" if p.kind == "body" else ""
            used_ids[cid] += 1
            if used_ids[cid] > 1:
                cid += f"~{used_ids[cid]}"
            # A clause number used twice in one paragraph cannot be cited on its own.
            cite = f"{p.label} (clause numbering repeats in the source)" if "[list" in span else span
            where = ", ".join(x for x in (
                p.container, f"{unit} {cite}" if cite else (p.section[:80] if not p.container else "")) if x)
            stripped = re.sub(r"[\W_]", "", re.sub(r"\[\*+\]|\[?Deleted\]?|The SNRR$", "", text, flags=re.I))
            deleted = not stripped
            status = "superseded" if entry["status"] == "superseded" else \
                "deleted" if deleted else "current"
            chunk = {"id": cid, **base, "status": status, "kind": p.kind,
                     "citation": f"{entry['number']}, {where}" if where else entry["number"],
                     "chapter": p.chapter, "section": p.section, "labels": labels,
                     "lead_in": leads, "text": text if re.search(r"\w|\*", text) else "[No text]",
                     "searchable": p.kind == "body" and not deleted,
                     "footnotes": [{"n": r, "text": amend_note(notes[r])} for r in refs if r in notes]}
            chunks.append(chunk)
            for r in refs:
                home.setdefault(r, cid)
                if home[r] is None:
                    home[r] = cid
    for n, note in notes.items():
        m = OLD.search(note)
        if not m:
            continue
        old = re.sub(r" +([.,;:])", r"\1", clean(REF.sub("", note[m.end():]))).strip("\u201c\u201d\"' ")
        target, parts = home.get(n), [""]
        for sentence in re.split(r"(?<=[.;:]) ", old):      # long old wording: cut at sentences
            if parts[-1] and len(parts[-1]) + len(sentence) > MAX_CHARS:
                parts.append("")
            parts[-1] = clean(parts[-1] + " " + sentence)
        for i, old in enumerate(parts, 1):
            chunks.append({"id": f"{doc}/old/{n}" + (f"/{i}" if len(parts) > 1 else ""), **base, "status": "superseded", "kind": "replaced wording",
                           "citation": f"{entry['number']}, footnote {n} (replaced wording)",
                           "chapter": "", "section": "", "labels": [], "lead_in": [],
                           "text": old, "amended_by": amend_note(note), "replaced_by": target,
                           "searchable": len(old) >= MIN_OLD_CHARS, "footnotes": []})
    return chunks


def amend_note(note):
    m = OLD.search(note)
    return clean(note[:m.start()] if m else note)


def main() -> int:
    manifest = json.loads((ROOT / "corpus" / "manifest.json").read_text(encoding="utf-8"))
    latest = {}
    for e in manifest:
        if e.get("use_for_index", True):
            latest[e["id"]] = e               # newest retrieval is listed last
    out, report = [], {}
    for doc, entry in latest.items():
        path = ROOT / entry["file"]
        blocks, notes = read_pdf(path) if path.suffix.lower() == ".pdf" else read_html(path)
        builder = Builder(doc).run(blocks)
        chunks = emit(entry, builder, notes)
        out += chunks
        report[doc] = {"chunks": len(chunks), "warnings": builder.warn,
                       "not_in_chunks": [{"why": w, "text": REF.sub("", t)} for w, t in builder.dropped],
                       "footnotes": notes}
        c = Counter(x["status"] for x in chunks)
        print(f"{doc:11} {len(chunks):4} chunks  {dict(c)}  warnings {len(builder.warn)}")
    with OUT.open("w", encoding="utf-8", newline="\n") as f:
        for c in out:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    REPORT.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"total {len(out)} -> {OUT.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
