# New test cases to review

12 new invented cases, drafted by AI. The requests were written before looking up any rule and before building any fix. No compliance expert has checked them. None describe a real feature or a real review. This page is generated from `eval/fresh.json`.

## Standard cases

### F01. Sending inheritance money abroad

> When an NRI client sells a house they inherited in India, let them send the full sale amount abroad in one go from the app.

| Core rule | Where it is |
|---|---|
| An NRI may send up to USD 1 million abroad per financial year from sale proceeds or inherited assets, with documents to prove it. | FED Master Direction No. 13/2015-16, paragraph 3.2 or FEMA 13(R)/2016-RB, regulation 4(2) or FED Master Direction No. 14/2015-16, Part II, paragraph 6.8 |
| More than USD 1 million in a year needs Reserve Bank approval first. | FED Master Direction No. 13/2015-16, paragraph 4.1 or FEMA 13(R)/2016-RB, regulation 7 |

**Questions a reviewer would ask:** What proof of inheritance will the app collect? What happens when the sale is worth more than the yearly limit?

### F02. Switching a deposit to foreign currency

> Let NRI clients switch an NRE fixed deposit into an FCNR(B) deposit before it matures, with one tap and no loss of interest.

| Core rule | Where it is |
|---|---|
| A penalty must be charged when an NRE deposit is closed early to move into an FCNR(B) deposit. | RBI/DOR/2025-26/153, paragraph 29 |

**Questions a reviewer would ask:** How will the penalty be shown before the client taps? Has the deposit run for the minimum period?

### F05. Family trusts

> Build a fast onboarding flow for family trusts that our NRI clients have set up. Ask only for the trustee's passport.

| Core rule | Where it is |
|---|---|
| Opening an account for a trust needs a set of documents, such as the trust deed and PAN, or the list for unregistered trusts. | RBI/DOR/2025-26/169, paragraph 35 or RBI/DOR/2025-26/169, paragraph 36 |
| The bank must identify the people behind the trust, including the author, the trustee and the main beneficiaries. | RBI/DOR/2025-26/169, paragraph 38 or RBI/DOR/2025-26/169, paragraph 5(1)(iv)(c) to 5(1)(iv)(d) |

**Questions a reviewer would ask:** Is the trust registered, and in which country? Who are the beneficiaries and who controls the trust?

### F07. Overdrawing an NRE account

> Let top NRI clients overdraw their NRE savings account for a few weeks while a transfer from abroad is on its way.

| Core rule | Where it is |
|---|---|
| An NRE savings account may be overdrawn for at most two weeks and up to Rs 50,000. | FEMA 5(R)/2016-RB, Schedule 1, paragraph 9(e) to 9(h) |

**Questions a reviewer would ask:** What limit and period will the app allow? What money will clear the overdraft?

### F09. Rating a relationship manager

> After each call, let clients abroad rate their relationship manager out of five and leave a comment.

**Not covered:** Rules on customer feedback are not in the corpus.

### F10. News and podcast

> Add a daily Indian market news feed and a short podcast to the app for clients living overseas.

**Not covered:** Rules on publishing market news are not in the corpus.

### F12. Yearly video recap

> Show clients abroad a yearly video recap of their time with the bank, like music apps do.

**Not covered:** Rules on using client data for marketing are not in the corpus.

## Edge cases

### F03. Renewing a matured deposit

> If a client abroad forgets to renew a matured NRE deposit, renew it for them automatically at the old rate, backdated to the maturity date.

| Core rule | Where it is |
|---|---|
| Interest on renewed NRE deposits must follow the bank's approved rate policy, the same for all customers. | RBI/DOR/2025-26/153, paragraph 7 |
| The rate on an NRE deposit may not be higher than on a comparable domestic deposit. | RBI/DOR/2025-26/153, paragraph 27(4) to 27(7) |

**Questions a reviewer would ask:** Did the client agree to automatic renewal when the deposit was opened? Why would the old rate apply if rates have changed?

**Not covered:** The corpus has rules on renewing overdue domestic and FCNR(B) deposits, but none was found for NRE deposits.

**The trap:** the relief has ended and the tool must say so.

### F04. Switching off monitoring

> Relationship managers say alerts annoy our biggest NRI clients. Switch off transaction monitoring for clients their manager vouches for.

| Core rule | Where it is |
|---|---|
| The bank must monitor certain transactions, such as large or unusual ones, and match the level of monitoring to the client's risk. | RBI/DOR/2025-26/169, paragraph 40 or RBI/DOR/2025-26/169, paragraph 41 |
| The bank must run software that raises alerts when transactions do not fit the client's risk and profile. | RBI/DOR/2025-26/169, paragraph 55 |

**Questions a reviewer would ask:** Which alerts are false, and can the rules behind them be tuned instead? Who is responsible if a manager vouches for the wrong client?

### F06. Relying on another bank's checks

> If a client already passed identity checks at our partner bank abroad, skip ours and open the account straight away.

| Core rule | Where it is |
|---|---|
| A bank may rely on checks done by a third party only under set conditions, such as getting the records immediately. | RBI/DOR/2025-26/169, paragraph 22 |

**Questions a reviewer would ask:** Is the partner regulated, and in which country? Who is responsible if the partner's check was wrong?

### F08. Sanctions checks after opening

> To speed up sign-up for clients abroad, run the sanctions list check in a monthly batch instead of before the account opens.

| Core rule | Where it is |
|---|---|
| The bank must make sure a client is not on the sanctions lists. | RBI/DOR/2025-26/169, paragraph 17(9) to 17(12) or RBI/DOR/2025-26/169, paragraph 56 |
| The check must run when the relationship starts, and again from time to time. | RBI/DOR/2025-26/169, paragraph 57 |

**Questions a reviewer would ask:** What happens to money that moves before the monthly check? Which lists are checked, and how often are they updated?

### F11. Will-writing service

> Offer NRI clients a will-writing service in the app, run by a partner law firm.

**Not covered:** Rules on offering legal services or writing wills are not in the corpus.
