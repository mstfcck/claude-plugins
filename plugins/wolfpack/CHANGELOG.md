# Changelog

All notable changes to this plugin. The format follows [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html).

## [0.8.0] - 2027-01-01

### Added

- A row above the prompt shows what Wolfpack does now: the open slice and its steps, the agents at work, the checks, the cost, and a question that waits for you. It has buttons for the details, the next step and the pane. `/wolfpack-live band` hides it or brings it back.
- `/wolfpack-live` opens a pane beside the chat that updates itself. Where the app cannot draw a pane, as in Claude Desktop over Remote Control when we tested it, it answers in the chat as before, and the summary goes to the status line.

None of this uses tokens.

## [0.7.1] - 2027-01-01

### Changed

- `/wolfpack-live` answers with headings and tables instead of plain lines, and ends with the commands that go on from there.

### Fixed

- Claude Code no longer asks before Claude reads Wolfpack's own instructions, such as a playbook. Your project's files and everything else follow your permission settings as before.
- In a session with its own worktree, `/wolfpack-live` shows the name of the project, not of the worktree folder.
- The cost in the live view is named for what it is: the runs in this checkout, not all runs on the computer.

## [0.7.0] - 2027-01-01

### Added

- `/wolfpack:setup` looks for the tools that your project needs and that are not on this computer. It reads them from your project's files (for example `package.json`, `.nvmrc`, `pyproject.toml`, `go.mod`, `build.gradle`) and from the commands in the profile, shows you one list with the reason and the install command for each, and installs them after your yes. In a dev container it also adds them to `.devcontainer/`, so that a rebuild keeps them.
- When Wolfpack cannot start because of the Python on this computer, `/wolfpack:setup` offers to install a complete one.
- `wolfpack.py tools` shows the same list and installs nothing.

## [0.6.1] - 2027-01-01

### Fixed

- Wolfpack works on small Python installations that leave out the `statistics` module. Before, `/wolfpack-live` and every other command stopped there with a long error text, and Wolfpack's checks were off without a warning.
- When another part of Python is missing, Wolfpack now says which one and what to install. It warns when a session starts, and in a Wolfpack project it asks you before each Bash command, as it already did on a Python that is too old.

## [0.6.0] - 2027-01-01

### Added

- `/wolfpack-live` shows in the chat what Wolfpack does now: the agents at work, the steps and checks of each open slice, a question that waits for you, the cost by role, and where work got stuck. It uses no tokens and also works from the Claude app over Remote Control.
- `/wolfpack-live page` opens the same as a page in your browser that updates itself. It is open only on the computer where the session runs, and only with its link; the README says how to reach it in a container.

## [0.5.2] - 2026-12-31

### Fixed

- The feedback report counts the higher price of Haiku 5.5 for prompts over 100,000 tokens (5 times as much). Before, long research runs looked too cheap. Runs that were recorded before this version keep their old, lower figure.

## [0.5.1] - 2026-12-31

### Fixed

- The feedback report knows the prices of Opus 5.6, Sonnet 5.6 and the Fable models. Before, it counted a run on Opus 5.6, which architecture steps use, at half its price. A version that Wolfpack does not know yet now costs as the newest one of its family, not as Sonnet.

## [0.5.0] - 2026-12-31

Most of this makes sessions that work at the same time, each on a branch of its own, easier to merge. Run `/wolfpack:setup` once in each project: it adds a `.wolfpack/.gitattributes` file. Branches that you merge need that file too.

### Added

- `wp merge` finishes a merge of two branches. It merges Wolfpack's own files (the ledger, the events, the receipts, the decision and backlog lists) from both sides, adds up the counters, and says what does not fit together: a number that two branches made, or a slice whose file says "active" while nothing runs it. The new `.wolfpack/.gitattributes` avoids most of these conflicts in the first place.
- `wp renumber S-200` gives a slice, a decision or a backlog item of your branch another number, with its files, tasks, reviews and receipts. It refuses a number that is already in `main`.
- `wp chain --repair` puts edited or deleted receipts back from the git history. While the receipt chain is broken and can be repaired, Wolfpack stops a `git push` and tells Claude to repair it first.
- `wp next --fix "<what>"` fixes a small review finding (P1) in the same slice before it is closed. It no longer needs a new slice.

