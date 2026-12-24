# Screen states

Most screens are designed only in their happy state, and users meet the others first: an empty list on first run, a slow network, a refused permission. Design every state that can happen on the screen, and name it in the slice's acceptance criteria so the build checks it.

## The states

| State | When it happens | What the screen must give |
|---|---|---|
| First run | nothing created yet, new user | what this place is for and the one action to start ("Add your first plant") |
| Empty | a filter, search or list with no results | why it is empty and a way out (clear filter, change search); not the same screen as first run |
| Loading | data is on its way | layout stays stable (skeleton or placeholder); a spinner only for short waits; progress for long ones |
| Partial | some data loaded, some failed or still coming | show what is there; mark what is missing; let the user retry that part |
| Success | an action finished | confirm in place, briefly; announce it to screen readers (WCAG 4.1.3) |
| Error | a request or action failed | what happened, in plain words; what the user can do (retry, edit, contact); keep what they typed |
| Validation error | input is wrong | at the field, in text, with how to fix it; focus or announce the first error |
| Offline | no network | what still works, what is queued, and when it will sync; no endless spinner |
| No permission | the OS or the account refused access | why the feature needs it, and how to grant it (link to settings); the rest of the app still works |
| Not found / removed | a link to something deleted or private | say so, and offer a path back |
| Long content | very long names, many items, large numbers | wrap or truncate by rule; pagination or virtualised lists for very many |
| Disabled | an action is not available now | why, near the control; prefer explaining over a silent grey button |
| Timeout / expired | a session or token ran out | warn before it ends where possible; return the user to where they were after signing in |

## Which states a screen needs

- Shows data from a network or disk: loading, error, empty, and offline if the brief says the product works offline.
- A list or search: first run, empty, many items, long content.
- A form: validation error, error on submit, success, and keeping the input after an error.
- Uses a device feature (camera, location, notifications, contacts): no permission, and the moment the permission is asked.
- Behind sign-in: expired session.
- Creates or deletes: success, undo or confirm, error.

If a state cannot happen, write why in the review (`n/a: list is fixed, never empty`).

## Writing the states down

In the prototype, one frame per state that differs. In the slice, one acceptance criterion per state the user can observe, for example:

- "With no plants yet, the list shows 'Add your first plant' and the add button."
- "With the network off, saving shows 'Saved on this device, will sync when online'."

## Pitfalls

- An error state that throws away what the user typed.
- An empty state that looks like a loading failure, or a loading state that never ends.
- A spinner that shifts the layout when content arrives.
- Success shown only as colour or animation, so screen-reader users never hear it.
- Asking for a permission at launch instead of at the moment the feature needs it.
