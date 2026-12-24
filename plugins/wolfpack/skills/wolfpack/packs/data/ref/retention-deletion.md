# Retention and deletion

How long each kind of data is kept is set in the privacy pack's inventory. This file covers how the schema and jobs carry that out, so that a delete really deletes and nothing breaks when it does.

## Choose a deletion model per entity

| Model | What happens | Use when | Watch out |
|---|---|---|---|
| Hard delete | the row is removed | no reason to keep it; personal data at the end of retention | cascades; references from other tables; files in object storage |
| Soft delete + purge | a `deleted_at` flag hides the row; a job hard-deletes after a grace period | an undo window, or support needs a short recovery period | every query must filter the flag; unique constraints must ignore deleted rows; the purge job must exist and run |
| Anonymise | the row stays; personal fields are cleared or replaced | the record is needed for totals, accounting or integrity (orders, invoices) | free-text fields, file attachments and logs still name the person |
| Keep under a duty | kept for a period a law requires (tax, accounting) | the research names the law and period | separate it from active data; delete at the end of the duty |

Record the model per entity in the slice or in the inventory's Notes. Choosing it for personal data is part of the privacy decision.

## Cascades

- Choose ON DELETE per foreign key on purpose: `CASCADE` for owned children (a user's sessions), `RESTRICT` where deletion must be handled first (an order with payments), `SET NULL` where the link is optional.
- Draw the tree from the entity being deleted (the user) to everything that points at it. Each edge has a rule.
- A cascade over large trees can lock many rows: delete in batches through a job instead.
- ORMs may cascade in application code only; the database must agree, or a direct SQL delete leaves orphans.

## Places a delete must reach

Check each, from the inventory's "Stored in" column:

- main tables, and join tables;
- object storage (uploads, generated files, exports);
- search indexes and caches;
- queues and pending jobs that carry the data;
- analytics and logs, where the privacy inventory says they hold personal data;
- third-party processors (call their deletion API);
- backups (age out with the backup retention; re-apply deletions after a restore).

## Purge and retention jobs

1. One job per retention rule, named after the rule ("delete unverified accounts after 30 days").
2. Runs on a schedule, in batches, idempotent; logs how many rows it removed.
3. Alerts when it fails or has not run.
4. Tested: create old records, run the job, check they are gone and the newer ones stay.
5. Dry-run mode for the first runs on production, with the count shown to the user before the real run (deleting data is red zone).

## Soft delete pitfalls

- A query or an admin export that forgets the filter shows deleted data.
- A unique e-mail blocks re-sign-up after deletion: use a partial unique index that ignores deleted rows, or clear the field.
- "Deleted" accounts still receive e-mails because the mailing list is a separate store.
- The purge job was never written, so soft delete became "keep forever".

## Test for a full account deletion

Create a user with data in every store the inventory lists, delete the account through the real path, then assert each store has no trace (or only the anonymised rows the model allows). Keep this test when new data is added: the privacy light check 4 relies on it.
