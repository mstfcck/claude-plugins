# Gemini Use

<img src="logo.png" width="96" alt="">

Lets Claude Code use Gemini Web (`gemini.google.com/app`) and other sites through a Chrome window you signed in to.

## Before you install

- **It acts as you.** The tools control a real, signed-in browser. They can read any page open in it, click, type and run JavaScript there.
- **Google's terms may not allow it.** Automating the Gemini web interface can break Google's terms of service and put your account at risk. Use an account you can afford to lose access to. For production work, use the official Gemini API.
- **The debugging port is open to your computer.** While that Chrome window runs, any program on your computer can control it through port 9222. The window uses its own profile (`~/.gemini-use/chrome-profile`), separate from your normal Chrome. Close it when you finish.
- **Page text can try to give Claude instructions.** Review a tool call before you approve it.

The plugin itself sends no telemetry. It is not affiliated with Google.

The idea comes from [browser-use](https://github.com/browser-use/browser-use). This is a separate project, not affiliated with it.

## Install

Needs Python 3.11 or newer and Google Chrome (or Chromium on Linux).

```bash
claude plugin install gemini-use --marketplace mstfcck/claude-plugins
```

Then, in Claude Code:

1. Run `/gemini-use:setup`. It installs Playwright and opens the Chrome window.
2. Sign in to Gemini in that window. The sign-in is kept for next time. Without it, only plain prompts with the default model work.
3. Restart Claude Code.

On Windows, the setup writes the Python path into the plugin's `.mcp.json`, which an update replaces.

## Updates

```bash
claude plugin marketplace update mstfcck
claude plugin update gemini-use@mstfcck
```

Then restart Claude Code. On Windows, run `/gemini-use:setup` again after it. To get updates without these commands, run `/plugin`, open Marketplaces, choose `mstfcck` and turn on auto-update.

Claude Code does not show what changed. Read it in the [changelog](CHANGELOG.md) or in the [releases](https://github.com/mstfcck/claude-plugins/releases).

## Commands

| Command | What it does |
|---|---|
| `/gemini-use:setup` | Installs the dependencies and starts Chrome |
| `/gemini-use:ask <prompt>` | Sends a prompt, with an optional model, tool or files |
| `/gemini-use:research <topic>` | Runs Deep Research and saves the report |
| `/gemini-use:canvas <description>` | Makes a document or app in Canvas and exports it |
| `/gemini-use:media <image\|video\|music> <prompt>` | Generates media and downloads it |
| `/gemini-use:notebook <list\|open\|create> [name]` | Works with notebooks |
| `/gemini-use:schedule [list\|task]` | Lists or creates scheduled actions |

You can also just ask; the `gemini-use` skill picks from the 27 MCP tools.

When Google changes the Gemini page, a selector can stop working. Claude then falls back to a numbered snapshot of the page (`browser_snapshot`).

## Models, thinking levels and limits

Prompts use Auto unless you name another model, for example "ask Gemini with Helium, thinking level high". Gemini keeps the last model used as its setting.

### What Google says

From Google's help pages [About Gemini models](https://support.google.com/gemini/answer/18648722?hl=en) and [Gemini Apps limits](https://support.google.com/gemini/answer/16275805?hl=en), read on 2026-12-27. Google can change this at any time, so the pages count, not this summary. They describe personal accounts; with a work or school account, it depends on the Workspace license.

| Model | What it is for | Plans that can choose it in a chat |
|---|---|---|
| Auto | Chooses the model and the thinking level for each prompt, and saves usage | All |
| Helium | Speed and performance in balance | All |
| Neon | Deeper analysis and complex workflows | Pro, Ultra |
| Carbon | Advanced coding and the hardest, longest problems | Ultra |

- **Auto** chooses only between Helium and a fast, lightweight model. No wording in a prompt makes it use Neon or Carbon; you choose those yourself.
- **Thinking levels** are Low, Medium and High. You can set one only for a model that you choose yourself. Without a choice it is Low.
- **Usage** depends on the prompt, the model, the features and the length of the chat. Stronger models and higher levels use more. Deep Research and video use a lot.
- **Limits** refresh every 5 hours, until you reach a weekly limit. Google publishes no number of prompts, only how the plans compare:

| Plan | Usage limit | Context window |
|---|---|---|
| No plan | Standard | 32k tokens |
| Google AI Plus | 2x standard | 128k tokens |
| Google AI Pro | 4x standard | 1 million tokens |
| Google AI Ultra | 5x or 20x Pro | 1 million tokens |

- **At the limit**, with a plan, chats go on with the fast, lightweight model. Without one, you wait for the refresh or upgrade.

### What the plugin does

| Model | Thinking level | How it runs |
|---|---|---|
| Auto (default) | Set by Gemini | Claude waits for the answer |
| Helium | Low, Medium, High | Claude waits for the answer |
| Neon, Carbon | Low, Medium, High | In the background; the answer goes to a file |

Neon and Carbon can be slow when a program sends the prompt. In our few tests, Neon needed 1.5 to 11 minutes for a one-line prompt that it answered at once when sent by hand. Carbon needed 9 minutes. We do not know why. The plugin waits up to 30 minutes for them. If you need an answer soon, use Auto or Helium, or send the prompt yourself.

If Gemini answers with an error, or a model does not answer in time, the plugin sends the prompt once more with Auto and tells you. That answer does not come from the model you asked for.

## Where files go

Everything Claude saves from Gemini goes to `.gemini-use/` in your project:

```text
.gemini-use/
├── research/      Deep Research reports, with the pages Gemini opened (.md)
├── images/        images
├── videos/        videos
├── music/         music (Gemini makes .mp4 files)
├── canvas/        Canvas documents and apps (.md, .html)
├── code/          code blocks from an answer
├── answers/       long answers, and answers you ask to keep (.md)
├── screenshots/   browser screenshots
└── jobs/          the result of each background job (.json)
```

The plugin's code writes these files. Claude does not type the content again; for reports, media and long answers it gets only the path and a few facts, which saves tokens. Ask for a summary if you want one.

Deep Research, images, videos, music and prompts with Neon or Carbon run in the background, each in its own tab that closes when it is done. You can go on working meanwhile, but keep Claude Code and the Chrome window open. If you close Claude Code, Gemini may still finish; the job file has the link to the chat.

File names are `<date>-<title>`, for example `2026-12-23-galata-tower-history.md`. Nothing is overwritten: a second file with the same name gets `-2`. To save somewhere else, name the folder or file in your request.

A `.gitignore` in the folder keeps these files out of git. Delete it if you want to commit them; it does not come back. In a git worktree the folder can be in the main checkout; Claude tells you the full path.

## Start Chrome

Claude starts the Chrome window when it needs it, with the `gemini_start_chrome` tool. The window stays open when Claude Code closes. Chrome's log is in `~/.gemini-use/chrome.log`.

To start it yourself, run `scripts/start-chrome.sh` (macOS, Linux) or `scripts\start-chrome.ps1` (Windows) from the plugin's folder, in your own terminal.

| Environment variable | What it changes | Default |
|---|---|---|
| `CHROME_CDP_PORT` | The debugging port | `9222` |
| `GEMINI_DOWNLOAD_DIR` | The folder for saved files | `.gemini-use` in the project |
| `GEMINI_USE_PROFILE` | The Chrome profile folder | `~/.gemini-use/chrome-profile` |

## Develop

From the root of the [repository](https://github.com/mstfcck/claude-plugins):

```bash
make check-gemini-use
```

The tests use a simulated browser and need no Chrome or Playwright. The rules for changes, versions and releases are in [CONTRIBUTING.md](https://github.com/mstfcck/claude-plugins/blob/main/CONTRIBUTING.md).

## License

MIT. See [LICENSE](LICENSE).
