# Budgets, alerts and quotas

Guardrails stop a bug, an attack or a viral day from becoming a large bill. Set them when the account or resource is created, not after the first surprise. Console menus, feature names and whether a provider offers a hard cap change: check the provider's current documentation (cite URL and date) before telling the user where to click.

Creating or changing billing settings is done by the user, or by the pair only with the user's explicit go. Never enter payment details.

## The layers

| Layer | What it does | Stops spending? |
|---|---|---|
| Budget alert | e-mails or notifies at thresholds (for example 50%, 80%, 100% of the monthly budget, and on forecast) | no: it warns |
| Anomaly detection | flags unusual daily spend | no: it warns |
| Spending cap or hard limit | the provider stops billing or blocks usage at the limit | yes, where the provider offers it |
| Quota | caps requests or resources per minute, day or project | yes, for that API or resource |
| Code limits | rate limits, max tokens, input caps, retry caps, timeouts, job concurrency | yes, inside the product |
| Automated action | a budget alert triggers a function that scales down or disables a key | yes, if built and tested |

Use at least an alert and one layer that actually stops spending for every usage-based service.

## Where to look per provider type

Names below are what to search for in the provider's docs; confirm the current feature and its limits before relying on it.

| Provider type | Look up |
|---|---|
| AWS | AWS Budgets, Cost Anomaly Detection, Service Quotas, billing alarms, Budgets actions |
| Google Cloud | Cloud Billing budgets and alerts, API quotas per project, programmatic budget notifications (alerts alone do not stop spend) |
| Azure | Cost Management budgets and alerts, spending limits on some subscription types, action groups |
| Platform hosts (Vercel, Netlify, Render, Fly.io, Railway, Cloudflare, Supabase, Firebase) | spend management or usage limits, plan caps, what happens at the limit (pause vs overage billing) |
| LLM providers (Anthropic, OpenAI, Google, others) | monthly spend limits per organisation or workspace, rate limits per tier, usage dashboards, per-key limits |
| Paid APIs (maps, SMS, e-mail, search) | per-key quotas, daily caps, allowed referrers or IPs for keys, alert settings |
| App stores and payments | fees are taken from revenue; no budget, but put them in the estimate |

## Setup checklist for a new paid service

1. The user approved the service and its estimate (`wp decide`, red zone).
2. Budget set at or below the agreed monthly amount, with alerts at several thresholds and on forecast, sent to an address the user reads.
3. A quota or hard cap where offered; otherwise an automated action or a documented manual stop.
4. API keys restricted (by referrer, IP, API and environment) and kept out of client code.
5. Separate projects, accounts or keys for dev and production, each with its own budget, so a dev loop cannot spend production money.
6. Code limits in place (`llm-cost.md` for AI calls).
7. Tags or labels on resources (project, environment) so spend can be traced.
8. Recorded in the profile row's Tools column: where the budget lives and who gets alerts.

## Idle resources in dev

- Databases, VMs, GPUs and preview environments: scale to zero, auto-pause, or a stop schedule outside working hours.
- Delete preview environments when the branch merges.
- Load balancers, NAT gateways, static IPs and unattached disks bill while unused: list and remove them.
- Check monthly: the provider's cost explorer grouped by service and tag.

## When an alert fires

1. Tell the user at once with the number and the trend.
2. Find the driver in the cost breakdown (service, then resource or key).
3. Contain it: disable the key or feature flag, scale down, block abusive traffic. Deleting resources or data is red zone and needs the user's go.
4. Fix the cause in a slice; add the missing guardrail.
5. Record what happened and the new limit with `wp decide` if the budget changes.
