# Release checklist

Work through it before asking the user for the go. Each line gets pass with evidence, fail, or `not verifiable` with the steps the user must do (store consoles, production dashboards, a real device). Skip sections that do not apply and say so.

## Every release

- [ ] All slices in the release are done, or their open checks are waived by the user (`wp waive`).
- [ ] CI is green on the exact commit to be tagged; the artifact to release was built by CI from it.
- [ ] The version follows from the changes since the last tag (`versioning-and-changelog.md`); breaking changes mean major.
- [ ] `CHANGELOG.md` has the version, today's date and user-worded entries; `[Unreleased]` is empty again.
- [ ] Release notes are written for users, in the user's language.
- [ ] The rollback path is written: previous version, steps, who runs it, data written in between.
- [ ] The watch signals and their limits are named, and the user knows where to see them.
- [ ] Disciplines at `full` that the release touches have their lens reviews (security on the whole change set, privacy for new data, accessibility for new screens).
- [ ] Dependency audit and secret scan ran on the release commit.
- [ ] The user said go for this exact version and target. The publish or deploy command and its cost were shown first.

## Web and backend

- [ ] Migrations run before the new code needs them and work with the old version still running; tested on a copy of production-like data.
- [ ] New configuration and secrets exist in production (the user set them; names checked, values not seen).
- [ ] Feature flags for unfinished work are off in production.
- [ ] Deployed to staging first; the smoke test passed there.
- [ ] After deploy: health check, the main user path tried on the live site, error rate watched.
- [ ] Caches and CDNs: old assets still served to open sessions, or a deliberate purge.

## Mobile store release

- [ ] Version and build number both raised; the build number is higher than every earlier upload, rejected ones included.
- [ ] Tested on a real device of the oldest supported OS version, and on the newest.
- [ ] The backend accepts this version and every older version still in use.
- [ ] A forced update path exists (or its absence is a recorded decision).
- [ ] Store listing, screenshots, "What's new", privacy label or data safety form, age rating and permissions text match this version. Checked against the store's current rules.
- [ ] Phased or staged release turned on, unless the user chose otherwise.
- [ ] Review time planned for, including a possible rejection; nothing time-critical depends on approval day.
- [ ] Signing keys and store credentials are the user's: they upload or approve submission.

## Package or library

- [ ] The public API diff is reviewed: nothing removed or changed without a major version.
- [ ] Deprecations from earlier releases removed only in a major.
- [ ] The packed contents checked (a dry-run pack lists the files): no tests, secrets or local files inside, nothing missing.
- [ ] Installs and works in a clean project on the supported runtime versions.
- [ ] Published from CI where possible; pre-releases use a pre-release version and tag so default installs do not get them.
- [ ] Licence file and third-party notices included (licensing pack).

## Hotfix

- [ ] Branch from the released tag (`hotfix/<what>`), not from main with unreleased work.
- [ ] A regression test for the bug.
- [ ] Patch version; changelog entry under Fixed or Security.
- [ ] The fix also lands on main, so the next release does not bring the bug back.

## After

- [ ] Tag pushed; host release created with the notes (the hook asks).
- [ ] Watched the signals for the agreed time; told the user what was seen.
- [ ] Backlog updated (`wp backlog`); follow-ups as P1 items.
