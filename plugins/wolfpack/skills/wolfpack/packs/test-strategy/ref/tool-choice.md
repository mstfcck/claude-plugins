# Tool choice per need and platform

Tools change, get abandoned and get replaced. The names below are where to start looking, not a recommendation from memory. Before choosing one, check in its official docs (Context7 or the project site): it supports this platform and version, it is maintained (recent releases), its licence, and how it runs without a screen in CI.

## How to choose

1. **Use what the repository has.** Read the build files, test folders and CI configuration first. A tool that is there and works stays; do not add a second tool for the same need.
2. **Fit the platform, not the habit.** A browser tool does not test a native app. Prefer the platform vendor's own tool, then one that extends the test runner already in use, then anything else.
3. **Prefer what runs unattended.** One command, in CI, headless. If the only good tool needs a device, a paid service or an account, that is the user's call (Foundational); write the manual steps meanwhile.
4. **Know its limit.** Write in the decision what the tool cannot check; that part stays a manual or review step.
5. **Smallest set.** One tool per need per platform. Each new tool is a dependency (Directional decision, licence checked).
6. **Prove it can fail.** After setting it up, break one thing on purpose, see the failure, undo it. A check that never fails proves nothing.
7. **Existing failures on day one:** record them as a baseline so the tool fails only on new findings, and add the old ones as P1 rows. Do not fix them in the set-up change.

## Need → where to start looking

| Need | JavaScript / TypeScript | Python | JVM / Android | Apple platforms | Other |
|---|---|---|---|---|---|
| Unit | Vitest, Jest, the Node test runner | pytest | JUnit, Kotest | Swift Testing, XCTest | Go `testing`; .NET xUnit, NUnit, MSTest; Rust built-in tests; Flutter `flutter_test` |
| Component (UI) | Testing Library with the framework's runner; Storybook interaction tests | n/a | Compose UI tests, Robolectric | ViewInspector or XCUITest | Flutter widget tests |
| Integration with real services | Testcontainers for Node; the framework's test client | Testcontainers, the framework's test client | Testcontainers, Spring test slices | local containers in CI | Testcontainers exists for Go and .NET too |
| HTTP fakes | MSW, nock | respx, responses | WireMock, MockWebServer | URLProtocol stubs | WireMock as a container for any language |
| Contract | Pact | Pact | Pact, Spring Cloud Contract | Pact | schema-first: OpenAPI with a validator on both sides |
| End to end, web | Playwright, Cypress | Playwright for Python | Playwright for Java, Selenium | n/a | Playwright for .NET |
| End to end, mobile | Detox (React Native), Maestro | n/a | Espresso, UI Automator, Maestro | XCUITest, Maestro | Flutter `integration_test`, Appium for cross-platform |
| Visual | Playwright screenshots, Storybook with a visual service (Chromatic, Percy: paid) | n/a | Paparazzi, Roborazzi | swift-snapshot-testing | Flutter golden tests |
| Accessibility automation | axe-core via its Playwright or Jest integrations; Lighthouse | axe via Playwright | Android Accessibility Test Framework, Espresso accessibility checks | Xcode accessibility audits in UI tests | Flutter accessibility guideline matchers |
| Performance | Lighthouse CI, bundle size checks; k6 for load | Locust; pytest-benchmark | JMH, Gatling; Android Macrobenchmark | XCTest performance metrics, Instruments | k6, JMeter; Go benchmarks; BenchmarkDotNet |
| Property-based | fast-check | Hypothesis | jqwik, Kotest property | SwiftCheck (check maintenance) | Go `testing/quick` or rapid; FsCheck; proptest |
| Mutation | Stryker | mutmut, cosmic-ray | PIT | Muter (check maintenance) | Stryker.NET; go-mutesting (check maintenance) |
| Time control | the runner's fake timers | freezegun, time-machine | an injected `Clock` | an injected clock | inject "now" everywhere |

## Platform notes that change the choice

- **Web:** pick one end-to-end framework and put the accessibility engine and screenshots inside it, rather than three tools. Run against a production build, not the dev server.
- **Android:** instrumented tests need an emulator in CI (slow, costly); JVM-side tests (Robolectric, Paparazzi, Roborazzi) cover much of the UI without one.
- **iOS:** UI tests need macOS runners (more expensive per minute; check the CI price); keep them to the main flows.
- **Cross-platform toolkits (React Native, Flutter, .NET MAUI, Kotlin Multiplatform):** use the toolkit's own test package for logic and widgets, and the platform tools only for what is native.
- **Backend, CLI, library:** the language's standard runner plus Testcontainers covers most needs; end-to-end means calling the real binary or API.
- **TV, watch, automotive, games:** tooling is thin; look up the platform vendor's current test guidance and expect more manual checks.

## Recording the choice

In the profile row's "Tools" cell, one entry per layer in use: the tool and the command (`Playwright: npx playwright test`). Each slice's checks use those commands. Record the choice with `wp decide` (Directional), with what was rejected and why, and what it cannot check.
