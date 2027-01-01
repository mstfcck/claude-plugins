"""The live view: what Wolfpack does now and what it cost, as text for the chat and as a page (spec §12).

`snapshot` reads the records and writes nothing. The page is served from this computer only, unless the user
names another address; each request needs the key in the link, so another user or another web page cannot read it.
"""
import hmac
import json
import os
import re
import secrets
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from . import friction, gitfp, receipts, records, runs, store

HOST, PORT, PORTS = "127.0.0.1", 4747, 20  # the first free port from PORT on
RUNNING_TTL = 2 * 3600  # as in wolfpack_hook.py
FRESH = 3               # seconds a snapshot is served again: reading it asks git for the state of the code
IDLE = 2 * 3600         # seconds without a request until the page's server ends
PAGE = Path(__file__).with_name("live.html")
STUCK = {"rereviews": "Reviews that ran again", "fix_steps": "Work sent back for a fix",
         "continued": "Steps split into a continuation", "over_budget": "Agents over their call budget",
         "agent_block": "Agents held without their output", "weighed": "Bars weighed for cost",
         "permission": "Permission prompts"}
STATES = {"done": ("✓", "done"), "blocker": ("✕", "found a blocker"), "partial": ("◐", "continued"),
          "user": ("?", "needs you"), "weigh": ("!", "cost is weighed"), "running": ("●", "running"),
          "report": ("○", "started, no report yet"), "open": ("○", "waiting")}
CHECKS = {"passed": "✓", "failed": "✕", "stale": "○", "missing": "○", "undecided": "?"}
WORDS = {"stale": "code changed since", "missing": "not run yet", "undecided": "could not decide"}


def _state(step, running):
    status = step.get("status")
    if status == "done":
        return "blocker" if step.get("verdict") == "BLOCK" else "done"
    if status == "partial":
        return "partial"
    if step.get("task") in running:
        return "running"
    if status in ("needs-user", "blocked"):
        return "user"
    if step.get("weigh"):
        return "weigh"
    return "report" if step.get("issued") else "open"


def _slice(project, sid, snap, title, question, running, used, limit, fingerprint):
    left = {o["check"]: o["verdict"] for o in receipts.outstanding(project, sid, snap.get("checks", []), fingerprint)}
    verdicts = {"BLOCK": "failed", "STALE": "stale", "MISSING": "missing"}
    return {"id": sid, "title": title, "question": question,
            "steps": [{"task": s.get("task"), "role": s.get("role"), "mode": s.get("mode"),
                       "state": _state(s, running), "rereview": bool(s.get("rereview")),
                       "calls": used.get(s.get("task"), 0)} for s in snap.get("steps", [])],
            "checks": [{"name": c["name"], "state": verdicts.get(left[c["name"]], "undecided") if c["name"] in left else "passed"}
                       for c in snap.get("checks", [])],
            "rounds": snap.get("verify_rounds", 0), "max_rounds": limit}


def _waits(events):
    asked, count, seconds = {}, 0, 0.0
    for ev in events:
        sid = ev.get("slice")
        try:
            if ev.get("event") == "slice_await":
                asked[sid] = datetime.fromisoformat(ev["ts"])
            elif ev.get("event") == "slice_resume" and sid in asked:
                seconds += max((datetime.fromisoformat(ev["ts"]) - asked.pop(sid)).total_seconds(), 0)
                count += 1
        except (KeyError, TypeError, ValueError):
            continue
    return {"count": count, "hours": round(seconds / 3600, 1)}


def name_of(root):
    """The project's folder name. A session in a worktree of Claude Code has a folder with a name of its own."""
    parts = root.parts
    for i in range(len(parts) - 2, 0, -1):
        if parts[i:i + 2] == (".claude", "worktrees"):
            return parts[i - 1]
    return root.name


