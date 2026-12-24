---
name: product-engine
description: Product scoping, MVP pruning, 10x right-sized technical architecture, and weekly 5% compounding iteration engine for startups working inside a codebase. Make sure to use this skill whenever the user is writing or reviewing a PRD, scoping an MVP or v1 feature, designing system architecture for a startup product, triaging user feedback into engineering tasks, prioritizing a sprint backlog, or deciding what analytics/metrics to instrument—even if they don't mention "MVP" or "startup playbook."
---

# Startup Product Engine

Turn user problems and raw feedback into tight, fast-shipping product iterations while preventing over-engineering, premature infrastructure scaling, and feature bloat inside the codebase.

Respond in the language the user writes in.

## Core Engineering & Product Principles

1. **The 5% Weekly Compounding Engine:** Great products come from a tight loop: *talk to/watch users → spot friction → ship fix → repeat*. Improving the product by 5% every week compounds dramatically over a year. Speed of iteration directly shapes company trajectory.
2. **90% Value with 10% Effort:** Markets reward solving the user's acute pain, not engineering complexity. Before writing code, look for the implementation path that delivers 90% of user value for 10% of build effort.
3. **Design for 10x Current Scale, Not 1000x:** Do not build distributed microservices, custom event buses, or enterprise multi-region failover for a product with 50 users. Architect cleanly for **10x your current load**, knowing you can rewrite bottlenecks once growth justifies it.
4. **Save Creativity for the Core Product:** Copy standard, boring solutions for auth, billing, admin panels, CI/CD, and CRUD plumbing. Spend engineering originality exclusively on the differentiator that makes users love the product.

## Workflow

### Step 1: Inspect the Codebase & Current Stage

Check `CLAUDE.md`, `README.md`, `package.json`/`pyproject.toml`, and existing modules to understand what stack already exists and what can be reused without introducing new dependencies.

### Step 2: Load the Appropriate Reference

Read the relevant file from this skill's `references/` folder:

- **Scoping a new product/feature, trimming an over-ambitious PRD, or reviewing system architecture** → Read `references/mvp-kernel-and-10x-architecture.md`
- **Triaging user feedback, planning a weekly iteration sprint, or instrumenting product analytics** → Read `references/weekly-compounding-and-metrics.md`

### Step 3: Apply the Right-Sizing & Love Filter

When proposing an implementation plan or reviewing specs:

- Separate **Core Love Drivers** (the exact workflow that makes an early user tell a friend) from **Imaginary Scale / Nice-to-Have Polish**.
- Flag anywhere manual or unscalable operations (founder-run onboarding, concierge scripts, manual admin workflows) can replace weeks of backend automation until demand is proven.
- Break approved work into small, independently shippable increments that can reach real users within days, not months.

## Output Format

When scoping features, PRDs, or technical plans, present your recommendation in this structure (in the user's language):

```markdown
## Minimum Lovable Kernel (The 90/10 Cut)
- **User Pain Solved:** [1 sentence describing the acute friction fixed]
- **In Scope (Ship Now):** [Essential code/UX changes required for users to experience core value]
- **Deferred / Do Manually First:** [Features or automations cut from v1, and how founders can handle them manually for the first 10-50 users]

## 10x Architecture Check
- **Stack Reuse:** [Existing repo patterns/libraries used instead of reinventing plumbing]
- **Over-Engineering Avoided:** [Specific complexity intentionally skipped for current scale]

## Verification & Instrumentation
- **Observable User Signal:** [Exact retention, completion, or repeat-usage event to log/watch]
- **Implementation Steps:** [Small, sequential tasks ready to code]
```

## Examples

**Example 1: Right-Sizing an Over-Engineered Feature Request**
Input: "We're launching our beta B2B invoicing assistant next week. Help me design a Kubernetes microservice architecture with Kafka queues, custom RBAC permissions, and an automated self-serve enterprise SSO portal."
Output summary: Pushes back calmly on 1000x premature scaling for a pre-launch beta. Replaces microservices + Kafka with a single modular monolith + existing DB background jobs (good for 10x early beta load), uses off-the-shelf auth instead of custom RBAC, and defers enterprise SSO until an enterprise buyer signs an LOI requiring it—freeing the week to perfect invoice accuracy (the core reason users will love it).
