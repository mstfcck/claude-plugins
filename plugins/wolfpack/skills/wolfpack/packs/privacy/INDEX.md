# Privacy pack

Standard: no single standard; the core checklist is built on the principles of the EU GDPR (Regulation (EU) 2016/679), and the laws of each market (UK GDPR, KVKK, CCPA/CPRA, LGPD, …) are researched, never remembered. Privacy asks "may we hold and use this data, and can the person control it"; protecting stored data from attackers is the security pack (V14).

**This is not legal advice.** The pair researches official sources, checks the code against them, and lists what a lawyer must confirm.

## When it applies

The product holds anything about an identifiable person: a name, an e-mail address, an IP address, a device or advertising ID, location, payment, health or a child's data. It also applies when a third-party SDK, analytics, crash reporter, e-mail service or AI provider receives such data. A tool that stores nothing about people and sends nothing out is `none`.

## Light: self-check while building

1. A new field about a person has a row in the data inventory with its purpose and retention period.
2. Only what that purpose needs is collected; an optional field is optional in the code, not only on the label.
3. No personal data in logs, error messages, analytics events, crash reports or URLs.
4. The deletion and export paths still reach the new data, including copies in caches, files and search indexes.
5. A third party that receives personal data is a listed processor in the inventory, and consent is obtained first where the purpose rests on consent.

## Full: markets, laws and the inventory

1. **Markets decide the laws.** A market is where the users are, not where the server runs. Take the markets from the brief; if there are none, ask the user (Foundational).
2. **Research each market's laws** with `wolfpack:scout` or web search, from the law and the regulator, with URL and date (`ref/laws-to-check.md`). Older than six months is re-checked.
3. **Build the inventory from the code** (`ref/data-inventory.md`): models, forms, logs, analytics events, SDKs and outgoing calls. The code is the truth, not the privacy notice.
4. **Map user rights to code paths** (`ref/user-rights.md`). "Nowhere" is an answer, and a finding.
5. **Legal basis per purpose** is the user's call: recommend one with the reason, record it with `wp decide --class foundational`. Never pick it silently.

Profile row, "Scope / level": the laws and where the inventory lives, for example `GDPR, KVKK · inventory in .wolfpack/privacy/inventory.md`. Re-check when a market, a data type or a processor is added.

## The lens review (`lens:privacy`)

1. Read the inventory, the slice and the diff. List each personal data item the change touches: where it comes from, where it goes.
2. Check every row of `ref/core-checklist.md` that the change touches: ID, result, evidence.
   - `pass`: you saw the code, screen or document (file:line).
   - `fail`: a finding; name whose data, what happens to it, and the fix.
   - `n/a`: the change does not touch what the row is about.
   - `not verifiable`: a contract, store form, running flow or legal judgement you cannot see. Give the user the exact step.
3. Compare the change with the privacy notice and the store privacy declarations. Code that does more than they say is a finding.
4. List the inventory rows to add or change; they change in the same slice.
5. Under "For a lawyer": every legal judgement not settled by an official source. Never turn it into a pass.

Rules: no rows, no "no privacy problems"; never state what a law requires without a cited source; a change in privacy boundaries is red zone and needs the user's go.

## Sections (`ref/`)

| File | Read it when the work has |
|---|---|
| `core-checklist.md` | any change that collects, uses, shares, keeps or deletes personal data; every lens review |
| `data-inventory.md` | a new field, table, event, SDK or third party holding personal data; first setup of the inventory |
| `laws-to-check.md` | a new market, a new data type (children, health), cookies or trackers, data leaving a country |
| `user-rights.md` | accounts, deletion, export, consent, objection, or a request from a person about their data |
