"""Download the approved corpus from rbi.org.in and record provenance.

RBI updates Master Directions in place at the same URL, so every file is stored
with its retrieval date and SHA-256. Re-running never overwrites an older copy:
if the document changed, a new dated file is added and the manifest keeps both.

We store the HTML page, not the PDF. The PDF host (rbidocs.rbi.org.in) answers
scripts with a bot-detection challenge, which we do not bypass. The HTML pages
carry the document text and are served normally. PDF links are kept in the
manifest so a reader can check the text against the official file by hand.

Usage: python scripts/fetch_corpus.py
"""
import datetime as dt
import hashlib
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "corpus" / "raw"
MANIFEST = ROOT / "corpus" / "manifest.json"

PAGES = "https://www.rbi.org.in/Scripts/"
FILES = "https://rbidocs.rbi.org.in/rdocs/notification/PDFs/"

# id, title, number, status, landing page, pdf
SOURCES = [
    ("KYC", "Reserve Bank of India (Commercial Banks - Know Your Customer) Directions, 2025",
     "RBI/DOR/2025-26/169", "current", "BS_ViewMasDirections.aspx?id=13141", "169MD.PDF"),
    ("DEP-MD", "Master Direction - Deposits and Accounts",
     "FED Master Direction No. 14/2015-16", "current", "BS_ViewMasDirections.aspx?id=10198",
     "09MDD593B2F2D48648C8AB3D37625C9F245D.PDF"),
    ("ROA-MD", "Master Direction - Remittance of Assets",
     "FED Master Direction No. 13/2015-16", "current", "BS_ViewMasDirections.aspx?id=10197",
     "08MDROA112016989330DF1FF9494784DAC32B488E6AE4.PDF"),
    ("BL-MD", "Master Direction - Borrowing and Lending transactions in Indian Rupee between "
     "Persons Resident in India and Non-Resident Indians/ Persons of Indian Origin",
     "FED Master Direction No. 6/2015-16", "current", "BS_ViewMasDirections.aspx?id=10191",
     "02MD787706E669D641C090B415DBE22DEE29.PDF"),
    ("INT", "Reserve Bank of India (Commercial Banks - Interest Rate on Deposits) Directions, 2025",
     "RBI/DOR/2025-26/153", "current", "BS_ViewMasDirections.aspx?id=13157", "153MD.PDF"),
    # consolidated: RBI's page merges later amendments, up to the date it states.
    # as_made: text as notified. The page does not say amendments are merged in.
    ("FEMA5R", "Foreign Exchange Management (Deposit) Regulations, 2016",
     "FEMA 5(R)/2016-RB", "consolidated", "NotificationUser.aspx?Id=10325&Mode=0",
     "NOTINO5(R)DE2833D3DFA8415BA5B586CFA3D4A946.PDF"),
    ("FEMA5R-A6", "Foreign Exchange Management (Deposit) (Sixth Amendment) Regulations, 2026",
     "FEMA 5(R)(6)/2026-RB", "as_made", "BS_FemaNotifications.aspx?Id=13553",
     "EFEMA5R29062026E3BFC156720D4B4A8E338E7CAFEE6D1B.PDF"),
    ("FEMA13R", "Foreign Exchange Management (Remittance of Assets) Regulations, 2016",
     "FEMA 13(R)/2016-RB", "as_made", "NotificationUser.aspx?Id=10326&Mode=0",
     "NOTINO13(R)9549F48BFAF549C59820BF971FC2888E.PDF"),
    ("FEMA14R", "Foreign Exchange Management (Manner of Receipt and Payment) Regulations, 2023",
     "FEMA 14(R)/2023-RB", "consolidated", "NotificationUser.aspx?Id=12579&Mode=0",
     "FEMA14R952AB1118F28466C951910A7D957C382.PDF"),
    ("FEMA14R-A1", "Foreign Exchange Management (Manner of Receipt and Payment) (Amendment) "
     "Regulations, 2025", "FEMA 14(R)(1)/2025-RB", "as_made",
     "BS_FemaNotifications.aspx?Id=12779",
     "FEMA14R(1)12022025937F223E951C4B17A572909928D39D35.PDF"),
    ("KYC-2016", "Master Direction - Know Your Customer (KYC) Direction, 2016",
     "RBI/DBR/2015-16/18", "superseded", "BS_ViewMasDirections.aspx?id=11566",
     "MD18KYCF6E92C82E1E1419D87323E3869BC9F13.PDF"),
]


def fetch(url: str) -> bytes:
    req = urllib.request.Request(urllib.parse.quote(url, safe=":/?&=%"),
                                 headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def visible_text(page: str) -> str:
    page = re.sub(r"(?is)<(script|style).*?</\1>", " ", page)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page))).strip()


def body_text(text: str) -> str:
    """Document text without the site header, archive menu and footer.

    RBI serves slightly different page templates from request to request, so
    hashing the whole page reports changes where the document has none.
    """
    start = text.rindex("FAQs of RBI Reporting Portals Home")
    end = text.rindex("Back to previous page")
    body = text[start:end]
    menu = re.search(r"\b20\d\d(?: 20\d\d){5,} Archives|\b20\d\d All Months", body)
    if not menu:
        raise ValueError("page layout changed: archive menu not found")
    return body[:menu.start()].strip()


def squash(s: str) -> str:
    """Letters and digits only, so dash and spacing variants still match."""
    return re.sub(r"[^a-z0-9]", "", s.lower())


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    entries = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else []
    # Files added by hand have a file_sha256 instead and are left alone.
    known = {(e["id"], e["text_sha256"]) for e in entries if "text_sha256" in e}
    today = dt.date.today().isoformat()
    failed = 0
    for sid, title, number, status, page, pdf in SOURCES:
        url = PAGES + page
        try:
            data = fetch(url)
            text = body_text(visible_text(data.decode("utf-8", errors="replace")))
            # A challenge or error page also returns HTTP 200, so check identity.
            if squash(number) not in squash(text) or squash(title) not in squash(text):
                raise ValueError("page does not contain the expected title and number")
        except Exception as exc:
            failed += 1
            print(f"FAIL  {sid}: {exc}")
            continue
        # Lowercased because the templates disagree on "KB" and "kb".
        sha = hashlib.sha256(text.lower().encode("utf-8")).hexdigest()
        if (sid, sha) in known:
            print(f"same  {sid}")
            continue
        path = RAW / f"{sid}_{today}.html"
        if path.exists():
            path = RAW / f"{sid}_{today}_{sha[:8]}.html"
        path.write_bytes(data)
        entries.append({
            "id": sid, "title": title, "number": number, "status": status,
            "page_url": url, "pdf_url": FILES + pdf, "retrieved": today,
            "file": path.relative_to(ROOT).as_posix(), "text_chars": len(text), "text_sha256": sha,
        })
        print(f"new   {sid}: {len(text):,} characters of text")
        time.sleep(1)
    MANIFEST.write_text(json.dumps(entries, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
