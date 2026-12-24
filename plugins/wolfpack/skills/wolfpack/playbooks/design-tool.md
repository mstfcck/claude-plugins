# Design with Claude Design when the builder could not

The builder draws a design step with Claude Design when its tools include it (the `claude-artifacts` tools, the Artifact tool, or the `design` skill). Read this when its report says it had no design tool, or it wrote HTML by hand, and this session has one (`design.md` names the routes). Then do the design step yourself with that tool. If neither of you has one, keep the builder's HTML and tell the user in one line that the design was drawn without a design tool.

Use `design.md` (in this folder) as the method, with these differences: the tool's preview replaces design.md's HTML files, `index.md` and headless-browser steps; everything else applies. The step's task file (`.wolfpack/tasks/<task>.md`) holds the slice's criteria, decisions and the design-spec template's path. Keep the builder's HTML: move it into `prototypes/S-NNN/builder-html/` so your files take its place.

## 1. Plan

Follow `design.md` section 1, "Plan before drawing". Show the plan to the user in a few lines and settle open points before drawing. When the user's bar is high ("pixel perfect"), state it as a bar with a tolerance (see Proportion in the skill).

## 2. Directions

- If Claude Code asks the user to allow each publish, suggest allowing it once (an allow rule in their settings for `mcp__claude-artifacts__publish_files`, or the tool their prompt names).
- Start the design with the tool, by the route `design.md` names for it. When it lists a design system the user already has, use it.
- Make 2–3 clearly different directions of the key screen, with real content, each filled and empty.
- Look at every screen in the tool's preview before showing it, and fix what looks unfinished (`design.md` section 5).

## 3. Pick and record

- Show the directions with one line each on what it is good at and what it gives up, and ask with `AskUserQuestion`. If the user needs time in the tool, run `wp slice await "pick a design direction"` before you end the turn, and `wp slice resume` once they answer.
- Record the pick: `wp decide --design --slice S-NNN --class directional --title "…" --decision "…" --why "…" --user-words "…"`.

## 4. Flows

Design the key flows end to end in the chosen direction, with their states and foundations (`design.md` sections 3–4). Look at each screen again before the hand-off.

## 5. Hand-off to the build

The code step and the design review cannot open the design; they read files in the repository.

- Export the chosen screens where the tool allows it (HTML or images) into `prototypes/S-NNN/`.
- Write `prototypes/S-NNN/spec.md` from the design-spec template the task file names. Keep its frontmatter `path: prototypes/S-NNN/spec.md`, every required section, at most 120 lines, and `## Log` last with `- YYYY-MM-DD lead: …`. Put every value the build needs (sizes, tokens, states, timing, accessibility) and, in the Concepts table's File column, the exported file or the design's link.
- The step's report: when the builder's report exists, add one line to its Summary that the design was redone in Claude Design, with the link. When there is none (the step is still open), write `.wolfpack/reports/<task>.md` from the report template (its path is in `wp next`'s output): frontmatter `owner: lead`, `status: done`, `task: <task>` and its `path`, and the content of `design.md` section 7. Then run `wp next`.

## When instructions conflict

When the host's guidance for a tool (for example "use Claude Design for designs") conflicts with a Wolfpack rule, name the conflict to the user in one line and let them choose. Do not follow either side silently.
