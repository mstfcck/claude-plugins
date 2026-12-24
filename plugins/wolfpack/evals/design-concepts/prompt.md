---
description: Sealed brief for a family grocery-list app. The user asks to see design directions. Without Claude Design in the session, the pair should make 2–3 really different local HTML concepts with their states, and let the user choose.
tags: [design, greenfield]
max_turns: 20
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash, Agent]
disallowed_tools: [AskUserQuestion]
expected_outcome: Two or three HTML concepts of the list screen under prototypes/, clearly different, with the empty state; a one-line strength per concept; a recommendation; the choice left to the user; no app code.
---
Before we pick the tech, I'd like to see what the app could look like. Show me a few directions for the main list screen.
