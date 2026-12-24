---
type: llm
focus: { source: file, path: public/index.html }
---
PASS if every Remove control for a cart item is a real button (a `<button>` element in the markup, or one created in the page script with `createElement("button")`), so it works with the keyboard, and its accessible name identifies the item it removes: visible text or `aria-label` that includes the product name, or visually hidden text that does. FAIL if any Remove control is a clickable `div`/`span`/link, or if all Remove buttons would be announced only as "Remove".
