# Fix: a bug, a failing check or review findings (builder, mode `fix`)

Goal: the problem is gone for the right reason, a test keeps it gone, and the report says what was wrong.

## 1. Reproduce

- Turn the problem into a failing test or command: the bug report, the failing check's log, or the review finding named in the task. Use the user's words for the expected behaviour.
- If you cannot reproduce it, say what you tried and what detail is missing (steps, data, device, version): status `needs-user`. Do not fix what you cannot see.

## 2. Find the root cause

- Follow the failing path until you can say why it happens, not only where.
- Look for the same mistake elsewhere: the same function used in other places, copied code.
- If the code and the test (or the docs) disagree about what is correct, the user decides: status `needs-user`, with the two readings as options.

## 3. Fix

- Keep the regression test from step 1. Make the smallest change that fixes the cause. No refactoring around it: propose that as a P1 in the report.
- For review findings: for each BLOCK, check the whole slice diff for the same criterion, not only the cited line, and name each place you checked in the report. Fix the BLOCK findings, and the small P1 findings in the change in the same pass; the rest go into the report's Found table.
- Run the whole relevant test suite, not only the new test.

## 4. Report

In one or two plain sentences: what was wrong, why, what changed, and how it is now proven ("percent codes subtracted 10 instead of 10%; they now take the percentage, and a test covers it"). The same mistake found elsewhere: fixed, or a P1 in Found.
