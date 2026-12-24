# Rollout and rollback

## Cadence

| Choose | When |
|---|---|
| On demand (continuous delivery) | web and backend with automated tests and a fast rollback; each merged change can go out |
| Release train | store apps (each release waits for review), products with customers who need notice, teams that batch QA; a fixed rhythm, and what misses the train waits for the next |
| Release branch per version | the train needs a frozen candidate while main moves on (git pack, branches) |

On a train, unfinished work merges behind a flag rather than holding the train.

## Feature flags

- A flag lets merged code stay off for users until it is ready, turn on for some users, and turn off without a release.
- Default off in production. Name it for the feature (`shared-lists`), not the ticket.
- Each flag has an owner and a removal date. Remove the flag and the dead path once it is fully on; old flags become untested branches.
- Test both states of the flag while it exists.
- A flag service is often a paid third party and sees user identifiers: Foundational, and a privacy question. A config value or a database row is enough for small products.
- On mobile, flags fetched from a server are the only fast way to turn something off, because a new binary waits for store review and user updates.

## Staged rollout

| Platform | What exists | Look up |
|---|---|---|
| Web, backend | canary (a small share of traffic or servers first), blue-green (switch all traffic between two versions), percentage by flag | the hosting platform's deploy options |
| Apple App Store | phased release of automatic updates over several days; can be paused; users can still update by hand | App Store Connect help, current phased release behaviour |
| Google Play | staged rollout to a chosen percentage; can be raised, halted and resumed | Play Console help, staged rollouts |
| Package registries | no rollout; pre-release versions (`-beta.1`) and dist-tags let early adopters opt in | the registry's docs |

Rules that change the result:

- Decide the watch signals and their limits before starting: crash-free rate, error rate, latency, sign-in success, payments succeeding, support messages. "Looks fine" is not a signal.
- Hold each stage long enough for real use to reach the new code (a full day covers daily patterns).
- Staged rollout limits who gets a bad version; it does not undo it for those who already have it.

## Rollback or roll forward

| Situation | Prefer |
|---|---|
| Web or backend, previous artifact still available, no data change | roll back: redeploy the previous artifact |
| The problem is in a flagged feature | turn the flag off |
| A database migration already ran | roll forward with a fix, unless the migration was written to be reversed and tested both ways |
| Mobile app already installed by users | roll forward: halt the rollout, ship a fixed build with a higher version, turn off by flag meanwhile; stores do not reinstall an older version |
| A package on a registry | publish a fixed version; deprecate or yank the bad one where the registry allows; never overwrite |
| Data was corrupted | stop the writes first (flag, maintenance mode), then restore or repair; the data pack has backup and restore |

Write the rollback path before release: the exact previous version or artifact, the command or console steps, who runs it, how long it takes, and what happens to data written by the new version. Data written in a new format must still be readable by the old version, or rollback is not really available: say so before release.

## Mobile specifics

- Store review takes time and can reject; never plan a fix that "goes out today" through a store. Check current review times in the store's docs and plan for a rejection.
- Users update late or never. The backend must serve every app version still in use; know the oldest supported one.
- Forced update: the app asks the backend for a minimum supported version at start and blocks with an update screen below it. Build this before it is needed: an app without it cannot be forced later. Android also offers an in-app update API; look up its current behaviour. iOS has no built-in forced update.
- Expedited review exists for critical fixes on some stores; it is a request, not a promise.
- Store listing, screenshots, privacy labels, data safety forms and age ratings must match the new version. Look up each store's current rules before submitting.
- Over-the-air updates for JavaScript or asset bundles (where the framework offers them) must stay within the store's rules on changing app behaviour; look them up.

## After the release

- Watch the signals for the agreed time, then tell the user what you saw.
- A rollback or a bad release gets a short note in `lessons.md` via the learn playbook: what failed, how it was noticed, what check would have caught it.
