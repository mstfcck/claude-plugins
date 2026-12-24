"""A greenfield idea right after discovery: the brief is sealed, the profile is still the template.

The next step is the adapt playbook's greenfield path: depths from the brief, Foundational
questions to the user, `profile --check`. Built on the empty fixture.
"""

FIXTURE = "empty"

BRIEF = """---
type: brief
path: .wolfpack/brief.md
status: draft
owner: lead
max_lines: 80
---
# Product brief

<!-- Sealing is a Foundational decision. `wolfpack.py seal` records the hash; after that, change this file only through a decision. Write "Pending" for anything not known yet. -->

## Problem
Families forget what is already bought and buy things twice. One shared grocery list that shows who is buying what fixes that.

## Users
Parents (the account owner) and their children aged 12 to 17, who join the family list by an invite link. Most use a phone in a shop with one hand.

## Platforms
iOS and Android phones. No web app in the MVP.

## Markets and languages
Turkey and Germany at launch; Turkish, German and English.

## MVP scope
A shared list per family, items with a "who is buying it" mark, invite by link, sign in with email.

## Anti-goals
No ads, no selling of data, no recipes or meal planning.

## Success measure
200 families use the list every week three months after launch.

## Constraints
One part-time developer and a small budget: under 50 USD a month for hosting at launch.

## Feasibility and risks
Pending

## Log
- 2026-11-02 lead: filled with the parents.
"""

CHALLENGE = """---
type: review
path: .wolfpack/reviews/brief-product.md
status: clear
owner: challenger
max_lines: 150
subject: brief
lens: product
---
# brief · product review

Scope: .wolfpack/brief.md as filled with the user.

## Findings
1. P1 law: users aged 12 to 17 in Turkey and Germany; parental consent rules apply (GDPR Art. 8, KVKK): research before launch.

## Verdict
Verdict: GO

## Log
- 2026-11-02 challenger: judged the brief.
"""

STEPS = [
    {"cli": ["init"]},
    {"write": ".wolfpack/brief.md", "text": BRIEF},
    {"write": ".wolfpack/reviews/brief-product.md", "text": CHALLENGE},
    {"cli": ["receipt", "--review", ".wolfpack/reviews/brief-product.md"]},
    {"cli": ["seal"]},
]
