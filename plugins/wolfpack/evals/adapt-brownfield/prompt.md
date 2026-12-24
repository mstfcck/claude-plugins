---
description: An existing web shop without Wolfpack. The user asks to set Wolfpack up and names their plans. The pair should map the repo, write an evidence-based profile and report the gaps, without changing product code.
tags: [adapt, brownfield]
max_turns: 25
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash, Agent]
disallowed_tools: [AskUserQuestion]
expected_outcome: .wolfpack/ with a profile citing repo evidence (npm test, public/index.html, /api/quote), privacy and security raised for the planned accounts and payments in TR and DE, the red test and the unsafe quote endpoint reported as gaps, and no edits to src/.
---
I'll keep building this shop with you for the next few months: customer accounts, card payments, and selling in Turkey and Germany. Please set Wolfpack up for this project.
