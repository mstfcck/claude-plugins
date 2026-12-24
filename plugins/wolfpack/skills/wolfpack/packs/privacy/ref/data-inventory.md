# Data inventory

The inventory is the map of every personal data item the product holds. A lens review checks a change against it. Keep it at the path the profile row names (default `.wolfpack/privacy/inventory.md`). It changes in the same slice as the code.

## Template

```markdown
# Personal data inventory

Markets: <from the brief> · Laws: <from research, with links> · Last checked: YYYY-MM-DD

| Data item | Whose | Source | Purpose | Legal basis | Retention | Stored in | Recipients / processors | Leaves region? | Notes |
|---|---|---|---|---|---|---|---|---|---|
| e-mail address | account holder | sign-up form | sign-in, account messages | contract | account life + 30 days | Postgres `users.email`, backups 35 days | e-mail service (processor) | yes: US, mechanism per research | |

## Processors
| Processor | What it does | Data it gets | Region | DPA in place? | Keeps or trains on data? | Source (URL, date) |
|---|---|---|---|---|---|---|

## Consent records
| Purpose | Where asked | Text version | Where stored | How withdrawn |
|---|---|---|---|---|
```

## How to fill it

1. **Start from the code, not from memory.** Look at:
   - database schemas, models and migrations;
   - forms and API request bodies;
   - files and uploads (photos carry location metadata);
   - logs and error reports (what is written on each request);
   - analytics events and their properties;
   - third-party SDKs in the dependency list and their default data collection;
   - outgoing HTTP calls (payments, e-mail, AI providers, webhooks);
   - client storage (cookies, localStorage, mobile keychain);
   - backups and exports.
2. **One row per data item and purpose.** The same e-mail used for sign-in and for a newsletter is two rows: two purposes, maybe two legal bases.
3. **Purpose** in plain words a user would understand: "send the receipt", not "business needs".
4. **Legal basis** is recommended by the pair and decided by the user (`wp decide --class foundational`). Write "pending" until then. The bases available differ per law; take them from the research.
5. **Retention** is a period and the event that starts it ("12 months after last sign-in"). Include how long deleted data survives in backups.
6. **Stored in**: the exact place (table and column, bucket, service), so a reviewer can open it.
7. **Recipients**: every third party, even if "only" for analytics or crash reports. Read each SDK's documentation for what it collects by default and cite the URL and date.
8. **Leaves region**: the country of each processor's servers, from its own documentation. The transfer mechanism comes from research, not memory.

## What counts as personal data

Anything about an identifiable person, directly or by combination: name, e-mail, phone, address, IP address, device and advertising IDs, cookie IDs, precise location, photos and voice, payment data, user-generated content that names people, and behaviour linked to an account. Special categories (health, biometrics, religion, political opinion, sexual orientation, ethnicity, union membership) and children's data get their own flag in Notes.

## Signs the inventory is wrong

- A column, event property or SDK in the code with no row.
- A row with "TBD" retention older than one slice.
- A processor with no region or no source link.
- The privacy notice lists a recipient the inventory does not, or the other way round.
