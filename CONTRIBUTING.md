# Contributing

Needs Python 3.11 or newer, git, `make` and Claude Code. The scripts use only Python's standard library.

The dev container in `.devcontainer/` has all of it, with the oldest and the newest Python that we support: `make check` uses the newest, `make check PY=python3.11` the oldest.

## Commands

`make` lists them. `make <verb>` works on every plugin, and `make <verb>-<plugin>` on one:

```bash
make check
make test-wolfpack
make package-gemini-use
```

A new folder in `plugins/` gets every command without a change to the `Makefile`. Put its tests in `dev/<plugin>/tests/`, and commands that only it needs in `dev/<plugin>/plugin.mk`.

## Issues

Choose a form in [New issue](https://github.com/mstfcck/claude-plugins/issues/new/choose). Claude Code often makes the change from the issue alone, so facts and exact words help more than a guess about the cause. The forms are in `.github/ISSUE_TEMPLATE/`; the label of each field becomes a heading in the issue, and CLAUDE.md uses some of these headings by name.

## Pull requests

Every change to `main` goes through a pull request. A rule on GitHub refuses a direct push, for the owner too.

1. Work on a branch, or in a fork if you cannot push to this repository, and keep one subject in one pull request.
2. Run `make format` and `make check`. CI runs the same checks on the oldest and the newest Python that we support, and a pull request is merged only when they pass.
3. Fill in the pull request template, `.github/PULL_REQUEST_TEMPLATE.md`. Say openly what you did not check.
4. Start the commit title with its kind: `feat:`, `fix:`, `refactor:`, `docs:`, `test:` or `chore:`.

A change in behavior needs a test.

The rule on `main` names the two CI checks, for example `checks (3.11)`. When you change the Python versions in `.github/workflows/ci.yml`, the owner must change the names in the rule too (Settings → Rules). Otherwise each pull request waits for a check that never runs.

[CLAUDE.md](CLAUDE.md) gives the same rules to Claude Code, which reads it by itself in this folder.

## A new plugin

1. Make `plugins/<plugin>/.claude-plugin/plugin.json` with `name`, `version` (`0.1.0`), `description`, `author`, `homepage`, `repository`, `license` and `icon`. The easiest way is to copy the one of `startup-playbook`.
2. Add the skills, commands, agents or hooks next to `.claude-plugin/`, not in it. Refer to files of the plugin with `${CLAUDE_PLUGIN_ROOT}`, never with a path on your computer.
3. Add `README.md`, `CHANGELOG.md` and `LICENSE`, as described in "File format", and a 512 by 512 pixel `logo.png`. Keep its source in `dev/<plugin>/logo.svg`.
4. Add the plugin to `.claude-plugin/marketplace.json`, with the same description as in `plugin.json`, to the table in the root `README.md`, and to the "Plugin" list of the forms in `.github/ISSUE_TEMPLATE/`.
5. If it has code, put tests in `dev/<plugin>/tests/`.
6. Run `make format` and `make check`.

## Versions

The version in `plugin.json` decides whether users get an update: Claude Code keeps its copy until that string changes. So every change in `plugins/<plugin>/` that reaches `main` needs a new version of that plugin, and `make check` fails without one. Nothing else has a version: a change to the rest of the repository needs none, unless `make format` or `make scaffolds-wolfpack` then changes files of a plugin. Versions follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html):

| Step | When | Before 1.0.0 |
|---|---|---|
| `major` | Something users rely on is removed, renamed or works differently | Use `minor` |
| `minor` | A new command, skill, tool or option | Use `minor` |
| `patch` | A fix, better wording, documentation | Use `patch` |

What users rely on: the names of commands, skills, agents and MCP tools, their arguments, the settings, and the files a plugin writes.

1. Describe the change in the plugin's `CHANGELOG.md`, under `## [Unreleased]`.
2. Run the bump. It changes the number in every file that has it, and dates the changelog entry:

   ```bash
   make bump-wolfpack V=patch
   ```

3. After a Wolfpack bump, also run `make scaffolds-wolfpack`.

## Releases

The merge of a pull request into `main` runs the checks again. When they pass, CI makes a GitHub release for each version that has none, with the tag `<plugin>--v<version>`, the changelog entry and the zip file. `make versions` shows what is not released yet. `make release` does the same from your computer.

Claude Code does not show users what changed in an update, so the changelog is the only place that tells them: write it for them. Each plugin's `README.md` links to it.

Users of the marketplace do not need the releases; they get the files on `main`. A release adds a zip for people without the marketplace, a fixed point to go back to, and the tag that Claude Code needs when another plugin depends on a range of versions.

## File format

`make format` fixes the layout of every `.md` and `LICENSE` file, and `make lint` checks it. The one exception is `plugins/wolfpack/templates/`, which Wolfpack's code reads line by line.

- UTF-8, LF line ends, one line end at the end of the file, no spaces at the end of a line
- One blank line around headings, lists, tables and code blocks, and never two
- `-` for bullets, `|---|` under a table heading, and a language on each code block

Everything is in English. The exceptions are data: the labels that Gemini shows in another language, and test input that checks such letters. `make check` finds letters from other alphabets; the files that may have them are listed in `tests/test_marketplace.py`.

Files that people read have a fixed structure:

- `README.md` of a plugin: the name, the logo, what it does, `Install`, `Updates` with a link to the changelog, the plugin's own sections, `Develop`, `License`.
- `CHANGELOG.md`: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), with `Added`, `Changed`, `Deprecated`, `Removed`, `Fixed` and `Security`.
- `LICENSE` of a plugin: the text of the root `LICENSE`, then the plugin's third-party content, if any.
