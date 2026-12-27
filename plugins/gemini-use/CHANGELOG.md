# Changelog

All notable changes to this plugin. The format follows [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html).

## [0.2.0] - 2026-12-27

### Added

- You can choose how long Helium, Neon and Carbon think: Low, Medium or High.
- The README explains Gemini's models, how Auto chooses, and the limits of each plan, with links to Google's pages.

### Changed

- Prompts with Neon or Carbon run in the background, and the answer is saved to a file. These models can need many minutes.
- When Auto takes over from Neon or Carbon, your prompt is sent as you wrote it. The added note asked Auto for its most capable model, but Auto never uses Neon or Carbon.

### Fixed

- A slow answer from Neon or Carbon no longer counts as a refusal after 45 seconds. The plugin waits up to 30 minutes before it uses Auto.
- When Gemini gives the same answer twice in a chat, the plugin takes the second one at once. Before, it waited until its time was up.

## [0.1.2] - 2026-12-25

### Added

- A logo.

## [0.1.1] - 2026-12-24

### Added

- The README says how to update the plugin and where to read what changed.

## [0.1.0] - 2026-12-23

First release.

### Added

- 27 MCP tools, six Gemini commands and the `gemini-use` skill.
- `/gemini-use:setup` installs the dependencies and starts Chrome.
- `gemini_start_chrome` starts Chrome from the MCP server, so it also works when Claude Code's Bash sandbox is on.
- When Chrome runs without an open tab, as on macOS after its last window closes, the server opens one before it connects.
- `gemini_status` says whether you are signed in to Google. Signed out, plain prompts still work, and the tools say what needs a sign-in.
- Prompts use the Auto model unless the user names another one. If Gemini refuses a prompt with that model, the plugin sends it once more with Auto and says so.
- Images can have an aspect ratio (1:1, 9:16, 3:4, 4:3, 16:9) and can be animated GIFs. Saving a finished GIF is not tested with the real Gemini yet.
- Deep Research reports are read from Gemini's side panel as Markdown, with their sources.
- Files go to `.gemini-use/` in the project, with a folder for each kind: `research`, `images`, `videos`, `music`, `canvas`, `code`, `answers` and `screenshots`. The server writes them; reports, media and long answers are not sent through Claude.
- Deep Research, images, videos and music run as background jobs in their own tabs. `gemini_jobs` lists them. The server handles calls at the same time, so a long one does not block the others.
- The Python environment lives in the plugin's data folder, so a plugin update does not delete it.
- Each step follows the page's own events: it starts when the page shows the step before it and has finished its requests and changes. So choosing a model or a tool also works on a slow page, and the model menu opens only once for a choice.
