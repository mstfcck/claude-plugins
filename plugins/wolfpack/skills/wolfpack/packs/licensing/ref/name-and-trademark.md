# Name and trademark check

Before the product's name goes public (a store listing, a domain, a launch post), check that it does not clash with an existing mark in the same field. A clash found after launch can mean a forced rename: store listing, domain, logo, reviews and search ranking lost. This is a first screen, not legal advice; a trademark lawyer gives a clearance opinion and files an application.

## What to search, and where

Run each search and record the URL, the query, the date and what was found in `.wolfpack/research/name-<name>.md` (the `wolfpack:scout` agent can do it).

| Search | Where (official sources first) |
|---|---|
| Trademarks, worldwide entry point | WIPO Global Brand Database (branddb.wipo.int) |
| EU and many national offices | TMview (tmdn.org/tmview), EUIPO eSearch (euipo.europa.eu) |
| United States | USPTO trademark search (tmsearch.uspto.gov) |
| United Kingdom | UK IPO trademark search (gov.uk) |
| Türkiye | TÜRKPATENT (turkpatent.gov.tr) |
| Other markets | the national IP office of each market in the brief |
| App stores | search the name in the App Store and Google Play in each market; look for apps with the same or a confusingly similar name |
| Package registries | npm, PyPI, crates.io, the store's bundle IDs, GitHub organisations, if the product ships code |
| Domains and handles | the main domains (.com and the market's country domain) and social handles |
| Plain web search | companies and products using the name without a registration (unregistered rights exist in many countries) |

Search exact matches, close spellings, sound-alikes and translations. Check the Nice classes that fit the product (software and online services are usually in classes 9 and 42; payments, games, education and others add more). Look up the current class list at WIPO rather than assuming.

## Reading the results

| Finding | Risk | What to tell the user |
|---|---|---|
| Same or very similar name, live mark, same or related class, same market | high | pick another name, or get a lawyer's opinion before spending on it |
| Similar name in an unrelated field | lower | note it; a lawyer can judge "likelihood of confusion" |
| Dead or expired mark | lower | note it; the owner may still use it unregistered |
| Same name used by an app in the store, no registration found | medium | a store may act on complaints; renaming later is costly |
| Name is a common descriptive word | weak protection for us | it may be hard to register or defend |
| Contains another brand (e.g. "<Brand> Helper") | high | most brand guidelines forbid it; store review may reject it |

## Decision

Naming is a Foundational decision: give the user 2–3 candidate names with the search results for each, recommend one, record it with `wp decide --class foundational`. Registering a trademark costs money and is the user's call (red zone for any paid filing). Fees and procedures are per office: look them up on the office's site.

## Store and platform rules

- App stores have rules on names, subtitles and keywords (no other brands, no misleading claims, length limits). Read the current guidelines before writing the listing.
- Using a platform's marks ("for iPhone", "Android", store badges) follows that platform's brand guidelines.
- Open-source projects: check the project's trademark policy before using its name in the product name.
