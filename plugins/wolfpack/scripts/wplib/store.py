"""Durable state: atomic writes, a cross-process lock, the ledger and the event log."""
import contextlib
import copy
import datetime
import heapq
import json
import os
import tempfile
from pathlib import Path

try:
    import fcntl
except ImportError:  # Windows: no lock; Claude Code runs hooks sequentially per event there
    fcntl = None

SCHEMA_VERSION = 1  # raise it with an entry in MIGRATIONS (wolfpack.py) when the format of .wolfpack/ changes
OLD_LINE = 2  # the format number of the private versions before 0.1.0 (up to 0.8.5): the next format here is 3

DEFAULT_LEDGER = {
    "schema_version": SCHEMA_VERSION,
    "mode": "build",              # discover | build
    "brief_hash": None,
    "active_slice": None,
    "parallel": [],               # slices active next to active_slice (disjoint write scopes)
    "slices": {},                 # id -> {checks, checks_hash, verify_rounds, failures, started}
    "budget": {"max_verify_rounds": 3},
    "open_questions": [],         # [{slice, question, ts}]
    "tainted": False,             # session flag, reset at SessionStart: web content was read
    "suspicious": False,          # the same: some of it addressed an AI assistant
    "handoff": None,              # PreCompact snapshot
    "plugin_version": None,
    "created": None,
}

# Ledger fields of this checkout's sessions: load_ledger and save_ledger keep them in state/logs/session.json,
# with the Stop gate's notes per slice ("gate"). ledger.json is committed, so it holds only the work itself.
SESSION_KEYS = ("tainted", "suspicious", "handoff", "plugin_version", "newest_release", "version_noted",
                "context_noted", "running", "owners", "builder_task", "setup_seen", "ids_from")

# Events for the friction report: state/logs/events.jsonl. All others are the history of the work and are
# committed (recovery rebuilds the ledger from them). Every event that a hook writes belongs here; what a person
# wrote (feedback notes and proposals) does not, because a cloud session's clone is thrown away.
LOCAL_EVENTS = frozenset((
    "over_budget", "repeat", "warn", "ask", "ask_approved", "tainted", "stop_gate", "agent_block", "handoff",
    "permission_prompt", "feedback_report",
    "slice_commit"))  # slice_commit comes after the commit, so it cannot be part of it


def now():
    # WOLFPACK_NOW pins the clock so generated eval fixtures are byte-stable (bench/build_scaffolds.py).
    return os.environ.get("WOLFPACK_NOW") or datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def atomic_write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


_held = {}  # lock path -> depth; flock is per open file, so nested use in one process must not reopen


@contextlib.contextmanager
def locked(project):
    """Exclusive state lock across processes; re-entrant within one process."""
    key = str(project.lock)
    if _held.get(key):
        _held[key] += 1
        try:
            yield
        finally:
            _held[key] -= 1
        return
    project.state.mkdir(parents=True, exist_ok=True)
    with open(project.lock, "a+") as fh:
        if fcntl:
            fcntl.flock(fh, fcntl.LOCK_EX)
        _held[key] = 1
        try:
            yield
        finally:
            _held[key] = 0
            if fcntl:
                fcntl.flock(fh, fcntl.LOCK_UN)


def _read_json(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def in_conflict(project):
    """True while the ledger holds the conflict markers of a merge."""
    try:
        return "\n>>>>>>> " in project.ledger.read_text(encoding="utf-8")
    except OSError:
        return False


def _split(ledger):
    """(the committed part, the session part) of a ledger."""
    work = {k: v for k, v in ledger.items() if k not in SESSION_KEYS}
    session = {k: ledger[k] for k in SESSION_KEYS if k in ledger}
    slices = work.get("slices") or {}
    work["slices"] = {sid: {k: v for k, v in snap.items() if k != "gate"} for sid, snap in slices.items()}
    session["gates"] = {sid: snap["gate"] for sid, snap in slices.items() if snap.get("gate")}
    return work, session


def load_ledger(project):
    """Read the ledger. A missing or unreadable ledger gives defaults (recovery rebuilds it)."""
    ledger = copy.deepcopy(DEFAULT_LEDGER)
    ledger.update(_read_json(project.ledger) or {})
    session = _read_json(project.session)
    if session is None:  # a project from 0.2.0 or older has these fields in ledger.json
        return ledger
    ledger = _split(ledger)[0]
    gates = session.pop("gates", None) or {}
    for key in SESSION_KEYS:
        if key in session or key in DEFAULT_LEDGER:
            ledger[key] = session.get(key, DEFAULT_LEDGER.get(key))
    for sid, gate in gates.items():
        if sid in ledger["slices"]:
            ledger["slices"][sid]["gate"] = gate
    return ledger


def save_ledger(project, ledger):
    """Write each part only when it changed, so a session alone never touches the committed file."""
    work, session = _split(json.loads(json.dumps(ledger)))
    old = _read_json(project.ledger)
    if old is None and in_conflict(project):
        pass  # `wp merge` writes it; a hook must not replace a half-merged ledger with an empty one
    elif old is None or _split({**DEFAULT_LEDGER, **old})[0] != work:
        atomic_write(project.ledger, json.dumps(work, indent=2, sort_keys=True) + "\n")
    if _read_json(project.session) != session:
        atomic_write(project.session, json.dumps(session, indent=2, sort_keys=True) + "\n")


@contextlib.contextmanager
def ledger_tx(project):
    """Read-modify-write the ledger under the lock."""
    with locked(project):
        ledger = load_ledger(project)
        yield ledger
        save_ledger(project, ledger)


def append_jsonl(path, record):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, sort_keys=True, ensure_ascii=False) + "\n")


def read_jsonl(path):
    """Yield records; skip a torn last line (crash mid-write) instead of failing."""
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for line in lines:
        if not line.strip():
            continue
        try:
            yield json.loads(line)
        except ValueError:
            continue


def event(project, kind, **data):
    append_jsonl(project.local_events if kind in LOCAL_EVENTS else project.events,
                 {"ts": now(), "event": kind, **data})


def all_events(project):
    """The committed and the local events, by time; each file keeps its own order."""
    return list(heapq.merge(read_jsonl(project.events), read_jsonl(project.local_events),
                            key=lambda e: str(e.get("ts", ""))))


def issue(project, source, message, **data):
    """Harness self-report: a hook error, a false positive, a missing tool."""
    append_jsonl(project.issues, {"ts": now(), "source": source, "message": message, **data})


def all_issues(project):
    return [*read_jsonl(project.old_issues), *read_jsonl(project.issues)]
