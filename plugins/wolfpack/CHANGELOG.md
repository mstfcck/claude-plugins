# Changelog

All notable changes to this plugin. The format follows [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html).

## [0.2.1] - 2026-12-26

### Fixed

- Wolfpack no longer leaves changed files in `.wolfpack/state/` after every session. What a session notes for itself now stays in `.wolfpack/state/logs/`, which git ignores, so switching branches is no longer blocked by it and branches collide less often. Existing projects need no action: the notes move over by themselves.
- When Claude tries to throw away a file in `.wolfpack/state/` (for example `git restore .wolfpack/state/ledger.json`), Wolfpack no longer asks you. It stops the command and tells Claude to commit the file. For your own files it still asks.

## [0.2.0] - 2026-12-25

### Added

- `/wolfpack:setup`: one command for every project. It sets Wolfpack up in a new or an existing project, and after an update it adds the files, sections and fields that the new version expects to `.wolfpack/`. It never changes or removes what is there, and it lists what you must decide.
- After an update, Wolfpack says at the start of a session whether the project needs `/wolfpack:setup`.

### Changed

- Fewer repeated reviews: after a clear security, privacy, accessibility or performance review, later edits to tests and project docs no longer make the review run again. A change to a privacy notice, terms or a licence still counts, and so does any file in the discipline's path triggers.
- The builder now gets the short checklist of a discipline at `full` too, not only at `light`, so that a review finds fewer basic problems.

### Fixed

- An older Wolfpack no longer lowers the format number of a project that a newer one wrote. Its commands refuse to write there and ask you to update the plugin.
- The feedback report names the slice where a check sent the work back too often, instead of `?`.
- A file that is renamed out of a path trigger now makes the review run again.

## [0.1.2] - 2026-12-25

### Added

- A logo.

## [0.1.1] - 2026-12-24

### Added

- The README says how to update the plugin and where to read what changed.

## [0.1.0] - 2026-12-23

First release.

### Added

- The `wolfpack` skill with its discipline packs, five shortcut skills, four agents, the hooks and the `wolfpack.py` command.
