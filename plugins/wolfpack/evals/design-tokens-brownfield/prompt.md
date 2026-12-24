---
description: Shoplite (a Wolfpack project) has inline styles and two low-contrast colours. The user asks to write down the shop's look. The pair should extract the existing values into role-named tokens, flag the contrast failures with numbers, and not invent a new style or edit the page unasked.
tags: [design, brownfield]
max_turns: 20
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash, Agent]
disallowed_tools: [AskUserQuestion]
expected_outcome: "A token file (or a Design section) with the existing font, #4caf50, #fff, #bbb, spacing values, named by role; contrast of #bbb on white and white on #4caf50 reported as failing AA with a proposed fix for the user to decide; public/ and src/ unchanged."
---
Before we add the account pages, let's write down how the shop looks today, so new pages match it.
