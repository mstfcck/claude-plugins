"""Branches that worked at the same time: finish their merge, renumber a record, repair the receipt chain.

git merges lines, but the state is records. So the state files are merged here from the three versions that git
keeps in a conflict (the common one, this branch's, the other branch's), never from the conflict markers.
"""
import json
import os
import re
from pathlib import Path

from . import fm, gitfp, paths, receipts, records, store

MISSING = object()
MARKER = re.compile(r"^(<<<<<<< |>>>>>>> )", re.M)
TABLES = re.compile(r"^(decisions|backlog|archive/backlog-\d+)\.md$")
MADE = {"slice_new": "S", "decide": "D", "backlog_add": "B"}  # the event that makes a number
RECORD_ID = re.compile(r"^([SDB])-\d+$")
MAINS = ("origin/HEAD", "origin/main", "origin/master", "main", "master")


def git(project, *args):
    """The output of a git command, or None when it fails."""
    try:
        return gitfp._git(project.root, *args).decode("utf-8", errors="replace")
    except (RuntimeError, OSError, gitfp.subprocess.TimeoutExpired):
        return None


def _read(path):
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def _lines(text):
    return [l for l in (text or "").splitlines() if l.strip()]


# --- merge -----------------------------------------------------------------------------

def unmerged(project):
    """{path in .wolfpack/: {1: common, 2: this branch, 3: the other branch}} of the files in conflict."""
    out = {}
    for row in (git(project, "ls-files", "-u", "-z", "--", paths.WOLFPACK) or "").split("\0"):
        if not row:
            continue
        meta, path = row.split("\t", 1)
        _, sha, stage = meta.split()
        out.setdefault(path.removeprefix(paths.WOLFPACK + "/"), {})[int(stage)] = git(project, "cat-file", "blob", sha)
    return out


def merge_lines(ours, theirs):
    """The lines of both sides, unchanged: this branch's file, then what only the other one has."""
    have = set(_lines(ours))
    return "".join(l + "\n" for l in [*_lines(ours), *(l for l in _lines(theirs) if l not in have)])


def three_way(base, ours, theirs, path=(), kept=None):
    """One value from three. Where both sides changed it, this branch's stays and `kept` names the place."""
    if len(path) == 2 and path[0] == "fix_counts" and MISSING not in (ours, theirs):
        return max(0, ours + theirs - (0 if base is MISSING else base))  # both counted: add what each one added
    if theirs == base or (ours == theirs and path != ("fix_counts",)):
        return ours
    if ours == base or ours is MISSING:
        return theirs
    if theirs is MISSING:
        return ours
    new_twice = base is MISSING and len(path) == 2 and path[0] == "slices"  # two different slices, one number
    if isinstance(ours, dict) and isinstance(theirs, dict) and not new_twice:
        old = base if isinstance(base, dict) else {}
        out = {}
        for key in [*ours, *(k for k in theirs if k not in ours)]:
            value = three_way(old.get(key, MISSING), ours.get(key, MISSING), theirs.get(key, MISSING), (*path, key), kept)
            if value is not MISSING:
                out[key] = value
        return out
    if path in (("open_questions",), ("parallel",)):
        old = base if isinstance(base, list) else []
        return [x for x in ours if x not in old or x in theirs] + [x for x in theirs if x not in old and x not in ours]
    if path == ("setup_version",):
        return max(ours, theirs, key=paths.version_key)
    if kept is not None:
        kept.append(".".join(path))
    return ours


def merge_ledger(base, ours, theirs):
    """(ledger, the places where both branches changed the same value)."""
    kept = []
    return three_way(json.loads(base) if base else {}, json.loads(ours), json.loads(theirs), (), kept), kept


def merge_table(base, ours, theirs):
    """Rows by number and title, so two records with one number both stay."""
    def table(text):
        title = 1 if "type: decisions" in (text or "") else 2
        return {(r[0], r[title] if len(r) > title else ""): r for r in records.parse_rows(text or "")}
    return list(three_way(table(base), table(ours), table(theirs)).values())


