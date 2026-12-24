# Measuring

A number is evidence only with its method: the tool, the device, the conditions, the number of runs and the statistic. Tool names below are starting points; look up current usage and flags (Context7 or the tool's docs) before running them.

## Tools by metric

| Metric | Lab tool (repeatable) | Field data (real users), if the product has it |
|---|---|---|
| Web LCP, CLS, page weight, JS size | Lighthouse (CLI or in Chrome DevTools), WebPageTest | Chrome User Experience Report, PageSpeed Insights, the `web-vitals` library sending to analytics |
| Web INP and long tasks | Chrome DevTools Performance panel while doing the interaction; Lighthouse timespan mode | `web-vitals` library |
| Bundle size | the bundler's analyzer or stats output; size-limit style checks in CI | — |
| Android start-up, frames, memory | Android Studio profiler, Macrobenchmark (start-up and scrolling), Perfetto traces | Google Play Console Android vitals |
| iOS start-up, hangs, frames, memory | Xcode Instruments (App Launch, Time Profiler, Hangs, Animation Hitches), XCTest performance metrics | Xcode Organizer metrics, MetricKit |
| Cross-platform toolkits | the toolkit's own profiler (e.g. Flutter DevTools, React Native's performance tools) in profile/release mode | platform vitals as above |
| TV apps | the platform's profiler (Android Studio for Android TV / Google TV, Instruments for tvOS, the vendor's tools for others) on the real TV box | store or platform console metrics |
| API latency | request timing in logs or tracing (OpenTelemetry); a single request with `curl -w` timing for a quick look | APM or tracing in production |
| Load and throughput | k6, Gatling, Locust, JMeter, autocannon/wrk for simple HTTP | — |
| SQL query | `EXPLAIN` / `EXPLAIN ANALYZE` (Postgres, MySQL, SQLite has `EXPLAIN QUERY PLAN`); the database's slow-query log | slow-query log, `pg_stat_statements` |
| Memory leaks | browser heap snapshots; Android Studio memory profiler, LeakCanary; Instruments Leaks and Allocations | crash and out-of-memory reports |

## Measurement hygiene

- **Same device, same method** for before and after. Change one thing at a time.
- **Release or production build**, never a debug build: debug builds can be many times slower and change the result.
- **Cold vs warm**: cold = app process killed (or browser cache and service worker cleared); warm = already in memory or cached. Say which, and measure the one the budget names. Start-up budgets are usually cold.
- **Several runs, then the median**: at least 5 for page loads and start-up; report the spread (min–max or p90) too. One run is an anecdote.
- **Throttling**: for web, use the CPU and network throttling preset the budget names; for apps, a real low-end device beats a throttled fast one.
- **Realistic data**: production-like row counts and payload sizes. Seed the test database to year-one size before measuring queries or lists.
- **Quiet machine**: close other heavy apps; on CI, expect more noise and allow for it.
- **Noise floor**: run the base commit several times; a change smaller than that spread is not a regression or an improvement.
- **Warm-up for load tests**: discard the first part of the run; ramp up to the stated load; hold it long enough to see p95 and p99 settle.

## Reading the results

- Percentiles, not averages. Report p50 and p95 for latency; p75 for Core Web Vitals field data (look up the current definition on web.dev).
- Lab and field disagree: lab is for comparing builds; field is the truth about users. When field data exists and lab is fine but field is not, look at what lab misses (slower devices, real networks, third-party scripts, larger accounts).
- A Lighthouse score is a summary; budget the underlying metrics, not the score.
- For `EXPLAIN`: look for sequential or full scans on large tables, row estimates far from actual rows, sorts and hash joins spilling to disk, and nested loops over many rows.

## Recording

In the slice or the lens review:

```markdown
| Budget | Target | Before | After | Method | Result |
|---|---|---|---|---|---|
| Home LCP | ≤ 2.5 s (web.dev, checked <date>) | 3.1 s | 2.2 s | Lighthouse mobile preset, cold, median of 5 | pass |
| GET /orders p95 | ≤ 300 ms @ 50 rps | 420 ms | 180 ms | k6 5 min, seeded 100k orders, staging | pass |
```

Keep the raw output (Lighthouse JSON, trace file, k6 summary) next to the review when it is small, or say where it is.

## When this session cannot measure

No device, no profiler, no load target: the row is `not verifiable`. Give the user the exact steps: which build, which device, which tool and settings, how many runs, and which number to send back. Never estimate a number and present it as measured.
