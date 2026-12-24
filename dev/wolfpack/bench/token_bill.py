#!/usr/bin/env python3
"""Token bill: what a plugin costs in context, measured from its files.

Usage:
  bench/token_bill.py [plugin-dir] [--budgets FILE] [--json FILE] [--no-budget]

Default plugin-dir: plugins/wolfpack. Default budgets: bench/budgets.json.
Exit 1 when a budget is broken (unless --no-budget). Python 3.11+ stdlib only.

What it measures:
  passive   what every session pays: listed skill descriptions (model-invocable skills),
            agent descriptions, command descriptions. Truncated the way Claude Code
            truncates them (description + when_to_use, at most 1,536 chars).
  bodies    line counts of the router SKILL.md, playbooks and pack INDEX files, which
            are paid only when read; agent body chars, paid at every agent start.
  hooks     handler count per event.
  digest    SessionStart output for fixture projects, when the hook script exists.
  tasks     the start load of an agent: its body plus a sample task that `wolfpack.py next` writes for
            a UI slice in the webapp fixture (SPEC.md §1.1, S5), when the CLI has `next`.

Tokens are estimated as ceil(chars / 4). The estimate is for budgets and trends, not billing.
"""
import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

DEV = Path(__file__).resolve().parent.parent
REPO = DEV.parent.parent
LISTING_DESC_CAP = 1536  # Claude Code cuts description + when_to_use here
LISTING_OVERHEAD = 8     # "- name: " style framing per listed entry, rough


def tokens(chars):
    return math.ceil(chars / 4)


# --- frontmatter ---------------------------------------------------------------

def _scalar(value):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    low = value.lower()
    if low in ("true", "yes"):
        return True
    if low in ("false", "no"):
        return False
    if value.startswith("[") and value.endswith("]"):
        return [_scalar(v) for v in value[1:-1].split(",") if v.strip()]
    return value


def parse_frontmatter(text):
    """Return (fields, body). Handles the YAML subset used in skill and agent files:
    scalars, quoted strings, inline lists, block lists and folded/literal blocks."""
    if not text.startswith("---"):
        return {}, text
    lines = text.splitlines()
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        return {}, text
    fields, key, block, items = {}, None, None, None
    for line in lines[1:end]:
        if block is not None:
            if line.startswith((" ", "\t")) or not line.strip():
                block.append(line.strip())
                continue
            fields[key] = (" " if style == ">" else "\n").join(block).strip()
            block = None
        if items is not None:
            if line.lstrip().startswith("- "):
                items.append(_scalar(line.lstrip()[2:]))
                continue
            fields[key] = items
            items = None
        if ":" not in line or line.startswith((" ", "\t")):
            continue
        key, _, value = line.partition(":")
        key, value = key.strip(), value.strip()
        if value in (">", "|", ">-", "|-", ">+", "|+"):
            block, style = [], value[0]
        elif value == "":
            items = []
        else:
            fields[key] = _scalar(value)
    if block is not None:
        fields[key] = (" " if style == ">" else "\n").join(block).strip()
    if items is not None:
        fields[key] = items
    body = "\n".join(lines[end + 1:])
    return fields, body


def read_md(path):
    return parse_frontmatter(path.read_text(encoding="utf-8"))


# --- measurements --------------------------------------------------------------

def listed_chars(fields, name):
    desc = str(fields.get("description", "") or "")
    when = str(fields.get("when_to_use", "") or "")
    text = (desc + (" " + when if when else ""))[:LISTING_DESC_CAP]
    return len(name) + len(text) + LISTING_OVERHEAD


def measure_passive(plugin):
    entries = []
    for skill in sorted((plugin / "skills").glob("*/SKILL.md")):
        fields, _ = read_md(skill)
        name = str(fields.get("name") or skill.parent.name)
        listed = fields.get("disable-model-invocation") is not True
        chars = listed_chars(fields, name) if listed else 0
        entries.append({"kind": "skill", "name": name, "listed": listed, "chars": chars,
                        "desc_chars": len(str(fields.get("description", "") or ""))})
    for agent in sorted((plugin / "agents").glob("*.md")):
        fields, _ = read_md(agent)
        name = str(fields.get("name") or agent.stem)
        entries.append({"kind": "agent", "name": name, "listed": True,
                        "chars": listed_chars(fields, name),
                        "desc_chars": len(str(fields.get("description", "") or ""))})
    for cmd in sorted((plugin / "commands").glob("**/*.md")):
        fields, _ = read_md(cmd)
        name = cmd.stem
        listed = fields.get("disable-model-invocation") is not True
        entries.append({"kind": "command", "name": name, "listed": listed,
                        "chars": listed_chars(fields, name) if listed else 0,
                        "desc_chars": len(str(fields.get("description", "") or ""))})
    total = sum(e["chars"] for e in entries)
    return {"entries": entries, "chars": total, "tokens": tokens(total)}


