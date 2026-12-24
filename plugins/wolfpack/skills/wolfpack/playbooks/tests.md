# Tests first: acceptance tests that define done (builder, mode `tests`)

Goal: tests that say, from outside the code, what "done" means for this slice. The user approves them before any product code changes; after that they are frozen, and the code must pass them as they are.

## 1. What to test

- One test or more for each acceptance criterion in the task, named after it (`AC-2: removing the last item shows the empty cart`).
- Test behaviour a user or a caller can see: a flow through the app, an API response, a file the program writes. Not internal functions.
- Pick the kind that can catch the real failure:
  - **End-to-end:** a real flow through the running app (Playwright or the project's runner) for UI and API work.
  - **Property:** many generated inputs against an invariant that must always hold (totals never negative, a round trip returns the input).
  - **Differential:** the same inputs through the old and the new code, compared, for refactors and migrations.
  - **Snapshot of today's output:** for behaviour the slice must not change.
- Use the project's existing test tool and style. A new tool is a dependency: say why in the report.

## 2. Write them, and only them

- Write inside the task's `## Write only` globs. Do not change product code, and do not add stubs or fakes to make a test pass.
- Run the tests once. Each must fail, and fail for the right reason (the feature is missing), not for a typo or a broken import.

## 3. Report

For each AC: the test that covers it and the failure you saw. Say what the tests do not cover and why (a device, a third-party service). A criterion you cannot test from outside is a question for the user (status `needs-user`).
