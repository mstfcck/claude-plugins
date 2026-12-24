"""End-to-end stdio JSON-RPC 2.0 subprocess test for launcher.py + server.py."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

from support import PLUGIN_ROOT, TESTS


class TestMCPStdioSubprocess(unittest.TestCase):
    def test_full_stdio_session_over_wire(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            env = os.environ.copy()
            env["GEMINI_MCP_NO_VENV"] = "1"
            env["PYTHONPATH"] = str(TESTS)  # --mock imports mock_browser from here
            env["GEMINI_DOWNLOAD_DIR"] = tmpdir
            env["GEMINI_POLL_INTERVAL"] = "0.01"

            requests = [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "claude-code-test", "version": "1.0"}}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "gemini_ask", "arguments": {"prompt": "Teach me MCP architecture", "tool_mode": "guided_learning"}}},
            ]
            wire_input = "\n".join(json.dumps(r) for r in requests) + "\n"

            proc = subprocess.run(
                [sys.executable, str(PLUGIN_ROOT / "mcp_server" / "launcher.py"), "--mock"],
                input=wire_input,
                capture_output=True,
                text=True,
                env=env,
                timeout=10,
            )
            self.assertEqual(proc.returncode, 0, f"Server failed: {proc.stderr}")
            lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
            self.assertEqual(len(lines), 3, f"Expected 3 JSON-RPC responses, got {len(lines)}: {lines}")

            init_resp, tools_resp, call_resp = [json.loads(ln) for ln in lines]
            self.assertEqual(init_resp["id"], 1)
            self.assertEqual(init_resp["result"]["protocolVersion"], "2025-06-18")

            tool_names = [t["name"] for t in tools_resp["result"]["tools"]]
            self.assertEqual(len(tool_names), 27)
            for expected in ("gemini_start_chrome", "gemini_ask", "gemini_select_model", "gemini_select_tool", "gemini_deep_research", "gemini_canvas", "gemini_media", "gemini_notebooks", "gemini_scheduled", "gemini_gems", "browser_snapshot", "browser_open_and_read"):
                self.assertIn(expected, tool_names)

            self.assertEqual(call_resp["id"], 3)
            self.assertFalse(call_resp["result"]["isError"])
            payload = json.loads(call_resp["result"]["content"][0]["text"])
            self.assertEqual(payload["status"], "COMPLETED")
            self.assertEqual(payload["tool_mode"], "guided_learning")

    def test_a_long_call_blocks_neither_a_ping_nor_its_own_cancellation(self) -> None:
        env = {**os.environ, "GEMINI_MCP_NO_VENV": "1", "PYTHONPATH": str(TESTS), "GEMINI_POLL_INTERVAL": "30"}  # the prompt waits 30 s
        with tempfile.TemporaryDirectory() as tmpdir:
            env["GEMINI_DOWNLOAD_DIR"] = tmpdir
            proc = subprocess.Popen([sys.executable, str(PLUGIN_ROOT / "mcp_server" / "launcher.py"), "--mock"],
                                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, env=env)
            timer = threading.Timer(15, proc.kill)
            timer.start()
            try:
                started = time.monotonic()
                for message in (
                    {"id": 1, "method": "tools/call", "params": {"name": "gemini_ask", "arguments": {"prompt": "Hi"}}},
                    {"id": 2, "method": "ping"},
                    {"method": "notifications/cancelled", "params": {"requestId": 1}},
                    {"id": 3, "method": "tools/call", "params": {"name": "gemini_list_chats", "arguments": {}}},
                ):
                    proc.stdin.write(json.dumps({"jsonrpc": "2.0", **message}) + "\n")
                    proc.stdin.flush()
                self.assertEqual([json.loads(proc.stdout.readline())["id"] for _ in range(2)], [2, 3])
                proc.stdin.close()
                self.assertEqual(proc.wait(timeout=10), 0)
                self.assertLess(time.monotonic() - started, 10)
            finally:
                timer.cancel()
                proc.kill()
                proc.stdout.close()
                proc.wait()

    def test_launcher_switches_to_the_configured_venv(self) -> None:
        """A venv's python is a symlink to the base python, so comparing resolved binaries never switched."""
        import venv

        with tempfile.TemporaryDirectory() as tmpdir:
            venv_dir = Path(tmpdir) / "venv"
            venv.create(venv_dir, with_pip=False, symlinks=os.name != "nt")
            code = (
                "import os, sys; sys.path.insert(0, sys.argv[1]); from mcp_server import launcher\n"
                "from pathlib import Path\n"
                "p = launcher._find_venv_python(Path(sys.argv[1])); print(p); print(launcher._running_in(p))"
            )
            env = {**os.environ, "GEMINI_VENV_DIR": str(venv_dir)}
            found: Path | None = None
            for python, inside in ((sys.executable, "False"), (None, "True")):
                proc = subprocess.run([python or str(found), "-c", code, str(PLUGIN_ROOT)], capture_output=True, text=True, env=env, timeout=30)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                path, running = proc.stdout.split("\n")[:2]
                found = Path(path)
                self.assertTrue(found.is_relative_to(venv_dir))
                self.assertEqual(running, inside)


if __name__ == "__main__":
    unittest.main()
