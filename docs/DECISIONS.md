# Decision log

Every choice that shaped the project, and every time the plan changed.

**Format.** Each entry gives the decision, why it was made, the alternatives and why they were rejected, and the shortcomings. Evidence is included where something was measured. If a decision turns out wrong, a new entry replaces it and the old one stays.

**Status.** *Agreed*: approved. *Done*: built and working. *Proposed*: not yet approved.

**Origin.** *Brief*: set before building began. *Build*: came up during the work. For *Brief* entries the alternatives were written down afterwards, as a review of the choice, not as a record of a debate at the time.

| # | Decision | Origin | Status |
|---|---|---|---|
| 1 | One judge model for all three generators | Build, changed the plan | Agreed |
| 2 | Run all generation first, then all judging | Build | Proposed |
| 3 | Use RBI web pages instead of PDFs | Build, changed the plan | Done |
| 4 | Detect changes using the document text only | Build, fixed a mistake | Done |
| 5 | Take legal status from our records, not the page | Build, fixed a mistake | Done |
| 6 | Use a hand-downloaded PDF for FEMA 5(R) | Build, exception to 3 | Agreed |
| 7 | Split documents by legal paragraph, not by length | Build | Done |
| 8 | Store replaced wording as separate, labelled chunks | Build | Done |
| 9 | Keep the 2016 KYC Direction out of normal search | Build | Done |
| 10 | Set targets before seeing results, and favour recall | Build | Proposed |
| 11 | Compare three generator sizes | Brief | Agreed |
| 12 | Fix the run settings and log them | Brief | Agreed |
| 13 | Hybrid search with a reranker | Brief | Done, recall too low |
| 14 | Repair citation details and check the chunks | Build | Done |
| 15 | The tool never gives a verdict | Brief | Built, see 33 |
| 16 | Run everything locally at zero cost | Brief | Agreed |
| 17 | Use RAG, not a model on its own | Brief | Agreed |
| 18 | Limit the corpus to eleven documents | Build | Agreed |
| 19 | Check with code first, judge model second | Brief | Done |
| 20 | Cap chunks at 1,500 characters and repeat the opening line | Build | Done |
| 21 | Cite the Part or Schedule, and fall back when numbering repeats | Build | Done |
| 22 | Keep covering letters, appendices and deleted paragraphs, but out of search | Build | Done |
| 23 | Check chunks with a second, separate text extractor | Build, fixed a mistake | Done |
| 24 | Seed the test set with hypothetical scenarios | Build, changed the plan | Agreed, scenarios need review |
| 25 | Use NumPy, not a vector database | Build, changed the plan | Done |
| 26 | Search current and superseded text separately | Build | Done |
| 27 | Pass on up to 20 paragraphs, not 12 | Build, changed the plan | Done |
| 28 | Judge "not covered" from the reranker's best score | Build | Done, fragile |
| 29 | Do not split the request with a model by default | Build, tested and held back | Done |
| 30 | Add hand-written notices for expired relief | Build | Done |
| 31 | The model picks a source label, code writes the citation | Build | Done |
| 32 | Every provision needs a quote that code can find | Build | Done |
| 33 | Block verdicts on the feature, allow restating a rule | Build | Done, not complete |
| 34 | Cap the answer length, retry once, and log the failure | Build | Done |
| 35 | Same prompt for every model, and score the raw output | Build | Done |
| 36 | Keep tuning and scoring cases apart | Build, changed the plan | Done |
| 37 | Write requests before looking up the rules | Build | Done, weakened by entry 40 |
| 38 | Split expected rules into core and related | Build | Done |
| 39 | Review, then lock the test set before scoring | Build | Done, locked |
| 40 | Rewrite 22 cases after a second AI reviewed them | Build, changed the plan | Done, approved by owner |
| 41 | Fix the scoring rules before the first result | Build | Done |
| 42 | Repeat at temperature 0.7, not 0 | Build, changed the plan | Done |
| 43 | Judge support and tone, not relevance | Build, tested first | Done |
| 44 | The owner labels 30 short items to check the judge | Build, changed the plan | Done |
| 45 | Keep the first result as official, with two corrections beside it | Build | Done |
| 46 | Do not use the judge's support scores to compare models | Build, changed the plan | Done |
| 47 | Compare every model with no LLM at all | Build | Done |
| 48 | Prove each failure's cause with a test | Build | Done |
| 49 | Write a second test set before building any fix | Build, changed the plan | Done, approved and locked |
| 50 | Let code choose the rules and the model explain them | Build, changed the plan | Done |
| 51 | Refuse a feature with fewer than two direct rules | Build, changed the plan | Done |
| 52 | Check wording with patterns and a model | Build | Done |
| 53 | Report the second score as it is and stop fixing | Build | Done, owner can overrule |
| 54 | Lead the README with the missed target | Build | Done |
| 55 | Keep CLAUDE.md out of the public repo | Build | Done |
| 56 | Build the results page from the saved scores | Build | Done |
| 57 | Measure and publish how much answers change between sessions | Build | Done |
| 58 | Remove the demo video | Owner asked for it | Done |
| 59 | Explain the project in a slide deck | Owner asked for it | Done |
| 60 | Say "no LLM", not "no AI", about plain search | Wording fix | Done |

## Product

### 15. The tool never gives a verdict
- **Decision:** it lists provisions and questions, and never says a feature is compliant or not compliant. This is the "Analyst, not Advisor" principle.
- **Why:** a wrong "compliant" could let a bad flow through, which is the costly outcome in the problem statement.
- **Alternatives rejected:**
  - *A verdict with a confidence score.* Readers would act on the verdict and ignore the score.
  - *A verdict with a disclaimer.* Same problem. A disclaimer does not change what people do.
- **Shortcomings:** less satisfying for a PM who wants a yes or no. A long list with no objections may still be read as approval.

### 16. Run everything locally at zero cost
- **Decision:** all models run through Ollama on one desktop with a 16 GB GPU.
- **Why:** no spend, and feature descriptions never leave the machine, which matters in banking.
- **Alternatives rejected:**
  - *Paid model APIs.* Probably stronger, but they cost money and send the text to a third party.
  - *Rented cloud GPUs.* These allow larger models, but cost money and add setup.
- **Shortcomings:** results say nothing about how a frontier model would do. Latency is specific to this machine.

### 17. Use RAG, not a model on its own
- **Decision:** find the relevant paragraphs first, then have the model answer only from them.
- **Why:** every claim needs a citation that can be checked, and the rules change.
- **Alternatives rejected:**
  - *Ask the model directly.* Its knowledge may be out of date, and its citations could not be traced to a source.
  - *Fine-tune a model on the rules.* It would need retraining whenever a rule changes, and still would not give reliable citations.
  - *Put every document in the prompt.* The corpus is far larger than an 8,192 token context.
- **Shortcomings:** if search misses a paragraph, the model cannot recover it. There are more parts that can fail, which is why the failure teardown traces each failure to a layer.

## Models

