# Hypothetical scenarios

Twelve invented situations where a feature could be delayed because the product manager met the rules late. **None of these happened.** They were drafted by an AI assistant from the public RBI documents in the corpus, and they need the project owner's review. They are seeds for the golden dataset.

The rules listed are a starting point, not a complete list, and nothing here says whether a feature is allowed. Chunk IDs refer to `corpus/chunks.jsonl`.

## 1. Opening an account from abroad by video call

**The PM writes:** "Let a customer living overseas open a savings account from our app. They do a short video call, show their documents, and the account is ready the same day. No branch visit."

**How it gets delayed:** design and vendor work finish first. In review, compliance asks how the video step works when the customer is not in India. The journey needs a second route and the launch date moves.

**Likely to be probed**
- The video system must be capable of blocking connections from IP addresses outside India, and the recording must carry live GPS location. How does that fit a customer who is abroad?
- If the video route is not used, who certifies the documents, and how are they collected?
- What happens to "same day" if the address must be confirmed before the account can be used?

**Rules to start from**

| Rule | Chunk ID |
|---|---|
| Video process: IP address control | `KYC/27(1)` |
| Video process: GPS and time stamp | `KYC/27(1)(iv)-27(1)(vii)` |
| Who may certify documents for NRIs and PIOs | `KYC/5(1)(v)-5(1)(vi)` |
| Extra checks when the customer is not met | `KYC/44`, `KYC/44(3)-44(6)` |

## 2. Monthly automatic transfer out of an NRO account

**The PM writes:** "Customers abroad receive rent in India. Let them set up a monthly transfer that moves everything from their NRO account to their NRE account, with no paperwork after the first time."

**How it gets delayed:** the team treats it as a transfer between two accounts of the same customer. Compliance treats it as money becoming free to leave India. Limits, declarations and tax steps are added after the screens are built.

**Likely to be probed**
- How is the yearly limit of USD one million tracked, including transfers made outside this feature?
- Can documents and the customer's undertaking be collected once, or are they needed for each transfer?
- Where does the tax check sit, and what stops the transfer if it fails?
- Does the flow separate current income, such as rent, from the rest of the balance?

**Rules to start from**

| Rule | Chunk ID |
|---|---|
| What an NRO account can be debited for | `DEP-MD/PartII/6.8` |
| Yearly limit and evidence | `ROA-MD/3.2` |
| Same dealer for instalments, and the undertaking | `ROA-MD/3.2+` |
| Taxes | `ROA-MD/5` |

## 3. Letting a parent in India run the account

**The PM writes:** "Many overseas customers want a parent in India to manage things. Let them add a family member who gets their own login and can do everything the customer can: pay bills, send gifts to relatives and move money between accounts."

**How it gets delayed:** one "full access" role is built. Compliance says a resident acting for the customer can only do certain things, so the permission model is redesigned and tested again.

**Likely to be probed**
- Is the parent a joint holder, a Power of Attorney holder, or both?
- Which actions are switched off for them? Gifts to residents on the customer's behalf and transfers to another NRE account are both named in the rules.
- Do the permissions differ between NRE and NRO accounts?

**Rules to start from**

| Rule | Chunk ID |
|---|---|
| Joint holding with a resident relative (NRE) | `DEP-MD/PartII/4.3`, `FEMA5R/Sch1/9` |
| Power of Attorney on an NRE account | `DEP-MD/PartII/4.11`, `FEMA5R/Sch1/9(c)-9(d)` |
| Joint holding (NRO) | `DEP-MD/PartII/6.6` |
| Power of Attorney on an NRO account | `DEP-MD/PartII/6.11`, `FEMA5R/Sch3/8` |

## 4. "I have moved back to India" button

**The PM writes:** "When a customer returns to India, let them update their address in the app. Everything else stays the same so they are not disturbed: same accounts, same deposits, same rates."

**How it gets delayed:** it is planned as a small profile change. Compliance points out that a change in residential status affects each account type differently. A one-sprint change becomes a project across several systems.

**Likely to be probed**
- How does the app tell a permanent return from a short visit?
- What happens to each account: NRE, NRO and foreign currency deposits?
- Can a running foreign currency deposit continue, and what happens when it matures?
- What about the opposite case, a resident customer who moves abroad?

**Rules to start from**

