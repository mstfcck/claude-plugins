# Common fixes by layer

Measure first, find where the time goes (trace, profiler, `EXPLAIN`), then fix the biggest part. A fix without a before-and-after number is a guess.

## Database

| Symptom | Likely cause | Fix |
|---|---|---|
| Time grows with the number of rows shown | N+1: one query per row | load related rows in one query (join, `IN (...)`, the ORM's eager-loading option) |
| Slow filter or sort on a large table | no index on the filtered or sorted columns | add an index matching the `WHERE` and `ORDER BY` columns, in that order; confirm with `EXPLAIN` |
| Slow deep pages (`OFFSET 10000`) | offset pagination scans skipped rows | keyset (cursor) pagination on an indexed column |
| Query returns far more than shown | `SELECT *` or no `LIMIT` | select only needed columns; always limit lists |
| Counting is slow | `COUNT(*)` over a large table on every page | approximate count, cached count, or "more results" without a total |
| Many writes are slow | one transaction per row | batch inserts and updates |
| Locks and timeouts under load | long transactions, outside calls inside a transaction | keep transactions short; call outside services after commit |
| Connections run out | a new connection per request, or no pool limit | a connection pool sized to the database's limit |

Adding an index also slows writes and uses space; add the ones a measured query needs, not one per column.

## Network and API

| Symptom | Fix |
|---|---|
| Many sequential requests for one screen (waterfall) | one endpoint that returns what the screen needs; or run independent requests in parallel |
| Large JSON responses | return only needed fields; paginate; compress (gzip or brotli) |
| The same data fetched again and again | HTTP caching headers (`Cache-Control`, `ETag`); a client cache with clear invalidation |
| Slow first byte | find the slow part with tracing; move slow work to a background job; cache computed results |
| Slow calls to outside services | timeouts, parallel calls, caching, or moving the call out of the request path |
| Static files slow far from the server | a CDN for images, scripts and styles |
| Repeated identical expensive work | memoize or cache with an explicit expiry and size limit |

## Web rendering

| Metric missed | Common fixes |
|---|---|
| LCP | serve the main image in a modern format at the displayed size; do not lazy-load the LCP image (give it high fetch priority); remove render-blocking scripts and styles; server-render or pre-render the first view; reduce server time |
| INP | break long tasks (yield to the main thread); debounce input handlers; move heavy work to a web worker; avoid re-rendering large trees on each keystroke; reduce third-party scripts |
| CLS | set width and height (or aspect ratio) on images, video and embeds; reserve space for ads and late content; avoid inserting content above what is visible; use `font-display` and matching fallback fonts |
| JS size | code-split by route; remove unused dependencies; import only used parts; replace a heavy library with platform APIs |
| Long lists | virtualize (render only visible rows); paginate or load more |
| Fonts | fewer weights and families; subset; preload the one used above the fold |

Check the current guidance for each Core Web Vital on web.dev; recommended techniques change with browser support.

## Mobile and TV apps

| Symptom | Common fixes |
|---|---|
| Slow cold start | defer work not needed for the first screen (analytics, SDK set-up, prefetches); avoid disk and network on the main thread at launch; show content from a local cache first; on Android look up Baseline Profiles |
| Janky scrolling (missed frames) | recycle list cells (RecyclerView, lazy lists, `List`/`UICollectionView`); decode and resize images off the main thread to the displayed size; flatten deep view hierarchies; avoid layout work per frame |
| Freezes or ANR / hangs | move disk, database, network and heavy parsing off the main thread; no blocking waits on the UI thread |
| High memory, out-of-memory crashes | load images at display size; release caches on memory warnings; fix leaks found by the profiler (listeners, closures holding screens) |
| Large app download | compress and resize assets; ship platform-specific resources only (app bundles, asset catalogs); remove unused libraries |
| Battery drain | batch background work with the platform scheduler; avoid frequent wake-ups, location and polling; prefer push over polling |
| TV focus lag | keep per-focus work tiny; preload the next row's images; smaller images for rows; test on the slowest supported TV box |

Cross-platform toolkits: measure in profile or release mode; reduce work crossing between the native side and the toolkit; use the toolkit's list virtualization.

## Backend under load

- Find the limit before users do: a load test at the brief's expected peak, then above it, to see what fails first (CPU, memory, database connections, an outside API's rate limit).
- Heavy or slow work goes to a queue with a worker; the request returns quickly with a status.
- Set timeouts and limits everywhere: request size, page size, rate limits per user, concurrent jobs.
- Scale up (a bigger server) before scaling out; scaling out, caching layers and read replicas are decisions with cost (`wp decide`, the cost pack).

## Pitfalls

- Optimizing code that the profiler shows is not slow.
- Caching without an invalidation rule, then showing stale or another user's data.
- Fixing in the lab and never checking field data.
- Micro-optimizations that make code harder to read for a gain below the noise floor.