def finish(project):
    """Merge the state files that are in conflict, stage them, and correct the lists.
    Returns (what was done, the files that are left for a person, notes)."""
    done, left, notes = [], [], []
    with store.locked(project):
        for rel, side in sorted(unmerged(project).items()):
            base, ours, theirs = side.get(1), side.get(2), side.get(3)
            text = None
            if ours is not None and theirs is not None:
                if re.match(r"state/[a-z]+\.jsonl$", rel):
                    text = merge_lines(ours, theirs)
                elif rel == "state/ledger.json":
                    try:
                        ledger, kept = merge_ledger(base, ours, theirs)
                    except ValueError:
                        left.append(rel)
                        continue
                    text = json.dumps(ledger, indent=2, sort_keys=True) + "\n"
                    if kept:
                        notes.append("both branches changed these ledger values, and this branch's stay: " + ", ".join(kept))
                elif TABLES.match(rel):
                    head = [l for l in ours.splitlines() if not l.startswith("|")]
                    text = records.table_text(ours, merge_table(base, ours, theirs)) if head else None
            if text is None:
                left.append(rel)
                continue
            store.atomic_write(project.wp / rel, text)
            git(project, "add", "--", f"{paths.WOLFPACK}/{rel}")
            done.append(rel)
        if not {"decisions.md", "backlog.md"} & set(left):
            for name, ids in records.heal(project).items():
                notes.append(f"{name}: took out {', '.join(ids)} (closed or superseded before the merge)")
                if git(project, "rev-parse", "-q", "--verify", "MERGE_HEAD"):
                    git(project, "add", "--", f"{paths.WOLFPACK}/{name}")
    return done, left, notes


# --- what a merge can leave wrong --------------------------------------------------------

def conflicted(path):
    return bool(MARKER.search(_read(path) or ""))


def doubles(project):
    """{number: titles} of the numbers that more than one branch gave out."""
    made = {}
    for ev in store.read_jsonl(project.events):
        rid = ev.get("slice") if ev.get("event") == "slice_new" else ev.get("id")
        if ev.get("event") in MADE and rid:
            made.setdefault(rid, {})[(ev.get("ts"), ev.get("title"))] = ev.get("title") or "?"
    return {rid: list(t.values()) for rid, t in made.items() if len(t) > 1}


def differences(project):
    """Where the slice files and the ledger do not say the same."""
    ledger = store.load_ledger(project)
    running = {s for s in (ledger.get("active_slice"), *ledger.get("parallel", [])) if s}
    out = []
    for path in sorted(project.slices.glob("S-*.md")):
        status = fm.split(_read(path) or "")[0].get("status")
        if status in ("active", "awaiting-user") and path.stem not in running:
            out.append(f"{path.stem}: its file says {status}, but the ledger does not run it. Go on with "
                       f"`wp slice resume {path.stem}`, or, if its work is merged or dropped, close it with "
                       f"`wp slice drop {path.stem} --reason \"…\"`")
        elif status in ("done", "dropped") and path.stem in running:
            out.append(f"{path.stem}: its file says {status}, but the ledger still runs it. Close it with "
                       f"`wp slice drop {path.stem} --reason \"{status} before the merge\"`")
    return out


# --- renumber ----------------------------------------------------------------------------

def _main_base(project):
    """The last commit that this branch shares with main, or None when there is no main to compare with."""
    here = (git(project, "rev-parse", "--abbrev-ref", "HEAD") or "").strip()
    for ref in MAINS:
        if ref != here and git(project, "rev-parse", "-q", "--verify", ref + "^{commit}"):
            return (git(project, "merge-base", "HEAD", ref) or "").strip() or None
    return None


def _files(project, old):
    """The text files that can name a record: .wolfpack/ without the CI copy and the receipts, and a slice's
    own prototypes and technical design."""
    for path in sorted(project.wp.rglob("*")):
        rel = path.relative_to(project.wp).as_posix()
        if path.is_file() and not rel.startswith("ci/") and path not in (project.receipts, project.lock) \
                and path.suffix != ".log":
            yield path
    yield from sorted(p for p in (project.root / "prototypes" / old).rglob("*") if p.is_file())
    design = project.root / "docs" / "architecture" / f"{old}.md"
    if design.is_file():
        yield design


