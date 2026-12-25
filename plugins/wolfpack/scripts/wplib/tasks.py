"""Steps and task packages (spec §5.1, §6).

A slice's tags (`--touches`) and checks decide its steps; `wp next` walks them. For the next step it
writes a task file that carries the WHAT (objective, acceptance criteria, the slice's decisions,
what to read, where to write, when it is done) and the HOW (the playbook of the builder's mode, the
light checklists of the touched disciplines, or the pack's lens review), picked by this script, not
by the model. Agents answer with a report (builder) or their review or research file.

Step completion comes from evidence: a builder step is done when its report says `done`; code and
fixes then face the command checks, run here; a review step is done when its lens receipt is CLEAR.
A BLOCK adds a fix step and one re-review; a second BLOCK goes to the user.
"""
import hashlib
import re

from . import fm, forms, paths, profile, receipts, records, store

TOUCHES = ("ui", "new-module", "schema", "auth", "payment", "personal-data", "dependency")
TOUCH_DISCIPLINES = {"ui": ("design", "accessibility"), "auth": ("security",), "payment": ("security",),
                     "personal-data": ("privacy",), "dependency": ("licensing",)}
MODELS = {"design": "sonnet", "architecture": "opus", "tests": "sonnet", "code": "sonnet", "fix": "sonnet", "review": "sonnet",
          "challenge": "sonnet", "research": "haiku"}
PLAYBOOKS = {"design": "design.md", "architecture": "architect.md", "tests": "tests.md", "code": "build.md",
             "fix": "fix.md"}
SKILL = paths.PLUGIN_ROOT / "skills" / "wolfpack"
CHALLENGE_ID = "brief-challenge"


class Refused(Exception):
    pass


def today():
    return store.now()[:10]


def disciplines_for(touches):
    return sorted({d for t in touches for d in TOUCH_DISCIPLINES.get(t, ())})


def artifact_path(sid):
    return f"prototypes/{sid}/"


def architecture_path(sid):
    return f"docs/architecture/{sid}.md"


def plan(touches, checks, first_greenfield=False, acceptance=False):
    """The steps of a slice, in order: [{role, mode}]. With acceptance tests, they come before the code."""
    steps = []
    if "ui" in touches:
        steps.append({"role": "builder", "mode": "design"})
    if {"new-module", "schema"} & set(touches) or first_greenfield:
        steps.append({"role": "builder", "mode": "architecture"})
    if acceptance:
        steps.append({"role": "builder", "mode": "tests"})
    steps.append({"role": "builder", "mode": "code"})
    for check in checks:
        if check.get("lens"):
            steps.append({"role": "verifier", "mode": check["lens"]})
    return steps


def number(snap, sid, steps):
    """Give new steps their task id and status; keep the ids of steps already known."""
    out = []
    for step in steps:
        if "task" not in step:
            snap["next_task"] = snap.get("next_task", 0) + 1
            step = {**step, "task": f"{sid}-{snap['next_task']}", "status": "open", "created": store.now()}
        out.append(step)
    return out


def replan(snap, sid, touches, checks, first_greenfield=False, acceptance=False):
    """After `slice amend`: the new plan, keeping the steps (and their state) that are still in it."""
    known = {(s["role"], s["mode"]): s for s in snap.get("steps", []) if not s.get("extra")}
    fresh = [known.get((s["role"], s["mode"]), s) for s in plan(touches, checks, first_greenfield, acceptance)]
    extras = [s for s in snap.get("steps", []) if s.get("extra") and s["status"] != "done"]
    return number(snap, sid, fresh + extras)


# --- reading the slice ------------------------------------------------------------------

def _items(text):
    text = re.sub(r"<!--.*?-->", "", text or "", flags=re.S)
    return [l.strip()[2:].strip() for l in text.splitlines() if l.strip().startswith("- ")]


def slice_parts(project, sid):
    path = project.slices / f"{sid}.md"
    fields, body = fm.split(path.read_text(encoding="utf-8"))
    criteria = _items(forms.section(body, "Acceptance criteria"))
    return {"fields": fields, "objective": " ".join((forms.section(body, "Objective") or "").split()) or "Pending",
            "criteria": criteria, "inputs": _items(forms.section(body, "Inputs")),
            "write": _items(forms.section(body, "Write scope")), "title": fields.get("title", sid),
            "acceptance": _items(forms.section(body, "Acceptance tests"))}


# --- frozen acceptance tests ----------------------------------------------------------------

