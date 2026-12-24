# Safe migrations

A migration is safe when the code running before it and the code running after it both work against the schema at every moment of the deploy. Locks, timeouts and engine-specific behaviour differ by database and version: check the database's own documentation for the exact statement (Context7 or the vendor's docs), never assume.

## Expand / contract

Breaking changes are split into steps that each ship alone:

| Step | Schema | Code |
|---|---|---|
| 1. Expand | add the new column or table (nullable, or with a default) | still reads and writes the old one |
| 2. Dual write | — | writes both; reads the old one |
| 3. Backfill | copy old → new in batches | — |
| 4. Switch reads | — | reads the new one; still writes both |
| 5. Contract | drop the old column or table, after a backup | uses only the new one |

Steps 1–4 are reversible by deploying the previous code. Step 5 is destructive: backup, restore tested, user's explicit go.

## Patterns for common changes

| Change | Safe way | Unsafe in one step |
|---|---|---|
| Rename a column | add new, dual write, backfill, switch, drop old | `RENAME COLUMN` while old code runs |
| Drop a column | stop reading and writing it in code first; drop in a later deploy | drop while code still selects it (ORMs often select all columns) |
| Add NOT NULL | add nullable, backfill, then add the constraint (validate separately where the engine allows) | add NOT NULL with no default on a big table |
| Change a type | new column of the new type, backfill, switch | `ALTER TYPE` that rewrites a large table under lock |
| Add an index on a large table | use the engine's online or concurrent option | a plain create that blocks writes |
| Add a foreign key | add it without checking existing rows, then validate, where the engine supports it | add and validate under a long lock |
| Split a table | expand/contract as above, with a backfill job | move data and drop in one migration |
| Large backfill | batches with a limit, resumable, outside the deploy migration | one `UPDATE` over millions of rows inside the migration |

## Checklist per migration

1. Works with the currently deployed code (old code, new schema).
2. Has a down step that has been run once, or the slice says it is forward-only and names the backup and restore step.
3. Locks: know which lock the statement takes and how long; set a lock timeout where the engine supports it so a deploy fails fast instead of stalling the app.
4. Runs in a transaction where the engine allows DDL in transactions; if not, each step is safe to re-run.
5. Tested against a copy of production-sized data, or the slice states the table sizes and why it is fast.
6. Data changes (backfills, fixes) are idempotent and logged with a count of rows touched.
7. The migration tool's history table is the single source of truth; nobody changes the schema by hand.

## Integrity in the schema

Put the rules where every writer must obey them:

- NOT NULL for fields the product always needs.
- Foreign keys with an explicit ON DELETE (restrict, cascade or set null) chosen for each relation.
- Unique constraints for natural keys (e-mail per tenant, slug, external IDs), case rules decided.
- Check constraints for ranges and enums (quantity ≥ 0, status in a set).
- Money as integer minor units or a decimal type, never floating point.
- Timestamps with time zone, stored in UTC.

## Indexes

- An index serves a query that exists. Check with the engine's query plan (`EXPLAIN`, `EXPLAIN ANALYZE`) on realistic data.
- Composite index column order follows the query's equality columns first, then range or sort.
- Foreign key columns used in joins or cascades usually need an index.
- Each index slows writes and uses storage: drop the ones no query uses (the engine's usage statistics say which).
- Multi-tenant tables: the tenant column leads the index.

## Pitfalls

- An ORM's auto-sync or "push" mode used on production: it may drop columns. Use versioned migrations.
- A migration that runs at app start on every instance at once.
- Editing a migration that has already run somewhere else.
- Default values computed in code that the migration cannot reproduce for existing rows.
