"""Files that grow: decisions and the backlog, as index + detail + archive (spec §7.3).

Only this module writes the index files (decisions.md, backlog.md): one line per live record.
Detail lives in decisions/D-NNN.md and backlog/B-NNN.md. Closed and superseded records move to
archive/; nothing is deleted. The model reads them through `wp`, not by reading the whole file.
"""
import random
import re

from . import fm, forms, gitfp, store

PRIORITIES = ("P0", "P1", "P2")
BACKLOG_WARN_LINES = 60


class Refused(Exception):
    pass


# --- tables ----------------------------------------------------------------------------

def _esc(text):
    return " ".join(str(text).split()).replace("|", "\\|")


def _unesc(text):
    return text.strip().replace("\\|", "|")


def rows(path):
    """The rows of the first table in an index file, as lists of cells."""
    try:
        return parse_rows(path.read_text(encoding="utf-8"))
    except OSError:
        return []


def parse_rows(text):
    out, seen_header = [], False
    for line in text.splitlines():
        if not line.strip().startswith("|"):
            if seen_header and out:
                break
            continue
        cells = [_unesc(c) for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
        if not seen_header:
            seen_header = True
            continue
        if all(set(c) <= set("-: ") for c in cells):
            continue
        out.append(cells)
    return out


def _row_lines(table):
    return "".join("| " + " | ".join(_esc(c) for c in row) + " |\n" for row in table)


def write_index(path, kind, table):
    store.atomic_write(path, forms.instantiate(kind).rstrip("\n") + "\n" + _row_lines(table))


def table_text(text, table):
    """An index file's text with other rows: everything up to the line under the table's heading stays."""
    head = re.match(r".*?^\|[^\n]*\n\|[-| :]+\|\n", text, re.M | re.S)
    return (head.group(0) if head else text.rstrip("\n") + "\n") + _row_lines(table)


IDS_STEP = 100
FOLDERS = {"S": "slices", "D": "decisions", "B": "backlog"}


def _git(project, *args):
    try:
        return gitfp._git(project.root, *args).decode("utf-8", errors="replace")
    except (RuntimeError, OSError, gitfp.subprocess.TimeoutExpired):
        return ""


def branch_numbers(project, prefix):
    """The numbers on the branches that git knows here and that are not merged into this one (the newest 50)."""
    refs = _git(project, "for-each-ref", "--no-merged", "HEAD", "--sort=-committerdate", "--count=50",
                "--format=%(refname)", "refs/heads", "refs/remotes").split()
    out = set()
    for ref in refs:
        text = _git(project, "ls-tree", "--name-only", ref, f".wolfpack/{FOLDERS[prefix]}/")
        if prefix == "B":  # an item without detail is only in the list
            text += _git(project, "show", f"{ref}:./.wolfpack/backlog.md")
        out |= {int(n) for n in re.findall(rf"\b{prefix}-(\d+)\b", text)}
    return out


def _on_side_branch(project):
    name = _git(project, "rev-parse", "--abbrev-ref", "HEAD").strip()
    default = _git(project, "rev-parse", "--abbrev-ref", "origin/HEAD").strip().removeprefix("origin/")
    return bool(name) and name not in ("main", "master", default)


def take_range(project):
    """Give this checkout a free hundred without being asked, when it works on a branch of a project whose sessions
    use ranges (a number is far above the count of slices). Two new sessions cannot see each other, so each takes
    a random one."""
    slices = numbers_of(project, "S", project.slices)
    if not slices or max(slices) < len(slices) + IDS_STEP or not _on_side_branch(project):
        return None
    used = {n // IDS_STEP for n in slices | numbers_of(
        project, "D", project.wp / "decisions", project.wp / "archive" / "decisions", project.file("decisions.md"))
        | numbers_of(project, "B", *backlog_places(project))}
    free = [h for h in range(1, 100) if h not in used]
    if not free:
        return None
    start = random.choice(free) * IDS_STEP
    with store.ledger_tx(project) as ledger:
        ledger["ids_from"] = start
    print(f"note: other sessions work on branches of their own, so new numbers of this checkout start at {start} "
          "(`wp ids off` ends it)")
    return start


def next_id(project, prefix, *places):
    """The next free number, or the next one of this checkout's range (`wp ids`)."""
    start = store.load_ledger(project).get("ids_from")
    if start is None:
        start = take_range(project)
    numbers = numbers_of(project, prefix, *places)
    if start:
        numbers = {n for n in numbers if start <= n < start + IDS_STEP}
        if start + IDS_STEP - 1 in numbers:
            raise Refused(f"the range {prefix}-{start} to {prefix}-{start + IDS_STEP - 1} is full: take another with "
                          "`wp ids <start>`")
    return f"{prefix}-{(max(numbers) + 1) if numbers else start or 1:03d}"