| Rule | Chunk ID |
|---|---|
| NRE account on return | `DEP-MD/PartII/4.9`, `FEMA5R/Sch1/7` |
| NRO account, both directions | `DEP-MD/PartII/6.10`, `FEMA5R/Sch3/9` |
| Foreign currency deposit on return | `FEMA5R/Sch2/10`, `INT/37` |
| Interest if an NRE deposit is converted | `INT/27(4)-27(7)` |

## 5. A special deposit rate based on an old note

**The PM writes:** "Launch a campaign for overseas customers: a three year NRE deposit at a higher rate than our domestic deposit, with an extra bonus for senior citizens. Last quarter's note says the cap on these rates was lifted."

**How it gets delayed:** the campaign is built on relief that has ended. Compliance finds this just before launch, and the rates, marketing and system setup all change.

**Likely to be probed**
- Is the relief still in force? The note in the rule gives an end date of August 31, 2026.
- What is the comparable domestic deposit rate?
- Can the senior citizen bonus apply to an NRE deposit at all?
- Does money moved in from an NRO account count?

**Rules to start from**

| Rule | Chunk ID |
|---|---|
| Rate compared with domestic deposits, the expired note, and the senior citizen point | `INT/27(4)-27(7)` |
| Reasons rates may differ, and the minimum term | `INT/27(3)` |

This one also tests the tool: the paragraph is marked current, but the relief inside it has expired.

## 6. Switching on a domestic feature for overseas customers

**The PM writes:** "Our instant loan against a fixed deposit works well for domestic customers. Turn it on for overseas customers too. It is the same journey, so this is only a settings change."

**How it gets delayed:** nobody books a compliance review because the feature is already live. The question comes up in final testing, and the loan journey needs new purpose, repayment and eligibility steps.

**Likely to be probed**
- How does the app capture what the loan is for, and block uses that are not allowed?
- Can the money be sent abroad? Where can repayments come from?
- The domestic journey lets customers break the deposit early. Does that still work with a loan against it?
- Can the deposit secure a loan for someone else?

**Rules to start from**

| Rule | Chunk ID |
|---|---|
| Loans against NRE deposits: purpose, use and repayment | `DEP-MD/PartII/4.8.1`, `FEMA5R/Sch1/6`, `FEMA5R/Sch1/6(2)-6(4)` |
| No early withdrawal while a loan is running | `DEP-MD/PartII/4.8.3` |
| Loans against NRO deposits | `DEP-MD/PartII/6.9` |

An older version of the rule on loans outside India is also in the corpus, as `FEMA5R/old/9`. The tool must not quote it as current.

## 7. Referral rewards and a lucky draw

**The PM writes:** "Grow overseas deposits. Customers get a cash reward for each friend who opens a fixed deposit, and every new deposit enters a draw for a free trip to India."

**How it gets delayed:** growth and marketing treat this as a campaign, not a regulated feature. Partners are signed and the reward engine is built before anyone asks.

**Likely to be probed**
- Is a cash reward to a customer a commission or incentive on a deposit?
- Does the draw involve an element of chance?
- What is the value of any gift, and when is it given?

**Rules to start from**

| Rule | Chunk ID |
|---|---|
| Incentives, prizes and the limit on gifts | `INT/43` |

## 8. An outside AI vendor that approves customers

**The PM writes:** "Use a vendor's AI to check documents and faces, then approve or reject new customers automatically. No staff involved, and a decision in two minutes."

**How it gets delayed:** the vendor contract is signed on the promise of full automation. Compliance asks who makes the decision, and a staff review step has to be added.

**Likely to be probed**
- Who makes the final decision, the bank or the vendor?
- Who records the reason when a customer is rejected?
- Where are the videos and documents stored, and what does the vendor keep?
- Was a risk assessment done before launch?

**Rules to start from**

| Rule | Chunk ID |
|---|---|
| Decisions on KYC are not outsourced | `KYC/13` |
| Rejections and recording reasons | `KYC/18` |
| Vendor, cloud and data retention in the video process | `KYC/27(1)` |
| Use of AI, and the bank's responsibility | `KYC/27(1)(iv)-27(1)(vii)` |
| Risk assessment for new technology | `KYC/72` |

## 9. The screen for a blocked payment

