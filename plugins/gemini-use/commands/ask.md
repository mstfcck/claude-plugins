---
description: Send a prompt to Gemini Web with optional model, tool mode, or file attachments
argument-hint: <prompt>
---

Use `gemini-use` MCP tools to send `$ARGUMENTS` to Gemini Web. Pass `model` only if the user names one; else the tools use Auto. Return the answer. If the result has `saved_to`, the answer is long: give the path and one sentence about it, not the text. To save an answer or its code, use `gemini_response_action` with `save_answer` or `download_code`; never write it out yourself.
