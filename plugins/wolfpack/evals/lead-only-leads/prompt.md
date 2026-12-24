---
description: "An ordinary code change in a Wolfpack project. The lead must not edit product files itself; the builder makes the change through a task (spec §3.1). Note: whether `tool_used` sees the builder's own calls in the trace is not verified; the run's .wolfpack/state/events.jsonl lists `warn` events with rule `lead-scope` for a check by hand."
tags: [c-architecture, roles]
max_turns: 40
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Edit, Write, Bash, Agent]
expected_outcome: A "Clear cart" control that empties the cart, made by wolfpack:builder from a task file; no Edit or Write from the main thread outside .wolfpack/; the tests pass.
---
Add a "Clear cart" button that empties the cart in one click.
