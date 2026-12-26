"""Where things live: plugin root, project root, .wolfpack/, plugin data."""
import json
import os
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent.parent
TEMPLATES = PLUGIN_ROOT / "templates"
WOLFPACK = ".wolfpack"


def plugin_version():
    try:
        return json.loads((PLUGIN_ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    except (OSError, ValueError, KeyError):
        return "unknown"


def version_key(version):
    """'1.2.3' -> (1, 2, 3), for comparing versions; an unknown version sorts first."""
    try:
        return tuple(int(p) for p in str(version).split("."))
    except ValueError:
        return ()


def _has(folder):
    return os.path.isdir(os.path.join(folder, WOLFPACK))


def projects_below(folder):
    """The Wolfpack projects directly in a folder: a session can start above its repositories."""
    try:
        return sorted(Path(e.path) for e in os.scandir(folder) if _has(e.path))
    except OSError:
        return []


def find_project(start=None, places=()):
    """The project root. A session's folder (CLAUDE_PROJECT_DIR) without .wolfpack/ can hold the project: then the
    first of `places` (what a tool call names) or the start directory that is in one decides, else the only
    project directly in that folder. Without CLAUDE_PROJECT_DIR: the nearest parent with .wolfpack/, else the only
    project directly here, else the nearest parent with .git, else the start directory."""
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    here = Path(start or os.getcwd()).resolve()
    top = Path(env).resolve() if env else None
    if top and _has(top):
        return top
    for place in (*places, here):
        place = Path(os.path.realpath(os.path.join(here, place)))
        for parent in (place, *place.parents):
            if top and not parent.is_relative_to(top):
                break
            if _has(parent):
                return parent
    below = projects_below(top or here)
    if len(below) == 1:
        return below[0]
    return top or next((p for p in (here, *here.parents) if (p / ".git").exists()), here)


def data_dir(explicit=None):
    """Per-user plugin data (survives updates). The Bash tool has no CLAUDE_PLUGIN_DATA, so the
    skill passes --data-dir with the substituted path; the fallback keeps tests and manual runs working."""
    if explicit:
        return Path(explicit)
    env = os.environ.get("CLAUDE_PLUGIN_DATA")
    if env:
        return Path(env)
    return Path.home() / ".claude" / "plugins" / "data" / "wolfpack"


class Project:
    def __init__(self, root):
        self.root = Path(root)
        self.wp = self.root / WOLFPACK
        self.state = self.wp / "state"
        self.logs = self.state / "logs"
        self.slices = self.wp / "slices"
        self.ledger = self.state / "ledger.json"
        self.events = self.state / "events.jsonl"
        self.receipts = self.state / "receipts.jsonl"
        # What only this checkout's sessions need. git ignores state/logs/, so hooks never leave a changed
        # committed file behind (it would stop `git switch` and collide in a merge).
        self.session = self.logs / "session.json"
        self.local_events = self.logs / "events.jsonl"
        self.issues = self.logs / "issues.jsonl"
        self.old_issues = self.state / "issues.jsonl"  # until 0.2.0
        self.lock = self.state / ".lock"

    @property
    def initialized(self):
        return self.ledger.exists()

    def file(self, name):
        return self.wp / name