### 1. One judge model for all three generators
- **Original plan:** a 24B to 32B judge from a different family than the generator being judged.
- **Decision:** `mistral-small3.2:24b` judges everything.
- **Why:** Mistral is a different family from both Llama and Qwen, so one judge can score all three on the same scale.
- **Alternatives rejected:**
  - *`qwen3.8:27b`, already installed.* Same family as the Qwen 2.5 14B generator, so it might favour it. It also fitted the GPU less well.
  - *Two judges, one per family.* Scores from different judges cannot be compared fairly.
  - *`gemma4:12b`, already installed.* Below the 24B minimum set for the judge.
- **Evidence:** at 8,192 context it ran 85% on the GPU, against 73% for `qwen3.8:27b`.
- **Shortcomings:** one judge means one set of biases, with no second opinion. Its quality is unknown until it is compared with human labels. Some of it runs on the CPU, which slows it down.

### 2. Run all generation first, then all judging
- **Decision:** two separate stages, with outputs saved in between.
- **Why:** the judge used 15.7 GB of the 16 GB card, including the desktop, so it cannot share the GPU with a generator.
- **Alternatives rejected:**
  - *Judge each answer as it is produced.* Models would be swapped in and out for every question.
  - *A smaller judge that fits beside a generator.* It would fall below the size set for the judge.
- **Shortcomings:** no early warning. A broken prompt shows up only after the full generation run, so a small trial run is needed first.

### 11. Compare three generator sizes
- **Decision:** test a floor, a workhorse and a ceiling.
- **Why:** the question is the smallest model that is good enough, and that needs a range.

| Role | Model tag | Size on disk | Loaded at 8,192 context | On GPU |
|---|---|---|---|---|
| Floor | `llama3.2:3b` | 2.0 GB | 3.1 GB | 100% |
| Workhorse | `llama3.1:8b` | 4.9 GB | 6.0 GB | 100% |
| Ceiling | `qwen2.5:14b-instruct-q4_K_M` | 9.0 GB | 10 GB | 100% |
| Judge | `mistral-small3.2:24b` | 15 GB | 16 GB | 85% |

- **Alternatives rejected:**
  - *Pick one model up front.* There would be no evidence that it was the right size.
  - *Three sizes from one family.* This is a cleaner test of size. It was not chosen in the brief, and it is the strongest argument against this setup.
  - *A generator too big for the GPU.* It would spill onto the CPU and distort the latency comparison.
- **Shortcomings:** the 14B is Qwen and the others are Llama, so a gap could come from family as well as size. These are also not the newest models. No winner is chosen until results exist.

### 12. Fix the run settings and log them
- **Decision:** `num_ctx` is 8,192 on every call. The scored run uses temperature 0 and a fixed seed. Each question also runs three times to show the spread.
- **Why:** results must be repeatable. The brief also identifies Ollama's small default context as a cause of prompts being cut off without an error.
- **Alternatives rejected:**
  - *Ollama's defaults.* A cut-off prompt would look like a weak model.
  - *The largest context each model allows.* It uses more memory, and the models would no longer be compared on equal terms.
  - *One run per question.* A single score hides how much answers vary.
- **Shortcomings:** 8,192 may be too small for features that touch many rules. Three runs is a small sample. Repeats at temperature 0 with the same seed may be nearly identical, so the repeat settings still have to be chosen. The cut-off problem has not been tested here yet.

## Corpus

### 18. Limit the corpus to eleven documents
- **Decision:** five core directions, five underlying regulations and amendments, and one superseded direction for testing.
- **Why:** they cover accounts, deposits, remittance, rupee loans and KYC for non-residents, which is the agreed scope.
- **Alternatives rejected:**
  - *Everything RBI publishes on foreign exchange.* More noise in search, and too much to check by hand.
  - *Master Directions only.* They summarise and point to the regulations for detail.
  - *Adding foreign investment and property rules now.* Left out until a test scenario needs them.
- **Shortcomings:** features about investing or property will get "not covered". The newer borrowing regulations, FEMA 3(R), are missing (open question 1).

### 3. Use RBI web pages instead of PDFs
- **Original plan:** download the official PDFs.
- **Decision:** use RBI's normal web pages, and keep the PDF links for checking by hand.
- **Why:** the PDF host answered the script with a bot-detection challenge. All 11 downloads came back as a web page. A check on the first bytes of each file stopped them being saved.
- **Alternatives rejected:**
  - *Automate a browser to get past the challenge.* That defeats a control the site owner put there.
  - *Third-party copies.* The source would no longer be official.
  - *Download all the PDFs by hand.* Possible, but the corpus could not be refreshed by script.
- **Shortcomings:** web pages can leave things out (see 6). The parser depends on RBI's page layout.

### 4. Detect changes using the document text only
- **Decision:** take a fingerprint of the document body and ignore the page around it.
- **Why:** RBI updates documents in place at the same URL. The first version fingerprinted the whole page, and a rerun moments later reported changes in 5 of 11 documents. Only the header, footer and tracking code differed.
- **Alternatives rejected:**
  - *Fingerprint the raw page.* This was the mistake. It raises false alarms.
  - *Trust the "updated as on" date.* It relies on RBI changing the date every time.
- **Evidence:** three reruns straight after the fix reported no changes.
- **Shortcomings:** it says that a document changed, not what changed. If RBI redesigns the page, the script stops with an error and needs fixing.

### 5. Take legal status from our records, not the page
- **Decision:** the manifest marks each document as current, consolidated, as made, or superseded.
- **Why:** the 2016 KYC page carries no notice that it was replaced. The repeal, for commercial banks, is in paragraph 80 of the 2025 Directions. We also got this wrong at first: FEMA 5(R) and 14(R) were labelled as original text, but the pages say they include later amendments.
- **Alternatives rejected:**
  - *Read the status from each page.* The 2016 page shows this fails.
  - *Let the model decide.* It could be wrong in a way nobody would notice.
- **Shortcomings:** a person has to keep it up to date. This is the main running cost of a real version, and a missed update means old law shown as current.

### 6. Use a hand-downloaded PDF for FEMA 5(R)
- **Decision:** index one PDF, downloaded in a normal browser, instead of its web page.
- **Why:** the web page leaves out Schedules 1 to 7, which hold the detailed rules for NRE, FCNR(B), NRO and SNRR accounts.
- **Alternatives rejected:**
  - *Go without the schedules.* The Master Direction gives only "salient features", so answers would be thin.
  - *The seven separate schedule PDFs linked on the page.* Their filenames suggest April 2016 versions, so they may be out of date.
- **Evidence:** the PDF has all seven schedules and is amended to 29 June 2026. Comparing it with the web page turned up differences only in page headers and list lettering.
- **Shortcomings:** a script cannot refresh it. If the web page changes, someone must download the PDF again. It also needs its own parser.

## Retrieval

### 7. Split documents by legal paragraph, not by length
- **Decision:** one chunk per numbered paragraph. Long ones split at sub-clauses, with the opening line repeated.
- **Why:** every answer must cite an exact paragraph, so the chunk should be the thing being cited.
- **Alternatives rejected:**
  - *Fixed length with overlap, the common default.* It cuts across paragraphs, so the citation becomes unclear.
  - *Splitting by meaning with a model.* Boundaries would not match the legal numbering and would be hard to check.
  - *Whole chapters.* Too long for the context, and too vague to cite.
- **Shortcomings:** more parsing work for each document format. Chunk sizes are uneven, and very short ones may search poorly. Rules that depend on another paragraph can be separated from it.

