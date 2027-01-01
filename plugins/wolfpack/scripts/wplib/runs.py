"""Run statistics: what each run cost, read from Claude Code transcripts (spec §12).

Stop records the main thread (role `lead`) and SubagentStop records each Wolfpack agent run in
.wolfpack/state/runs.jsonl. A record is cumulative for its run, so `summary()` keeps the last
record per run. `wp stats` prints the summary.

Tokens come from the `usage` of each assistant message. Claude Code can log one message in several
lines (one per content block) with the same id; each message counts once, with its last usage.
`first_*` fields describe the first model call of the run: its context is the start load of an
agent, and its cache read shows whether the agent's fixed prefix was cached by an earlier run.
`long` holds the tokens of the calls whose prompt was over LONG_PROMPT, which some models price higher.

TODO(pilot): check the transcript fields against a live run; the field names below are the ones
Claude Code wrote in 2026-12 (`message.usage`, `message.model`, `tool_use` blocks).
"""
import json
import os
import re
from collections import Counter
from pathlib import Path

from . import store

USAGE = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
LONG_PROMPT = 100_000  # tokens, cache reads and writes included
ROUTER = "wolfpack"
IMAGE = re.compile(r"\.(png|jpe?g|gif|webp)$", re.I)  # a Read of one costs much more than text


def median(values):
    """The middle value. Not from the `statistics` module: some small Python installations leave it out."""
    values = sorted(values)
    half = len(values) // 2
    return values[half] if len(values) % 2 else (values[half - 1] + values[half]) / 2


def _skill_name(block):
    value = (block.get("input") or {}).get("skill") or (block.get("input") or {}).get("command") or ""
    return str(value).lstrip("/").split(":")[-1].strip()


def _named(tokens):
    return {"input": tokens["input_tokens"], "output": tokens["output_tokens"],
            "cache_read": tokens["cache_read_input_tokens"], "cache_write": tokens["cache_creation_input_tokens"]}


def parse(path, max_bytes=50_000_000):
    """Totals for one transcript file, or None when it cannot be read."""
    try:
        path = Path(os.path.expanduser(str(path)))
        if path.stat().st_size > max_bytes:
            return None
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except (OSError, TypeError):
        return None
    messages, order, models, reads, router, tools = {}, [], [], [], False, Counter()
    for line in lines:
        if '"assistant"' not in line:
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        msg = obj.get("message") if isinstance(obj, dict) else None
        if obj.get("type") != "assistant" or not isinstance(msg, dict):
            continue
        key = msg.get("id") or f"line-{len(order)}"
        if key not in messages:
            order.append(key)
        if isinstance(msg.get("usage"), dict):
            messages[key] = msg["usage"]
        else:
            messages.setdefault(key, {})
        if msg.get("model") and msg["model"] != "<synthetic>":
            models.append(msg["model"])
        for block in msg.get("content") or []:
            if not isinstance(block, dict) or block.get("type") != "tool_use":
                continue
            tools[str(block.get("name") or "?")[:40]] += 1
            if block.get("name") == "Skill" and _skill_name(block) == ROUTER:
                router = True
            elif block.get("name") == "Read":
                reads.append(str((block.get("input") or {}).get("file_path", "")))
    totals, long = {k: 0 for k in USAGE}, {k: 0 for k in USAGE}
    peak, first = 0, None
    for key in order:
        usage = messages.get(key) or {}
        context = sum(int(usage.get(k) or 0) for k in USAGE if k != "output_tokens")
        for k in USAGE:
            totals[k] += int(usage.get(k) or 0)
            long[k] += int(usage.get(k) or 0) if context > LONG_PROMPT else 0
        peak = max(peak, context)
        if first is None and usage:
            first = {"context": context, "cache_read": int(usage.get("cache_read_input_tokens") or 0)}
    return {"model": models[-1] if models else None, "calls": len(order),
            **_named(totals), **({"long": _named(long)} if any(long.values()) else {}),
            "peak_context": peak, "first_context": (first or {}).get("context", 0),
            "first_cache_read": (first or {}).get("cache_read", 0), "router_loaded": router, "reads": reads,
            "tools": dict(tools.most_common(8)), "image_reads": sum(1 for r in reads if IMAGE.search(r))}


