# Branch names and branch flow

Source: Conventional Branch 1.1.0, https://conventionalbranch.org/. Summarized in our own words; the spec is the authority.

## Form

`<type>/<description>`. The trunk branches `main`, `master` and `develop` have no prefix.

| Type | Use it for |
|---|---|
| `feature/` (or `feat/`) | a new feature or a slice that adds behaviour |
| `bugfix/` (or `fix/`) | a bug fix through the normal flow |
| `hotfix/` | an urgent fix for what is live, cut from the released code |
| `release/` | preparing one release: `release/v1.2.0` |
| `chore/` | no product behaviour: dependencies, tooling, docs, CI |
| `ai/`, `claude/`, `codex/`, `copilot/`, `cursor/` | a branch an AI coding tool created; valid as it is |

Description rules: lowercase letters, digits and hyphens between words; dots only inside versions. No uppercase, underscores, spaces or slashes after the type. No hyphen or dot at the start or end, and never two in a row. Add a ticket number when there is one: `feature/issue-123-family-lists`.

The hook checks names when a branch is created or renamed (`git switch -c`, `git checkout -b`, `git branch`, `git worktree add`).

## From the work to the name

| The work | Branch |
|---|---|
| A slice that adds behaviour | `feature/<slice-title-in-a-few-words>` |
| A bug fix (fix playbook) | `bugfix/<what-was-wrong>` |
| A fix that must reach users now, while main has unreleased work | `hotfix/<what>` from the release tag |
| Dependency update, tooling, CI, docs | `chore/<what>` |
| Stabilizing a version while main moves on | `release/v<version>` |
| The session already runs on `claude/…` | keep it |

Keep the description short and in user terms: `feature/shared-lists`, not `feature/s-014-implement-list-sharing-service-and-ui`.

## When the hook refuses a name

- Rename before the first push: `git branch -m <new-name>`.
- Already pushed, no pull request: push the new name, delete the old remote branch, tell the user.
- An open pull request: keep the name. Pushing a renamed branch and deleting the old one closes the pull request on most hosts.
- The project has its own naming: disable `git-branch-name` in `.wolfpack/policy.json` with the user's agreement, record it with `wp decide`, and name the convention in the profile.

## Flow choices

| Situation | Flow |
|---|---|
| One product version live, continuous delivery or frequent releases | trunk-based: short branches from main, merged within a day or two |
| A mobile app or library where one version is frozen for review while main moves | trunk-based plus a `release/` branch per version; fixes land on main first, then are cherry-picked |
| Several versions supported at once (LTS) | long-lived `release/` branches per supported line |
| A team already uses `develop` | keep it; feature branches start from and merge into `develop` |

Pitfalls:

- Long-lived feature branches drift and end in big, risky merges. Split the slice or hide unfinished work behind a flag instead.
- A branch per person, not per change, mixes purposes and cannot be reviewed.
- Delete branches after merge, locally and on the remote, so the list shows only live work.
- Before starting, update main (`git fetch` and branch from `origin/main`), so the branch does not start from stale code.