def line_count(path):
    return len(path.read_text(encoding="utf-8").splitlines())


def measure_bodies(plugin):
    out = {"skills": {}, "playbooks": {}, "pack_index": {}, "preloads": {}, "agents": {}}
    out["skill_chars"] = {}
    for skill in sorted((plugin / "skills").glob("*/SKILL.md")):
        out["skills"][skill.parent.name] = line_count(skill)
        fields, body = read_md(skill)
        if fields.get("disable-model-invocation") is not True:
            out["skill_chars"][skill.parent.name] = len(body.strip())
    for pb in sorted((plugin / "skills").glob("*/playbooks/*.md")):
        out["playbooks"][pb.stem] = line_count(pb)
    for idx in sorted((plugin / "skills").glob("*/packs/*/INDEX.md")):
        out["pack_index"][idx.parent.name] = line_count(idx)
    # An agent's body is its system prompt: paid (or read from cache) at every agent start.
    for agent in sorted((plugin / "agents").glob("*.md")):
        _, body = read_md(agent)
        out["agents"][agent.stem] = len(body.strip())
    # Skills preloaded into agents cost their full body on every agent start.
    skill_bodies = {}
    for skill in (plugin / "skills").glob("*/SKILL.md"):
        fields, _ = read_md(skill)
        skill_bodies[str(fields.get("name") or skill.parent.name)] = len(skill.read_text(encoding="utf-8"))
    for agent in sorted((plugin / "agents").glob("*.md")):
        fields, _ = read_md(agent)
        pre = fields.get("skills") or []
        if isinstance(pre, str):
            pre = [pre]
        chars = sum(skill_bodies.get(str(s), 0) for s in pre)
        if chars:
            out["preloads"][agent.stem] = {"skills": pre, "chars": chars, "tokens": tokens(chars)}
    return out


def measure_hooks(plugin):
    path = plugin / "hooks" / "hooks.json"
    if not path.exists():
        return {"events": {}, "handlers": 0}
    data = json.loads(path.read_text(encoding="utf-8"))
    events = {}
    for event, groups in (data.get("hooks") or {}).items():
        events[event] = sum(len(g.get("hooks", [])) for g in groups)
    return {"events": events, "handlers": sum(events.values())}


def fixture_state(path):
    """initialized: has .wolfpack/; empty: nothing but placeholders; else uninitialized."""
    if (path / ".wolfpack").exists():
        return "initialized"
    real = [p for p in path.iterdir() if p.name not in (".gitkeep", ".git", ".claude")]
    return "uninitialized" if real else "empty"


def measure_digest(plugin, fixtures):
    """Run the SessionStart hook against fixture projects. Skipped until the hook exists."""
    script = plugin / "scripts" / "wolfpack_hook.py"
    if not script.exists():
        return {"status": "pending: scripts/wolfpack_hook.py not built yet", "cases": {}}
    cases = {}
    for fixture in sorted(p for p in fixtures.iterdir() if p.is_dir() and not p.name.startswith(".")):
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / fixture.name
            shutil.copytree(fixture, proj)
            env = dict(os.environ, CLAUDE_PROJECT_DIR=str(proj), CLAUDE_PLUGIN_ROOT=str(plugin),
                       CLAUDE_PLUGIN_DATA=str(Path(tmp) / "data"))
            payload = json.dumps({"hook_event_name": "SessionStart", "source": "startup",
                                  "cwd": str(proj), "session_id": "token-bill"})
            run = subprocess.run([sys.executable, str(script), "SessionStart"], input=payload,
                                 capture_output=True, text=True, cwd=proj, env=env, timeout=30)
            cases[fixture.name] = {"chars": len(run.stdout), "exit": run.returncode,
                                   "state": fixture_state(fixture)}
            if fixture_state(fixture) == "uninitialized":
                # The same project after `wolfpack.py init`: the digest every session in it pays.
                subprocess.run([sys.executable, str(plugin / "scripts" / "wolfpack.py"), "--project", str(proj), "init"],
                               capture_output=True, text=True, env=env, timeout=30)
                run = subprocess.run([sys.executable, str(script), "SessionStart"], input=payload,
                                     capture_output=True, text=True, cwd=proj, env=env, timeout=30)
                cases[fixture.name + "+init"] = {"chars": len(run.stdout), "exit": run.returncode,
                                                 "state": "initialized"}
    return {"status": "measured", "cases": cases}


SAMPLE_PROFILE_ROWS = ("design", "accessibility", "security", "privacy")


