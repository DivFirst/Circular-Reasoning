# Compliance Pre-Read for Product Managers

A product manager describes a banking feature in plain language. The tool lists the Indian regulations that probably apply, each with its exact paragraph, and the questions compliance will probably ask. It never says whether a feature is allowed.

It covers accounts in India held by clients who live abroad. This is a portfolio project about **measuring an AI product honestly**. The chatbot is the thing being measured.

**[See the results as charts](https://divfirst.github.io/Circular-Reasoning/)** or **[read the slide deck](https://divfirst.github.io/Circular-Reasoning/Compliance-Pre-Read-deck.pdf)** (PDF).

## The result

| | Target | Result |
|---|---|---|
| Rules a reviewer should raise, found by the best model | 80% | **60%** (31 of 52) |
| The same, by plain search with no language model | | 38% (20 of 52) |
| Features outside the documents, correctly refused | all | 0 of 7 at first, **7 of 7** after a fix |

It is not good enough to rely on, and the 60% did not improve after the fixes. The useful part is knowing why.

## What I learned

1. **A small model can look useful and add nothing.** Llama 3.2 3B found 24 of 52 rules. Taking the top search results with no language model also found 24.
2. **A gain in tuning can be an illusion.** One fix raised the tuning score from 23 to 29 of 51. On locked test cases it changed nothing.
3. **An AI judge can pass its own test and still be wrong.** It caught 11 of 12 planted errors, then agreed with me on only 13 of 30 real answers. I do not use those scores.
4. **Finding the right rule is not enough.** Given 17 missing rules at the end of its list, the model used 5. At the top, it used 12.
5. **A default setting can quietly break everything.** Ollama's default context dropped about 60% of the prompt, with no error. Quotes that could not be found rose from 1 in 25 to 12 in 40.

The evidence is in the [failure teardown](docs/TEARDOWN.md) and the [before and after page](docs/AFTER_FIXES.md).

## What it looks like

> **PM:** If a client already passed identity checks at our partner bank abroad, skip ours and open the account straight away.

The most useful of the six rules it listed:

> **RBI/DOR/2025-26/169, paragraph 22**
> The rule allows the bank to rely on customer due diligence done by a third party, subject to certain conditions, which is directly relevant to the feature.
> *"The bank, shall at its option, rely on customer due diligence done by a third party..."*

And one question to take to compliance:

> How does the feature ensure that the bank can rely on customer due diligence done by a third party without violating the ultimate responsibility for knowing the customer?

This is real output, shortened, from a locked test case. It also shows a weakness: this rule came sixth, below five less useful ones.

## How it works

```mermaid
flowchart LR
    A[Feature in plain words] --> B[Search by keyword<br>and by meaning]
    B --> C[Model sorts 40 paragraphs:<br>direct, maybe, no]
    C -->|fewer than 2 direct| D[Says not covered]
    C --> E[Code lists up to 8 rules]
    E --> F[Model explains each one]
    F --> G[Code checks quotes<br>and removes verdicts]
```

Everything runs on one desktop with a 16 GB graphics card, at no cost.

**The safety rule is "Analyst, not Advisor".** The tool shows provisions and open questions, and leaves the decision to compliance. Every rule it lists comes from the documents, because the model can only pick from numbered paragraphs. Replaced wording is kept apart and shown with a warning.

## How it was tested

- **32 test cases, then 12 new ones.** Each is a request written the way a PM would write it, with the rules a reviewer should raise. Both sets were locked before scoring.
- **Code scores first.** A judge model is used only for what code cannot check, and I labelled 30 items by hand to check the judge.
- **The first score stands.** Later results are reported beside it.

First run, 32 cases:

| | Llama 3.2 3B | Llama 3.1 8B | Qwen 2.5 14B |
|---|---|---|---|
| Core rules found | 24 of 52 | 24 of 52 | **31 of 52** |
| Plain search, same length of list | 24 of 52 | 21 of 52 | 20 of 52 |
| Quotes found in the cited paragraph | 78% | 91% | 85% |
| Answers containing a verdict, read by hand | 0 of 32 | 1 of 32 | 3 of 32 |
| Typical time per answer | 6 s | 7 s | 12 s |
| Graphics memory | 3.1 GB | 5.9 GB | 10.3 GB |

All tables, with ranges, are in [RESULTS.md](docs/RESULTS.md).

**In production I would add an online eval,** which is not built. It would sample real requests each week, run the code checks on all of them, send a few to a compliance reviewer, and track how often PMs open the cited paragraph.

## What it cannot do

- **No compliance expert has checked the answer keys.** Two AI models and I have.
- **The test requests are invented.** They do not describe real features, or any bank's work.
- **It misses about 4 in 10 rules.** An empty or short list does not mean a feature is fine.
- **It wrongly refuses some features,** 3 of 37 in testing.
- **The list can change from run to run.** In a second run the totals held, 41 of 65 rules and the same refusals. But only 10 of 34 lists were identical.
- **The documents are a snapshot** from December 19, 2026. This is not legal advice.

## Run it

You need Python 3.14, [Ollama](https://ollama.com), and a graphics card with 16 GB of memory. It was tested on Windows 11 only. The downloads come to about 15 GB.

```
python -m venv .venv
.venv\Scripts\activate
pip install torch==2.14.1 --index-url https://download.pytorch.org/whl/cu130
pip install -r requirements.txt
hf download BAAI/bge-reranker-v2-m3 --revision 953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e
ollama pull nomic-embed-text
ollama pull qwen2.5:14b-instruct-q4_K_M
```

Then describe a feature:

```
python scripts/preread.py "Let a client abroad add a parent in India to their NRE account."
```

**See the scores without running any model.** The saved answers are in the repo:

```
python eval/report.py
python eval/compare.py
```

## Where to look next

| Page | What it answers |
|---|---|
| [Results page](https://divfirst.github.io/Circular-Reasoning/) | The main results as charts |
| [Failure teardown](docs/TEARDOWN.md) | What broke, in which layer, and how we know |
| [Before and after](docs/AFTER_FIXES.md) | Which fix worked and which did not |
| [Decision log](docs/DECISIONS.md) | Every choice, the options rejected, and the weak points |
| [PRD](docs/PRD.md) | The problem, the users and the targets |
| [Test cases](docs/TEST_CASES.md) and [new cases](docs/FRESH_CASES.md) | What the tool was asked |
| [Corpus](corpus/README.md) | The RBI documents, with sources and dates |

## How this was built

Built with Claude Code. I set the problem, the scope and the safety rules, approved the test cases, and labelled the sample that checks the judge. The assistant wrote the code, the test cases and the first drafts of these pages. The failure layers come from a course framework, the RAG diagnostic map.

The regulations are public documents of the Reserve Bank of India.
