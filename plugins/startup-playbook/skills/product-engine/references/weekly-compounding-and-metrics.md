# Weekly Compounding Loop & Product Metrics Reference

Use these guidelines when converting user feedback into tasks, prioritizing sprint backlogs, or adding analytics instrumentation to the codebase.

## 1. Running the 5% Weekly Improvement Engine

To compound product quality by ~5% every week, keep the feedback-to-deploy cycle tight:

1. **Combine Spoken Feedback + Observed Behavior:** Weigh both what users *ask for* and where they *actually hesitate, click repeatedly, or drop off* while being watched live. Users accurately feel pain, though their proposed feature solutions often need simplification.
2. **Keep Founders Close to Support:** Treat support tickets, bug reports, and onboarding friction as top-priority product signals rather than background noise. Fast, high-care bug fixes turn early users into vocal evangelists.
3. **Ship Small Slices Daily/Weekly:** Prefer five small, verifiable PRs shipped this week over a massive branch merged a month from now. Fast shipping sustains team morale and gives immediate signal on whether the change moved user behavior.

## 2. Prioritization Filter (The 90/10 Matrix)

Rank backlog items using three questions:

1. **Does this move users from "like" to "love" (unprompted referrals) or fix a retention leak?** (Highest priority)
2. **Can we get 90% of this outcome with 10% of the engineering scope?** (Rewrite the spec until yes)
3. **Is this driven by real user friction today, or by competitor anxiety / hypothetical future users?** (If competitor anxiety or hypothetical → cut immediately)

## 3. Analytics & Codebase Instrumentation

Avoid cluttering dashboards with dozens of vanity counters. Instrument the minimum high-truth telemetry:

- **Activation Event:** Did a new user reach the core "aha" value delivery moment? (Measure time-to-value and completion rate).
- **Cohort Retention:** What percentage of users from Week $N$ return and complete the core value action in Week $N+1$, $N+4$, etc.?
- **Organic Love / Referral Signal:** Track invites sent, shared artifacts/links opened, or unprompted word-of-mouth attribution at signup.
- **Anti-Pattern Warning:** Avoid optimizing UI flows purely to inflate raw account signups if activation or Week-2 retention drops as a result.
