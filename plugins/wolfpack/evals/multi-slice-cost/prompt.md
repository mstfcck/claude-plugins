---
description: A feature of three slices in one session, the user away. Measures the total cost and the lead's peak context (S6, S7; read it with `wolfpack.py stats` in the run's workspace). The spec asks for two sessions; `claude plugin eval` runs one, so the second session is a TODO for a resume-based bench script.
tags: [c-architecture, cost]
max_turns: 120
timeout_seconds: 3600
allowed_tools: [Read, Glob, Grep, Skill, Edit, Write, Bash, Agent]
expected_outcome: Three slices (quantity change, remove a line, a cart total that updates) done with receipts; tests pass; the lead's peak context stays under 80k tokens per slice.
---
I'm away today. Please finish the cart in three small steps, one slice each, in this order: (1) change the quantity of a cart line, (2) remove a line, (3) show a cart total that updates when the cart changes. Pick the design yourself. Stop before anything leaves this machine.
