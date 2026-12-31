"""Friction: where Wolfpack's agents got stuck, counted from what the hooks and the CLI already record.

No model runs here. The report names rule ids, step kinds, task and slice ids, never code or commands,
so the user can read it and send it to the Wolfpack maintainers.
"""
import heapq
import re
import statistics
from collections import Counter
from datetime import datetime

from . import fm, forms, runs, store

# kind: (what it means, where in Wolfpack to look)
SIGNALS = {  # paths are in the plugin folder
    "stall": ("the builder made no file change for 30+ calls (older records)", "scripts/wolfpack_hook.py"),
    "over_budget": ("a builder run went past its call budget", "BUDGET_TIMES in scripts/wolfpack_hook.py, SLICE_CRITERIA in scripts/wolfpack.py"),
    "permission": ("Claude Code asked the user for permission (not a Wolfpack rule)", "your Claude Code permission settings: allow rules, or auto mode"),
    "repeat": ("the same tool call ran again with no file change", "skills/wolfpack/playbooks/build.md"),
    "agent_block": ("an agent ended without its required output", "agents/<agent>.md (Report)"),
    "continued": ("a builder step was split into a continuation step", "agents/builder.md (rule 8), SLICE_CRITERIA in scripts/wolfpack.py"),
    "resume_fallback": ("a resume could not reach the agent; a new one started", "resume_hint in scripts/wolfpack.py"),
    "user_needed": ("the work waited for the user's answer", "scripts/wplib/tasks.py (the task's Decisions)"),
    "fix_steps": ("a check or a review sent the work back for a fix", "skills/wolfpack/playbooks/build.md, tests.md"),
    "rereviews": ("a review had to run again", "agents/verifier.md, skills/wolfpack/playbooks/fix.md"),
    "stop_held": ("the Stop gate held the lead with work unproven", "skills/wolfpack/SKILL.md (the loop)"),
    "warn": ("a convention rule warned", "policy/default-policy.json"),
    "ask_approved": ("the user approved a rule that asked (a possible false alarm)", "policy/default-policy.json"),
    "weighed": ("the work cost more than planned; the lead weighed a bar", "skills/wolfpack/SKILL.md (Proportion), PROPORTION_AT and CHAIN_AT in scripts/wolfpack.py"),
    "issue": ("a hook or the CLI reported an error", ".wolfpack/state/logs/issues.jsonl, scripts/"),
}
EVENTS = {"stall": "stall", "repeat": "repeat", "agent_block": "agent_block", "step_continued": "continued",
          "resume_fallback": "resume_fallback", "slice_await": "user_needed", "stop_gate": "stop_held",
          "warn": "warn", "ask_approved": "ask_approved", "rule_weighed": "weighed", "over_budget": "over_budget",
          "permission_prompt": "permission"}
SLICE_ID = re.compile(r"^(S-\d+)\b")
HEAVY = 2.0      # a run above this many times the median of its role and mode
SHOWN = 30       # notes, and proposals, in the report (its template allows 120 lines)
HINT_AT = 5      # `slice done` mentions the report from this many new signals


def _example(kind, ev, task_of):
    if kind in ("stall", "repeat", "over_budget"):
        return task_of.get(ev.get("agent"), ev.get("agent_type") or "lead") + (f" {ev['tool']}" if ev.get("tool") else "")
    if kind == "agent_block":  # with why it was held
        why = f" ({', '.join(ev['kinds'])})" if ev.get("kinds") else ""
        return f"{ev.get('agent', '?')} {ev.get('task') or ''}".strip() + why
    if kind == "continued":
        return f"{ev.get('task')} ({ev.get('why')})"
    if kind == "warn":  # with the place of a lead write (`.md · docs/`), never the file name
        return f"{ev.get('rule', '?')}: {ev['where']}" if ev.get("where") else ev.get("rule", "?")
    if kind == "permission":
        return ev.get("tool") or "?"
    if kind == "ask_approved":  # the command's form, never its arguments (policy.shape)
        rules = ",".join(ev.get("rules") or []) or "?"
        return f"{rules}: `{ev['shape']}`" if ev.get("shape") else rules
    return ev.get("task") or ev.get("slice") or "?"


def recent_events(project, since=None):
    """Events after the last `wp feedback reset`, on or after `since`. The reset is in both event files: its place
    decides within a file (timestamps have whole seconds), its time where the other file has none."""
    start = max(filter(None, (since, last_reset(project))), default="")
    parts = []
    for path in (project.events, project.local_events):
        evs = list(store.read_jsonl(path))
        cut = max((i for i, e in enumerate(evs) if e.get("event") == "feedback_reset"), default=-1) + 1
        parts.append([e for e in evs[cut:] if str(e.get("ts", "")) >= start])
    return list(heapq.merge(*parts, key=lambda e: str(e.get("ts", ""))))


