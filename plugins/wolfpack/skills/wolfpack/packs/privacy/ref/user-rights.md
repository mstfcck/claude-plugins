# User rights and their code paths

Each right a market's law gives a person needs a real path in the product: a screen, an API, or a written manual process with an owner. "Nowhere" is a finding. Which rights apply, and the answer deadline, come from the research in `laws-to-check.md`. Not legal advice.

## Map: right → what the code must do

| Right | The product must | Code path to point at | Common gap |
|---|---|---|---|
| Access (a copy) | gather every item in the inventory for this person, including derived data and processors' copies where the law asks | export job, admin tool, or support runbook | logs, analytics and files left out |
| Correction | let the person fix wrong data, or support fixes it | profile edit, support tool | fields only an admin can change, with no route for the person |
| Deletion | delete or anonymise the person's data everywhere, and tell processors | account deletion handler, background job, processor API calls | soft delete only; search index, cache, object storage, analytics, e-mail lists missed |
| Export (portability) | give the data the person provided in a common machine-readable format (JSON, CSV) | export endpoint or job | only a PDF; only the profile, not the content |
| Objection / restriction | stop a given use (marketing, profiling) while keeping the account | settings flags checked by the code that does the use | flag stored but never read by the job |
| Withdraw consent | stop the processing based on that consent, as easily as it was given | consent settings, banner re-open link | trackers keep running until reload; no way back to the banner |
| Opt-out of sale or sharing (some US states) | honour an opt-out link and browser signals where required | research decides; often a footer link and a header check | — |
| Human review of automated decisions | route a person to a human and explain the decision | support process, decision log | no record of why the decision was made |

## Deletion: design checklist

1. List every store from the inventory's "Stored in" and "Recipients" columns. The deletion handler covers each, or the inventory says why it keeps the data (a law that requires it, with the source).
2. Decide per table: hard delete, anonymise (keep the row, remove the person), or keep under a legal duty. Record it in the inventory. The data pack's `retention-deletion.md` covers cascades and soft delete.
3. Processors: call their deletion API or document the manual step. Analytics and e-mail tools often have one.
4. Backups: deleted data ages out with the backup retention; the inventory states that period. Do not restore deleted people from a backup without re-applying deletions.
5. Make it testable: a test creates a user with data in every store, deletes them, and checks each store is clean.
6. Confirm the person's identity before deleting, and send a confirmation afterwards.

## Access and export: design checklist

1. The export is built from the inventory, not from "the user table".
2. It runs as a job if it is large, and the download link expires and needs the person signed in.
3. It never includes other people's personal data beyond what is needed (for example, the names of people in a shared chat may need thought; flag it for the lawyer list).
4. The format is documented and stable.

## Handling a request that arrives by e-mail or support

Write a short runbook next to the inventory: how identity is checked, who handles it, the deadline from the research, where the request and the answer are logged, and how processors are told. Until the product has self-service paths, this runbook is the path.

## Lens questions for a change

- Does the change add data that the access export and the deletion handler do not reach yet?
- Does it add a processor that must be told about deletions?
- Does it add a use of data that a person may object to, and is there a flag the code checks?
- Does it change a consent text? Then the version stored with each consent changes too.
