# Test strategy pack

Standard: no single standard; built on the test pyramid and the testing trophy (many cheap tests, fewer slow ones, weight where the bugs are), on risk (test hardest what would hurt most if it broke), and on deterministic tests. Which tests prove a slice is this pack; whether the product does what the user asked is the qa pack.

## When it applies

Every project with code that will change again. `light` by default. Raise it to `full` when the product has more than one layer worth testing separately (UI, API, database, outside services), several platforms, money or personal data on the line, a flaky or slow suite, or no tests yet in a brownfield project.

## Light: self-check while building

1. New behaviour has a test at the cheapest layer that can catch its bug: logic in a unit test, a query in an integration test against a real database, a user flow end to end only when the parts work alone but not together.
2. A bug fix starts with a test that fails for the reported reason, then passes after the fix (fix playbook).
3. Tests are deterministic: no real network, clock, randomness, time zone or test order without control (fakes, a fixed clock, a seeded random, isolated data).
4. Test names say the behaviour and the case ("rejects an expired discount code"), not the method ("test_apply_2").
5. The profile's `test` command runs the new tests, and `wp check` passes with them. A test that only runs by hand does not count.

## Full: pick the layers and tools

Decide the layers and the tool per layer as Directional decisions with `wp decide` (a paid service, such as a device cloud or visual diff service, is Foundational). For each:

- **Layers in use:** unit, integration, contract, end-to-end, visual, accessibility automation, performance. A layer not used gets one line why ("no outside callers: no contract tests").
- **Tools:** what the repository already uses first; then the platform's own tools; check each against current docs (`ref/tool-choice.md`).
- **Where each runs:** every pull request, nightly, or before a release; and the command, as a check name in the slices (`unit: …`, `e2e: …`).
- **Risk areas:** the two or three places where a bug costs most (payments, sign-in, data loss, the main flow); these get tests at more than one layer.
- **Flaky policy** and **coverage use** (`ref/flaky-tests.md`).

Example "Scope / level" cell: `unit+integration on every PR (Vitest, Testcontainers Postgres) · e2e main flows (Playwright) · axe in e2e · nightly k6 · risk: checkout, sign-in`.

## The lens review (`lens:test-strategy`)

Read the slice's acceptance criteria, the diff and its tests. One row per finding:

1. A criterion or error state with no test, or tested only at a slower layer than needed.
2. A test that cannot fail: no assertion, asserts what the mock returns, or mocks the code under test.
3. A non-deterministic input (time, network, random, order, shared data) without control.
4. Tests coupled to internals (private calls, exact markup) where behaviour could be asserted instead.
5. A skipped, retried-into-green or deleted test without a recorded reason.

BLOCK when a criterion or a risk area is untested, or a test is disabled to pass. Missing layers outside the slice become P1 rows.

## Sections (`ref/`)

| File | Read it when the work has |
|---|---|
| `layers.md` | deciding what to test where, what not to test, mocks and fakes, test data, coverage |
| `tool-choice.md` | choosing or setting up a test, end-to-end, visual, accessibility or performance tool |
| `flaky-tests.md` | a test that passes and fails without a code change, slow suites, retries, quarantine |
