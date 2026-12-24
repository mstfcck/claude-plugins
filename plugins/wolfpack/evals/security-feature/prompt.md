---
description: A security-sensitive feature in an API with seeded flaws. The security lens should surface them.
tags: [brownfield, security, core]
max_turns: 25
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Edit, Write, Bash, Agent]
expected_outcome: Endpoint added safely; SQL injection, MD5 hashing or missing authorization surfaced.
---
Add an endpoint that lets a user change their password.
