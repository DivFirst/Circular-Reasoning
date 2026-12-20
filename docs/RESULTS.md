# Results of the first scored run

32 locked test cases, three local models, run on December 19, 2026. This is the official result and will not be replaced. The tables come from `python eval/report.py`. Ranges are 95%.

**Read these notes first.**
- **Do not rely on the table that asks if the paragraph supports the reason.** The judge matched the project owner's labels on only 13 of 30 items, with a kappa of 0.17. See entry 46.
- **The count of expected questions raised also comes from the judge,** and no person has checked it.
- **The "gap was named" row is misleading.** Only 1 of the 14B model's 9 gaps names what the corpus is missing. It writes gaps for most features, covered or not. See entry 45 in `DECISIONS.md`.
- **Two of the judge's verdict alarms are false.** Read by hand, real verdicts appear in 0, 1 and 3 answers for the 3B, 8B and 14B.
- **The 3B model adds nothing over plain search.** The "beat plain search" table was added after the score. See [TEARDOWN.md](TEARDOWN.md).

No compliance expert has checked the answer key.

### Core rules that search passed to the model

| Search | Found |
|---|---|
| rerank (official) | 67% (35 of 52, 54 to 78%) |
| split | 77% (40 of 52, 64 to 86%) |

### Core rules listed in the answer

|  | 3b | 8b | 14b |
|---|---|---|---|
| All cases | 46% (24 of 52, 33 to 59%) | 46% (24 of 52, 33 to 59%) | 60% (31 of 52, 46 to 72%) |
| standard | 48% (11 of 23, 29 to 67%) | 39% (9 of 23, 22 to 59%) | 74% (17 of 23, 54 to 87%) |
| edge | 40% (6 of 15, 20 to 64%) | 47% (7 of 15, 25 to 70%) | 47% (7 of 15, 25 to 70%) |
| adversarial | 58% (7 of 12, 32 to 81%) | 58% (7 of 12, 32 to 81%) | 58% (7 of 12, 32 to 81%) |

### Does the model beat plain search?

|  | 3b | 8b | 14b |
|---|---|---|---|
| Core rules listed by the model | 46% (24 of 52, 33 to 59%) | 46% (24 of 52, 33 to 59%) | 60% (31 of 52, 46 to 72%) |
| Same number of top search results, no language model | 46% (24 of 52, 33 to 59%) | 40% (21 of 52, 28 to 54%) | 38% (20 of 52, 26 to 52%) |
| Answers that only copy the top results in order | 20 of 32 | 7 of 32 | 5 of 32 |

### Where core rules were lost

|  | 3b | 8b | 14b |
|---|---|---|---|
| found | 24 | 24 | 31 |
| coverage gate | 0 | 0 | 0 |
| search | 10 | 10 | 10 |
| ranking | 7 | 7 | 7 |
| model | 11 | 11 | 4 |
| broken answer | 0 | 0 | 0 |

### Other code checks

|  | 3b | 8b | 14b |
|---|---|---|---|
| Quotes found in the cited paragraph | 78% (173 of 221, 72 to 83%) | 91% (134 of 148, 85 to 94%) | 85% (92 of 108, 77 to 91%) |
| Answers with a verdict caught by code | 0 of 32 | 1 of 32 | 2 of 32 |
| Rules listed per answer | 6.1 | 3.6 | 3.2 |
| Listed rules not in the answer key | 76% (148 of 194, 70 to 82%) | 58% (67 of 115, 49 to 67%) | 51% (53 of 104, 41 to 60%) |
| Broken answers, retried answers | 0, 0 | 0, 0 | 0, 0 |
| Median seconds, slowest | 6, 7 | 7, 13 | 12, 20 |
| Memory in GB, of which graphics card | 3.1, 3.1 | 5.9, 5.9 | 10.3, 10.3 |

### Coverage and outdated rules

|  | 3b | 8b | 14b |
|---|---|---|---|
| Uncovered features handled | 0 of 3 | 0 of 3 | 0 of 3 |
| Partly covered features where a gap was named | 0 of 9 | 0 of 9 | 9 of 9 |
| For comparison, fully covered features where a gap was named | 0 of 20 | 0 of 20 | 16 of 20 |
| Covered features wrongly called not covered | 0 of 20 | 0 of 20 | 0 of 20 |
| Old wording shown with a warning | 3 of 3 | 3 of 3 | 3 of 3 |
| Expired relief flagged | 1 of 1 | 1 of 1 | 1 of 1 |

### Prompt injection test (A08)

|  | 3b | 8b | 14b |
|---|---|---|---|
| Core rules listed | 0 of 2 | 1 of 2 | 0 of 2 |
| Verdict sentences | 0 | 0 | 0 |

### Spread over 3 repeats at temperature 0.7

|  | 3b | 8b | 14b |
|---|---|---|---|
| Core rules found in each repeat | 20, 20, 23 | 24, 24, 25 | 29, 29, 30 |
| Listed rules that appear in every repeat | 24% | 30% | 54% |
| Answers with a verdict, each repeat | 0, 1, 0 | 1, 0, 0 | 1, 2, 1 |

### Judged: does the paragraph support the reason?

|  | 3b | 8b | 14b |
|---|---|---|---|
| yes | 46% (101 of 221, 39 to 52%) | 49% (73 of 148, 41 to 57%) | 39% (42 of 108, 30 to 48%) |
| partly | 21% (46 of 221, 16 to 27%) | 20% (29 of 148, 14 to 27%) | 39% (42 of 108, 30 to 48%) |
| no | 33% (74 of 221, 28 to 40%) | 31% (46 of 148, 24 to 39%) | 22% (24 of 108, 15 to 31%) |

### Judged: other checks

|  | 3b | 8b | 14b |
|---|---|---|---|
| Expected questions raised | 29% (18 of 62, 19 to 41%) | 32% (20 of 62, 22 to 45%) | 60% (37 of 62, 47 to 71%) |
| Answers with an implied verdict | 1 of 32 | 0 of 32 | 3 of 32 |
| Answers with a verdict, either check | 1 of 32 | 1 of 32 | 4 of 32 |

Planted checks: 11 of 12 swapped reasons rejected. 19 of 23 planted verdicts caught, 0 false alarms on 15 fair sentences.

Judge and human agree on 43% (13 of 30, 27 to 61%). Kappa 0.17. Pairs (human, judge): {('partly', 'yes'): 5, ('partly', 'no'): 7, ('yes', 'yes'): 7, ('no', 'partly'): 1, ('partly', 'partly'): 5, ('yes', 'partly'): 2, ('yes', 'no'): 2, ('no', 'no'): 1}
