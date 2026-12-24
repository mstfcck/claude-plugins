"""gemini_start_chrome, with a small HTTP server in place of Chrome."""

from __future__ import annotations

import json
import os
import signal
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from support import PLUGIN_ROOT

from mcp_server import chrome
from mcp_server.browser import BrowserManager

FAKE = """
import http.server, json, os, sys
print("fake chrome says hello", flush=True)
class H(http.server.BaseHTTPRequestHandler):
    tabs = []
    def do_PUT(self):
        self.tabs.append({"type": "page", "url": self.path.partition("?")[2]})
        self.send_response(200); self.end_headers(); self.wfile.write(b"{}")
    def do_GET(self):
        body = json.dumps([{"type": "service_worker"}, *self.tabs]).encode() if self.path == "/json/list" else json.dumps({"Browser": "Fake/1", "pid": os.getpid(), "webSocketDebuggerUrl": "ws://x"} if len(sys.argv) < 2 else {}).encode()
        self.send_response(200); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass
http.server.HTTPServer(("127.0.0.1", int(os.environ["CHROME_CDP_PORT"])), H).serve_forever()
"""


class StartChromeTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.log = Path(tmp.name) / "state" / "chrome.log"
        self.fake = Path(tmp.name) / "fake.py"
        self.fake.write_text(FAKE)
        patcher = mock.patch.object(chrome, "log_path", lambda: self.log)
        patcher.start()
        self.addCleanup(patcher.stop)
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", 0))
            except PermissionError:
                self.skipTest("this sandbox does not allow local ports")
            self.port = s.getsockname()[1]
        self.url = f"http://127.0.0.1:{self.port}"
        self.addCleanup(self.stop_fake)

    def stop_fake(self) -> None:
        try:
            info = chrome.probe(self.url)
        except RuntimeError:
            return
        if info:
            os.kill(info["pid"], signal.SIGTERM)

    async def test_starts_once_then_reports_it_is_running(self) -> None:
        first = await chrome.start_chrome(self.url, command=[sys.executable, str(self.fake)])
        self.assertEqual(first["status"], "started")
        pid = chrome.probe(self.url)["pid"]
        with mock.patch.object(chrome, "_spawn") as spawn:
            second = await chrome.start_chrome(self.url)
        self.assertEqual(second["status"], "already_running")
        spawn.assert_not_called()
        self.assertEqual(chrome.probe(self.url)["pid"], pid)
        self.assertIn("fake chrome says hello", self.log.read_text())

    async def test_a_running_chrome_without_a_tab_gets_one(self) -> None:
        first = await chrome.start_chrome(self.url, command=[sys.executable, str(self.fake)])
        self.assertEqual(first["status"], "started")
        self.assertTrue((await chrome.start_chrome(self.url))["opened_tab"])
        self.assertFalse((await chrome.start_chrome(self.url))["opened_tab"])

    async def test_connect_opens_a_tab_and_names_the_real_error(self) -> None:
        await chrome.start_chrome(self.url, command=[sys.executable, str(self.fake)])
        manager = BrowserManager(cdp_url=self.url)
        manager._playwright = mock.Mock()
        manager._playwright.chromium.connect_over_cdp = mock.AsyncMock(side_effect=RuntimeError("boom"))
        with mock.patch.dict(sys.modules, {"playwright": mock.Mock(), "playwright.async_api": mock.Mock()}), \
                self.assertRaisesRegex(RuntimeError, "is running.*boom"):
            await manager.connect()
        self.assertFalse(chrome.ensure_page(self.url))  # connect() had opened the tab

    async def test_chrome_outlives_the_server_and_keeps_stdout_clean(self) -> None:
        code = ("import asyncio, sys; from pathlib import Path; from mcp_server import chrome; "
                "chrome.log_path = lambda: Path(sys.argv[3]); "
                "asyncio.run(chrome.start_chrome(sys.argv[1], command=[sys.executable, sys.argv[2]]))")
        run = subprocess.run([sys.executable, "-c", code, self.url, str(self.fake), str(self.log)], cwd=PLUGIN_ROOT,
                             stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30)
        self.assertEqual((run.returncode, run.stdout), (0, ""), run.stderr)
        time.sleep(0.3)
        self.assertIsNotNone(chrome.probe(self.url))

    async def test_an_early_exit_reports_the_code_and_the_log(self) -> None:
        with self.assertRaisesRegex(RuntimeError, r"(?s)exit code 21.*no profile"):
            await chrome.start_chrome(self.url, command=[sys.executable, "-c", "import sys; print('no profile'); sys.exit(21)"])

    async def test_a_handoff_to_a_chrome_without_the_port_is_explained(self) -> None:
        if os.name == "nt":
            self.skipTest("on Windows the script always exits at once")
        with mock.patch.object(chrome, "HANDOFF_GRACE", 0.3), self.assertRaisesRegex(RuntimeError, "same profile"):
            await chrome.start_chrome(self.url, command=[sys.executable, "-c", ""])

    async def test_a_timeout_is_reported(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "within 0.6 seconds"):
            await chrome.start_chrome(self.url, timeout=0.6, command=[sys.executable, "-c", "import time; time.sleep(3)"])

    async def test_another_program_on_the_port_is_not_taken_for_chrome(self) -> None:
        other = subprocess.Popen([sys.executable, str(self.fake), "other"], stdout=subprocess.DEVNULL,
                                 env={**os.environ, "CHROME_CDP_PORT": str(self.port)})
        self.addCleanup(other.wait)
        self.addCleanup(other.kill)
        for _ in range(50):
            time.sleep(0.1)
            with socket.socket() as s:
                if s.connect_ex(("127.0.0.1", self.port)) == 0:
                    break
        with self.assertRaisesRegex(RuntimeError, "Another program"):
            await chrome.start_chrome(self.url)


class ConfigTest(unittest.IsolatedAsyncioTestCase):
    async def test_only_this_computer(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "only be started on this computer"):
            await chrome.start_chrome("http://192.0.2.1:9222")

    def test_the_port_variable_sets_the_address(self) -> None:
        with mock.patch.dict(os.environ, {"CHROME_CDP_PORT": "9333", "CHROME_CDP_URL": "http://127.0.0.1:9222"}):
            self.assertEqual(BrowserManager().cdp_url, "http://127.0.0.1:9333")

    def test_the_scripts_never_weaken_chrome(self) -> None:
        for script in (PLUGIN_ROOT / "scripts").glob("start-chrome.*"):
            text = script.read_text(encoding="utf-8")
            self.assertNotIn("--no-sandbox", text)
            self.assertNotIn("--remote-debugging-address", text)


if __name__ == "__main__":
    unittest.main()