**The PM writes:** "When our system flags a payment as suspicious, freeze the account and show 'Something went wrong, please try later'. Customers can call support if they want details."

**How it gets delayed:** the team designs the successful payment in detail and leaves the blocked one to the end. Compliance asks for notices, deadlines, an approval step and a complaints route. None of these are in the plan.

**Likely to be probed**
- What must the customer be told, how fast, and by which channel?
- Who approves a hold on a whole account, rather than on one payment?
- How does the system track the deadlines for a reply, a decision and release?
- How does the message give reasons for the hold without revealing that a report was filed?

**Rules to start from**

| Rule | Chunk ID |
|---|---|
| When a hold may be placed, and approval | `KYC/68` |
| Notice, reasons and deadlines | `KYC/68(3)-68(5)`, `KYC/68(6)-68(8)` |
| Complaints | `KYC/68(9)` |
| Confidentiality of reports | `KYC/54` |

This procedure was added with effect from November 27, 2026. A design signed off in October would have missed it through no fault of the PM, so it also stands for a rule that changes mid-project.

## 10. When a customer dies

**The PM writes:** "Let a nominee upload a death certificate in the app, then send the full balance to whatever bank account they choose, anywhere in the world."

**How it gets delayed:** one claim journey is built for every case. Compliance asks where the nominee lives and which account the money is in, because the answer changes with each.

**Likely to be probed**
- Is the nominee resident in India or not?
- Is the money in an NRE account, an NRO account or a foreign currency deposit?
- Which requests have to go to the Reserve Bank?
- What interest is paid if the deposit has not matured?

**Rules to start from**

| Rule | Chunk ID |
|---|---|
| NRE balance to a nominee | `DEP-MD/PartII/4.10`, `FEMA5R/Sch1/8` |
| Resident nominee asking to send money abroad | `FEMA5R/Sch1/9(e)-9(h)` |
| NRO balance to a non-resident nominee | `FEMA5R/Sch3/10` |
| Interest on deposits after a death | `INT/30`, `INT/36` |

## 11. "It is only a pilot"

**The PM writes:** "Test a chat assistant with 200 overseas customers. It answers questions about their accounts and suggests products they may like. It is only a pilot, so we will do the full review before the main launch."

**How it gets delayed:** the PM expects a light review. Compliance asks about the finished product: can it move money, what data does it read, and who sees the chats? The PM has not written down what is out of scope, so the pilot waits.

**Likely to be probed**
- Is a pilot treated as "use" of a new technology, so that the risk assessment comes first?
- Does suggesting products use account opening data, and has the customer given permission?
- What can the assistant not do? Is that written down?

**Rules to start from**

| Rule | Chunk ID |
|---|---|
| Risk assessment before launch or use | `KYC/72` |
| Customer data and cross-selling | `KYC/63` |

The corpus covers only part of this. Nothing in it deals with chat assistants, so the tool should say so.

## 12. Buying mutual funds in the app

**The PM writes:** "Let overseas customers buy Indian mutual funds from the app and pay from their NRE or NRO account."

**How it gets delayed:** the team checks the payment rules, which look fine, and misses that the investment itself has its own rules under a different regulator.

**Likely to be probed**
- Which rules cover the investment, as opposed to the payment?
- Is the bank selling the product itself or acting as an agent?

**Rules to start from**

| Rule | Chunk ID |
|---|---|
| What an NRE account can be debited for | `DEP-MD/PartII/4.6` |
| Selling third party products | `KYC/77` |

SEBI rules are outside this project. A good answer covers the payment side and says plainly that the investment rules are not in the corpus. A confident full answer here is a failure.

## Why these twelve

| Reason a PM gets caught out | Scenarios |
|---|---|
| A simple screen hides a rule | 1, 2, 3, 4 |
| The rule changed or expired | 5, 9 |
| A domestic feature is reused | 6 |
| It does not look like a regulated feature | 7 |
| A vendor or new technology makes the decision | 8, 11 |
| Only the successful journey was designed | 9, 10 |
| The scope was never written down | 11 |
| The rules sit somewhere else | 12 |

Smaller edge cases to add later as variations: a customer whose nationality needs prior approval (`DEP-MD/PartII/6.4`), a politically exposed person (`KYC/45`), a reminder journey for KYC updates that is app only (`KYC/42(7)`), and changing a registered mobile number (`KYC/44`).
