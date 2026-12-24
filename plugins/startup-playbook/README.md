# Startup Playbook

<img src="logo.png" width="96" alt="">

Startup advice and product scoping for founders, based on ideas from Sam Altman's *Startup Playbook*.

## Install

```bash
claude plugin install startup-playbook --marketplace mstfcck/claude-plugins
```

## Updates

```bash
claude plugin marketplace update mstfcck
claude plugin update startup-playbook@mstfcck
```

Then restart Claude Code. To get updates without these commands, run `/plugin`, open Marketplaces, choose `mstfcck` and turn on auto-update.

Claude Code does not show what changed. Read it in the [changelog](CHANGELOG.md) or in the [releases](https://github.com/mstfcck/claude-plugins/releases).

## Skills

| Skill | When it runs | What it does |
|---|---|---|
| `/startup-playbook:operating-advisor` | On its own or when you call it | Judges ideas, pivots, hiring, growth, unit economics and fundraising |
| `/startup-playbook:product-engine` | On its own or when you call it | Cuts an MVP to its core, sizes the architecture for 10 times today's load, plans weekly improvements |
| `/startup-playbook:drumbeat` | Only when you call it | Writes a monthly review from your git history and your metrics |

The skills answer in the language you write in.

## Good to know

- Numbers such as the ~$500 customer value threshold are rules of thumb, not financial or legal advice.
- If you also use [Wolfpack](../wolfpack/README.md), both can react to a request to scope a product. Call the one you want by name.
- This plugin is an independent work. Sam Altman and Y Combinator did not write or endorse it.

## Develop

From the root of the [repository](https://github.com/mstfcck/claude-plugins):

```bash
make check-startup-playbook
```

The rules for changes, versions and releases are in [CONTRIBUTING.md](https://github.com/mstfcck/claude-plugins/blob/main/CONTRIBUTING.md).

## License

MIT. See [LICENSE](LICENSE).
