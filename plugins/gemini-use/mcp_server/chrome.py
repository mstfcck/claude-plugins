"""Starts the Chrome window the server controls, through scripts/start-chrome.

The server does this itself because Claude Code's Bash sandbox does not apply to MCP servers;
under that sandbox Chrome cannot write to its profile folder and exits. Standard library only, so it
also works before Playwright is installed.
"""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
START_TIMEOUT = 20.0
HANDOFF_GRACE = 3.0  # a second Chrome on the same profile hands over to the first and exits with 0
LOG_TAIL_LINES = 15
START_PAGE = "https://gemini.google.com/app"
SIGN_IN = "If Gemini asks for it, the user signs in to Google in that window themselves."


def default_cdp_url() -> str:
    port = os.environ.get("CHROME_CDP_PORT")
    return f"http://127.0.0.1:{port}" if port else os.environ.get("CHROME_CDP_URL", "http://127.0.0.1:9222")


def log_path() -> Path:
    return Path.home() / ".gemini-use" / "chrome.log"


def probe(cdp_url: str) -> dict[str, Any] | None:
    """Chrome's version info, or None when nothing listens. Raises when something else has the port."""
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # never through a proxy
    try:
        with opener.open(f"{cdp_url.rstrip('/')}/json/version", timeout=2) as resp:
            info = json.loads(resp.read())
        if "webSocketDebuggerUrl" in info:
            return info
    except urllib.error.HTTPError:
        pass
    except OSError:
        return None
    except (ValueError, TypeError):
        pass
    raise RuntimeError(f"Another program answers at {cdp_url}, not Chrome. Close it, or set CHROME_CDP_PORT to a free port.")


def ensure_page(cdp_url: str) -> bool:
    """Opens a tab when Chrome runs without one, and says whether it did.

    On macOS, Chrome keeps running after its last window closes. Playwright cannot connect to it then
    ("Browser context management is not supported").
    """
    base = cdp_url.rstrip("/")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # never through a proxy
    with opener.open(f"{base}/json/list", timeout=2) as resp:
        if any(target.get("type") == "page" for target in json.loads(resp.read())):
            return False
    with opener.open(urllib.request.Request(f"{base}/json/new?{START_PAGE}", method="PUT"), timeout=10):
        return True


def _command(port: int) -> list[str]:
    if os.name != "nt":
        return ["bash", str(SCRIPTS / "start-chrome.sh")]
    cmd = ["powershell", "-ExecutionPolicy", "Bypass", "-File", str(SCRIPTS / "start-chrome.ps1"), "-Port", str(port)]
    profile = os.environ.get("GEMINI_USE_PROFILE")
    return cmd + (["-ProfileDir", profile] if profile else [])


def _spawn(command: list[str], port: int, log_file: Path) -> subprocess.Popen[bytes]:
    """Detached: its own session, and no share in the server's stdin and stdout, which carry JSON-RPC."""
    log_file.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if os.name == "nt":
        detach: dict[str, Any] = {
            "creationflags": subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW}  # type: ignore[attr-defined]
    else:
        detach = {"start_new_session": True}
    fd = os.open(log_file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        return subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=fd, stderr=subprocess.STDOUT,
                                env={**os.environ, "CHROME_CDP_PORT": str(port)}, **detach)
    finally:
        os.close(fd)


def _failure(reason: str, log_file: Path) -> RuntimeError:
    try:
        tail = log_file.read_text(encoding="utf-8", errors="replace").splitlines()[-LOG_TAIL_LINES:]
    except OSError:
        tail = []
    return RuntimeError("\n".join([reason, f"Log ({log_file}):", *(tail or ["(empty)"])]))


async def start_chrome(cdp_url: str, timeout: float = START_TIMEOUT, command: list[str] | None = None) -> dict[str, Any]:
    url = urlsplit(cdp_url)
    if url.hostname not in ("127.0.0.1", "localhost", "::1"):
        raise RuntimeError(f"Chrome can only be started on this computer, but the CDP address is {cdp_url}.")
    info = await asyncio.to_thread(probe, cdp_url)
    if info:
        opened = await asyncio.to_thread(ensure_page, cdp_url)
        return {"status": "already_running", "cdp_url": cdp_url, "browser": info.get("Browser"),
                "opened_tab": opened, "next": SIGN_IN}

    port = url.port or 9222
    log_file = log_path()
    proc = _spawn(command or _command(port), port, log_file)
    deadline = time.monotonic() + timeout
    exited = False
    while time.monotonic() < deadline:
        await asyncio.sleep(0.25)
        info = await asyncio.to_thread(probe, cdp_url)
        if info:
            return {"status": "started", "cdp_url": cdp_url, "browser": info.get("Browser"),
                    "log": str(log_file), "next": SIGN_IN}
        code = proc.poll()
        if code:
            raise _failure(f"Chrome did not start (exit code {code}).", log_file)
        if code == 0 and not exited:
            exited = True
            if os.name != "nt":  # on Windows the script exits as soon as it has started Chrome
                deadline = min(deadline, time.monotonic() + HANDOFF_GRACE)
    if exited and os.name != "nt":
        raise _failure("Chrome exited (exit code 0) without opening the debugging port. A Chrome window without that port "
                       "is probably using the same profile: ask the user to close it, then try again.", log_file)
    raise _failure(f"Chrome did not open port {port} within {timeout:g} seconds. It may still be starting: "
                   "check again with gemini_status.", log_file)
