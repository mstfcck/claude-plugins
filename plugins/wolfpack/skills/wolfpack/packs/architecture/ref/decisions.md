# Recording and framing decisions

Decisions live in `.wolfpack/decisions/D-NNN.md` with one line each in the index `.wolfpack/decisions.md`, all written by `wp decide`. There are no separate ADR files: an ADR-style decision is a `decide` entry with alternatives and cost.

## Which class

| Foundational: the user picks | Directional: you decide and say it in one line |
|---|---|
| stack, framework for the whole product | a library that is easy to swap behind one module |
| data store, hosting, region | API shape, folder layout, naming |
| auth or identity provider | test tools, lint and format tools |
| any paid service or plan; any vendor lock-in | an internal pattern (queue vs cron for a small job) |
| a network boundary (a new deployable service) | a cache inside one module |
| anything that is costly or slow to reverse, or changes privacy, cost or legal exposure | anything a single slice can undo |

When unsure, ask: "If this turns out wrong in three months, does it cost more than a day or two to change, or money, or data?" Yes means Foundational.

## The fields of a good entry

Map them to `wp decide` flags:

| Field | Flag | What to write |
|---|---|---|
| Title | `--title` | the question in a few words: "Database for orders and users" |
| Context | `--why` | the constraint that forces the choice (brief item, load, budget, platform), then why this option wins |
| Options with cost | `--alternatives`, `--cost` | each rejected option and the one reason it lost; running cost per month and time cost of the chosen one |
| Choice | `--decision` | what was chosen, with version or plan |
| Consequences and reversibility | `--cost` (or end of `--why`) | what this makes easy, what it makes hard, how hard it is to undo and the sign that would make you revisit it |
| User's words | `--user-words` | for Foundational: the user's answer, quoted |

A decision that replaces an older one: record the new one, then `wp decide set D-NNN --status superseded --by D-MMM`. Never edit an accepted entry to mean something else.

## Framing a Foundational choice for a non-technical user

- One question, 2–3 options, a recommendation. Never more than three; drop the ones that fail a hard constraint and say why in one line.
- Describe each option by its effect on their product: what users notice, monthly cost at their expected size, time to the first version, who could maintain it, and what is hard to change later.
- Name technical terms once, then use the plain meaning ("a managed database, meaning the provider handles backups and updates").
- Say what you would choose and why, in one sentence tied to their brief.
- Look up prices, free-tier limits and versions before writing them (vendor pricing page, Context7). Write the date you checked; never quote a price from memory.
- After the answer, record it with their words. If they say "you choose", record that as their words and pick your recommendation.

### Example

> **Where should the app keep its data?** This is hard to change later, so I want your pick.
>
> | Option | What it means for you | Cost (checked 2026-12-16) | What you give up |
> |---|---|---|---|
> | A. Hosted Postgres (a managed database service) | Reliable, standard; any developer can work with it | free tier, then about $X/month at your size | a little more set-up today |
> | B. Firebase / Firestore | Fastest to start, live updates built in | free tier, then per read and write | harder to move away; complex reports are awkward |
> | C. SQLite file on the server | Simplest and free | $0 beyond hosting | one server only; outgrowing it needs a migration |
>
> **I recommend A**: your brief has reports for shop owners, and those need flexible queries. B is fine if live sync between phones matters more than reports.

Then: `wp decide --title "Data store" --class foundational --decision "Hosted Postgres (…plan)" --why "reports need flexible queries (brief: owner reports)" --alternatives "Firestore: lock-in, weak reporting; SQLite: single server" --cost "free tier, then ~$X/month; migration away = days" --user-words "go with A"`.

## Directional: one line

`wp decide --title "Date library" --class directional --decision "date-fns <major version from the registry>" --why "tree-shakeable, already used in web; maintained, MIT"`. Check the version and maintenance with Context7 or the registry before writing it.

## Pitfalls

- Deciding by habit ("I always use X") instead of by the brief's constraints.
- Recording only the winner. Without the rejected options, nobody can tell later whether the reason still holds.
- Hiding a Foundational choice inside a slice as a Directional one because it was convenient to just do it.
- Asking the user a technical question they cannot answer ("REST or GraphQL?"). Ask about the effect, or decide it yourself as Directional.
