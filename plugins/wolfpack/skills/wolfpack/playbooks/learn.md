# Learn: keep what helps the next session

Run at the end of a slice, when the user corrects you, or when asked. "Nothing to save" is a valid result.

## What to save

- Only facts grounded in something the user said or a tool showed: a command that works here, a project rule, a preference.
- Pitfalls as a rule plus a one-clause reason: "Run tests with `pnpm test`, not npm: the lockfile is pnpm's."
- No dates, ticket numbers, story of what happened, or anything the code, the profile or the decisions already say.
- Never negative claims about tools ("X does not work"): they harden into refusing to try. Write the condition instead ("X needs Y set first").

## Where it goes

| Kind | Where | How |
|---|---|---|
| Project facts and conventions | `.wolfpack/memory.md` (≤ 2,200 chars) | `wp memory add "<entry>"` |
| The user's preferences across projects | user memory (≤ 1,400 chars) | `wp --data-dir "<plugin data dir>" memory add --scope user "<entry>"` |
| An observation that is not proven yet | `.wolfpack/lessons.md` as `[HYPOTHESIS]` | edit the file |
| A rule the project should enforce | `.wolfpack/policy.json`, the profile, or a pack checklist | propose it to the user first |

Memory is read once per session, so a change applies from the next session.

## Keep memory small

When an add is refused for the cap, merge and shorten instead of dropping facts blindly: `wp memory replace --old "<unique part>" "<shorter entry>"`, or `wp memory remove "<unique part>"` for what is no longer true. Show the user what you removed.

## Lessons lifecycle

`[HYPOTHESIS]` one observation → `[VERIFIED]` seen twice in receipts, or the user confirmed it → `[PROMOTED]` moved into memory, the profile, the policy or a checklist → `[SUPERSEDED]` replaced by a later lesson. Only promoted content changes behaviour.

## Harness issues

Where Wolfpack itself got stuck (runs over budget, repeats, continuation steps, false alarms): `wp feedback` writes `.wolfpack/feedback.md` from recorded counts; `/wolfpack:feedback` (the user runs it) proposes changes to Wolfpack. Do not fix Wolfpack from inside the project.

Read `.wolfpack/state/logs/issues.jsonl` when the digest shows issues. A hook that blocked something it should not have is worth telling the user about, with a proposed fix in `.wolfpack/policy.json` (conventions can be disabled; safety rules cannot).
