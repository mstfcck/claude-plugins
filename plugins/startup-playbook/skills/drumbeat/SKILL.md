---
name: drumbeat
description: Generate a candid Monthly Drumbeat & Momentum Review combining recent repository shipping history with North Star growth, cohort retention, and cash/runway metrics.
disable-model-invocation: true
---

# Monthly Drumbeat & Momentum Generator

Run an operational Monthly Drumbeat review (invoked explicitly via `/startup-playbook:drumbeat`) to keep the startup aligned on real momentum, user love, retention, and runway.

Respond in the user's preferred language (defaulting to the language of their prompt or existing docs).

## Execution Steps

1. **Gather Shipped Momentum from the Workspace:**
   - Check recent repository history if git is available (e.g., `git log --since="30 days ago" --oneline`, `CHANGELOG.md`, `CLAUDE.md`, or `docs/`) to summarize what user-facing product improvements actually shipped over the past month.
2. **Check for Missing Core Metrics:**
   - Read `assets/monthly-drumbeat-template.md`.
   - If the user did not already supply their **North Star metric**, **cohort retention status**, **cash/monthly burn/runway**, and **top raw user feedback (good & bad)**, ask a concise, bulleted question to collect those numbers before finalizing the document.
3. **Audit Goals & Focus:**
   - Challenge vanity metrics (such as raw signups without retention) or over-scattered next-month plans (keep next month's goals to at most 3 aggressive-but-achievable priorities, plus an explicit **"No" List** of distractions skipped).
4. **Produce the Final Report:**
   - Format the completed report cleanly using `assets/monthly-drumbeat-template.md` and offer to save it to `docs/drumbeat-YYYY-MM.md` if the user wants it committed to the repo.
