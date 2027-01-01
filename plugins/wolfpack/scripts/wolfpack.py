#!/usr/bin/env python3
"""Wolfpack state CLI. The lead and the agents run it through Bash; hooks import the same library.

  init      create .wolfpack/ (mode: discover for an empty folder, build otherwise); --ci adds a PR workflow
  setup     set the project up, or bring .wolfpack/ to the installed version (adds only; safe to repeat)
  tools     what this project needs on this computer, and what is missing; installs nothing
  ci        what a pull request must pass: tests, the receipt chain, the profile, the templates
  status    where the work stands
  profile   the discipline matrix as the plugin reads it; --check lists what is wrong
  slice     new | start | amend | await | resume | done | drop | list | show   (--touches sets the steps)
  next      the next step of the active slice: writes its task file for an agent and reads the report
  research  a task file for the scout: one question, one research file
  check     run a slice's command checks and record receipts
  diff      the slice's change since it started (for reviews; uses a git that works in sandboxes)
  receipt   record a verifier review as a receipt (lens checks)
  waive     record the user's waiver of a check, in their words
  decide    record a decision | list | show | set   (index decisions.md + decisions/D-NNN.md)
  backlog   add | close | top | show              (index backlog.md + backlog/B-NNN.md)
  ids       the number range of this checkout, for sessions on parallel branches
  lint      check files against their templates
  memory    add | replace | remove | show   (--scope project|user)
  concept   add | remove | list            (concepts already explained to the user)
  seal      seal the product brief and switch to build mode
  migrate   bring state to the current schema; repair a damaged ledger
  chain     verify the receipt hash chain; --repair puts edited or removed receipts back from the git history
  merge     finish a merge of two branches in .wolfpack/, and say what does not fit together
  renumber  give a slice, decision or backlog item of this branch another number
  stats     tokens and cache per role, from the run records (Stop and SubagentStop hooks)
  live      what runs now and what it cost, as text; --page serves it as a page that updates itself, --stop ends it

Exit codes: 0 done, 1 refused (the message says why), 2 usage error.
"""
import sys

if sys.version_info < (3, 11):  # before the wplib imports; keep this file readable for older versions
    print(f"refused: Wolfpack needs Python 3.11 or newer, but this is {sys.version_info[0]}.{sys.version_info[1]}. "
          "Install a newer Python so that `python3` runs it, then restart Claude Code.")
    sys.exit(0 if "--soft" in sys.argv else 1)

try:
    import argparse
    import contextlib
    import hashlib
    import json
    import os
    import re
    import shutil
    import subprocess
    import time
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parent))

    from wplib import fm, forms, friction, gitfp, live, memory, merging, paths, profile, receipts, records, runs, store, tasks, tools, upgrade
except ImportError as exc:  # a Python without its whole standard library
    if __name__ != "__main__":
        raise  # the hook imports this file, and handles the error itself
    print(f"refused: Wolfpack cannot start with {sys.executable}: {exc}. This Python is not complete. "
          "Install a complete Python 3.11 or newer so that `python3` runs it, then restart Claude Code.")
    sys.exit(0 if "--soft" in sys.argv else 1)

PLACEHOLDERS = {".git", ".claude", ".gitkeep", ".DS_Store", ".wolfpack", ".idea", ".vscode"}
REQUIRED_BRIEF = ["Problem", "Users", "Platforms", "MVP scope"]
STATUSES = ["planned", "active", "awaiting-user", "done", "dropped"]
READ_ONLY = {"status", "tools", "stats", "live", "chain", "diff", "lint", "ci"}  # these run on state from a newer Wolfpack
OUTPUT_TAIL = 15
SLICE_CRITERIA = 5  # above this, `slice new` suggests a split (a size hint, not a rule)


class Refused(Exception):
    """A request the state does not allow. Exit 1 with the reason."""


def today():
    return store.now()[:10]


def say(*lines):
    try:
        for line in lines:
            print(line)
    except BrokenPipeError:
        no_reader()


def no_reader():
    """The reader of the output is gone (`… | head`). The work must still finish, so the rest goes nowhere."""
    os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())


# --- project helpers -----------------------------------------------------------

def project_of(args):
    return paths.Project(Path(args.project).resolve() if args.project else paths.find_project())


def need_init(project):
    if not project.initialized:
        raise Refused(f"no .wolfpack/ in {project.root}; run `wolfpack.py init` first")


def is_empty_project(root):
    return not any(p.name not in PLACEHOLDERS for p in Path(root).iterdir())


def slice_path(project, sid):
    return project.slices / f"{sid}.md"


def read_slice(project, sid):
    path = slice_path(project, sid)
    if not path.exists():
        raise Refused(f"no slice {sid}")
    fields, body = fm.split(path.read_text(encoding="utf-8"))
    return fields, body, path


def write_slice(path, fields, body):
    store.atomic_write(path, fm.join(fields, body, block_lists=("checks",)))


def set_status(project, sid, status, note=None):
    fields, body, path = read_slice(project, sid)
    fields["status"] = status
    write_slice(path, fields, forms.add_log(body, f"{today()} script: {note or status}."))


def slice_checks(fields, body=""):
    """The checks of a slice file: `- ...` lines in its `## Checks` section."""
    section = forms.section(body or "", "Checks")
    if section is not None:
        text = re.sub(r"<!--.*?-->", "", section, flags=re.S)
        raw = [l.strip()[2:].strip() for l in text.splitlines() if l.strip().startswith("- ")]
    else:
        raw = fields.get("checks") or []
        if isinstance(raw, str):
            raw = [raw]
    return [fm.parse_check(item) for item in raw]


def set_checks(body, checks):
    """Write the checks into the slice body's `## Checks` section."""
    lines = "".join(f"- {fm.format_check(c)}\n" for c in checks)
    m = re.search(r"^## Checks[^\n]*\n((?:<!--.*?-->\n)?)(.*?)(?=^## |\Z)", body, re.M | re.S)
    if not m:
        return body.rstrip("\n") + "\n\n## Checks\n" + lines
    return body[:m.start(2)] + lines + "\n" + body[m.end(2):]


def acceptance_of(body):
    """The slice's acceptance-test globs (`## Acceptance tests`)."""
    section = re.sub(r"<!--.*?-->", "", forms.section(body or "", "Acceptance tests") or "", flags=re.S)
    return [l.strip()[2:].strip() for l in section.splitlines() if l.strip().startswith("- ")]


def touches_of(fields):
    raw = fields.get("touches") or []
    return [raw] if isinstance(raw, str) else list(raw)


def first_greenfield(project, sid):
    """The first slice of a project that started from an idea (discover mode) gets an architecture step."""
    if sid != "S-001":
        return False
    first = next(iter(store.read_jsonl(project.events)), {})
    return first.get("event") == "init" and first.get("mode") == "discover"


def checks_hash(checks):
    return hashlib.sha256(json.dumps(checks, sort_keys=True).encode()).hexdigest()[:16]


def resolve_slice(project, sid):
    if sid:
        return sid
    active = store.load_ledger(project).get("active_slice")
    if not active:
        raise Refused("no active slice; name one")
    return active


# --- init / status ---------------------------------------------------------------

def cmd_init(args):
    project = project_of(args)
    here = Path.cwd().resolve()
    explicit = args.project or os.environ.get("CLAUDE_PROJECT_DIR")
    if not explicit and project.root != here and not project.initialized and is_empty_project(here):
        project = paths.Project(here)  # an empty folder is a new project, whatever repository holds it
    elif not explicit and project.root != here and not project.initialized:
        # A parent's .git (a dotfiles repo in $HOME, a monorepo) must not silently become the project.
        raise Refused(f"this folder is inside the git repository at {project.root}. Ask the user which one is "
                      f"the project, then run `wolfpack.py --project <it> init`: {project.root} (the whole repository) "
                      f"or {here} (this folder)")
    mode = args.mode
    if mode == "auto":
        mode = "discover" if is_empty_project(project.root) else "build"
    created = []
    for d in upgrade.DIRS:
        (project.wp / d).mkdir(parents=True, exist_ok=True)
    for name, kind in upgrade.FORMS.items():
        target = project.file(name)
        if not target.exists():
            log = None if forms.load(kind)[0].get("owner") == "script" else f"{today()} script: created by wp init."
            store.atomic_write(target, forms.instantiate(kind, log=log))
            created.append(name)
    for name in upgrade.FILES:
        target = project.file(name)
        if not target.exists():
            shutil.copyfile(paths.TEMPLATES / name, target)
            created.append(name)
    for name in upgrade.GIT_FILES:
        if not (project.wp / name).exists():
            shutil.copyfile(paths.TEMPLATES / name[1:], project.wp / name)
            created.append(name)
    if project.initialized:
        say(f"already initialized ({store.load_ledger(project)['mode']} mode)"
            + (f"; added missing: {', '.join(created)}" if created else ""))
        if args.ci:
            install_ci(project)
        return 0
    with store.ledger_tx(project) as ledger:
        ledger.update(mode=mode, created=store.now(), plugin_version=paths.plugin_version(),
                      setup_version=paths.plugin_version())
    store.event(project, "init", mode=mode)
    say(f"initialized .wolfpack/ in {mode} mode",
        "discover: writes outside .wolfpack/ and prototypes/ stay locked until the brief is sealed"
        if mode == "discover" else "build: next, run the adapt playbook to fill profile.md")
    if args.ci:
        install_ci(project)
    return 0


def cmd_setup(args):
    """`init` for a new project; for one that has .wolfpack/, add what the installed version expects."""
    project = project_of(args)
    if not project.initialized:
        return cmd_init(argparse.Namespace(project=args.project, mode="auto", ci=False))
    before, mine = upgrade.last_setup(store.load_ledger(project)), paths.plugin_version()
    if upgrade.old_line(project) and not args.convert:
        raise Refused(upgrade.OLD_NOTE)
    fixed = upgrade.convert(project) if upgrade.old_line(project) else []
    fixed += migrate(project)
    writes, added, left = upgrade.plan(project)
    upgrade.apply(project, writes)
    with store.ledger_tx(project) as ledger:
        ledger["setup_version"] = mine
    if project.root not in (Path.cwd().resolve(), *Path.cwd().resolve().parents):
        say(f"project: {project.root}")
    if fixed or added or before != mine:
        store.event(project, "setup", before=before, version=mine, added=added)
    say(f"Wolfpack {before or 'unknown'} -> {mine}" if before != mine else f"Wolfpack {mine}",
        *(f"fixed: {f}" for f in fixed), *(f"added: {a}" for a in added))
    if left:
        say("needs a judgement (nothing was changed for these):", *(f"  {l}" for l in left))
    elif not added:
        say(".wolfpack/ already follows this version")
    return 0


def cmd_tools(args):
    project = project_of(args)
    rows = tools.report(project)
    say(*(f"{status}: {name} ({detail})" for status, name, detail in rows))
    if all(status == "ok" for status, _, _ in rows):
        return 0
    config = tools.devcontainer(project)
    if config:
        say(f"dev container: {config}. Add there what you install, or a rebuild loses it")
    elif tools.in_container():
        say("this is a container, and the project has no .devcontainer: a rebuild loses what you install. Tell the user")
    say("Nothing was installed. Show the user the list and ask before you install (adapt playbook, Tools)")
    return 0


CI_WORKFLOW = """# Written by `wolfpack.py init --ci` (Wolfpack {version}). Edit it freely: `init --ci` never overwrites it.
# It runs the copy of the Wolfpack CLI in .wolfpack/ci/ (`init --ci` refreshes that copy).
# Make it count: in the branch rules, require the `wolfpack` check and pin it to GitHub Actions as its source;
# a skipped required job counts as passed. Add a CODEOWNERS line so a change to the files that decide CI needs
# a person's review:  /.github/  /.wolfpack/ci/  @<you>
name: wolfpack
on:
  pull_request:
jobs:
  wolfpack:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      # TODO: install what the profile's test command needs here (for example `npm ci`).
      - name: Tests, receipt chain, profile and templates
        run: python3 .wolfpack/ci/scripts/wolfpack.py --project . ci
"""


def install_ci(project):
    """A pull-request workflow, and a copy of the CLI it runs (CI has no Claude Code plugin folder)."""
    root = paths.PLUGIN_ROOT
    target = project.wp / "ci"
    if target.exists():
        shutil.rmtree(target)
    for rel in ("scripts/wolfpack.py", ".claude-plugin/plugin.json", *(
            p.relative_to(root).as_posix() for pattern in ("scripts/wplib/*.py", "templates/*",
                                                         "skills/wolfpack/packs/*/INDEX.md")
            for p in sorted(root.glob(pattern)) if p.is_file())):
        (target / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / rel, target / rel)
    workflow = project.root / ".github" / "workflows" / "wolfpack.yml"
    if workflow.exists():
        say(f"kept {workflow.relative_to(project.root)} (it exists); refreshed .wolfpack/ci/")
    else:
        store.atomic_write(workflow, CI_WORKFLOW.replace("{version}", paths.plugin_version()))
        say(f"wrote {workflow.relative_to(project.root)} and .wolfpack/ci/; commit both. Add the dependency install "
            "step the test command needs (see the TODO in the workflow).",
            "Then tell the user two settings only they can make: require the `wolfpack` check in the branch rules, "
            "pinned to GitHub Actions (a skipped job counts as passed), and add `/.github/ /.wolfpack/ci/ @<owner>` "
            "to .github/CODEOWNERS so a change to CI needs their review.")
    store.event(project, "init_ci")


def cmd_ci(args):
    """What a pull request must pass. GitHub reads `::error::` and `::warning::` lines as annotations."""
    project = project_of(args)
    need_init(project)
    errors, warnings = [], []
    ok, problem = receipts.verify_chain(project)
    if not ok:
        errors.append(f"receipt chain broken: {problem}")
    prof = profile.read(project)
    if prof is None:
        errors.append("no .wolfpack/profile.md")
    else:
        perrs, _ = profile.problems(prof)
        errors += [f"profile: {e}" for e in perrs]
    for path in sorted(project.wp.rglob("*.md")):
        parts = path.relative_to(project.wp).parts
        if parts[0] in ("state", "ci"):
            continue
        text = path.read_text(encoding="utf-8")
        if fm.split(text)[0].get("type"):
            rel = path.relative_to(project.root).as_posix()
            errors += [f"{rel}: {pr}" for pr in forms.check(text, rel)]
    test = (prof or {"commands": {}})["commands"].get("test")
    if not test:
        warnings.append("the profile has no test command; nothing was tested")
    else:
        say(f"$ {test}")
        try:
            run = subprocess.run(test, shell=True, cwd=project.root, timeout=args.timeout)
            if run.returncode != 0:
                errors.append(f"tests failed: `{test}` exited {run.returncode}")
        except subprocess.TimeoutExpired:
            errors.append(f"tests timed out after {args.timeout}s: `{test}`")
    errors += [f"{p.relative_to(project.root).as_posix()} has conflict markers" for p in sorted(project.state.glob("*.json*"))
               if merging.conflicted(p)]
    twice = merging.doubles(project)
    if twice:
        warnings.append("made on more than one branch, so their records are mixed: " + ", ".join(sorted(twice)))
    warnings += merging.differences(project)
    ledger = store.load_ledger(project)
    if ledger.get("active_slice"):
        warnings.append(f"slice {ledger['active_slice']} is still open: this change is not done by Wolfpack's checks")
    say(*(f"::error::{e}" for e in errors), *(f"::warning::{w}" for w in warnings))
    say("wolfpack ci: " + ("failed" if errors else "passed") + f" ({len(errors)} errors, {len(warnings)} warnings)")
    return 1 if errors else 0


