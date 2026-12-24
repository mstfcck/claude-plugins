---
name: learn
description: Consolidate what this project's work has taught - project memory, the user's preferences, lessons - keeping memory small.
disable-model-invocation: true
allowed-tools: Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wolfpack.py" *)
---
Read `${CLAUDE_PLUGIN_ROOT}/skills/wolfpack/playbooks/learn.md` and follow it for this project.

In that playbook, `wp` means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wolfpack.py"` and the plugin data dir is `${CLAUDE_PLUGIN_DATA}`. Current memory:

!`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wolfpack.py" --data-dir "${CLAUDE_PLUGIN_DATA}" memory show --scope project`

!`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wolfpack.py" --data-dir "${CLAUDE_PLUGIN_DATA}" memory show --scope user`

Focus: $ARGUMENTS