### Changed

- In a project whose sessions use number ranges (`wp ids`), a new session on a branch now takes a free range by itself. New numbers also skip those on other branches that git knows. `wp ids off` turns the range off.
- A fix for a blocking review now looks for the same problem in the whole slice, not only in the line that the review names. The builder says for each checklist item where it is met, and collects its questions so that you answer them once.
- When you ask for the feedback report in your own words, a separate agent judges it, not the one that did the work.

### Fixed

- A commit in the middle of a slice no longer makes a finished review run again. Wolfpack counted its own records as a change of your product.
- The feedback report shows up to 30 notes, not 10, and says so when it leaves out older ones.
- A long output in one line, such as the JSON of an MCP tool, now shows its start and its end and says how much is missing. The full text in the log has a line for each value.
- A command whose output is cut off, such as `wp slice done | head`, finishes its work and no longer reports an error.
- A closed backlog item or a superseded decision that a merge brings back no longer counts as open.
- Between a merge conflict and its solution, Wolfpack no longer overwrites its own half-merged ledger.

## [0.4.1] - 2026-12-27

### Fixed

- When Wolfpack needs your yes, you can now see what for. A phone shows only the start of a long command, so the part that needs your yes could be out of view. Wolfpack now has Claude run that part as its own short command, and asks you about that.

## [0.4.0] - 2026-12-27

### Changed

- Wolfpack stops your work with a question much less often. Where a safe way exists, it now tells Claude to take it, and nobody has to answer:
  - **Force-push:** passes when the branch's work is already in `main`, for example when a session uses a branch again after its pull request was merged. Any other force-push is stopped, and Claude takes a new branch or merges.
  - **Throwing away changes** (`git reset --hard`, `git restore` and the like): passes when there is nothing to lose. Otherwise Claude must stash the work first.
  - **Deleting a folder outside the project:** stopped. Claude leaves the folder and names it in its report. Temp folders are still fine.
  - **Printing a `.env` file** and **running a script straight from the internet:** stopped, with a safe way to do the same. `source .env` now passes. The rule about scripts from the internet also holds outside Wolfpack projects, as before.
- A change to the files that decide what CI checks no longer asks at each edit. Wolfpack asks once, when the change goes to `main`.
- With `merge` at `auto`, reading a web page no longer makes each merge a question. Wolfpack asks only when a page contained text that tries to give Claude instructions. It finds such text by known phrases, so it can miss some. Set `merge` to `user` if you want to approve each merge.
- Sending data to your own computer (`localhost`) no longer asks.

## [0.3.0] - 2026-12-26

### Added

- `wp ids 200` gives a session its own number range. Sessions that work at the same time on branches of their own no longer make the same slice, decision or backlog number.
- `/wolfpack:setup` can take over a project from a private Wolfpack version before 0.1.0 (numbered up to 0.8.5). It asks you first and keeps the content. Before, Wolfpack asked for an update that did not exist.
- `wp backlog close` takes several items at once.

### Changed

- Wolfpack no longer asks you when a command deletes a folder whose name is in a variable, such as `rm -rf $S/build`. It stops the command and tells Claude to write the full path. A delete outside the project or a temp folder still needs your yes.
- You can ask for the setup, the status, the next step, the lessons or the feedback report in your own words. Claude now knows that it may run them without the slash command.

### Fixed

- The guards now also work when a session starts in the folder above the project, as cloud sessions with two repositories do. With several Wolfpack projects in that folder, Wolfpack says at the start what it can and cannot guard.
- Your notes and the proposals in the feedback report are no longer lost in a new clone or a cloud session. Notes that only the report still has are kept too.
- The receipt chain stays intact when you merge two branches that both added receipts. If your pull requests run Wolfpack's check, run `wolfpack.py init --ci` once to refresh its copy there.
- `lint --all` no longer reports the old reports that Wolfpack itself moved to the archive. `/wolfpack:setup` corrects the ones that a project already has.
- The descriptions of the agents and of the main skill are valid YAML now, so that other tools can read them.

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
