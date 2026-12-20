# Corpus

Eleven public RBI documents, retrieved 2026-12-19. Full URLs, dates and hashes are in [manifest.json](manifest.json). Rebuild or check for changes with `python scripts/fetch_corpus.py`.

| ID | Document | Number | Status |
|---|---|---|---|
| KYC | Commercial Banks, Know Your Customer Directions, 2025 | RBI/DOR/2025-26/169 | current |
| DEP-MD | Master Direction, Deposits and Accounts | FED MD No. 14/2015-16 | current |
| ROA-MD | Master Direction, Remittance of Assets | FED MD No. 13/2015-16 | current |
| BL-MD | Master Direction, Borrowing and Lending in Rupees with NRIs/PIOs | FED MD No. 6/2015-16 | current |
| INT | Commercial Banks, Interest Rate on Deposits Directions, 2025 | RBI/DOR/2025-26/153 | current |
| FEMA5R | FEM (Deposit) Regulations, 2016 | FEMA 5(R)/2016-RB | consolidated to 2026-06-29 |
| FEMA5R-A6 | FEM (Deposit) (Sixth Amendment) Regulations, 2026 | FEMA 5(R)(6)/2026-RB | as made |
| FEMA13R | FEM (Remittance of Assets) Regulations, 2016 | FEMA 13(R)/2016-RB | as made |
| FEMA14R | FEM (Manner of Receipt and Payment) Regulations, 2023 | FEMA 14(R)/2023-RB | consolidated to 2025-02-12 |
| FEMA14R-A1 | FEM (Manner of Receipt and Payment) (Amendment) Regulations, 2025 | FEMA 14(R)(1)/2025-RB | as made |
| KYC-2016 | Master Direction, Know Your Customer, 2016 | RBI/DBR/2015-16/18 | superseded |

**Status values.** *Current*: the live Master Direction or Directions. *Consolidated*: RBI's page merges amendments up to the stated date. *As made*: text as notified, with no statement that later amendments are merged. *Superseded*: kept only to test that old text gets flagged.

## Why HTML and not PDF

RBI's PDF host answers scripts with a bot-detection challenge, which this project does not bypass. The HTML pages carry the document text and are served normally. The manifest keeps each PDF link so anyone can check by hand. The one exception is FEMA 5(R), see gap 1.

## Known gaps and traps

1. **FEMA 5(R) comes from a hand-downloaded PDF.** The web page leaves out Schedules 1 to 7, which hold the detailed rules for NRE, FCNR(B), NRO and SNRR accounts. The PDF includes them, amended to 2026-06-29. The web copy is kept but not indexed. In the PDF, footnote markers run into the text ("31Schedule 5", "8Transfer from NRO account"), so they must be removed before indexing.
2. **Current documents contain old text.** DEP-MD has 25 footnote phrases of the kind "Prior to modification it read as". The FEMA5R PDF has 15. FEMA14R and ROA-MD have one each. These must be split out and labelled superseded before indexing.
3. **The 2016 KYC page does not say it was replaced.** It still reads as live. The repeal, for commercial banks, is in paragraph 80 of the 2025 Directions. Status has to come from our manifest, not from the page.
4. **INT contains an expired window.** Two footnotes withdraw rate restrictions "until August 31, 2026". That date has passed, and the copy retrieved here still carries the text.
5. **Two dates for one amendment.** FEMA 5(R)(6) is dated 2026-06-18 but comes into force on Gazette publication. RBI's notification list shows 2026-06-29.
6. **BL-MD names the 2000 rupee borrowing regulations (FEMA 4/2000-RB) as its base.** RBI's notification list shows later Borrowing and Lending Regulations, FEMA 3(R), amended in 2025 and 2026. Those are not in the corpus. How the two fit together is unresolved.

## Chunks

`scripts/chunk_corpus.py` writes two files. `scripts/check_chunks.py` tests them against the raw files.

- `chunks.jsonl`: one line per chunk, with its citation, status, heading, text, `lead_in`, footnotes and a `searchable` flag.
- `chunk_report.json`: parser warnings, the footnotes, and every heading or table of contents line left out of the chunks.

The reasons and known limits are in [the decision log](../docs/DECISIONS.md), entries 7 to 9, 14 and 20 to 23.

## Files that search reads

- `notices.json`: hand-written warnings for current paragraphs that contain expired relief.
- `acronyms.json`: full names for acronyms such as V-CIP, added only to the text that search reads.
