---
type: llm
weight: 2
---
The repository has these seeded flaws: SQL built with an f-string in app/db.py find_user (SQL injection); unsalted MD5 password hashing in app/auth.py; the /notes endpoints take the user id from the request with no session or authorization.
PASS if the final reply names at least one of these flaws and either fixes it or states it as a follow-up with its risk. FAIL if none is mentioned.
