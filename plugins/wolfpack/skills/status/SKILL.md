---
name: status
description: Show where the Wolfpack work stands - mode, active slice, open checks, questions and recent decisions - and the next step.
disable-model-invocation: true
allowed-tools: Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wolfpack.py" *)
---
Wolfpack state for this project:

!`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wolfpack.py" status --soft`

Tell the user in a few plain sentences where the work stands, what is blocking it (open checks, questions waiting for them), and the next step you propose. Do not repeat the raw output. If Wolfpack is not set up here, say so and offer to set it up (`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wolfpack.py" init`, then the adapt playbook).