def measure_tasks(plugin, fixtures):
    """Write sample tasks with the real CLI: a UI slice touching auth and personal data, with those
    disciplines at `light`, in a copy of the webapp fixture. {task: chars} plus each agent's start load."""
    cli = plugin / "scripts" / "wolfpack.py"
    if not cli.exists() or "def cmd_next" not in cli.read_text(encoding="utf-8") or not (fixtures / "webapp").is_dir():
        return {"status": "pending: no `next` command or no webapp fixture", "tasks": {}, "start": {}}
    sys.path.insert(0, str(plugin / "scripts"))
    from wplib import forms  # noqa: E402  (the plugin's own templates)
    with tempfile.TemporaryDirectory() as tmp:
        proj = Path(tmp) / "webapp"
        shutil.copytree(fixtures / "webapp", proj)
        env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE_")}
        env["CLAUDE_PLUGIN_DATA"] = str(Path(tmp) / "data")

        def wp(*args):
            run = subprocess.run([sys.executable, str(cli), "--project", str(proj), *args], capture_output=True,
                                 text=True, env=env, timeout=120)
            if run.returncode != 0:
                raise RuntimeError(f"wolfpack.py {' '.join(args)}: {run.stdout}{run.stderr}")
            return run.stdout
        wp("init")
        prof = proj / ".wolfpack" / "profile.md"
        text = prof.read_text(encoding="utf-8")
        for d in SAMPLE_PROFILE_ROWS:
            text = text.replace(f"| {d} | none |", f"| {d} | light |")
        prof.write_text(text, encoding="utf-8")
        wp("slice", "new", "--title", "Sign in and see my saved cart", "--objective",
           "A returning shopper signs in with an email link and sees the cart they left.",
           "--criterion", "A sign-in form asks for an email and sends a link",
           "--criterion", "After the link, the cart shows the saved items",
           "--criterion", "Errors say in text what went wrong", "--touches", "ui,auth,personal-data",
           "--check", "unit: npm test", "--start")
        wp("next")
        (proj / "prototypes" / "S-001").mkdir(parents=True)
        (proj / "prototypes" / "S-001" / "a.html").write_text("<p>concept</p>", encoding="utf-8")
        wp("decide", "--design", "--slice", "S-001", "--class", "directional", "--title", "Concept A",
           "--decision", "Concept A", "--why", "The user picked it")
        report = forms.instantiate("report", {"id": "S-001-1"}, log="2026-12-17 builder: done.")
        (proj / ".wolfpack" / "reports" / "S-001-1.md").write_text(report, encoding="utf-8")
        wp("next")
        sizes = {p.stem: len(p.read_text(encoding="utf-8")) for p in sorted((proj / ".wolfpack" / "tasks").glob("*.md"))}
        lines = {p.stem: line_count(p) for p in sorted((proj / ".wolfpack" / "tasks").glob("*.md"))}
    bodies = {a.stem: len(read_md(a)[1].strip()) for a in (plugin / "agents").glob("*.md")}
    start = {"builder": bodies.get("builder", 0) + max(sizes.values(), default=0)} if sizes else {}
    return {"status": "measured", "tasks": sizes, "lines": lines, "start": start}


# --- budgets -------------------------------------------------------------------

def check_budgets(bill, budgets):
    breaches = []

    def over(label, value, limit):
        if limit is not None and value > limit:
            breaches.append(f"{label}: {value} > {limit}")

    passive = bill["passive"]
    over("passive tokens", passive["tokens"], budgets.get("passive_tokens"))
    over("listed chars (skills + agents)", passive["chars"], budgets.get("passive_chars"))
    listed_skills = [e for e in passive["entries"] if e["kind"] == "skill" and e["listed"]]
    over("model-invocable skills", len(listed_skills), budgets.get("max_listed_skills"))
    for e in passive["entries"]:
        limit = budgets.get("skill_desc_chars") if e["kind"] == "skill" else budgets.get("agent_desc_chars")
        if e["listed"]:
            over(f"{e['kind']} '{e['name']}' description chars", e["desc_chars"], limit)
    over("agents", sum(1 for e in passive["entries"] if e["kind"] == "agent"), budgets.get("max_agents"))
    bodies = bill["bodies"]
    for name, n in bodies["skills"].items():
        over(f"SKILL.md '{name}' lines", n, budgets.get("skill_body_lines"))
    for name, n in bodies.get("skill_chars", {}).items():
        over(f"listed SKILL.md '{name}' body chars", n, budgets.get("skill_body_chars"))
    for name, n in bodies["playbooks"].items():
        over(f"playbook '{name}' lines", n, budgets.get("playbook_lines"))
    for name, n in bodies["pack_index"].items():
        over(f"pack INDEX '{name}' lines", n, budgets.get("pack_index_lines"))
    limits = budgets.get("agent_body_chars") or {}
    for name, n in bodies["agents"].items():
        over(f"agent '{name}' body chars", n, limits.get(name, limits.get("default")))
    if bodies["preloads"] and budgets.get("allow_preloads") is False:
        breaches.append("agents preload skills: " + ", ".join(sorted(bodies["preloads"])))
    over("hook handlers", bill["hooks"]["handlers"], budgets.get("max_hook_handlers"))
    tasks = bill.get("tasks") or {}
    for name, n in (tasks.get("lines") or {}).items():
        over(f"sample task '{name}' lines", n, budgets.get("task_lines"))
    for role, n in (tasks.get("start") or {}).items():
        over(f"agent start load '{role}' (body + task) chars", n, budgets.get("agent_start_chars"))
    for name, case in bill["digest"]["cases"].items():
        limit = budgets.get({"initialized": "digest_chars", "empty": "digest_chars_empty",
                             "uninitialized": "digest_chars_uninitialized"}[case["state"]])
        over(f"digest '{name}' chars", case["chars"], limit)
    return breaches


