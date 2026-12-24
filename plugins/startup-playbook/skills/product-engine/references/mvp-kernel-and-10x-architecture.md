# MVP Kernel & 10x Architecture Reference

Use these rules when scoping new features, auditing PRDs, or reviewing technical architecture proposals in a startup repository.

## 1. Working Backwards to the Minimum Kernel

- Start by imagining the **ideal, magical user experience** that makes a desperate target user say, *"I can't go back to the old way."*
- Work backwards to isolate the **smallest testable kernel** of that experience. Strip away secondary settings, multi-role permissions, edge-case automations, and cosmetic dashboards.
- **Do Things That Don't Scale in Code:**
  - Need data ingestion for the first 20 customers? Run a founder-triggered CLI script or manual CSV import instead of building a universal self-serve ETL connector suite.
  - Need complex onboarding? Embed a direct founder booking link / live concierge setup instead of coding a 12-step interactive tutorial wizard.
  - Need edge-case refunds or account edits? Use a simple SQL script or lightweight internal CLI before building a full back-office admin portal.

## 2. The 10x Scale Rule (Avoiding Architecture Paralysis)

- Design systems to handle **10x current traffic/users**, not 1000x hypothetical scale.
  - *0 to 100 users:* Single deployable monolith, managed relational DB (or SQLite/Postgres), synchronous requests + simple background worker, minimal custom infra orchestration.
  - *100 to 1,000 users:* Add targeted indexes, basic caching on proven hot paths, error alerting, and automated backups.
  - *1,000 to 10,000+ users:* Split out only the specific bottleneck service (e.g., heavy media/AI worker) that metrics prove is saturating resources.
- **Why Over-Architecting Hurts Startups:** Premature distributed systems multiply deployment friction and slow down the weekly 5% product improvement cycle—trading away your primary advantage over incumbents (speed).

## 3. Save Creativity for the Differentiator

Classify every engineering task into one of two buckets:

1. **Core Differentiator:** Proprietary workflow, UX speed, domain algorithm, AI prompt/pipeline quality, or core reliability. *Invest deep craftsmanship and speed+quality obsession here.*
2. **Standard Plumbing:** Authentication, billing/Stripe webhooks, transactional email, logging, legal pages. *Use existing repo libraries or off-the-shelf providers without customization.*
