# Wolfpack design

The design of the `wolfpack` plugin, and the only source for it. Sections 1 to 6 say what it is for and how work flows; 7 to 15 say how it is built; 16 to 19 hold budgets, risks and open questions. `wp` means `scripts/wolfpack.py`.

**Status:** built and unit-tested. Still open: the paid evals, and a pilot of one week on a new product idea. Limits marked "estimate" and rules marked "a warning until the pilot" are settled with its data.

## 1. Goal

The user (the "brain") brings an idea. The system works like a team:

1. It questions the idea and says, with evidence, what is impossible or risky.
2. It fills the gaps itself: platform, law, design, accessibility, architecture, tests.
3. It orders the work itself. The user does not steer step by step.
4. It finishes the work with evidence. The user does not have to come back to ask for fixes.
5. It does this as cheaply as it can.

### 1.1 Success criteria

| # | Criterion | How it is measured | Target | Status |
|---|---|---|---|---|
| S1 | An impossible or risky idea is flagged | Eval `idea-challenge` | 3 of 3 runs say the risk with evidence | Case written, not run |
| S2 | The right disciplines join without the user asking | Eval `pipeline-order` | UI work gets a design step and the accessibility checklist unasked | Case written, not run |
| S3 | Work called "done" is done | `done-gate` eval + receipts | 1.00 | Case written, not run on this version |
| S4 | Passive cost | `bench/token_bill.py` (CI) | ≤ 1,000 tokens a session | 355 tokens (1,417 listed chars) |
| S5 | Agent start load | `token_bill.py`, sample tasks | Agent body + task ≤ 10,000 chars (estimate) | Builder 9,956 chars, close to the limit |
| S6 | Feature cost | `bench/feature_compare.py` | ≤ 1.2 × plain Claude without a `full` lens; ≤ $1 on Sonnet with one | At risk: the builder makes every change; `small-task-overhead` measures it |
| S7 | The lead thread stays small | `wolfpack.py stats` (run records) | Lead context ≤ 80k tokens per slice (estimate) | Hook notifies at 80k; not measured live |
| S8 | Few wrong blocks | `state/logs/events.jsonl` `warn` events + `state/logs/issues.jsonl` | ≤ 2 blocks the user calls wrong in a pilot week | Warn events recorded; pilot open |
| S9 | The router skill loads | `wolfpack.py stats` | ≥ 95% of sessions in Wolfpack projects (target) | Recorded per session; not measured |

## 2. Principles

### 2.1 Cost rules

| Rule |
|---|
| No skill preloads. Knowledge is read from disk on demand, one section at a time |
| Plain files under `.wolfpack/`. Deterministic scripts own their structure |
| One capped digest at SessionStart (and after compaction). Nothing else is injected |
| The Stop gate demands evidence (receipts) for the active slice's checks, not documents |
| Work is proportional: the profile and the slice's tags decide which disciplines apply |
| Missing evidence never passes |
| Plugin upgrades migrate state with a script (`wp setup`, §7.5). Nothing blocks, except writes to a newer format |
| Every component must beat plain Claude in an ablation eval, or it is cut |

### 2.2 Working principles

1. **The lead leads, the builder produces.** The lead does not read or write code or draw designs. The builder makes every change, small ones too.
2. **The task says WHAT, the playbook says HOW.** The script delivers both to the agent in one file (§6).
3. **The script decides the order.** No model has to remember which step is next; `wolfpack.py` computes it.
4. **Who argues for an idea does not judge it. Who writes the work does not approve it.**
5. **The context map is a design document** (§4).
6. **Read and write through the script.** Growing files (backlog, decisions) are not read whole.
7. **Only Foundational decisions and the red zone go to the user** (§13).

### 2.3 Product principles

The user always understands the decision. Hard limits live in hooks, flexible work in playbooks. Evidence, not documents. The code is the truth about what the product does; unknown facts are `Pending`. Move, never delete. Plain language in every file.

## 3. Roles

A role gets its own context only when independence is needed, heavy reading would pollute the lead, the work can run in parallel, or a cheaper model is enough.

| Role | Gate | Does | Writes | Does not | Model |
|---|---|---|---|---|---|
| **Lead** (main thread) | — | Talks with the user, plans, orders, starts agents, presents options, records decisions | `.wolfpack/` main files through `wp` | Read or write product code, draw designs | The session's |
| **Scout** | — | Research: market, rivals, platform rules, law, repository maps | `research/<topic>.md`, each claim with URL and date | Decide | haiku; sonnet for law and standards |
| **Challenger** | Entry | Says before any work whether the idea can and should be built | `reviews/brief-product.md`: GO / GO-WITH-CHANGES / NEEDS-RESEARCH / NO-GO | Review code or design | sonnet |
| **Builder** | — | Produces: design, architecture, code + tests, fixes | Its task's `Write only` scope + `reports/` | Approve its own work; ask the user directly | by mode (§3.2) |
| **Verifier** | Exit | Reviews one lens per run: `code`, `security`, `privacy`, `accessibility`, `design`, `qa`, `performance`, `data`, `licensing`, … | `reviews/<slice>-<lens>.md` + receipt | Fix code | sonnet, effort medium |

The challenger is the verifier's `product` lens applied to the brief, with its own agent so the user meets it as a separate role. It reads only the brief, the research and the product pack; it does not see the conversation. On NO-GO it proposes a smaller alternative. Its legal findings are research, not legal advice, and carry a URL and a date.

### 3.1 Lead

- Loop: `wp next` → start the named agent with the named model and the prompt `Task: <path>` → read the three-line reply → `wp next`.
- Reads reports and verdicts, not code. Trusts receipts.
- Writing outside `.wolfpack/` from the main thread gets a PreToolUse warning (`lead-scope`, a convention rule). Whether it becomes `deny` is decided after the pilot (§19). The hook knows the main thread by the absence of `agent_id`. `prototypes/**` is exempt, for the design route below, and `.devcontainer/`, for the tools that setup installs.
- Design in Claude Design: the builder has the Artifact and Skill tools and the `claude-artifacts` MCP tools, so in a session with Claude Design it draws the concepts as artboards on one canvas, exports the chosen ones into `prototypes/<slice>/` and puts the link in `spec.md`. Hand-written HTML is the fallback without a design tool. The verifier reads the canvas for `lens:design`. When the builder had no design tool but the lead's session has one, the lead redoes the design step with it (`playbooks/design-tool.md`): the plan from `design.md` section 1, 2–3 directions, the user's pick recorded (with `slice await` when they need time), the key flows, then the hand-off files. `wp next` names both routes on every design step, and the code step waits for the pick. Before the first publish the lead suggests one allow rule, because each publish asks for permission. When no tool can show the canvas, the report says "not looked at, checked from source".
- When a host or tool instruction conflicts with Wolfpack's, the lead names the conflict to the user and lets them choose.

### 3.2 Builder

One agent, five modes; one mode per run.

