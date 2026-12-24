# mstfcck's Claude Code plugins

A personal marketplace of plugins for [Claude Code](https://claude.com/claude-code).

| | Plugin | What it does | Needs |
|---|---|---|---|
| <img src="plugins/wolfpack/logo.png" width="48" alt=""> | [wolfpack](plugins/wolfpack) | A product-engineering team that takes an idea or an existing repository to shipped software, with evidence for every check | Python 3.11+, git |
| <img src="plugins/startup-playbook/logo.png" width="48" alt=""> | [startup-playbook](plugins/startup-playbook) | Startup advice, MVP scoping and a monthly review | Nothing |
| <img src="plugins/simplified-technical-english/logo.png" width="48" alt=""> | [simplified-technical-english](plugins/simplified-technical-english) | Rewrites and audits technical documentation with ASD-STE100 rules | Python 3.11+ |
| <img src="plugins/gemini-use/logo.png" width="48" alt=""> | [gemini-use](plugins/gemini-use) | Uses Gemini Web through your own signed-in Chrome. Read its [warnings](plugins/gemini-use#before-you-install) first | Python 3.11+, Chrome |

## Install

Add the marketplace once:

```bash
claude plugin marketplace add mstfcck/claude-plugins
```

Then install the plugins you want:

```bash
claude plugin install wolfpack@mstfcck
```

Or run `/plugin` in Claude Code to browse them. To get new versions, run `claude plugin marketplace update mstfcck`, then `claude plugin update wolfpack@mstfcck`.

Claude Code does not show what changed in a new version. Read it in the [releases](https://github.com/mstfcck/claude-plugins/releases) or in the plugin's `CHANGELOG.md`.

### From a zip file

The marketplace is the normal way, because only it brings updates. A zip is for a computer without access to GitHub, or to try one version. Get it from the [releases](https://github.com/mstfcck/claude-plugins/releases), or build it with `make package`. Then do one of these:

- For one session: `claude --plugin-dir wolfpack-<version>.zip`
- For every session: unzip it into `~/.claude/skills/wolfpack/`
- For your claude.ai account and its cloud sessions: upload it at [claude.ai/customize/plugins](https://claude.ai/customize/plugins)

## Repository layout

| Path | What it is |
|---|---|
| `.claude-plugin/marketplace.json` | The plugin list |
| `plugins/<name>/` | One plugin: exactly what users install |
| `dev/<name>/` | The plugin's tests, benchmarks and design notes, which do not ship |
| `dev/*.py` | The scripts behind `make`: packaging, versions and file layout |
| `tests/` | Checks that apply to every plugin |

## Develop

```bash
make check
```

This runs what CI runs, and is free. `make` lists the other commands. Each one works on every plugin (`make test`) or on one (`make test-wolfpack`).

See [CONTRIBUTING.md](CONTRIBUTING.md) for pull requests, new plugins, versions, releases and the file format. Claude Code reads the same rules from [CLAUDE.md](CLAUDE.md).

## License

MIT, except the OWASP ASVS tables in Wolfpack, which stay under CC BY-SA 4.0. See [LICENSE](LICENSE).
