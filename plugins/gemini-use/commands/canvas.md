---
description: Create a document, app, or code artifact in Gemini Canvas and export it locally
argument-hint: <artifact description>
---

Run `gemini_ask` with `tool_mode='canvas'` for `$ARGUMENTS`, then call `gemini_canvas(action='save')`. It saves to `.gemini-use/canvas/` in the project; if the user names another file, pass it as `save_path`.

Reply in one or two sentences with the saved path. Do not read the file, summarize it or repeat its content unless the user asks.