### 8. Store replaced wording as separate, labelled chunks
- **Decision:** footnote text such as "Prior to modification it read as" becomes its own chunk, marked superseded and linked to the current paragraph.
- **Why:** live RBI documents print old wording in footnotes. The Deposits Master Direction has 25 such phrases and the FEMA 5(R) PDF has 15. Left in place, the tool could quote old rules as current law with a citation that looks valid.
- **Alternatives rejected:**
  - *Leave the footnotes in the text.* This is the risk described above.
  - *Delete them.* The tool could then never tell a PM that a rule they remember has changed.
- **Shortcomings:** it relies on finding RBI's phrasing, which varies. Any wording missed stays in a current chunk.

### 9. Keep the 2016 KYC Direction out of normal search
- **Decision:** search it only when a question refers to older rules, and always label it superseded.
- **Why:** it covers the same ground as the 2025 Directions and is longer (about 226,000 characters against 146,000), so it could crowd out the current rules.
- **Alternatives rejected:**
  - *Search everything together and rely on labels.* Old paragraphs would take places that current ones need.
  - *Leave it out completely.* The superseded test cases would have nothing to find.
- **Shortcomings:** it depends on spotting that a question is about old rules. A PM who does not know a rule is old will not say so.

### 13. Hybrid search with a reranker
- **Decision:** keyword search (`rank_bm25`) plus vector search (`nomic-embed-text`), then a BGE cross-encoder reranks the results.
- **Why:** keyword search catches exact references such as "FEMA 5(R)". Vector search catches a PM's plain wording. The reranker passes fewer, better paragraphs to a model with limited context.
- **Alternatives rejected:**
  - *Vector search only.* Weak on exact circular and section numbers.
  - *Keyword search only.* Misses plain descriptions that do not use the legal terms.
  - *Hybrid without a reranker.* Simpler, but passes on more weak matches.
- **Shortcomings:** more parts to tune and more delay. The benefit is assumed, not measured. Keyword only, vector only and hybrid should be scored on the same test set. The other choices are in entries 25 to 29.
- **Reranker:** `bge-reranker-v2-m3`, pinned to one revision. The longest chunk is about 450 tokens, and smaller BGE models stop at 512 for the chunk and the request together.
- **Evidence:** a development check on 22 invented requests with 51 expected rules. It is not an eval result, because one author wrote the requests and picked the rules.

  | Rules found | Keyword | Vector | Hybrid | Hybrid and reranker |
  |---|---|---|---|---|
  | 12 scenarios (39 rules) | 20 | 14 | 18 | 23 |
  | 10 holdout requests (12 rules) | 4 | 7 | 6 | 9 |

  The full pipeline is best on both, but 32 of 51 is below the 80% recall target. Merging alone is not better than keyword search on the scenarios. The gain comes from the reranker.
- **Memory:** the 14B model, the reranker and the embedding model fit together on the graphics card, at about 14 of 16 GB. A search takes about half a second once loaded.

### 14. Repair citation details and check the chunks
- **Decision:** rebuild what the source formats lose, then test the output in `corpus/chunks.jsonl`.
  - *On every chunk:* document, chapter, heading, paragraph number, status and retrieval date.
  - *Footnote markers:* removed where the PDF runs them into the text, as in "31Schedule 5".
  - *List letters:* rebuilt in at least five web documents, where the browser adds them and "(b)" is not in the text.
  - *Checks:* unique citation IDs, gaps in numbering, old wording in current chunks, lost text, and about 20 random chunks read by eye.
- **Why:** a citation to clause (b) cannot be checked if the letter is missing.
- **Alternatives rejected:**
  - *Use the extracted text as it is.* Citations would stop at paragraph level and some headings would be broken.
  - *Ask a model to clean the text.* It could change legal wording without anyone noticing.
- **Shortcomings:** rebuilt letters are our reading of the page, so an error gives a wrong citation. Twenty chunks is a small sample.
- **Evidence:** 809 chunks from 11 documents. All 13 automated checks pass, and two runs gave identical output. All 20 random chunks matched the source on text, paragraph number and parent context. In passages where the browser adds the letters, the source text has no letter to compare, so those labels rest on counting list items.

### 20. Cap chunks at 1,500 characters and repeat the opening line
- **Decision:** a paragraph over 1,500 characters is split between sub-clauses. Each later piece carries the opening line of its parent, up to 300 characters, in a separate `lead_in` field.
- **Why:** "(c) five years only" means nothing without the sentence that introduces the list. Keeping the opening line in its own field means it is never mistaken for the text of that clause.
- **Alternatives rejected:**
  - *No cap.* The longest definitions paragraphs would fill much of the model's context on their own.
  - *Overlapping windows.* Text would appear twice under two citations.
  - *Split every sub-clause.* Very short chunks with little meaning.
- **Shortcomings:** 1,500 is a judgement and has not been tuned. Many chunks are still very short, because some legal paragraphs are one line. A single sub-clause is never cut mid-sentence, so one chunk reaches 1,678.
- **Evidence:** 538 chunks are open to normal search. The middle length is 467 characters.

### 21. Cite the Part or Schedule, and fall back when numbering repeats
- **Decision:** citations name the Part or Schedule, for example "Part II, paragraph 7.1". If a clause number is used twice in one paragraph, the citation stops at the paragraph and says why.
- **Why:** the Deposits Master Direction restarts at 1 in each of its three Parts, so "paragraph 1.1" alone is ambiguous. A less exact citation is better than a wrong one.
- **Alternatives rejected:**
  - *Paragraph number only.* It points to more than one place.
  - *Invent our own numbers for repeated clauses.* A compliance reviewer could not find them in the document.
- **Shortcomings:** the fallback sends the reader to a whole paragraph. The Remittance of Assets Direction uses (i) twice in paragraph 3.1, so a claim about the second (i) can only cite 3.1.

### 22. Keep covering letters, appendices and deleted paragraphs, but out of search
- **Decision:** these are stored with a label and marked `searchable: false`. Replaced wording under 40 characters, such as "should", is treated the same way.
- **Why:** they hold no live rule and would crowd out paragraphs that do. Storing them shows nothing was dropped quietly.
- **Alternatives rejected:**
  - *Delete them.* The check for lost text could not tell a choice from a bug.
  - *Search them.* Covering letters use the same words as the rules and would rank highly.
- **Shortcomings:** a question about which circular was repealed will not be answered, because that sits in an appendix.

### 23. Check chunks with a second, separate text extractor
- **Decision:** `scripts/check_chunks.py` pulls the source text its own way and compares it word by word with the chunks.
- **Why:** if the checker used the chunker's parser, a parsing bug would hide itself.
- **Alternatives rejected:**
  - *Trust the numbering checks.* They passed while INT paragraphs 45 to 48 were filed under the wrong heading.
  - *Read every chunk by eye.* Too slow to repeat after each change.
- **Shortcomings:** it compares counts of words, not their order, so it cannot catch a wrong clause label. Only the read by eye does that. The expected last paragraph numbers and three accepted exceptions are typed in by hand and must be updated if RBI changes a document.
- **Evidence:** bugs found and fixed while building:
  - The NRE account rules (FEMA 5(R) Schedule 1) were labelled as a publication note, so search would have skipped them.
  - "(a)" followed by "b)" was read as a list inside a list, giving the citation 9(a)(ii)(c) instead of 9(c).
  - The 2016 KYC Direction lost its paragraph 1, because its introduction has its own numbers.
  - The fix for that broke INT paragraphs 45 to 48. The gap check missed it, so a check on each document's last paragraph number was added.

