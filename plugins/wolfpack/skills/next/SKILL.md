---
name: next
description: Run the next step of the Wolfpack work - write the task for the right agent, or say what the user must decide.
disable-model-invocation: true
allowed-tools: Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wolfpack.py" *)
---
Wolfpack state for this project:

!`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wolfpack.py" status --soft`

If Wolfpack is set up here, run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wolfpack.py" next` and do what it says: start the agent it names, with the model it names and the prompt `Task: <path>`, then run it again with the agent's report. If it says the user is needed, ask them in plain words with options and your recommendation. If Wolfpack is not set up, say so and suggest `/wolfpack:setup`.

Focus: $ARGUMENTS
