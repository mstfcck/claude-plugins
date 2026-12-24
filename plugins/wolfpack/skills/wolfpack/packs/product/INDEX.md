# Product pack

Standard: no single standard; built on the sealed brief (`.wolfpack/brief.md`), a discovery checklist, an explicit MVP cut with anti-goals, a four-way verdict (Go / Go with changes / Needs research / No-go), and one success measure. The process is `playbooks/discover.md`; this pack holds the criteria it uses. Market facts come from research cited with URL and date, never from memory.

## When it applies

Always, once there is a brief: every slice should serve it. At discovery, at a new feature idea, and when a change touches users, platforms, markets, scope or the business model. A one-off fix in a project without `.wolfpack/` is `none`.

## Light: self-check while building

1. The slice serves a named MVP item from the brief (or a backlog row that traces to one); say which.
2. Every acceptance criterion is something the user can observe on screen or in output ("the list shows 'No plants yet'"), not an internal detail ("the store is initialised").
3. No scope beyond the slice: extra features, settings or "while I'm here" work become backlog rows, not code.
4. The success measure in the brief is unchanged, or changed only through `wp decide`; if the slice is where the measure is counted, it counts it.
5. Nothing in the slice does what the brief's anti-goals rule out.

## Full: discovery depth and the product lens

Discovery, for a new product or a feature that changes the brief:

- Walk `ref/discovery-checklist.md`; each item gets Decided, Assumed (with the reason), Unknown or N/A (with the reason).
- Research what facts can settle (`ref/market-research.md`); ask the user only what facts cannot.
- Cut the MVP and give the verdict by the rules in `ref/mvp-and-verdict.md`. A verdict other than Go is said plainly, with the reason.

Profile row "Scope / level": the brief's state, the MVP size and the success measure, for example `brief sealed 2026-12-10 · MVP 4 items · success: 20 households log a plant weekly by 2027-03`. Re-run discovery when a later slice shows a brief assumption was wrong, or market research is older than six months.

## The lens review (`lens:product`)

1. Read the brief's MVP scope, anti-goals and success measure, and the slice.
2. One row each, with evidence (slice line, file:line, screen):
   - MVP trace: which item the slice serves; `fail` if none.
   - Acceptance criteria: each observable and actually met in the running build or tests.
   - Scope: anything built that no criterion asked for is a finding (remove it or move it to the backlog by decision).
   - Anti-goals: none crossed.
   - Success measure: still countable after this change; if the slice adds the counting, it works.
3. Flag any brief assumption the build showed to be wrong as P2: it goes to the user, not into the code.

Rules: the brief is the contract; a change to it is a decision, never a quiet edit.

## Sections (`ref/`)

| File | Read it when the work has |
|---|---|
| `discovery-checklist.md` | a new product idea, a feature that may change the brief, or a brief to review |
| `mvp-and-verdict.md` | cutting scope, a Go / No-go call, anti-goals, or choosing the success measure |
| `market-research.md` | competitors, user opinions, "does this exist already", pricing or demand questions |