def last_decisions(project, n):
    return [f"{r['id']} · {r['title']}" for r in records.decision_rows(project)][-n:]


def build_status(project):
    ledger = store.load_ledger(project)
    out = {"mode": ledger["mode"], "brief_sealed": bool(ledger["brief_hash"]),
           "active_slice": ledger["active_slice"], "parallel": ledger.get("parallel", []),
           "open_questions": ledger["open_questions"], "last_decisions": last_decisions(project, 3)}
    sid = ledger["active_slice"]
    if sid and sid in ledger["slices"]:
        snap = ledger["slices"][sid]
        fp = gitfp.fingerprint(project.root)
        out["outstanding"] = receipts.outstanding(project, sid, snap["checks"], fp)
        out["verify_rounds"] = snap.get("verify_rounds", 0)
        out["base"] = snap.get("base")
        fields, _, _ = read_slice(project, sid)
        out["active_title"] = fields.get("title")
        out["active_status"] = fields.get("status")
        out["steps"] = [{k: s.get(k) for k in ("task", "role", "mode", "status")} for s in snap.get("steps", [])]
    out["issues"] = len(store.all_issues(project))
    return out


def timeline(project, sid=None):
    """Per step of a slice: when its task was written, what its agent runs cost, and where it stands."""
    ledger = store.load_ledger(project)
    sid = sid or ledger["active_slice"] or next(
        (e.get("slice") for e in reversed(list(store.read_jsonl(project.events))) if e.get("event") == "slice_start"), None)
    snap = ledger["slices"].get(sid) if sid else None
    if not snap:
        raise Refused("no slice with steps to show; name one: `status --timeline S-NNN`")
    written = {e["task"]: e["ts"] for e in store.read_jsonl(project.events) if e.get("event") == "task_written"}
    used = {}
    for rec in runs.latest(project):
        if rec.get("task"):
            u = used.setdefault(rec["task"], {"runs": 0, "calls": 0, "tokens": 0})
            u["runs"] += 1
            u["calls"] += int(rec.get("calls") or 0)
            u["tokens"] += sum(int(rec.get(k) or 0) for k in ("input", "output", "cache_read", "cache_write"))
    say(f"{sid} · started {str(snap.get('started') or '?')[:16]}",
        "task        step                   written           runs  calls   tokens  state")
    for s in snap.get("steps", []):
        u = used.get(s["task"], {})
        say(f"{s['task']:<11} {s['role'] + '/' + s['mode']:<22} {written.get(s['task'], '-')[:16]:<17} "
            f"{u.get('runs', 0):>4} {u.get('calls', 0):>6} {u.get('tokens', 0):>8}  {s['status']}")
    say("calls: model calls of the agent runs on that task (from .wolfpack/state/runs.jsonl); a step with many "
        "calls is where the time went")
    return 0


def cmd_status(args):
    project = project_of(args)
    if args.soft and not project.initialized:
        say(f"Wolfpack is not set up in {project.root} (no .wolfpack/).")
        return 0
    need_init(project)
    if args.timeline:
        return timeline(project, args.timeline if args.timeline is not True else None)
    if upgrade.newer_state(project) and not args.json:
        say(upgrade.newer_note(project) + ".")
    st = build_status(project)
    if args.json:
        print(json.dumps(st, indent=2))
        return 0
    say(f"mode: {st['mode']} · brief: {'sealed' if st['brief_sealed'] else 'not sealed'}")
    if st["active_slice"]:
        left = st.get("outstanding", [])
        say(f"slice: {st['active_slice']} {st.get('active_title', '')} [{st.get('active_status')}] "
            f"· verify rounds {st.get('verify_rounds', 0)} · base {(st.get('base') or '')[:12] or 'none (no commit yet)'}",
            "checks left: " + (", ".join(receipts.label(o) for o in left) if left else "none"))
        if st.get("steps"):
            say("steps: " + " · ".join(f"{s['task']} {s['role']}/{s['mode']} {s['status']}" for s in st["steps"]))
    else:
        say("slice: none active")
    if st.get("parallel"):
        say("in parallel: " + ", ".join(st["parallel"]) + " (name the slice in each command for it)")
    for q in st["open_questions"]:
        say(f"open question ({q['slice']}): {q['question']}")
    if st["last_decisions"]:
        say("recent decisions: " + " | ".join(st["last_decisions"]))
    if st["issues"]:
        say(f"harness issues logged: {st['issues']}")
    ok, problem = receipts.verify_chain(project)
    if not ok:
        say(f"receipt chain: BROKEN ({problem}); `wp chain --repair`")
    say(*merging.differences(project))
    return 0


# --- slices -----------------------------------------------------------------------

def cmd_slice_new(args):
    project = project_of(args)
    need_init(project)
    checks = [fm.parse_check(c) for c in args.check]
    touches = sorted({t.strip() for raw in args.touches for t in raw.split(",") if t.strip()})
    unknown = [t for t in touches if t not in tasks.TOUCHES]
    if unknown:
        raise Refused(f"unknown --touches {', '.join(unknown)}; known: {', '.join(tasks.TOUCHES)}. A small change "
                      "(text, a typo, config) needs no tag: leave --touches out and the slice gets only the code step")
    args.discipline = sorted(set(args.discipline) | set(tasks.disciplines_for(touches)))
    extra = [c["lens"] for c in checks if "lens" in c and profile.depth(project, c["lens"]) != "full"]
    if extra and project.file("profile.md").exists() and not args.review_reason:
        raise Refused(f"lens:{', lens:'.join(extra)}: not `full` in the profile, so the self-check covers it and an "
                      "independent review is extra cost. Drop it, or pass --review-reason \"<the user's words or the risk>\"")
    added = []
    for d in args.discipline:  # the matrix decides the review, not memory
        if profile.depth(project, d) == "full" and not any(c.get("lens") == d for c in checks):
            checks.append({"name": f"lens:{d}", "lens": d})
            added.append(f"lens:{d}")
    sid = records.next_id(project, "S", project.slices)
    if "ui" in touches and not any("artifact" in c for c in checks):
        checks.insert(0, fm.parse_check(f"artifact:{tasks.artifact_path(sid)}"))
        added.append(f"artifact:{tasks.artifact_path(sid)}")
    test_cmd = (profile.read(project) or {"commands": {}})["commands"].get("test")
    if test_cmd and not any("run" in c for c in checks):
        checks.insert(0, {"name": "test", "run": test_cmd})
        added.append(f"test: {test_cmd}")
    text = forms.instantiate("slice", {"id": sid, "title": args.title, "objective": args.objective or "Pending"},
                             fields={"disciplines": args.discipline, "touches": touches},
                             log=f"{today()} script: created by wp slice new.")
    fields, body = fm.split(text)
    body = set_checks(body, checks)
    if args.write:
        body = body.replace("## Write scope\n", "## Write scope\n" + "".join(f"- {w}\n" for w in args.write), 1)
    if args.acceptance:
        body = body.replace("## Acceptance tests\n", "## Acceptance tests\n"
                            + "".join(f"- {a}\n" for a in args.acceptance), 1)
    if args.criterion:
        body = body.replace("## Acceptance criteria\nPending", "## Acceptance criteria\n"
                            + "\n".join(f"- {c}" for c in args.criterion), 1)
    write_slice(slice_path(project, sid), fields, body)
    store.event(project, "slice_new", slice=sid, title=args.title)
    say(f"created {sid}: {args.title} ({len(checks)} checks) → .wolfpack/slices/{sid}.md")
    size = len(args.criterion)
    if size > SLICE_CRITERIA:
        say(f"note: {size} acceptance criteria. A builder usually finishes {SLICE_CRITERIA} or fewer in one run; "
            "split the rest into another slice if they can ship on their own. If it stays one slice, the builder "
            "ends `partial` and `wp next` continues it.")
    if added:
        say(f"added {', '.join(added)}: from the profile (full disciplines, the test command) and the touches")
    if args.start:  # one call instead of new + edit + start
        return cmd_slice_start(argparse.Namespace(**{**vars(args), "id": sid, "switch": False, "parallel": False}))
    return 0


def cmd_slice_start(args):
    project = project_of(args)
    need_init(project)
    fields, body, path = read_slice(project, args.id)
    if fields.get("status") in ("done", "dropped"):
        raise Refused(f"{args.id} is {fields['status']}")
    checks = slice_checks(fields, body)
    if not checks:
        raise Refused(f"{args.id} has no checks; add at least one before starting")
    with store.ledger_tx(project) as ledger:
        current = ledger["active_slice"]
        if args.parallel and current and current != args.id:
            return start_parallel(project, ledger, args, fields, body, path, checks)
        if current and current != args.id:
            if not args.switch:
                raise Refused(f"{current} is active; finish it, pass --switch to park it as planned, or pass "
                              "--parallel to run both (each needs a `## Write scope` that does not overlap)")
            set_status(project, current, "planned", note=f"parked; {args.id} started")
            store.event(project, "slice_parked", slice=current)
        snap = ledger["slices"].get(args.id) or {"verify_rounds": 0, "failures": {}}
        snap.update(checks=checks, checks_hash=checks_hash(checks), started=store.now(),
                    start_fp=gitfp.fingerprint(project.root))
        if not snap.get("steps"):
            snap["steps"] = tasks.number(snap, args.id, tasks.plan(touches_of(fields), checks,
                                                                    first_greenfield(project, args.id),
                                                                    bool(acceptance_of(body))))
        snap.setdefault("base", gitfp.head(project.root))  # what a reviewer diffs against; kept on restart
        ledger["slices"][args.id] = snap
        ledger["active_slice"] = args.id
    fields["status"] = "active"
    write_slice(path, fields, forms.add_log(body, f"{today()} script: started; checks frozen."))
    store.event(project, "slice_start", slice=args.id, checks=[c["name"] for c in checks])
    say(f"{args.id} active · checks: {', '.join(c['name'] for c in checks)}")
    return 0


def glob_root(glob):
    """The fixed folder part of a glob: `src/auth/**` → `src/auth`; `*.css` → `` (anywhere)."""
    head = re.split(r"[*?\[]", glob, 1)[0]
    return head.rstrip("/") if any(ch in glob for ch in "*?[") else glob.rstrip("/")


def scopes_overlap(a, b):
    """True when two write scopes can touch the same file (conservative: a glob with no fixed folder overlaps all)."""
    for x in a:
        for y in b:
            rx, ry = glob_root(x), glob_root(y)
            if not rx or not ry or rx == ry or rx.startswith(ry + "/") or ry.startswith(rx + "/"):
                return True
    return False


def active_slices(ledger):
    """The active slice and the ones running in parallel with it."""
    return [s for s in [ledger.get("active_slice"), *ledger.get("parallel", [])] if s]


def write_scope(project, sid):
    return tasks.slice_parts(project, sid)["write"]


def start_parallel(project, ledger, args, fields, body, path, checks):
    """Start a slice next to the active one(s): every write scope set and none overlapping. Checks without
    inputs bind to their slice's write scope, so one slice's edits do not make the other's receipts stale."""
    mine = tasks.slice_parts(project, args.id)["write"]
    if not mine:
        raise Refused(f"{args.id} has no `## Write scope`; a parallel slice needs one (`slice new --write`)")
    for other in active_slices(ledger):
        theirs = write_scope(project, other)
        if not theirs:
            raise Refused(f"{other} has no `## Write scope`, so a parallel slice could touch its files; finish it, "
                          "or give it one and `slice amend` it")
        if scopes_overlap(mine, theirs):
            raise Refused(f"the write scopes of {args.id} ({', '.join(mine)}) and {other} ({', '.join(theirs)}) "
                          "overlap; run them one after the other")
    for sid in [*active_slices(ledger), args.id]:
        snap = ledger["slices"].get(sid) or {"verify_rounds": 0, "failures": {}}
        scope = mine if sid == args.id else write_scope(project, sid)
        base = checks if sid == args.id else snap.get("checks", [])
        scoped = [{**c, "inputs": scope} if "run" in c and not c.get("inputs") else c for c in base]
        snap.update(checks=scoped, checks_hash=checks_hash(scoped), scope=scope)
        if sid != args.id:  # the Stop gate of a slice with a scope measures change inside the scope only
            snap["gate"] = {**(snap.get("gate") or {}), "last_allowed_fp": "scope:" + gitfp.files_digest(project.root, scope)}
        ledger["slices"][sid] = snap
    snap = ledger["slices"][args.id]
    snap.update(started=store.now(), start_fp="scope:" + gitfp.files_digest(project.root, mine))
    if not snap.get("steps"):
        snap["steps"] = tasks.number(snap, args.id, tasks.plan(touches_of(fields), snap["checks"],
                                                                first_greenfield(project, args.id),
                                                                bool(acceptance_of(body))))
    snap.setdefault("base", gitfp.head(project.root))
    ledger.setdefault("parallel", [])
    if args.id not in ledger["parallel"]:
        ledger["parallel"].append(args.id)
    fields["status"] = "active"
    write_slice(path, fields, forms.add_log(body, f"{today()} script: started in parallel with "
                                                  f"{ledger['active_slice']}; checks frozen."))
    store.event(project, "slice_start", slice=args.id, checks=[c["name"] for c in checks], parallel=True)
    say(f"{args.id} active in parallel with {', '.join(s for s in active_slices(ledger) if s != args.id)} · checks: "
        f"{', '.join(c['name'] for c in checks)}; command checks bind to the write scope. Name the slice in every "
        f"command for it (`wp next {args.id}`, `wp check {args.id}`, `wp slice done {args.id}`).")
    return 0


def slice_fp(project, snap, whole=None):
    """What counts as this slice's code: its write scope when it runs in parallel, else the whole work."""
    if snap.get("scope"):
        return "scope:" + gitfp.files_digest(project.root, snap["scope"])
    return whole or gitfp.fingerprint(project.root)


def leave_active(ledger, sid):
    """A slice stops being active: the next parallel one, if any, becomes the active slice."""
    ledger["parallel"] = [s for s in ledger.get("parallel", []) if s != sid]
    if ledger["active_slice"] == sid:
        ledger["active_slice"] = ledger["parallel"].pop(0) if ledger["parallel"] else None


def cmd_slice_amend(args):
    project = project_of(args)
    need_init(project)
    fields, body, _ = read_slice(project, args.id)
    checks = slice_checks(fields, body)
    with store.ledger_tx(project) as ledger:
        snap = ledger["slices"].get(args.id)
        if not snap:
            raise Refused(f"{args.id} was never started; edit the file and start it")
        before = {c["name"]: c for c in snap["checks"]}
        after = {c["name"]: c for c in checks}
        removed = sorted(set(before) - set(after))
        added = sorted(set(after) - set(before))
        changed = sorted(n for n in set(before) & set(after) if before[n] != after[n])
        snap.update(checks=checks, checks_hash=checks_hash(checks))
        snap["steps"] = tasks.replan(snap, args.id, touches_of(fields), checks, first_greenfield(project, args.id),
                                     bool(acceptance_of(body)))
    store.event(project, "slice_amend", slice=args.id, removed=removed, added=added, changed=changed,
                reason=args.reason)
    say(f"{args.id} checks amended ({args.reason})",
        f"removed: {', '.join(removed) or 'none'} · added: {', '.join(added) or 'none'} · "
        f"changed: {', '.join(changed) or 'none'}")
    if removed or changed:
        say("report removed or changed checks to the user in the hand-off")
    return 0


