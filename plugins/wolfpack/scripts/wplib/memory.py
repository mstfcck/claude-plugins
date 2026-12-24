"""Capped memory: project facts (.wolfpack/memory.md) and the user profile (plugin data user.md).

Entries are separated by a line holding only '§'. An add that would pass the cap is refused
with the current entries, so the caller consolidates instead of growing the file.
The digest reads memory once per session; writes apply from the next session.
"""
import re

from . import store

SEP = "\n§\n"
CAPS = {"project": 2200, "user": 1400}
CONCEPTS = "Known concepts: "

_SUSPICIOUS = [
    re.compile(r"ignore (all |any )?(previous|prior|above) instructions", re.I),
    re.compile(r"</?(system|assistant|user)[ >]", re.I),
    re.compile(r"(api[_-]?key|secret|password|token)\s*[:=]\s*\S{8,}", re.I),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\b(sk|pk|ghp|gho|xox[abp])[-_][A-Za-z0-9]{16,}"),
]


class CapExceeded(Exception):
    def __init__(self, cap, entries):
        super().__init__(f"memory cap {cap} chars would be exceeded")
        self.cap = cap
        self.entries = entries


def read(path):
    try:
        text = path.read_text(encoding="utf-8").strip()
    except OSError:
        return []
    return [e.strip() for e in text.split(SEP) if e.strip()] if text else []


def render(entries):
    return SEP.join(entries) + ("\n" if entries else "")


def _check_entry(text):
    text = " ".join(text.split())
    if not text:
        raise ValueError("empty entry")
    for pattern in _SUSPICIOUS:
        if pattern.search(text):
            raise ValueError("entry looks like an instruction injection or a secret; not saved")
    return text


def _write(path, entries, cap):
    text = render(entries)
    if len(text) > cap:
        raise CapExceeded(cap, read(path))
    store.atomic_write(path, text)


def add(path, scope, text):
    entries = read(path)
    text = _check_entry(text)
    if text in entries:
        return entries
    _write(path, entries + [text], CAPS[scope])
    return read(path)


def _find(entries, needle):
    hits = [i for i, e in enumerate(entries) if needle in e]
    if len(hits) != 1:
        raise ValueError(f"'{needle}' matches {len(hits)} entries; give a unique part of one entry")
    return hits[0]


def replace(path, scope, needle, text):
    entries = read(path)
    entries[_find(entries, needle)] = _check_entry(text)
    _write(path, entries, CAPS[scope])
    return read(path)


def remove(path, needle):
    entries = read(path)
    del entries[_find(entries, needle)]
    store.atomic_write(path, render(entries))
    return entries


def concepts(path):
    for entry in read(path):
        if entry.startswith(CONCEPTS):
            return [c.strip() for c in entry[len(CONCEPTS):].split(",") if c.strip()]
    return []


def set_concepts(path, items):
    """Write the known-concepts entry; drop the oldest concepts until the file fits the cap."""
    entries = [e for e in read(path) if not e.startswith(CONCEPTS)]
    items = list(dict.fromkeys(i.strip() for i in items if i.strip()))
    while True:
        line = [CONCEPTS + ", ".join(items)] if items else []
        if len(render(entries + line)) <= CAPS["user"] or not items:
            store.atomic_write(path, render(entries + line))
            return items
        items.pop(0)


# --- outbox: user-memory writes the shell could not make -----------------------------------
# The Claude Code sandbox may keep the plugin data dir read-only for the Bash tool. Such writes
# are queued in the project and applied by the SessionStart hook, which runs outside the sandbox.

def apply(path, item):
    """Apply one queued user-memory change ({kind, action, text, old, terms})."""
    if item["kind"] == "concept":
        have = concepts(path)
        if item["action"] == "add":
            return set_concepts(path, have + item["terms"])
        drop = {t.lower() for t in item["terms"]}
        return set_concepts(path, [c for c in have if c.lower() not in drop])
    if item["action"] == "add":
        return add(path, "user", item["text"])
    if item["action"] == "replace":
        return replace(path, "user", item["old"], item["text"])
    return remove(path, item["text"])


def queue(outbox, item):
    import json
    outbox.parent.mkdir(parents=True, exist_ok=True)
    with outbox.open("a", encoding="utf-8") as f:
        f.write(json.dumps(item, ensure_ascii=False) + "\n")


def drain(outbox, path):
    """Apply queued changes in order. Returns (applied, problems); the outbox is removed when done."""
    import json
    if not outbox.exists():
        return 0, []
    applied, problems = 0, []
    for line in outbox.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            apply(path, json.loads(line))
            applied += 1
        except (CapExceeded, ValueError, KeyError) as exc:
            problems.append(f"{line[:80]}: {exc}")
    outbox.unlink()
    return applied, problems
