"""Bring a project's `.wolfpack/` to the standard of the installed plugin version.

The templates are the standard (forms.py). plan() compares the project with them: missing folders and
files, and missing frontmatter fields and sections of the project files. Content is only ever added,
never changed or removed. What needs a judgement (a new discipline's depth, a sealed brief, a slice in
work) is listed for the lead instead. A change that adding cannot express, such as a renamed section,
needs a schema step: SCHEMA_VERSION in store.py with an entry in MIGRATIONS (wolfpack.py).
"""
import json
import re

from . import fm, forms, paths, profile, store

FORMS = {"brief.md": "brief", "profile.md": "profile", "decisions.md": "decisions", "backlog.md": "backlog"}
FILES = ["memory.md", "lessons.md"]
GIT_FILES = [".gitignore", ".gitattributes"]  # templates without the dot
DIRS = ["slices", "decisions", "backlog", "tasks", "reports", "research", "reviews", "notes", "archive",
        "state/logs"]


def newer_state(project):
    """The schema of a `.wolfpack/` that a newer Wolfpack wrote, or None when this version can write it."""
    version = store.load_ledger(project).get("schema_version") if project.initialized else None
    return version if isinstance(version, int) and version > store.SCHEMA_VERSION and version != store.OLD_LINE else None


OLD_NOTE = (".wolfpack/ comes from a private Wolfpack version before 0.1.0 (numbered up to 0.8.5). `wp setup --convert` "
            "moves it to this version and keeps its content. Ask the user first.")


def old_line(project):
    return project.initialized and store.load_ledger(project).get("schema_version") == store.OLD_LINE


def convert(project):
    """Move a project of the old line here. Its records have the same shape; only the format number differs, and
    its version numbers must not count as newer than this one."""
    with store.ledger_tx(project) as ledger:
        ledger["schema_version"] = 1
        for key in ("newest_release", "version_noted", "setup_version", "setup_seen"):
            ledger.pop(key, None)
    return ["the state of the version line before 0.1.0 now has this line's format"]


def newer_note(project):
    return (f".wolfpack/ has format {newer_state(project)}, but Wolfpack {paths.plugin_version()} knows formats up to "
            f"{store.SCHEMA_VERSION}: a newer Wolfpack wrote it. Update the plugin and restart Claude Code")


def last_setup(ledger):
    """The version whose standard the project was last brought to (older projects: the one that last ran)."""
    seen = [v for v in (ledger.get("setup_version"), ledger.get("setup_seen")) if v]
    return max(seen, key=paths.version_key) if seen else ledger.get("plugin_version")


def _read(path):
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return None


def _section_block(tbody, title):
    m = re.search(rf"^## {re.escape(title)}[^\n]*\n.*?(?=^## |\Z)", tbody, re.M | re.S)
    return m.group(0).rstrip("\n") + "\n"


def _insert(body, tbody, title):
    """Add a template section to a body, before the next template section that the body has."""
    order = [t for t, _ in forms.sections(tbody)]
    block = _section_block(tbody, title)
    for later in order[order.index(title) + 1:]:
        m = re.search(rf"^## {re.escape(later)}[ \t]*$", body, re.M)
        if m:
            return body[:m.start()] + block + "\n" + body[m.start():]
    return body.rstrip("\n") + "\n\n" + block


def complete(kind, text, sealed=False):
    """(new text, what was added, what is left) for one project file against its template."""
    fields, body = fm.split(text)
    if fields.get("type") != kind:
        return text, [], [f"no frontmatter `type: {kind}`; compare it with templates/{kind}.md"]
    tfields, tbody = forms.load(kind)
    seed = fm.split(forms.instantiate(kind))[0]
    if sealed:
        seed["status"] = "sealed"
    added, left = [], []
    missing = [k for k in tfields if k not in fields]
    if missing:
        added.append("field " + ", ".join(f"`{k}`" for k in missing))
        fields = {**{k: fields.get(k, seed[k]) for k in tfields}, **fields}
    present = {t for t, _ in forms.sections(body)}
    for title, optional in forms.sections(tbody):
        if optional or title in present:
            continue
        if sealed and title != "Log":  # a new section changes the sealed content: the user decides
            left.append(f"the sealed brief has no `## {title}`: fill it with the user and seal it again")
            continue
        body = _insert(body, tbody, title)
        added.append(f"section `{title}`")
    return (fm.join(fields, body, block_lists=()) if added else text), added, left


def moved(text, rel):
    """A file's text with its new place in the frontmatter's `path`."""
    fields, body = fm.split(text)
    if not fields.get("path") or fields["path"] == rel:
        return text
    return fm.join({**fields, "path": rel}, body, block_lists=())


def plan(project):
    """({relative path: new text, or None for a folder}, [what is added], [what needs a judgement])."""
    writes, added, left = {}, [], []
    for name in DIRS:
        if name != "state/logs" and not (project.wp / name).is_dir():  # git does not keep empty folders
            writes[name] = None
    sealed = bool(store.load_ledger(project).get("brief_hash"))
    for name, kind in FORMS.items():
        text = _read(project.file(name))
        if text is None:
            writes[name] = forms.instantiate(kind)
            added.append(f"{name}: new file")
            continue
        new, what, rest = complete(kind, text, sealed=sealed and kind == "brief")
        if what:
            writes[name] = new
            added.append(f"{name}: {'; '.join(what)}")
        left += [f"{name}: {r}" for r in rest]
    for name in FILES:
        if not project.file(name).exists():
            writes[name] = (paths.TEMPLATES / name).read_text(encoding="utf-8")
            added.append(f"{name}: new file")
    for name in GIT_FILES:
        have = _read(project.wp / name) or ""
        want = (paths.TEMPLATES / name[1:]).read_text(encoding="utf-8").splitlines()
        lines = [l for l in want if l.strip() and l not in [h.lstrip("# ") for h in have.splitlines()]]
        if lines:
            writes[name] = (have.rstrip("\n") + "\n" if have.strip() else "") + "\n".join(lines) + "\n"
            added.append(f"{name}: " + ", ".join(lines))
    for path in sorted((project.wp / "archive" / "reports").glob("*.md")):  # copies made until 0.2.1
        rel, text = f"archive/reports/{path.name}", _read(path) or ""
        new = moved(text, f".wolfpack/{rel}")
        if new != text:
            writes[rel] = new
            added.append(f"{rel}: its own path in the frontmatter")
    prof = profile.read(project)
    if prof:
        left += [f"profile.md: {e}" for e in profile.problems(prof)[0]]
    for path in sorted(project.slices.glob("*.md")):
        text = _read(path) or ""
        if fm.split(text)[0].get("status") not in ("done", "dropped"):  # finished slices are history
            left += [f"slices/{path.name}: {p}" for p in forms.check(text, f".wolfpack/slices/{path.name}")]
    copy = _read(project.wp / "ci" / ".claude-plugin" / "plugin.json")
    if copy:
        try:
            version = json.loads(copy).get("version")
        except ValueError:
            version = "unknown"
        if version != paths.plugin_version():
            left.append(f"ci/: the copy for pull requests is Wolfpack {version}; `wp init --ci` refreshes it")
    return writes, added, left


def apply(project, writes):
    for name, text in writes.items():
        if text is None:
            (project.wp / name).mkdir(parents=True, exist_ok=True)
        else:
            store.atomic_write(project.wp / name, text)
