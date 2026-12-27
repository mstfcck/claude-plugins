# History hygiene: rebase, squash, revert, recover

The one rule: history that only you have may be rewritten; history someone else may have (pushed and shared, or on main) is only added to.

## Rebase or merge to update a branch

| Situation | Do |
|---|---|
| Your branch, not pushed | rebase on `origin/main` freely |
| Your branch, pushed, its work not in main yet | merge `origin/main` into it and push normally; the hook stops a force-push |
| Your branch, its pull request merged, reused for new work | start it again from `origin/main`, then `git push --force-with-lease origin <branch>`; or take a new name |
| A branch others commit to, or with review comments tied to commits | merge `origin/main` into it; no force-push |
| main, develop, a release branch | never rebase; only merge or fast-forward |

`--force-with-lease` refuses when the remote moved since your last fetch, so it does not overwrite someone's push. Plain `--force` does, so the hook always stops it. Name the remote and the branch, and run a fetch as its own command before.

## Merge styles into main

| Style | Main gets | Choose when |
|---|---|---|
| Squash merge | one commit per pull request; its title is the message | default; branch commits can be messy, main stays readable |
| Merge commit | every branch commit plus a merge commit | each branch commit is clean and worth keeping |
| Rebase and merge | every branch commit, linear, no merge commit | each commit is clean and the team wants linear history |

With squash merge, fix-up commits on the branch are fine: they disappear. With the other two, clean the branch before merge.

## Cleaning your own unpushed commits

- Last commit, message or a forgotten file: `git commit --amend` (not after pushing to a shared branch).
- An older commit: `git commit --fixup=<sha>`, then `GIT_SEQUENCE_EDITOR=true git rebase -i --autosquash <base>`; the editor variable makes the rebase run without an interactive editor.
- Split a mixed commit: `git reset HEAD~1`, then stage and commit each part (`git add -p` is interactive; stage by file or with `git add <path>`).
- A conflict mid-rebase you cannot resolve with confidence: `git rebase --abort` and ask.

## Undoing something that is pushed

| Goal | Do |
|---|---|
| Undo a commit on main or a shared branch | `git revert <sha>`: a new commit; message `revert: <original summary>` with `Refs: <sha>` |
| Undo a merged pull request | `git revert -m 1 <merge-sha>` for a merge commit; a normal revert for a squash commit |
| Re-apply after a revert | revert the revert; after a reverted merge commit, merging the same branch again does not bring the changes back |
| Undo local uncommitted changes in one file | `git stash push <file>`; the hook stops `git restore <file>`, because no commit can bring the changes back |

Never `git reset --hard` or force-push main to undo a release. Revert, and let the pipeline deploy the revert (the release pack has the rollback path).

## Recovering lost work

- `git reflog` lists where HEAD and branches pointed, including commits dropped by reset, rebase or amend. Entries expire after a while (by default weeks to months), so recover soon.
- Found it: `git branch rescue/<what> <sha>`, then inspect before merging anything back.
- A deleted branch that was pushed: the remote may still have it, or the pull request page shows its last commit.
- Stashes: `git stash list`; a dropped stash can sometimes be found with `git fsck --lost-found`.
- Before any risky rewrite, make a backup pointer: `git branch backup/<name>`. Delete it when done.

## A secret was committed

1. P0. Tell the user now. Treat the secret as leaked the moment it was pushed, even to a private repository.
2. Rotate or revoke it at the provider first. That is the fix; cleaning history is not.
3. Then remove it from the files, move it to the environment or a secret store, and add the file to `.gitignore`.
4. Rewriting history to remove it (for example with `git filter-repo`) is force-push on shared history: the user decides, everyone re-clones, and copies elsewhere (forks, caches, CI logs) may remain. Look up the host's guide for removing sensitive data.

The secrets hook blocks most known key formats from being written to tracked files, but not every secret looks like a key: passwords, connection strings and private URLs pass it.

## What does not belong in git

- Dependencies (`node_modules/`, virtual environments, `Pods/` unless the project vendors them on purpose), build output, coverage reports, logs.
- Local configuration and secrets: `.env` (commit a `.env.example` with names and no values), local IDE settings, OS files.
- Large binaries: use the host's large-file support or an artifact store. One large file stays in history forever, even after deletion.
- Already tracked by mistake: `git rm --cached <path>`, add it to `.gitignore`, commit. For a secret, see above.
- Lockfiles do belong in git for applications; libraries follow their ecosystem's practice.
