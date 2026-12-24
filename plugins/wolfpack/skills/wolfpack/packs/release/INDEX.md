# Release pack

Standard: Semantic Versioning 2.0.0 (https://semver.org/spec/v2.0.0.html) for version numbers and Keep a Changelog 1.1.0 (https://keepachangelog.com/en/1.1.0/) for the changelog; staged rollout and a known rollback path for getting a version to users. Store rules change often: look them up in the store's current docs before each store release.

## When it applies

A version goes to people who did not build it: an app store release, a production deploy users notice, a package on a registry, a desktop download. A prototype only the user runs is `none`. Raise it to `full` for store apps, packages others depend on, paid products, or any product where a bad release cannot be undone in minutes.

## Light: self-check while building

1. The version bump matches the change: breaking → major, new feature → minor, fix → patch (read from the commits since the last tag; `!` or `BREAKING CHANGE:` means major).
2. `CHANGELOG.md` has an entry for every user-visible change, in the user's words ("Lists can now be shared with family"), not commit messages.
3. The release is tagged (`v1.4.0`) on a commit whose CI is green, and the artifact released is the one CI built from it.
4. The rollback path is written before the release: the previous version to restore, how, and what happens to data written in between.
5. Nothing goes to production, a store or a registry without the user's go. It is red zone; the deploy and publish hooks ask too.

## Full: pick the cadence and the rollout

Decide with the user (Foundational if it changes cost, store accounts or the support promise; otherwise Directional), record with `wp decide`, and write in the profile row:

- **Cadence:** on demand (each merged change can ship; most web products) or a release train (a fixed rhythm, typical for store apps where each release costs review time).
- **Rollout:** all at once, staged by percentage, or behind feature flags. Default for store apps: the store's phased or staged release.
- **Rollback rule:** roll back (restore the previous version) or roll forward (ship a fix), and the trigger that decides it, such as crash rate or error rate above a named number.
- **Versioning before 1.0.0:** what 0.y.z promises users; when 1.0.0 happens.
- **Mobile:** the minimum supported version, and whether a forced update path exists.

Example "Scope / level" cell: `SemVer 2.0.0 · Keep a Changelog 1.1.0 · on demand · web: all at once + flags · iOS/Android: phased release, rollback by flag`.

## The lens review (`lens:release`)

Before a release, read the diff since the last tag, the changelog entry and the checklist (`ref/release-checklist.md`). One row per item: pass with evidence, fail, or `not verifiable` with the steps for the user (store consoles, production dashboards). BLOCK when the version contradicts a breaking change, a migration cannot run alongside the old version, the rollback path is missing, or the store listing or privacy label no longer matches what the app does.

## Sections (`ref/`)

| File | Read it when the work has |
|---|---|
| `versioning-and-changelog.md` | choosing a version, pre-releases, tags, writing the changelog or release notes |
| `rollout-and-rollback.md` | feature flags, staged or phased rollout, a release train, rollback or roll-forward, forced updates |
| `release-checklist.md` | a release about to go out: web, backend, mobile store or package registry |