def cmd_slice_await(args):
    project = project_of(args)
    need_init(project)
    sid = resolve_slice(project, args.id)
    snap = store.load_ledger(project)["slices"].get(sid) or {}
    unrun = []
    if snap.get("checks"):
        fp = gitfp.fingerprint(project.root)
        if slice_fp(project, snap, fp) != snap.get("start_fp"):
            # The code changed: the user should hear the real check results with the question.
            unrun = [o["check"] for o in receipts.outstanding(project, sid, snap["checks"], fp)
                     if o["verdict"] == "MISSING" and not o["check"].startswith("lens:")]
    if unrun and not args.unchecked:
        raise Refused(f"the code changed and {', '.join(unrun)} never ran on it; run `check` first and put the "
                      "result in your question, or pass --unchecked \"<why the checks cannot run>\"")
    set_status(project, sid, "awaiting-user", note="awaiting the user")
    entry = {"slice": sid, "question": args.question, "ts": store.now()}
    if unrun:
        entry["unchecked"] = {"checks": unrun, "why": args.unchecked}
    with store.ledger_tx(project) as ledger:
        ledger["open_questions"].append(entry)
    store.event(project, "slice_await", slice=sid, question=args.question, **({"unchecked": unrun} if unrun else {}))
    say(f"{sid} awaiting the user; the stop gate is off until `slice resume {sid}`")
    return 0


def cmd_slice_resume(args):
    project = project_of(args)
    need_init(project)
    sid = resolve_slice(project, args.id)
    set_status(project, sid, "active", note="resumed")
    with store.ledger_tx(project) as ledger:
        ledger["open_questions"] = [q for q in ledger["open_questions"] if q["slice"] != sid]
        if sid not in ledger.get("parallel", []):  # a parallel slice stays parallel; the active one stays active
            ledger["active_slice"] = sid
        snap = ledger["slices"].get(sid)
        if snap:  # the user answered: a fresh budget for the new direction
            snap.update(verify_rounds=0, failures={}, gate={}, start_fp=slice_fp(project, snap))
    store.event(project, "slice_resume", slice=sid)
    say(f"{sid} active again")
    return 0


def cmd_slice_done(args):
    project = project_of(args)
    need_init(project)
    sid = resolve_slice(project, args.id)
    ledger = store.load_ledger(project)
    snap = ledger["slices"].get(sid)
    if not snap:
        raise Refused(f"{sid} was never started")
    left = receipts.outstanding(project, sid, snap["checks"], gitfp.fingerprint(project.root))
    if left:
        raise Refused(f"{sid} is not done; checks without a CLEAR receipt on the current code: "
                      + ", ".join(receipts.label(o) for o in left))
    set_status(project, sid, "done")
    with store.ledger_tx(project) as ledger:
        leave_active(ledger, sid)
        ledger["open_questions"] = [q for q in ledger["open_questions"] if q["slice"] != sid]
    store.event(project, "slice_done", slice=sid)
    say(f"{sid} done. Give the hand-off, then suggest a new thread for the next slice: the next one starts "
        "from the digest with a small context.")
    for name, pinned, live, why in sources_behind(project):
        say(f"note: {name} is pinned at {pinned} but the live version is {live}: the code may follow an old "
            f"{name}. Bring it up with the user; `wp source pin {name} {live}` once the code follows it."
            if live else f"note: cannot check the live version of {name} ({why}); it is pinned at {pinned}")
    signals = friction.new_signals(project)
    if signals >= friction.HINT_AT:
        say(f"note: Wolfpack recorded {signals} places where its agents got stuck. Tell the user once: "
            "`/wolfpack:feedback` judges them and proposes changes to Wolfpack.")
    if args.commit:
        return commit_slice(project, sid, snap, args.type)
    return 0


COMMIT_TYPES = ("feat", "fix", "docs", "style", "refactor", "perf", "test", "build", "ci", "chore")


def commit_slice(project, sid, snap, kind=None):
    """`slice done --commit`: stage the slice's own files and commit them with a Conventional Commit message.
    Never stages the profile's `never-commit` paths. The slice is already done if the commit fails."""
    if not gitfp.is_git(project.root):
        raise Refused("not a git repository; nothing to commit")
    parts = tasks.slice_parts(project, sid)
    commands = (profile.read(project) or {"commands": {}})["commands"]
    never = [g.strip() for g in (commands.get("never-commit") or "").split(",") if g.strip()]
    own = parts["write"] + parts["acceptance"] + [tasks.artifact_path(sid) + "**", tasks.architecture_path(sid)]
    changed = changed_since(project, snap.get("base"))
    files = [f for f in changed if not parts["write"] or any(gitfp._match(f, g) for g in own)]
    skipped = sorted(set(changed) - set(files))
    blocked = [f for f in files if any(gitfp._match(f, g) for g in never)]
    files = [f for f in files if f not in blocked]
    try:
        records_changed = gitfp._git(project.root, "status", "--porcelain", "--", ".wolfpack").decode()
    except RuntimeError:
        records_changed = ""
    if not files and not records_changed.strip():
        say("nothing to commit for this slice")
        return 0
    kind = kind or ("fix" if parts["title"].lower().startswith("fix") or any(
        s["mode"] == "fix" for s in snap.get("steps", []) if not s.get("extra")) else "feat")
    title = parts["title"][:1].lower() + parts["title"][1:]
    message = f"{kind}: {title}\n\nSlice {sid}. Checks: {', '.join(c['name'] for c in snap['checks'])}."
    try:
        if files:
            gitfp._git(project.root, "add", "--", *files)
        gitfp._git(project.root, "add", "--", ".wolfpack")
        gitfp._git(project.root, "commit", "-q", "-m", message)
    except RuntimeError as exc:
        raise Refused(f"{sid} is done, but the commit failed: {exc}. Commit by hand.")
    store.event(project, "slice_commit", slice=sid, files=files, skipped=skipped, never=blocked)
    say(f"committed {len(files)} file(s) and the slice's records: {kind}: {title}")
    if blocked:
        say("not staged (never-commit in the profile): " + ", ".join(blocked))
    if skipped:
        say("left out (outside the slice's write scope; another slice's or the user's): " + ", ".join(skipped[:10]))
    return 0


def cmd_slice_drop(args):
    project = project_of(args)
    need_init(project)
    set_status(project, args.id, "dropped", note=f"dropped: {args.reason}")
    with store.ledger_tx(project) as ledger:
        leave_active(ledger, args.id)
        ledger["open_questions"] = [q for q in ledger["open_questions"] if q["slice"] != args.id]
    store.event(project, "slice_drop", slice=args.id, reason=args.reason)
    say(f"{args.id} dropped ({args.reason})")
    return 0


def cmd_slice_list(args):
    project = project_of(args)
    need_init(project)
    for path in sorted(project.slices.glob("S-*.md")):
        fields, _ = fm.split(path.read_text(encoding="utf-8"))
        say(f"{fields.get('id', path.stem)}  {fields.get('status', '?'):<13} {fields.get('title', '')}")
    return 0


def cmd_slice_show(args):
    project = project_of(args)
    need_init(project)
    _, _, path = read_slice(project, args.id)
    sys.stdout.write(path.read_text(encoding="utf-8"))
    return 0


# --- checks and receipts ------------------------------------------------------------

def failure_print(output):
    """A stable fingerprint of a failure: the tail, with numbers and hex removed (timings, ports, addresses)."""
    lines = [l.strip() for l in output.splitlines() if l.strip()][-30:]
    norm = re.sub(r"0x[0-9a-f]+|\d+", "#", "\n".join(lines), flags=re.I)
    return hashlib.sha256(norm.encode()).hexdigest()[:12]


SLOW_CHECK = 60  # TODO(pilot): seconds; a check slower than this without `[inputs: …]` gets a note; a guess


def run_check(project, sid, check, timeout):
    log = project.logs / f"{store.now().replace(':', '')}-{sid}-{re.sub(r'[^A-Za-z0-9_.-]', '_', check['name'])}.log"
    try:
        run = subprocess.run(check["run"], shell=True, cwd=project.root, capture_output=True, text=True,
                             timeout=timeout, errors="replace")
        output, code = run.stdout + run.stderr, run.returncode
        verdict = "CLEAR" if code == 0 else ("INCONCLUSIVE" if code in (126, 127) else "BLOCK")
        reason = {126: "command not executable", 127: "command not found"}.get(code)
    except subprocess.TimeoutExpired as exc:
        parts = [x.decode(errors="replace") if isinstance(x, bytes) else (x or "") for x in (exc.stdout, exc.stderr)]
        output = "".join(parts)
        code, verdict, reason = None, "INCONCLUSIVE", f"timed out after {timeout}s"
    store.atomic_write(log, f"$ {check['run']}\n(exit {code})\n\n{output}")
    return {"verdict": verdict, "exit_code": code, "reason": reason, "output": output,
            "log": str(log.relative_to(project.wp))}


DESIGN_LINK = re.compile(r"https://claude\.(?:ai|com)/(?:code/)?artifact/[A-Za-z0-9_-]+")


def design_link(project, sid):
    """The Claude Design canvas a design step names in prototypes/<slice>/index.md or spec.md, or None."""
    for name in ("index.md", "spec.md"):
        try:
            m = DESIGN_LINK.search((project.root / tasks.artifact_path(sid) / name).read_text(encoding="utf-8"))
        except OSError:
            continue
        if m:
            return m.group(0)
    return None


def design_decision(project, sid, area="design"):
    """The last accepted decision of this area (design, tests) recorded for this slice, or None."""
    found = None
    for row in records.decision_rows(project):
        path = records.decision_file(project, row["id"])
        if row["slice"] == sid and row["status"] == "accepted" and path \
                and fm.split(path.read_text(encoding="utf-8"))[0].get("area") == area:
            found = row["id"]
    return found


def artifact_check(project, sid, check):
    """`artifact:<path>`: the design output exists and the user's pick is recorded. Runs no command."""
    path = project.root / check["artifact"]
    exists = path.is_file() or (path.is_dir() and any(path.iterdir()))
    did = design_decision(project, sid)
    spec = path / "spec.md" if path.is_dir() else None
    spec_problems = []
    if spec is not None and exists:  # a design folder carries its machine-readable spec (the code step reads it)
        rel = spec.relative_to(project.root).as_posix()
        spec_problems = ([f"no {rel} (the design spec)"] if not spec.exists() else
                         [f"{rel}: {p}" for p in forms.check(spec.read_text(encoding="utf-8"), rel, kind="design-spec")])
    reason = None if exists and did and not spec_problems else "; ".join(
        ([] if exists else [f"nothing at {check['artifact']}"]) + spec_problems +
        ([] if did else [f"no design decision for {sid} (record the user's pick: `decide --design --slice {sid}`)"]))
    output = reason or f"{check['artifact']} exists; design decision {did}"
    log = project.logs / f"{store.now().replace(':', '')}-{sid}-artifact.log"
    store.atomic_write(log, output + "\n")
    return {"verdict": "BLOCK" if reason else "CLEAR", "exit_code": None, "reason": reason, "output": output,
            "log": str(log.relative_to(project.wp))}


def cmd_diff(args):
    project = project_of(args)
    need_init(project)
    base = args.base
    if not base:
        sid = resolve_slice(project, args.id)
        snap = store.load_ledger(project)["slices"].get(sid)
        if not snap:
            raise Refused(f"{sid} was never started, so it has no base; pass --base <commit>")
        base = snap.get("base")
    if not gitfp.is_git(project.root):
        raise Refused("not a git repository; review the files the slice lists instead")
    if args.since_review:
        return diff_since_review(project, resolve_slice(project, args.id), args.since_review, args.stat)
    scope = ["--", ".", gitfp.EXCLUDE]
    try:
        if base:
            stat = gitfp._git(project.root, "diff", "--stat", base, *scope).decode(errors="replace")
            body = b"" if args.stat else gitfp._git(project.root, "diff", base, *scope)
        else:
            stat, body = "no commit when the slice started: every file below is new\n", b""
        new = gitfp._git(project.root, "ls-files", "--others", "--exclude-standard", "-z", *scope).decode()
    except RuntimeError as exc:
        raise Refused(f"git failed: {exc}")
    say(f"base {base or 'none'} .. working tree (excluding .wolfpack/)")
    sys.stdout.write(stat)
    untracked = [f for f in new.split("\0") if f]
    if untracked:
        say("new files, not in the diff (read them): " + ", ".join(untracked))
    if body:
        sys.stdout.write("\n" + body.decode(errors="replace"))
    return 0


def diff_since_review(project, sid, lens, stat_only):
    """The change since the last review of this lens: what a re-review needs to read."""
    lens = lens.removeprefix("lens:")
    tree = None
    for record in receipts.read(project):
        if record.get("slice") == sid and record.get("check") == f"lens:{lens}" and record.get("tree"):
            tree = record["tree"]
    now = gitfp.snapshot(project.root)
    if not tree or not now:
        raise Refused(f"no recorded snapshot of the last {lens} review on {sid}; read the whole change "
                      f"(`diff {sid}`)")
    try:
        stat = gitfp._git(project.root, "diff", "--stat", tree, now, "--", ".", gitfp.EXCLUDE).decode(errors="replace")
        body = b"" if stat_only else gitfp._git(project.root, "diff", tree, now, "--", ".", gitfp.EXCLUDE)
    except RuntimeError as exc:
        raise Refused(f"git failed: {exc}")
    say(f"since the last {lens} review of {sid} .. working tree (excluding .wolfpack/)")
    sys.stdout.write(stat or "no change since that review\n")
    if body:
        sys.stdout.write("\n" + body.decode(errors="replace"))
    return 0


def changed_since(project, base):
    scope = ["--", ".", gitfp.EXCLUDE]
    try:
        names = gitfp._git(project.root, "diff", "--name-only", base, *scope).decode() if base else ""
        names += "\n" + gitfp._git(project.root, "ls-files", "--others", "--exclude-standard", *scope).decode()
    except (RuntimeError, OSError, subprocess.TimeoutExpired):
        return []
    return [n for n in names.splitlines() if n.strip()]


def note_triggers(project, snap):
    """A slice that touches a path trigger of a `full` discipline needs that lens; say so (never block)."""
    prof = profile.read(project)
    if not prof or not prof["triggers"] or not gitfp.is_git(project.root):
        return
    lenses = {c.get("lens") for c in snap["checks"]}
    for d, files in sorted(profile.triggered(prof, changed_since(project, snap.get("base"))).items()):
        row = prof["rows"].get(d)
        if row and row["depth"] == "full" and d not in lenses:
            say(f"note: the change touches {', '.join(files[:3])} (path trigger → {d}, full) but the slice has no "
                f"lens:{d}; add it to the slice file and run `slice amend <id> --reason \"path trigger\"`")


