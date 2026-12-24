# Ship: merge, release, publish

Goal: finished work reaches users safely, and can be undone. Merging (with the `merge` setting at `user`), deploying and publishing are red zone: the user approves each one, and the hooks ask too.

## 1. Before anything leaves the machine

- The slice is done (`wp slice done` succeeded) or its open checks are waived by the user.
- Run `/code-review` and `/simplify` when available, and fix what matters.
- Projects with security at `full`: get a `security` lens review of the whole change set, not only the last slice.
- `git status` is clean, no secrets or local files are staged, and the tests pass on the branch.

## 2. Branch, commits, pull request

- Branch names follow Conventional Branch (`feature/…`, `bugfix/…`, `hotfix/…`, `release/v1.2.0`, `chore/…`) and commits follow Conventional Commits (`feat(cart): …`, `fix: …`, `!` for breaking changes), unless the project keeps its own standard. One purpose per commit.
- The pull request says, in plain words: what changes for users, why, the evidence (checks and verdicts, waivers), the risks, and how to roll it back.
- Merge according to the `merge` setting: `user` means the user merges or explicitly tells you to; `auto` means you may merge once checks are green.

## 3. Release (when a version goes out)

- Choose the version by SemVer from the commits: breaking → major, `feat` → minor, `fix` → patch. Before 1.0.0, say what the version means to the user.
- Update `CHANGELOG.md` (Keep a Changelog style) and write release notes in the user's language, for users, not developers.
- Platform releases: store listings, screenshots, privacy labels and age ratings must match what the app does; check the store's current rules first.
- Prefer a staged rollout or a feature flag for risky changes. Write the rollback step before releasing: the previous version to restore, and what to do with data written in between.

## 4. Deploy or publish

Show the user the exact command, the target (environment, store, registry) and what it costs, then wait for approval. After it runs, verify it worked (the health check, the live page, the store status) and report what you saw.

## 5. After

Update the backlog (`wp backlog close <id> --status done`, or follow up open P1 items), and run the learn playbook if something worth keeping came up.
