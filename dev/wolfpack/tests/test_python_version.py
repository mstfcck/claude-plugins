"""On a Python that is too old or not complete Wolfpack says so, instead of failing in a way nobody sees."""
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

# The first argument names the modules that this Python does not have.
WITHOUT = ("import runpy, sys; sys.modules.update(dict.fromkeys(sys.argv[1].split(','))); sys.argv = sys.argv[2:]; "
           "runpy.run_path(sys.argv[0], run_name='__main__')")
EVENTS = ("SessionStart", "PreToolUse", "PostToolUse", "Stop", "SubagentStop", "Notification", "PreCompact")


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


class IncompletePythonTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name)

    def run_without(self, modules, script, *args, tool="Bash"):
        call = json.dumps({"cwd": str(self.project), "tool_name": tool, "tool_input": {"command": "ls"}})
        env = {**os.environ, "CLAUDE_PROJECT_DIR": str(self.project)}
        return subprocess.run([sys.executable, "-c", WITHOUT, modules, str(SCRIPTS / script), *args], input=call,
                              capture_output=True, text=True, env=env, cwd=self.project)

    def test_the_statistics_module_is_not_needed(self):
        run = self.run_without("statistics", "wolfpack.py", "live")
        self.assertIn("not set up", run.stdout + run.stderr)
        run = self.run_without("statistics", "wolfpack_hook.py", "SessionStart")
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        self.assertNotIn("not complete", run.stdout)

    def test_the_cli_names_what_is_missing(self):
        for module in ("shutil", "http.server"):
            run = self.run_without(module, "wolfpack.py", "live")
            self.assertEqual((run.returncode, run.stderr), (1, ""))
            self.assertIn(module, run.stdout)
            self.assertIn("Install a complete Python", run.stdout)
        self.assertEqual(self.run_without("shutil", "wolfpack.py", "status", "--soft").returncode, 0)

    def test_no_hook_crashes_and_session_start_warns(self):
        for event in EVENTS:
            run = self.run_without("shlex,uuid", "wolfpack_hook.py", event)
            self.assertEqual((run.returncode, run.stderr), (0, ""), event)
            if event == "SessionStart":
                self.assertIn("shlex", json.loads(run.stdout)["systemMessage"])

    def test_bash_asks_only_in_a_wolfpack_project(self):
        self.assertEqual(self.run_without("shlex", "wolfpack_hook.py", "PreToolUse").stdout, "")
        (self.project / ".wolfpack").mkdir()
        out = json.loads(self.run_without("shlex", "wolfpack_hook.py", "PreToolUse").stdout)
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "ask")
        self.assertEqual(self.run_without("shlex", "wolfpack_hook.py", "PreToolUse", tool="Read").stdout, "")

    def test_a_module_that_only_the_cli_needs_does_not_end_the_hook(self):
        code = ("import sys; sys.modules['http.server'] = None; sys.path.insert(0, sys.argv[1])\n"
                "try:\n    import wolfpack\nexcept ImportError:\n    print('ImportError')")
        run = subprocess.run([sys.executable, "-c", code, str(SCRIPTS)], capture_output=True, text=True)
        self.assertEqual(run.stdout.strip(), "ImportError", run.stderr)


if __name__ == "__main__":
    unittest.main()