def cmd_profile(args):
    project = project_of(args)
    need_init(project)
    prof = profile.read(project)
    if prof is None:
        raise Refused("no .wolfpack/profile.md; run `init`")
    errors, warnings = profile.problems(prof)
    if not args.check:
        cmds = ", ".join(f"{k}: {v}" for k, v in prof["commands"].items() if v) or "none set"
        say(f"commands: {cmds}")
        for d in profile.DEPTHS[2:0:-1]:
            names = [f"{n} ({r['scope']})" if r["scope"] and d == "full" else n
                     for n, r in sorted(prof["rows"].items()) if r["depth"] == d]
            say(f"{d}: {', '.join(names) or 'none'}")
        if prof["triggers"]:
            say("path triggers: " + ", ".join(f"{g} → {d}" for d, g in prof["triggers"]))
    say(*(f"error: {e}" for e in errors), *(f"warning: {w}" for w in warnings))
    if args.check and not errors and not warnings:
        say("profile OK")
    return 1 if args.check and errors else 0


def cmd_check(args):
    project = project_of(args)
    need_init(project)
    sid = resolve_slice(project, args.id)
    ledger = store.load_ledger(project)
    snap = ledger["slices"].get(sid)
    if not snap:
        raise Refused(f"{sid} was never started; `slice start {sid}` freezes its checks first")
    selected = [c for c in snap["checks"] if not args.only or c["name"] in args.only]
    if args.only and len(selected) != len(set(args.only)):
        raise Refused("unknown check name; known: " + ", ".join(c["name"] for c in snap["checks"]))
    results, slow = {}, []
    for check in selected:
        if "lens" in check:
            continue
        started = time.monotonic()
        results[check["name"]] = (artifact_check(project, sid, check) if "artifact" in check
                                  else run_check(project, sid, check, args.timeout))
        if "run" in check and not check.get("inputs") and time.monotonic() - started > SLOW_CHECK:
            slow.append(check["name"])
    note_triggers(project, snap)
    if slow:  # a slow check bound to the whole work runs again after any change, docs and designs included
        say(f"note: {', '.join(slow)} took over {SLOW_CHECK}s and names no inputs, so any change (a README, a pinned "
            "design) makes it stale. Name the files it reads: `[inputs: src/**, tests/**]` (`wp slice amend`).")
    fp = gitfp.fingerprint(project.root)
    version = paths.plugin_version()
    any_block = False
    with store.ledger_tx(project) as ledger:
        snap = ledger["slices"][sid]
        failures = snap.setdefault("failures", {})
        by_name = {c["name"]: c for c in selected}
        tree = gitfp.snapshot(project.root) if results else None  # lets a STALE receipt name what changed
        for name, res in results.items():
            receipts.append(project, sid, name, res["verdict"], receipts.check_fingerprint(project, by_name[name], fp),
                            version, exit_code=res["exit_code"], log=res["log"],
                            **({"reason": res["reason"]} if res["reason"] else {}), **({"tree": tree} if tree else {}))
            if res["verdict"] == "BLOCK":
                any_block = True
                fprint = failure_print(res["output"])
                prev = failures.get(name, {})
                failures[name] = {"fp": fprint, "count": prev.get("count", 0) + 1 if prev.get("fp") == fprint else 1}
            elif res["verdict"] == "CLEAR":
                failures.pop(name, None)
        if any_block:
            snap["verify_rounds"] = snap.get("verify_rounds", 0) + 1
        rounds = snap.get("verify_rounds", 0)
        repeated = {n: f["count"] for n, f in failures.items() if f["count"] >= 2}
    for check in selected:
        name = check["name"]
        if "lens" in check:
            say(f"{name}: needs a review receipt (`receipt --review .wolfpack/reviews/{sid}-{check['lens']}.md`)")
            continue
        res = results[name]
        say(f"{name}: {res['verdict']}" + (f" ({res['reason']})" if res["reason"] else "")
            + f" · log .wolfpack/{res['log']}")
        if res["verdict"] != "CLEAR":
            tail = [l for l in res["output"].splitlines() if l.strip()][-OUTPUT_TAIL:]
            say(*("  " + l for l in tail))
    if any_block:
        say(f"verify rounds used: {rounds}/{ledger['budget']['max_verify_rounds']}")
    for name, count in repeated.items():
        say(f"{name} failed {count} times the same way: stop retrying; test the premise before the next change")
    for name, lines in receipts.carried(project, sid, snap["checks"], fp).items():
        say(f"{name}: CLEAR carried from its review ({lines} lines that count changed since, none in its path triggers; "
            f"more than {receipts.CARRY_LINES} needs a new review)")
    left = receipts.outstanding(project, sid, snap["checks"], fp)
    say("all checks satisfied" if not left else
        "outstanding: " + ", ".join(receipts.label(o) for o in left))
    return 0 if all(r["verdict"] == "CLEAR" for r in results.values()) else 1


def rel_or_abs(path, root):
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


# The challenger's verdicts, as receipt verdicts: only GO and GO-WITH-CHANGES let the brief through.
PRODUCT_VERDICTS = {"GO": "CLEAR", "GO-WITH-CHANGES": "CLEAR", "NEEDS-RESEARCH": "INCONCLUSIVE", "NO-GO": "BLOCK"}
# `Verdict: GO`, also `**Verdict:** GO` and `**Verdict: GO**` (agents bold it)
VERDICT_LINE = re.compile(r"^\s*[*_]*\s*Verdict\s*[*_]*\s*:\s*[*_]*\s*(CLEAR|BLOCK|INCONCLUSIVE|GO-WITH-CHANGES|NEEDS-RESEARCH|NO-GO|GO)\b",
                          re.M | re.I)


def parse_review(path):
    """(receipt verdict, review verdict as written, sha of the file)."""
    text = path.read_text(encoding="utf-8")
    found = VERDICT_LINE.findall(text)
    if not found:
        raise Refused(f"{path} has no 'Verdict: CLEAR|BLOCK|INCONCLUSIVE' (or GO|GO-WITH-CHANGES|NEEDS-RESEARCH|NO-GO) line")
    written = found[-1].upper()
    return PRODUCT_VERDICTS.get(written, written), written, hashlib.sha256(text.encode()).hexdigest()[:16]


def brief_fingerprint(project):
    return "brief:" + brief_hash(project.file("brief.md").read_text(encoding="utf-8"))[:16]


def brief_verdict(project):
    """The challenger's verdict on the brief as it is now: (receipt verdict, written verdict), or None."""
    fp = brief_fingerprint(project)
    record = receipts.latest(project, "brief", fp).get("lens:product")
    return (record["verdict"], record.get("written", record["verdict"])) if record else None


def cmd_receipt(args):
    project = project_of(args)
    need_init(project)
    path = Path(args.review)
    if not path.is_absolute():
        path = (Path.cwd() / path).resolve()
    if not path.exists():
        raise Refused(f"no review file {args.review}")
    m = re.match(r"(S-\d+|brief)-([A-Za-z0-9_-]+)\.md$", path.name)
    sid = args.slice or (m.group(1) if m else None)
    lens = args.lens or (m.group(2) if m else None)
    if not sid or not lens:
        raise Refused("name the review <slice>-<lens>.md (or brief-product.md), or pass --slice and --lens")
    verdict, written, digest = parse_review(path)
    if sid == "brief":  # the challenger's review: bound to the brief's content, not to the code
        record = receipts.append(project, "brief", f"lens:{lens}", verdict, brief_fingerprint(project),
                                 paths.plugin_version(), review=rel_or_abs(path, project.root), review_sha=digest,
                                 written=written)
        say(f"brief · {lens}: {written} (receipt {record['run_id']})")
        return 0 if verdict == "CLEAR" else 1
    snap = store.load_ledger(project)["slices"].get(sid)
    known = {c["name"] for c in snap["checks"]} if snap else set()
    record = receipts.append(project, sid, f"lens:{lens}", verdict, gitfp.fingerprint(project.root),
                             paths.plugin_version(), review=rel_or_abs(path, project.root), review_sha=digest,
                             tree=gitfp.snapshot(project.root))
    say(f"lens:{lens} on {sid}: {verdict} (receipt {record['run_id']})")
    if f"lens:{lens}" not in known:
        say(f"note: lens:{lens} is not one of {sid}'s checks")
    return 0 if verdict == "CLEAR" else 1


def cmd_waive(args):
    project = project_of(args)
    need_init(project)
    sid = resolve_slice(project, args.id)
    snap = store.load_ledger(project)["slices"].get(sid)
    if not snap or args.check not in {c["name"] for c in snap["checks"]}:
        raise Refused(f"{args.check} is not a check of {sid}")
    receipts.append(project, sid, args.check, "WAIVED", gitfp.fingerprint(project.root),
                    paths.plugin_version(), reason=args.reason)
    store.event(project, "waive", slice=sid, check=args.check, reason=args.reason)
    say(f"{args.check} on {sid} waived: \"{args.reason}\" — mention it in the hand-off")
    return 0


# --- next: steps, tasks and reports --------------------------------------------------------

AGENTS = {"builder": "wolfpack:builder", "verifier": "wolfpack:verifier", "scout": "wolfpack:scout",
          "challenger": "wolfpack:challenger"}


def spawn(rel, role, model):
    say(f"task: {rel}",
        f"→ start the `{AGENTS[role]}` agent with model `{model}` and the prompt `Task: {rel}`. "
        "Do not add context: the task file holds it. Then run `wp next` again.")


def save_steps(project, sid, steps):
    with store.ledger_tx(project) as ledger:
        ledger["slices"][sid]["steps"] = steps


PROPORTION_AT = 3  # TODO(pilot): fix steps one check causes, across slices, before its bar is weighed; a guess
CHAIN_AT = 2       # TODO(pilot): continuations of one step before the slice's bars are weighed; a guess


def weigh_fix(project, sid, names):
    """Count one fix step for each check, across the project. Returns the checks that reached PROPORTION_AT;
    their count starts again, so a kept bar is weighed again after as many more fixes."""
    hit = []
    with store.ledger_tx(project) as ledger:
        counts = ledger.setdefault("fix_counts", {})
        for name in names:
            counts[name] = counts.get(name, 0) + 1
            if counts[name] >= PROPORTION_AT:
                hit.append(name)
                counts[name] = 0
    if hit:
        store.event(project, "rule_weighed", slice=sid, checks=hit)
    return hit


def weigh_rule(sid, weigh):
    """The work costs more than planned: the lead weighs the bars behind it before more work (spec §6.3).
    The lead decides (a Directional decision) and tells the user, who can override; nobody waits."""
    say(f"{sid}: {weigh['why']}. Weigh the bar before more work; you decide it (Directional):",
        "  keep it / a lighter bar with its tolerance and source (`wp slice amend`: the check's `[bar: …]` or its "
        "command; ask the scout when unsure) / split the rest into a new slice.",
        f"  Record it (`wp decide --class directional … --slice {sid}`) and tell the user in one line, with the cost "
        "so far (`wp status --timeline`); they can override. A waiver needs their words (`wp waive`).",
        "  Then run `wp next --redo`.")
    return 0


def ask_user(sid, why, lines=()):
    say(f"{sid} needs the user: {why}", *lines,
        "Ask the user (AskUserQuestion: options, cost, your recommendation). Before you end the turn, run "
        f"`wp slice await \"<the question>\"`. With the answer: record it (`wp decide … --slice {sid}`), "
        "`wp slice resume`, then `wp next --redo`.")
    return 0


def run_command_checks(project, sid):
    """Run the slice's command and artifact checks (as `wp check` does). Returns the run's exit code."""
    return cmd_check(argparse.Namespace(project=str(project.root), id=sid, only=None, timeout=600))


def continue_step(project, sid, i, steps, snap, why, remaining, read):
    """A builder step that stopped part-way: mark it, and add a step of the same mode for the rest."""
    step = steps[i]
    step["status"] = "partial"
    tasks.set_task_status(project, step["task"], "done", f"{why}; continued in a new step.")
    rest = "; ".join(remaining) if remaining else "see the earlier report and the change so far"
    cont = {"role": "builder", "mode": step["mode"], "extra": True, "continues": step["task"],
            "objective": f"Continue {step['task']} ({why}). What is left: {rest}",
            "read": read + [f"`wp diff {sid} --stat`: what is already changed; build on it, do not redo it"]}
    chain, cur = 0, step
    while cur.get("continues"):  # how many continuations led here
        chain += 1
        cur = next((s for s in steps if s.get("task") == cur["continues"]), {})
    if chain + 1 >= CHAIN_AT:
        cont["weigh"] = {"why": f"{step['mode']} work needed {chain + 2} runs (continued {chain + 1} times)",
                         "checks": []}
        store.event(project, "rule_weighed", slice=sid, chain=chain + 1)
    steps[i + 1:i + 1] = tasks.number(snap, sid, [cont])
    with store.ledger_tx(project) as led:
        led["slices"][sid]["steps"] = steps
        led["slices"][sid]["next_task"] = snap["next_task"]
    store.event(project, "step_continued", slice=sid, task=step["task"], why=why)
    say(f"{step['task']} builder/{step['mode']}: {why}; the rest goes to a new step")
    return None


ANSWERED = "The user answered: <the answer, and its D-number>. Go on with .wolfpack/tasks/{tid}.md"


def resume_hint(tid, agent, message, fallback):
    """Lines that tell the lead to resume the builder that ran `tid`: it keeps its context and its warm cache,
    so it does not read everything again. `fallback` is the command for when that agent is gone."""
    return [f"Resume the builder that ran {tid} (agent ID `{agent}`, also in the Agent result) with SendMessage: "
            f"\"{message}\". It updates .wolfpack/reports/{tid}.md; then run `wp next`.",
            f"If SendMessage cannot reach it (a new session, or after /clear), run `{fallback}`."]


def ask_pick(project, sid):
    """The user picks a design concept before anything is built from it."""
    canvas = design_link(project, sid)
    where = (f"the Claude Design canvas {canvas} (open it for them if a tool can, else give them the link)" if canvas
             else tasks.artifact_path(sid))
    say(f"Show the user the concepts in {where} (one line each on what it is good at). "
        f"Record the pick: `wp decide --design --slice {sid} --class directional --title \"…\" "
        "--decision \"…\" --why \"…\" --user-words \"…\"`. Then run `wp next`.")
    return 0