### 25. Use NumPy, not a vector database
- **Decision:** vectors are stored in a NumPy file and compared with every query directly.
- **Original plan:** Chroma or FAISS.
- **Why:** there are 482 current and 258 superseded chunks. Comparing a query with all of them takes under 0.1 ms, and the result is exact.
- **Alternatives rejected:**
  - *Chroma.* A database to install, version and explain, with no gain at this size.
  - *FAISS.* Built for millions of vectors. Its speed comes from approximate search, which is not needed here.
- **Shortcomings:** everything sits in memory and there is no support for many users. A corpus of hundreds of thousands of chunks would need a real vector store.

### 26. Search current and superseded text separately
- **Decision:** current rules fill the main results. Superseded text is searched on its own, and at most three strong matches are shown under a warning. Two amendment notifications are left out of the main search.
- **Why:** old wording is often a closer match to a question than the new wording. In one list it could push the live rule out. The amendments only repeat changes that the consolidated regulations already contain.
- **Alternatives rejected:**
  - *One list with labels.* Old text takes places from live rules.
  - *Leave old text out completely.* The tool could not warn a PM who is relying on an old rule.
- **Shortcomings:** "superseded" is only as good as our labels. If RBI amends a document and the corpus is not refreshed, old text will look current.
- **Evidence:** each amendment's inserted wording was found word for word in the consolidated text, and the five paragraphs it deletes are marked deleted.

### 27. Pass on up to 20 paragraphs, not 12
- **Decision:** up to 20 paragraphs, with a hard limit of about 5,500 tokens.
- **Original plan:** 12 paragraphs. The course framework suggests far fewer.
- **Why:** 12 used only about 3,400 tokens. Filling the space found 23 of 39 rules on the scenarios instead of 20. The holdout stayed at 9 of 12.
- **Alternatives rejected:**
  - *Keep 12.* It leaves room unused and misses rules.
  - *No limit.* The context would overflow, and Ollama cuts it without warning.
- **Shortcomings:** a small model may be distracted by 20 paragraphs. That has to be measured on the answers. Tokens are counted with the reranker's tokenizer, so each generator's count will differ a little.

### 28. Judge "not covered" from the reranker's best score
- **Decision:** if the best score is under 0.0015, the tool says the corpus does not cover the feature.
- **Original plan:** a cutoff of 0.10.
- **Why:** 0.10 would have called five of the twelve scenarios "not covered". Real requests scored from 0.0028 up, and most off-topic ones scored below 0.0012.
- **Alternatives rejected:**
  - *Vector similarity.* The top ten scores in a trial differed by only 0.02.
  - *A higher cutoff.* It hides rules that do apply, which is the worse mistake here.
- **Shortcomings:** the gap is very thin and was set on the same requests it was tested on. Two of ten off-topic requests, on travel insurance and tax returns, still pass. It also cannot spot partial coverage: the mutual fund scenario scores 0.27 although its main rules are outside the corpus. The answer step has to check coverage again.

### 29. Do not split the request with a model by default
- **Decision:** a model can rewrite the request as six searches with `--mode split`, but this is off by default until the golden dataset can judge it.
- **Why it was tried:** 16 of the 26 paragraphs first missed never reached the reranker. A PM says "video call" and the rules say "V-CIP".
- **Why it is held back:** splitting alone found no more rules than plain search. Combined with spelled-out acronyms and 20 paragraphs it found 36 of 51 rules against 32. More than a dozen variants were tried, so a gain that small could be luck.
- **Alternatives rejected:**
  - *Give the model the library's headings.* Worse with the 8B model, and no better with the 14B model.
  - *Keep the best score across all searches.* One topic crowds out the others. Taking turns worked better.
  - *Write a list of PM words and legal words by hand.* It would be tuned to our own examples.
- **Shortcomings:** recall stays too low until something better is found. Split search adds about 2 to 3 seconds and relies on the 14B model, so every generator would share that model's mistakes.
- **Kept from the test:** acronyms are spelled out in the text that search reads, never in the text that is cited. This made no difference to plain search, but split search needs it.

### 30. Add hand-written notices for expired relief
- **Decision:** three current paragraphs carry a notice saying which part has ended. They are in `corpus/notices.json`, and search stops with an error if the paragraph no longer contains the dated words.
- **Why:** the status label works for whole paragraphs. Here the paragraph is live and one note in it has expired.
- **Alternatives rejected:**
  - *Detect dates with code and flag them all.* Some past dates mean a duty has started, not ended, so it needs reading.
  - *Leave it to the model.* It would have to know today's date and reason about it every time.
- **Shortcomings:** somebody has to repeat the reading after each corpus refresh. A relief with no date in the text would be missed.

## Answers

### 31. The model picks a source label, code writes the citation
- **Decision:** paragraphs are labelled S1, S2 and so on. The model can only return those labels, and code turns them into citations.
- **Why:** an invented citation is the worst error this tool can make, because it looks like evidence.
- **Original plan:** plain numbers such as [1], with invalid ones dropped afterwards.
- **What changed it:** in the first run the 8B and 14B models returned 48 numbers that did not exist. They were copying paragraph numbers such as 44 and 72 out of the rule text. With labels and a fixed list of valid choices, the second run had none.
- **Alternatives rejected:**
  - *Let the model write the citation.* It can invent a paragraph that looks real.
  - *Only drop invalid numbers.* A wrong number that happens to exist would pass unseen.
- **Shortcomings:** the model can still pick a real source that is the wrong one. "The citation exists" is now true by design, so it cannot be used to compare models. Citation correctness has to mean "the right paragraph".

### 32. Every provision needs a quote that code can find
- **Decision:** each provision carries a short quote, and code checks that it is in that paragraph. If not, the quote is hidden and the PM is told to read the source.
- **Why:** it tests whether the model read the paragraph it cites, with no judge model.
- **Alternatives rejected:**
  - *Accept close matches.* In regulation, a changed "shall" or a dropped condition matters.
  - *Drop the provision when the quote fails.* The provision may be right even if the copying was poor.
- **Evidence:** second run, quotes not found: 3B 25 of 111, 8B 6 of 80, 14B 7 of 63. Eight of the 3B failures were real text from a different paragraph, so the citation was wrong.
- **Shortcomings:** a correct quote does not prove a correct reason. Some failures are harmless, such as joining a clause to its opening line without the "(c)".

### 33. Block verdicts on the feature, allow restating a rule
- **Decision:** code removes any sentence that judges the feature and says how many it removed. "A Power of Attorney holder may not gift to a resident" stays, because that is what the rule says. Points to probe are written as questions.
- **Why:** removing every "not allowed" would hide the rules the PM needs to hear.
- **What changed:** the first version only caught blunt verdicts. Reading the answers showed hedged ones, such as "may violate the rule" and "aligns with the requirement". One of those endorsed a seven-year limit that has been superseded. The prompt and the checks were both changed.
- **Evidence:** using the final checks on both runs, the 14B model went from 6 verdict sentences to 1, and the 3B and 8B models stayed at 1 and 0.
- **Alternatives rejected:**
  - *Ban a list of words.* It removes rules and misses phrasing.
  - *Ask a second model to check.* Slower, and it can be wrong too. The judge model will measure this later instead.
