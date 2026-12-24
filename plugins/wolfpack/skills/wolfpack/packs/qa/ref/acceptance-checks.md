# Acceptance checks on the real build

An acceptance criterion is verified when someone used the product the way a user would and saw the promised result. The code passing its tests is a different claim.

## Make each criterion testable first

| Vague (a finding) | Testable |
|---|---|
| "Search works" | "Typing 'mil' shows every list item containing 'mil', case-insensitive, within 1 s; no match shows 'No items found'" |
| "Handles errors" | "If the server is unreachable, the form keeps the typed values and shows 'Could not save. Try again.'" |
| "Fast" | a number from the performance pack's budget |
| "Works on mobile" | "On a 360 px wide screen nothing scrolls sideways and every button is reachable" |

A criterion names the trigger, the input, the visible result, and the error and empty case. If it does not, propose a wording to the user before testing.

## The test charter (one per slice)

Write it in the slice file or the review, before running anything.

```markdown
Charter: S-NNN <title>
What: AC-1..AC-n; main risk: <what would hurt users most if wrong>
Where: <build or URL, commit>, <platforms/browsers>, <locales>
How: <scripted: test names / commands> · <exploratory: heuristics, time box>
Data: <accounts and roles>, <sample records>, <edge values: empty, max length, unicode, past/future dates>
Out of scope: <what this session will not cover, and why>
```

## Choosing how to exercise a criterion

| Product surface | Exercise it with | Evidence |
|---|---|---|
| Web page or web app | Playwright or Claude in Chrome against the running dev server | screenshot per state, console errors, network response |
| HTTP API | real requests (curl, HTTP client, API test) against the running server | request and response with status and body |
| Mobile app | the platform's UI test framework, or a simulator/emulator driven by hand | screenshot or screen recording, device and OS version |
| TV app | emulator with remote/D-pad navigation; focus order and back key | screenshot per focus state |
| CLI | run the command with real arguments and files | command, exit code, output |
| Background job, email, export | trigger it, then inspect the result (inbox in a test service, file contents, database row) | the produced artefact |

Automate a check when it will run again (regression, CI); do it by hand once when automating costs more than the slice. Either way, record what you did.

## Device, browser and locale matrix

Take the targets from the profile's platform row. Do not test everything everywhere; cover the risk.

| Pick | Why |
|---|---|
| The main browser or device most users have | most users see this |
| The oldest supported OS or browser version | missing APIs, older engines |
| The smallest supported screen | overflow, hidden buttons, keyboards covering inputs |
| The largest or TV screen, if supported | stretched layouts, focus and 10-foot reading |
| Each different engine (Chromium, WebKit, Gecko) for web | Safari on iOS is WebKit whatever the browser's name |
| Each supported locale where text, layout or format changes | see below |

Look up the platform pack for current minimum versions and store requirements; do not choose them from memory.

### Locale checks

- Longest translation: labels and buttons do not clip or overlap (German and Finnish run long; test with a pseudo-locale if the stack has one).
- Right-to-left (Arabic, Hebrew, Persian): layout mirrors, icons that mean direction flip, numbers and Latin words inside RTL text read correctly.
- Formats: dates, times, numbers, currency and units follow the locale; time zone shown where it matters.
- Sorting and search follow the language (Turkish dotted and dotless i, accents, case folding).
- No hard-coded strings left in the user's language; missing translation keys are not shown raw.

## States to see on screen

For each screen the slice touches, see each one at least once: first-use empty, loading, loaded, partial data, error with recovery, no permission, offline, and success. A state that the design defines but the build never shows is a `fail`.

## Writing the result

One row per criterion in the lens review:

| ID | Result | Evidence |
|---|---|---|
| AC-1 | pass | Chrome 131 + Safari iOS: screenshots `reviews/S-004/ac1-*.png`; response 201 |
| AC-2 | fail | B-12 (P1): empty name accepted |
| AC-3 | not verifiable | needs a real Android device with NFC; steps for the user below |

For `not verifiable`: numbered steps, the account or data to use, and what the user should see. Ask the user to report back; record their answer, or a waiver with their words.