def builder_step(project, sid, i, steps, snap, redo, cont=False):
    step = steps[i]
    tid = step["task"]
    if step["mode"] != "design" and any(s["mode"] == "design" and s["status"] == "done" for s in steps[:i]) \
            and not design_decision(project, sid):  # nothing is built before the user picked a concept
        return ask_pick(project, sid)
    report = project.wp / "reports" / f"{tid}.md"
    if isinstance(step.get("hold"), list):  # older form
        step["weigh"] = {"why": f"{', '.join(step['hold'])} sent the work back {PROPORTION_AT} times",
                         "checks": step.pop("hold")}
    if step.get("weigh"):  # the step waits until the lead weighed the bars behind it
        if not redo:
            return weigh_rule(sid, step["weigh"])
        held = step.pop("weigh")["checks"]
        left = {o["check"] for o in receipts.outstanding(project, sid, snap["checks"], gitfp.fingerprint(project.root))}
        if held and not left & set(held):
            step.update(status="done", skipped="no longer failing")
            save_steps(project, sid, steps)
            say(f"{tid}: not needed; {', '.join(held)} no longer fail (waived or amended).")
            return None
        save_steps(project, sid, steps)
    if redo and step["status"] in ("needs-user", "blocked") and report.exists():
        n = len(list((project.wp / "archive" / "reports").glob(f"{tid}-*.md"))) + 1
        store.atomic_write(project.wp / "archive" / "reports" / f"{tid}-{n}.md", upgrade.moved(
            report.read_text(encoding="utf-8"), f".wolfpack/archive/reports/{tid}-{n}.md"))
        report.unlink()
        agent = runs.agent_of(project, tid)
        if agent:  # the same builder goes on with the answer; a new one only if it is gone
            step.update(status="open", resume="redo")
            save_steps(project, sid, steps)
            tasks.set_task_status(project, tid, "open", "the user answered; the same builder goes on.")
            say(f"{tid}: the user answered.", *resume_hint(tid, agent, ANSWERED.format(tid=tid), "wp next --continue"))
            return 0
        step.update(status="open", issued=False)
    if cont and step.pop("resume", None) == "redo" and not report.exists():  # the builder is gone: a new one
        step["issued"] = False
        store.event(project, "resume_fallback", task=tid)
    if not step.get("issued"):
        try:
            rel = tasks.slice_task(project, sid, step, steps, snap, extra=step)
        except tasks.Refused as exc:
            raise Refused(str(exc))
        step["issued"] = True
        save_steps(project, sid, steps)
        model = fm.split((project.root / rel).read_text(encoding="utf-8"))[0]["model"]
        cont = f", continues {step['continues']}" if step.get("continues") else ""  # ids are given at plan time
        say(f"next: {tid} · builder/{step['mode']} (step {i + 1} of {len(steps)}{cont})")
        spawn(rel, "builder", model)
        if step["mode"] == "design":  # Claude Design, when the session has it
            say("If Claude Code asks the user to allow each Claude Design publish, suggest one allow rule for the "
                "publish tool (for example `mcp__claude-artifacts__publish_files`). "
                "The builder draws with Claude Design when its tools include it (the `claude-artifacts` tools, the "
                "Artifact tool, or the `design` skill); otherwise it writes HTML. If its report says it had no design tool and this session has one, "
                f"do the step yourself: read {paths.PLUGIN_ROOT / 'skills' / 'wolfpack' / 'playbooks' / 'design-tool.md'}; "
                f"your report goes to .wolfpack/reports/{tid}.md from {paths.TEMPLATES / 'report.md'} (owner: lead).")
        return 0
    rep = tasks.report_of(project, tid)
    if rep is None and cont:
        if runs.agent_of(project, tid):
            store.event(project, "resume_fallback", task=tid)
        return continue_step(project, sid, i, steps, snap, "the agent ended without a report", [], [])
    if rep is None:
        agent = runs.agent_of(project, tid)
        if agent:  # the builder ran and stopped without a report
            message = ANSWERED if step.get("resume") == "redo" else \
                "Go on with .wolfpack/tasks/{tid}.md from where you stopped, then write your report"
            say(f"{tid} (builder/{step['mode']}) is waiting for its report .wolfpack/reports/{tid}.md.",
                *resume_hint(tid, agent, message.format(tid=tid), "wp next --continue"))
            return 0
        say(f"{tid} (builder/{step['mode']}) is waiting for its report .wolfpack/reports/{tid}.md.",
            "If the agent ended without one, run `wp next --continue`: a new step picks up the work already done. "
            f"To start the same task over instead, give the agent `Task: .wolfpack/tasks/{tid}.md` again.")
        return 0
    if rep["problems"]:
        say(f"note: .wolfpack/reports/{tid}.md does not fit its template: " + "; ".join(rep["problems"][:4]))
    found = [r for r in rep["found"] if len(r) >= 2 and r[1]]
    if found:
        say("found on the way (add P1 and P2 with `wp backlog add`; fix P0 now): "
            + "; ".join(f"{r[0]} {r[1]}" for r in found))
    if rep["lead_run"] and not step.get("lead_ran"):
        step["lead_ran"] = True  # the next `wp next` takes them as run
        save_steps(project, sid, steps)
        say(f"{tid}: the builder left commands that only work outside the sandbox. Run them (or ask the user to), "
            "check what the report says to look at, then run `wp next`:", *(f"  {c}" for c in rep["lead_run"]))
        return 0
    if rep["status"] == "partial":
        return continue_step(project, sid, i, steps, snap, "the report says partial", rep["remaining"], [])
    if rep["status"] in ("needs-user", "blocked"):
        step["status"] = rep["status"]
        save_steps(project, sid, steps)
        tasks.set_task_status(project, tid, rep["status"], f"report says {rep['status']}.")
        questions = [" · ".join(c for c in q if c) for q in rep["questions"] if any(q)]
        return ask_user(sid, f"{tid} ended {rep['status']}; see .wolfpack/reports/{tid}.md",
                        [f"  question: {q}" for q in questions])
    step["status"] = "done"
    save_steps(project, sid, steps)
    tasks.set_task_status(project, tid, "done", "report done.")
    say(f"{tid} builder/{step['mode']}: done (.wolfpack/reports/{tid}.md)")
    if step["mode"] == "design" and not design_decision(project, sid):
        return ask_pick(project, sid)
    if step["mode"] in ("code", "fix"):
        checks = [c for c in snap["checks"] if "lens" not in c]
        if checks:
            run_command_checks(project, sid)
            ledger = store.load_ledger(project)
            snap = ledger["slices"][sid]
            fp = gitfp.fingerprint(project.root)
            left = {o["check"]: o["verdict"] for o in receipts.outstanding(project, sid, checks, fp)}
            if any(v == "INCONCLUSIVE" for v in left.values()):
                return ask_user(sid, "a check could not run here: " + ", ".join(k for k, v in left.items()
                                                                                 if v == "INCONCLUSIVE"),
                                ["  The user runs it, or waives it in their words (`wp waive <check> --reason …`)."])
            if left:
                rounds, budget = snap.get("verify_rounds", 0), ledger["budget"]["max_verify_rounds"]
                if rounds >= budget:
                    return ask_user(sid, f"checks still fail after {rounds} rounds: {', '.join(left)}")
                repeated = [n for n, f in (snap.get("failures") or {}).items() if f.get("count", 0) >= 2]
                last = {}
                for r in receipts.read(project):
                    if r.get("slice") == sid and r.get("log"):
                        last[r["check"]] = r
                logs = [f".wolfpack/{r['log']}: the failing output of {name}" for name, r in last.items() if name in left]
                objective = (f"Make the failing checks pass: {', '.join(left)}. "
                             + ("The same failure came twice: test the premise first (is the test right? reproduce "
                                "it alone) and say what you found. " if repeated else "")
                             + "Fix the cause, not the test.")
                fix = {"role": "builder", "mode": "fix", "extra": True, "objective": objective, "read": logs}
                fix["for"] = sorted(left)  # the checks behind it (the feedback report names them)
                hold = weigh_fix(project, sid, list(left))
                if hold:
                    fix["weigh"] = {"why": f"{', '.join(hold)} sent the work back {PROPORTION_AT} times", "checks": hold}
                steps = store.load_ledger(project)["slices"][sid]["steps"]
                steps[i + 1:i + 1] = tasks.number(snap, sid, [fix])
                with store.ledger_tx(project) as led:
                    led["slices"][sid]["steps"] = steps
                    led["slices"][sid]["next_task"] = snap["next_task"]
    return None


PROPORTION = re.compile(r"^\s*\d+\.\s+P1\s+proportion\b", re.M | re.I)


def review_steps(project, sid, i, steps, snap):
    group = []
    for s in steps[i:]:
        if s["role"] != "verifier":
            break
        if s["status"] != "done":
            group.append(s)
    fp = gitfp.fingerprint(project.root)
    issue, waiting, blocking = [], [], []
    weigh = []  # reviews that question a bar (verifier: `P1 proportion`)
    for s in group:
        lens = s["mode"]
        check = {"name": f"lens:{lens}", "lens": lens}
        review = project.wp / "reviews" / f"{sid}-{lens}.md"
        state = tasks.receipt_state(project, sid, check, fp, snap["checks"])
        task = project.wp / "tasks" / f"{s['task']}.md"
        if state in ("MISSING", "STALE") and s.get("issued") and review.exists() and task.exists() \
                and review.stat().st_mtime >= task.stat().st_mtime:
            try:  # the reviewer wrote its file but no receipt: record it (the script is the single writer)
                cmd_receipt(argparse.Namespace(project=str(project.root), review=str(review), slice=sid, lens=lens))
            except Refused as exc:
                say(f"note: {exc}")
            state = tasks.receipt_state(project, sid, check, fp, snap["checks"])
        if state in ("CLEAR", "BLOCK") and review.exists() and PROPORTION.search(review.read_text(encoding="utf-8")):
            weigh.append(f".wolfpack/reviews/{sid}-{lens}.md")
        if state in ("CLEAR", "WAIVED"):
            s["status"] = "done"
            tasks.set_task_status(project, s["task"], "done", f"lens:{lens} {state}.")
        elif state == "BLOCK":
            if s.get("rereview"):
                save_steps(project, sid, steps)
                return ask_user(sid, f"lens:{lens} still blocks after a re-review (.wolfpack/reviews/{sid}-{lens}.md)",
                                ["  Options: a third review (about the cost of the first), a waiver in the user's "
                                 f"words (`wp waive lens:{lens} --reason …`), or split the rest into a new slice."])
            s["status"] = "done"
            s["verdict"] = "BLOCK"
            tasks.set_task_status(project, s["task"], "done", f"lens:{lens} BLOCK.")
            blocking.append(lens)
        elif state == "INCONCLUSIVE":
            save_steps(project, sid, steps)
            return ask_user(sid, f"the {lens} review could not decide (.wolfpack/reviews/{sid}-{lens}.md)",
                            ["  Tell the user what was not verifiable and how to check it, or get their waiver."])
        elif not s.get("issued"):
            try:
                rel = tasks.slice_task(project, sid, s, steps, snap)
            except tasks.Refused as exc:
                raise Refused(str(exc))
            s["issued"] = True
            issue.append((rel, fm.split((project.root / rel).read_text(encoding="utf-8"))[0]["model"]))
        else:
            waiting.append(s["task"])
    if weigh:
        say("note: a review questions a bar as out of proportion (`P1 proportion` in " + ", ".join(weigh) + "). "
            "Give it to the user now or in the hand-off: keep it / the lighter bar / waive, with cost and risk.")
    if blocking:
        reviews = [f".wolfpack/reviews/{sid}-{lens}.md: the BLOCK findings to fix" for lens in blocking]
        fix = {"role": "builder", "mode": "fix", "extra": True, "read": reviews,
               "objective": f"Fix the BLOCK findings of the {', '.join(blocking)} review(s), and the small P1 findings "
                            "in the change in the same pass. Leave the rest for the backlog."}
        fix["for"] = [f"lens:{lens}" for lens in blocking]
        hold = weigh_fix(project, sid, fix["for"])
        if hold:
            fix["weigh"] = {"why": f"{', '.join(hold)} sent the work back {PROPORTION_AT} times", "checks": hold}
        again = [{"role": "verifier", "mode": lens, "rereview": True, "extra": True} for lens in blocking]
        at = steps.index(group[-1]) + 1
        steps[at:at] = tasks.number(snap, sid, [fix, *again])
        with store.ledger_tx(project) as led:
            led["slices"][sid]["steps"] = steps
            led["slices"][sid]["next_task"] = snap["next_task"]
        return None
    save_steps(project, sid, steps)
    if issue:
        say(f"next: {len(issue)} review(s) for {sid}" + (", start them in one message (they run in parallel)"
                                                        if len(issue) > 1 else ""))
        for rel, model in issue:
            spawn(rel, "verifier", model)
        return 0
    if waiting:
        say(f"waiting for the review(s) {', '.join(waiting)}; if an agent ended without its review file, start it "
            "again with the same `Task: …` prompt.")
        return 0
    return None


def acceptance_gate(project, sid, snap):
    """Acceptance tests: after the tests step, the user approves them; then they are frozen, and any later
    change to them goes back to the user. Returns 0 when the lead must act, None to go on."""
    tests_steps = [s for s in snap["steps"] if s["mode"] == "tests"]
    step = tests_steps[-1] if tests_steps else None  # a partial tests step is continued by a later one
    if not step or step["status"] != "done":
        return None
    fields, body, _ = read_slice(project, sid)
    globs = acceptance_of(body)
    did = design_decision(project, sid, area="tests")
    if not did:
        files = tasks.acceptance_files(project, globs)
        say(f"Show the user the acceptance tests ({', '.join(files) or ', '.join(globs)}) and the report "
            f".wolfpack/reports/{step['task']}.md: they fail now, by design, and they define done. Record the "
            f"approval: `wp decide --tests --slice {sid} --class directional --title \"Acceptance tests\" "
            "--decision \"…\" --why \"…\" --user-words \"…\"`. Then run `wp next`.")
        return 0
    digest = tasks.acceptance_digest(project, globs)
    frozen = snap.get("frozen") or {}
    if frozen.get("decision") != did:
        with store.ledger_tx(project) as led:
            led["slices"][sid]["frozen"] = {"globs": globs, "digest": digest, "decision": did,
                                            "files": tasks.acceptance_files(project, globs)}
        store.event(project, "tests_frozen", slice=sid, decision=did, digest=digest)
        say(f"acceptance tests frozen ({did}): {', '.join(globs)}")
        return None
    if digest != frozen["digest"]:
        return ask_user(sid, "the acceptance tests changed after the user approved them "
                             f"({', '.join(frozen['globs'])})",
                        [f"  See `git diff -- {' '.join(frozen['globs'])}`. Restore them, or show the change to the "
                         f"user and record a new approval (`wp decide --tests --slice {sid} …`)."])
    return None


