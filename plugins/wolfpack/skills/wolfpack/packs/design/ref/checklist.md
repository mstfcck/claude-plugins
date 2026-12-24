# Design checklist

Run it on every design and every UI change, including small ones. Result per item: `pass`, `fail`, `n/a` or `not verifiable`, with evidence (screen, state, token or file:line). Thresholds are WCAG 2.2 AA plus common platform values; confirm current platform values in the guideline before relying on them, and cite it with URL and date.

## A. Consistency

- [ ] Only tokens and existing components. A new token or component is added to the foundations first, then used.
- [ ] The same thing looks and behaves the same everywhere (a delete button, a date, an empty list).
- [ ] Matches the chosen concept and the prototype the user approved; differences were decided, not drifted into.

## B. States and content

- [ ] Each screen has the states from `states.md` that can happen on it.
- [ ] Zero, one, many and very many items; very long and very short text; missing images or optional fields.
- [ ] Destructive actions are confirmed or can be undone; the label names what is lost.

## C. Localization

- [ ] Shown with real strings in every supported language, not English-only mockups.
- [ ] The longest translation fits (expect 30–40% growth from English; long single words in German, Finnish, Turkish).
- [ ] Diacritics are not clipped: marks above capitals (İ Ö Ü Ğ Â), marks below (Ç Ş), descenders (g ğ y p), in buttons, tabs, chips, badges and table rows.
- [ ] No fixed heights tuned to English text; line height leaves room for marks.
- [ ] Case changes are locale-aware (Turkish i → İ, ı → I); no forced uppercase without knowing the language.
- [ ] The font covers every glyph of every supported language at every weight used.
- [ ] Truncation is defined per element (wrap, ellipsis, scale) and never hides meaning.
- [ ] No text inside images or icons.
- [ ] Right-to-left layouts are mirrored, if a right-to-left language is supported.
- [ ] Dates, numbers, currency, plurals and sort order follow the locale.

## D. Accessibility basics

The full check is the accessibility pack, criterion by criterion. These are the misses a design causes:

- [ ] Contrast: text 4.5:1, large text and UI parts 3:1, in every theme (1.4.3, 1.4.11).
- [ ] Meaning never by colour alone (1.4.1).
- [ ] Targets at least 24×24 CSS px and the platform minimum on touch (2.5.8).
- [ ] A visible focus state is designed for every interactive component (2.4.7).
- [ ] No action that only a gesture, hover or drag can do (2.5.1, 2.5.7).
- [ ] Text scales to 200% or the largest platform text size without overlap (1.4.4).
- [ ] Motion can be reduced; nothing flashes more than three times a second (2.3.1).
- [ ] Errors are described in text next to their cause, with how to fix them (3.3.1, 3.3.3).

## E. Platform

- [ ] Follows the current guideline of each target platform, with the research linked and dated.
- [ ] Safe areas, notches, system bars and system gestures respected; TV overscan or safe area respected.
- [ ] Navigation follows the platform's pattern (tab bar, navigation drawer, back behaviour) unless a decision says otherwise.
- [ ] TV: readable at viewing distance, focus state obvious, every screen reachable with the remote, back does what the platform expects.
- [ ] Light and dark themes, if the platform or brief expects them.
- [ ] Every screen size and orientation in the brief is shown (phone, tablet, desktop widths, TV).

## F. Words

- [ ] Terms are the same everywhere and in every language.
- [ ] Buttons say what happens ("Delete playlist"), not "OK" or "Yes".
- [ ] Permission and consent prompts appear when the feature needs them, and say why in the user's terms.
- [ ] Error messages say what happened and what to do next; no codes alone, no blame.

## G. Audience fit

- [ ] Matches the brief's users: age, expertise, where and how they use it (on the go, at a desk, from the sofa).
- [ ] If children can use it: age-appropriate language, no dark patterns, parental gates where the store requires them (research the store rule).
- [ ] No dark patterns for anyone: no pre-ticked consent, no hidden cancel, no confirm-shaming.

## Severity

- `blocking`: a user cannot finish a flow, information is hidden or wrong, a contrast or target-size criterion fails, a platform rule that affects store review is broken.
- `should fix`: inconsistency, a missing rare state, weaker wording. Becomes a P1 row if not fixed in the slice.
