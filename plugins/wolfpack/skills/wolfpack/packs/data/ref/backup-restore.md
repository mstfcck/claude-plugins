# Backups and a tested restore

A backup that has never been restored is a hope, not a backup. The product's recovery targets decide the method:

- **RPO** (recovery point objective): how much recent data may be lost.
- **RTO** (recovery time objective): how long the product may be down while restoring.

Set both with the user as a Foundational decision; write them in the profile row.

## Choosing a method

| Targets | Typical method | Notes |
|---|---|---|
| RPO a day, RTO hours | daily automated snapshot or dump, kept for a set period | the cheapest; fine for early products |
| RPO minutes, RTO an hour | managed database with point-in-time recovery (continuous log archiving) | check the provider's retention window and restore time in its docs |
| RPO near zero, RTO minutes | replica in another zone or region, plus point-in-time recovery | a replica copies mistakes too: it is not a backup on its own |

Provider features, retention windows and their prices change: look them up in the provider's current documentation and cost pages, cite URL and date.

## The 3-2-1 rule

At least three copies of the data, on two different kinds of storage, one of them off-site (another region or account). For cloud products: the live database, the provider's automated backups, and an export to storage in a separate account or region that the main credentials cannot delete.

## What to back up

- The database.
- Object storage and uploaded files (versioning or replication; a database backup does not include them).
- Secrets and configuration needed to rebuild (in a secret manager, not in the backup files).
- Anything that is the only copy: a cache or queue used as a store, a third-party service's data the product depends on (check if it offers export).

## Restore drill

Do it when the store is set up, after any change to the backup method, and on a schedule (for example quarterly):

1. Restore the latest backup into a separate environment, never over production.
2. Time it. Compare with the RTO.
3. Check the data: row counts per table, the newest record's timestamp (compare with the RPO), a sample read through the app.
4. Write the date, the duration and the steps in the profile row or a runbook next to it.
5. Delete the restored copy if it holds personal data, per the privacy pack.

## Before a destructive change

Red zone: the user gives an explicit go. The slice records:

1. A fresh backup or snapshot taken just before, with its ID.
2. The exact restore command or console steps for that backup.
3. A check that the backup is readable (list it, or restore one table to a scratch database).
4. What will be lost between the backup and a restore, if anything.

## Security of backups

- Encrypted at rest; keys managed apart from the backup itself.
- Access limited; deletion of backups needs separate permission (protection against a compromised account or ransomware). Many providers offer locked or immutable backups: check their docs.
- Retention matches the privacy inventory: deleted personal data lives on in backups for the backup retention period, and the inventory says how long.

## Pitfalls

- Backups that run but fail silently: alert on failure and on "no backup in N hours".
- A backup in the same account and region as production, deletable with the same key.
- Dumps that skip some schemas, extensions or sequences.
- Restoring old data that includes people who asked to be deleted: re-apply the deletion log after restore.
- Dev and staging seeded from production backups with real personal data.
