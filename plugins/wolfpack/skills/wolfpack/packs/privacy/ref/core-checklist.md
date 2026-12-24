# Core privacy checklist

Built on the principles of the EU GDPR (Regulation (EU) 2016/679). The article numbers show where each principle comes from; the wording is our own, not the law's. A row is a check on the product. Whether a market's law asks for it, or asks for more, comes from the research in `laws-to-check.md`. Not legal advice.

Results: `pass` / `fail` / `n/a` / `not verifiable`. Evidence for every `pass`.

## P1 Purpose and minimisation

| ID | Check | GDPR |
|---|---|---|
| P1.1 | Each personal data item the change collects or creates has an inventory row with a stated purpose. | Art. 5, 30 |
| P1.2 | Nothing is collected that the purpose does not need. Optional fields are optional in the code. | Art. 5 |
| P1.3 | Data is used only for the purposes in its inventory row. A new purpose is a new row and a new decision. | Art. 5, 6 |
| P1.4 | Defaults protect the person: sharing, public profiles, tracking and marketing are off until the person turns them on. | Art. 25 |
| P1.5 | Where the purpose works without knowing who the person is, the data is anonymous or pseudonymous. | Art. 5, 25 |

## P2 Legal basis and consent

| ID | Check | GDPR |
|---|---|---|
| P2.1 | Each purpose has one legal basis in the inventory, chosen by the user and recorded with `wp decide`. | Art. 6 |
| P2.2 | Where the basis is consent: a clear action by the person, for one named purpose, before processing starts. No pre-ticked box; not bundled with the terms. | Art. 4, 7 |
| P2.3 | Withdrawing consent is as easy as giving it, and the code stops the processing when it is withdrawn. | Art. 7 |
| P2.4 | The product stores who consented, when, and to which version of the text. | Art. 7 |
| P2.5 | Non-essential cookies, trackers and SDKs do not load before the choice the market's law asks for. | ePrivacy rules; research |
| P2.6 | Marketing messages go only to people the market's law allows, and each has a working opt-out. | Art. 21; research |

## P3 Transparency

| ID | Check | GDPR |
|---|---|---|
| P3.1 | The privacy notice names who is responsible, each purpose and basis, recipients, retention, rights, transfers abroad, and how to complain. | Art. 13, 14 |
| P3.2 | The notice is shown at or before collection, in every supported language, in plain words. | Art. 12 |
| P3.3 | The notice and the app store privacy declarations match what the code does after this change. | Art. 5, 13 |

## P4 The person's rights

Code paths for each right: `user-rights.md`.

| ID | Check | GDPR |
|---|---|---|
| P4.1 | A person can get a copy of their data, including what this change adds. | Art. 15 |
| P4.2 | A person can correct their data. | Art. 16 |
| P4.3 | Deletion reaches the data this change adds, and the third parties that received it. | Art. 17, 19 |
| P4.4 | Export in a common machine-readable format, where the law gives that right. | Art. 20 |
| P4.5 | A person can object to, or restrict, a use of their data where the law gives that right. | Art. 18, 21 |
| P4.6 | A request is answered inside the market's time limit, after checking who is asking. | Art. 12 |

## P5 Retention and deletion

| ID | Check | GDPR |
|---|---|---|
| P5.1 | Each data item has a retention period in the inventory. "Forever" needs a reason. | Art. 5 |
| P5.2 | The code deletes or anonymises data when the period ends: main store, logs, analytics, caches, search indexes, exports, files. | Art. 5, 17 |
| P5.3 | Deleting an account deletes or anonymises the person's data. What a law makes the product keep is listed with that law. | Art. 17 |
| P5.4 | The inventory says how long deleted data stays in backups. | Art. 5 |

## P6 Sharing, processors and transfers

| ID | Check | GDPR |
|---|---|---|
| P6.1 | Every third party that receives personal data (SDK, API, analytics, crash reporting, e-mail, payments, AI provider) is in the inventory. | Art. 28, 30 |
| P6.2 | Each third party gets only the fields its job needs. | Art. 5, 25 |
| P6.3 | A data processing agreement exists with each processor (often the provider's standard DPA; the user accepts it). | Art. 28 |
| P6.4 | Data leaving the region: the inventory names the country and the transfer mechanism the research found. | Art. 44–49 |
| P6.5 | Data sent to an AI provider: the inventory says which data, and whether the provider keeps it or trains on it. | Art. 5, 28 |

## P7 Special cases

| ID | Check | GDPR |
|---|---|---|
| P7.1 | Special categories (health, biometrics, religion, political opinion, sexual orientation and the like) are collected only under the condition the law sets, recorded in the inventory. | Art. 9 |
| P7.2 | Children: the product knows each market's age rule and does what it asks (age gate, parental consent, no profiling). | Art. 8; research |
| P7.3 | A software-only decision with a legal or similarly serious effect on a person: the person can get human review and an explanation. | Art. 22 |
| P7.4 | Likely high-risk processing (large scale, special categories, systematic monitoring, new technology) has an impact assessment, or a flag to the user to get one. | Art. 35 |

## P8 Protection

| ID | Check | GDPR |
|---|---|---|
| P8.1 | The security pack covers this data (V14 and the chapters it touches), or the profile says why security is `none`. | Art. 32 |
| P8.2 | No personal data beyond the inventory in logs, errors, analytics events, URLs or crash reports. | Art. 5, 32 |
| P8.3 | Test data, fixtures, seeds and screenshots hold no real person's data. | Art. 5, 32 |
| P8.4 | A written procedure says how a breach is detected, who is told, and in what time limit (from the research). | Art. 33, 34 |
| P8.5 | Staff, admin and support access to a person's data is limited to who needs it, and logged. | Art. 5, 32 |

## P9 Accountability

| ID | Check | GDPR |
|---|---|---|
| P9.1 | The inventory is updated in the same slice as the code. | Art. 30 |
| P9.2 | Each legal judgement not settled by an official source is listed under "For a lawyer" in the review. | Art. 24 |

## Pitfalls that fail reviews

- An analytics or crash SDK that sends the user ID, e-mail or IP by default. Read its configuration, not its marketing page.
- "Soft delete" that never hard-deletes: the account is gone from the screen but not from the database.
- Personal data in a URL (`?email=`): it lands in server logs, proxies and the referrer header.
- Consent banner that loads trackers on page load and only hides them after "Reject".
- Copying production data into staging or a developer's machine.
