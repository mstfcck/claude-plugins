# Performance pack

Standard: no single standard; built on numeric budgets measured on the real build. Web pages use Google's Core Web Vitals (LCP, INP, CLS; current "good" thresholds on web.dev); mobile and TV apps use the platform's own guidance (Android vitals, Apple's launch and hang guidance, the TV platform's rules); backends use percentile latency and query time.

## When it applies

At `light` for almost any code: the checklist prevents the common slow patterns. `full` when the brief or the user names speed, when users are on slow devices or networks, for TV and low-end Android, for lists or data that grow without limit, for anything that runs at scale (public API, many users), or when a measurement already misses a budget.

## Light: self-check while building

1. No N+1 queries (a query inside a loop over rows) and no unbounded loop or query over user data: every query that can grow has a `LIMIT`, a filter on an index, or a batch.
2. Lists that can grow paginate on the server and virtualize or lazy-load on the client.
3. Large assets (images, video, fonts, bundles) are sized for their display, compressed in a modern format, and lazy-loaded when off-screen.
4. The hot path does no synchronous network or disk work on the UI or main thread, and no heavy computation per frame or per keystroke.
5. When the slice touches a path that has a budget in the profile, measure before and after with the same method, and record both numbers in the slice.

## Full: budgets in numbers

1. **Set budgets** in the profile or a file it links: each one a metric, a number with a unit, a percentile, a device or load, and the command or tool that measures it. Start from the platform's published thresholds (look them up; see `ref/budgets.md`) and the brief.
2. **Measure** each budget the slice can change, on the build under test, with the tool the budget names. See `ref/measuring.md` for tools and hygiene (same device, cold vs warm, median of N runs).
3. **Fix** by layer when a number misses: `ref/common-fixes.md`.
4. A missed budget is a failure, like a failing test. Changing a budget is a decision (`wp decide`) with the user's words.

Profile row "Scope / level": the budgets that apply, for example `web: LCP ≤ 2.5 s, INP ≤ 200 ms, CLS ≤ 0.1 at p75, mid-range Android on 4G (Lighthouse mobile, median of 5) · API p95 ≤ 300 ms at 50 rps (k6) · JS ≤ 200 KB gzip`.

## The lens review (`lens:performance`)

1. List the budgets the diff can change. Measure each before (base commit) and after (slice commit), same device, same method.
2. One row per budget:

| Budget | Target | Before | After | Method (tool, device, cold/warm, runs) | Result |
|---|---|---|---|---|---|

   `pass` within target; `fail` over target or a regression larger than the run-to-run noise; `not verifiable` when the device or load tool is missing here: give the user the steps.
3. Read the diff for the light checklist patterns even where no budget exists: N+1, unbounded queries, missing indexes, main-thread I/O, unsized images, new heavy dependencies.
4. For a new query on a table that grows, read its plan (`EXPLAIN`) and say whether it uses an index.

Rules: never write a number you did not measure; never compare numbers from different devices or methods; a number without its method is not evidence. Test data must be realistic in size; ten rows hide every query problem.

## Sections (`ref/`)

| File | Read it when the work has |
|---|---|
| `budgets.md` | budgets to set or change; a platform's published thresholds to look up |
| `measuring.md` | a number to measure: page, app start-up, frames, API, query, load |
| `common-fixes.md` | a budget missed or a slow pattern found: database, network, rendering, mobile |
