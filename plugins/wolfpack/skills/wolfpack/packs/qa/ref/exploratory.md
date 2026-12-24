# Exploratory testing

Exploration finds what the acceptance criteria did not say. It is planned (a charter and a time box) and recorded (notes), not random clicking.

## Running a session

- Time box: 15–30 minutes per slice is usually enough; longer for payments, sign-up or data import.
- Pick 3–5 heuristics from the list below that fit the change. Not all of them, every time.
- Keep notes as you go: what you tried, what happened, what looked odd. Odd but not wrong is still a note.
- Stop when the time is up or a P0 appears. Report the P0 at once.

### Session notes

```markdown
Session: S-NNN · <date> · <build/commit> · <platform> · <time box>
Heuristics: boundaries, interruptions, permissions
Tried: <one line each, with input>
Found: B-NN <one line> (severity)
Questions: <behaviour nobody specified; ask the user>
Not covered: <what is left, and why>
```

## Heuristics

### Input

- **Boundaries**: 0, 1, the maximum, maximum + 1, negative, decimals where integers are expected.
- **Length**: empty, one character, very long (a 5,000-character paste), only spaces.
- **Characters**: emoji, accents, RTL text, `<script>`, quotes and apostrophes (O'Brien), leading zeros, a phone number with spaces.
- **Format**: wrong date order, 29 February, a date in the past or far future, a different decimal separator.
- **Duplicates**: the same name twice, the same email in different case.

### Flow

- **Double actions**: double click or double tap on submit, pay, send; two tabs doing the same thing.
- **Interruptions**: refresh, back button, close the app mid-flow, lock the phone, an incoming call, switch apps and return later.
- **Order**: skip a step through a direct URL or deep link, go back and change an earlier step, resume an old link.
- **Undo and cancel**: is anything half-saved after cancel? Can the user recover a deleted item?

### Environment

- **Network**: offline, slow (browser or OS network throttling), lost mid-request, server error response.
- **Permissions**: camera, location, notifications denied or revoked later; denied once vs denied forever.
- **Time**: another time zone, a daylight-saving change, midnight and month end, the device clock set wrong.
- **Locale**: the longest language, RTL, another region's formats (see `acceptance-checks.md`).
- **Device**: smallest screen, rotation, large system font, dark mode, low storage, low battery mode.

### People and data

- **Roles**: a user without the right role, a signed-out user, an admin, a second account looking at the first account's data (pair with the security pack).
- **Volume**: none, one, many (a list with 1,000 items), very large files.
- **State**: a brand-new account with no data, an account with years of data, an expired session or subscription.
- **Concurrency**: two users editing the same record, one deleting what the other is viewing.

### Output

- **What the user sees**: error messages a person understands, no stack traces, no raw keys like `error.network`.
- **What leaves the product**: emails, notifications, exports, files: correct content, encoding, links that work.
- **Consistency**: the same number shows the same everywhere (list vs detail vs export vs email).

## Picking heuristics by change

| The change touches | Start with |
|---|---|
| A form | boundaries, length, characters, double actions |
| Payments or anything irreversible | double actions, interruptions, network, concurrency |
| Lists, search, feeds | volume, characters, locale (sorting), state (empty) |
| Device features | permissions, interruptions, device |
| Scheduling, reminders, bookings | time, locale |
| Sharing or multi-user data | roles, concurrency, consistency |

## Pitfalls

- Testing only with the developer's account, data and fast machine.
- Stopping at the first bug and not exploring the rest.
- Reporting "it feels slow" without a number; use the performance pack.
- Treating unspecified behaviour as a bug or as fine by yourself: put it under Questions for the user.
