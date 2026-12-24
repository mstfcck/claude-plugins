# Choosing a stack (greenfield)

The stack is Foundational: the user picks, you prepare the choice. Method: constraints from the brief → 2–3 candidates → criteria table → recommendation → `wp decide`.

## 1. Constraints from the brief

Write them down before naming any technology. Each one either removes candidates or weights a criterion.

| Constraint | Where it comes from | Effect |
|---|---|---|
| Platforms and stores | brief: platforms | web only, iOS + Android, TV, desktop: decides native vs cross-platform vs web |
| Offline, background work, device APIs (camera, Bluetooth, health, payments in store) | brief: MVP features | may rule out web or a cross-platform toolkit; check the plugin exists and is maintained |
| Expected users and data size in year one | brief: users, success measure | decides whether a single server and one database are enough (usually yes) |
| Running budget per month | brief or user | rules out services whose paid tier starts above it |
| Who maintains it after you | user | a stack a hired developer or the user's team already knows wins ties |
| Data location and privacy laws | privacy pack, markets | rules out hosting regions and some providers |
| Time to first version | user | favours managed services and fewer moving parts |
| An existing codebase, account or contract | user | reuse wins unless it blocks a hard constraint |

Unknown constraints are `Pending`; ask the one that changes the answer most, not all of them.

## 2. Candidates

- Two or three complete stacks (client, server, data store, hosting), not single libraries. Each must pass every hard constraint.
- Include the boring option: the most widely used, managed, well-documented stack for this kind of product.
- Look up the current stable versions, support status and platform requirements with Context7 (or the vendor's docs) before writing them. Write the version and the date you checked; never write a version from memory.

## 3. Criteria table

Score each candidate in words or on a 1–3 scale, and say which criteria weigh most for this brief.

| Criterion | What to check |
|---|---|
| Team familiarity | who will maintain it; how easy it is to hire for or to get help with |
| Platform fit | reaches every target platform and store; native features the MVP needs; performance on the slowest target device |
| Hosting and running cost | free tier limits and the cost at year-one size (look up current pricing); egress and per-request charges |
| Ecosystem maturity | release cadence, last release date, open critical issues, size of the community, quality of docs, licence |
| Lock-in and reversibility | can data and code move to another provider; standard protocols (SQL, HTTP, OIDC) vs proprietary APIs |
| Operational load | managed vs self-run; backups, updates, monitoring included or not |
| Quality characteristics the brief stresses | from ISO/IEC 25010: e.g. reliability for payments, security for health data, portability for multi-platform |

Present it to the user in the shape of `decisions.md`: effects on their product, costs, what they give up, and one recommendation tied to the brief.

## 4. After the choice

- Record it: `wp decide --class foundational` with the alternatives, cost and the user's words.
- Fill the profile's Commands (build, test, lint, lint-file, typecheck, run) for the chosen stack, or `Pending`.
- Write the first version of the architecture map (`boundaries.md`).
- The first slice proves the riskiest part of the stack end to end (a store build, a device API, the deploy), not the easiest screen.

## Pitfalls

- Picking the stack you know best without checking platform fit (a web framework for an app that needs background Bluetooth).
- Choosing for scale the brief does not have: a cluster, microservices or a distributed database for a few hundred users.
- Choosing too small for a stated need: a single device-local store for an app whose brief says families share lists.
- A cross-platform toolkit without checking that the plugins for the MVP's device features exist and are maintained.
- Forgetting the store rules (in-app payments, privacy labels, review times) that the platform pack covers.
- Comparing prices from memory. Free tiers and plans change; look them up and date them.

## Migration or rewrite (brownfield)

The same method, with two extra criteria: the cost and risk of moving the existing data and users, and whether a step-by-step path exists (one module at a time behind its interface) instead of a big switch. Default to keeping the current stack unless a hard constraint fails.