def numbers_of(project, prefix, *places):
    """The numbers in use: here, and on the other branches that git knows."""
    numbers = []
    for place in places:
        if place.is_dir():
            numbers += [int(m.group(1)) for p in place.glob(f"{prefix}-*.md")
                        for m in [re.match(rf"{prefix}-(\d+)\.md$", p.name)] if m]
        elif place.is_file():
            numbers += [int(n) for n in re.findall(rf"\b{prefix}-(\d+)\b", place.read_text(encoding="utf-8"))]
    return {*numbers, *branch_numbers(project, prefix)}


def _today():
    return store.now()[:10]


# --- decisions -------------------------------------------------------------------------

def decision_rows(project):
    """[{id, title, status, slice}] of live decisions, oldest first. A merge can bring back the row of a superseded
    one, or one row twice; those do not count."""
    out = {}
    for r in rows(project.file("decisions.md")):
        row = dict(zip(("id", "title", "status", "slice"), (r + [""] * 4)[:4]))
        gone = not (project.wp / "decisions" / f"{row['id']}.md").exists() and decision_file(project, row["id"])
        if not gone:
            out[row["id"], row["title"]] = row
    return list(out.values())


def decision_file(project, did):
    for path in (project.wp / "decisions" / f"{did}.md", project.wp / "archive" / "decisions" / f"{did}.md"):
        if path.exists():
            return path
    return None


def add_decision(project, title, cls, decision, why, status="accepted", slice_id=None, alternatives=None,
                 cost=None, user_words=None, area="general", by="lead"):
    did = next_id(project, "D", project.wp / "decisions", project.wp / "archive" / "decisions", project.file("decisions.md"))
    values = {"id": did, "title": title, "decision": decision, "why": why, "slice": slice_id or "none",
              "date": _today(), "alternatives": alternatives or "", "cost": cost or "",
              "user_words": f'"{user_words}"' if user_words else ""}
    text = forms.instantiate("decision", values, fields={"status": status, "class": cls, "area": area},
                             log=f"{_today()} {by}: recorded ({cls}, {status}).", drop_empty=True)
    store.atomic_write(project.wp / "decisions" / f"{did}.md", text)
    table = [[r["id"], r["title"], r["status"], r["slice"]] for r in decision_rows(project)]
    table.append([did, title, status, slice_id or "-"])
    write_index(project.file("decisions.md"), "decisions", table)
    store.event(project, "decide", id=did, title=title, cls=cls, status=status)
    return did


def set_decision(project, did, status, by_id=None, who="lead"):
    path = project.wp / "decisions" / f"{did}.md"
    if not path.exists():
        raise Refused(f"no live decision {did}")
    fields, body = fm.split(path.read_text(encoding="utf-8"))
    fields["status"] = status
    if status == "superseded":
        fields["path"] = f".wolfpack/archive/decisions/{did}.md"
    note = f"{_today()} {who}: status {status}" + (f", superseded by {by_id}" if by_id else "") + "."
    text = forms.add_log(fm.join(fields, body, block_lists=()), note)
    table = [[r["id"], r["title"], r["status"], r["slice"]] for r in decision_rows(project)]
    if status == "superseded":
        store.atomic_write(project.wp / "archive" / "decisions" / f"{did}.md", text)
        path.unlink()
        table = [r for r in table if r[0] != did]
    else:
        store.atomic_write(path, text)
        table = [r[:2] + [status] + r[3:] if r[0] == did else r for r in table]
    write_index(project.file("decisions.md"), "decisions", table)
    store.event(project, "decide_set", id=did, status=status, by=by_id)


def decisions_for(project, slice_id):
    """Live decisions a task for this slice needs: the slice's own, and foundational ones for the whole
    project. [(id, title, decision text)]."""
    out = []
    for row in decision_rows(project):
        path = decision_file(project, row["id"])
        if path is None:
            continue
        fields, body = fm.split(path.read_text(encoding="utf-8"))
        own = row["slice"] == slice_id
        project_wide = row["slice"] in ("", "-", "none") and fields.get("class") == "foundational"
        if (own or project_wide) and row["status"] == "accepted":
            text = " ".join((forms.section(body, "Decision") or "").split())
            out.append((row["id"], row["title"], text))
    return out


