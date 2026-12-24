# Accessibility pack

Standard: WCAG 2.2 (86 success criteria, levels A, AA, AAA); level AA is the default. The criteria table in `ref/` is the list; a review starts from it, not from memory. How screens look and their states is the design pack; this pack is whether everyone can perceive and operate them.

## When it applies

Any user interface: screens, pages, components, forms, emails, documents, media, a TV or watch UI, a CLI's output meant for people. A pure API, library or batch job with no UI is `none`.

## Light: self-check while building

1. Every image, icon and icon-only button that carries meaning has a text alternative; decorative images are hidden from assistive tech (1.1.1).
2. Every action works with the keyboard (or remote / D-pad) alone, through real controls (`button`, `a`, `input` or the platform's native control) that expose name, role and state, not clickable `div`s (2.1.1, 4.1.2).
3. Every input has a visible label tied to it in code, and errors say in text what is wrong and how to fix it (1.3.1, 3.3.2, 3.3.1).
4. Text contrast is at least 4.5:1 (3:1 for large text); control borders, icons and focus indicators at least 3:1 against what is next to them. Measure the token values, do not judge by eye (1.4.3, 1.4.11).
5. Focus is always visible and never hidden under sticky headers, banners or dialogs, and it moves in a logical order (2.4.7, 2.4.11, 2.4.3).

## Full: pick the level and the platforms

Level, a Foundational decision with a recommendation:

- **AA** is the minimum. Never go below it without a user override recorded with `wp decide`.
- **Add single AAA criteria** where the brief's users need them, each with a reason: older users or low vision → 1.4.6, 1.4.8; cognitive or learning disabilities → 3.1.5, 3.3.9; limited dexterity → 2.5.5. All of AAA is rarely a sensible target.
- **Mark criteria n/a** with a reason a stranger can check ("1.2.x: no audio or video in the product"). Never mark one n/a to pass a review.
- **Platforms other than the web:** apply each criterion through the platform's own accessibility API and settings (`ref/platforms.md`).
- **Law:** some markets require a named standard for some products (for example the European Accessibility Act in the EU). That is research for the brief's markets with URL and date, not memory; raise the level if it says so.

Profile row example: `WCAG 2.2 AA + 1.4.6, 2.5.5 · n/a 1.2.x (no media) · web, iOS`. Re-check when users, platforms or markets change.

## The lens review (`lens:accessibility`)

1. Select the rows: every A and AA criterion plus the added ones, minus the n/a ones, that the change can affect.
2. One row each: SC, result, evidence.
   - `pass`: measured or seen (contrast ratio from the real colours, target size from code, the accessible name in the code), with file:line or screen.
   - `fail`: a finding by itself. Cite the SC, the screen, and who cannot do what ("a keyboard user cannot reach Save").
   - `n/a`: the change does not touch what the criterion is about.
   - `not verifiable`: needs a device, screen reader or running build you do not have. Give the user the exact steps.
3. Run an automated scan (axe, Lighthouse, the platform's scanner) and record command and result. It catches only part of WCAG; a clean scan is not a pass for criteria it cannot test.
4. Do the manual pass from `ref/manual-checks.md`: keyboard or remote only, screen reader, zoom and reflow.

Rules: no evidence, no pass; "not verifiable" is not pass; only the user accepts an unmet AA criterion, recorded with `wp decide`.

## Sections (`ref/`)

| File | Read it when the work has |
|---|---|
| `wcag-2.2-criteria.md` | any lens review, a level choice, or a criterion you need the number or link of |
| `platforms.md` | a native mobile, desktop, TV or watch UI, or touch targets |
| `manual-checks.md` | a lens review on a running UI: keyboard, screen reader, zoom, reflow, motion |
