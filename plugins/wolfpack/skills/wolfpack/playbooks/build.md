# Build: one slice, done for real (builder, mode `code`)

Goal: the task's acceptance criteria hold in working code, proven by tests that run.

## 1. Before you write

- Read the task's `## Read` files and the code you will change. Follow the existing style and structure.
- A chosen design (`prototypes/<slice>/`) or a technical design (`docs/architecture/<slice>.md`) in `## Read` is the plan; do not redesign it.

## 2. Make it work

- Write or extend a test for each acceptance criterion first, where the stack makes that practical. Watch it fail for the right reason.
- Implement the smallest change that meets the criteria.
- Keep it honest: no stubs, fake data, hard-coded results, skipped tests or `TODO` in place of the real thing. What cannot be finished is a P1 in the report, said plainly.
- A new dependency: check it is maintained, its licence fits, and its current version (the registry through Bash, such as `npm view <pkg>`). Say it in the report with the reason.
- Handle the states people meet: empty, loading, error, no permission, offline, long input.

## 3. Self-check

Go through each light checklist in this task's `## How` and fix what fails. For each item that applies, put one line in the report: met (`file:line` or test) or P1. The usual misses:

- **Security:** validate input on the server; parameterized queries; authorization on every request; no secrets in code or logs; slow salted password hashes (Argon2id, scrypt, bcrypt).
- **Privacy:** collect only what the feature needs; a deletion path; no personal data in logs or analytics.
- **Accessibility:** real buttons and links, labels, visible focus, contrast, text alternatives, keyboard use.
- **Data:** migrations that run on live data and roll back; no silent data loss.

## 4. Prove it

Run the project's tests (the commands in `## Done when`) and read the result. On a failure, fix the cause and run them again. The same failure twice: stop, test your assumption (read the failing path, reproduce it alone, ask whether the test is right), and report `blocked` with what you found. When the test and the code disagree about what is correct, it is a question for the user: status `needs-user`. Before that, finish what does not depend on the answer, and list every open question you foresee.

## 5. Run it

Tests can all pass while the feature is broken. When the task names a run command, start the app with it and use the part you changed the way a user would: the flow in a browser (Playwright when the session has it) or the endpoint with `curl`. Try one thing that should fail. Put what you saw in the report (the command and its output, or a screenshot path). Stop the app afterwards.

The lead runs the checks again after your report (`wp next`); your report cannot replace them.
