# MVP cut, verdict and success measure

## Cutting the MVP

The MVP is the smallest version that a real user would use for the core job, and that tests the riskiest assumption. Everything else waits.

1. Write the core job in one sentence from the user's side ("log when I watered each plant and see which are due").
2. List every feature idea. For each, ask: without it, can the user still do the core job once, end to end? If yes, it is not MVP.
3. Keep what the riskiest assumption needs to be tested. If the risk is "people will come back weekly", the MVP needs whatever makes coming back possible (a reminder, saved state), not polish.
4. Check the cut against cost and time: each item named in user terms, with a rough size (small / medium / large). If the total is more than the user's time or budget, cut again or change the order.
5. Write the anti-goals: features people will ask for that this version will not have, and why ("no sharing between households yet: tests single-household use first"). They stop scope creep in later slices.

Signs the cut is wrong:

- More than about 5–7 MVP items for a first version.
- An item no user flow needs ("admin dashboard" with one user).
- Settings, themes, multiple sign-in methods, or several platforms at once without a reason in the brief.
- Nothing in it tests the riskiest assumption.

Cheaper than building: before an MVP, ask whether a shared document, spreadsheet, form, clickable prototype or no-code tool would test the assumption. Recommend it when it would.

## The verdict

| Verdict | When | What you say |
|---|---|---|
| **Go** | the problem is real, users are clear, the MVP is buildable within the constraints, no blocking risk | the plan, the first slice, the success measure |
| **Go with changes** | worth doing, but scope, platform or approach should change (too big, wrong platform first, a cheaper test exists) | each change and why; the user accepts or rejects each |
| **Needs research** | a fact decides it and is not known yet (store rule, law, an API's terms, demand) | the open question, how to answer it, how long it takes |
| **No-go** | an existing product already does it well and nothing here is different; a law or store rule forbids it; cost far exceeds the value; the riskiest assumption already failed | the reason plainly, with evidence; what would change the answer |

Rules:

- Give the verdict with its reasons and evidence; never soften a No-go into a Go.
- Popularity is not proof and an empty market is not an opportunity by itself: say which you think it is and why.
- The user may go ahead against the verdict. Record their words with `wp decide`.

## The success measure

One signal the user can check after launch, that shows the core job works for real users.

Good measures are:

- **Observable** by the user without special tools (a count in the app, a store dashboard, an analytics event they agreed to).
- **About behaviour**, not opinion ("8 of 10 test users log a plant again within 7 days", not "users like it").
- **Tied to the riskiest assumption.**
- **Dated:** the number and when to look ("by end of March 2027").

Weak measures: downloads alone, page views, "launch on time", anything nobody can count.

If counting it needs analytics, that is personal data: bring in the privacy pack, keep the event minimal, and say so to the user.

## After launch

Compare the measure at the date. Met: next phase from the backlog. Not met: say so, and propose what to learn next (talk to users, change the MVP, stop). A change to the measure itself is a decision.