# $ per million tokens: (input, output, cache read). From platform.claude.com/docs/en/about-claude/pricing
# (read 2026-12-31). Newest first in each family: a version that is not listed costs as the newest of its family.
# TODO(pilot): cache writes are taken as 1.25x input (5-minute cache). Refresh this table when prices change.
PRICES = {"claude-fable-5-2": (8.0, 40.0, 0.20), "claude-fable-5-1": (10.0, 50.0, 0.25),
          "claude-opus-5-6": (4.0, 20.0, 0.20), "claude-opus-5-5": (4.0, 20.0, 0.20),
          "claude-sonnet-5-6": (2.0, 10.0, 0.10), "claude-sonnet-5-5": (2.0, 10.0, 0.10),
          "claude-haiku-5-5": (0.10, 0.50, 0.01), "claude-haiku-4-5": (1.0, 5.0, 0.10)}
LONG_FACTOR = {"claude-haiku-5-5": 5}  # every price of a call whose prompt is over LONG_PROMPT tokens
ASSUMED = "claude-sonnet-5-6"  # the agents' default model


def price_key(model):
    """(the row of PRICES for a model, whether it is a guess)."""
    key = next((k for k in PRICES if model.startswith(k)), None)
    if key:
        return key, False
    family = next((k for k in PRICES if k.split("-")[1] in model), None)
    return family or ASSUMED, True


def cost(rec):
    """(estimated $ of a run, whether the price was assumed). Cache reads are cheap, so raw token totals
    overstate cost; this weights each kind by its price."""
    key, assumed = price_key(str(rec.get("model") or ""))
    inp, out, read = PRICES[key]

    def price(t):
        return (int(t.get("input") or 0) * inp + int(t.get("cache_write") or 0) * inp * 1.25
                + int(t.get("cache_read") or 0) * read + int(t.get("output") or 0) * out) / 1e6
    # `long` is part of the totals; a record from before 0.5.2 has none
    return price(rec) + (LONG_FACTOR.get(key, 1) - 1) * price(rec.get("long") or {}), assumed


def record(project, role, transcript, run_id, **extra):
    """Append one cumulative record for a run. Returns the parsed totals (or None)."""
    totals = parse(transcript) if transcript else None
    if totals is None:
        return None
    rec = {"ts": store.now(), "role": role, "run": run_id or "unknown",
           **{k: v for k, v in totals.items() if k != "reads"}, **extra}
    store.append_jsonl(project.state / "runs.jsonl", rec)
    return totals


def agent_of(project, task):
    """The agent ID of the last run that worked on `task` (recorded by SubagentStop), or None."""
    found = None
    for rec in store.read_jsonl(project.state / "runs.jsonl"):
        if rec.get("task") == task and rec.get("agent"):
            found = rec["agent"]
    return found


def latest(project):
    """The last record of each run (records are cumulative)."""
    last = {}
    for rec in store.read_jsonl(project.state / "runs.jsonl"):
        last[(rec.get("role"), rec.get("run"))] = rec
    return list(last.values())


def summary(project):
    """{role: {runs, input, output, cache_read, cache_write, peak_context, first_context, ...}}."""
    out = {}
    for rec in latest(project):
        role = rec.get("role") or "unknown"
        if rec.get("mode"):
            role = f"{role}/{rec['mode']}"
        s = out.setdefault(role, {"runs": 0, "input": 0, "output": 0, "cache_read": 0, "cache_write": 0,
                                  "peak_context": 0, "first_context": [], "first_cache_read": [],
                                  "router_loaded": 0, "models": set()})
        s["runs"] += 1
        for k in ("input", "output", "cache_read", "cache_write"):
            s[k] += int(rec.get(k) or 0)
        s["peak_context"] = max(s["peak_context"], int(rec.get("peak_context") or 0))
        s["first_context"].append(int(rec.get("first_context") or 0))
        s["first_cache_read"].append(int(rec.get("first_cache_read") or 0))
        s["router_loaded"] += 1 if rec.get("router_loaded") else 0
        if rec.get("model"):
            s["models"].add(rec["model"])
    for s in out.values():
        s["models"] = sorted(s["models"])
    return out
