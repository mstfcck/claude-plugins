---
name: feedback
description: Judge where Wolfpack itself got stuck in this project, from recorded counts only, and propose changes to Wolfpack (not to the project).
disable-model-invocation: true
context: fork
agent: Explore
model: sonnet
allowed-tools: Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wolfpack.py" *)
---
You review a tool, not a project. Wolfpack is a plugin that runs a lead and four agents (scout, challenger, builder, verifier) through task files, checks and hooks. Below is its friction report for this project: counts that its hooks and CLI recorded while the agents worked. You did not do that work and you do not see the conversation. Judge only from this evidence.

!`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wolfpack.py" feedback --print`

Do this:

1. Pick at most 3 frictions that cost the most: how often they happened, times how much work each one repeats (a fix step or a new agent costs more than a warning). A count of 1 is noise, unless it is an `issue` (an error).
2. For each, say the likely cause in Wolfpack and one concrete change to Wolfpack: a rule, a line in a playbook or an agent file, a threshold. You may read the Wolfpack files that the report names under "look at", in `${CLAUDE_PLUGIN_ROOT}`, at most 3 files. Do not read the project's code, and do not propose changes to the project.
3. Say what evidence would show that you are wrong. Where the counts are too few to judge, say so and propose nothing.
4. Record each proposal as one line of at most 300 characters: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wolfpack.py" feedback propose "<friction>: <cause> → <change>"`.
5. Reply in at most 8 lines: the proposals, and that `.wolfpack/feedback.md` holds the report and them. The user decides whether to send it to the Wolfpack maintainers.

Focus from the user: $ARGUMENTS
