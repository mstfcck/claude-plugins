# Simplified Technical English

<img src="logo.png" width="96" alt="">

Rewrites, writes and audits English technical documentation (procedures, manuals, SOPs) with the rules of Simplified Technical English (ASD-STE100).

## Install

```bash
claude plugin install simplified-technical-english --marketplace mstfcck/claude-plugins
```

The checker needs Python 3.11 or newer, and no other packages.

## Updates

```bash
claude plugin marketplace update mstfcck
claude plugin update simplified-technical-english@mstfcck
```

Then restart Claude Code. To get updates without these commands, run `/plugin`, open Marketplaces, choose `mstfcck` and turn on auto-update.

Claude Code does not show what changed. Read it in the [changelog](CHANGELOG.md) or in the [releases](https://github.com/mstfcck/claude-plugins/releases).

## Use

Ask in your own words, for example "rewrite this SOP in Simplified Technical English", or start the skill directly:

```text
/simplified-technical-english:simplified-technical-english Rewrite docs/maintenance.md
```

To audit many files without changing them, ask for the `ste-auditor` agent:

```text
@agent-simplified-technical-english:ste-auditor Audit the Markdown manuals in docs/
```

## What it checks

- Sentence length: 20 words in procedures, 25 in descriptions
- Paragraphs of 6 sentences or fewer, and noun clusters of 3 words or fewer
- Active voice, and the imperative in procedures
- `WARNING` and `CAUTION` before the step they apply to
- A list of common unapproved words, with replacements

A Python script (`ste_verifier.py`) checks these rules, so the result does not depend only on the model.

## Limits

The full ASD-STE100 dictionary is licensed and not included, so the output is aligned with the standard, not certified. For formal compliance, check it against your licensed copy. This plugin is not affiliated with ASD or its maintenance group.

## Develop

From the root of the [repository](https://github.com/mstfcck/claude-plugins):

```bash
make check-simplified-technical-english
```

`make eval-simplified-technical-english` runs the evals. They call Claude and cost money. The rules for changes, versions and releases are in [CONTRIBUTING.md](https://github.com/mstfcck/claude-plugins/blob/main/CONTRIBUTING.md).

## License

MIT. See [LICENSE](LICENSE).