def advance(project, sid, redo, cont=False):
    ledger = store.load_ledger(project)
    snap = ledger["slices"][sid]
    gate = acceptance_gate(project, sid, snap)
    if gate is not None:
        return gate
    snap = store.load_ledger(project)["slices"][sid]
    steps = snap["steps"]
    for i, step in enumerate(steps):
        if step["status"] == "done":
            continue
        if step["status"] == "partial":
            continue
        if step["role"] == "builder":
            return builder_step(project, sid, i, steps, snap, redo, cont)
        return review_steps(project, sid, i, steps, snap)
    fp = gitfp.fingerprint(project.root)
    left = receipts.outstanding(project, sid, snap["checks"], fp)
    if any(not o["check"].startswith("lens:") for o in left) and not snap.get("checked_at") == fp:
        with store.ledger_tx(project) as led:
            led["slices"][sid]["checked_at"] = fp
        run_command_checks(project, sid)
        left = receipts.outstanding(project, sid, snap["checks"], fp)
        failing = [o["check"] for o in left if not o["check"].startswith("lens:")]
        if failing:
            fix = {"role": "builder", "mode": "fix", "extra": True,
                   "objective": f"Make the failing checks pass: {', '.join(failing)}. Fix the cause, not the test."}
            fix["for"] = failing
            hold = weigh_fix(project, sid, failing)
            if hold:
                fix["weigh"] = {"why": f"{', '.join(hold)} sent the work back {PROPORTION_AT} times", "checks": hold}
            snap["steps"] = steps + tasks.number(snap, sid, [fix])
            with store.ledger_tx(project) as led:
                led["slices"][sid].update(steps=snap["steps"], next_task=snap["next_task"])
            return None
    stale = [o["check"].split(":", 1)[1] for o in left if o["check"].startswith("lens:")]
    if stale:
        again = [{"role": "verifier", "mode": lens, "rereview": True, "extra": True} for lens in stale]
        with store.ledger_tx(project) as led:
            s = led["slices"][sid]
            s["steps"] = s["steps"] + tasks.number(s, sid, again)
        return None
    if left:
        return ask_user(sid, "checks without a passing receipt: " + ", ".join(receipts.label(o) for o in left))
    small = with_p1(project, sid)
    if small:
        say(f"P1 findings in {', '.join(small)}: a small one can be fixed in this slice, before `slice done`, with "
            "`wp next --fix \"<finding>\"`; the rest go to the backlog.")
    say(f"{sid}: every step and check is done.",
        f"Run `wp slice done {sid}`, give the user the hand-off (what changed in their words, the evidence, decisions, "
        "P1 items found), and suggest a new thread for the next slice: it starts with a small context.")
    return 0


def with_p1(project, sid):
    """The slice's reviews that have a P1 finding."""
    return [f".wolfpack/reviews/{p.name}" for p in sorted((project.wp / "reviews").glob(f"{sid}-*.md"))
            if re.search(r"^\s*\d+\.\s+P1\b", p.read_text(encoding="utf-8"), re.M)]


def add_fix(project, sid, what):
    """`next --fix`: one more fix step in a slice whose steps are all done. Its checks run again after it; a review
    runs again only when the fix is too large to carry it (receipts.carried)."""
    with store.ledger_tx(project) as ledger:
        snap = ledger["slices"][sid]
        waiting = [s["task"] for s in snap.get("steps", []) if s["status"] not in ("done", "partial")]
        if waiting:
            raise Refused(f"{', '.join(waiting)} of {sid} is not done yet; run `wp next` until every step is, then add the fix")
        snap["steps"] = snap.get("steps", []) + tasks.number(snap, sid, [{
            "role": "builder", "mode": "fix", "extra": True, "asked": True, "objective": f"Fix this, and nothing else: {what}",
            "read": [f"{p}: the review findings" for p in with_p1(project, sid)]}])


def next_without_slice(project, ledger):
    if ledger["mode"] == "discover":
        sections = brief_sections(project.file("brief.md").read_text(encoding="utf-8"))
        missing = [s for s in REQUIRED_BRIEF if not sections.get(s) or sections[s].lower().startswith("pending")]
        if missing:
            say(f"discovery: fill the brief with the user ({', '.join(missing)} still Pending; discover playbook). "
                "Then run `wp next`: the challenger judges the idea before the brief is sealed.")
            return 0
        verdict = brief_verdict(project)
        if verdict is None:
            rel = tasks.challenge_task(project)
            say("next: the challenger judges the brief as it is now")
            spawn(rel, "challenger", "sonnet")
            return 0
        say(f"the challenger's verdict on this brief: {verdict[1]} (.wolfpack/reviews/brief-product.md).",
            "Tell the user the verdict and the risks with their sources; write the accepted risks in the brief's "
            "`## Feasibility and risks`. "
            + ("Then ask the user to seal the brief (`wp seal`)." if verdict[0] == "CLEAR" else
               "NO-GO or NEEDS-RESEARCH: discuss the smaller alternative or the open question with the user; a "
               "changed brief gets a new challenge (`wp next`). Sealing anyway needs the user's words "
               "(`wp seal --override \"…\"`)."))
        return 0
    planned = sorted(p.stem for p in project.slices.glob("S-*.md")
                     if fm.split(p.read_text(encoding="utf-8"))[0].get("status") == "planned")
    if planned:
        say(f"no active slice. Start the next one: `wp slice start {planned[0]}`, then `wp next`.")
        return 0
    if "test" not in {k for k, v in (profile.read(project) or {"commands": {}})["commands"].items() if v}:
        say("no active slice, and the profile has no test command: run the adapt playbook first.")
        return 0
    top = records.top_backlog(project, 3)
    say("no active slice. " + ("Propose the top backlog item to the user: "
                               + "; ".join(f"{i['id']} {i['priority']} {i['title']}" for i in top) + ". "
                               if top else "Ask the user what to build next. ")
        + "Then create it: `wp slice new --title \"…\" --objective \"…\" --criterion \"…\" --touches <tags> --start`.")
    return 0


def cmd_next(args):
    project = project_of(args)
    need_init(project)
    ledger = store.load_ledger(project)
    sid = args.id or ledger["active_slice"]
    if not sid:
        if args.redo or args.cont:
            say("nothing to redo or continue: no slice is active.")
        if args.fix:
            raise Refused("no slice is active. A finished slice stays closed: create a new one for the fix")
        return next_without_slice(project, ledger)
    fields, body, _ = read_slice(project, sid)
    if fields.get("status") == "awaiting-user":
        q = next((q["question"] for q in ledger["open_questions"] if q["slice"] == sid), "the open question")
        say(f"{sid} waits for the user: {q}. With the answer: `wp slice resume`, then `wp next --redo`.")
        return 0
    snap = ledger["slices"].get(sid)
    if not snap:
        raise Refused(f"{sid} was never started; `wp slice start {sid}` freezes its checks and steps")
    if args.redo and not any(s["status"] in ("needs-user", "blocked") or s.get("hold") or s.get("weigh")
                             for s in snap.get("steps", [])):
        say("nothing to redo: no step waits for the user's answer. Going on with the next step.")
        args.redo = False
    if not snap.get("steps"):  # the ledger was rebuilt from events
        with store.ledger_tx(project) as led:
            s = led["slices"][sid]
            s["steps"] = tasks.number(s, sid, tasks.plan(touches_of(fields), s["checks"],
                                                         acceptance=bool(acceptance_of(body))))
    if args.fix:
        add_fix(project, sid, args.fix)
    for _ in range(12):
        result = advance(project, sid, args.redo, args.cont)
        if result is not None:
            return result
        args.redo = args.cont = False
    raise Refused("`wp next` did not settle on a step; this is a Wolfpack bug: tell the user")


def cmd_research(args):
    project = project_of(args)
    need_init(project)
    if not re.match(r"^[a-z0-9][a-z0-9-]*$", args.topic):
        raise Refused("topic: lowercase letters, digits and hyphens (it names .wolfpack/research/<topic>.md)")
    try:
        rel = tasks.research_task(project, args.topic, args.question, purpose=args.purpose, model=args.model)
    except tasks.Refused as exc:
        raise Refused(str(exc))
    spawn(rel, "scout", args.model or tasks.MODELS["research"])
    return 0


# --- decisions and backlog -------------------------------------------------------------

def cmd_decide(args):
    project = project_of(args)
    need_init(project)
    did = records.add_decision(project, args.title, args.cls, args.decision, args.why, status=args.status,
                               slice_id=args.slice, alternatives=args.alternatives, cost=args.cost,
                               user_words=args.user_words,
                               area="design" if args.design else "tests" if args.tests else "general")
    say(f"recorded {did} ({args.cls}, {args.status}) → .wolfpack/decisions/{did}.md")
    for old in args.supersedes:
        try:
            records.set_decision(project, old, "superseded", by_id=did)
        except records.Refused as exc:
            raise Refused(f"{did} is recorded, but {exc}")
        say(f"{old} → superseded by {did} (moved to .wolfpack/archive/decisions/)")
    return 0


def cmd_decide_list(args):
    project = project_of(args)
    need_init(project)
    found = [r for r in records.decision_rows(project) if not args.slice or r["slice"] == args.slice]
    for r in found[-args.last:]:
        say(f"{r['id']} · {r['title']} [{r['status']}]" + (f" ({r['slice']})" if r["slice"] not in ("", "-") else ""))
    if not found:
        say("no decisions" + (f" for {args.slice}" if args.slice else ""))
    return 0


def cmd_decide_show(args):
    project = project_of(args)
    need_init(project)
    path = records.decision_file(project, args.id)
    if path is None:
        raise Refused(f"no decision {args.id}")
    sys.stdout.write(path.read_text(encoding="utf-8"))
    return 0


def cmd_decide_set(args):
    project = project_of(args)
    need_init(project)
    try:
        records.set_decision(project, args.id, args.status, by_id=args.by)
    except records.Refused as exc:
        raise Refused(str(exc))
    say(f"{args.id} → {args.status}" + (" (moved to .wolfpack/archive/decisions/)" if args.status == "superseded" else ""))
    return 0


def cmd_backlog(args):
    project = project_of(args)
    need_init(project)
    try:
        if args.action == "add":
            bid, warning = records.add_backlog(project, args.priority, args.title, detail=args.detail,
                                               slice_id=args.slice)
            say(f"added {bid} ({args.priority})" + (f" → .wolfpack/backlog/{bid}.md" if args.detail else ""))
            if warning:
                say(f"note: {warning}")
        elif args.action == "close":
            ids = list(dict.fromkeys(args.ids))
            unknown = [i for i in ids if i not in {r["id"] for r in records.backlog_rows(project)}]
            if unknown:
                raise Refused(f"no open backlog item {', '.join(unknown)}; nothing was closed")
            for bid in ids:
                records.close_backlog(project, bid, args.status, note=args.note or "")
            say(f"{', '.join(ids)} closed as {args.status}; moved to .wolfpack/archive/")
        elif args.action == "top":
            items = records.top_backlog(project, args.n)
            for i in items:
                say(f"{i['id']} {i['priority']} {i['title']}" + (f" ({i['detail']})" if i["detail"] not in ("", "-") else ""))
            if not items:
                say("backlog: no open items")
        else:
            item = next((i for i in records.backlog_rows(project) if i["id"] == args.id), None)
            detail = project.wp / "backlog" / f"{args.id}.md"
            archived = project.wp / "archive" / "backlog" / f"{args.id}.md"
            if detail.exists() or archived.exists():
                sys.stdout.write((detail if detail.exists() else archived).read_text(encoding="utf-8"))
            elif item:
                say(f"{item['id']} {item['priority']} {item['title']} (no detail file)")
            else:
                raise Refused(f"no backlog item {args.id}")
    except records.Refused as exc:
        raise Refused(str(exc))
    return 0


def cmd_ids(args):
    """Sessions that work at the same time each take a range, so their branches do not make the same number."""
    project = project_of(args)
    need_init(project)
    step = records.IDS_STEP
    if args.start and args.start != "off" and (not args.start.isdigit() or int(args.start) < step
                                               or int(args.start) % step):
        raise Refused(f"the range starts at {step}, {2 * step}, {3 * step}, …; or `off`")
    if args.start:
        with store.ledger_tx(project) as ledger:
            ledger["ids_from"] = False if args.start == "off" else int(args.start)  # False: no range on its own either
    start = store.load_ledger(project).get("ids_from")
    say(f"new slices, decisions and backlog items of this checkout get the numbers {start} to {start + step - 1}"
        if start else "no range: new numbers count on from the highest one")
    return 0


def cmd_note(args):
    """Shared notes between sessions: .wolfpack/notes/<topic>.md, one log line per entry."""
    project = project_of(args)
    need_init(project)
    folder = project.wp / "notes"
    if args.action == "list":
        paths_ = sorted(folder.glob("*.md"))
        for path in paths_:
            fields, body = fm.split(path.read_text(encoding="utf-8"))
            last = [l for l in (forms.section(body, "Log") or "").splitlines() if l.startswith("- ")][-1:]
            say(f"{path.stem:<24} [{fields.get('status', '?')}] " + (last[0][2:80] if last else ""))
        if not paths_:
            say("no notes yet (`wp note add <topic> \"<text>\"`)")
        return 0
    if not re.match(r"^[a-z0-9][a-z0-9-]*$", args.topic or ""):
        raise Refused("topic: lowercase letters, digits and hyphens (it names .wolfpack/notes/<topic>.md)")
    path = folder / f"{args.topic}.md"
    if args.action == "show":
        if not path.exists():
            raise Refused(f"no note {args.topic}")
        sys.stdout.write(path.read_text(encoding="utf-8"))
        return 0
    if not args.text:
        raise Refused("note add needs the text")
    if not path.exists():
        text = forms.instantiate("note", {"topic": args.topic, "summary": args.summary or "Pending"})
    else:
        text = path.read_text(encoding="utf-8")
    text = forms.add_log(text, f"{today()} {args.by}: {' '.join(args.text.split())}")
    problems = forms.check(text, f".wolfpack/notes/{args.topic}.md")
    if problems:
        raise Refused(f"the note would not fit its template: {'; '.join(problems)}; start a new topic or "
                      "move old entries to the archive")
    store.atomic_write(path, text)
    say(f"noted in .wolfpack/notes/{args.topic}.md")
    return 0


def source_rows(project):
    return [dict(zip(("name", "pinned", "probe", "since"), (r + [""] * 4)[:4]))
            for r in records.rows(project.file("sources.md"))]


def probe_version(project, probe):
    """The live version a probe command prints (its first output line), or None with the reason."""
    if not probe or probe == "-":
        return None, "no probe"
    try:
        run = subprocess.run(probe, shell=True, cwd=project.root, capture_output=True, text=True, timeout=60,
                             errors="replace")
    except subprocess.TimeoutExpired:
        return None, "the probe timed out"
    lines = [l.strip() for l in run.stdout.splitlines() if l.strip()]
    if run.returncode != 0 or not lines:
        return None, f"the probe exited {run.returncode}" + (f": {run.stderr.strip()[:120]}" if run.stderr.strip() else "")
    return lines[0], None


def sources_behind(project, only=None):
    """[(name, pinned, live or None, reason)] for pinned sources whose live version differs or cannot be read."""
    out = []
    for row in source_rows(project):
        if only and row["name"] != only:
            continue
        live, why = probe_version(project, row["probe"])
        if live != row["pinned"]:
            out.append((row["name"], row["pinned"], live, why))
    return out


