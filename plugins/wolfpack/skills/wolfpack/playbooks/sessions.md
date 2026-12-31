# Sessions: parallel slices, shared notes, outside sources

Read this when the work runs in more than one session, or when code must follow something outside the repository.

## Two slices at once

- Start the second slice with `wp slice start S-NNN --parallel`. Each slice needs a write scope (`wp slice new --write "<glob>"`), and the scopes must not overlap. If the running slice has none, add a `## Write scope` to its file and run `wp slice amend S-NNN --reason "…"` first.
- Name the slice in every command for it: `wp next S-NNN`, `wp check S-NNN`, `wp slice done S-NNN`, `wp slice await "…" --id S-NNN`, `wp waive <check> --id S-NNN --reason "…"`. Without a name, a command acts on the active slice.

## Sessions on branches of their own

- Sessions that start from the same `main` would all make the same next S-, D- and B-number. Give each one a range before it creates anything: `wp ids 200` in the first, `wp ids 300` in the second. The range holds for that checkout only; `wp ids off` ends it. Choose hundreds that no open branch uses. Once a project uses ranges, a new checkout on a branch takes a free one by itself.
- Merge `main` into your branch in the checkout, not with the button on GitHub, then run `wp merge`, also when git reports no conflict. It merges the state files and the lists from both sides, stages them, and names what does not fit together. You merge only the files it leaves. Then commit.
- Two branches made the same number: `wp renumber S-NNN` on the branch that is not in `main` yet, before the merge (`git merge --abort` first when it is open). It works for D- and B-numbers too. Never rename a slice by hand or with a script: receipts are signed.
- The receipt chain is broken: `wp chain --repair` puts the original receipts back from the git history.

## Who owns a slice

- The session that starts or resumes a slice owns it. Another session that runs a `wp` command for it gets a warning, and the Stop hook in that session does not wait for that slice's checks.
- To take a slice over on purpose, run `wp slice resume S-NNN` in the new session. It also starts a fresh verify-round budget for the slice.

## Shared notes

- Write working notes that other sessions need with `wp note add <topic> "…"`; give the first note of a topic `--summary "…"`. Read them with `wp note list` and `wp note show <topic>`. Do not leave loose files for this.

## Outside sources

- When the code must follow something outside the repository (a design canvas, an API spec), pin its version: `wp source pin <name> <version> --probe "<command that prints the live version>"`.
- `wp source check` compares the pin with the live version, and `wp slice done` warns when it moved on. Record where the code and the source differ with `wp source note <name> "…"`.
