# Manual accessibility checks

An automated scan finds missing names, low contrast and invalid ARIA. It cannot tell whether focus order makes sense, whether a name is meaningful, or whether a flow can be finished. These passes cover that. Run them on the running build, per flow the change touches. Record each step's result in the review with the SC it supports. A step you cannot run here is `not verifiable`: write the steps for the user.

## 1. Keyboard or remote only

Put the mouse away (on TV: remote only; on mobile: an external keyboard or Switch Control / Switch Access).

| Step | Look for | SC |
|---|---|---|
| Tab (or arrow) from the top through the whole flow | every interactive element is reached; nothing non-interactive is | 2.1.1, 2.4.3 |
| Watch the focus at every stop | always visible, never under a sticky header, cookie banner or keyboard | 2.4.7, 2.4.11 |
| Open and close each menu, dialog, popover | focus moves in, stays in while open, returns to the trigger on close; Escape closes | 2.1.2, 2.4.3 |
| Activate each control with Enter / Space (select on TV) | it does what a click does | 2.1.1 |
| Hover or focus content that shows tooltips | it can be dismissed without moving focus, and stays while hovered | 1.4.13 |
| Single-key shortcuts | can be turned off or remapped, or only work when the control has focus | 2.1.4 |
| Drag actions | a single-pointer alternative exists (buttons, menu) | 2.5.7 |
| First Tab on a page | a skip link or landmarks let the user bypass repeated blocks | 2.4.1 |

## 2. Screen reader

Use the reader of each target platform: VoiceOver (macOS, iOS), TalkBack (Android), NVDA or Narrator (Windows). One reader per platform is enough for a slice.

| Step | Look for | SC |
|---|---|---|
| Move through the screen element by element | every control announces a meaningful name, its role and its state ("Mute, toggle button, off") | 4.1.2, 1.1.1 |
| Compare the visible label with the announced name | the announced name contains the visible words | 2.5.3 |
| Navigate by headings and landmarks | headings mark the structure; their levels make sense | 1.3.1, 2.4.6 |
| Fill in a form with an error | the label is read with each field; the error is announced and tied to its field | 3.3.1, 3.3.2 |
| Trigger a status change (saved, added to cart, results loaded) | it is announced without moving focus | 4.1.3 |
| Read the page title and language | the title names the page; the language is set, so the voice is right | 2.4.2, 3.1.1 |
| Images | meaningful ones are described; decorative ones are silent | 1.1.1 |

## 3. Zoom, text size and reflow

| Step | Look for | SC |
|---|---|---|
| Browser zoom to 200% (or largest OS text size) | no text cut off or overlapping; all functions still there | 1.4.4 |
| Viewport 320 CSS px wide (400% zoom on a 1280 px window) | content reflows to one column; no horizontal scrolling for text | 1.4.10 |
| Apply the text-spacing bookmarklet or styles (line height 1.5, paragraph spacing 2, letter 0.12, word 0.16 em) | nothing is clipped or overlaps | 1.4.12 |
| Rotate the device | the UI works in both orientations unless one is essential | 1.3.4 |

## 4. Colour, motion and time

| Step | Look for | SC |
|---|---|---|
| View in greyscale | no information carried by colour alone (errors, required fields, chart series) | 1.4.1 |
| Measure each text and UI colour pair with a contrast tool, in every theme | ratios meet 1.4.3 and 1.4.11 | 1.4.3, 1.4.11 |
| Turn on reduced motion | non-essential animation stops or reduces | 2.3.3 (if added) |
| Watch auto-moving content (carousels, tickers) | it can be paused, stopped or hidden | 2.2.2 |
| Let a session or timer run out | the user is warned and can extend | 2.2.1 |
| Anything flashing | not more than three times a second | 2.3.1 |

## 5. Sign-in and repeated input

- Sign-in works with a password manager and paste; no puzzle or memory test without an alternative (3.3.8).
- Information already entered in the same flow is filled in or selectable, not asked again (3.3.7).
- Help (contact, FAQ) appears in the same place on each page that has it (3.2.6).

## Recording

One line per step: SC, result, what you saw, where (URL or screen and state). Example: `2.4.11 fail: checkout, focus on "Apply code" hidden under sticky footer at 1280×720`.