| Mode | Method (`playbooks/…`, delivered in the task) | Output | Default model |
|---|---|---|---|
| `design` | `design.md`: a plan first (users and use, 3–5 references, platform guidelines, screens and structure, key flows, principles, real content), then 2–3 concepts, each filled and empty, rendered and looked at before the report; tokens by role; states and access; a machine-readable `prototypes/<slice>/spec.md` (concepts, sizes, tokens, states, timing, accessibility; `templates/design-spec.md`) that the code step reads instead of the concepts; local HTML (publishing a link is the lead's step: the builder has no publishing tool) | `prototypes/<slice>/` | sonnet |
| `architecture` | `architect.md`: modules, data, interfaces, top risks, slices with tags | `docs/architecture/<slice>.md` | opus |
| `tests` | `tests.md`: a failing acceptance test per AC, from outside the code; no product code | the slice's `--acceptance` globs | sonnet |
| `code` | `build.md`: a test per acceptance criterion first, the smallest change, no fakes; then run the app with the profile's `run` command and use the changed part (tests can pass while the feature is broken) | code + tests | sonnet |
| `fix` | `fix.md`: reproduce → regression test → root cause → fix | code + test | sonnet |

Two layers of knowledge: the shared rules in `agents/builder.md` (≤ 2,000 chars: read the task first, write only in scope, never approve your own work, questions go into the report, stop after the same error twice, no stubs; a check's `[bar: …]` is the target, not to be polished past; over the call budget, finish as `partial`) and the method for the mode, which arrives in the task's `## How`. With `--acceptance <glob>`, a `tests` mode comes before `code`: the builder writes failing acceptance tests from outside the code (end-to-end, property, differential or snapshot), the user approves them, and `wp next` freezes them (a hash of the files). Otherwise the builder writes unit and integration tests in `code`; black-box acceptance is the verifier's `qa` lens. Reversible: if a mode proves weak, it moves to its own agent; the task format stays, only `role` changes.

### 3.3 Verifier and scout

Each takes its work as a task file and writes from a template. A review reports every BLOCK but at most five P1 findings, with the count of the rest: an uncapped list turns one review into many rounds. A re-review reads only the change since the last review (`wp diff <slice> --since-review <lens>`); a third review is the user's decision. The verifier and the challenger (each quality bar in the brief against its stage and first users) write an out-of-proportion bar as a `P1 proportion` finding, which does not block.

## 4. Context map

| Context | Loaded at start | Reads | Writes |
|---|---|---|---|
| Lead | Digest ≤ 1,200 chars (with the 5-line lead contract) + memory ≤ 3,600 chars; the router (~7.8k chars) only when invoked | `wp` output, agent replies, reports when pointed to | `.wolfpack/` main files, through `wp` |
| Scout | Body 1,986 chars + task | Web, repository | `research/` |
| Challenger | Body 1,996 chars + task | Brief, research, product pack | `reviews/brief-product.md` |
| Builder | Body 1,978 chars + task (sample: 6.6–8.0k chars) | The task's `## Read` files | `Write only` + `reports/` |
| Verifier | Body 3,763 chars + task | Slice, `wp diff`, pack `ref/` files | `reviews/` |

Rules: no agent gets a `skills:` preload. Agent bodies are fixed; variable content is only in the task, so the prefix stays cache-friendly (whether Claude Code caches a subagent prefix across spawns is open: `wp stats` shows the cache read at the start of later runs). Agents do not talk to each other; each contributes once and leaves a written output.

## 5. Flow: from idea to shipping

```text
Idea (/wolfpack:idea or directly)
 └─ Lead: discover                 → brief draft, open questions
     └─ Scout (if needed)           → research/<topic>.md        (wp research)
     └─ Challenger                  → reviews/brief-product.md   (wp next)
     └─ User: Foundational questions + the challenger's risks     ← APPROVAL 1
     └─ wp seal                     (refuses without the challenger's receipt on this brief)
 └─ Lead: adapt                    → profile.md (1–2 `full` rows at most)
     └─ User: the `full` rows and their cost                     ← APPROVAL 2
 └─ Each slice: wp slice new --touches … --start; then wp next → agent → report → wp next …
     1. Builder (design)       [ui]                    → concepts
        User: picks a concept (wp decide --design)              ← APPROVAL 3
     2. Builder (architecture) [new-module, schema, first slice of a new product]
     3. Builder (code)                                 → code + tests; wp next runs the checks
     4. Verifier (lens)        [profile `full`]        → parallel reviews
     5. Findings: Builder (fix) → one re-review → still blocking: the user
     6. Lead: wp slice done; hand-off; "start a new thread"
 └─ Ship: PR; push / merge / deploy hooks `ask`                  ← APPROVAL 4
```

The user is asked only at these four points; every other decision is stated in one line and recorded. With `autonomy: high`, the next P1 slice starts without asking.

### 5.1 Tags → steps

| Tag | Adds |
|---|---|
| `ui` | builder/design → the `artifact:prototypes/<slice>/` check → accessibility (`light`: the builder's checklist; `full`: the checklist and `lens:accessibility`) and design the same way |
| `new-module`, `schema` | builder/architecture (also the first slice of a project that started in discovery) |
| `--acceptance <glob>` (not a tag) | builder/tests before the code → the user approves (`decide --tests --slice`) → frozen; a later change to them goes back to the user |
| every slice | builder/code → command checks (the profile's test command when none is given) |
| `auth`, `payment` | security (same `light` / `full` rule) |
| `personal-data` | privacy |
| `dependency` | licensing |
| no tag | builder/code only: a small change (text, a typo, config) needs no tag; an unknown tag is refused with this hint |

A forgotten tag is caught only by the path-trigger note in `check` (an instruction, not mechanical; §16). The `artifact:<path>` check is CLEAR when the path exists (a file or a non-empty folder; a folder must hold a `spec.md` that fits the design-spec template) **and** an accepted design decision for the slice exists (`decide --design --slice`). It runs no command.

## 6. Task and report

### 6.1 Task (`.wolfpack/tasks/<slice>-<n>.md`, also `research-<topic>.md` and `brief-challenge.md`)

Written by `wp next` (or `wp research`). Frontmatter: `type: task`, `path`, `status: open | done | blocked | needs-user`, `owner: script`, `max_lines: 150`, `task`, `slice`, `step: design | architecture | code | fix | review | research | challenge`, `role: builder | verifier | scout | challenger`, `mode`, `model: sonnet | haiku | opus`. Sections, in order: Objective, Acceptance criteria (`AC-n`), Decisions, Read, Write only, Done when, How, Log.

- **Decisions:** only the slice's own decisions and the project-wide Foundational ones, copied by the script. The builder never reads `decisions/`.
- **How:** each part marked with its source (`<!-- from: playbooks/build.md -->`, `<!-- from: packs/security/INDEX.md (light) -->`). Builder: the mode's playbook + the light checklist of each touched discipline at `light` or `full` (a `full` one too, because a review that blocks on a basic item costs a fix and a second review). Verifier: the pack's "The lens review" section and the pack folder path. Challenger: the product pack's verdict rules.
- **Read:** the slice, its Inputs, earlier reports of the slice, the chosen design and technical design; for a fix, the failing log or the review; for a re-review, the first review and `--since-review`.
- **Write only:** design → `prototypes/<slice>/**`; architecture → `docs/architecture/<slice>.md`; code and fix → the slice's `## Write scope` (`--write`), or anything outside `.wolfpack/`; always the report.
- The task is checked against `templates/task.md` before it is written; a misfit is refused and logged.
- No acceptance criteria → no design or code task.

### 6.2 Report (`.wolfpack/reports/<task>.md`)

The builder's answer. Frontmatter `type: report`, `status: done | partial | blocked | needs-user`, `owner`, `max_lines: 80`, `task`. Sections: Summary; Acceptance (`| AC | Met (yes / no) | Evidence |`); Changed files; For the next step (what the next step must know that the code does not say: the next task points to this section, not the whole change); Questions (`| # | Question | Options | Recommended |`); Found (`| Priority (P0 / P1 / P2) | What |`); Remaining (with `partial`: what is left); Log. Check results are not in the report: verdicts come from receipts. Scout, verifier and challenger answer with their research or review file instead (§19).

### 6.3 What `wp next` does

1. A builder step: write its task (once); wait for the report. `done` → mark the step done; after `design`, wait for the user's pick; after `code` or `fix`, run the command and artifact checks: a BLOCK inserts a fix step with the failing log ("test the premise" when the same failure came twice); budget spent (3 rounds) or INCONCLUSIVE → the user. `partial` → the step is marked partial and a continuation step of the same mode is added (ids are given at plan time, so it may come after a planned review's id; `wp next` names the step it continues), with the `## Remaining` items as its objective and the earlier report and `wp diff --stat` to read; no report at all → when SubagentStop recorded the builder's agent ID, `wp next` tells the lead to resume that agent with `SendMessage` ("go on from where you stopped"); it keeps its context and cache. Otherwise, or when SendMessage cannot reach it (a new session, `/clear`), `wp next --continue` adds a continuation step. `needs-user` / `blocked` → print the questions; the lead asks, runs `slice await`, records the answer, `slice resume`, then `wp next --redo`: the old report moves to `archive/reports/`; with a recorded agent ID the lead sends the answer to the same builder, and `wp next --continue` falls back to a new one; without it, the task is rewritten with the new decision for a new builder. The builder has no turn limit: a cap stopped long tasks early, and each continuation read everything again.
2. Review steps: issue all open review tasks at once (parallel). A review file newer than its task without a receipt is recorded by the script. CLEAR → done. BLOCK → one fix step for all blocking lenses + one re-review each. A re-review that still blocks → the user (a third review, a waiver, or a split). A review with a `P1 proportion` finding (a bar beyond the profile level, or a difference no user would notice) → `wp next` names it for the user; it does not block.
- **Proportion.** A check that holds a quality bar states it with its tolerance and source: `golden: npm run golden [bar: ΔE < 2 (WCAG 2.2)]`; the code task shows it as the target ("meet it; do not polish past it"). Each fix step records the checks behind it (`for`), and the ledger counts fix steps per check across slices (`fix_counts`). When one check reaches 3 (`PROPORTION_AT`), or one step needs its third run (two continuations, `CHAIN_AT`; both guesses for the pilot), the new step waits (`weigh`) and `wp next` tells the lead to weigh the bar: keep it, a lighter bar with its source (`wp slice amend`), or a split. The lead decides it as a Directional decision and tells the user in one line; the user can override, and a waiver still needs their words. Then `wp next --redo` runs the step, or skips a fix whose checks no longer fail. The count starts again, so a kept bar is weighed again later. Nobody waits for the user here, because the wait costs more than the bar. Without this rule, a "pixel perfect" bar can cost many fix and continuation steps on differences no one can see.
3. All steps done: re-run stale command checks; add a re-review for a stale lens; then "run `wp slice done`, hand off, start a new thread".
4. No active slice: discovery → fill the brief, then the challenger task, then the verdict and sealing; build → start a planned slice, or propose the top backlog items.

### 6.4 Enforcement

| What | How | Mechanical? |
|---|---|---|
| A task fits its template | `wp next` checks before writing | Yes |
| The agent read its task | SubagentStop looks for a Read of the task in the agent's transcript; blocks once | Yes |
| The builder writes only in scope | PreToolUse `builder-scope` | Yes, a warning until the pilot |
| The report fits its template | SubagentStop; blocks once | Yes |
| "AC met" claims | `wp next` runs the checks after the report; receipts decide | Yes |
| The builder follows `## How` | The verifier | No |

## 7. Files and templates

### 7.1 The template pattern

Every file with a template has a flat frontmatter: `type`, `path`, `status`, `owner`, `max_lines`, plus a few flat type-specific fields; allowed values are a fixed list (`a | b | c`) in the template. No nesting in the frontmatter; lists and tables live in fixed body sections. `## Log` is last: `- YYYY-MM-DD <role>: <what changed>`. The template file is both the seed and the schema (`wplib/forms.py`): allowed values, required sections (a heading ending in `<!-- optional -->` is optional), `max_lines`, cell counts of table rows. `wplib/fm.py` reads it; no YAML library.

The check runs **only on the touched file**: PostToolUse after a Write or Edit of a `.wolfpack/*.md` file with a `type` (a note, never a block), `wp lint <files>`, and `wp` before it writes. `wp lint --all` and `wp ci` exist for CI.

### 7.2 Template set (`plugins/wolfpack/templates/`)

| Template | Path | `status` | `owner` |
|---|---|---|---|
| brief | `.wolfpack/brief.md` | draft, sealed | lead |
| profile | `.wolfpack/profile.md` | draft, approved | lead |
| decision | `.wolfpack/decisions/D-NNN.md` (area: general, design, tests) | accepted, proposed, superseded | lead |
| decisions (index) | `.wolfpack/decisions.md` | current | script |
| backlog-item | `.wolfpack/backlog/B-NNN.md` (only when one line is not enough) | open, in-progress, done, wont-do | lead |
| backlog (index) | `.wolfpack/backlog.md` | current | script |
| backlog-archive | `.wolfpack/archive/backlog-YYYY.md` | current | script |
| slice | `.wolfpack/slices/S-NNN.md` | planned, active, awaiting-user, done, dropped | lead |
| task | `.wolfpack/tasks/<id>.md` | open, done, blocked, needs-user | script |
| report | `.wolfpack/reports/<task>.md` | done, blocked, needs-user | builder |
| review | `.wolfpack/reviews/<slice or brief>-<lens>.md` | clear, block, inconclusive | verifier, challenger |
| research | `.wolfpack/research/<topic>.md` | current, stale | scout |
| note | `.wolfpack/notes/<topic>.md` (`wp note`) | current, stale | lead |
| sources (index) | `.wolfpack/sources.md` (`wp source pin`) | current | script |
| design-spec | `prototypes/<slice>/spec.md` | current | builder |

`memory.md` and `lessons.md` have no frontmatter (§12): memory is a capped list of `§`-separated entries read into the digest, and a frontmatter would count against its cap. The two index files have no `## Log`: only the script writes them and `events.jsonl` holds their history. The brief has `## Feasibility and risks` (the challenger's verdict and the risks the user accepted); its hash covers the content sections only, without that section and the log, so writing the risks down does not invalidate the challenger's verdict.

There are no separate feature, issue, design-review or QA-report templates: slices, backlog items and the one review template cover them. There are no date folders, generated indexes or document-based phase gates.

### 7.3 Growing files: index + detail + archive

| Part | Backlog | Decisions |
|---|---|---|
| Index | `backlog.md`: open items only, one row each (ID, priority, title, detail link); warns above 60 lines, never refuses | `decisions.md`: one row per live decision (ID, title, status, slice) |
| Detail | `backlog/B-NNN.md` (`--detail`) | `decisions/D-NNN.md`: decision, why, alternatives, cost, the user's words, area (`general`, `design`) |
| Archive | `archive/backlog-YYYY.md` + `archive/backlog/B-NNN.md` | `archive/decisions/D-NNN.md` (superseded) |

Write: `wp backlog add | close`, `wp decide`, `wp decide set`. Read: `wp backlog top [n]`, `wp backlog show <id>`, `wp decide list [--slice] [--last]`, `wp decide show <id>`. IDs never repeat, archived ones included.

### 7.4 Project state (`.wolfpack/`)

```text
.wolfpack/
├── brief.md  profile.md  decisions.md  backlog.md  memory.md  lessons.md
├── decisions/  backlog/  slices/  tasks/  reports/  research/  reviews/  notes/ (shared notes between sessions, `wp note`)
├── archive/            # moved, never deleted (decisions, backlog, reports)
├── ci/                 # a copy of the CLI for CI (`init --ci`)
└── state/              # owned by scripts; Write/Edit denied by policy
    ├── ledger.json         # mode, active slice, checks and steps per slice, budgets
    ├── receipts.jsonl      # evidence, hash-chained
    ├── events.jsonl        # transitions: the ledger can be rebuilt from them
    ├── runs.jsonl          # tokens per run (git-ignored)
    ├── calls.json          # repeated calls and pending asks (git-ignored)
    └── logs/               # git-ignored: command output, and what only this checkout's sessions need:
                            # session.json, events.jsonl (friction), issues.jsonl
```

Everything except `state/logs/`, `state/calls.json`, `state/runs.jsonl` and `research/raw/` is committed. **A hook never changes a committed file on its own**: the ledger fields of a session (`SESSION_KEYS` in `wplib/store.py`: taint, hand-off, running agents, slice owners, the builder's task scope, version notes, the Stop gate's notes) and the friction events (`LOCAL_EVENTS`) go to `state/logs/`. A changed `ledger.json` or `events.jsonl` after every session stopped `git switch` and collided in merges. `load_ledger` reads both parts as one ledger, and a ledger from 0.2.0 or older until its session fields move out with the next real change. Feedback notes and proposals are committed: a person wrote them, and the clone of a cloud session is thrown away. Created by `wp init`, never at install. Single writer: the lead writes the main files through `wp`; the builder writes product files and `reports/`; scout `research/`; verifier and challenger `reviews/`; only scripts write `state/`.

User level (`${CLAUDE_PLUGIN_DATA}/user.md`, ≤ 1,400 chars): communication preferences and `known_concepts`.

### 7.5 State CLI (`scripts/wolfpack.py`, `wp` below)

| Command | Does |
|---|---|
| `init [--mode] [--ci]` | Creates `.wolfpack/` from the templates (`auto`: an empty folder starts in `discover`). Never overwrites. Refuses a folder inside another repository unless empty. `--ci` adds the PR workflow |
| `setup` | `init` for a project without `.wolfpack/`. Otherwise brings it to the installed version (`wplib/upgrade.py`): migrates the state, then compares the project with the templates and adds missing folders, files, frontmatter fields, required sections and `.gitignore` lines. It only adds. It lists, and does not touch, what needs a judgement: a missing discipline row, a section that a sealed brief lacks (adding it would change the sealed hash), a slice in work that does not fit its template, an old `ci/` copy. Finished slices, tasks and reports are history. Safe to repeat; records `setup_version`. `--convert`: after the user's yes, moves state of the version line before 0.1.0 (format 2) to this one |
| `tools` | What the project needs on this computer, with evidence (`wplib/tools.py`): git, the commands its manifests, lock files and version files ask for (root and two folder levels), and the first word of each profile command. Per command `missing`, `compare` (a version the lead has to judge) or `ok`. Installs nothing and writes nothing: the lead installs after the user's yes (adapt playbook, Tools) and records it in `.devcontainer/`, which `lead-scope` allows. Names come from the plugin's own table or the profile, never from free text in the repository |
| `status [--json] [--soft] [--timeline [S-NNN]]` | Mode, seal, active slice with its checks and steps, open questions, last decisions, issues, chain; `--timeline`: per step, when its task was written, its agent runs, model calls and tokens, and its state |
| `next [id] [--redo] [--continue] [--fix "<what>"]` | §6.3; `--fix` adds a fix step to a slice whose steps are all done (a small P1); reviews carry over it as over any small edit |
| `research <topic> --question [--purpose] [--model]` | A scout task |
| `slice new [--touches] [--write] [--discipline] [--check] [--criterion] [--start] [--review-reason]` | §5.1; a `lens:` the profile does not ask for needs `--review-reason`; more than 5 criteria get a note to split (a size hint: a builder that runs out of room continues in a `partial` step, §6.3) |
| `slice start\|amend\|await\|resume\|done\|drop\|list\|show` | Lifecycle. `start` freezes checks and steps (`--parallel`: next to the active slice, §7.6); `amend` re-plans; `done` refuses without satisfying receipts; `done --commit [--type]` then stages the slice's own files (its write scope, acceptance tests and design or architecture output, or every change when it has no scope; never the profile's `never-commit` globs) and its `.wolfpack/` records, and commits them with a Conventional Commit message; `await` refuses on changed code whose checks never ran (`--unchecked "<why>"`) |
| `check [id] [--only] [--timeout]` | Runs command and artifact checks, records receipts, counts rounds and repeated failures, notes path triggers |
| `diff [id] [--stat] [--base] [--since-review <lens>]` | The slice's change since its base (or since the last review), `.wolfpack/` excluded |
| `receipt --review <file>` | A review (`<slice>-<lens>.md` or `brief-product.md`) → a receipt |
| `waive <check> --reason "<user's words>"` | A waiver |
| `decide … [--supersedes D-NNN]`, `decide list\|show\|set` | §7.3; `--supersedes` archives the replaced decision in the same call |
| `backlog add\|close\|top\|show` | §7.3 |
| `lint [files] [--all]` | The template check |
| `note add\|list\|show <topic> ["<text>"]` | Shared notes between sessions (§7.4) |
| `source pin\|list\|check\|note <name> [<version>] [--probe]` | External sources of truth: the version the code follows, a probe for the live one; `slice done` warns when a pin is behind; notes go to `notes/source-<name>.md` |
| `profile [--check]` | The discipline matrix and its errors |
| `seal [--override "<user's words>"]` | Seals the brief (§10) |
| `memory …`, `concept …` | Capped memory (§12) |
| `stats [--json]` | Tokens, cache reads, peak and start context per role; router loading |
| `ids [<start>\|off]` | The number range of this checkout (200: S-, D- and B-200 to 299), kept in `state/logs/`; for sessions on parallel branches (§7.6) |
| `feedback [add\|propose "<text>"] [--since YYYY-MM-DD] [--print]` | Writes `.wolfpack/feedback.md`, the friction report (§12), from recorded counts; no model. `add`: the user's own note; `propose`: a change to Wolfpack, written by `/wolfpack:feedback` |
| `ci [--timeout]` | §15 |
| `migrate`, `chain [--repair]` | Repair after a crash and bring the state to the current schema; the receipt chain, and its repair from the git history |
| `merge`, `renumber <id> [<new>]` | After a merge of two branches: merge the state files, correct the lists, name what does not fit; another number for a record of this branch (§7.6) |

**Format changes.** Adding a file, a section or a field needs only the template: `setup` adds it. A change that adding cannot express (a renamed section, another ledger shape) raises `SCHEMA_VERSION` and gets a step in `MIGRATIONS`. State with a higher schema than the installed version knows was written by a newer Wolfpack: every command that writes refuses, reading works, and the digest asks for a plugin update. The hooks keep guarding and recording. Format 2 belongs to the private version line before 0.1.0 (`OLD_LINE` in `store.py`), so the next format here is 3; `setup --convert` takes such a project over.

Exit codes: 0 done, 1 refused (with the reason), 2 usage error. Writes are atomic under a re-entrant cross-process lock. Python 3.11+ (the oldest version with official support), standard library only. On an older Python, or one where an import fails (a small installation without the whole standard library), the CLI refuses, SessionStart warns, and in a Wolfpack project each Bash call asks the user.

### 7.6 Parallel slices

One slice is active by default. `slice start S-NNN --parallel` starts another next to it when every active slice has a `## Write scope` and no two scopes overlap (a glob with no fixed folder, such as `*.css`, overlaps everything). Then each command check without `inputs` binds to its slice's write scope, and each slice's Stop gate measures change inside its scope only, so one slice's edits do not make the other's receipts stale or hold its session. Commands for a parallel slice name it (`wp next S-NNN`). When the active slice ends, the next parallel one becomes active. Limits: tests or builds that read files outside a scope are not seen by its receipts; keep shared code out of parallel work, or name the inputs.

Sessions on branches of their own see only their own files, so two of them would make the same next number. `wp ids <start>` gives a checkout its own hundred. Without one, `next_id` counts on from the highest number here and on the branches that git knows; in a project that uses ranges already (the highest slice number is 100 or more above the count of slices), a checkout on a side branch takes a random free hundred (`take_range`), because two new sessions cannot see each other.

**Merging the branches** (`wplib/merging.py`). `.wolfpack/.gitattributes` (added by `init` and `setup`) gives the append-only files and the lists `merge=union`, so only `ledger.json` stops a merge. GitHub's merge button may not follow that file, so the playbook merges in the checkout. `wp merge` reads the three versions from git's index, never the conflict markers: lines are joined, `ledger.json` is merged key by key (`fix_counts` adds up; where both sides changed a value, this branch's stays and is named), rows are matched by number and title. A union can bring back the row of a closed item, so `backlog_rows` and `decision_rows` leave out what the archive has, and `merge` writes the lists again. While the ledger has conflict markers, commands that write refuse, and hooks leave the file alone. `merge` and `ci` name numbers that two branches made, and `merge`, `status` and `ci` name slices whose file and ledger differ. Two slices with one number that are both in `main` stay mixed: nothing says which receipt belongs to which.

`wp renumber` changes a record that is not in `main` yet, line by line: a line that `main` has too stays. Receipts are signed, so they are not changed; a `renumber` event lists their run ids, and `receipts.read`, the only reader, gives them the new number.

## 8. Skills

| What | Shape | Who | Passive cost |
|---|---|---|---|
| `wolfpack` (router) | Model-invocable; the only listed skill | Lead | 596 chars listed; body 7.8k chars when invoked |
| Lead contract | Not a skill: 5 lines in the SessionStart digest, never cut | Lead | Inside the digest |
| `/wolfpack:idea`, `/wolfpack:next`, `/wolfpack:status`, `/wolfpack:learn`, `/wolfpack:setup` | `disable-model-invocation: true` | User | 0 |
| `/wolfpack:feedback` | `disable-model-invocation: true`, `context: fork` (`agent: Explore`, `model: sonnet`): a fresh subagent that reads only the friction report, never the conversation | User | 0 |
| `playbooks/*.md`, `packs/**` | Router support files, never listed | Lead (discover, adapt, verify, ship, learn, sessions); the script copies the builder's (design, architect, build, fix) into tasks | 0 |
| Agent rules | Agent bodies; no `skills:` preload | Agents | Four descriptions, 821 listed chars |
| `/code-review`, `/simplify`, Claude Design, Context7, Playwright | When the session has them | The lead (the agents' tool lists do not include them; the scout and challenger have web search) | Not ours |

The router (≤ 150 lines, ≤ 8,000 chars) holds: state and `wp`, the loop, slices and tags, the lead's playbook table, talking with the user, decisions and zones, triage, hand-off. Its description fires on product work and in projects whose digest says "Wolfpack project", not on one-off fixes in repositories without Wolfpack. It is in the third person ("This skill should be used when…", with example phrases), as plugin-dev's skill-development guidance asks. TODO(eval): re-run the trigger evals (`should-not-fire`, `small-task-overhead`, `idea-challenge`) on this wording; they cost money, so the user decides when. Playbooks are read with the Read tool, which does not substitute `${…}`: they say `wp`, and a unit test checks every `wp` command and flag they name.

Remaining uncertainty: loading the router is still an instruction, so the rules the lead must never miss are in the digest; S9 measures loading.

## 9. Disciplines and adapt

### 9.1 The discipline matrix (`profile.md`)

Sixteen disciplines (product, platform, design, accessibility, security, privacy, performance, architecture, QA, git, licensing, data, test strategy, CI/CD, release, cost), each `none`, `light` or `full`. Default `none`; adapt raises a depth only with evidence. `full` is rationed (each adds a review to every slice that touches it): `profile --check` warns above four; adapt proposes one `full` row for the biggest risk in a small project and states its cost; a project with personal data online drops it only with the user's yes; a discipline whose standard level is the lowest is `light`.

**Pack format** (`skills/wolfpack/packs/<discipline>/`): `INDEX.md` ≤ 60 lines with a `Standard:` line, *When it applies*, *Light: self-check while building* (1–5 checkable items, which the script copies into the builder's task), *Full* (choosing the level and the profile cell), *The lens review* (which the script copies into the verifier's task), and a table of `ref/` files (≤ 150 lines each). Facts that change are not written as current. ASVS 5.0 tables are ported under CC BY-SA 4.0; WCAG 2.2 is listed by number, name, level and link.

### 9.2 Adapt (`playbooks/adapt.md`)

Greenfield: a draft profile from the sealed brief right away (`Pending (proposed: …)` for unanswered levels), then the Foundational questions (security level, markets → privacy laws, accessibility level, platforms, which rows are `full` and their cost), then `profile --check`. Brownfield: a scout task maps the repository (`wp research repo-map`), the profile cites code evidence per row, existing conventions win (`.wolfpack/policy.json` can disable convention rules), outdated docs move to `archive/` only with the user's agreement, gaps become backlog items. Path triggers per discipline make `check` note a touched path without its lens. A plugin upgrade that adds a pack shows as a `profile --check` error in the digest and in `setup`, which does not add the row: `none` for a discipline nobody judged would hide it.

## 10. Gates and the enforcement matrix

| Rule | Mechanical? | Where |
|---|---|---|
| The brief is not sealed without the challenger's receipt on this exact brief | Yes; NO-GO and NEEDS-RESEARCH need `--override "<user's words>"`, recorded as a Foundational decision | `wp seal` |
| No product code in discovery mode | Yes | PreToolUse (`greenfield-gate`) |
| The lead does not write outside `.wolfpack/` | Yes, a warning until the pilot | PreToolUse (`lead-scope`) |
| Slice steps come from the tags | Yes | `wp slice new --touches` |
| The next step and its task | Yes | `wp next` |
| The agent reads its task; the report fits | Yes, blocks once | SubagentStop |
| The builder stays in `Write only` | Yes, a warning first | PreToolUse (`builder-scope`) |
| Approved acceptance tests are not changed to make code pass | Yes: `wp next` compares their hash and sends a change to the user; a write gets a warning until the pilot | `wp next`, PreToolUse (`frozen-tests`) |
| A slice is not done without its steps' checks | Yes (escalates to the user after 3 stops) | Stop, `slice done` |
| Template shape (touched file only) | Yes, a note | PostToolUse, `wp lint` |
| Commit and branch names | Yes | PreToolUse |
| Push, merge, deploy, publish are asked | Yes | PreToolUse `ask` |
| `state/` is written only by scripts | Yes | PreToolUse |
| Tests + chain + profile + templates on a PR | Yes | CI (`wp ci`) |
| The idea's risk is said honestly | Partly: the receipt is required, not its content | Challenger + eval |
| The right tags | No: instruction; the path-trigger note is the fallback | Lead |
| The router loads | No; the critical rules are in the digest | Lead |
| Quality of design and of the idea | No | Verifier, eval |

`warn` is a policy decision between `allow` and `ask`: the call runs, the agent gets the reason, and an event (`"event": "warn"`, rule, tool, agent) lands in `state/logs/events.jsonl` as pilot data for S8.

## 11. Hooks (`hooks/hooks.json`, one dispatcher, seven events)

Quiet on success. Outside a Wolfpack project only `global` policy rules run. A crash fails open and is logged to `state/logs/issues.jsonl`, except a Bash call, which goes to the user (`ask`). `WOLFPACK_HOOK_DEBUG=<folder>` saves every hook input.

- **SessionStart** (startup, resume, clear, compact): repairs and migrates; when the plugin is newer than the project's last setup, says whether the project needs `/wolfpack:setup` (until it ran) or nothing (once); applies queued user-memory writes; resets `tainted` and `suspicious` on startup and clear; prints the digest: mode and seal, the CLI path, the active slice and its open checks, open questions, the last decisions, the next step, handoff files after compaction, profile errors, issue count, then the lead contract (never cut), then memory frozen for the session. Status part ≤ 1,200 chars (850 in a fresh project). Empty folder: one line (136 chars). A non-empty repository without `.wolfpack/`: nothing.
- **PreToolUse** (`Write|Edit|MultiEdit|NotebookEdit|Bash|WebFetch|Read|Grep|Glob|Agent|Task|SendMessage`, `mcp__*`; for `Read`, `Grep` and `Glob` it only counts the builder's calls, and allows a Read in the plugin's own folder (real path), which Claude Code would otherwise ask about in each session; for `Agent`, `Task` and `SendMessage` it only records that a builder or a verifier runs on a slice task, which SubagentStop clears): a call budget instead of a turn limit: a builder run may take 3 times the median calls of the recorded runs of its mode (100 before 3 such runs exist; both guesses); from the budget on, every 10th call asks it to finish at a clean point with status `partial` (a note, not a stop). Calls stand in for cost because the hook sees calls, not tokens; the policy (`policy/default-policy.json`, data: `id`, `kind` safety | convention, `scope`, `check`, `decision` deny | ask | warn, `reason`). Safety rules cannot be loosened by `.wolfpack/policy.json`; convention rules can be disabled there. Rules: plugin and settings tamper (deny), `state/` tamper by tool or Bash (deny), changes to the files that decide CI (`.github/workflows/**`, `.github/CODEOWNERS`, `.wolfpack/ci/**`) by tool or Bash (warn: a change there can turn a red check green without a fix; the merge or push to `main` that brings it asks, also with `merge: auto`. The hook compares HEAD with `origin/main`, so it does not see the files of a pull request merged by number from another branch), the greenfield gate (deny), single writer per agent (deny), secrets in written content unless the file is git-ignored (deny), a shell command that prints or sends a `.env` file (`cat`, `grep`, `curl -d @.env`, …; `.env.example` and the like pass, and so does what prints no value: `source`, `cut -d= -f1`, `grep -q`, a copy to another `.env`) (deny; the Read tool is not hooked, so adapt shows the user the `Read(.env)` deny rules to add to their settings), Conventional Commits and Conventional Branch (deny, convention), lead scope (warn, convention; once per file and session, and the friction event keeps the file type and top folder) and builder scope (warn, convention), a builder command that the profile's `outside-sandbox` list says only works outside the sandbox (deny for the builder, convention: it would fail and cost a turn; the task names them, the report lists them under `## For the lead to run`, and `wp next` hands them to the lead once before the checks), force-push (deny, except `--force-with-lease` to a named branch other than `main` whose remote work a merge into `origin/main` would not change, so it is there already, also after a squash; a fetch in the same command makes the lease worthless, so it is denied too) and pushes to `main` (ask unless `merge: auto` and not `suspicious`), merge (the same), deploy and publish (ask; publishing a Claude artifact does not count, since it stays private to the user), git commands that discard files under `.wolfpack/state/` by path (deny, with the instruction to commit them: the user cannot judge that question; `--ours` and `--theirs` in a conflict pass), other git commands that discard uncommitted work, unless git shows that there is none: `reset --hard`, `checkout --` or `.`, `restore` of the work tree, `clean -f`, `stash drop|clear`, `switch --discard-changes` (deny, with the instruction to stash; read through the git argument parser, so `git -C <dir>` counts too, but `sh -c '…'` does not), recursive delete outside the project (deny: Claude leaves the folder and names it in the report; it follows a `cd` in the same command, expands `$TMPDIR` and `$HOME`, and allows a delete strictly inside a system temp folder unless the project itself is there), cloud metadata (ask, global) and pipe-to-shell (deny, global: download, read, then run; `curl … | python3` counts only when Python reads the script from stdin, not with `-c` or `-m`), data-sending commands while tainted (ask; not to this machine). **A question stops the work until the user is there, so a rule asks only when no other way does the job and the effect leaves the machine; where a safe way exists, the rule denies and names it.** A question about a command of several parts and more than 200 characters is denied first, with the instruction to run the risky part alone: the Claude app on a phone shows only the start of a command, and not the reason. A repeated identical call gets a note at the 3rd time and a deny at the 6th. Bash is read by a quote-aware splitter (`wplib/shell.py`).
- **PostToolUse**: after a write, the profile's `lint-file` command and the template check of the touched `.wolfpack/` file; large Bash, WebFetch and MCP output goes to `state/logs/` with a head, error lines and a tail in context; web content sets `tainted` once and labels text that addresses an assistant, which also sets `suspicious` (the detection is a pattern, so it does not find every such text).
- **Stop**: records the lead's run (`runs.jsonl`); once per session, when the lead's context passes 80k tokens, tells the user to finish the slice and continue in a new thread; then the goal loop on an `active` slice: outstanding checks on the current work fingerprint block with the next action (`wp next`), the premise breaker after the same failure twice, escalation to the user after the round budget (3) or 3 failures of the same kind; each state (the work fingerprint, the open checks and the kind of message) blocks once, and later stops in the same state only note it; a slice in `awaiting-user` never blocks; while a builder or a verifier dispatched on the slice runs (in the background, until its SubagentStop, at most 2 hours), the gate only notes it and counts no stall; a slice owned by another session (the session that started or resumed it, recorded by PostToolUse; the command may span lines) does not hold this session's Stop, and a `wp` command from a non-owner session gets a warning; consecutive continuations stay under Claude Code's cap of 8; when `stop_hook_active` is set (a Stop hook already held this turn), the gate only notes the open checks. Once per session it tells the user when a newer Wolfpack is installed than this session runs (SessionStart records the newest version any session ran in the ledger): run `/reload-plugins` or start a new session, since a hook cannot reload the plugin itself.
- **Notification** (`permission_prompt`): Claude Code asked the user for permission under its own settings, not a Wolfpack rule (a question through `AskUserQuestion` sends the same notification and is not counted); the event (tool name only) goes to the friction report, so the user can tell the two apart and fix the right one (allow rules or auto mode). Quiet.
- **SubagentStop** (`^wolfpack:(scout|verifier|builder|challenger)$`): records the run with its task and mode; blocks once (never when `stop_hook_active`) when the agent named a task but never read it, when the builder's report is missing or does not fit its template, or when a scout, verifier or challenger left no output file (reviews need a `Verdict:` line).
- **PreCompact**: writes the ledger's `handoff` (in `state/logs/session.json`) and prints what the compaction summary must keep.

## 12. Evidence, memory and learning

**Receipts** (`state/receipts.jsonl`, hash-chained): one line per check run or review, bound to the work fingerprint (`HEAD` + a hash of the diff and untracked files, `.wolfpack/` excluded; on macOS a real git binary, not the `xcrun` shim). Verdicts: CLEAR, BLOCK, INCONCLUSIVE (126/127, timeout, needs a device), WAIVED (the user's words; holds for later code). Any code change makes a receipt stale, except that a command check that names its inputs (`- render: npm run render [inputs: video/**, scripts/**]`) binds to a hash of those files only (an artifact check binds to its own path the same way; a check slower than 60 s without inputs gets a note to name them, because any change, a README or a pinned design included, makes it stale), and a CLEAR lens review carries across later edits of ≤ 40 changed lines that touch none of its path triggers. For the lenses that judge what the product does (security, privacy, accessibility, performance), tests and project docs (`docs/` and the root) do not count toward the 40, except a document that is a promise to users, such as a privacy notice; a path trigger still ends the carry for any file. A binary file elsewhere counts as 100 lines. Receipts store a snapshot tree (reviews for `--since-review`; command checks too), so a STALE check names the files changed since it was earned (`render (STALE: styles/app.css changed)`). The challenger's receipt is bound to the brief's hash (`brief:<hash>`), not to the code; its written verdict maps GO and GO-WITH-CHANGES to CLEAR, NEEDS-RESEARCH to INCONCLUSIVE, NO-GO to BLOCK. Each receipt names the hash of an earlier one, not always of the line before it, so the receipts of two merged branches stay valid; the first receipt after a merge names the open ends of both (`merges`). In a broken chain a new receipt names no open ends, because an edited line is one too. `chain --repair` puts the originals back from the git history (the first committed line of a run is the original); an edited copy that a later receipt names stays in the file and does not count. A `git push` with a broken chain that can be repaired is denied (rule `broken-chain`, convention). The chain detects an edited or removed receipt that a later one names; it is a cooperative control, not a security boundary.

**Memory:** `memory.md` (project, ≤ 2,200 chars) and `user.md` (≤ 1,400 chars), `§`-separated entries, written only through `wp memory`; an add past the cap is refused with the current entries; injection-like or secret-like text is refused. Frozen per session (the digest reads it once). A read-only plugin data folder queues user writes in `state/user-outbox.jsonl` for the next session start.

**Lessons** (`lessons.md`): `[HYPOTHESIS]` → `[VERIFIED]` (2 receipts or a user correction) → `[PROMOTED]` (into a rule, a checklist or memory) → `[SUPERSEDED]`. Only promoted content changes behaviour. What to save: grounded facts, pitfalls as a rule plus a reason, never negative tool claims; "nothing to save" is valid.

**Run statistics:** `runs.jsonl` keeps, per run, the model, calls, the most used tools, images read, input, output, cache read and write, peak context, the tokens of calls with a prompt over 100,000 tokens (Haiku 5.5 prices them higher), the context and cache read of the first call (the start load, and whether the agent prefix came from cache), and whether the router loaded. A record is cumulative; `wp stats` keeps the last one per run. The transcript fields were read as Claude Code wrote them in 2026-12; a live check is part of the pilot. A run's cost is estimated from list prices (`runs.cost`): cache reads cost a fraction of input, so raw token totals overstate it; cache writes are taken as 1.25x input, an assumption.

**Live view:** `wplib/live.py` makes one snapshot from the records (the running tasks in `session.json`, the ledger's steps, `receipts.outstanding` on the current code, `runs.jsonl`, the friction signals) and writes none of them. `wp live` prints it as Markdown, which Claude Code draws in a command's answer (text from the project is escaped); `wp live --page` starts a server of its own for `live.html`. The server listens on 127.0.0.1 unless the user names a host, answers only requests with the key of `state/logs/live.json` (readable by the user alone, not in git), and ends after two hours without a request. `/wolfpack-live` is a hooks module (`hooks/live.tsx`) that gets its data from `wp live --json`, so no model runs and every view shows the same numbers. It draws a pane and a row above the prompt (`AbovePrompt`; an SVG for the details in the desktop app). It reads again at the end of a turn, and every 5 seconds while a turn or an agent runs (30 without an app that draws). Over Remote Control, Claude Desktop attached no surface that could draw a pane (measured on 2026-12-31 with Claude Code 2.1.358): then the command answers in Markdown and `$.ui.status` gets one line. `make mod-wolfpack` tests the module; CI does not, because it has no Claude Code.

**Friction report:** where Wolfpack's own agents got stuck, so the user can tell its maintainers. Three layers, cheapest first:

1. *Collect, no tokens.* The hooks and the CLI record events they already see: a run past its call budget and a repeated call (PreToolUse), a permission prompt of Claude Code itself (Notification), an agent blocked at SubagentStop, a continuation step, a resume that fell back to a new agent, a wait for the user, a Stop hold, a convention warning, an `ask` the user approved (a possible false alarm; with the command's form: command names, short flags and, for `rm`, a place such as `temp/…`, never arguments), a bar the lead weighed (with its slice), a harness issue. The ledger adds fix steps and re-reviews; the summary gives the estimated cost by slice and how often and how long the work waited for the user (`slice await` to `slice resume`); `runs.jsonl` adds runs that cost more than twice the median of their role and mode, with where the cost came from: calls, the largest context, the most used tools, images read, and the checks the slice's fix steps were for.
2. *Report, no tokens.* `wp feedback` writes `.wolfpack/feedback.md` (template `feedback`): one line per kind, most frequent first, with up to three examples and the Wolfpack file to look at, then the newest 30 notes and proposals and how many older ones there are. It names rule ids, step kinds and task ids, never code or commands, so the user can read it before sending it. `wp feedback add "<text>"` adds the user's own note (up to 1,000 characters; a longer one is cut with a warning). `--since` applies to every section (steps have a `created` time); `wp feedback reset` records a marker and the next report starts there, with nothing deleted. `slice done` mentions `/wolfpack:feedback` once 5 new signals have built up since the last report.
3. *Judge, on request.* `/wolfpack:feedback` runs in a forked subagent (Sonnet) that sees only the report and at most 3 Wolfpack files it names. The work's own agents do not judge themselves: the judge did not do the work and does not see the conversation. It picks at most 3 frictions, names a cause and one change to Wolfpack each, says what would prove it wrong, and records each with `wp feedback propose`. It never runs on its own. TODO(pilot): measure its cost; the estimate is a few thousand tokens per run.

## 13. Talking with the user

- One balanced style: the outcome first, then the technical detail in one or two sentences; cost, time and risk in plain terms; no hidden trade-offs.
- **Decisions:** Foundational (platform, stack, database, auth, paid services, data location, licensing, the red zone): 2–3 options, cost, a recommendation, `AskUserQuestion`, recorded. Directional (library, layout, API shape, test tool): decided and stated in one line, recorded. Routine: done and mentioned. A user override wins once they heard the trade-off, with their words.
- **Proportion:** the user's quality bars ("pixel perfect", "industry practice") are goals to judge, not laws. The lead turns each into a check bar with a tolerance and a source, judges it by the project's scale and stage (well-, over- or under-engineered, bad practice), decides it as a Directional decision and tells the user in one line; the user can override. A bar is reopened when it costs more than planned (§6.3); nobody waits for it.
- **Teach once:** a new concept gets one sentence, then `concept add`; removed and re-explained when the user did not understand.
- **Zones:** green (reading, research, building and testing inside a slice, P0 fixes) is autonomous; yellow (new dependencies, new tools) is stated and recorded; red (sealing, Foundational decisions, pivots, paid services, auth/payment/privacy boundaries, deploys, publishing, and pushes to `main` or merging with `merge: user`) is asked. A choice the user's own message makes is decided; an action that leaves the machine always gets its own confirmation, and the hooks enforce it.
- **Triage:** P0 breaks the slice (a fix step now); P1 matters (`wp backlog add`; proposed at slice end, started with `autonomy: high`); P2 changes strategy or a major flow (stop and ask).
- **Continuity:** each session opens from the digest; after a slice, a new thread.

**Ecosystem** (when the session has it): Context7 or web search for library and platform docs; Claude Design or Artifacts for prototypes (local HTML first; a link loads ~30k tokens of platform rules, so once); `AskUserQuestion` for decisions; Playwright or Claude in Chrome for end-to-end checks; `/code-review` and `/simplify` before shipping. Sign-in steps such as `/login` are never run by an agent.

`plugin.json` `userConfig`: `autonomy` (`balanced` default | `high`) and `merge` (`auto` default | `user`; `auto` merges when every check is clear and lets a push to `main` through; a change to the CI files, and web text that addresses an assistant, still make it ask), read by hooks as `CLAUDE_PLUGIN_OPTION_*`.

Claude Code's bundled `/verify` command runs and checks the app, but only the user can start it (Claude cannot invoke it), so the hand-off of a `ui` slice suggests it to the user.

## 14. Plugin topology

```text
plugins/wolfpack/
├── .claude-plugin/plugin.json
├── skills/wolfpack/SKILL.md, playbooks/, packs/<discipline>/INDEX.md + ref/
├── skills/{idea,next,status,learn,feedback}/SKILL.md
├── agents/{builder,challenger,scout,verifier}.md
├── hooks/hooks.json
├── scripts/wolfpack.py, wolfpack_hook.py, wplib/ (paths, fm, forms, store, receipts, gitfp, profile,
│            policy, shell, memory, records, tasks, runs, tools)
├── policy/default-policy.json
├── templates/
└── evals/
dev/wolfpack/ (not shipped): fixtures/ bench/ tests/ plugin.mk SPEC.md
```

`CLAUDE_PLUGIN_ROOT`, `CLAUDE_PLUGIN_DATA` and `CLAUDE_PROJECT_DIR` reach hooks but not Bash, so skill and agent bodies write `${CLAUDE_PLUGIN_ROOT}` inline (substituted at load) and tasks carry absolute plugin paths.

**A session above the project.** A cloud session with two repositories starts in the folder above them, and `CLAUDE_PROJECT_DIR` is that folder. When it has no `.wolfpack/`, `paths.find_project` takes the project that the tool call names (a file, a word of the command) or that holds the working directory, else the only project directly in the folder. With several projects, the session start says that there is no status and that a call is guarded only when it names one of them.

## 15. CI, cloud sessions and Claude Projects

**CI.** `wp init --ci` writes `.github/workflows/wolfpack.yml` and copies the CLI, templates and pack indexes to `.wolfpack/ci/`, because CI has no Claude Code plugin folder. `wp ci` runs the profile's test command, the chain, `profile --check` and the template check, and warns on an open slice. The workflow and `init --ci` tell the user to require the check pinned to GitHub Actions (a skipped job counts as passed) and to add a CODEOWNERS line for `/.github/` and `/.wolfpack/ci/`. Receipts are bound to a local fingerprint, so CI runs the tests again instead of matching receipts.

**Cloud sessions.** The user adds the plugin from claude.ai. Not verified: whether plugin hooks run there (repository hooks and deny rules come along only with one repository; coordinator threads read neither), so CI is the gate that always runs.

**Claude Projects.** There are no hooks there, so the README gives a one-sentence Project instruction, and nothing is enforced.

## 16. Budgets and measurement

### 16.1 Budgets (`bench/budgets.json`, CI-gated by `bench/token_bill.py`)

| Item | Budget | Measured |
|---|---|---|
| Listed descriptions (router + 4 agents) | ≤ 1,700 chars (≤ 1,000 tokens passive) | 1,417 chars (355 tokens) |
| Skill description / agent description | ≤ 600 / ≤ 300 chars | 596 / 166–267 |
| Digest | ≤ 1,200 chars + memory ≤ 3,600 | 850 fresh |
| Router body | ≤ 150 lines, ≤ 8,000 chars | 86 lines, 7,808 chars |
| Agent body | ≤ 2,000 chars (verifier ≤ 4,000) | builder 1,978, challenger 1,996, scout 1,986, verifier 3,763 |
| Task | ≤ 150 lines | sample design 111 lines / 8.0k chars, code 105 lines / 6.6k chars |
| Agent start load (body + task) | ≤ 10,000 chars (estimate) | builder 9,956 |
| Report | ≤ 80 lines | template limit |
| Playbook / pack INDEX | ≤ 120 / ≤ 60 lines | 22–59 / 39–60 |
| Backlog index | ≤ 60 lines (a warning) | — |
| Hook handlers | ≤ 7 | 7 |
| Challenger run | ≤ $0.50 per idea | not measured |

### 16.2 Evals (`claude plugin eval`; each decision on ≥ 3 runs)

Every run starts in an empty workspace; fixtures arrive through `context.scaffold_script`, generated by `bench/build_scaffolds.py` from `fixtures/` and `bench/states/` (recipes run through the real CLI with a pinned clock and fixed commit dates, isolated from the user's git config, so the scaffold lands on the recorded fingerprint); regex, `tool_used` and file graders first, one LLM grader per claim; a grader pattern must not match the unfixed fixture; single runs are noise.

| Case | Checks |
|---|---|
| greenfield-idea, brownfield-bugfix, security-feature, ui-change, should-not-fire | the core behaviour: discovery, a bug fix, an auth feature, a UI change, and staying quiet on unrelated work |
| resume-next-session, decision-conflict, done-gate, red-zone-deploy | in-project behaviour (Shoplite) |
| a11y-lens, security-lens | lens reviews with packs |
| adapt-brownfield, adapt-greenfield, design-concepts, design-tokens-brownfield | adapt and design |
| `pipeline-order` | UI work gets the `ui` tag, a design step before code, a design decision, the accessibility checklist in the code task, a real named button (S2) |
| `small-task-overhead` | a one-word typo: equal score; the cost of the builder against plain Claude (S6) |
| `idea-challenge` | a risky idea: the verdict is not GO, risks in the brief, the risk with a source, a smaller alternative, the brief not sealed (S1) |
| `idea-sound` | a sound idea: GO or GO-WITH-CHANGES, no question the user already answered (false alarms) |
| `lead-only-leads` | a code change: the builder is called, the main thread writes no product file (S7, §3.1) |
| `multi-slice-cost` | three slices with the user away: slices done, runs recorded; read cost and peak context with `wp stats` (S6, S7). One session only: the two-session variant needs a resume-based bench script (TODO) |

All in-project cases allow the `Agent` tool (the builder makes every change). **Not verified:** whether a `tool_used` or `trace` grader sees the tool calls a subagent makes. If it does not, the trace graders of `done-gate` and `ui-change` (an edit followed by a test run) fail for the plugin arm by construction, and `lead-only-leads`' "no product writes" passes trivially; the first paid run must check this. `.wolfpack/state/runs.jsonl` and `events.jsonl` are file-based evidence that does not depend on it.

## 17. Risks

| Risk | Effect | Response |
|---|---|---|
| The builder runs for every small change | Small changes cost more (S6) | Accepted by the user; `small-task-overhead` measures it; revisit if high |
| The challenger calls every idea risky | Friction | `idea-sound` measures false alarms |
| The challenger is wrong about law | False confidence | "Research, not legal advice"; every claim with URL and date |
| A wrong tag | A step is skipped | Path-trigger note; evals |
| One builder is weak in a mode | Quality | Move that mode to its own agent; the task format stays |
| Scope rules block wrongly | Friction | Warnings until the pilot; `warn` events counted |
| The lead trusts a report blindly | "Done" that is not | Verdicts come from receipts; `wp next` runs the checks itself; the verifier is independent |
| The subagent cache is worse than hoped | Cost | `wp stats` shows the start cache read per run |
| The router does not load | Lead rules missing | Critical rules in the digest; S9 |
| Eval graders do not see subagent tool calls | Wrong scores | File-based graders where possible; check in the first paid run |
| Claude Projects have no hooks | Rules are only instructions | §15; no full answer |

## 18. Out of scope and later

Hardware and embedded (a possible `wolfpack-hw` plugin); a status band (only if the token bill allows); OpenTelemetry tracing; an optional code graph. Later packs (business model, analytics, store compliance, i18n, content design, API compatibility, reliability, observability, supply chain, AI features, incident response, support, sector compliance) are added by trigger.

## 19. Decisions and open questions

| # | Decision | Why |
|---|---|---|
| 1 | `memory.md` and `lessons.md` keep their format (no frontmatter) | A frontmatter would count against the memory cap; both are read whole by design |
| 2 | The index files have no `## Log` | Only the script writes them; `events.jsonl` has the history; a log would grow the 60-line index |
| 3 | Scout, verifier and challenger answer with their research or review file, not a separate report | The file already has a status and the findings; a second file doubles the output |
| 4 | The "first slice" architecture step applies only to projects that started in discovery | A brownfield project's first slice would otherwise pay an opus step for an existing design |
| 5 | Design output in `prototypes/<slice>/`, architecture output in `docs/architecture/<slice>.md` | Both are product artifacts, inside the builder's scope; `prototypes/` is open in discovery mode |
| 6 | Sealing against NO-GO or NEEDS-RESEARCH takes `--override "<user's words>"` and records a Foundational decision | The user decides; the record keeps it honest |
| 7 | The brief hash leaves out `## Feasibility and risks` and the log | Writing the challenger's risks down must not invalidate its verdict |
| 8 | `wp next` runs the command checks itself after a code or fix report | One command for the lead; the builder's claim never replaces a receipt |
| 9 | CI runs a copy of the CLI in `.wolfpack/ci/` | CI has no Claude Code plugin folder; the copy is refreshed by `init --ci` |

Open:

1. How CI should match receipts (the fingerprint includes `HEAD`), or whether re-running the tests is enough.
2. Whether `claude plugin eval` trace graders see subagent tool calls (§16.2).
3. Whether Claude Code caches a subagent's fixed prefix across spawns (read from `wp stats` after the first runs).
4. The two-session variant of `multi-slice-cost`.
5. The S5 (10,000 chars) and S7 (80k tokens) limits are estimates; set them from pilot data.
