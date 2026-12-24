# Commit messages

Source: Conventional Commits 1.0.0, https://www.conventionalcommits.org/en/v1.0.0/. Summarized in our own words; the spec is the authority.

## Form

```text
type(scope)!: summary

Body: why this change, what it does not do, anything a reviewer must know.

Refs: S-012
BREAKING CHANGE: what breaks and what to do instead
```

- First line: a type, an optional scope in parentheses, an optional `!`, then `: ` and the summary. The hook checks this line.
- Body: one blank line after the first line. Free text.
- Footers: one blank line after the body. Each is `Token: value` or `Token #value`. Tokens use `-` for spaces (`Reviewed-by`); `BREAKING CHANGE` is the one token with a space, and it must be uppercase (`BREAKING-CHANGE` means the same).
- The spec lets other types exist; this project's hook accepts the list below.

## Types

| Type | Use it for | Version effect (release pack) |
|---|---|---|
| `feat` | something new a user or caller can do | minor |
| `fix` | a bug fixed: behaviour now matches what was intended | patch |
| `perf` | measurably faster or smaller, same behaviour | patch |
| `refactor` | code changed, behaviour unchanged | none |
| `test` | tests only | none |
| `docs` | documentation only | none |
| `style` | formatting only, no code meaning changes | none |
| `build` | build system, dependencies, packaging | none, unless users see it |
| `ci` | CI configuration and scripts | none |
| `chore` | anything else that changes no product behaviour | none |
| `revert` | undoes an earlier commit; footer `Refs: <sha>` | as the commit it undoes |

Any type with `!` or a `BREAKING CHANGE:` footer is a major version (in 0.y.z, see the release pack).

## Picking the type when it is not obvious

| Situation | Type |
|---|---|
| A slice that adds user-visible behaviour | `feat` |
| A bug found in a feature not yet released, on the same branch | part of that `feat`; no separate `fix` in the changelog |
| A dependency upgrade with no behaviour change | `build(deps)` or `chore(deps)`; pick one and keep it |
| A dependency upgrade that fixes a user-visible bug or a vulnerability | `fix(deps)` |
| A security fix | `fix`; the changelog lists it under Security |
| Removing a feature, a field, an endpoint | `feat!` or `refactor!` with the footer |
| A commit fits two types | it is two commits |

## Summary and body

- Summary: imperative ("add", not "added"), lowercase start, no full stop, about 72 characters at most. Say what changes, not "update files" or "fixes".
- Scope: the area, when it helps a reader of `git log` (`fix(cart): …`). Keep the scope list short and stable.
- Body says why: the problem, the cause for a fix, the option chosen and the one rejected. The diff already shows what.
- Footers link the work: `Refs: S-012` for a slice, `Fixes #123` where the host closes issues from commits. Keep footers a tool adds, such as `Co-Authored-By:`.

## Breaking changes

A change is breaking when something that worked before stops working without a change on the other side: a public API or response shape, a CLI flag, a config key, a stored data format, an event name, a minimum platform or runtime version. Mark it twice: `!` in the first line (easy to see) and a `BREAKING CHANGE:` footer that tells the reader what to do now. Internal code with no outside caller is not breaking.

## Pull request titles

With squash merge, the pull request title becomes the commit on main. Write it in the same form as a commit. Edit it when the scope of the pull request changed during review. The hook does not read titles.

## When the hook blocks a commit

- The block quotes the first line it refused. Fix the type (one of the list), the `: ` after it, or the scope's parentheses, and commit again.
- It skips lines that start with `Merge `, `Revert "`, `fixup! `, `squash! ` or `amend! `, so git's own generated messages pass.
- It checks messages given with `-m`. A message from an editor or a file is not checked: keep the same form anyway.
- The project has its own convention: do not work around the hook. Propose disabling `git-commit-format` in `.wolfpack/policy.json` with the user, record it with `wp decide`, and name the convention in the profile.
