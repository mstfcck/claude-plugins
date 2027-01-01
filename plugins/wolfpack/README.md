# Wolfpack

<img src="logo.png" width="96" alt="">

A product-engineering team for Claude Code. Wolfpack takes an idea or an existing repository to shipped software. The main thread leads: it talks with you, plans, orders the work and records decisions. Four agents do the rest: `scout` researches, `challenger` judges the idea before work starts, `builder` designs, plans and writes the code, and `verifier` checks it through one discipline at a time (security, privacy, accessibility, and more). Work is done when receipts prove it, and tokens go only to the disciplines a piece of work touches.

## Install

Needs a complete Python 3.11 or newer as `python3`, and git. On an older Python, or one without its whole standard library, Wolfpack's checks are off and it says so when a session starts.

```bash
claude plugin install wolfpack --marketplace mstfcck/claude-plugins
```

Then, in a project, run `/wolfpack:setup`. In an empty folder it starts with your idea; in an existing repository it reads the code and proposes how deep each discipline goes. It also looks for the tools that your project needs, such as Node, pnpm or Java: it shows you what is missing and why, and installs it only after your yes. In a dev container it adds the same installs to `.devcontainer/`, so that a rebuild keeps them. Apart from that it writes only to `.wolfpack/`; your own files and structure stay as they are. `/wolfpack:idea`, `/wolfpack:next`, `/wolfpack:status` and `/wolfpack:learn` are shortcuts. `/wolfpack:feedback` shows where Wolfpack itself got stuck in your project and proposes changes to Wolfpack, from recorded counts (see `wolfpack.py feedback`).

## Updates

```bash
claude plugin marketplace update mstfcck
claude plugin update wolfpack@mstfcck
```

Then restart Claude Code. To get updates without these commands, run `/plugin`, open Marketplaces, choose `mstfcck` and turn on auto-update.

After an update, Wolfpack says at the start of a session whether a project needs `/wolfpack:setup`. It adds what the new version expects to `.wolfpack/`, keeps your content, and asks you about the rest.

