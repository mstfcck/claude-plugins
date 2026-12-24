# Design tokens

Tokens are named design decisions (a colour, a size, a duration) that the code reads instead of raw values. They make a theme change one edit, keep screens consistent, and let a review check numbers instead of opinions.

Reference format: the W3C Design Tokens Community Group (DTCG) format, JSON with `$value` and `$type` per token and groups by nesting. Look up its current status and spec version before depending on a detail of it; tools that read it (Style Dictionary, Tokens Studio, others) change too, so check their current docs (Context7 or the official site).

## Three layers

| Layer | Example name | Holds | Used by |
|---|---|---|---|
| Primitive | `color.blue.600`, `size.16` | the raw palette and scale | semantic tokens only |
| Semantic (role) | `color.text.primary`, `color.surface.danger`, `space.md` | what the value is for | components and screens |
| Component (optional) | `button.primary.background` | one component's choice | that component |

Screens and components use semantic or component tokens, never primitives and never raw values. A theme (dark, high contrast, a brand) swaps which primitive a semantic token points to.

## The minimum set

- **Colour roles:** text (primary, secondary, disabled, on-accent), surface (base, raised, sunken), border, accent, and status (success, warning, danger, info), each with its "on" colour.
- **Type scale:** a small set of named styles (display, title, body, label, caption) with size, line height and weight. Sizes in units that respect the user's text setting (rem on web, sp on Android, Dynamic Type styles on Apple platforms).
- **Spacing scale:** a short geometric or 4/8-based scale (`space.xs` to `space.xl`), not arbitrary numbers.
- **Radius, elevation or shadow, border width.**
- **Motion:** durations and easings, plus what happens under reduced motion.
- **Breakpoints or size classes** for the screen sizes in the brief.
- **Focus ring:** colour, width and offset, as its own token.

## Contrast pairs

List each text or icon colour with each surface it may sit on, in every theme, and record the ratio (the row below is an example):

| Foreground | Background | Theme | Ratio | Needs | Result |
|---|---|---|---|---|---|
| `color.text.primary` | `color.surface.base` | light | 15.3:1 | 4.5:1 | pass |

Needs: 4.5:1 for normal text, 3:1 for large text, icons, control borders and focus rings (WCAG 1.4.3, 1.4.11). Compute the ratio from the real values with a tool; do not guess. A brand colour that fails is used for large text or decoration only, or darkened as a new token; changing the brand is the user's decision.

## Where tokens live

- One source file (for example `tokens.json` or the theme file of the framework), generated into the platform formats if there are several platforms.
- Record the location in the profile's design row and in the Design section.
- In an existing product, extract what already exists (CSS custom properties, the theme object, the style files) before adding anything. Duplicate values that mean the same role become one token.

## Pitfalls

- Naming by value (`blue`, `gray-light`): the name lies after the next theme change. Name by role.
- A token per screen: tokens multiply and stop meaning anything. Add a token only when a role is new.
- Dark mode by inverting colours: shadows, elevation and brand colours need their own choices and contrast checks.
- Spacing in fixed pixels for text containers: breaks at large text sizes.
- Raw values creeping back in a hurry. A lint rule (for example a stylelint rule against raw colours, or a search for `#` in style code) catches it cheaply.
