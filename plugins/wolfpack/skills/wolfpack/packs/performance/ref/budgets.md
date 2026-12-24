# Performance budgets

A budget is a promise in numbers. Without a number, "fast enough" cannot fail, so it is never checked.

## What a budget states

| Field | Example |
|---|---|
| Metric | Largest Contentful Paint (LCP) on the home page |
| Target and unit | ≤ 2.5 s |
| Percentile or statistic | p75 of real users; or median of 5 lab runs |
| Device and conditions | mid-range Android phone, 4G throttling, cold cache |
| Method | Lighthouse mobile preset, `npx lighthouse <url> …`, median of 5 |
| Source of the target | web.dev Core Web Vitals "good", checked <date> |

A budget missing any field is incomplete. Write it in the profile row (short) or a linked file (full table).

## Which budgets to set

Only budgets the product needs and you can measure. Three to six is typical.

| Product surface | Typical budgets |
|---|---|
| Web page or web app | LCP, INP, CLS; JavaScript size per route; total page weight; time to first byte |
| Mobile app | cold start-up time to first usable screen; frame rate (slow or frozen frames) on scrolling screens; ANR or hang rate; app download size; memory on the oldest supported device |
| TV app | start-up time; focus move latency with the remote; frame rate during scrolling rows; memory (TV devices often have little) |
| API or backend | p95 (and p99) response time per key endpoint at a stated load; error rate under load; throughput |
| Database | time of the slowest key query at year-one data size; no full scan on large tables |
| Background jobs | time to complete at expected volume; queue delay |
| Cost-linked | payload per request, calls to paid APIs per user action (with the cost pack) |

## Published thresholds: look them up, cite them

These come from outside sources and change. Look up the current values and cite the page and date in the budget. Do not write them from memory.

| Source | What it gives | Where to look |
|---|---|---|
| Core Web Vitals | "good" thresholds for LCP, INP and CLS, measured at the 75th percentile of page loads | web.dev, the Web Vitals pages |
| Chrome User Experience Report / PageSpeed Insights | real-user field data for public sites | PageSpeed Insights, CrUX docs |
| Android vitals | "bad behaviour" thresholds for start-up time, slow and frozen frames, ANR and crash rates, as shown in Google Play Console | developer.android.com, Android vitals |
| Apple | guidance on launch time and hangs, measured with Xcode Organizer and Instruments | developer.apple.com, "Reducing your app's launch time" and hang documentation |
| TV platforms (Android TV / Google TV, tvOS, Tizen, webOS, Roku) | each platform's performance and certification requirements | the platform's developer docs; store certification checklists |

As of the last check, Core Web Vitals "good" was LCP ≤ 2.5 s, INP ≤ 200 ms, CLS ≤ 0.1 at p75. Confirm on web.dev before using it.

## Derived budgets (no source needed)

- Frame budget = 1000 ms ÷ refresh rate: 16.7 ms at 60 Hz, 11.1 ms at 90 Hz, 8.3 ms at 120 Hz. All work for one frame (input, layout, drawing) must fit, with headroom for the system.
- A budget per part follows from the total: if the page must show content in 2.5 s and the server takes 0.8 s, the client has 1.7 s.
- Payload from network speed: on a connection of N bytes per second, a target of T seconds allows about N × T bytes before anything else runs. State the connection speed you assume.

## Setting the numbers

1. Start from the published threshold for the platform, or from the brief (the user said "must open instantly on the shop's old tablet").
2. Measure the current build. If it is already well within, keep the published threshold; if far over, set the threshold as the target and record the gap as a P1, not a block on every slice.
3. Pick the device the brief's users really have, not the developer's laptop: the oldest supported phone, a mid-range Android, the TV box the market uses.
4. Record the budgets and their sources with `wp decide --class directional`; a budget that changes cost or scope (e.g. a CDN, a bigger server) is Foundational.

## Pitfalls

- Averages instead of percentiles: the mean hides the slow users.
- Budgets measured on a fast laptop on office Wi-Fi.
- A budget with no tool that can measure it in this project.
- Lab numbers presented as field (real-user) numbers, or the other way round. Say which.
- Tightening a budget after a bad week without a reason, or loosening it to pass a review. Both are decisions with the user's words.