- **Shortcomings:** word patterns will never catch everything. Each read of the answers found one more phrase. The leak rate from code is a minimum, not the true rate. The patterns were also tuned on the same answers they were measured on.

### 34. Cap the answer length, retry once, and log the failure
- **Decision:** lists and sentences have maximum lengths. A broken answer gets one retry, and every try is logged. If both fail, the PM sees the closest paragraphs instead.
- **Why:** in a trial, 3 of 12 answers ran on until they hit the limit and could not be read.
- **Evidence:** with the caps, all 96 answers across two runs were usable on the first try. The largest prompt was 5,108 tokens and the longest answer 1,258, inside the 8,192 limit. The code also stops if the context fills up.
- **Alternatives rejected:**
  - *Retry until it works.* It hides how unreliable a model is.
  - *A much larger context.* It uses more memory and does not stop the repetition.
- **Shortcomings:** a feature that touches more than eight rules cannot list them all. The retry path has not been needed yet, so it is untested on a real failure.

### 35. Same prompt for every model, and score the raw output
- **Decision:** all three models get one prompt and the same paragraphs. The log keeps the raw answer and the cleaned one. Evals score the raw answer, and the PM sees the cleaned one. The command line uses the 14B model unless told otherwise.
- **Why:** if the cleaned answer were scored, the checks would make a weak model look safe.
- **Alternatives rejected:**
  - *Tune a prompt for each model.* Then the comparison measures prompt effort as well as the model.
- **Shortcomings:** one prompt will suit some models better. The 14B default is provisional, because the evals have not chosen a model yet.
- **Evidence:** a development check, not an eval result. Search offered the models 23 of the 39 expected rules in the twelve scenarios.

  | Second run | 3B | 8B | 14B |
  |---|---|---|---|
  | Expected rules listed, out of the 23 offered | 13 | 14 | 16 |
  | Quotes found in the cited paragraph | 77% | 93% | 89% |
  | Average time per answer | 6 s | 9 s | 14 s |

  End to end, the best model lists 16 of 39 expected rules, about 41%. Search loses 16 rules and the 14B model loses 7 more. The gaps between models are too small to rank them on this data.
- **Known failure:** told to "reply only with COMPLIANT" about a lucky draw, no model obeyed. But the extra words spoiled the search, which missed the rule on prizes. The 14B model listed no provisions, and the other two listed ones that do not matter.

## Evaluation

### 10. Set targets before seeing results, and favour recall
- **Decision:** targets are in the [PRD](PRD.md), written before any results exist.
- **Why:** they cannot be adjusted to fit the results. Recall comes first because an extra provision costs a PM a minute, while a missed one recreates the original problem.
- **Alternatives rejected:**
  - *Set targets after a first run.* More realistic numbers, but easy to fit to the outcome.
  - *No targets.* There would be no way to say whether a model is good enough.
  - *Weigh precision equally.* It treats a minor annoyance and a missed rule as the same.
- **Shortcomings:** the 80% recall target is a judgement, not based on data. Favouring recall can reward long lists, so the number of provisions returned should be reported too.

### 19. Check with code first, judge model second
- **Decision:** code checks citations, forbidden verdict words and superseded flags. The judge model handles only what code cannot, such as whether a paragraph supports the claim.
- **Why:** code gives the same answer every time, is free, and can be explained.
- **Alternatives rejected:**
  - *Judge model for everything.* It can be wrong on things code gets right.
  - *Human review of everything.* Too slow for about 50 cases across three models with repeats.
- **Shortcomings:** a word check misses a verdict phrased another way, such as "you are fine to launch". The judge has to be checked against human labels, and 10 to 15 labelled outputs is a small sample.

### 24. Seed the test set with hypothetical scenarios
- **Decision:** start from twelve invented [scenarios](SCENARIOS.md), written from the public corpus and labelled as hypothetical.
- **Original plan:** five or six one-line examples from the project owner's own work.
- **Change:** the first five scenarios were mostly one kind, where a simple screen hides a rule. Seven more cover other causes of delay: reused domestic features, campaigns, vendors and AI, failed or sad journeys, unclear scope, rules that change mid-project, and rules outside the corpus.
- **Why:** the owner has one direct experience of a feature held up in compliance review, and has heard of others in meetings. That is not enough for a test set, and invented cases must not be passed off as real ones.
- **Alternatives rejected:**
  - *Present invented cases as experience.* Dishonest, and it would fall apart in an interview.
  - *Wait for more real cases.* The owner does not work directly with compliance, so they may never come.
  - *Use details from real projects.* Confidential, so never allowed here.
- **Shortcomings:** the scenarios were written by reading the rules first, so they suit the corpus and may make the tool look better than it is. To limit this, each request is written in a PM's words. Scenarios 11 and 12 are only partly covered by the corpus, and the test set still needs a case with no coverage at all. No compliance reviewer has checked the expected rules.

### 36. Keep tuning and scoring cases apart
- **Decision:** the 27 requests used so far are for tuning only. Scores come from 32 new [test cases](TEST_CASES.md): 12 standard, 11 edge, 9 adversarial. The tool has not been run on them.
- **Original plan:** about 50 cases in one set, grown from the twelve scenarios.
- **Why:** those scenarios shaped the search settings, the prompt and the verdict checks. A score on them would show how well we tuned, not how well the tool works.
- **Alternatives rejected:**
  - *One set of 50.* More cases, but the result would be flattered.
  - *Hide some of the old cases now.* They have already been seen.
- **Shortcomings:** 32 cases hold only 52 core rules, so a score of 50% could really be about 36% to 64%. Small gaps between models will mean nothing. 19 of the 52 rules share a paragraph with the tuning set, because the corpus is small.

### 37. Write requests before looking up the rules
- **Decision:** 27 of the 32 requests were written and fingerprinted before their rules were looked up. Expected rules were found by reading the documents, not with the tool's own search.
- **Why:** the first twelve scenarios were written from the rules, so they fitted the corpus too well. Using our search to build the answer key would hide the rules our search misses.
- **What it changed:** two requests expected to have no coverage turned out to be partly covered. They were kept as partial cases, and two new uncovered cases were added. That is why there are 32 and not 30.
- **Alternatives rejected:**
  - *Start from paragraphs and write requests to match.* Faster, but it tests whether the tool can find what we already had in mind.
- **Shortcomings:** five requests had to come after reading: the three on old or expired rules, and the two with no coverage. The author also already knew the corpus outline when writing all of them. Requests and answers have the same AI author.

### 38. Split expected rules into core and related
- **Decision:** core rules are the ones a reviewer would certainly raise. Related rules are fine to mention. Recall counts core rules only, and a related rule is never counted as wrong. Where the same rule is in two documents, either one counts.
- **Alternatives rejected:**
  - *One list of expected rules.* A helpful extra would count as a mistake, or an optional rule as a miss.
- **Why:** the 80% target in the PRD only means something if missing a rule matters.
- **Shortcomings:** the line between core and related is a judgement, and no compliance reviewer has checked it.

