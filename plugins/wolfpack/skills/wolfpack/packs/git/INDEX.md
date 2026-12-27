# Git pack

Standard: Conventional Commits 1.0.0 (https://www.conventionalcommits.org/en/v1.0.0/) for messages and Conventional Branch 1.1.0 (https://conventionalbranch.org/) for branch names, unless the project keeps its own. The hooks enforce both forms; this pack holds what they cannot check: one change per commit, a body that says why, clean shared history.

## When it applies

Every project in a git repository. `light` is the default. Raise it to `full` when several people or agents push to the same repository, when releases or changelogs are generated from commits, or when the project keeps its own convention that needs writing down.

## Light: self-check while building

1. Each slice or fix has its own short-lived branch `<type>/<desc>` (`feature/shared-lists`, `bugfix/percent-discount`), cut from the current main.
2. Each commit message is `type(scope)!: summary` in the imperative, and the body says why when the summary alone does not.
3. One logical change per commit: tests with the code they prove; a rename or reformat in its own commit, never mixed with behaviour.
4. Nothing generated, local or secret is staged: build output, dependencies, `.env`, logs, editor files are in `.gitignore` before the first commit that could include them.
5. Pushed history is never rewritten: no amend, rebase or force-push on a branch someone else has, and never on main. The hook stops a force-push unless the branch's work is already in main; with `merge: user` it asks before a push to main.

## Full: pick the conventions and the flow

Decide once, as Directional decisions with `wp decide`, and write them in the profile row:

- **Convention:** the defaults above, or the project's own (then disable the two convention rules in `.wolfpack/policy.json`: `{"disable": ["git-commit-format", "git-branch-name"]}`, and name the convention in the row; safety rules stay on).
- **Merge style:** squash merge (one commit per pull request, its title is the commit message) or merge commits (keeps every commit, so every commit must be clean). Default: squash.
- **Flow:** trunk-based with short branches (default), or long-lived `develop` and `release/` branches only when several versions are maintained at once.
- **Breaking changes:** marked with `!` and a `BREAKING CHANGE:` footer, because the release pack turns them into a major version.

Example "Scope / level" cell: `Conventional Commits 1.0.0, Conventional Branch 1.1.0 · squash merge · trunk-based`.

## The lens review (`lens:git`)

Read `git log <base>..HEAD` and the diff stat, not the code. One row per finding:

1. A commit mixes purposes, or its type does not match what changed (a `fix` that adds a feature, a `chore` that changes behaviour).
2. A breaking change without `!` or the footer: an API, schema, config key, CLI flag or stored format that old callers or data can no longer use.
3. A tracked file that should be ignored or is secret. A secret is P0: rotate it first, then clean history (`ref/history-hygiene.md`).
4. The pull request title would not pass as the squash commit, or the description lacks what changes, why, the evidence and how to roll back.

Verdict BLOCK only for a secret, a missing breaking-change mark, or history rewritten on a shared branch; the rest are fixes before merge.

## Sections (`ref/`)

| File | Read it when the work has |
|---|---|
| `commits.md` | a commit message, a pull request title, a breaking change, a blocked commit |
| `branches.md` | a new branch, a branch name the hook refused, a release or hotfix branch |
| `history-hygiene.md` | rebase or merge, squash, amend, revert, lost work, a committed secret or large file |
