# QA pack

Standard: no single standard; built on acceptance criteria verified black-box on the real, running build, plus exploratory testing of what the criteria did not say. Unit tests prove the code; this pack proves the product.

## When it applies

Any slice with behaviour a user can see or call: a screen, a flow, an API, a command, a file the product produces. A pure refactor with no visible change stays `light` and relies on the existing tests. `full` when the product has several target platforms or locales, money or data that users cannot recreate, or the user cannot test it themselves.

## Light: self-check while building

1. Every acceptance criterion of the slice was exercised on the running build (app, page, endpoint or command), not only through unit tests; say how for each.
2. Unhappy paths tried: empty, invalid, too long, special characters, offline or slow network, double submit, back button or refresh mid-flow.
3. The change was checked on each target platform or browser in the profile, or the ones not checked are named.
4. The states from the design appear when they should: loading, error, empty, no permission, success.
5. What could not be checked here (a device, a store build, a paid account, a real email) is said plainly, with numbered steps the user can follow and what they should see.

## Full: charters, matrix and evidence

1. **A test charter per slice** before testing: what (the criteria and risk), where (build, platform, environment), how (scripted checks, exploratory heuristics), data (accounts, sample records, edge values). See `ref/acceptance-checks.md`.
2. **Exploratory session** with time box and notes: what was tried, what was found, what is left. See `ref/exploratory.md`.
3. **Locale checks** for each supported language: long translations, right-to-left layout, date, number, currency and sorting.
4. **Device and browser matrix** from the platform pack: the smallest and largest screen, the oldest supported OS or browser, and the main one users have.
5. **Bugs** in the standard format with severity P0/P1/P2 and evidence. See `ref/bug-reports.md`.
6. **Tools**: Playwright or Claude in Chrome on the web, the platform's UI test framework or a simulator for apps, when the session has them. Screenshots are the evidence.

Profile row "Scope / level": platforms, locales and how they are tested, for example `web: Chrome, Safari iOS 17+ (Playwright) · Android 10+ (emulator, manual steps for device) · locales en, tr, ar (RTL)`.

## The lens review (`lens:qa`)

1. Read the slice's acceptance criteria. Run the build the slice produced.
2. One row per criterion: ID, result, evidence.
   - `pass`: you exercised it on the running build and saw the expected result (screenshot, response, log line, test name with output).
   - `fail`: it did not hold. File a bug in the `bug-reports.md` format.
   - `not verifiable`: needs a device, account or environment this session lacks. Give the user the steps and the expected result.
3. Then an exploratory pass over the change with the heuristics that fit, time-boxed, with notes.
4. Each bug found gets a severity. P0 blocks the slice; P1 and P2 go to the backlog.

Rules: a passing unit test alone is not evidence for a user-facing criterion. No evidence, no pass. Never round `not verifiable` up to a pass. A criterion too vague to test is a finding against the slice: propose a testable wording.

## Sections (`ref/`)

| File | Read it when the work has |
|---|---|
| `acceptance-checks.md` | acceptance criteria to verify, a test charter to write, a device or locale matrix to choose |
| `exploratory.md` | time to look beyond the criteria; a form, a flow, permissions, time, network or locale behaviour |
| `bug-reports.md` | a failure to report, a severity to choose, evidence to attach |