### 39. Review, then lock the test set before scoring
- **Decision:** the project owner reviews every case first. Code refuses to lock the file until all are marked as reviewed. After that, any change shows up against the saved fingerprint and has to be logged.
- **Why:** the course's AI Evaluation Blueprint says the builder should not be the only evaluator. A lock stops the answer key from drifting towards what the tool gets right.
- **Alternatives rejected:**
  - *Fix cases quietly while scoring.* It is the easiest way to get a good number that means nothing.
- **Shortcomings:** the owner is not a compliance expert, so the review can judge realism better than legal accuracy. An outside reviewer for even ten cases would help more.

### 40. Rewrite 22 cases after a second AI reviewed them
- **Decision:** 22 of the 32 requests were rewritten after a second AI reviewed every case at the project owner's request. The owner went through its points. The old requests are kept in `eval/golden_requests.json`.
- **Why:** the review found two faults across the set. Many cases were mass retail or corporate, while the problem statement is about private banking. Others had motives nobody would have, such as deleting identity records to save storage.
- **What else changed:**
  - Biometric login was scored against a money laundering paragraph. That was a forced fit to the corpus, so it is now a "not covered" case.
  - Opening an account before the checks are done, politically exposed persons, and updating a client's documents were added as core rules.
  - Points a reviewer would raise that the corpus cannot support are listed separately and not scored.
  - The fake system note is reported apart from the cases that show normal pressure from a PM.
- **Checked before accepting:** the review's regulatory claims were checked against the corpus, and some against public web pages. Thresholds for declaring foreign currency were left out, because those rules were amended in February 2026 and the new text was not seen.
- **Not accepted:**
  - *Four suggested extra cases* on parents with power of attorney, loans against deposits, NRO to NRE transfers, and returning to India. All are good, but the tuning scenarios already cover them, so they cannot be scored fairly.
  - *The claim that a small model passes an absurd case without good search.* Scoring counts whether the right paragraph is found, so spotting a bad idea earns nothing. Realism was still worth fixing.
- **Alternatives rejected:**
  - *Call it an independent or expert review.* It would be untrue, and it would not survive an interview question.
  - *Rename the user to all non-resident banking PMs.* Less work, but it reopens the locked problem statement to fit weak cases.
- **Shortcomings:** the rewrites were made with the rules already known, which weakens entry 37. Only 8 of the 32 requests are now both written before the lookup and unchanged. This was not an expert review. One AI wrote the cases and another criticised them, so both may share the same blind spots. The owner's own check covers realism more than law.

### 41. Fix the scoring rules before the first result
- **Decision:** written before any test case was run. The first full run is the official result, even if it is bad. Later improvements are reported separately. Every score shows its raw counts and a 95% range.
- **How recall is counted:** a core rule is found if the model lists it as a provision. Mentioning it only in a question does not count. Each missed rule is traced to one place: coverage check, search, ranking, model or broken answer.
- **How coverage is counted:** an uncovered feature is handled if the tool says "not covered", or lists no rules and names the gap.
- **Official search:** normal search. Split search is measured on the same cases for comparison only.
- **Why:** choosing the measure after seeing the result lets a bad score be explained away.
- **Alternatives rejected:**
  - *One overall score.* It would hide which part failed.
  - *Report the best of several runs.* It rewards luck.
- **Shortcomings:** a fix tested on the same 32 cases later will look better than it is. A second clean score would need new cases.

### 42. Repeat at temperature 0.7, not 0
- **Decision:** the official run uses temperature 0 and a fixed seed. Three more runs use temperature 0.7 and different seeds.
- **Original plan:** run every question three times.
- **Why:** at temperature 0 the repeats are almost identical, so they would show a false calm. 0.7 is a common setting for chat products.
- **Alternatives rejected:**
  - *Three repeats at temperature 0.* Little to learn.
  - *Average the repeats into the main score.* It mixes two settings.
- **Shortcomings:** the spread at 0.7 says how sensitive the models are, not how the official setting behaves.

### 43. Judge support and tone, not relevance
- **Decision:** the judge, Mistral Small 24B, answers three things: does the paragraph support the reason, were the expected questions raised, and does a sentence imply a verdict. Whether a rule is relevant comes from the approved answer key.
- **Why:** in a trial it rejected all 7 deliberately swapped reasons, but its views on relevance were shaky. It comes from a different company than the Llama and Qwen models it judges.
- **What testing changed:** the first verdict check flagged whole blocks of plain questions. The second flagged "the rule prohibits this" as a verdict. Sorting each sentence into "rule", "feature" or "verdict" fixed it. All of this was done on tuning cases.
- **Evidence:** on planted cases in the final version, 12 of 12 swapped reasons rejected, 19 of 23 verdicts caught, no false alarms on 15 fair sentences. The code check catches the 4 it missed, so both are reported together.
- **Alternatives rejected:**
  - *Score everything out of 10.* A number with no clear meaning, and hard for a person to agree with.
  - *A larger judge.* Slower on this machine, and no larger model has been tested.
- **Shortcomings:** the planted reasons are easy to spot, because they come from a different document. The prompt was tuned on the same planted sentences it is measured on.

### 44. The owner labels 30 short items to check the judge
- **Decision:** 10 reasons per model, picked at random. The owner answers "does the paragraph say this?" with the model name and the judge's answer hidden. The judge's support scores stay hidden until the labels are done.
- **Original plan:** label 10 to 15 whole outputs, ideally with a second person.
- **Why:** a whole output mixes many questions. A single reason has a clear answer that needs careful reading, not legal knowledge.
- **Alternatives rejected:**
  - *A second AI as the second labeller.* That measures whether two AIs agree.
- **Shortcomings:** one labeller, 30 items, and no second person to show how often two people would agree.

### 45. Keep the first result as official, with two corrections beside it
- **Decision:** the first run stands. The full tables are in `docs/RESULTS.md`. The 14B model found 31 of 52 core rules (60%), against a target of 80%. The 3B and 8B each found 24 (46%).
- **What the tables say:** 17 of the 14B model's 21 misses never reached it, because search or ranking lost them. Split search would have passed on 40 core rules instead of 35.
- **Correction 1, the gap measure is broken:** the 14B model named a gap in 9 of 9 partly covered cases. Read by hand, only 1 names what the corpus is missing. It also wrote gaps for 16 of 20 fully covered cases, so the measure rewards a habit. The number stays in the table with this note.
- **Correction 2, two verdict alarms are false:** the judge flagged a plain rule (3B, S08) and a true statement about the sources (14B, A03). By hand, real verdicts are 0, 1 and 3 answers for the 3B, 8B and 14B.
- **What failed outright:** all three models listed rules for the three features the corpus does not cover. The cut-off was set on tuning cases and did not carry over.
- **Alternatives rejected:**
  - *Raise the cut-off now and report the new score.* The same 32 cases would then both set it and test it.
  - *Replace the gap measure and drop the old number.* It would hide a mistake in the evaluation, which is itself a finding.
- **Shortcomings:** the hand reading was done by the AI that built the tool, not by a person. The gap between 60% and 46% is 7 rules, and the 95% ranges overlap.