def acceptance_files(project, globs):
    """Project files matching the acceptance-test globs, sorted, relative."""
    from . import gitfp
    return gitfp.matching_files(project.root, globs)


def acceptance_digest(project, globs):
    """A hash of the acceptance tests' paths and contents: it changes when any of them changes."""
    digest = hashlib.sha256()
    for rel in acceptance_files(project, globs):
        digest.update(rel.encode() + b"\0")
        try:
            digest.update((project.root / rel).read_bytes())
        except OSError:
            digest.update(b"<unreadable>")
    return digest.hexdigest()[:16]


def _pack_section(discipline, prefix):
    try:
        text = (SKILL / "packs" / discipline / "INDEX.md").read_text(encoding="utf-8")
    except OSError:
        return None
    m = re.search(rf"^## {re.escape(prefix)}[^\n]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return m.group(1).strip() if m else None


def _playbook(mode):
    text = (SKILL / "playbooks" / PLAYBOOKS[mode]).read_text(encoding="utf-8")
    text = re.sub(r"^# .*\n+", "", text, count=1).strip()
    return re.sub(r"^## ", "### ", text, flags=re.M)  # inside the task's `## How`


def _from(source, text):
    return f"<!-- from: {source} -->\n{text.strip()}"


def checklist_disciplines(project, disciplines):
    """Touched disciplines whose light checklist the builder gets: all but those the profile has at `none`.
    One at `full` is included: its review costs less when the builder already checked the basics."""
    prof = profile.read(project)
    rows = (prof or {}).get("rows", {})
    return [d for d in disciplines if not rows.get(d) or rows[d]["depth"] != "none"]


# --- writing a task ---------------------------------------------------------------------

def _bullets(items, empty="- none"):
    return "\n".join(f"- {i}" for i in items) if items else empty


def write_task(project, tid, values, fields):
    text = forms.instantiate("task", values, fields=fields, log=f"{today()} script: created by wp next.")
    rel = f".wolfpack/tasks/{tid}.md"
    problems = forms.check(text, rel)
    if problems:
        store.issue(project, "wp next", f"task {tid} does not fit its template: {'; '.join(problems)}")
        raise Refused(f"the task for {tid} does not fit templates/task.md: {'; '.join(problems)}")
    store.atomic_write(project.wp / "tasks" / f"{tid}.md", text)
    store.event(project, "task_written", task=tid, slice=fields.get("slice") or values.get("slice"),
                role=fields.get("role"), mode=values.get("mode"))
    return rel


def set_task_status(project, tid, status, note):
    path = project.wp / "tasks" / f"{tid}.md"
    if not path.exists():
        return
    fields, body = fm.split(path.read_text(encoding="utf-8"))
    if fields.get("status") == status:
        return
    fields["status"] = status
    store.atomic_write(path, fm.join(fields, forms.add_log(body, f"{today()} script: {note}"), block_lists=()))


def slice_task(project, sid, step, steps, snap, extra=None):
    """Write the task file for one step of a slice. Returns its path."""
    extra = extra or {}
    parts = slice_parts(project, sid)
    mode, role, tid = step["mode"], step["role"], step["task"]
    if not parts["criteria"] and mode in ("design", "tests", "code"):
        raise Refused(f"{sid} has no acceptance criteria; write them in .wolfpack/slices/{sid}.md first")
    position = [s["task"] for s in steps].index(tid) + 1
    criteria = [f"AC-{i}: {c}" for i, c in enumerate(parts["criteria"], 1)] or ["see the objective"]
    decisions = [f"{d}: {t}: {text[:220]}" for d, t, text in records.decisions_for(project, sid)]
    read = [f".wolfpack/slices/{sid}.md: the goal and notes", *parts["inputs"]]
    if mode in ("design", "architecture"):
        read.insert(0, ".wolfpack/brief.md: users, platforms, scope, constraints")
    for done in steps:
        if done["status"] in ("done", "partial") and done["role"] == "builder" \
                and (project.wp / "reports" / f"{done['task']}.md").exists():
            read.append(f".wolfpack/reports/{done['task']}.md: its `## For the next step`"
                        + (" and what it left (`## Remaining`)" if done["status"] == "partial" else ""))
    if (project.root / artifact_path(sid) / "spec.md").exists() and mode != "design":
        read.append(f"{artifact_path(sid)}spec.md: the design to build (sizes, tokens, states, timing); the decisions "
                    "name the chosen concept; open its HTML only for what the spec leaves out")
    elif (project.root / artifact_path(sid)).exists() and mode != "design":
        read.append(f"{artifact_path(sid)}: the chosen design")
    if (project.root / architecture_path(sid)).exists() and mode != "architecture":
        read.append(f"{architecture_path(sid)}: the technical design")
    frozen = snap.get("frozen") or {}
    if frozen and mode in ("code", "fix"):
        read.append(f"the approved acceptance tests ({', '.join(frozen['globs'])}): they define done; never change "
                    "them (a test you think is wrong is a question for the user)")
    disciplines = sorted(set(parts["fields"].get("disciplines") or []))
    checks = snap.get("checks", [])
    how, done_when, write = [], [], []
    if role == "builder":
        how.append(_from(f"playbooks/{PLAYBOOKS[mode]}", _playbook(mode)))
        light = checklist_disciplines(project, disciplines)
        if mode == "design":
            light = [d for d in light if d in ("design", "accessibility")]
        for d in light:
            section = _pack_section(d, "Light")
            if section:
                how.append(_from(f"packs/{d}/INDEX.md (light)", section))
        report = f".wolfpack/reports/{tid}.md"
        if mode == "design":
            write = [f"{artifact_path(sid)}**"]
            done_when = [f"{artifact_path(sid)}spec.md from {paths.TEMPLATES / 'design-spec.md'}: every value the code "
                         "step needs",
                         f"artifact:{artifact_path(sid)} (the lead records the user's pick with `decide --design --slice {sid}`)"]
        elif mode == "tests":
            write = parts["acceptance"]
            done_when = [f"a failing acceptance test for each AC in {', '.join(parts['acceptance'])}, run once to show "
                         "it fails for the right reason; product code unchanged",
                         f"the lead shows them to the user, who approves them (`decide --tests --slice {sid}`); "
                         "then they are frozen"]
        elif mode == "architecture":
            write = [architecture_path(sid)]
            done_when = [f"{architecture_path(sid)} written: modules, data, interfaces, risks, and a `## Slices` list "
                         "with each slice's title, acceptance criteria and touches"]
        else:
            write = parts["write"] or ["anything outside .wolfpack/ that the objective needs"]
            done_when = [f"{c['name']} (command, run by `wp next` after your report)"
                         + (f"; its bar: {c['bar']}. Meet it; do not polish past it" if c.get("bar") else "")
                         for c in checks if "run" in c]
            done_when += [f"{c['name']} (review, a later step)" for c in checks if c.get("lens")]
            if frozen:
                done_when.append(f"the approved acceptance tests pass, unchanged ({', '.join(frozen['globs'])})")
            outside = ((profile.read(project) or {}).get("commands") or {}).get("outside-sandbox")
            if outside:
                done_when.append(f"these only work outside the sandbox, so do not run them: {outside}. Where the "
                                 "work needs one, list it under `## For the lead to run` and go on")
            run = ((profile.read(project) or {}).get("commands") or {}).get("run")
            if run:
                done_when.append(f"you ran the app (`{run}`), used the changed part and tried one thing that should "
                                 "fail; what you saw is in the report")
        if extra.get("read"):
            read += extra["read"]
        write.append(report)
        done_when.append(f"{report} written from the report template, status done")
    else:  # verifier
        lens = mode
        section = _pack_section(lens, "The lens review")
        how.append(_from(f"packs/{lens}/INDEX.md (lens review)", section or f"Review for {lens}: correctness of the "
                         "change against the acceptance criteria."))
        how.append(f"Pack folder for the `ref/` files named above: {SKILL / 'packs' / lens}/")
        review = f".wolfpack/reviews/{sid}-{lens}.md"
        if step.get("rereview"):
            read.append(f"{review}: your first review; re-check only its BLOCK findings")
            read.append(f"the change since that review: `wp diff {sid} --since-review {lens}`")
        else:
            read.append(f"the change: `wp diff {sid} --stat`, then `wp diff {sid}`")
        write = [review]
        done_when = [f"{review} with its `Verdict:` line, and its receipt (`wp receipt --review {review}`)"]
    objective = extra.get("objective") or parts["objective"]
    values = {"id": tid, "slice": sid, "mode": mode,
              "title": f"{parts['title']}, step {position}/{len(steps)}: {role} {mode}",
              "objective": objective, "criteria": _bullets(criteria), "decisions": _bullets(decisions),
              "read": _bullets(read), "write": _bullets(write), "done": _bullets(done_when),
              "how": "\n\n".join(how)}
    fields = {"status": "open", "step": "review" if role == "verifier" else mode, "role": role,
              "model": step.get("model") or MODELS["review" if role == "verifier" else mode]}
    rel = write_task(project, tid, values, fields)
    if role == "builder":
        globs = [w for w in write if not w.startswith("anything ")]
        with store.ledger_tx(project) as ledger:
            ledger["builder_task"] = {"task": tid, "write": globs if parts["write"] or mode != "code" else []}
    return rel


def research_task(project, topic, question, purpose=None, model=None):
    tid = f"research-{topic}"
    values = {"id": tid, "slice": "none", "mode": "research", "title": question,
              "objective": f"Answer: {question}" + (f" (for {purpose})" if purpose else ""),
              "criteria": "- AC-1: the answer, with confidence and why\n- AC-2: every claim with its source URL "
                          "(or file) and the date retrieved",
              "decisions": "- none", "read": "- the web and the repository, as the question needs",
              "write": f"- .wolfpack/research/{topic}.md", "done": f"- .wolfpack/research/{topic}.md written "
                                                                    "from the research template",
              "how": "Follow your agent instructions (web research or repository map)."}
    fields = {"status": "open", "step": "research", "role": "scout", "model": model or MODELS["research"]}
    return write_task(project, tid, values, fields)


def challenge_task(project):
    """The challenger's package: the brief, the research so far and the product pack's verdict rules."""
    research = sorted(p.relative_to(project.root).as_posix() for p in (project.wp / "research").glob("*.md"))
    verdict = (SKILL / "packs" / "product" / "ref" / "mvp-and-verdict.md").read_text(encoding="utf-8")
    m = re.search(r"^## The verdict\n(.*?)(?=^## |\Z)", verdict, re.M | re.S)
    values = {"id": CHALLENGE_ID, "slice": "none", "mode": "product",
              "title": "Can and should this idea be built?",
              "objective": "Judge the idea in the brief before any work starts: technical feasibility, legal "
                           "blockers, platform rules, cost, competitors. Give the verdict and, for NO-GO, a smaller "
                           "alternative.",
              "criteria": "- AC-1: each risk with its kind, severity and a source (URL and date, or a file)\n"
                          "- AC-2: one verdict: GO, GO-WITH-CHANGES, NEEDS-RESEARCH or NO-GO\n"
                          "- AC-3: for NO-GO, a smaller alternative that tests the riskiest assumption",
              "decisions": _bullets([f"{d}: {t}: {x[:220]}" for d, t, x in records.decisions_for(project, "none")]),
              "read": _bullets([".wolfpack/brief.md", *research,
                                f"{SKILL / 'packs' / 'product' / 'ref' / 'discovery-checklist.md'}: what a brief must settle"]),
              "write": "- .wolfpack/reviews/brief-product.md",
              "done": "- .wolfpack/reviews/brief-product.md with its `Verdict:` line, and its receipt "
                      "(`wp receipt --review .wolfpack/reviews/brief-product.md`)",
              "how": _from("packs/product/ref/mvp-and-verdict.md (The verdict)", m.group(1) if m else "")}
    fields = {"status": "open", "step": "challenge", "role": "challenger", "model": MODELS["challenge"]}
    return write_task(project, CHALLENGE_ID, values, fields)


def report_of(project, tid):
    """(status, questions, found) of a report, or None when there is none yet."""
    path = project.wp / "reports" / f"{tid}.md"
    if not path.exists():
        return None
    text = path.read_text(encoding="utf-8")
    fields, body = fm.split(text)

    def table(title):
        rows = []
        for line in (forms.section(body, title) or "").splitlines():
            cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
            if line.strip().startswith("|") and not all(set(c) <= set("-: ") for c in cells):
                rows.append(cells)
        return rows[1:]
    return {"status": fields.get("status"), "questions": table("Questions"), "found": table("Found"),
            "remaining": _items(forms.section(body, "Remaining")),
            "lead_run": _items(forms.section(body, "For the lead to run")),
            "problems": forms.check(text, f".wolfpack/reports/{tid}.md")}


def receipt_state(project, sid, check, fp, checks):
    """CLEAR | BLOCK | INCONCLUSIVE | WAIVED | MISSING for one check on the current code (carry counts)."""
    left = {o["check"]: o["verdict"] for o in receipts.outstanding(project, sid, checks, fp)}
    if check["name"] not in left:
        return "CLEAR"
    return left[check["name"]]