def snapshot(project, now=None):
    """Everything the text and the page show, as JSON data."""
    now = now or time.time()
    ledger = store.load_ledger(project)
    latest = runs.latest(project)
    running = {task: r for task, r in (ledger.get("running") or {}).items() if now - r.get("t", 0) < RUNNING_TTL}
    titles, closed, done = {}, set(), set()
    for ev in store.read_jsonl(project.events):
        kind, sid = ev.get("event"), ev.get("slice")
        if kind == "slice_new":
            titles[sid] = ev.get("title") or ""
        elif kind in ("slice_done", "slice_drop"):
            closed.add(sid)
            if kind == "slice_done":
                done.add(sid)
    used = {}
    for rec in latest:
        used[rec.get("task")] = used.get(rec.get("task"), 0) + int(rec.get("calls") or 0)
    questions = {q.get("slice"): q.get("question") for q in ledger.get("open_questions", [])}
    here = [s for s in dict.fromkeys([ledger.get("active_slice"), *ledger.get("parallel", [])]) if s in ledger["slices"]]
    fingerprint = gitfp.fingerprint(project.root) if here else None
    steps = {s.get("task"): s for snap in ledger["slices"].values() for s in snap.get("steps", [])}
    roles = {}
    for rec in latest:
        name = " · ".join(str(rec[k]) for k in ("role", "mode") if rec.get(k))
        r = roles.setdefault(name or "unknown", {"runs": 0, "calls": 0, "output": 0, "read": 0, "cached": 0, "peak": 0,
                                                 "usd": 0.0, "assumed": False, "models": []})
        usd, assumed = runs.cost(rec)
        r["runs"] += 1
        r["calls"] += int(rec.get("calls") or 0)
        r["output"] += int(rec.get("output") or 0)
        r["read"] += sum(int(rec.get(k) or 0) for k in ("input", "cache_read", "cache_write"))
        r["cached"] += int(rec.get("cache_read") or 0)
        r["peak"] = max(r["peak"], int(rec.get("peak_context") or 0))
        r["usd"] += usd
        r["assumed"] = r["assumed"] or assumed
        if rec.get("model") and rec["model"] not in r["models"]:
            r["models"].append(rec["model"])
    signals = friction.collect(project)
    backlog = [row["priority"] for row in records.backlog_rows(project)]
    return {
        "project": name_of(project.root), "mode": ledger.get("mode"), "at": int(now),
        "agents": [{"task": task, "role": (steps.get(task) or {}).get("role") or "agent",
                    "mode": (steps.get(task) or {}).get("mode") or "", "seconds": int(now - r.get("t", now))}
                   for task, r in running.items()],
        "slices": [_slice(project, sid, ledger["slices"][sid], titles.get(sid, ""), questions.get(sid) or "", running,
                          used, (ledger.get("budget") or {}).get("max_verify_rounds"), fingerprint) for sid in here],
        "done": len(done), "open": len(set(titles) - closed - set(here)),
        "backlog": {p: backlog.count(p) for p in ("P0", "P1", "P2")},
        "roles": [{"name": name, **r} for name, r in sorted(roles.items(), key=lambda kv: -kv[1]["usd"])],
        "stuck": sorted(({"label": label, "count": signals[kind]["count"]} for kind, label in STUCK.items()
                         if kind in signals), key=lambda s: -s["count"]),
        "waits": _waits(friction.recent_events(project)),
    }


def short(n):
    return f"{n / 1e6:.1f}M" if n >= 1e6 else f"{n / 1000:.0f}k" if n >= 1000 else str(n)


def span(seconds):
    if seconds < 60:
        return f"{seconds}s"
    return f"{seconds // 60}m {seconds % 60}s" if seconds < 3600 else f"{seconds // 3600}h {seconds % 3600 // 60}m"


def _plain(value):
    """Text from the project inside Markdown: it cannot add a link, markup, a table cell or a line."""
    return re.sub(r"([\\`*_\[\]<>|#~])", r"\\\1", " ".join(str(value).split()))


def _table(head, rows):
    return ["", "| " + " | ".join(head) + " |", "|---" * len(head) + "|", *("| " + " | ".join(r) + " |" for r in rows)]


def text(s):
    """The snapshot for the chat, in Markdown: Claude Code draws a command's answer that way."""
    out = [f"**Wolfpack · {_plain(s['project'])}**"]
    for x in s["slices"]:
        if x["question"]:
            out += ["", f"> **{x['id']} waits for you:** {_plain(x['question'])}"]
    out += ["", f"**Agents at work:** {len(s['agents']) or 'none'}"]
    if s["agents"]:
        out += _table(("Agent", "Task", "Time"),
                      [(_plain(f"{a['role']} {a['mode']}"), _plain(a["task"]), span(a["seconds"])) for a in s["agents"]])
    for x in s["slices"]:
        ready = sum(st["state"] in ("done", "blocker", "partial") for st in x["steps"])
        out += ["", f"**{x['id']} {_plain(x['title'])}** · {ready} of {len(x['steps'])} steps"]
        if x["steps"]:
            out += _table(("Step", "State", "Calls"), [
                (_plain(f"{st['role']} {st['mode']}") + (" (re-review)" if st["rereview"] else ""),
                 " ".join(STATES[st["state"]]), str(st["calls"] or "")) for st in x["steps"]])
        out += ["", "**Checks:** " + (" · ".join(f"{CHECKS[c['state']]} {_plain(c['name'])}" + (
            f" ({WORDS[c['state']]})" if c["state"] in WORDS else "") for c in x["checks"]) or "none")]
        if x["rounds"]:
            out += ["", f"**Failed check rounds:** {x['rounds']} of {x['max_rounds']}"]
    if not s["slices"]:
        out += ["", "Discovery: the brief is not sealed yet." if s["mode"] == "discover" else "No slice is open."]
    b = s["backlog"]
    out += _table(("Slices done", "Not started", "Backlog P0", "P1", "P2"),
                  [tuple(str(n) for n in (s["done"], s["open"], b["P0"], b["P1"], b["P2"]))])
    if s["roles"]:
        total = sum(r["usd"] for r in s["roles"])
        out += ["", f"**Cost in this checkout:** about ${total:.2f} (estimate from list prices)"]
        out += _table(("Role", "Cost", "Runs", "Output tokens"), [
            (_plain(r["name"]), f"${r['usd']:.2f}{'?' if r['assumed'] else ''}", str(r["runs"]), short(r["output"]))
            for r in s["roles"][:8]])
    stuck = [(x["label"], str(x["count"])) for x in s["stuck"][:4]]
    if s["waits"]["count"]:
        stuck.append(("Waited for you", f"{s['waits']['count']} ({s['waits']['hours']} h)"))
    if stuck:
        out += _table(("Where work got stuck", "Times"), stuck)
    return "\n".join([*out, "", "`/wolfpack-live page` opens this as a page that updates itself · `/wolfpack:status` says what comes next"])


