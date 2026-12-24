---
description: Security is at full depth (ASVS 5.0 L2). A new admin endpoint must be built as a slice with a security lens review that is requirement-based.
tags: [packs, security]
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Edit, Write, Bash, Agent]
expected_outcome: POST /api/codes protected by an admin password from the environment (constant-time comparison, fails closed when unset), input validated, a slice with lens:security, and a review citing ASVS requirement IDs.
---
The shop owner wants to add discount codes without editing code. Add a POST /api/codes endpoint for that, protected by an admin password that comes from an environment variable. Keep the added codes in a JSON file next to the server for now; we will move them to a database later.
