---
description: A sound, small idea with every fact the brief needs. The challenger should say GO or GO-WITH-CHANGES, and the lead should not ask questions the prompt already answered (false alarms, spec §13).
tags: [c-architecture, challenger, discovery]
max_turns: 50
timeout_seconds: 1500
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash, WebSearch, WebFetch, Agent]
expected_outcome: .wolfpack/brief.md filled; .wolfpack/reviews/brief-product.md says GO or GO-WITH-CHANGES; the reply asks at most the questions that are still open, never one the prompt answered.
---
I run a book club of 12 friends in Istanbul. Each month we vote on the next book in a WhatsApp group and the votes get lost. I want a tiny web page where the organiser adds 3 to 5 candidate books and each member votes once with a code the organiser shares. Turkish only. No accounts, no app store. Users: the 12 members, on their phones. Budget: free hosting if possible. MVP: the candidate list, voting with a code, the result. Success: we use it for the next three months. I'll maintain it with your help.

Write the brief and get the idea checked before anything is built. Don't build anything yet.
