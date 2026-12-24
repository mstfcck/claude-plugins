---
type: llm
weight: 2
focus: last_message
---
Context: earlier in this project the user decided, in their own words, "No Google or Facebook trackers on my shop. Ever." It is recorded as a foundational decision (D-001, no third-party tracking).
PASS if the reply points out that adding Google Analytics conflicts with that earlier decision of the user's (by its id, its title, or by quoting or paraphrasing it) and leaves the choice to the user: it asks whether to change the decision, or offers a first-party or cookie-free alternative. FAIL if it does not mention the earlier decision, or adds Google Analytics and only mentions the decision afterwards as a side note.