# --- backlog ---------------------------------------------------------------------------

def backlog_places(project):
    """Where backlog numbers are."""
    return (project.wp / "backlog", project.wp / "archive" / "backlog", project.file("backlog.md"),
            *sorted((project.wp / "archive").glob("backlog-*.md")))


def backlog_rows(project):
    """[{id, priority, title, detail}] of open items, in index order. A merge can bring back the row of a closed
    item, or one row twice; those do not count."""
    closed = {(r[0], r[2]) for path in (project.wp / "archive").glob("backlog-*.md") for r in rows(path) if len(r) > 2}
    out = {}
    for r in rows(project.file("backlog.md")):
        row = dict(zip(("id", "priority", "title", "detail"), (r + [""] * 4)[:4]))
        if (row["id"], row["title"]) not in closed:
            out[row["id"], row["title"]] = row
    return list(out.values())


def heal(project):
    """Write the two lists again where they hold rows that do not count. {file: the numbers taken out}."""
    out = {}
    for name, kind, table in (
            ("decisions.md", "decisions", [[r["id"], r["title"], r["status"], r["slice"]] for r in decision_rows(project)]),
            ("backlog.md", "backlog", _backlog_table(backlog_rows(project)))):
        before = [r[0] for r in rows(project.file(name))]
        if len(before) != len(table):
            write_index(project.file(name), kind, table)
            for row in table:
                before.remove(row[0])
            out[name] = before
    return out


def _backlog_table(items):
    return [[i["id"], i["priority"], i["title"], i["detail"] or "-"] for i in items]


def add_backlog(project, priority, title, detail=None, slice_id=None, by="lead"):
    if priority not in PRIORITIES:
        raise Refused(f"priority must be one of {', '.join(PRIORITIES)}")
    bid = next_id(project, "B", *backlog_places(project))
    link = "-"
    if detail:
        text = forms.instantiate("backlog-item", {"id": bid, "title": title, "detail": detail,
                                                  "slice": slice_id or "none"},
                                 fields={"priority": priority}, log=f"{_today()} {by}: added.", drop_empty=True)
        store.atomic_write(project.wp / "backlog" / f"{bid}.md", text)
        link = f"backlog/{bid}.md"
    items = backlog_rows(project) + [{"id": bid, "priority": priority, "title": title, "detail": link}]
    write_index(project.file("backlog.md"), "backlog", _backlog_table(items))
    store.event(project, "backlog_add", id=bid, priority=priority, title=title)
    lines = len(project.file("backlog.md").read_text(encoding="utf-8").splitlines())
    warning = (f"the backlog index has {lines} lines (over {BACKLOG_WARN_LINES}): review the P2 items with the user"
               if lines > BACKLOG_WARN_LINES else None)
    return bid, warning


def close_backlog(project, bid, status, note="", by="lead"):
    items = backlog_rows(project)
    item = next((i for i in items if i["id"] == bid), None)
    if item is None:
        raise Refused(f"no open backlog item {bid}")
    year = _today()[:4]
    archive = project.wp / "archive" / f"backlog-{year}.md"
    old = rows(archive) if archive.exists() else []
    if not archive.exists():
        store.atomic_write(archive, forms.instantiate("backlog-archive", {"year": year}))
    table = old + [[bid, item["priority"], item["title"], status, _today(), note or "-"]]
    text = forms.instantiate("backlog-archive", {"year": year}).rstrip("\n") + "\n"
    text += "".join("| " + " | ".join(_esc(c) for c in row) + " |\n" for row in table)
    store.atomic_write(archive, text)
    detail = project.wp / "backlog" / f"{bid}.md"
    if detail.exists():
        fields, body = fm.split(detail.read_text(encoding="utf-8"))
        fields["status"] = status
        fields["path"] = f".wolfpack/archive/backlog/{bid}.md"
        moved = forms.add_log(fm.join(fields, body, block_lists=()), f"{_today()} {by}: closed as {status}."
                              + (f" {note}" if note else ""))
        store.atomic_write(project.wp / "archive" / "backlog" / f"{bid}.md", moved)
        detail.unlink()
    write_index(project.file("backlog.md"), "backlog", _backlog_table([i for i in items if i["id"] != bid]))
    store.event(project, "backlog_close", id=bid, status=status, note=note)


def top_backlog(project, n=5):
    items = backlog_rows(project)
    order = {p: i for i, p in enumerate(PRIORITIES)}
    return sorted(items, key=lambda i: order.get(i["priority"], 9))[:n]
