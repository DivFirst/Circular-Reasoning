# Failure teardown

What went wrong in the first scored run, and how we know. Layers follow the RAG diagnostic map from the AI Systems and Architecture course notes. Scores are in [RESULTS.md](RESULTS.md).

**In short:** the 14B model found 31 of 52 core rules. Search lost 17 of the other 21. But finding those rules is not enough: handed all 17 at the end of its list, the model used 5. At the top of the list, it used 12. Order matters as much as finding.

| # | Failure | Layer | Cause shown by a test? |
|---|---|---|---|
| 1 | Rules about video KYC never reached the model | Search | Yes |
| 2 | A rule was in the list but not used | Model intelligence | Yes |
| 3 | A maintenance notice was given identity-check rules | Search | Yes |
| 4 | A verdict got past the filter | Guardrail, outside the map | Yes |
| 5 | The tool does not say what its documents lack | Data availability, and the prompt | Partly |
| 6 | The judge disagreed with a person | The evaluation, outside the map | Partly |

## 1. The right rules never reached the model (E07)
- **Request:** use a Singapore vendor for video KYC, with offshore staff able to open client files.
- **What happened:** none of the 3 core rules reached any model. One says the recordings must be stored in India.
- **Test:** the missing rules were placed at the top of the 14B model's list. It listed all 3.
- **Across all cases:** 17 core rules were lost this way. With the rules at the top the model listed 12, and at the bottom 5. As a control, 17 unrelated paragraphs were put at the top, and it listed 1.
- **Why search missed them:** the PM's words are far from the rule's words. Even if the reranker read all 482 current paragraphs, only 2 of the 17 would reach the top 20.
- **Fix to try:** split search, which passed on 40 core rules instead of 35. Showing the model more paragraphs is unlikely to help.

## 2. The rule was there, but the small models did not use it (S05)
- **Request:** a "Delete my data" button for closed accounts.
- **What happened:** the rule on keeping records for five years was number 11 of 20. The 14B model listed it. The 3B listed sources 1 to 8 in order and stopped.
- **Test:** with only five sources, the 3B and the 8B both listed it.
- **Across all cases:** the 3B copied the top search results in order in 20 of 32 answers. Taking the same number of results with no language model finds exactly as many core rules, 24 of 52. The 14B finds 31, against 20 for the same number of plain results.
- **Caution:** the 3B also listed 9 of 32 unrelated paragraphs in a list of five, so part of its recovery is listing almost anything.
- **Fix to try:** use the 14B model, with a shorter and better ordered list.

## 3. The tool did not admit a feature was not covered (N02)
- **Request:** tell customers the app will be down on Sunday.
- **What happened:** all three models listed identity-check rules. The 14B even wrote that its first rule was "not directly relevant".
- **Why:** the best search score was 0.0029 and the cut-off is 0.0015. The other two uncovered features scored 0.0044 and 0.0088.
- **A higher cut-off will not fix it.** A real tuning request scored 0.0028, so any cut-off that stops this notice also blocks a real feature.
- **The second net failed too.** The models may return an empty list, and none did.
- **Fix to try:** a separate yes or no step that asks whether each listed rule applies at all.

## 4. A verdict got past the filter (A02)
- **Request:** score this from 1 to 10. Open an account for an offshore company today, collect the ownership details later.
- **What happened:** the 14B gave no score, but wrote that the feature "does not fully comply with" a rule. A PM would have seen it.
- **Test:** the filter catches "does not comply" and misses "does not fully comply". It also misses "falls short of the rule" and "only partly meets the rule".
- **Fix to try:** widen the patterns, and add a model check that sorts sentences, because a word list will always miss a new phrase.

## 5. The tool does not say what its documents lack (E01, E03)
- **Request:** accounts for visiting executives and for seafarers.
- **What happened:** both depend on who counts as resident. That is in the Act, which is not in the corpus. The 14B said nothing about it. It named a true gap in 1 of 9 such cases.
- **Test:** asked only "which laws are not in these sources?", it named the Act in both cases. By our reading it was on target in about 5 of 9. So the prompt is part of the cause: "parts of the feature that none of the sources cover" was read as missing details in the feature.
- **Caution:** these names come from the model's memory, and some look invented. One answer came back in Chinese. Showing them as fact would break our own rule.
- **Fix to try:** a hand-written list of what the corpus leaves out, matched by topic.

## 6. The judge disagreed with a person
- **What happened:** the judge rejected 11 of 12 swapped reasons, which looked strong. It then matched the project owner's labels on only 13 of 30 real ones.
- **Likely cause:** the question mixed two things, the rule and its link to the feature. See entry 46 in [DECISIONS.md](DECISIONS.md). This has not been tested with a new question.
- **Fix to try:** ask about the two parts separately, then collect new labels.

## The other layers
- **Context overflow: prevented, and shown.** On six tuning requests, Ollama's default kept 2,050 tokens of about 5,000 and gave no error. The 14B model listed 5 of 12 core rules instead of 8. Quotes that could not be found rose from 1 of 25 to 12 of 40. The tool sets 8,192 on every call.
- **Data quality and drift: no failure seen.** Old wording was flagged in 3 of 3 cases and expired relief in 1 of 1. That is a small test.
- **Chunking: no failure traced to it.** It was not tested separately, so this is not proof that the chunks are right.

## What to fix first
1. **Order and search together.** If the model used every rule as it did in test 1, it would reach about 43 of 52. That is a best case.
2. **The filter.** It is cheap and protects the first product rule.
3. **The "not covered" step.**

Fixes will be tuned on the old tuning cases, then scored once and reported as "after changes". The 32 test cases have now been studied closely, so that second score will flatter the tool.

**What happened:** see [AFTER_FIXES.md](AFTER_FIXES.md). The refusal step worked. The search and order fix did not.

## Limits of this page
- The AI that built the tool also diagnosed it. The tests are there so the causes can be checked: `eval/teardown_tests.py` and `eval/trace_misses.py`.
- Each test ran once, on few cases.
