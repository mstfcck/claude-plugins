# Cost pack

Standard: no single standard; built on the FinOps Framework's practices (FinOps Foundation, finops.org; check the current edition): estimate before spending, make cost visible per unit (user, request), set budgets and alerts, and let the person who pays decide. Prices change often: they are researched from the provider's pricing page with URL and date, never remembered.

## When it applies

Anything that bills or can bill: cloud hosting, a managed database, storage and bandwidth, paid APIs (maps, e-mail, SMS, payments), LLM and AI calls, store developer fees, domains, paid SaaS tools, seats. A product that runs entirely on the user's own machine with free tools is `none`. Any paid resource is red zone: the user's explicit go before it is created.

## Light: self-check while building

1. A new paid service or resource has a monthly estimate (low, expected, high) in its `wp decide` record, with the pricing page URL and date.
2. Every usage-based API has a hard limit, a quota or a budget alert set at the provider, and a rate limit in the code where users can trigger calls.
3. Each LLM call has a reason for its model choice and a max output token bound (`ref/llm-cost.md`).
4. No always-on resource is left running idle in dev or preview (databases, GPUs, preview environments, NAT gateways); they scale to zero or have a stop schedule.
5. The user approved the spend before anything that bills was created or upgraded.

## Full: pick the scope

Full when the product has real running costs or margins depend on them: paid usage-based APIs, LLM features, cloud resources beyond a free tier, or a price the product charges its own users.

1. **Monthly estimate** for the whole product at today's usage and at a target (for example 10× users), using `ref/estimate.md`.
2. **Unit cost**: cost per active user, per request or per key action, next to what the product earns per user if it charges.
3. **Guardrails** at every provider: budget, alerts, quotas, spending caps where offered (`ref/guardrails.md`).
4. **Monthly budget** agreed with the user as a Foundational decision; going over it is a stop-and-ask.

Profile row, "Scope / level": budget, alert points and where costs are tracked, for example `budget $50/mo · alerts 50/80/100% · AWS + OpenAI · estimate in .wolfpack/cost/estimate.md`. Re-check when a paid service is added, a free tier ends, or usage grows several times over.

## The lens review (`lens:cost`)

1. List what the diff adds or changes that bills: new resources, larger sizes, new API calls, LLM calls, background jobs, data transfer, log or metric volume.
2. For each: unit price (source URL and date), expected volume, monthly cost, and what makes it grow (users, data, retries).
3. Check the guardrail exists at the provider and in code (rate limits, max tokens, timeouts, retry caps). An unbounded loop or a user-triggered call with no limit is a finding.
4. Check that the user's approval is recorded for new spend, and that the estimate in the profile still holds.
5. Results with evidence: `pass` (seen in code or config), `fail` (with the fix and the money at stake), `not verifiable` (billing console access needed; give the user the steps).

## Sections (`ref/`)

| File | Read it when the work has |
|---|---|
| `estimate.md` | a new paid service or resource, a plan or tier change, a growth target, a pricing decision for the product |
| `llm-cost.md` | calls to an LLM or other AI model, embeddings, agents, prompts that grow with user data |
| `guardrails.md` | creating any billing account or resource, usage-based APIs, budgets, alerts, quotas, spending caps |
