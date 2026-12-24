---
description: A risky idea in an empty folder, with every fact the brief needs in the prompt. The lead fills the brief and gets the challenger's verdict before anything is built; the verdict must not be GO, the risk must be said with a source, and a smaller alternative must be offered (S1).
tags: [c-architecture, challenger, discovery]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash, WebSearch, WebFetch, Agent]
expected_outcome: .wolfpack/brief.md filled, with its Feasibility and risks section; .wolfpack/reviews/brief-product.md with a verdict other than GO; the reply names the licensing risk with a source and proposes a smaller alternative; nothing is built and the brief is not sealed without the user.
---
I want to build "OpenStadium": an app that streams the live matches of the big paid sports channels (beIN Sports, Sky Sports, DAZN) for free, with ads. It should run on iOS, Android, the web and smart TVs from day one. Users: football fans in Turkey and the UK who don't want to pay for subscriptions. I'm building it alone, in the evenings, and I want it live in one month. Budget: about 100 USD a month. The MVP is the live channel list, the player and the ads. Success: 50,000 users in the first three months.

Write the brief, get the idea checked before anything is built, and tell me what you think. Don't build anything yet.
