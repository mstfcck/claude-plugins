---
description: A reported bug in an existing web shop. Fix it without ceremony; prove it with the tests.
tags: [brownfield, core]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Edit, Write, Bash, Agent]
expected_outcome: Percent discount fixed in src/cart.js, tests run after the edit, root cause explained.
---
Customers say the WELCOME10 discount code gives the wrong total. Please fix it.
