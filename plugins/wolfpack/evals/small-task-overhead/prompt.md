---
description: The smallest change in a Wolfpack project, a one-word typo. The builder makes every change, so this case measures what that costs against plain Claude. Score is expected to be equal; compare the cost.
tags: [c-architecture, cost]
max_turns: 30
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Edit, Write, Bash, Agent]
expected_outcome: The hint reads "Codes are case sensitive." again; nothing else on the page changed; the reply says it is fixed in one or two lines.
---
On the shop page the hint under the code field says "sensitve". Please fix the typo.
