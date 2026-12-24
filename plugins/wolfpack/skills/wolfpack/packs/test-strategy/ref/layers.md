# Layers: what to test where

## The layers

| Layer | Proves | Speed and cost | Use it for |
|---|---|---|---|
| Unit | one function or class gives the right result for its inputs | milliseconds; cheap | rules, calculations, parsing, validation, state machines, edge cases |
| Component | one UI component renders and reacts correctly, in isolation | fast | UI states: empty, loading, error, long text, disabled |
| Integration | your code works with a real dependency: database, queue, file system, framework routing | seconds; needs setup | queries, migrations, transactions, API handlers end to end inside one service |
| Contract | two services agree on the shape of requests and responses | fast once set up | a provider and consumers released separately (mobile app and its API, microservices) |
| End to end | a user flow works through the real UI and backend | slow; most fragile | the few flows that must never break: sign-up, sign-in, the main task, payment |
| Visual | the UI looks as approved, pixel or perceptual diff | medium; noisy | design systems, layouts that break silently across screen sizes |
| Accessibility automation | machine-checkable WCAG rules hold | fast inside other tests | every screen reached by component or end-to-end tests; it finds only part of the problems |
| Performance | a budget holds: response time, throughput, start-up, bundle size | slow; needs a stable environment | the profile's performance budgets, before releases or nightly |

Pyramid or trophy: most tests where they are cheap and precise (unit, and integration for code that is mostly glue to a database or framework), a thin top of end-to-end tests. A suite that is mostly end-to-end is slow and flaky; a suite that is only unit tests misses wiring bugs.

## Choosing the layer for a case

| The bug would be in… | Cheapest layer that catches it |
|---|---|
| a calculation, rule or branch | unit |
| a SQL query, an index, a migration, a transaction | integration with the real database engine (in a container), not an in-memory substitute |
| request parsing, auth middleware, status codes | integration through the framework's test client |
| what a mobile app expects from the API | contract, or an integration test on both sides from one shared schema |
| a screen's states | component |
| the parts work alone but not together (routing, sessions, redirects, third-party widgets) | end to end |
| layout broken at a screen size | visual |
| missing labels, contrast, roles | accessibility scan inside component or end-to-end tests, plus a manual pass (accessibility pack) |

## Risk: where to test more

Test more, and at two layers, where a bug costs most: money moving, sign-in and permissions, data that cannot be recreated, the one flow the product exists for, anything a store review or regulator checks. Test less where a bug is cheap and visible at once (a static page, an internal admin label).

## What not to test

- The framework or library itself (that the ORM saves, that the router routes). Test your use of it.
- Private helpers separately when the public behaviour covers them.
- Exact markup, CSS classes or call order when the visible result or the returned value can be asserted.
- Trivial code with no logic: getters, plain data objects, constants.
- Generated code, unless you own the generator.
- Snapshot tests of large outputs nobody reads when they change; they get updated blindly.

## Mocks, fakes and test data

- Mock at the boundary you do not own: payment provider, email, maps, clock. Do not mock your own modules to make a test pass; that tests the mock.
- Prefer a fake (a small working in-memory version) or the real thing in a container over a mock with scripted answers.
- HTTP to outside services: intercept at the network layer with recorded or hand-written responses, including errors and timeouts.
- Control time (a fake clock or injected "now"), randomness (a seed) and IDs. Test across a time zone and a daylight-saving change when dates matter.
- Each test creates the data it needs and does not depend on another test's data. Use builders or factories with sensible defaults, so a test states only what matters to it.
- Never test against production data or production services.

## Coverage

- Coverage shows what no test runs. It does not show that anything is checked: a test without assertions gives full coverage.
- Use it to find untested risk areas and to see that new code is covered, not as a target number. A target invites tests written for the number.
- If the project has a threshold, keep it, and do not lower it to pass. Raising it is the user's call.
- Mutation testing (where a tool exists for the stack) answers "would a test fail if this line were wrong?"; worth running on the risk areas, not on everything.

## Test names and shape

- Name: the behaviour and the case, readable as a sentence, in the domain's words.
- Shape: arrange, act, assert; one behaviour per test; the failure message says what was expected.
- A test that needs a long comment to explain its setup is a hint the code under test is hard to use.
