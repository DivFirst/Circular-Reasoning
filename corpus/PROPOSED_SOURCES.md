# Proposed corpus (approved 2026-12-19, kept as a record)

For what was retrieved, corrected statuses and known gaps, see [README.md](README.md).

Checked against the live rbi.org.in site on 2026-12-19. Titles, numbers and dates below are as the RBI pages show them. Anything not opened directly is marked.

## Tier 1: core (propose to download)

| ID | Document | Number | Last updated (per RBI page) | Page | PDF |
|---|---|---|---|---|---|
| KYC | Reserve Bank of India (Commercial Banks – Know Your Customer) Directions, 2025 | RBI/DOR/2025-26/169; DOR.AML.REC.No.88/14.01.002/2025-26 | Issued 2025-11-28; updated as on 2026-11-27 | https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=13141 | https://rbidocs.rbi.org.in/rdocs/notification/PDFs/169MD.PDF |
| DEP-MD | Master Direction - Deposits and Accounts (FEMA) | RBI/FED/2015-16/9; FED MD No. 14/2015-16 | Updated as on 2026-09-02 | https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=10198 | https://rbidocs.rbi.org.in/rdocs/notification/PDFs/09MDD593B2F2D48648C8AB3D37625C9F245D.PDF |
| ROA-MD | Master Direction - Remittance of Assets | RBI/FED/2015-16/8; FED MD No. 13/2015-16 | Updated as on 2026-06-29 | https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=10197 | https://rbidocs.rbi.org.in/rdocs/notification/PDFs/08MDROA112016989330DF1FF9494784DAC32B488E6AE4.PDF |
| BL-MD | Master Direction – Borrowing and Lending transactions in Indian Rupee between Persons Resident in India and NRIs/PIOs | RBI/FED/2015-16/2; FED MD No. 6/2015-16 | Updated as on 2026-09-08 | https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=10191 | https://rbidocs.rbi.org.in/rdocs/notification/PDFs/02MD787706E669D641C090B415DBE22DEE29.PDF |
| INT | Reserve Bank of India (Commercial Banks – Interest Rate on Deposits) Directions, 2025 (Ch IV NRE/NRO, Ch V FCNR(B)) | RBI/DOR/2025-26/153 | Updated as on 2026-10-01 | https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=13157 | https://rbidocs.rbi.org.in/rdocs/notification/PDFs/153MD.PDF |

## Tier 2: underlying regulations (propose to download; needed for citation depth and amendment tracking)

| ID | Document | Number | Page |
|---|---|---|---|
| FEMA5R | FEM (Deposit) Regulations, 2016 (base text, not yet opened) | FEMA 5(R)/2016-RB | https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=10325&Mode=0 |
| FEMA5R-A6 | FEM (Deposit) (Sixth Amendment) Regulations, 2026 | FEMA 5(R)(6)/2026-RB | https://www.rbi.org.in/Scripts/BS_FemaNotifications.aspx?Id=13553 |
| FEMA13R | FEM (Remittance of Assets) Regulations, 2016 (base text, not yet opened) | FEMA 13(R)/2016-RB | https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=10326&Mode=0 |
| FEMA14R | FEM (Manner of Receipt and Payment) Regulations, 2023 (not yet opened) and First Amendment 2025 | FEMA 14(R)/2023-RB; FEMA 14(R)(1)/2025-RB | https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12579&Mode=0 ; https://www.rbi.org.in/Scripts/BS_FemaNotifications.aspx?Id=12779 |

## Tier 3: superseded set (for adversarial cases only, tagged `status: superseded`)

| ID | Document | Why |
|---|---|---|
| KYC-2016 | Master Direction - KYC Direction, 2016 (last version before repeal) | Repealed for commercial banks by KYC Directions 2025 para 80. Needed so "superseded provision" test cases have a real target. Page not yet located on the live index; may need the RBI archive. |

## Considered and left out (unless a scenario needs them)

- Master Direction - Foreign Investment in India and FEMA (Non-debt Instruments) Rules, 2019: NRI portfolio investment. Large, and SEBI-adjacent. Add only if a feature one-liner touches PIS or equity investing.
- Master Direction - Acquisition or Transfer of Immovable Property under FEMA: add if a scenario involves property sale proceeds.
- Master Direction - Reporting under FEMA, Miscellaneous, Other Remittance Facilities, Money Transfer Service Scheme: peripheral.
- Liberalised Remittance Scheme: resident outward remittance, a stated non-goal.
- KYC and interest-rate directions for SFBs, payments banks, UCBs etc.: scope is a commercial bank.

## Open issues found while checking

1. Date conflict: the FEMA notifications page dates FEMA 5(R)(6)/2026-RB as 2026-06-29; the Remittance of Assets MD footnote says 2026-06-18. To resolve from the PDF itself.
2. The Interest Rate Directions carry a footnote about a temporary withdrawal of a restriction "until August 31, 2026". That window has passed but the text is still on the page. Good real-world test of the "flag time-bound provisions" rule.
3. The Borrowing and Lending MD cites FEMA 4/2000-RB as its base while the 2018 Regulations are a separate instrument. To reconcile when reading.
4. RBI updates these "as on" in place at the same URL. Each download must store the retrieval date and a SHA-256 of the file, since the same URL will serve different text later.
