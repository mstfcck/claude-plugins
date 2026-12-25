# Verify: evidence that the work is done (lead)

Goal: every check of the slice has a satisfying receipt on the current code. A check without a receipt is not done, whatever a report says.

## What `wp next` does for you

- After each code or fix report it runs the slice's command checks (`wp check`), records CLEAR, BLOCK or INCONCLUSIVE, and on BLOCK writes a fix task with the failing log.
- For each `lens:` check it writes a review task for `wolfpack:verifier`. Start all review tasks it prints in one message: they run in parallel. Do not paste your reasoning into the prompt; the task file is the whole brief.
- On a BLOCK review it writes one fix task and one re-review. If the re-review still blocks, it stops: tell the user what is left and ask whether to run a third review (about the cost of the first), waive the check, or split the rest into a new slice. Never start a third review on your own.
- A CLEAR review carries across later edits of up to 40 changed lines that touch none of its path triggers. For security, privacy, accessibility and performance, tests and project docs do not count toward the 40; a privacy notice, terms or a licence does.

## INCONCLUSIVE and waivers

INCONCLUSIVE means it could not run here (a missing tool, a timeout, a device the session does not have). Tell the user what to run and what to look for. If they confirm, or decide to skip it, record it with `wp waive <check> --reason "<their words>"`. Never waive on their behalf.

## Without the agents

If `wolfpack:verifier` is not available, review in a separate pass: read only `wp diff <slice>` and the slice, against the lens's checklist (the pack INDEX, "The lens review"), as if someone else wrote the code. Write `.wolfpack/reviews/<slice>-<lens>.md` from the review template, ending with `Verdict: CLEAR | BLOCK | INCONCLUSIVE`, and record it with `wp receipt --review <path>`.

## Tools worth using when the session has them

- `/code-review` for correctness bugs in the change; `/simplify` for cleanups before shipping.
- Playwright or Claude in Chrome for end-to-end and visual checks on the running app.
- Accessibility: an automated scan (axe, Lighthouse) catches part of WCAG; keyboard and screen-reader paths still need a manual pass.
- Security: the project's dependency audit (`npm audit`, `pip-audit`) when dependencies changed.

## Report to the user

Say what was checked and the verdicts, in plain words. Never round INCONCLUSIVE up to a pass, and say which checks were waived and by whom.
