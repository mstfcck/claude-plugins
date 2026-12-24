# Versioning and changelog

Sources: Semantic Versioning 2.0.0, https://semver.org/spec/v2.0.0.html, and Keep a Changelog 1.1.0, https://keepachangelog.com/en/1.1.0/. Summarized in our own words; the specs are the authority.

## SemVer in short

`MAJOR.MINOR.PATCH`, each a plain number without leading zeros.

- MAJOR: an incompatible change to the public interface. Resets minor and patch to 0.
- MINOR: new behaviour that is backward compatible, or something marked deprecated. Resets patch.
- PATCH: backward-compatible bug fixes only.
- A released version is never changed. A mistake ships as a new version.
- `0.y.z` is initial development: anything may change at any time. `1.0.0` declares the public interface stable.
- Pre-release: a hyphen and dot-separated labels, `2.0.0-beta.1`. It sorts before `2.0.0`.
- Build metadata: a plus sign, `2.0.0+build.57`. It does not change precedence.

SemVer needs a declared public interface. Say what it is for this product, because "breaking" is judged against it:

| Product | Public interface |
|---|---|
| Library or SDK | its exported API and documented behaviour |
| HTTP API | endpoints, request and response shapes, status codes, auth |
| CLI | commands, flags, output that scripts parse, exit codes |
| App (web, mobile, desktop) | what users rely on: features, saved data, links, integrations; many apps use SemVer loosely as a release counter, which is fine if written down |

## From commits to the next version

| Commits since the last tag contain | Next version (1.x and later) | In 0.y.z |
|---|---|---|
| `!` or `BREAKING CHANGE:` | major | minor (by convention; write the project's rule down) |
| `feat` | minor | minor or patch, per the project's rule |
| only `fix`, `perf` | patch | patch |
| only `docs`, `test`, `ci`, `chore`, `refactor`, `style`, `build` | no release needed | no release needed |

Tools can compute this from Conventional Commits (semantic-release, release-please, changesets, git-cliff, commitizen, and others). Choosing one is a Directional decision; look up its current setup. A tool's suggestion is checked against the diff: a `fix` that changes an API is still breaking.

## Store and platform numbers

- Mobile stores keep two numbers: the user-facing version (SemVer-like) and a build number that must increase with every upload. Track both; the build number is usually set by CI.
- Some platforms limit the format (numbers only, a maximum per part). Look up the store's current rules.
- A rejected or withdrawn store build still used its build number: the next upload needs a higher one.

## Tags

- Tag the release commit `v<version>` (`v1.4.0`), annotated, on main or the release branch, after CI is green on that exact commit.
- Never move or reuse a tag. Fix by releasing the next version.
- Pushing tags and creating host releases (`gh release create`) is publishing: the hook asks.

## Keep a Changelog

`CHANGELOG.md`, newest version first, written for people, not generated from `git log`.

```markdown
## [Unreleased]

## [1.4.0] - 2026-12-16
### Added
- Share a list with up to five family members.
### Fixed
- Percent discount codes now take the percentage off, not a fixed amount.
```

- Headings per version: `## [version] - YYYY-MM-DD` (ISO date). Keep an `[Unreleased]` section at the top and move its entries under the new version at release time.
- Change types, only those that apply: Added, Changed, Deprecated, Removed, Fixed, Security.
- Link each version to its diff (compare URL) at the bottom of the file.
- A yanked release (pulled for a serious problem) is marked `[YANKED]` next to its heading; it is not deleted.
- Deprecations are announced in a release before the removal.

## Writing entries and release notes

- Say what changed for the person using it, in their words: "Lists can be shared with family", not "add ListShareService".
- Breaking changes and Removed items say what the reader must do now.
- Security entries say what was at risk and whether users must act, without giving a recipe for the attack before most users have updated.
- Store "What's new" text is shorter and friendlier than the changelog, in each store language the app supports. Write it in the user's language and check the store's length limit.
- Internal-only changes (refactors, CI, tests) do not appear.
