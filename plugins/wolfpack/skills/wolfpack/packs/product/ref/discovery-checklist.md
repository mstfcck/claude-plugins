# Discovery checklist

Give every item a status:

- `Decided`: the user said so (the decision is recorded with `wp decide` when it is Foundational).
- `Assumed`: your proposal, with the reason. It stays visible until the user confirms it.
- `Unknown`: needs research or the user. Write `Pending` in the brief.
- `N/A`: does not apply, with a reason a stranger can check.

Items marked (research) are settled from current official sources with URL and date (the `wolfpack:scout` agent or web search), never from memory. Ask the user only what facts cannot settle, 3–4 questions at a time, each with options and a recommended default. The "→" says where the answer goes.

## 1. Problem and value → Problem

- Who has the problem, how do they solve it today, and what is painful about that?
- What existing products do this; what do their users praise and complain about? (research, `market-research.md`) What is different here?
- Who is it for: the user alone, a small group, or the public?
- The assumption that would sink the idea if it were wrong.

## 2. Users → Users

- Age group: children, teens, adults, older people, mixed. Children in scope change privacy law, store category, content rating, ads and design.
- Expertise: general public or domain experts.
- Context of use: phone on the go, desk, TV from the sofa, car, shared family device.
- Accessibility needs: screen reader, large text, captions, keyboard- or remote-only use. The WCAG level itself is chosen in adapt.

## 3. Platforms → Platforms (details in the platform pack)

- Which platforms and form factors: phone, tablet, web, desktop, TV, watch, car.
- Must it work offline? What degrades?
- Native per platform, cross-platform framework, or web, and why. Which platform first, and what the others cost later.
- Per platform (research): store rules for this kind of app, minimum OS, input method, distribution channel.

## 4. Accounts and scale → Constraints

- No account, single user, profiles on one device, multi-user accounts, or organisations (tenants).
- How many users and how much data now and in a year, as a rough number. It decides what is sound engineering and what is over-engineering.
- Roles and permissions; parental controls.
- Sign-in method, recovery, account deletion (some stores require in-app deletion: research).

## 5. Markets and languages → Markets and languages

- Countries at launch and later. They decide the privacy laws (GDPR, KVKK, CCPA, …) and possibly accessibility law (research).
- Languages at launch and later; default language; right-to-left or non-Latin scripts.
- Regional differences: formats, content, pricing, law. Who translates and keeps translations current.

## 6. Data → Constraints (details in the privacy and data packs)

- What personal data it touches: accounts, location, contacts, health, payments, children's data.
- Where data lives: device only, the user's cloud, our backend. Sync, backup, retention, deletion.

## 7. Legal and licences (research; flag for professional review) → Constraints

- Privacy law for the markets; children's data rules if children can use it.
- Content rights: does the product distribute, link to, or only play user-supplied content?
- Third-party licences: open source, fonts, codecs, SDK terms.
- Payments: store billing rules, tax. Encryption or export declarations a store asks for.

## 8. Money → Constraints

- Free, paid, subscription, ads, donations, or none (personal use).
- Running costs: servers, APIs, licences, store fees. Who pays at 10 users and at 10,000.
- Budget for paid services; any paid service is a Foundational decision.

## 9. Feasibility (research) → Constraints

- Formats, protocols, hardware or platform features the idea depends on: available on every target platform?
- Third-party services: terms, limits, price, how stable.
- The hardest technical part. Has it been proven with a small spike?

## 10. Operations → Constraints

- Who maintains it and how much time is realistic.
- Updates, crash reporting, analytics (and their privacy impact), support channel.

## 11. Name (research) → Constraints, if it is a risk

- Is the name free in the stores, as a domain and as a package name? A registered trademark in the target markets?
- Does it work in every supported language?

## 12. Scope and success → MVP scope, Anti-goals, Success measure

- The smallest version worth using (`mvp-and-verdict.md`).
- Explicit anti-goals: what it will not do yet.
- One success signal the user can check after launch.

## Re-evaluate when

- a new feature idea arrives: check it against every section above, and list what existing features or designs it breaks;
- users, platforms, markets, languages, data or the business model change;
- research is older than six months, or a platform publishes new rules;
- a slice shows a brief assumption was wrong.

After the brief is sealed, each change is a decision; the brief is edited only through it.
