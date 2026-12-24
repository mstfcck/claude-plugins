# Data pack

Standard: no single standard; built on the expand/contract (parallel change) pattern for schema migrations, the 3-2-1 backup rule with a tested restore, and integrity enforced by the database itself. Which data is personal and how long it may be kept is the privacy pack; this pack makes the schema, migrations, backups and deletions safe.

## When it applies

A database, a schema or migration folder, files or object storage that hold user data, a cache that is the only copy of something, an import or export job, or a change to how data is deleted. A product with no stored state (a static site, a stateless tool) is `none`.

## Light: self-check while building

1. The migration can be reversed (a down step that works), or a backup is taken first and the restore step is written in the slice.
2. No column or table is dropped or renamed in one step on live data; it goes expand → migrate → contract over separate deploys.
3. Each new query has an index that serves it, or a measured reason it does not need one (small table, `EXPLAIN` output).
4. Rules the data must obey are in the schema: NOT NULL, foreign keys, unique and check constraints, not only in application code.
5. Seed, fixture and test data contain no real person's data.

## Full: pick the scope

Scope is the stores and the guarantees the product needs. Decide with the user (Foundational) the parts that are costly to change:

- **Store and hosting** (which database, managed or self-run, region): ties to the privacy pack's data location.
- **Recovery targets**: how much data may be lost (RPO) and how long the product may be down (RTO) after a failure. A hobby app may accept a day; a shop may accept minutes. The targets pick the backup method.
- **Deletion model**: hard delete, soft delete with a purge job, or anonymise; per entity, matching the privacy inventory's retention.

Profile row, "Scope / level": the stores, the recovery targets and the migration tool, for example `Postgres 16 (managed) · RPO 24 h, RTO 4 h · migrations via Prisma · restore tested 2026-11-30`. Re-check when a store is added, the data grows by an order of magnitude, or a market with data-location rules is added.

## The lens review (`lens:data`)

1. Read the migration files and every query the diff adds or changes.
2. For each migration: is it backward compatible with the code that is running now (old code + new schema)? Does it lock a large table? Is there a down step or a backup + restore step? (`ref/migrations.md`)
3. Destructive steps (drop, truncate, delete without a narrow WHERE, type narrowing): BLOCK unless a fresh backup, a tested restore and the user's explicit go are recorded. Deleting data is red zone.
4. New queries: index present, or the reason. N+1 patterns in loops.
5. Constraints: what could put bad data in (missing FK, nullable field that is always required)?
6. Deletion paths: does the new data cascade or get purged as the privacy inventory says? (`ref/retention-deletion.md`)
7. Record each result with evidence (file:line, `EXPLAIN` output, test name). No evidence, no pass.

## Sections (`ref/`)

| File | Read it when the work has |
|---|---|
| `migrations.md` | a schema change, a data backfill, a column rename or drop, a new index on a large table |
| `backup-restore.md` | a new store, a destructive change, a deploy that touches data, setting recovery targets |
| `retention-deletion.md` | account or record deletion, soft delete, cascades, purge jobs, retention periods |
