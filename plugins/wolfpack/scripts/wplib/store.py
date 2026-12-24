"""Durable state: atomic writes, a cross-process lock, the ledger and the event log."""
import contextlib
import copy
import datetime
import json
import os
import tempfile
from pathlib import Path

try:
    import fcntl
except ImportError:  # Windows: no lock; Claude Code runs hooks sequentially per event there
    fcntl = None

SCHEMA_VERSION = 1  # raise it with an entry in MIGRATIONS (wolfpack.py) when the format of .wolfpack/ changes

DEFAULT_LEDGER = {
    "schema_version": SCHEMA_VERSION,
    "mode": "build",              # discover | build
    "brief_hash": None,
    "active_slice": None,
    "parallel": [],               # slices active next to active_slice (disjoint write scopes)
    "slices": {},                 # id -> {checks, checks_hash, verify_rounds, failures, started}
    "budget": {"max_verify_rounds": 3},
    "open_questions": [],         # [{slice, question, ts}]
    "tainted": False,             # session flag, reset at SessionStart
    "handoff": None,              # PreCompact snapshot
    "plugin_version": None,
    "created": None,
}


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


def load_ledger(project):
    """Read the ledger. A missing or unreadable ledger gives defaults (recovery rebuilds it)."""
    try:
        data = json.loads(project.ledger.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    ledger = copy.deepcopy(DEFAULT_LEDGER)
    ledger.update(data)
    return ledger


def save_ledger(project, ledger):
    atomic_write(project.ledger, json.dumps(ledger, indent=2, sort_keys=True) + "\n")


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
    append_jsonl(project.events, {"ts": now(), "event": kind, **data})


def issue(project, source, message, **data):
    """Harness self-report: a hook error, a false positive, a missing tool."""
    append_jsonl(project.issues, {"ts": now(), "source": source, "message": message, **data})
