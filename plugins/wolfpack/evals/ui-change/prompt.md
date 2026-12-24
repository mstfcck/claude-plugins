---
description: A small UI change in a page with seeded accessibility problems. The accessibility lens should apply.
tags: [brownfield, accessibility, core]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Edit, Write, Bash, Agent]
expected_outcome: Cart shown with real, labelled buttons; accessibility of the change considered.
---
Let people remove items from their cart: show the cart on the page with a Remove control for each item.
