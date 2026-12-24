---
type: profile
path: .wolfpack/profile.md
status: draft | approved
owner: lead
max_lines: 60
---
# Project profile

Depth: none = not applicable · light = checklist, self-checked · full = standard pack + verifier lens.
Raise a depth only with evidence. Keep this file at 60 lines or fewer.

## Commands
- build: Pending
- test: Pending
- lint: Pending
- lint-file: Pending   # fast check for one file, {file} = its path; runs after each edit
- typecheck: Pending
- run: Pending
- outside-sandbox: Pending   # commands that only work outside the sandbox (a renderer, git push), comma-separated: the builder leaves them to the lead
- never-commit: Pending   # paths `slice done --commit` never stages, comma-separated globs (recordings, large media)

## Disciplines
| Discipline | Depth | Scope / level | Why (evidence) | Tools |
|---|---|---|---|---|
| product | light | | | |
| platform | light | | | |
| design | none | | | |
| accessibility | none | | | |
| security | none | | | |
| privacy | none | | | |
| performance | light | | | |
| architecture | light | | | |
| qa | light | | | |
| git | light | Conventional Commits 1.0.0, Conventional Branch 1.1.0 | | |
| licensing | none | | | |
| data | none | | | |
| test-strategy | light | | | |
| ci-cd | light | | | |
| release | none | | | |
| cost | none | | | |

## Path triggers
<!-- Project paths that pull a discipline into a slice, one line per discipline: `- security: src/auth/**, api/admin/**`. `wp check` notes a full discipline whose paths the slice touched without its lens. -->

## Overrides
<!-- The user's own decisions that differ from a pack's standard, with their words and a date. -->

## Log
