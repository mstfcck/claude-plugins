---
name: setup
description: Set up Wolfpack in this project, new or existing, install the tools it lacks after a yes, or bring its .wolfpack folder to the installed version after an update.
disable-model-invocation: true
allowed-tools: Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wolfpack.py" *)
---
Wolfpack state for this folder:

!`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wolfpack.py" status --soft`

The user asked for the setup, so do not ask again whether to add `.wolfpack/`. What they said with it: $ARGUMENTS

`wp` means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wolfpack.py"`. Read `${CLAUDE_PLUGIN_ROOT}/skills/wolfpack/SKILL.md` (you lead the team), then run `wp setup`. It only adds to `.wolfpack/`; the project's own files and structure stay as they are. If the state above says that Wolfpack cannot start with this Python, or needs a newer one, solve that first: steps 2 to 5 of Tools in `${CLAUDE_PLUGIN_ROOT}/skills/wolfpack/playbooks/adapt.md`, for a complete Python 3.11 or newer as `python3`; then ask the user to restart Claude Code and run `/wolfpack:setup` again. If `wp setup` refuses for another reason, tell the user why in plain words and stop. If it asks for `--convert`, ask the user, and run `wp setup --convert` after a yes.

- **It created `.wolfpack/` in discover mode** (an empty folder): follow `${CLAUDE_PLUGIN_ROOT}/skills/wolfpack/playbooks/discover.md`.
- **It created `.wolfpack/` in build mode** (an existing project): follow the Brownfield part of `${CLAUDE_PLUGIN_ROOT}/skills/wolfpack/playbooks/adapt.md`.
- **`.wolfpack/` was there already:** it added what the installed version expects.
  1. Settle each line under "needs a judgement": a new discipline with the Refresh part of the adapt playbook, the rest with the user when it changes what they decided. Never edit `.wolfpack/state/`.
  2. If the version changed, read the entries between the two versions in `${CLAUDE_PLUGIN_ROOT}/CHANGELOG.md` and tell the user in a few plain sentences what is different for this project.
  3. Run `wp tools` and follow Tools in the adapt playbook for what is missing.
  4. Run `wp setup` again. When nothing is left, say where the work stands and propose the next step.
