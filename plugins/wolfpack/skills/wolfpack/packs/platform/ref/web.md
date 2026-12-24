# Web platform

The web has no store review, but it has many browsers, versions and devices. Pick a support target once, write it down, and check features against it instead of against the browser on your machine.

## Picking a browser support target

Reference: Baseline (web.dev/baseline, maintained by the W3C WebDX Community Group). A feature is "Baseline newly available" when it works in all the core browsers, and "widely available" some time after that (look up the current definition and the browser set it covers before citing it). Options, as a Directional decision:

| Target | Good for | Cost |
|---|---|---|
| Baseline widely available | public products, unknown or older devices | newest features need fallbacks or wait |
| Baseline newly available, or a named year | modern audiences, internal tools on managed devices | some users on older browsers get a degraded experience |
| Explicit browser list with versions | a contract or enterprise requirement says so | must be maintained by hand |

Write it into the profile's platform row and into the build config where the stack supports it (for example a `browserslist` entry, which bundlers, CSS tools and linters read). Check the tool's current support for Baseline queries in its docs.

## Checking a feature

- Look it up on MDN (browser compatibility table) or caniuse.com, and note its Baseline status. Cite the page and date when it decides something.
- Outside the target: feature detection (`if ('share' in navigator)`, CSS `@supports`) with a fallback, or a polyfill whose size and licence you check.
- Never detect browsers by user agent to decide features.
- Linters can flag features outside the target (for example eslint or stylelint plugins for browser compatibility). Check current options in their docs.

## Devices and conditions

- Test widths from 320 CSS px (phone, and WCAG 1.4.10 Reflow) up to large desktop; touch and pointer; keyboard only.
- Slow network and slow CPU: the performance pack has the budgets.
- Safari on iOS is the only engine on iPhones in many markets: test it, not only Chrome's mobile emulation. Engine rules per market can change; research them if the brief depends on another engine on iOS.
- Private browsing and blocked third-party cookies or storage: the app still works, or says why not.

## Progressive web apps

- Installability, offline support, push notifications and background sync differ by browser and OS, and change. Research each one the MVP needs, per target, with URL and date.
- A service worker that caches badly can serve old code for days: plan versioning and an update prompt.
- Storage can be evicted by the browser; do not treat it as permanent without asking for persistence and handling loss.

## Browser extensions

- Each store requires a manifest version and limits permissions; read the store's current policies and the browser's extension docs (`store-and-policy.md`).
- Request the narrowest host permissions and optional permissions where possible; broad permissions slow review and scare users.
- Remote code is restricted by the major stores: check the current rule before loading any script from a server.

## Pitfalls

- "Works on my browser": test the oldest browser in the target, and Safari.
- A new CSS or JS feature used without checking the target, discovered by a user.
- Permissions (location, camera, notifications) asked on page load instead of on the user's action; browsers may block or quiet such prompts.
- Hover-only menus or tooltips that touch users cannot open.