def cmd_source(args):
    """External sources of truth: pin the version the code follows; warn when the live one moves on."""
    project = project_of(args)
    need_init(project)
    if args.action == "pin":
        if not args.name or not args.version:
            raise Refused("source pin needs a name and a version: `source pin canvas v14 --probe \"<cmd>\"`")
        rows = [r for r in source_rows(project) if r["name"] != args.name]
        old = next((r for r in source_rows(project) if r["name"] == args.name), None)
        probe = args.probe or (old["probe"] if old else "-")
        rows.append({"name": args.name, "pinned": args.version, "probe": probe, "since": today()})
        records.write_index(project.file("sources.md"), "sources",
                            [[r["name"], r["pinned"], r["probe"], r["since"]] for r in rows])
        store.event(project, "source_pin", name=args.name, version=args.version, before=old and old["pinned"])
        say(f"{args.name} pinned at {args.version}" + (f" (was {old['pinned']})" if old else ""))
        return 0
    if args.action == "list":
        rows = source_rows(project)
        for r in rows:
            say(f"{r['name']:<16} {r['pinned']:<14} since {r['since']}  probe: {r['probe']}")
        if not rows:
            say("no sources pinned (`wp source pin <name> <version> --probe \"<cmd>\"`)")
        return 0
    if args.action == "note":
        if not args.name or not args.version:
            raise Refused("source note needs a name and the text: `source note canvas \"<gap between code and source>\"`")
        return cmd_note(argparse.Namespace(project=args.project, action="add", topic=f"source-{args.name}",
                                           text=args.version, summary=f"Where the code and {args.name} differ",
                                           by="lead"))
    behind = sources_behind(project, args.name)
    for name, pinned, live, why in behind:
        say(f"{name}: pinned {pinned}, live {live}" if live else f"{name}: pinned {pinned}; cannot read the live "
            f"version ({why})")
    if not behind:
        say("every pinned source matches its live version" if source_rows(project) else "no sources pinned")
    return 1 if behind else 0


def cmd_lint(args):
    project = project_of(args)
    need_init(project)
    targets = [Path(f) for f in args.files]
    if args.all:
        targets += sorted(p for p in project.wp.rglob("*.md")
                          if p.relative_to(project.wp).parts[0] not in ("state", "ci"))
    bad = 0
    for path in targets:
        path = path if path.is_absolute() else (Path.cwd() / path)
        rel = rel_or_abs(path.resolve(), project.root)
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            raise Refused(f"cannot read {rel}: {exc}")
        if args.all and not fm.split(text)[0].get("type"):
            continue  # memory, lessons and archives without a template
        problems = forms.check(text, rel)
        bad += bool(problems)
        say(*(f"{rel}: {pr}" for pr in problems))
    say(f"{len(targets)} file(s) checked, {bad} with problems" if targets else "nothing to check")
    return 1 if bad else 0


# --- memory and concepts --------------------------------------------------------------

def memory_path(args):
    if args.scope == "user":
        return paths.data_dir(args.data_dir) / "user.md"
    project = project_of(args)
    need_init(project)
    return project.file("memory.md")


def queue_user_write(args, item, exc):
    """The data dir is not writable from this shell (usually the sandbox): queue the change in the project."""
    project = project_of(args)
    if not project.initialized:
        raise Refused(f"cannot write user memory ({exc}). Nothing was saved; carry on without it.")
    memory.queue(project.state / "user-outbox.jsonl", item)
    say("user memory is read-only from this shell (sandbox); queued in .wolfpack/state/user-outbox.jsonl, "
        "applied at the next session start. Carry on.")
    return 0


def cmd_memory(args):
    if args.action == "show" and args.scope == "project" and not project_of(args).initialized:
        say("project memory: none (Wolfpack is not set up here)")
        return 0
    path = memory_path(args)
    if args.scope == "user" and args.action != "show":
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            probe = path.parent / ".write-probe"
            probe.write_text("")
            probe.unlink()
        except OSError as exc:
            return queue_user_write(args, {"kind": "memory", "action": args.action, "text": args.text,
                                           "old": args.old}, exc)
    try:
        if args.action == "show":
            entries = memory.read(path)
        elif args.action == "add":
            entries = memory.add(path, args.scope, args.text)
        elif args.action == "replace":
            if not args.old:
                raise Refused("replace needs --old <unique part of the entry>")
            entries = memory.replace(path, args.scope, args.old, args.text)
        else:
            entries = memory.remove(path, args.text)
    except memory.CapExceeded as exc:
        say(f"refused: {args.scope} memory is capped at {exc.cap} chars. Consolidate first: "
            "merge or shorten entries with `memory replace`, or remove stale ones. Current entries:")
        say(*(f"  § {e}" for e in exc.entries))
        return 1
    except ValueError as exc:
        raise Refused(str(exc))
    used = len(memory.render(entries))
    say(f"{args.scope} memory: {len(entries)} entries, {used}/{memory.CAPS[args.scope]} chars")
    if args.action == "show":
        say(*(f"  § {e}" for e in entries))
    elif args.scope == "project":
        say("takes effect next session (the current prompt stays unchanged)")
    return 0


def cmd_concept(args):
    path = paths.data_dir(args.data_dir) / "user.md"
    items = memory.concepts(path)
    if args.action in ("add", "remove"):
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            probe = path.parent / ".write-probe"
            probe.write_text("")
            probe.unlink()
        except OSError as exc:
            return queue_user_write(args, {"kind": "concept", "action": args.action, "terms": args.terms}, exc)
    if args.action == "add":
        items = memory.set_concepts(path, items + args.terms)
    elif args.action == "remove":
        drop = {t.lower() for t in args.terms}
        items = memory.set_concepts(path, [i for i in items if i.lower() not in drop])
    say(f"known concepts ({len(items)}): " + (", ".join(items) if items else "none"))
    return 0


# --- seal / migrate / chain -------------------------------------------------------------

# Sections that change after the content is settled: the log, and the risks the challenger found.
UNHASHED = {"Log", "Feasibility and risks"}


def brief_hash(text):
    """The hash of the brief's content: its sections, without the frontmatter and UNHASHED sections."""
    sections = {k: v for k, v in brief_sections(fm.split(text)[1]).items() if k not in UNHASHED}
    return hashlib.sha256(json.dumps(sections, sort_keys=True).encode()).hexdigest()


def brief_sections(text):
    sections, current = {}, None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            sections[current] = []
        elif current and not line.strip().startswith("<!--"):
            sections[current].append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items()}


def cmd_seal(args):
    project = project_of(args)
    need_init(project)
    path = project.file("brief.md")
    text = path.read_text(encoding="utf-8")
    sections = brief_sections(text)
    missing = [s for s in REQUIRED_BRIEF if not sections.get(s) or sections[s].lower().startswith("pending")]
    if missing:
        raise Refused("brief not ready to seal; fill: " + ", ".join(missing))
    verdict = brief_verdict(project)  # the challenger's receipt on this exact brief (spec §10)
    if verdict is None:
        raise Refused("no challenger verdict on the brief as it is now: run `wp next` and give the task to "
                      "`wolfpack:challenger` first (a changed brief needs a new verdict)")
    if verdict[0] != "CLEAR" and not args.override:
        raise Refused(f"the challenger said {verdict[1]} (.wolfpack/reviews/brief-product.md). Talk it through with "
                      "the user; to seal anyway, pass --override \"<the user's own words>\"")
    if verdict[0] != "CLEAR":
        records.add_decision(project, "Seal the brief despite the challenger", "foundational",
                             f"Sealed although the challenger said {verdict[1]}.", "The user chose to go on.",
                             user_words=args.override)
    digest = brief_hash(text)
    fields, body = fm.split(text)
    if not fields:
        fields = fm.split(forms.instantiate("brief"))[0]
    fields["status"] = "sealed"
    text = fm.join(fields, forms.add_log(body, f"{today()} script: sealed, sha256 {digest[:16]}."), block_lists=())
    store.atomic_write(path, text)
    with store.ledger_tx(project) as ledger:
        ledger["brief_hash"] = digest
        ledger["mode"] = "build"
    store.event(project, "seal", brief_hash=digest)
    say(f"brief sealed ({digest[:16]}); mode: build — product code is unlocked")
    return 0


MIGRATIONS = {}  # schema_version -> function(project, ledger) -> [what changed]


