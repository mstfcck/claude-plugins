# Claude Code plugin marketplace

This repository is the `mstfcck` marketplace: each folder in `plugins/` is one plugin that users install. The rules below hold for everyone who changes it, and CONTRIBUTING.md is part of them:

@CONTRIBUTING.md

## Where things are

| Path | What it is |
|---|---|
| `plugins/<plugin>/` | What users get. Everything in it ships, so tests and development notes do not belong here |
| `dev/<plugin>/` | Tests, fixtures and benchmarks of one plugin. Does not ship |
| `dev/plugins.py`, `dev/style.py` | Packages, versions and releases; the file format |
| `tests/` | Checks that apply to every plugin |
| `.claude-plugin/marketplace.json` | The list of plugins, with the same descriptions as in each `plugin.json` |

## Before you say a change is done

1. Run `make format`, then `make check`. Report a failure with its output; never skip, weaken or delete a check to get past it.
2. A change in behavior has a test in `dev/<plugin>/tests/` and a line under `## [Unreleased]` in the plugin's `CHANGELOG.md`.
3. A plugin's `README.md` still says what the plugin does.

## Ask the user first

- `make eval-*`, `make ablation-wolfpack` and `make compare-wolfpack` call Claude and cost money.
- `make release` and a push to `main` publish.
- `make install`, `make update` and `make uninstall` change the user's own Claude Code.
- `make clean` also deletes local eval results.

## Rules of one plugin

- **Wolfpack:** [dev/wolfpack/SPEC.md](dev/wolfpack/SPEC.md) is the design. Change it together with the behavior. After a change to a fixture, the CLI or the version, run `make scaffolds-wolfpack`; never edit a generated `fixture.sh` by hand. When `make bill-wolfpack` is over a limit, make the text shorter; do not raise the limit in `budgets.json`.
- **Gemini Use:** it works in the user's own signed-in Chrome. Do not automate the Google sign-in, solve CAPTCHAs, imitate a person to avoid bot detection, add `--no-sandbox`, or open the debugging port beyond localhost. It does not use the Gemini API. Tests use the simulated browser, never a real account.
