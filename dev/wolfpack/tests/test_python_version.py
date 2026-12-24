"""On a Python older than 3.11 Wolfpack says so, instead of failing in a way nobody sees."""
import ast
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[3] / "plugins" / "wolfpack" / "scripts"
OLD = ("import runpy, sys; sys.version_info = (3, 9, 6, 'final', 0); sys.argv = sys.argv[1:]; "
       "runpy.run_path(sys.argv[0], run_name='__main__')")


class OldPythonTest(unittest.TestCase):
    def run_old(self, script, *args, stdin="", project=None):
        env = {**os.environ, "CLAUDE_PROJECT_DIR": str(project or "/nonexistent")}
        return subprocess.run([sys.executable, "-c", OLD, str(SCRIPTS / script), *args], input=stdin,
                              capture_output=True, text=True, env=env)

    def test_the_cli_refuses(self):
        run = self.run_old("wolfpack.py", "status")
        self.assertEqual(run.returncode, 1, run.stderr)
        self.assertIn("needs Python 3.11", run.stdout)
        self.assertEqual(self.run_old("wolfpack.py", "status", "--soft").returncode, 0)

    def test_session_start_warns(self):
        run = self.run_old("wolfpack_hook.py", "SessionStart")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("needs Python 3.11", json.loads(run.stdout)["systemMessage"])

    def test_bash_asks_only_in_a_wolfpack_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            call = json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls"}})
            self.assertEqual(self.run_old("wolfpack_hook.py", "PreToolUse", stdin=call, project=tmp).stdout, "")
            (Path(tmp) / ".wolfpack").mkdir()
            out = json.loads(self.run_old("wolfpack_hook.py", "PreToolUse", stdin=call, project=tmp).stdout)
            self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "ask")

    def test_the_entry_files_parse_on_older_versions(self):
        for name in ("wolfpack.py", "wolfpack_hook.py"):
            ast.parse((SCRIPTS / name).read_text(encoding="utf-8"), feature_version=(3, 9))


if __name__ == "__main__":
    unittest.main()