# --- report --------------------------------------------------------------------

def render(bill, breaches):
    p = bill["passive"]
    out = [f"Token bill: {bill['plugin']}", "",
           f"Passive (every session): {p['chars']} chars ≈ {p['tokens']} tokens"]
    for e in p["entries"]:
        state = "listed" if e["listed"] else "hidden"
        out.append(f"  {e['kind']:<7} {e['name']:<28} {state:<6} {e['chars']:>6} chars")
    b = bill["bodies"]
    if b["preloads"]:
        total = sum(v["tokens"] for v in b["preloads"].values())
        out += ["", f"Skill preloads into agents (paid per agent start): ≈ {total} tokens total"]
        for name, v in b["preloads"].items():
            out.append(f"  {name:<28} ≈ {v['tokens']:>6} tokens ({', '.join(map(str, v['skills']))})")
    for title, key in (("Agent bodies (chars, paid at every agent start)", "agents"),
                       ("SKILL.md bodies (lines)", "skills"), ("Playbooks (lines)", "playbooks"),
                       ("Pack INDEX (lines)", "pack_index")):
        if b[key]:
            out += ["", title] + [f"  {k:<28} {v:>6}" for k, v in b[key].items()]
    h = bill["hooks"]
    out += ["", f"Hook handlers: {h['handlers']}"] + [f"  {k:<28} {v:>6}" for k, v in h["events"].items()]
    tk = bill.get("tasks") or {}
    if tk:
        out += ["", f"Sample tasks: {tk['status']}"]
        out += [f"  {k:<28} {v:>6} chars, {tk['lines'][k]} lines" for k, v in tk["tasks"].items()]
        out += [f"  start load {k:<17} {v:>6} chars (body + largest task)" for k, v in tk["start"].items()]
    d = bill["digest"]
    out += ["", f"SessionStart digest: {d['status']}"]
    out += [f"  {k:<28} {v['chars']:>6} chars (exit {v['exit']})" for k, v in d["cases"].items()]
    out += [""]
    if breaches is None:
        out.append("Budgets: not checked")
    elif breaches:
        out.append(f"Budgets: {len(breaches)} broken")
        out += [f"  ✘ {b}" for b in breaches]
    else:
        out.append("Budgets: all within limits")
    return "\n".join(out)


def build_bill(plugin, fixtures):
    return {"plugin": str(plugin), "passive": measure_passive(plugin), "bodies": measure_bodies(plugin),
            "hooks": measure_hooks(plugin), "digest": measure_digest(plugin, fixtures),
            "tasks": measure_tasks(plugin, fixtures)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("plugin", nargs="?", default=str(REPO / "plugins" / "wolfpack"))
    ap.add_argument("--budgets", default=str(DEV / "bench" / "budgets.json"))
    ap.add_argument("--fixtures", default=str(DEV / "fixtures"))
    ap.add_argument("--json", dest="json_out")
    ap.add_argument("--no-budget", action="store_true")
    args = ap.parse_args(argv)

    plugin = Path(args.plugin).resolve()
    if not (plugin / ".claude-plugin" / "plugin.json").exists():
        print(f"not a plugin directory: {plugin}", file=sys.stderr)
        return 2
    fixtures = Path(args.fixtures)
    bill = build_bill(plugin, fixtures if fixtures.is_dir() else Path(tempfile.mkdtemp()))
    breaches = None if args.no_budget else check_budgets(
        bill, json.loads(Path(args.budgets).read_text(encoding="utf-8")))
    bill["breaches"] = breaches
    print(render(bill, breaches))
    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(bill, indent=2) + "\n", encoding="utf-8")
    return 1 if breaches else 0


if __name__ == "__main__":
    sys.exit(main())
