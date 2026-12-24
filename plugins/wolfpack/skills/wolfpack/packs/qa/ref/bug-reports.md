# Bug reports

A good report lets someone else see the same failure in under five minutes, and tells the user how much it matters.

## Format

```markdown
B-NN · <what is wrong, in user terms> · P0 | P1 | P2
Where: <build/commit>, <platform, OS/browser and version>, <locale>, <account/role>
Steps:
1. <exact action, with the input used>
2. …
Expected: <what should happen; cite the criterion (AC-n) or the design>
Actual: <what happened; exact message text>
Evidence: <screenshot or recording path, console error, request and response, log lines>
Frequency: always | N of M tries | once
Notes: <workaround, first bad commit if known, related bugs>
```

Title rules: say the effect, not the guess at the cause. "Saving a list with an emoji name shows a blank screen", not "Unicode bug in serializer".

## Severity

| Severity | Meaning | Examples | What happens |
|---|---|---|---|
| **P0** | Blocks the slice or harms users: a criterion fails on the main path, data is lost or exposed, money is wrong, a crash on a common action, a security hole | payment charged twice; another user's data visible; app crashes on launch on a supported OS | fix before the slice closes; tell the user now |
| **P1** | A real problem with a workaround, or on a less common path | error state missing on slow network; layout broken in one supported locale; wrong sort order | backlog, next; may close the slice only with the user's agreement |
| **P2** | Cosmetic or rare, little effect | misaligned icon; typo; awkward wording | backlog, later |

Raise severity when many users hit it, when it touches money, health, personal data or trust, or when there is no workaround. Lower it only with evidence that few users can reach it. The user can override a severity; record their words.

## Evidence

- Screenshot of the wrong state, with the URL bar or device frame visible when the platform matters. Save it next to the review (`.wolfpack/reviews/<slice>/…`) and name it by bug and step.
- For web: the console error and the failing network request (status, response body, without secrets or personal data).
- For APIs: the full request (method, path, body) and response (status, body).
- For apps: device model, OS version, app build; the crash log or stack trace if the session can read it.
- Remove secrets, tokens and real personal data from the evidence before saving it.

## Reproduce before reporting

- Reproduce at least twice, from a clean start (fresh page load, relaunched app, new account if state matters).
- Reduce the steps to the shortest path that still fails.
- Check that it fails on the latest build of the slice, not an old one.
- If it happens only sometimes, say how often, and what differed between runs (network, data, timing).

## After the fix

- Re-run the exact steps on the new build and attach the new evidence.
- Add an automated test that would have caught it, when the stack makes that practical.
- Try the neighbours: the same bug on the other platforms, the other forms with the same field, the other locales.

## Pitfalls

- "Doesn't work" with no steps or evidence.
- Several bugs in one report; split them so each can be fixed and closed alone.
- Severity by annoyance to the tester instead of effect on users.
- Fixing the bug silently while testing: report it first, so the record shows what was found.
