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

## When the user asks for a change

The user may not know the commands or the rules here, and does not need to. They say what they want; you do every step below yourself, in this order:

1. **Understand.** Read the plugin's `README.md` and its tests. Ask only when a different answer gives a different result, and ask in plain words.
2. **Branch.** Start one from the latest `main`. GitHub refuses a direct push to `main`, so each change gets there through a pull request.
3. **Change** the plugin, and add or change a test in `dev/<plugin>/tests/` for new behavior. Keep the plugin's `README.md` true.
4. **Describe it** in the plugin's `CHANGELOG.md`, under `## [Unreleased]`, in words that a user of the plugin understands. This text becomes the release notes.
5. **Bump the version** if a file in `plugins/<plugin>/` changed. Choose `patch` or `minor` yourself with the table in CONTRIBUTING.md, and tell the user which and why in one sentence. Before a `major` step, ask. If `make versions` says that the current version is not released, do not bump again: add your line to that version's entry.
6. **Check.** Run `make format`, then `make check`. Fix what fails and run it again. Never skip, weaken or delete a check to get past it, and never call a change done while a check fails.
7. **Report** in the user's language, without jargon: what is different now, what you could not check, and what they must decide. Then ask whether to commit and open a pull request. If the change has a new version, say that merging the pull request publishes it.

Changes outside `plugins/` need no version. For a new plugin, follow "A new plugin" in CONTRIBUTING.md.

To try a change before it is published, run `claude --plugin-dir plugins/<plugin>` in a terminal: it loads the plugin from this folder for one session.

## Ask the user first

- `make eval-*`, `make ablation-wolfpack` and `make compare-wolfpack` call Claude and cost money.
- `make release` and the merge of a pull request publish. Merge only when the user asks for it and the checks are green.
- `make install`, `make update` and `make uninstall` change the user's own Claude Code.
- Any commit, unless they already asked for it.
- `make clean` also deletes local eval results.

## If a command is blocked

Claude Code's sandbox can stop writes to `plugins/` (when a plugin is installed from this folder) and the Gemini Use tests, which open a local port. "Operation not permitted" then comes from the sandbox, not from the code: ask to run that command outside it, and do not change the code or the test for it.

## Rules of one plugin

- **Wolfpack:** [dev/wolfpack/SPEC.md](dev/wolfpack/SPEC.md) is the design. Change it together with the behavior. After a change to a fixture, the CLI or the version, run `make scaffolds-wolfpack`; never edit a generated `fixture.sh` by hand. When `make bill-wolfpack` is over a limit, make the text shorter; do not raise the limit in `budgets.json`.
- **Gemini Use:** it works in the user's own signed-in Chrome. Do not automate the Google sign-in, solve CAPTCHAs, imitate a person to avoid bot detection, add `--no-sandbox`, or open the debugging port beyond localhost. It does not use the Gemini API. Tests use the simulated browser, never a real account.
