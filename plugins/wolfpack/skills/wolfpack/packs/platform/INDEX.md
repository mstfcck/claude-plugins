# Platform pack

Standard: no single standard; built on a platform matrix (platform × minimum version × distribution channel × policy documents) and each store's or platform's own published rules: Apple App Store Review Guidelines, Google Play Developer Policy, Chrome Web Store Program Policies, Microsoft Store Policies, the smart-TV vendors' store requirements, and Baseline (web.dev) for browser support. These change often: never state their content or version numbers from memory; research them and cite URL and date.

## When it applies

Always, once the brief names platforms. It matters most for native apps, app stores, browser extensions, TV, watch or car apps, device features (camera, location, notifications, Bluetooth), and anything that needs a permission or a review before users can get it. A single internal web tool for one browser is `light`.

## Light: self-check while building

1. The change runs on every target platform in the brief, not only the one in front of you; say how you checked each (build, simulator, device, browser) or mark it `not verifiable`.
2. The minimum OS, SDK or browser versions in the profile row are respected: no API newer than the minimum without a version check.
3. Any new permission or entitlement (camera, location, notifications, background work, contacts) is declared in the manifest, with a user-facing reason string, and is needed by the feature.
4. Store or platform policy implications are flagged: payments, account creation, user-generated content, children, tracking or data collection, content rights. Flag means a P1 row or a question, not a guess.
5. No platform-only API without a fallback or a guard on the other platforms (feature detection on web, platform checks in cross-platform code).

## Full: the platform matrix

Build `ref/platform-matrix.md`'s table for every target in the brief, from research. Then:

- Minimum versions are a Directional decision unless they cut out a large part of the brief's users; then Foundational (who is left out, what is gained).
- Each distribution channel gets its policy documents read for the product's sensitive areas (`ref/store-and-policy.md`), cited with URL and date, before design locks the flows they affect (sign-in, payments, permissions, children).
- On web, pick a browser support target (`ref/web.md`).

Profile row "Scope / level": targets, minimums and channels, with the research date, for example `iOS ≥ 17 App Store · Android API ≥ 26 Play · web Baseline widely available · research 2026-12-16`. The numbers come from research, not from this example. Re-check when a platform or channel is added, before each store submission, and when research is older than six months.

## The lens review (`lens:platform`)

1. For each target in the matrix the change touches: built and run there, or `not verifiable` with the steps for the user.
2. New APIs against the minimum versions; new permissions against the manifest and their reason strings.
3. The change against the policy notes in `.wolfpack/research/`; a conflict is a finding with the rule's URL.
4. Any rule the research is older than six months on: re-check before passing.

Rules: a store rule is a fact to cite, not an opinion; "probably fine with review" is `not verifiable`.

## Sections (`ref/`)

| File | Read it when the work has |
|---|---|
| `platform-matrix.md` | choosing or adding platforms, minimum versions, cross-platform code, device features |
| `store-and-policy.md` | a store submission, payments, accounts, permissions, children, tracking, user content |
| `web.md` | a web app or site, browser support targets, PWAs, browser extensions |