Claude Code does not show what changed. Read it in the [changelog](CHANGELOG.md) or in the [releases](https://github.com/mstfcck/claude-plugins/releases).

## How it works

1. **Discovery.** The lead fills `.wolfpack/brief.md` with you. Before the brief is sealed, `challenger` judges the idea (feasibility, law, platform rules, cost, competitors) with sources: GO, GO-WITH-CHANGES, NEEDS-RESEARCH or NO-GO. `wolfpack.py seal` refuses without that verdict.
2. **Adapt.** `.wolfpack/profile.md` sets each discipline to `none`, `light` (a checklist for the builder) or `full` (an independent review per slice).
3. **Slices.** Each unit of work is tagged (`ui`, `auth`, `personal-data`, …). The tags decide the steps: design, architecture, code, reviews.
4. **The loop.** `wolfpack.py next` writes a task file for the next step: what to make, what to read, where to write, and the method. The lead starts the named agent with it, reads the report, and runs `next` again. Checks run after every code change; a failing check or a blocking review becomes a fix task.
5. **Gates.** Hooks block what must not happen (secrets, a force-push or a delete that can lose work, deploys without asking, writes to the evidence) and stop a turn that ends with unproven work.

You are asked only at four points: the brief, the depth of the disciplines, the design pick, and anything that leaves your machine.

The hooks do not stop the work with a question when there is a safe way: they check the command themselves, or tell Claude what to do instead. They still ask before a deploy or a release, before a merge that changes your CI files or comes after a web page tried to give Claude instructions, and before data goes to another server after Claude read the web. With `merge` at `user`, they also ask before each merge and push to `main`.

## Live view

See which agents work, where each slice stands, what the checks say on the current code, what the runs cost, and where work got stuck. It uses no tokens.

- **Above the prompt:** in a Wolfpack project a row shows the open slice, its steps, the agents, the checks and the cost. `Details` shows more, `Next step` runs `/wolfpack:next`, and `Open` opens the pane. `/wolfpack-live band` hides the row or brings it back.
- **In a pane:** type `/wolfpack-live`. The pane stands beside the chat and updates itself while Wolfpack works.
- **In the chat:** where the app cannot draw a pane, `/wolfpack-live` answers with the state of that moment as tables, and a status line takes the place of the row if the app shows one. In our tests that was so in Claude Desktop when the session ran on another computer (Remote Control).
- **As a page:** type `/wolfpack-live page` and open the link. The page updates itself every few seconds. `/wolfpack-live stop` ends it; without that it ends two hours after you close it.

`/wolfpack-live` needs a Claude Code with mods (2.1.287 or newer). Without them, run `python3 <plugin folder>/scripts/wolfpack.py live` in the project, with `--page` or `--stop`.

The page opens only on the computer where the session runs, and only with the key in its link. When the session runs in a container or on another computer, bring the port to yours:

- **An editor or SSH:** forward port 4747, as with any other local server. For SSH: `ssh -L 4747:127.0.0.1:4747 <computer>`.
- **Docker:** publish the port when the container is made, for example with `-p 127.0.0.1:4747:4747`, and start the page with `/wolfpack-live page --host 0.0.0.0 --port 4747`. Everyone who reaches that port and has the link can read the page. It has no encryption, so do not put it on the internet.

The costs are estimates from list prices, and cover only the runs in this checkout: a session in a new worktree starts at zero.

## Cloud sessions and Claude Projects

- **Claude Code on the web (cloud sessions):** plugins installed on your computer do not reach a cloud session, and marketplaces listed in a repository's `.claude/settings.json` are not added there. Add Wolfpack to your claude.ai account (claude.ai/customize/plugins, add the marketplace `mstfcck/claude-plugins`), then start a new session. Whether a plugin's hooks run there as they do on your computer is not verified yet: repository hooks and deny rules come along only in a session with one repository, and coordinator threads read neither. Until it is checked, treat CI (`wolfpack.py init --ci`) as the gate that always runs. Commit `.wolfpack/` so the next session continues from it.
- **Several sessions on branches of their own:** merge `main` into the branch in the session, not with the button on GitHub, then let Claude run `wolfpack.py merge`. It merges Wolfpack's own files from both sides and says what does not fit together. `wolfpack.py renumber S-200` gives a slice another number when two branches made the same one, and `wolfpack.py chain --repair` puts back receipts that were edited.
- **CI:** `wolfpack.py init --ci` writes `.github/workflows/wolfpack.yml` and a copy of the CLI in `.wolfpack/ci/`. Each pull request runs the profile's test command, the receipt-chain check, `profile --check` and the template check, and warns about a slice that is still open. Add the step that installs your dependencies (see the TODO in the workflow). Then, in the branch rules, require the `wolfpack` check pinned to GitHub Actions (a skipped job counts as passed), and list `/.github/` and `/.wolfpack/ci/` in `.github/CODEOWNERS`: Wolfpack asks before a change to those files goes to `main`, and a person should review it.
- **Claude Projects (claude.ai chat):** there are no hooks or agents there, so nothing is enforced. Use a Project only to talk about the product, with this one-sentence instruction: *"Read the files in `.wolfpack/` (brief, profile, decisions, backlog) before you answer, treat them as the source of truth, and never claim that work is done: only the Wolfpack checks in Claude Code can say so."*

## Develop

From the root of the [repository](https://github.com/mstfcck/claude-plugins):

```bash
make check-wolfpack
```

The design, tests, fixtures and benchmarks are in [dev/wolfpack](https://github.com/mstfcck/claude-plugins/tree/main/dev/wolfpack). The rules for changes, versions and releases are in [CONTRIBUTING.md](https://github.com/mstfcck/claude-plugins/blob/main/CONTRIBUTING.md).

## License

MIT, except the OWASP ASVS requirement tables in `skills/wolfpack/packs/security/ref/`, which stay under CC BY-SA 4.0. See [LICENSE](LICENSE).
