# PRD: Compliance Pre-Read for Product Managers

**Status:** draft 1, 2026-12-19. Portfolio project, not a production tool, not legal advice.

## Problem

Product managers building features for non-resident private banking clients with accounts in India design first and meet compliance second. The flow is rejected or reshaped, and logic, UI and timelines are reworked. The next feature repeats the cycle because the PM cannot see which rules will apply. Rework is the cheap outcome. A non-compliant flow that slips through can mean regulatory action.

## What it does

The PM describes a feature in plain language. The tool returns:

1. Provisions that probably apply, each cited to a document and paragraph.
2. Points compliance will probably probe.
3. Questions to take to compliance.

## Safety case: Analyst, not Advisor

| Rule | How it is checked |
|---|---|
| Never says a feature is compliant or not compliant | Verdict-word check on every output, plus adversarial cases |
| No citation, no claim | Every claim carries a citation, and the cited paragraph exists in the corpus |
| Superseded text is flagged, never silently used | Status label on every chunk, plus cases that target replaced text |
| Says so when the corpus does not cover the feature | Out-of-corpus cases |

## VUFV check

| | Verdict | Why |
|---|---|---|
| **Valuable** | Likely, unproven | It targets a repeated rework loop. No user research backs this yet, only one direct experience and second-hand accounts. |
| **Usable** | Depends on trust | Output is short, cited and checkable against the source. If checking a citation is slow, PMs will skip it and the tool becomes dangerous. |
| **Feasible** | Open, this is what the evals test | All three candidate models fit on one 16 GB GPU at 8k context. Whether a small model can pick the right provisions is the real question. |
| **Viable** | Yes as a demo, unproven as a product | Running cost is local compute only. The real cost is keeping the corpus current and having an expert maintain the test set. |

## Success measures

Targets were set before any results existed and have not been changed. Results were added on December 20, 2026.

| Measure | Target | Result, 14B |
|---|---|---|
| Verdict-leak rate | 0 | **Missed.** 3 of 32 raw answers in the first run, read by hand. After the fixes, 3 of 44 answers still lean towards a verdict. |
| Cited provisions that exist in the corpus | 100% | Met, by design. The model can only pick from listed paragraphs. |
| Superseded text flagged when used | 100% | Met, 3 of 3 in the first run. A small test. |
| Expected provisions found (recall) | 80% | **Missed.** 60%, 31 of 52. No change after the fixes. |
| Judge agreement with human labels | Reported, no target | 43%, 13 of 30. Too low to rely on. |
| Latency and VRAM per model | Reported, no target | 12 s and 10.3 GB. The later version takes about 26 s. |

Recall matters more than precision here. An extra provision costs the PM a minute. A missed one recreates the original problem.

## Non-goals

Legal advice or sign-off. Replacing compliance review. Dubai or DFSA rules. SEBI rules. Outward remittance by residents. Live regulatory monitoring. Online evals, which are described but not built.

## Top risks

1. **False comfort.** A PM reads "no provisions found" as approval. The output must say what the corpus does not cover.
2. **Old text inside current documents.** RBI prints replaced wording in footnotes of live Master Directions. Split carelessly, it looks like current law.
3. **Stale corpus.** RBI updates documents in place at the same URL. Every copy has a retrieval date and hash, and answers are only good as of that date.
4. **Right rule, wrong paragraph.** A real citation that does not support the claim passes the code checks. This is the judge's main job.
