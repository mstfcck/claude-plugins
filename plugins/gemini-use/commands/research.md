---
description: Run Gemini Deep Research on a topic in the background and save the report in the project
argument-hint: <research topic>
---

Start Deep Research with `gemini_deep_research(action='start', topic='$ARGUMENTS')`. If the user names a file, pass it as `save_path`; else the report goes to `.gemini-use/research/` in the project. It runs in the background: run the returned `wait_command` with Bash in the background, tell the user it has started, and go on. Do not poll.

When it ends: reply in one or two sentences with the saved path. Do not read the file, summarize it or repeat its content unless the user asks.
