"""The project profile (.wolfpack/profile.md): commands, the discipline matrix and path triggers.

The lead writes the file; this module reads it the same way everywhere and says what is wrong with it,
so a typo in a depth or a row missing after a plugin upgrade does not silently turn a discipline off.
"""
import fnmatch
import re

from . import paths

DEPTHS = ("none", "light", "full")
MAX_LINES = 60
MAX_FULL = 4
_ROW = re.compile(r"^\|\s*([a-z][a-z-]*)\s*\|([^|]*)\|([^|]*)\|([^|]*)\|", re.M)
_COMMAND = re.compile(r"^- ([a-z-]+):\s*(.*?)\s*(?:#.*)?$", re.M)


def disciplines():
    """The disciplines this plugin version has a pack for."""
    packs = paths.PLUGIN_ROOT / "skills" / "wolfpack" / "packs"
    return sorted(p.name for p in packs.iterdir() if (p / "INDEX.md").is_file())


def _section(text, title):
    m = re.search(rf"^## {re.escape(title)}\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    return re.sub(r"<!--.*?-->", "", m.group(1), flags=re.S) if m else ""


def parse(text):
    commands = {}
    for m in _COMMAND.finditer(_section(text, "Commands")):
        value = m.group(2).strip()
        commands[m.group(1)] = None if not value or value.lower() == "pending" else value
    rows = {}
    for m in _ROW.finditer(_section(text, "Disciplines")):
        name, depth, scope, why = (g.strip() for g in m.groups())
        if name == "discipline" or set(depth) <= set("-: "):
            continue
        rows[name] = {"depth": depth.lower(), "scope": scope, "why": why}
    triggers = []
    for m in _COMMAND.finditer(_section(text, "Path triggers")):
        for glob in m.group(2).split(","):
            if glob.strip():
                triggers.append((m.group(1), glob.strip().strip("`")))
    return {"commands": commands, "rows": rows, "triggers": triggers, "lines": len(text.splitlines())}


def read(project):
    try:
        return parse(project.file("profile.md").read_text(encoding="utf-8"))
    except OSError:
        return None


def depth(project, discipline):
    prof = read(project)
    row = prof and prof["rows"].get(discipline)
    return row["depth"] if row else None


def problems(prof, known=None):
    """(errors, warnings). Errors make the matrix wrong; warnings make it weak."""
    known = set(known or disciplines())
    errors, warnings = [], []
    rows = prof["rows"]
    missing = sorted(known - set(rows))
    if missing:
        errors.append("no row for " + ", ".join(missing) + " (new in this plugin version, or deleted): add each with a depth")
    for name in sorted(set(rows) - known):
        errors.append(f"unknown discipline `{name}`; known: {', '.join(sorted(known))}")
    for name, row in sorted(rows.items()):
        if row["depth"] not in DEPTHS:
            errors.append(f"{name}: depth `{row['depth']}` is not none, light or full")
        elif row["depth"] == "full" and not row["scope"]:
            errors.append(f"{name}: full needs a Scope / level (the pack's \"Full\" section says what to write)")
        elif row["depth"] == "full" and row["scope"].lower().startswith("pending"):
            warnings.append(f"{name}: level not confirmed yet ({row['scope']}); ask the user")
        if row["depth"] == "full" and not row["why"]:
            warnings.append(f"{name}: full without evidence in \"Why\" (a code path, a brief item, a market)")
    full = sorted(n for n, r in rows.items() if r["depth"] == "full")
    if len(full) > MAX_FULL:
        warnings.append(f"{len(full)} disciplines at full ({', '.join(full)}): each adds a review to every slice "
                        f"that touches it; most products need {MAX_FULL} or fewer, the rest at light")
    for discipline, glob in prof["triggers"]:
        if discipline not in known:
            errors.append(f"path trigger `{discipline}: {glob}`: unknown discipline")
    if not prof["commands"].get("test"):
        warnings.append("no test command: command checks have nothing to run")
    if prof["lines"] > MAX_LINES:
        warnings.append(f"{prof['lines']} lines; keep it at {MAX_LINES} or fewer")
    return errors, warnings


def triggered(prof, files):
    """{discipline: [files]} for the path triggers the given files match."""
    out = {}
    for discipline, glob in prof["triggers"]:
        for f in files:
            if fnmatch.fnmatch(f, glob) or fnmatch.fnmatch(f, glob.rstrip("*").rstrip("/") + "/*"):
                out.setdefault(discipline, []).append(f)
    return {d: sorted(set(fs)) for d, fs in out.items()}