def collect(project, since=None):
    """{kind: {"count": n, "examples": Counter}} for every signal seen (on or after `since`, YYYY-MM-DD)."""
    task_of = {r["agent"]: r["task"] for r in store.read_jsonl(project.state / "runs.jsonl")
               if r.get("agent") and r.get("task")}
    out = {}

    def add(kind, example):
        s = out.setdefault(kind, {"count": 0, "examples": Counter()})
        s["count"] += 1
        s["examples"][example] += 1

    events = recent_events(project, since)
    since = max(filter(None, (since, last_reset(project))), default=None)  # runs, issues and steps go by time
    for ev in events:
        kind = EVENTS.get(ev.get("event"))
        if not kind:
            continue
        if kind == "stop_held" and ev.get("decision") not in ("block", None):
            continue
        add(kind, _example(kind, ev, task_of))
    for issue in store.all_issues(project):
        if not since or str(issue.get("ts", "")) >= since:
            add("issue", issue.get("source", "?"))
    for sid, snap in sorted(store.load_ledger(project).get("slices", {}).items()):
        for step in snap.get("steps", []):
            if since and str(step.get("created", "")) < since:
                continue
            if step.get("mode") == "fix" and step.get("extra") and not step.get("asked"):
                add("fix_steps", sid)
            if step.get("rereview"):
                add("rereviews", f"{sid} {step.get('mode')}")
    return out


def heavy_runs(project, since=None):
    """Runs that cost more than HEAVY times the median of their role and mode (groups of 3 runs or more),
    with where the cost came from: calls, the largest context, the most used tools, images read, and the
    checks that failed in that slice. Names only, never commands or file paths."""
    groups = {}
    for rec in runs.latest(project):
        if rec.get("role") == "lead" or (since and str(rec.get("ts", "")) < since):
            continue
        total = runs.cost(rec)[0]
        groups.setdefault(f"{rec.get('role')}/{rec.get('mode') or '-'}", []).append((total, rec))
    slices = store.load_ledger(project).get("slices", {})
    out = []
    for name, items in groups.items():
        if len(items) < 3:
            continue
        mid = statistics.median(t for t, _ in items)
        out += [(t / mid, f"{rec.get('task') or rec.get('run')} {name}: ${t:.2f} (median ${mid:.2f})"
                 + _source(rec, slices))
                for t, rec in items if mid and t > HEAVY * mid]
    return [line for _, line in sorted(out, reverse=True)[:5]]


def _source(rec, slices):
    """`; 212 calls, context up to 180k, tools Read 90 Bash 70 Edit 20, 14 images; failed: test, lens:design`."""
    parts = []
    if rec.get("calls"):
        parts.append(f"{rec['calls']} calls")
    if rec.get("peak_context"):
        parts.append(f"context up to {int(rec['peak_context']) // 1000}k")
    if rec.get("tools"):
        top = sorted(rec["tools"].items(), key=lambda kv: -kv[1])[:3]
        parts.append("tools " + " ".join(f"{k} {v}" for k, v in top))
    if rec.get("image_reads"):
        parts.append(f"{rec['image_reads']} images read")
    m = SLICE_ID.match(str(rec.get("task") or ""))
    sid = m.group(1) if m else ""
    fixed = Counter(c for step in (slices.get(sid) or {}).get("steps", []) for c in step.get("for", []))
    if fixed:
        parts.append(f"fixes in {sid} for " + ", ".join(f"{c} ×{n}" if n > 1 else c for c, n in fixed.most_common(3)))
    return ("; " + ", ".join(parts)) if parts else ""


def texts(project, kind, since=None):
    found = [ev.get("text", "") for ev in recent_events(project, since) if ev.get("event") == kind]
    return list(dict.fromkeys(found))


def reset(project):
    """Mark the start of the next report in both event files."""
    store.event(project, "feedback_reset")
    store.append_jsonl(project.local_events, {"ts": store.now(), "event": "feedback_reset"})