def recover(project):
    """Repair what a crash can leave: temp files and an unreadable ledger (rebuilt from events)."""
    fixed = []
    for tmp in [*project.state.glob(".*.tmp"), *project.logs.glob(".*.tmp")]:
        tmp.unlink()
        fixed.append(f"removed {tmp.name}")
    if store.in_conflict(project):  # `wp merge` has both sides; the events would give less
        return fixed
    try:
        json.loads(project.ledger.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        ledger = store.load_ledger(project)
        for ev in store.read_jsonl(project.events):
            kind, sid = ev.get("event"), ev.get("slice")
            if kind == "init":
                ledger["mode"] = ev.get("mode", ledger["mode"])
            elif kind == "seal":
                ledger.update(mode="build", brief_hash=ev.get("brief_hash"))
            elif kind in ("slice_start", "slice_resume"):
                ledger["active_slice"] = sid
            elif kind in ("slice_done", "slice_drop") and ledger["active_slice"] == sid:
                ledger["active_slice"] = None
        for sid in {ev.get("slice") for ev in store.read_jsonl(project.events) if ev.get("event") == "slice_start"}:
            path = slice_path(project, sid)
            if path.exists():
                checks = slice_checks(*fm.split(path.read_text(encoding="utf-8")))
                ledger["slices"][sid] = {"checks": checks, "checks_hash": checks_hash(checks),
                                         "verify_rounds": 0, "failures": {}, "started": None}
        store.save_ledger(project, ledger)
        store.event(project, "recover", rebuilt="ledger")
        fixed.append("rebuilt ledger from events")
    return fixed


def migrate(project):
    """Recover from a crash and bring the ledger to the current schema. Returns what was fixed.
    State that a newer Wolfpack or the old version line wrote stays as it is."""
    if upgrade.newer_state(project) or upgrade.old_line(project):
        return []
    project.state.mkdir(parents=True, exist_ok=True)
    fixed = recover(project) if project.ledger.exists() or project.events.exists() else []
    with store.ledger_tx(project) as ledger:
        version = ledger.get("schema_version", 0)
        while version < store.SCHEMA_VERSION:
            fixed += MIGRATIONS.get(version, lambda p, l: [])(project, ledger) if version >= 1 else []
            version += 1
        if ledger.get("schema_version") != store.SCHEMA_VERSION:
            fixed.append(f"schema {ledger.get('schema_version')} -> {store.SCHEMA_VERSION}")
        ledger["schema_version"] = store.SCHEMA_VERSION
        ledger["plugin_version"] = paths.plugin_version()
    return fixed


def cmd_migrate(args):
    project = project_of(args)
    if not project.wp.exists():
        say("nothing to migrate (no .wolfpack/)")
        return 0
    say(*(migrate(project) or ["state is current"]))
    return 0


def cmd_merge(args):
    """Finish a merge in .wolfpack/. Safe to repeat, and useful after a merge without a conflict too."""
    project = project_of(args)
    need_init(project)
    done, left, notes = merging.finish(project)
    if done:
        say("merged and staged: " + ", ".join(done))
    say(*(f"note: {n}" for n in notes))
    if left:
        say("merge these by hand, then `git add` them:", *(f"  .wolfpack/{rel}" for rel in left))
    problems = merging.differences(project)
    ok, problem = receipts.verify_chain(project)
    if not ok:
        problems.append(f"receipt chain broken ({problem}): run `wp chain --repair`")
    problems += [f"{rid} was made more than once ({'; '.join(titles)}). If one of them is not in main yet: `git merge --abort` "
                 f"when the merge is still open, then `wp renumber {rid}` on its branch, commit, and merge again. "
                 "If all are in main, they stay mixed"
                 for rid, titles in sorted(merging.doubles(project).items())]
    say(*(f"problem: {p}" for p in problems))
    if not (left or problems):
        say(".wolfpack/ fits together" + ("; commit the merge" if done else ""))
    return 1 if left or not ok else 0


def cmd_renumber(args):
    project = project_of(args)
    need_init(project)
    new, named = merging.renumber(project, args.old, args.new)
    if new.startswith("S-"):
        with store.ledger_tx(project) as ledger:
            snap = ledger["slices"].get(new)
            if snap and snap.get("checks"):
                snap["checks_hash"] = checks_hash(snap["checks"])
    say(f"{args.old} is now {new}, with its files, tasks, reviews and receipts. Commit `.wolfpack/` before you merge.")
    if named:
        say(f"these files still name {args.old}; change them if they mean this record: " + ", ".join(named[:10]))
    return 0


def cmd_chain(args):
    project = project_of(args)
    need_init(project)
    if args.repair:
        back, problem = merging.repair_chain(project)
        if problem:
            raise Refused(f"cannot repair the receipt chain: {problem}")
        say(f"put back {len(back)} receipt(s): " + ", ".join(f"{r['slice']} {r['check']}" for r in back)
            if back else "nothing to repair")
    ok, problem = receipts.verify_chain(project)
    say("receipt chain intact" if ok else f"receipt chain BROKEN: {problem}")
    return 0 if ok else 1


def cmd_stats(args):
    project = project_of(args)
    need_init(project)
    data = runs.summary(project)
    if args.json:
        print(json.dumps(data, indent=2, sort_keys=True))
        return 0
    if not data:
        say("no runs recorded yet (the Stop and SubagentStop hooks write .wolfpack/state/runs.jsonl)")
        return 0
    say("role                 runs    input   output  cache-read  cache-write  peak-context  start-load (avg)")
    for role, s in sorted(data.items()):
        start = sum(s["first_context"]) // max(len(s["first_context"]), 1)
        say(f"{role:<20} {s['runs']:>4} {s['input']:>8} {s['output']:>8} {s['cache_read']:>11} "
            f"{s['cache_write']:>12} {s['peak_context']:>13} {start:>17}")
    lead = data.get("lead")
    if lead:
        say(f"router loaded in {lead['router_loaded']} of {lead['runs']} lead sessions")
    for role, s in sorted(data.items()):
        if role != "lead" and len(s["first_cache_read"]) > 1:
            later = s["first_cache_read"][1:]
            say(f"{role}: cache read at start of later runs: {', '.join(map(str, later))} tokens "
                "(above 0 means the agent prefix was cached across runs)")
    return 0


def cmd_live(args):
    """What Wolfpack does now: text for the chat, or a page in the browser. No model, and no change to the records."""
    project = project_of(args)
    if args.json:  # for hooks/live.tsx, which draws it
        say(json.dumps(live.snapshot(project) if project.initialized else None, ensure_ascii=False))
        return 0
    if not project.initialized:
        say(f"Wolfpack is not set up in {project.root} (no .wolfpack/).")
        return 0
    try:
        if args.serve:
            live.serve(project, args.host, args.port)
        elif args.stop:
            say("the page is stopped" if live.stop(project) else "no page is served for this project")
        elif args.page:
            link, was = live.start(project, Path(__file__).resolve(), args.host, args.port)
            say(f"{'The page is open already' if was else 'The page is ready'}: {link}",
                "It updates itself, costs no tokens, and ends two hours after the last browser window with it is closed.")
            if args.host not in (None, "127.0.0.1", "localhost", "::1"):
                say("Everyone on your network who has the link can read it. Do not put it on the internet.")
            else:
                say("It opens only on the computer where this session runs. In a container or on another computer, "
                    "forward the port, or read README.md, \"Live view\".")
        else:
            say(live.text(live.snapshot(project)))
    except OSError as exc:
        raise Refused(str(exc)) from exc
    return 0


NOTE_MAX = 1000  # characters kept of a `feedback add` note or proposal


def cmd_feedback(args):
    """Where Wolfpack itself got stuck: .wolfpack/feedback.md from recorded counts (no model)."""
    project = project_of(args)
    need_init(project)
    text = " ".join(" ".join(args.text).split())
    if args.action == "reset":  # a marker: the report starts here; the event files keep everything
        friction.reset(project)
        store.atomic_write(project.wp / "feedback.md", friction.render(project, args.since, today()))
        say("feedback reset: the next report counts from now (nothing was deleted)")
        return 0
    if args.action in ("add", "propose"):
        if not text:
            raise Refused(f"feedback {args.action} needs the text")
        if len(text) > NOTE_MAX:
            say(f"note: the text has {len(text)} characters; only the first {NOTE_MAX} are kept")
        store.event(project, "feedback_note" if args.action == "add" else "feedback_proposal", text=text[:NOTE_MAX])
    friction.keep_notes(project)
    report = friction.render(project, args.since, today())
    store.atomic_write(project.wp / "feedback.md", report)
    if args.action == "report":
        store.event(project, "feedback_report")
    if args.print:
        sys.stdout.write(report)
        return 0
    if args.action != "report":
        say(f"recorded in .wolfpack/feedback.md ({'your notes' if args.action == 'add' else 'proposals'})")
        return 0
    top = [l for l in (forms.section(fm.split(report)[1], "Friction") or "").splitlines() if l.startswith("- ")]
    say("wrote .wolfpack/feedback.md (counts only, no model). Most frequent:", *(f"  {l[2:]}" for l in top[:3]),
        "`/wolfpack:feedback` judges it and proposes changes to Wolfpack." if top else "")
    return 0


# --- argument parsing --------------------------------------------------------------------

def parser():
    ap = argparse.ArgumentParser(prog="wolfpack.py", description=__doc__.split("\n\n")[0])
    ap.add_argument("--project", help="project root (default: CLAUDE_PROJECT_DIR or the nearest .wolfpack/ or .git)")
    ap.add_argument("--data-dir", help="plugin data dir for user-level memory")
    sub = ap.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init")
    p.add_argument("--mode", choices=["auto", "discover", "build"], default="auto")
    p.add_argument("--ci", action="store_true", help="add a pull-request workflow (.github/workflows/wolfpack.yml)")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("setup")
    p.add_argument("--convert", action="store_true",
                   help="the user agreed to move state of the version line before 0.1.0 to this one")
    p.set_defaults(func=cmd_setup)

    p = sub.add_parser("tools", help="what this project needs on this computer, and what is missing")
    p.set_defaults(func=cmd_tools)

    p = sub.add_parser("ids", help="the number range of this checkout, for sessions that work at the same time")
    p.add_argument("start", nargs="?", help="100, 200, …; `off`: count on from the highest number")
    p.set_defaults(func=cmd_ids)

    p = sub.add_parser("ci")
    p.add_argument("--timeout", type=int, default=1800)
    p.set_defaults(func=cmd_ci)

    p = sub.add_parser("status")
    p.add_argument("--json", action="store_true")
    p.add_argument("--soft", action="store_true", help="exit 0 with a note when the project is not set up")
    p.add_argument("--timeline", nargs="?", const=True, metavar="SLICE",
                   help="per step: when its task was written, its agent runs, calls and tokens, its state")
    p.set_defaults(func=cmd_status)

    sl = sub.add_parser("slice").add_subparsers(dest="action", required=True)
    p = sl.add_parser("new")
    p.add_argument("--title", required=True)
    p.add_argument("--objective")
    p.add_argument("--discipline", action="append", default=[])
    p.add_argument("--check", action="append", default=[], help="'name: command' or 'lens:<name>'")
    p.add_argument("--criterion", action="append", default=[], help="an acceptance criterion (repeat)")
    p.add_argument("--start", action="store_true", help="start the slice right away")
    p.add_argument("--review-reason", help="why a lens the profile does not ask for is worth its cost")
    p.add_argument("--touches", action="append", default=[],
                   help="what the slice touches, comma-separated: " + ", ".join(tasks.TOUCHES)
                   + "; leave it out for a small change (text, typo, config): only the code step")
    p.add_argument("--write", action="append", default=[], help="a glob the builder may write (repeat)")
    p.add_argument("--acceptance", action="append", default=[],
                   help="a glob for the slice's acceptance tests (repeat): written first, approved, then frozen")
    p.set_defaults(func=cmd_slice_new)
    p = sl.add_parser("start")
    p.add_argument("id")
    p.add_argument("--switch", action="store_true")
    p.add_argument("--parallel", action="store_true",
                   help="run next to the active slice(s); every write scope set and none overlapping")
    p.set_defaults(func=cmd_slice_start)
    p = sl.add_parser("amend")
    p.add_argument("id")
    p.add_argument("--reason", required=True)
    p.set_defaults(func=cmd_slice_amend)
    p = sl.add_parser("await")
    p.add_argument("question")
    p.add_argument("--id")
    p.add_argument("--unchecked", metavar="WHY", help="hand off without running the checks on changed code, and why")
    p.set_defaults(func=cmd_slice_await)
    p = sl.add_parser("resume")
    p.add_argument("id", nargs="?")
    p.set_defaults(func=cmd_slice_resume)
    p = sl.add_parser("done")
    p.add_argument("id", nargs="?")
    p.add_argument("--commit", action="store_true",
                   help="stage the slice's files (never the profile's never-commit paths) and commit them")
    p.add_argument("--type", choices=list(COMMIT_TYPES), help="the Conventional Commit type (default: feat, or fix)")
    p.set_defaults(func=cmd_slice_done)
    p = sl.add_parser("drop")
    p.add_argument("id")
    p.add_argument("--reason", required=True)
    p.set_defaults(func=cmd_slice_drop)
    sl.add_parser("list").set_defaults(func=cmd_slice_list)
    p = sl.add_parser("show")
    p.add_argument("id")
    p.set_defaults(func=cmd_slice_show)

    p = sub.add_parser("next")
    p.add_argument("id", nargs="?")
    p.add_argument("--redo", action="store_true", help="after the user answered: write the open task again")
    p.add_argument("--continue", dest="cont", action="store_true",
                   help="the builder ended without a report: continue its work in a new step")
    p.add_argument("--fix", metavar="WHAT", help="every step is done: fix a small finding in the same slice")
    p.set_defaults(func=cmd_next)

    p = sub.add_parser("research")
    p.add_argument("topic")
    p.add_argument("--question", required=True)
    p.add_argument("--purpose", help="the decision or slice it feeds")
    p.add_argument("--model", choices=["haiku", "sonnet", "opus"], help="sonnet for law and standards")
    p.set_defaults(func=cmd_research)

    p = sub.add_parser("profile")
    p.add_argument("--check", action="store_true", help="exit 1 when the matrix has errors")
    p.set_defaults(func=cmd_profile)

    p = sub.add_parser("diff")
    p.add_argument("id", nargs="?")
    p.add_argument("--base", help="diff against this commit instead of the slice's base")
    p.add_argument("--stat", action="store_true", help="file summary only")
    p.add_argument("--since-review", metavar="LENS", help="only the change since this lens's last review")
    p.set_defaults(func=cmd_diff)

    p = sub.add_parser("check")
    p.add_argument("id", nargs="?")
    p.add_argument("--only", nargs="+")
    p.add_argument("--timeout", type=int, default=600)
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("receipt")
    p.add_argument("--review", required=True)
    p.add_argument("--slice")
    p.add_argument("--lens")
    p.set_defaults(func=cmd_receipt)

    p = sub.add_parser("waive")
    p.add_argument("check")
    p.add_argument("--id")
    p.add_argument("--reason", required=True, help="the user's own words")
    p.set_defaults(func=cmd_waive)

    dc = sub.add_parser("decide")
    dc.add_argument("--title")
    dc.add_argument("--class", dest="cls", choices=["foundational", "directional"])
    dc.add_argument("--decision")
    dc.add_argument("--why")
    dc.add_argument("--alternatives")
    dc.add_argument("--cost")
    dc.add_argument("--status", choices=["proposed", "accepted"], default="accepted")
    dc.add_argument("--slice")
    dc.add_argument("--user-words")
    dc.add_argument("--design", action="store_true", help="a design decision (the `artifact:` check looks for one)")
    dc.add_argument("--supersedes", action="append", default=[], metavar="D-NNN",
                    help="the live decision this one replaces (repeat); it moves to the archive")
    dc.add_argument("--tests", action="store_true",
                    help="the user approved the slice's acceptance tests (`next` then freezes them)")
    dsub = dc.add_subparsers(dest="action")
    p = dsub.add_parser("list")
    p.add_argument("--last", type=int, default=10)
    p.add_argument("--slice", help="only this slice's decisions")
    p.set_defaults(decide_func=cmd_decide_list)
    p = dsub.add_parser("show")
    p.add_argument("id")
    p.set_defaults(decide_func=cmd_decide_show)
    p = dsub.add_parser("set")
    p.add_argument("id")
    p.add_argument("--status", required=True, choices=["proposed", "accepted", "superseded"])
    p.add_argument("--by")
    p.set_defaults(decide_func=cmd_decide_set)
    dc.set_defaults(func=lambda a: (getattr(a, "decide_func", None) or cmd_decide)(a))

    bl = sub.add_parser("backlog").add_subparsers(dest="action", required=True)
    p = bl.add_parser("add")
    p.add_argument("--priority", required=True, choices=list(records.PRIORITIES))
    p.add_argument("--title", required=True)
    p.add_argument("--detail", help="steps, evidence or impact; written to backlog/B-NNN.md")
    p.add_argument("--slice")
    p.set_defaults(func=cmd_backlog)
    p = bl.add_parser("close")
    p.add_argument("ids", nargs="+", metavar="B-NNN")
    p.add_argument("--status", required=True, choices=["done", "wont-do"])
    p.add_argument("--note")
    p.set_defaults(func=cmd_backlog)
    p = bl.add_parser("top")
    p.add_argument("n", nargs="?", type=int, default=5)
    p.set_defaults(func=cmd_backlog)
    p = bl.add_parser("show")
    p.add_argument("id")
    p.set_defaults(func=cmd_backlog)

    p = sub.add_parser("note")
    p.add_argument("action", choices=["add", "list", "show"])
    p.add_argument("topic", nargs="?")
    p.add_argument("text", nargs="?")
    p.add_argument("--summary", help="one line on what the note is for (first add only)")
    p.add_argument("--by", default="lead", help="who writes the entry (a role, or the session's name)")
    p.set_defaults(func=cmd_note)

    p = sub.add_parser("source")
    p.add_argument("action", choices=["pin", "list", "check", "note"])
    p.add_argument("name", nargs="?")
    p.add_argument("version", nargs="?", help="pin: the version the code follows; note: the text")
    p.add_argument("--probe", help="pin: a command that prints the live version on its first line")
    p.set_defaults(func=cmd_source)

    p = sub.add_parser("lint")
    p.add_argument("files", nargs="*")
    p.add_argument("--all", action="store_true", help="every .wolfpack/ file with a template (CI)")
    p.set_defaults(func=cmd_lint)

    p = sub.add_parser("memory")
    p.add_argument("action", choices=["add", "replace", "remove", "show"])
    p.add_argument("text", nargs="?", default="")
    p.add_argument("--old")
    p.add_argument("--scope", choices=["project", "user"], default="project")
    p.set_defaults(func=cmd_memory)

    p = sub.add_parser("concept")
    p.add_argument("action", choices=["add", "remove", "list"])
    p.add_argument("terms", nargs="*")
    p.set_defaults(func=cmd_concept)

    p = sub.add_parser("seal")
    p.add_argument("--override", metavar="USER_WORDS",
                   help="seal although the challenger said NO-GO or NEEDS-RESEARCH; the user's own words")
    p.set_defaults(func=cmd_seal)
    sub.add_parser("migrate").set_defaults(func=cmd_migrate)
    p = sub.add_parser("chain")
    p.add_argument("--repair", action="store_true", help="put edited or removed receipts back from the git history")
    p.set_defaults(func=cmd_chain)
    sub.add_parser("merge").set_defaults(func=cmd_merge)
    p = sub.add_parser("renumber")
    p.add_argument("old", metavar="S-NNN|D-NNN|B-NNN")
    p.add_argument("new", nargs="?", help="default: the next free number")
    p.set_defaults(func=cmd_renumber)
    p = sub.add_parser("stats")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_stats)

    p = sub.add_parser("live", help="what runs now and what it cost, as text or as a page (no model)")
    what = p.add_mutually_exclusive_group()
    what.add_argument("--page", action="store_true", help="serve it as a page that updates itself, and print the link")
    what.add_argument("--stop", action="store_true", help="end the page")
    what.add_argument("--json", action="store_true", help="the same as data")
    what.add_argument("--serve", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("--host", help="the address to serve on (default: 127.0.0.1, this computer only)")
    p.add_argument("--port", type=int, help=f"default: the first free one from {live.PORT}")
    p.set_defaults(func=cmd_live)

    p = sub.add_parser("feedback", help="where Wolfpack got stuck: .wolfpack/feedback.md (no model)")
    p.add_argument("action", nargs="?", choices=["report", "add", "propose", "reset"], default="report")
    p.add_argument("text", nargs="*", default=[])
    p.add_argument("--since", help="only signals on or after YYYY-MM-DD")
    p.add_argument("--print", action="store_true", help="print the report")
    p.set_defaults(func=cmd_feedback)
    return ap


def main(argv=None):
    ap = parser()
    args, extra = ap.parse_known_args(argv)
    if extra:
        # Python < 3.12 argparse does not take an optional positional after an option
        # (`memory add --scope user "<text>"`); the text comes back here.
        if args.command == "memory" and not args.text and not any(e.startswith("-") for e in extra):
            args.text = " ".join(extra)
        else:
            ap.error("unrecognized arguments: " + " ".join(extra))
    if args.command == "decide" and args.action is None:
        missing = [n for n in ("title", "cls", "decision", "why") if not getattr(args, n)]
        if missing:
            ap.error("decide needs --title, --class, --decision and --why")
    if args.command == "memory" and args.action != "show" and not args.text:
        ap.error(f"memory {args.action} needs text")
    try:
        if args.command not in READ_ONLY and upgrade.newer_state(project_of(args)):
            raise Refused(upgrade.newer_note(project_of(args)) + "; nothing was changed")
        if args.command not in {*READ_ONLY, "setup"} and upgrade.old_line(project_of(args)):
            raise Refused(upgrade.OLD_NOTE)
        if args.command not in {*READ_ONLY, "merge"} and store.in_conflict(project_of(args)):
            raise Refused(".wolfpack/ is in the middle of a merge: run `wp merge` first")
        code = args.func(args)
        with contextlib.suppress(ValueError):  # a closed stdout has nothing to flush
            sys.stdout.flush()  # here, not at exit: a reader that is gone must not look like a failure
        return code
    except BrokenPipeError:  # only commands that print a file or JSON get here; say() goes on by itself
        no_reader()
        return 0
    except (Refused, records.Refused) as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:  # a read-only or missing .wolfpack/ (some sandboxes): one line, not a traceback
        reason = exc.strerror or str(exc)
        where = f" ({exc.filename})" if exc.filename else ""
        what = "cannot write .wolfpack/" if ".wolfpack" in str(exc.filename or "") or not exc.filename else "file error"
        print(f"refused: {what}: {reason}{where}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
