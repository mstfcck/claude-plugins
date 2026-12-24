# Flaky tests and slow suites

A flaky test passes and fails on the same code. It teaches everyone to ignore red, and then a real failure gets ignored too. Treat it as a bug, in the test or in the product.

## Policy

1. **Never retry into green silently.** Automatic retries hide the problem. If the runner retries, it must report every retried test, and a test that needed a retry counts as flaky.
2. **Find out which it is.** Run the test alone and in the full suite, many times (a loop, or the runner's repeat option), and in random order if the runner can shuffle. Note the failure rate.
3. **Fix now if the cause is found in the slice's time.** Most causes are in the table below.
4. **Otherwise quarantine with an owner and a date.** Move it to a separate, non-blocking job or mark it skipped with a reason that names the backlog row (`skip: flaky, see backlog P1 "checkout e2e race", until 2027-01-15`). Record the P1 row. Quarantine is visible debt, not a hiding place.
5. **A quarantined test past its date** is fixed or deleted, with the user told which. A test for a risk area (payments, sign-in, data loss) is never just deleted: replace it with a reliable test at a lower layer first.
6. **Product flakiness is a product bug.** If the race is in the code (two requests, a double submit, an event order), the test found a real bug. Fix the code; do not make the test wait around it.

Skipping, deleting or weakening a test to pass a check needs the user's agreement (`wp waive` for the check, with their words).

## Causes and fixes

| Symptom | Usual cause | Fix |
|---|---|---|
| Fails around midnight, month ends, in another time zone or in CI only | real clock, local time zone | fixed or injected clock; set the time zone explicitly in tests |
| Fails sometimes with "element not found" or "timeout" in UI tests | fixed sleeps, waiting for time instead of a state | wait for the condition (the element visible, the request finished); the framework's auto-waiting locators; no `sleep` |
| Passes alone, fails in the suite (or the reverse) | shared state: database rows, globals, singletons, files, caches, environment variables | each test sets up and cleans its own data; transaction rollback per test; unique IDs per test |
| Fails only when tests run in parallel | shared ports, files, accounts or database | unique resources per worker; separate schemas or databases per worker |
| Fails at random with different values | unseeded randomness, unordered collections, hash order | seed and log the seed; sort before comparing; compare as sets |
| Fails when an outside service is slow or down | real network in the test | fake it at the boundary; keep live checks as a separate smoke job |
| Fails under load in CI | timeouts tuned on a fast laptop, resource limits | wait for states, not times; raise only the limit that matters, with the reason |
| Screenshot diffs with no visible change | fonts, anti-aliasing, animations, dynamic data | same browser and OS image in CI and locally; disable animations; mask dynamic regions; a small threshold |
| Fails after a dependency update with no code change | unpinned versions, a test depending on library internals | lockfile; assert behaviour, not internals |

## Slow suites

- Measure first: the runner's report of the slowest tests. Usually a few tests take most of the time.
- Move checks down a layer where possible: an end-to-end test that only checks a calculation becomes a unit test.
- Share expensive setup safely: one database container per run, a transaction or a fresh schema per test, not a new container per test.
- Run in parallel once tests are isolated; shard across CI jobs for large suites.
- Split by speed: fast tests on every change and every pull request, slow ones on the paths they cover, nightly or before release (ci-cd pack).
- A suite that takes so long that people stop running it locally has stopped protecting them. Keep the `test` command in the profile fast enough to run after each slice.

## Signs the suite is unhealthy

- People re-run CI until it is green.
- Skipped tests with no reason or no date.
- "Works on my machine" failures that nobody investigates.
- Tests that are rewritten every time the code changes, without behaviour changing (too coupled to internals).
- Coverage high, bugs still escaping in the risk areas (tests without real assertions).

Each of these is a P1 backlog item (`wp backlog add`), not a reason to stop the current slice.