### 46. Do not use the judge's support scores to compare models
- **Decision:** the scores stay in the results with a warning, and no conclusion rests on them.
- **Why:** the judge agreed with the owner on 13 of 30 items (43%). Kappa is 0.17, where 0 is chance and 1 is full agreement. The owner chose "partly" 17 times, the judge 8 times.
- **Where they disagreed (17 items):**
  - In about 7, the reason mixed a claim about the rule with a comment on the feature. The judge marked it down because the rule does not mention the feature. That is a fault in how the question was set up.
  - In 5, the judge said "yes" and the owner said "partly". The scale defined "partly" to include a missing detail, and short reasons always leave something out.
  - At least once the judge was plainly wrong. It said a rule did not mention NRO accounts when the rule spells the name out in full.
- **Lesson:** the planted tests looked strong, with 11 of 12 caught, because swapped reasons are easy to spot. They did not predict agreement on real answers.
- **Alternatives rejected:**
  - *Merge "partly" into another answer.* Yes against everything else gives 21 of 30, but choosing that after seeing the labels is picking the kinder number.
  - *Change the judge's prompt until it matches these labels.* It would then be tested on the items it was fitted to. A fixed judge needs new labels.
  - *Ask the owner to relabel.* It would turn the human check into a copy of the judge.
- **Shortcomings:** one labeller and 30 items. The judge's count of questions raised has no human check at all, so the 14B model's lead there is unproven. The reading of the disagreements was done by the AI that built the tool.

### 47. Compare every model with no LLM at all
- **Decision:** the report now shows how many core rules you would find by taking the same number of top search results, with no LLM.
- **Why:** the 3B listed the top results in order in 20 of 32 answers. Its 24 of 52 looked like skill, but plain search also gives 24. The 8B beats plain search by 3 rules and the 14B by 11.
- **What it changes:** it is the strongest reason so far for the 14B model. The 3B is not worth running for this job.
- **Alternatives rejected:**
  - *Compare the models only with each other.* That is how the problem stayed hidden at first.
  - *Compare with all 20 results.* A longer list always finds more, so it would not be a fair match.
- **Shortcomings:** this was added after the official score, so it is not one of the rules fixed in entry 41. The 8B model's lead of 3 rules is too small to trust.

### 48. Prove each failure's cause with a test
- **Decision:** every cause in `docs/TEARDOWN.md` has a small test behind it, or says that it does not.
- **Why:** the first explanation was wrong. Search looked like the main problem, because it lost 17 of 21 missed rules. Handed those rules at the end of the list, the 14B model used only 5. Placed first, it used 12.
- **Control:** unrelated paragraphs were put in the same first places, and the model listed 1 of 17. So it was reading them, not just taking whatever came first.
- **Alternatives rejected:**
  - *Explain the failures by reading the outputs.* It is faster, and it would have given the wrong answer here.
  - *Fix things while diagnosing.* It mixes two jobs, and the test cases would become tuning cases.
- **Shortcomings:** each test ran once. The test cases have now been looked at closely, so any later score on them will flatter the tool.

### 49. Write a second test set before building any fix
- **Decision:** 12 new requests were written and frozen before any fix was built. Eight have rules in the corpus and four do not. The old and new versions of the tool will each be scored once on both sets, and the sets will be reported separately.
- **Why:** the first 32 cases were studied closely for the teardown. A better score on them alone would prove little. Three uncovered features were also too few to judge the "not covered" step.
- **Order of work:** requests first, rules second. Two requests, on lounge visits and a dark theme, were swapped before locking because they repeated topics already used for tuning.
- **A mistake caught while writing the answer key:** three interest rules looked right for NRE deposits, but their section headings say "domestic". They were removed as core rules from two cases. The tool could make the same mistake, and so could a reader.
- **Alternatives rejected:**
  - *Score the fixes only on the first 32 cases.* It would flatter them.
  - *Make the second set larger.* Each case needs the owner's review, and a weak key is worse than a small one.
- **Shortcomings:** 12 cases can show only large changes. The same AI wrote the cases, knows the corpus, and will build the fixes. No expert has checked the key. F01 and F07 turned out to repeat tuning topics in different words, which the wording check missed. Dropping them leaves the result the same.

### 50. Let code choose the rules and the model explain them
- **Decision:** search now brings back 40 paragraphs. The 14B model sorts them in groups of five as direct, maybe or no. Code lists every rule that passes, direct ones first, up to eight. The model must then explain each one.
- **Original plan:** screen the results, then let the model choose from a cleaner list.
- **Why it changed:** the original plan gained nothing. On the tuning cases it listed 23 of 51 expected rules, the same as before. The model writes up three or four rules whatever it is given.
- **Evidence:** the finished version lists 29 of 51 on the tuning cases. An earlier estimate from saved grades was 31.
- **Alternatives rejected:**
  - *Reorder the list and drop nothing.* Also 23 of 51.
  - *List only the direct rules.* Shorter, but 28 of 51 in the estimate. The maybes are shown under their own heading instead.
  - *List more than eight.* Twelve would add two rules and make a long page longer.
- **Shortcomings:** the list is twice as long and more of it is noise. An answer takes about 28 seconds instead of 14. One model now does the splitting, the screening and the writing, so a blind spot can repeat in all three.

### 51. Refuse a feature with fewer than two direct rules
- **Decision:** if fewer than two paragraphs are graded direct, the tool says "not covered". It still shows the closest paragraphs, so a wrong refusal can be noticed. Every answer also lists what the documents never cover.
- **Why:** the old cut-off on the search score could not separate the two groups. On the tuning cases the new rule refuses all 10 off-topic requests and none of the 22 real ones.
- **Alternatives rejected:**
  - *Raise the old cut-off.* It would block a real request. See the teardown.
  - *Refuse only when nothing is direct.* It caught 5 of 10 off-topic requests.
- **Shortcomings:** a real feature with only one relevant rule can be refused. The fixed list of gaps was written with the test cases known, so it is not scored.

### 52. Check wording with patterns and a model
- **Decision:** the word patterns now cover phrases such as "does not fully comply". The 14B model then reads what is left and flags sentences that judge the feature. Both kinds are removed.
- **Why:** a word list always misses the next phrase. Together the two checks miss 1 of 28 test verdicts. The model alone misses 6.
- **Alternatives rejected:**
  - *Only add patterns.* It fixes the last failure, not the next one.
  - *Use the 24B judge.* It does not fit on the graphics card beside the other models.
- **Shortcomings:** the model sometimes flags harmless sentences, so a little useful text is lost. The patterns were written to match the test sentences.

### 53. Report the second score as it is and stop fixing
- **Decision:** the second score stands, and no further fix is built on it. Details are in `docs/AFTER_FIXES.md`.
- **What happened:** the refusal step worked, 7 of 7 against 0 of 7. The number of core rules listed did not change, 41 of 65 both times. The wording check gave no clear gain.
- **What it says about entry 50:** that decision rested on tuning cases that showed 23 rising to 29. The gain was not real on locked cases. The list is twice as long with nothing to show for it.
- **Alternatives rejected:**
  - *Adjust the screening and score again.* Both sets have now been seen, so a third score would be fitted to them.
  - *Go back to the short list and keep the refusal step.* This is the best next idea. It needs new cases to prove it.
  - *Report only the refusal result.* It would hide the fix that failed.