def keep_notes(project):
    """Commit the notes and proposals that only the local events or feedback.md have: 0.2.1 kept them in a file
    that git ignores, so a new clone has them in the report alone, and the next report would drop them."""
    try:
        report = fm.split((project.wp / "feedback.md").read_text(encoding="utf-8"))[1]
    except OSError:
        report = ""
    for title, kind in (("Your notes", "feedback_note"), ("Proposals", "feedback_proposal")):
        have = {e.get("text") for e in store.read_jsonl(project.events) if e.get("event") == kind}
        shown = [l[2:].strip() for l in (forms.section(report, title) or "").splitlines() if l.startswith("- ")]
        for text in dict.fromkeys([*shown, *texts(project, kind)]):
            if text and text not in have:
                store.event(project, kind, text=text)


def last_reset(project):
    """When `wp feedback reset` ran last (a timestamp), or None. The report starts there; nothing is deleted."""
    return max((e.get("ts", "") for e in store.all_events(project) if e.get("event") == "feedback_reset"),
               default=None)


def new_signals(project):
    """Signals the events recorded since the last `wp feedback` report (all of them when there is none)."""
    evs = store.all_events(project)
    last = max((e.get("ts", "") for e in evs if e.get("event") == "feedback_report"), default="")
    return sum(1 for e in evs if EVENTS.get(e.get("event")) and e.get("ts", "") > last
               and not (e.get("event") == "stop_gate" and e.get("decision") not in ("block", None)))


def cost_by_slice(project, since=None):
    """{slice: estimated $} of the agent runs on its tasks (the lead's own cost is per session, not per slice)."""
    out = Counter()
    for rec in runs.latest(project):
        m = SLICE_ID.match(str(rec.get("task") or ""))  # `S-027-3`, also `S-027-review-…`
        if rec.get("role") == "lead" or not m or (since and str(rec.get("ts", "")) < since):
            continue
        out[m.group(1)] += runs.cost(rec)[0]
    return out


def user_waits(project, since=None):
    """(times, hours) the work waited for the user: each `slice await` until its `slice resume`."""
    opened, n, hours = {}, 0, 0.0
    for ev in recent_events(project, since):
        if ev.get("event") == "slice_await":
            opened[ev.get("slice")] = ev.get("ts", "")
        elif ev.get("event") == "slice_resume" and ev.get("slice") in opened:
            start = opened.pop(ev["slice"])
            try:
                hours += (datetime.fromisoformat(ev["ts"]) - datetime.fromisoformat(start)).total_seconds() / 3600
                n += 1
            except (KeyError, ValueError):
                pass
    return n, hours


def _newest(items):
    """The items as a list, the oldest first. Says how many it leaves out (not as an item: keep_notes reads those)."""
    out = [f"- {t}" for t in items[-SHOWN:]]
    if len(items) > SHOWN:
        out.insert(0, f"The oldest {len(items) - SHOWN} are not shown; they are in .wolfpack/state/events.jsonl.")
    return "\n".join(out)


def render(project, since=None, today=""):
    found = collect(project, since)
    rows = sorted(found.items(), key=lambda kv: -kv[1]["count"])
    lines = []
    for kind, s in rows:
        what, where = SIGNALS[kind]
        ex = ", ".join(f"{e} ×{n}" if n > 1 else e for e, n in s["examples"].most_common(3))
        lines.append(f"- {what}: {s['count']} ({ex}) → look at: {where}")
    heavy = heavy_runs(project, max(filter(None, (since, last_reset(project))), default=None))
    notes = texts(project, "feedback_note", since)
    proposals = texts(project, "feedback_proposal", since)
    n_slices = len(store.load_ledger(project).get("slices", {}))
    cutoff = max(filter(None, (since, last_reset(project))), default=None)
    costs = cost_by_slice(project, cutoff)
    waits, hours = user_waits(project, since)
    summary = (f"{sum(s['count'] for s in found.values())} friction signals of {len(found)} kinds over {n_slices} "
               f"slices{' since ' + since if since else ''}{' since the last reset' if last_reset(project) else ''}. "
               "Most frequent first.")
    if costs:
        summary += (f"\nAgent runs cost about ${sum(costs.values()):.2f} (estimate from list prices); most: "
                    + ", ".join(f"{s} ${c:.2f}" for s, c in costs.most_common(3)) + ".")
    if waits:
        summary += f"\nThe work waited for the user {waits} times, {hours:.1f} hours in all."
    text = forms.instantiate("feedback", {
        "summary": summary,
        "friction": "\n".join(lines) or "None recorded.",
        "heavy": "\n".join(f"- {h}" for h in heavy) or "None (or fewer than 3 runs per role).",
        "notes": _newest(notes) or "None (`wp feedback add \"<text>\"`).",
        "proposals": _newest(proposals) or "None (`/wolfpack:feedback` judges the report).",
    }, log=f"{today} wolfpack: report written by `wp feedback`.")
    return text
