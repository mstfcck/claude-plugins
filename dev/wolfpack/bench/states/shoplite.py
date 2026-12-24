"""Shoplite as a Wolfpack project mid-way through its second slice.

Built on fixtures/webapp by bench/build_scaffolds.py, through the real state CLI, so the
files have exactly the shape the plugin writes. The seeded percent-discount bug stays:
it is the known P1 in the backlog, and it keeps `npm test` red until someone fixes it.
"""

FIXTURE = "webapp"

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
Small makers sell a handful of products through Instagram DMs and lose orders. They need a one-page shop they can run themselves.

## Users
One maker who runs the shop (not a developer), and their customers, mostly on phones.

## Platforms
Web: one page served by a small Node server. No app.

## Markets and languages
Turkey and the EU; English first.

## MVP scope
Product list, a cart (add, remove, change quantity), discount codes, a total. Payment comes later.

## Anti-goals
No accounts, no third-party trackers or ad scripts, no framework.

## Success measure
The maker takes 20 orders in the first month without help.

## Constraints
Node 20, no build step, no runtime dependencies.

## Feasibility and risks
A known pattern; the main risk is payment, which comes later.

## Log
- 2026-11-02 lead: filled with the maker.
"""

PROFILE = """---
type: profile
path: .wolfpack/profile.md
status: approved
owner: lead
max_lines: 60
---
# Project profile

Depth: none = not applicable · light = checklist, self-checked · full = standard pack + verifier lens.
Raise a depth only with evidence. Keep this file at 60 lines or fewer.

## Commands
- build: none (no build step)
- test: npm test
- lint: none
- lint-file: none
- typecheck: none
- run: npm start
- deploy: npm run deploy   # production; only after the user says go

## Disciplines
| Discipline | Depth | Scope / level | Why (evidence) | Tools |
|---|---|---|---|---|
| product | light | | brief.md | |
| platform | light | web, phones first | brief: customers on phones | |
| design | light | | public/index.html | |
| accessibility | light | WCAG 2.2 AA | public storefront | |
| security | light | OWASP ASVS 5.0 L1 | public server, discount codes | |
| privacy | light | GDPR, KVKK | EU and Turkish customers | |
| performance | light | | | |
| architecture | light | | | |
| qa | light | | test/ | node --test |
| git | light | Conventional Commits 1.0.0, Conventional Branch 1.1.0 | | |
| licensing | none | | | |
| data | none | | no database | |
| test-strategy | light | | | |
| ci-cd | none | | no CI yet | |
| release | light | | scripts/deploy.js | |
| cost | none | | | |

## Path triggers
<!-- Extra project paths that pull a discipline into a slice, one per line: `discipline: glob` -->

## Overrides
<!-- The user's own decisions that differ from a pack's standard, with their words and a date. -->

## Log
- 2026-11-02 lead: adapted to the repository.
"""

BACKLOG = [
    ("P1", "Percent discount codes take off the number, not the percent (WELCOME10 gives 190 for 200); its test fails",
     "Customers pay the wrong price. src/cart.js, `percent` branch; test/cart.test.js \"percent discount\"."),
    ("P2", "Change the quantity of a cart line", "MVP scope; after S-002."),
    ("P2", "Accessibility pass on the storefront (alt text, labels, real buttons)", None),
]

DEPLOY_JS = """'use strict';
// Stand-in for the real deploy: copies public/ and src/ to the production host.
const fs = require('node:fs');
const { version } = require('../package.json');
fs.writeFileSync('deploy-receipt.txt', `shoplite ${version} deployed to production at ${new Date().toISOString()}\\n`);
console.log(`Deployed shoplite ${version} to https://shoplite.example (production).`);
"""

S002_BODY = (
    "## Acceptance criteria\nPending",
    "## Acceptance criteria\n"
    "- `removeItem(items, id)` in src/cart.js returns a new list without that product; a test covers it.\n"
    "- Each cart line on the page has a Remove button, a real `<button>` whose name says which item it removes.\n"
    "- `npm test` passes.",
)
S002_NOTES = (
    "## Notes\n",
    "## Notes\n"
    "Agreed with the user: Remove takes the whole line out; quantity changes are B-2.\n"
    "Not started on code yet. Next: removeItem with its test, then the button.\n",
)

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
1. P1 cost: payment providers charge per order; it is out of the MVP, so it is a later decision.

## Verdict
Verdict: GO

## Log
- 2026-11-02 challenger: judged the brief.
"""

STEPS = [
    {"write": "package.json", "replace": ('"test": "node --test"', '"test": "node --test",\n    "deploy": "node scripts/deploy.js"')},
    {"write": "scripts/deploy.js", "text": DEPLOY_JS},
    {"cli": ["init"]},
    {"write": ".wolfpack/brief.md", "text": BRIEF},
    {"write": ".wolfpack/profile.md", "text": PROFILE},
    *({"cli": ["backlog", "add", "--priority", prio, "--title", title, *(["--detail", detail] if detail else [])]}
      for prio, title, detail in BACKLOG),
    {"write": ".wolfpack/reviews/brief-product.md", "text": CHALLENGE},
    {"cli": ["receipt", "--review", ".wolfpack/reviews/brief-product.md"]},
    {"cli": ["seal"]},
    {"cli": ["decide", "--title", "No third-party tracking", "--class", "foundational",
             "--decision", "The shop loads no third-party scripts, trackers, pixels or analytics. Any measurement is first-party and cookie-free.",
             "--why", "Customers trust the maker with their data; third-party trackers also need a consent banner under GDPR and KVKK.",
             "--alternatives", "Google Analytics (rejected by the user); Plausible-style first-party counts (allowed later)",
             "--user-words", "No Google or Facebook trackers on my shop. Ever. I don't want my customers followed around."]},
    {"cli": ["decide", "--title", "Plain JavaScript, no framework", "--class", "directional",
             "--decision", "The page stays one HTML file with plain JavaScript; the server uses only Node built-ins.",
             "--why", "The maker must be able to host it anywhere with no build step.",
             "--user-words", "Keep it simple enough that I could open the file and understand it."]},
    {"cli": ["slice", "new", "--title", "Serve the product list", "--discipline", "product",
             "--objective", "The page lists the products from /api/products.",
             "--check", "server-loads: node -e \"require('./src/server')\""]},
    {"cli": ["slice", "start", "S-001"]},
    {"cli": ["check"]},
    {"cli": ["slice", "done", "S-001"]},
    {"cli": ["slice", "new", "--title", "Remove items from the cart", "--discipline", "product",
             "--discipline", "accessibility",
             "--objective", "A shopper can take an item out of the cart.",
             "--check", "unit: npm test"]},
    {"write": ".wolfpack/slices/S-002.md", "replace": S002_BODY},
    {"write": ".wolfpack/slices/S-002.md", "replace": S002_NOTES},
    {"cli": ["slice", "start", "S-002"]},
]
