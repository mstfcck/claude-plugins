---
description: Install this plugin's dependencies and start the Chrome window it controls
disable-model-invocation: true
---

Set up this plugin. Before you start, tell the user that Playwright is downloaded from PyPI into the plugin's data folder.

1. Install the dependencies:
   - macOS/Linux: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/install.sh" "${CLAUDE_PLUGIN_DATA}/venv"`
   - Windows: `powershell -ExecutionPolicy Bypass -File "${CLAUDE_PLUGIN_ROOT}\scripts\install.ps1" -VenvDir "${CLAUDE_PLUGIN_DATA}\venv"`
2. Start Chrome with the `gemini_start_chrome` tool. Do not run the start script through Bash: in Claude Code's sandbox, Chrome cannot open its profile.
3. Ask the user to sign in to https://gemini.google.com/app in that window themselves. Never enter credentials for them.
4. Ask the user to restart Claude Code so that the server starts with the new environment, then check it with `gemini_status`.
