---
name: idea
description: Start Wolfpack discovery for a new product idea - challenge it, shape the brief, and get an independent verdict before anything is built.
disable-model-invocation: true
allowed-tools: Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wolfpack.py" *)
---
Wolfpack state for this folder:

!`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wolfpack.py" status --soft`

The user has an idea: $ARGUMENTS

Read `${CLAUDE_PLUGIN_ROOT}/skills/wolfpack/SKILL.md` (you lead the team), then `${CLAUDE_PLUGIN_ROOT}/skills/wolfpack/playbooks/discover.md`, and follow it. In that playbook, `wp` means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wolfpack.py"`. If Wolfpack is not set up here and the folder is empty, run `wp init`; if the folder is an existing repository, ask the user first.
