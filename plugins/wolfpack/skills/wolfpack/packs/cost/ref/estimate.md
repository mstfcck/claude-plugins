# Estimating monthly cost

An estimate is a range the user can decide on, not a precise bill. It must come from the provider's current pricing page (and its calculator, if it has one), cited with URL and date. Prices, free tiers and currencies change: never fill a price from memory.

## Steps

1. **List the cost drivers.** For each service: what is billed (hours, requests, GB stored, GB transferred, seats, tokens, messages) and in which unit.
2. **Find the unit price** on the provider's pricing page, for the region and plan the product will use. Note the free tier, minimum charges and any per-month base fee.
3. **Estimate the volume** from the product's numbers: active users, actions per user per day, payload sizes, data growth. State each assumption in one line.
4. **Compute three cases:** low (today), expected (the brief's target), high (a spike or 10× growth). Include the free tier where it applies, and say when it runs out.
5. **Add the hidden lines** (see below).
6. **Convert** to the user's currency if they asked, with the rate source and date; note taxes (VAT and similar) may be added on top.
7. **Record** the result in the `wp decide` entry for the service and in the estimate file (default `.wolfpack/cost/estimate.md`).

## Template

```markdown
# Cost estimate · YYYY-MM-DD

Assumptions: <N> monthly active users; <M> key actions per user per day; <S> MB stored per user; region <region>.

| Service | Billed by | Unit price (source, date) | Free tier | Low | Expected | High | Grows with |
|---|---|---|---|---|---|---|---|
| Managed Postgres | instance-hours + GB | <price> (<URL>, <date>) | <...> | | | | data size |
| LLM API | input/output tokens | <price> (<URL>, <date>) | — | | | | requests × tokens |
| E-mail | messages | <price> (<URL>, <date>) | <N>/month | | | | sign-ups |
| **Total / month** | | | | | | | |

Per active user (expected): <total ÷ users>
One-off and yearly costs: store developer fees, domains, certificates (yearly, from the source).
What would make this wrong: <the assumption with the most effect>.
```

## Hidden lines people forget

- Data transfer out of the cloud (egress) and between regions or zones.
- NAT gateways, load balancers, public IP addresses, and other per-hour network parts.
- Log ingestion and retention, metrics, traces (observability can cost more than the app).
- Backups and snapshots, and point-in-time recovery storage.
- Storage requests (per-PUT/GET charges), not only GB stored.
- Build minutes, container registry storage, preview environments.
- Support plans and minimum commitments.
- Store fees: developer programme fees and the store's share of sales and subscriptions; look up the current rates and any small-business programme.
- Payment processing fees per transaction and per currency conversion.
- Retries and failed jobs that are billed like successful ones.
- Taxes on cloud invoices in the user's country.

## Cost per user and margin

If the product charges its users, put the expected cost per active user next to the price per user. A feature whose cost grows faster than revenue (unlimited AI chats on a flat plan) is a product question: give the user options (limits, tiers, usage pricing) as a Foundational decision.

## Comparing options

When two providers or plans compete, compare at the expected and high volume, not only the low one: a cheap free tier can become the most expensive option at scale. Include the cost of moving away (lock-in, data export fees) in one line.