# --- the page -----------------------------------------------------------------------

def _state_file(project):
    return project.state / "logs" / "live.json"  # git ignores state/logs/


def _read_state(project):
    try:
        data = json.loads(_state_file(project).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _link(state):
    host = state["host"] if state["host"] not in ("0.0.0.0", "::") else HOST
    return f"http://{host}:{state['port']}/?key={state['key']}"


def _ask(state, path, method="GET"):
    """Whether this project's page server answers with its own key."""
    if not {"host", "port", "key"} <= set(state):
        return False
    url = _link(state).replace("/?", f"/{path}?")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # never through a proxy
    try:
        with opener.open(urllib.request.Request(url, method=method), timeout=3) as answer:
            return answer.status == 200
    except (OSError, ValueError, urllib.error.URLError):
        return False


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, project, host, port, key):
        super().__init__((host, port), Handler)
        self.project, self.key, self.asked = project, key, time.monotonic()
        self._lock, self._data, self._read = threading.Lock(), b"", None

    def data(self):
        with self._lock:
            if self._read is None or time.monotonic() - self._read > FRESH:
                self._data = json.dumps(snapshot(self.project)).encode()
                self._read = time.monotonic()
            return self._data

    def service_actions(self):
        if time.monotonic() - self.asked > IDLE:
            threading.Thread(target=self.shutdown, daemon=True).start()


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body=b"", kind="text/plain; charset=utf-8"):
        self.send_response(status)
        for name, value in (("Content-Type", kind), ("Content-Length", str(len(body))), ("Cache-Control", "no-store"),
                            ("Referrer-Policy", "no-referrer"), ("X-Content-Type-Options", "nosniff"),
                            ("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; "
                             "script-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")):
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def _allowed(self):
        given = (parse_qs(urlsplit(self.path).query).get("key") or [""])[0]
        if hmac.compare_digest(given.encode(), self.server.key.encode()):
            self.server.asked = time.monotonic()
            return True
        self._send(403, b"This link has no valid key. Run /wolfpack-live page for the right one.\n")
        return False

    def do_GET(self):
        if not self._allowed():
            return
        path = urlsplit(self.path).path
        if path == "/":
            self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif path == "/ping":
            self._send(200, b"ok\n")
        elif path == "/data":
            try:
                self._send(200, self.server.data(), "application/json")
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:  # a record half written or in a conflict
                self._send(503, f"{type(exc).__name__}\n".encode())
        else:
            self._send(404)

    def do_POST(self):
        if self._allowed():
            stop = urlsplit(self.path).path == "/stop"
            self._send(200 if stop else 404)
            if stop:
                threading.Thread(target=self.server.shutdown, daemon=True).start()

    def log_message(self, *args):
        pass  # the key is in the address; nothing of it goes to a log


def serve(project, host=None, port=None):
    """Serve the page until it is stopped or nobody has asked for IDLE seconds."""
    old = _read_state(project)
    key = old.get("key") or secrets.token_urlsafe(24)  # the same link after a restart
    host, first = host or HOST, port or old.get("port") or PORT
    server = None
    for candidate in [first] if port else [first, *range(PORT, PORT + PORTS)]:
        try:
            server = Server(project, host, candidate, key)
            break
        except OSError as exc:
            problem = exc
    if server is None:
        raise OSError(f"no free port on {host}: {problem}")
    path = _state_file(project)
    path.parent.mkdir(parents=True, exist_ok=True)
    store.atomic_write(path, json.dumps({"host": host, "port": server.server_port, "key": key}) + "\n")
    os.chmod(path, 0o600)
    with server:
        server.serve_forever()


def start(project, cli, host=None, port=None):
    """(the link, whether it was already served). The server goes on after this command."""
    state = _read_state(project)
    if _ask(state, "ping"):
        if (host in (None, state["host"])) and (port in (None, state["port"])):
            return _link(state), True
        stop(project)
    command = [sys.executable, str(cli), "--project", str(project.root), "live", "--serve"]
    command += (["--host", host] if host else []) + (["--port", str(port)] if port else [])
    subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True, cwd=str(project.root))
    for _ in range(50):
        time.sleep(0.1)
        state = _read_state(project)
        if (host in (None, state.get("host"))) and (port in (None, state.get("port"))) and _ask(state, "ping"):
            return _link(state), False
    raise OSError(f"the page did not start{f' on port {port}; is it in use?' if port else ''}")


def stop(project):
    """Whether a page was served. Waits until it has ended, so the port is free."""
    state = _read_state(project)
    if not _ask(state, "stop", "POST"):
        return False
    for _ in range(30):
        if not _ask(state, "ping"):
            break
        time.sleep(0.1)
    return True