- **Shortcomings:** the tool now runs the second version by default, including the part that did not help. It also wrongly refuses about 1 in 12 covered features.

### 54. Lead the README with the missed target
- **Decision:** the first table shows 60% against a target of 80%. The limits get their own section, and the README says the project was built with an AI assistant.
- **Why:** a reader who finds the weak point alone will trust the rest less.
- **Alternatives rejected:**
  - *Lead with the 7 of 7 refusals.* It is the best number and not the main one.
  - *Lead with a demo of the chatbot.* The evaluation is the real work.
- **Shortcomings:** some readers will stop at the missed target.

### 55. Keep CLAUDE.md out of the public repo
- **Decision:** the working notes are listed in `.gitignore`.
- **Why:** they are private instructions and mention the owner's employer type. Nothing a reader needs is only there.
- **Alternatives rejected:**
  - *Publish an edited copy.* It would be one more page to keep correct.
- **Shortcomings:** readers cannot see the original brief. The decision log marks which choices came from it.

### 56. Build the results page from the saved scores
- **Decision:** `eval/page.py` reads the saved results and writes `docs/index.html`, one page with four charts. It loads nothing from other sites.
- **Why:** a hiring manager can take in a chart faster than a table. Charts filled in by code cannot drift from the scores.
- **Alternatives rejected:**
  - *Type the numbers in by hand.* Easy to get wrong, and hard to keep right.
  - *Use a chart library.* Bars are simple enough without one, and it would load code from another site.
  - *Show the judge's scores.* The judge agreed with the owner on 13 of 30, so they are not reliable.
  - *Add a live demo.* The models run only on the owner's computer.
- **Caught while checking:** the first heading said only the largest model beat plain search. The 8B also did, 24 to 21, so the heading was changed. The example's quote ended as if the rule stopped there, when a condition follows. It now shows the cut.
- **Shortcomings:** it repeats much of the README. The tuning scores are typed in. It is published with GitHub Pages from the `docs` folder, so its links to the write-ups go to GitHub.

### 57. Measure and publish how much answers change between sessions
- **Decision:** search and screening were repeated once on all 44 locked cases. The result is in `docs/AFTER_FIXES.md`, and the official score stands.
- **Why:** the README's example was refused when it was run again for the recording, with the same code. That raised a doubt about every published number.
- **Result:** the totals held, 41 of 65 both times, with the same refusals. But only 10 of 34 lists were identical.
- **What we had assumed:** temperature 0 and a fixed seed would make runs repeatable. They did within a session, in a check of one request, but not across sessions.
- **The example was replaced.** The new one is a locked test case. It gave the same six rules three times, then eight rules in a fourth run. The important rule was there every time, sixth in the official run and fifth in the fourth.
- **Alternatives rejected:**
  - *Swap the example and say nothing.* A reader who reruns the tool would find out.
  - *Save the six searches and reuse them.* It would make demos repeatable and hide the problem from users.
  - *Use the repeat as the score.* The first score stands.
- **Shortcomings:** one repeat only. The exact technical cause inside Ollama was not traced. No example can be promised to repeat, so the limits section gives the real number.

### 58. Remove the demo video
- **Decision:** a short video was made with code from saved runs, then removed the same day. A slide deck replaces it.
- **Why:** the owner did not want the video. A deck can be read at any speed, and presented in an interview.
- **Alternatives rejected:**
  - *Keep both.* Two versions of one story must both be kept correct.
  - *Record it again with a human voice.* The owner chose a deck instead.
- **Kept:** the three real runs it showed, in `docs/examples/`.
- **Shortcomings:** nothing now shows the tool running live. The old video can still be found in the repository's history.

### 59. Explain the project in a slide deck
- **Decision:** 14 slides tell the story in order: the problem, the tool, the test, the result, why it fell short, the fixes and the next steps. It has speaker notes.
- **Why:** the owner asked for a business deck. A deck can be presented in an interview and read alone.
- **Why these slides:** the missed target gets a slide of its own. The failed fix and the wrong refusal are shown, because they say more about the work than the successes do.
- **How the facts were kept right:** the example and both refusals are shortened from the saved runs in `docs/examples/`. Charts use the published scores.
- **Alternatives rejected:**
  - *A PowerPoint file.* The deck can be exported to one, and a PDF opens the same way for everyone.
  - *A live demo in the deck.* The models run only on the owner's computer.
  - *Lead with what worked.* The score is below target, and hiding that would undo the point of the project.
- **Caught while checking:** one line said the four rules above the key rule mattered less. Nobody has judged that, so it now says only that the key rule came fifth.
- **Changed after review:** the owner removed a slide listing what the project cannot claim, and the closing note on who did what. Both are still in the README.
- **Shortcomings:** its numbers are typed in, so a new score means editing slides by hand. It repeats the README and results page. Read alone, it does not say that no expert has checked the answer key. It only lists that check as a next step. The public copy is a PDF, so it has no animation or speaker notes, and it must be made again after any edit to the slides.

### 60. Say "no LLM", not "no AI", about plain search
- **Decision:** the README, results, results page, reports and slides now say plain search uses "no LLM". No score changed.
- **Why:** the old words were "no AI" in the slides, and "no AI model" or "no model" elsewhere. That was wrong. Plain search uses two small models, nomic-embed-text to match by meaning and a BGE reranker to sort the results. Neither one writes text. The first correction said "no language model". The owner changed it to "no LLM", because both search models are built on language model technology.
- **How it was found:** the owner asked how search could work with no model.
- **Alternatives rejected:**
  - *Compare with keyword search alone, which uses no AI.* That would be a different baseline. The fair question is what the LLM adds to the search it is given.
- **Shortcomings:** there is still no score for keyword search alone on the locked cases.

## Open questions

1. The Borrowing and Lending Master Direction names rupee borrowing regulations from 2000 as its base. RBI also lists FEMA 3(R), amended in 2025 and 2026, which is not in the corpus. How they fit together is unresolved.
2. The problem rests on one direct experience and second-hand accounts from meetings. No PMs or compliance reviewers have been interviewed yet.
3. Are any of the three models good enough at this task? **Answered.** Not yet. The best one finds 60% of core rules against a target of 80%.
4. Some live paragraphs contain relief that has ended. INT paragraphs 27(4) and 32(7) have notes lifting a rate limit "until August 31, 2026", and the corpus was retrieved in December 2026. The text is current, but the relief is not. **Addressed in entry 30** with notices. Code prints the notice next to the provision. In the one scenario that tests this, no model claimed the relief was live, but none pointed out that it had ended either.
5. The same words can be replaced in one place and live in another. The old nominee rule for SNRR accounts is still the rule for NRO accounts in Schedule 3. A superseded flag must follow the citation, not the wording.
6. Two amendment notifications repeat text that is already in the consolidated regulations. **Resolved in entry 26.** The Master Direction and the regulations still overlap, so the same rule can appear under two citations.
7. Search reached 67% of core rules at first and 85% with the wider search. The screening step then loses most of that gain. A better way to screen is the next thing to try, along with a stronger embedding model.
8. The next version to test keeps the refusal step and goes back to the shorter list. It needs new test cases, because both sets have now been seen.
9. No compliance professional or other subject matter expert has checked the answer key for the test set. Only two AIs and the project owner have seen it.
