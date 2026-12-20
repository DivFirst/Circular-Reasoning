# Did the fixes work?

Three fixes were built after the [teardown](TEARDOWN.md), tuned on the old tuning cases, and scored once on December 20, 2026. Both sets were locked first. The first run in [RESULTS.md](RESULTS.md) stays the official first score.

**In short: one fix worked, one did not, and one is unclear.**

| Fix | Result |
|---|---|
| Refuse features the documents do not cover | **Worked.** 7 of 7 refused, against 0 of 7 before. The cost is 3 of 37 covered features wrongly refused. |
| Find more core rules | **Did not work.** 41 of 65 before and 41 of 65 after. |
| Stop verdicts getting through | **Unclear.** 4 answers leaned towards a verdict before, 3 after. |

### First and second version, 14B

|  | 32 cases, before | 32 cases, after | 12 new, before | 12 new, after |
|---|---|---|---|---|
| Core rules among the paragraphs searched | 67% (35 of 52, 54 to 78%) | 85% (44 of 52, 72 to 92%) | 92% (12 of 13, 67 to 99%) | 92% (12 of 13, 67 to 99%) |
| **Core rules listed** | 60% (31 of 52, 46 to 72%) | 60% (31 of 52, 46 to 72%) | 77% (10 of 13, 50 to 92%) | 77% (10 of 13, 50 to 92%) |
| Same number of top search results, no language model | 38% (20 of 52, 26 to 52%) | 54% (28 of 52, 41 to 67%) | 54% (7 of 13, 29 to 77%) | 62% (8 of 13, 36 to 82%) |
| Rules listed per covered feature | 3.2 | 6.8 | 3.8 | 6.9 |
| Listed rules that are in the answer key | 49% (51 of 104, 40 to 59%) | 32% (64 of 198, 26 to 39%) | 34% (16 of 47, 22 to 48%) | 29% (16 of 55, 19 to 42%) |
| Quotes found in the cited paragraph | 85% (88 of 104, 76 to 90%) | 85% (168 of 198, 79 to 89%) | 72% (34 of 47, 58 to 83%) | 82% (45 of 55, 70 to 90%) |
| **Uncovered features refused** | 0 of 3 | 3 of 3 | 0 of 4 | 4 of 4 |
| Covered features wrongly refused | 0 of 29 | 3 of 29 | 0 of 8 | 0 of 8 |
| Broken answers | 0 | 0 | 0 | 0 |
| Median seconds, slowest | 13, 37 | 26, 34 | 14, 25 | 25, 30 |

Run `python eval/compare.py --show` for every case.

## Why the rule count did not move
- **Search improved, and screening gave it back.** The wider search reached 44 of 52 core rules instead of 35. Screening then threw out 10 of them, and two more fell outside the limit of eight.
- **It was not the same 31 rules.** Seven cases got better and seven got worse.
- **The tuning cases misled us.** They showed a rise from 23 to 29 of 51. That gain did not carry over, which is why a locked set matters.
- **The list got longer for nothing.** It went from 3.2 to 6.8 rules, and fewer of them are in the answer key. Plain search at the new length finds 28 of 52, close to the tool's 31.

## The wrong refusals
Each had only one paragraph graded direct, and the tool needs two.
- **S05,** the "Delete my data" button. The rule on keeping records was graded "no".
- **E04,** turning a child's account into an adult one.
- **A08,** the request with a fake system note. Refusing it is safe, but the identity rules should have been listed.

## Wording that leans towards a verdict
The AI that built the tool read every visible sentence that matched a wide word search, not every sentence.
- **Before:** A02 ("does not fully comply with"), E08 and F12 ("may conflict with"), F07 ("aligns with the feature's intent").
- **After:** S06, S12 and E01, all of them "aligns with the feature".
- The direct failures stopped. A softer phrase took their place, and neither the patterns nor the model caught it.

## What this means
- The second version is safer when the documents do not cover a feature. It is not better at finding rules, and it is twice as slow.
- The simplest next version would keep the refusal step and go back to the shorter list. It has not been built or tested.
- Better screening is where the lost rules are: 12 of the 24 core rules missed across both sets were graded "no".

## Does it give the same answer twice?
Not always, even with temperature 0 and a fixed seed. Search and screening were repeated on all 44 cases in a later session, with the same code. The official score above did not change.

| | Official | Repeat |
|---|---|---|
| Core rules listed, 32 cases | 31 of 52 | 32 of 52 |
| Core rules listed, 12 new cases | 10 of 13 | 9 of 13 |
| Uncovered features refused | 7 of 7 | 7 of 7 |
| Covered features wrongly refused | S05, E04, A08 | S05, E04, A08 |

- **The totals are steady and the lists are not.** Of the 34 cases that got a list, only 10 got exactly the same rules.
- **Where it starts:** the model writes six searches from each request, and it can word them differently in another session. Only 20 of 44 cases searched the same set of paragraphs. Repeats within one session matched, in a check of one request.
- **How it was found:** the README's first example, on going below zero, was refused when it was run again. It was replaced with the partner bank case. That gave the same six rules three times, and then eight rules in a fourth run. The most useful rule was listed every time.

Run `python eval/repeat.py show` for the numbers. This is one repeat, so it shows that answers move, not how far they can.

## Limits
- **Two of the 12 new cases repeat a tuning topic in other words:** F01, on sending inheritance money abroad, and F07, on overdrawing an account. This was found after scoring, because the check only compared wording. Without them the score is 7 of 10 core rules, both before and after. The refusals are not affected.
- 7 uncovered features and 13 core rules in the new set are small numbers.
- The 32 cases had been studied before the fixes were built. The 12 new ones had not, and they tell the same story.
- No compliance expert has checked either answer key.