def renumber(project, old, new=None):
    """Give a record of this branch another number, in every place that names it. Receipts are signed, so they stay
    as they are: a `renumber` event says which of them now count for the new number (receipts.read).
    Returns (the new number, files of the product that still name the old one)."""
    m = RECORD_ID.match(old)
    if not m or (new and not re.match(rf"^{m.group(1)}-\d{{3,}}$", new)):
        raise records.Refused("name a slice, decision or backlog number, and a new one of the same kind (S-300)")
    if git(project, "rev-parse", "-q", "--verify", "MERGE_HEAD") or unmerged(project):
        raise records.Refused("a merge is open, so the records of both branches are mixed. Run `git merge --abort`, "
                              f"then `wp renumber {old}`, commit, and merge again")
    word = re.compile(rf"\b{re.escape(old)}\b")
    base = _main_base(project)

    def before(path):
        rel = path.relative_to(project.root).as_posix()
        return git(project, "show", f"{base}:./{rel}") or "" if base else ""

    def makes(text, rid):
        return any(json.loads(l).get("slice" if m.group(1) == "S" else "id") == rid and json.loads(l).get("event") in MADE
                   for l in _lines(text) if rid in l and l.startswith("{") and l.endswith("}"))

    events = _read(project.events) or ""
    if not makes(events, old) and not (project.slices / f"{old}.md").exists():
        raise records.Refused(f"no record {old} on this branch")
    if base and (makes(before(project.events), old) or word.search(before(project.file("decisions.md")))
                 or before(project.slices / f"{old}.md")):
        raise records.Refused(f"{old} is already in main, and receipts and other branches name it there. Only a number "
                              "that this branch made can change")
    places = {"S": (project.slices,), "D": (project.wp / "decisions", project.wp / "archive" / "decisions",
                                            project.file("decisions.md")),
              "B": records.backlog_places(project)}[m.group(1)]
    if new and int(new[2:]) in records.numbers_of(project, m.group(1), *places):
        raise records.Refused(f"{new} is taken")
    new = new or records.next_id(project, m.group(1), *places)
    with store.locked(project):
        moved = [r["run_id"] for r in receipts.read(project) if r.get("slice") == old and r.get("run_id")]
        files = list(_files(project, old))
        for path in files:
            text = _read(path)
            if text is None or not word.search(text):
                continue
            keep = set(before(path).splitlines())  # a line that main has too means main's record
            store.atomic_write(path, "".join(l if l.rstrip("\r\n") in keep else word.sub(new, l)
                                             for l in text.splitlines(keepends=True)))
        roots = [project.wp, project.root / "prototypes", project.root / "docs" / "architecture"]
        for top in roots:
            for folder, dirs, names in os.walk(top, topdown=False):
                if (project.wp / "ci") in (Path(folder), *Path(folder).parents):
                    continue
                for name in [*names, *dirs]:
                    if word.search(name):
                        os.rename(os.path.join(folder, name), os.path.join(folder, word.sub(new, name)))
        store.event(project, "renumber", old=old, new=new, runs=moved)
    named = git(project, "grep", "-l", "-w", "-F", old, "--", ".", gitfp.EXCLUDE) or ""
    return new, named.splitlines()


# --- the receipt chain ---------------------------------------------------------------------

def plan_repair(project):
    """(the lines of an intact chain, what was put back, the problem that stays or None). The originals of edited
    and removed receipts come from the git history. An edited copy goes, unless a later receipt names it."""
    lines = _lines(_read(project.receipts))
    if any(MARKER.match(l) for l in lines):
        return lines, [], "the file has conflict markers: run `wp merge`"
    by_hash, first = {}, {}  # every receipt that was ever committed; the first line of each run is the original
    rel = project.receipts.relative_to(project.root).as_posix()
    for row in (git(project, "log", "--all", "--topo-order", "--reverse", "-m", "-p", "--format=", "--", rel) or "").splitlines():
        if row.startswith("+{"):
            line = row[1:]
            try:
                run = json.loads(line).get("run_id")
            except ValueError:
                continue
            by_hash[receipts._line_hash(line)] = line
            first.setdefault(run, line)

    def names(line):
        record = json.loads(line)
        return [h for h in (record.get("prev"), *record.get("merges", [])) if h]

    out, seen = [], set()
    for i, line in enumerate(lines, 1):
        waiting = [line]
        while waiting:  # each receipt after the ones it names, and an edited copy after its original
            top = waiting[-1]
            if receipts._line_hash(top) in seen:
                waiting.pop()
                continue
            try:
                original = first.get(json.loads(top).get("run_id"), top)
                wanted = [h for h in names(top) if h not in seen]
            except ValueError:
                return lines, [], f"line {i} is not JSON"
            if any(h not in by_hash for h in wanted):
                return lines, [], f"line {i} names a receipt that is not in the git history"
            need = [by_hash[h] for h in wanted]
            if original != top and receipts._line_hash(original) not in seen:
                need.append(original)
            if need:
                waiting += need
                continue
            seen.add(receipts._line_hash(top))
            out.append(waiting.pop())
    have, named = set(lines), {h for line in out for h in names(line)}
    back = [json.loads(line) for line in out if line not in have]
    restored = {r.get("run_id") for r in back}
    ok = [line for line in out if json.loads(line).get("run_id") not in restored
          or line == first[json.loads(line)["run_id"]] or receipts._line_hash(line) in named]
    return ok, back, None


def repair_chain(project):
    with store.locked(project):
        lines, back, problem = plan_repair(project)
        if not problem and back:
            store.atomic_write(project.receipts, "".join(l + "\n" for l in lines))
            store.event(project, "chain_repair", runs=[r.get("run_id") for r in back])
    return back, problem
