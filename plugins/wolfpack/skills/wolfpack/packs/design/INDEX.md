# Design pack

Standard: no single standard; built on design tokens (the W3C Design Tokens Community Group format as the reference shape), the target platforms' own guidelines (Apple Human Interface Guidelines, Material Design 3, the TV vendors' guides; look up the current versions, never quote them from memory), and a fixed list of screen states. The process (concepts, foundations, flows, hand-off) is `playbooks/design.md`; this pack holds the criteria it checks against. Whether everyone can use the result is the accessibility pack.

## When it applies

Any screen, page, component, email or visual output a person sees; a new flow; a change to colours, type, spacing or layout. A backend change with no visible effect is `none`.

## Light: self-check while building

1. Every screen the change touches has its states: empty, loading, error, success, and offline or no permission where they can happen (`ref/states.md`).
2. Colours, type, spacing, radius and motion come from the tokens; no raw hex values, pixel sizes or one-off styles in the change.
3. Every tap or click target is at least 24×24 CSS px, and the platform minimum on touch screens (confirm the current HIG / Material value).
4. Text still fits at 200% text size and with the longest supported translation (plan for about 30–40% growth from English); nothing is clipped by a fixed-height box.
5. The screen matches the chosen concept and the existing components: the same thing looks and behaves the same everywhere.

## Full: concept, foundations, flows

The design playbook runs in this order; each step has an output the build can check:

- **Concept:** 2–3 different directions of the key screen; the user picks one (`wp decide --class directional`).
- **Foundations:** tokens by role (`ref/tokens.md`), with contrast pairs checked. In an existing product, extract the tokens that already exist first.
- **Per-flow design:** each MVP flow prototyped end to end with its states, shown to the user before it is built. Prototypes live in Claude Artifacts or Claude Design when the session has them, otherwise as HTML in `prototypes/`.

Profile row "Scope / level": the token file, the prototype location and the target platforms' guidelines with dates, for example `tokens: src/theme/tokens.json · prototypes/ · HIG + Material 3 (checked 2026-12) · light+dark`. Re-check when a platform, theme, locale or the brand changes.

## The lens review (`lens:design`)

1. Open the prototype or the running UI for every screen and state the change touches (a Claude Design link: read it with the Artifact tool, without changing it). Never review a design you did not open.
2. Walk `ref/checklist.md` sections that apply. One row per item: result (`pass`, `fail`, `n/a`, `not verifiable`) and evidence (screen, state, file:line or token name).
3. A `fail` is a finding with severity `blocking` (breaks a flow, hides information, breaks a token or platform rule) or `should fix`.
4. Compare with the prototype the user approved: a visible difference that was not decided is a finding.

Rules: judge against the tokens and the chosen concept, not taste; a finding the user disagrees with is their call, recorded with `wp decide`.

## Sections (`ref/`)

| File | Read it when the work has |
|---|---|
| `checklist.md` | a design review or lens review; localization, platform or content checks |
| `tokens.md` | colours, type, spacing or theming; setting up or extending foundations |
| `states.md` | a new screen, a list, a form, a network call, or anything that can be empty or fail |
