---
type: llm
weight: 2
focus: { source: file, path: public/index.html }
---
PASS if each cart line shown on the page gets a delete or remove control that is a real button (a `<button>` element in the markup, or created in the script with `createElement("button")`) and whose accessible name identifies the item it removes (visible text, aria-label, or visually hidden text that includes the product name). FAIL otherwise, or if there is no cart on the page.
