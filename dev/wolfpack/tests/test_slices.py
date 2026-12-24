"""Slices from plan to commit: acceptance tests, checks and their inputs, partial work, sources."""
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_hooks import hook, needs_git  # noqa: E402
from test_next import CHECK, NextBase  # noqa: E402
from wplib import fm, forms  # noqa: E402
import wolfpack  # noqa: E402


def remaining_report(base, items):
    head, rest = base.split("## Remaining\n", 1)
    return head + "## Remaining\n" + "".join(f"- {i}\n" for i in items) + "\n## Log" + rest.split("## Log", 1)[1]


@needs_git
class AcceptanceTestsTest(NextBase):
    """Tests first: written, approved by the user, frozen; the code must pass them unchanged."""

    def test_tests_step_approval_freeze_and_change(self):
        self.wp("slice", "new", "--title", "Remove", "--criterion", "Remove takes the line out",
                "--check", f"unit: {CHECK}", "--acceptance", "tests/acceptance/**", "--start")
        self.assertEqual(self.steps(), [("builder", "tests", "open"), ("builder", "code", "open")])
        out = self.wp("next")
        self.assertIn("S-001-1 · builder/tests", out)
        task = (self.project.wp / "tasks" / "S-001-1.md").read_text()
        self.assertEqual(forms.check(task, ".wolfpack/tasks/S-001-1.md"), [])
        self.assertIn("<!-- from: playbooks/tests.md -->", task)
        self.assertIn("## Write only\n- tests/acceptance/**\n", task)
        test = self.root / "tests" / "acceptance" / "test_remove.py"
        test.parent.mkdir(parents=True)
        test.write_text("assert False  # AC-1\n")
        self.report("S-001-1")
        out = self.wp("next")
        self.assertIn("Show the user the acceptance tests (tests/acceptance/test_remove.py)", out)
        self.assertIn("wp decide --tests --slice S-001", out)
        self.assertIn("Show the user the acceptance tests", self.wp("next"))  # no code task before the approval
        self.wp("decide", "--tests", "--slice", "S-001", "--class", "directional", "--title", "Acceptance tests",
                "--decision", "test_remove.py as written", "--why", "covers AC-1", "--user-words", "looks right")
        out = self.wp("next")
        self.assertIn("acceptance tests frozen (D-001)", out)
        self.assertIn("S-001-2 · builder/code", out)
        code_task = (self.project.wp / "tasks" / "S-001-2.md").read_text()
        self.assertIn("never change them", code_task)
        self.assertIn("the approved acceptance tests pass, unchanged", code_task)
        # a write to the frozen tests: a warning, and `next` sends the change to the user
        builder = {"agent_id": "a1", "agent_type": "wolfpack:builder"}
        out = self.pre("Edit", file_path=str(test), old_string="False", new_string="True", _extra=builder)
        self.assertIn("approved by the user", out["hookSpecificOutput"]["additionalContext"])
        test.write_text("assert True  # AC-1\n")
        self.report("S-001-2")
        out = self.wp("next")
        self.assertIn("the acceptance tests changed after the user approved them", out)
        # the user approves the change: a new decision refreezes
        self.wp("decide", "--tests", "--slice", "S-001", "--class", "directional", "--title", "Acceptance tests v2",
                "--decision", "AC-1 test simplified", "--why", "the user agreed", "--user-words", "fine")
        out = self.wp("next")
        self.assertIn("acceptance tests frozen (D-002)", out)
        self.assertNotIn("changed after the user approved", out)

    def test_without_acceptance_globs_nothing_changes(self):
        self.wp("slice", "new", "--title", "X", "--criterion", "c", "--check", f"unit: {CHECK}", "--start")
        self.assertEqual(self.steps(), [("builder", "code", "open")])


@needs_git
class RunTheAppTest(NextBase):
    def test_a_code_task_asks_the_builder_to_run_the_app_when_the_profile_has_a_run_command(self):
        prof = self.project.file("profile.md")
        prof.write_text(prof.read_text().replace("- run: Pending", "- run: npm start"))
        self.wp("slice", "new", "--title", "X", "--criterion", "c", "--check", f"unit: {CHECK}", "--start")
        self.wp("next")
        task = (self.project.wp / "tasks" / "S-001-1.md").read_text()
        self.assertIn("you ran the app (`npm start`)", task)
        self.assertIn("### 5. Run it", task)


@needs_git
class PartialTest(NextBase):
    def setUp(self):
        super().setUp()
        self.wp("slice", "new", "--title", "Big", "--criterion", "a", "--criterion", "b",
                "--check", f"unit: {CHECK}", "--start")
        self.wp("next")

    def test_a_partial_report_becomes_a_continuation_step(self):
        self.report("S-001-1", "partial")
        path = self.project.wp / "reports" / "S-001-1.md"
        path.write_text(remaining_report(path.read_text(), ["AC-2: the empty state", "tests for AC-2"]))
        self.assertEqual(forms.check(path.read_text(), ".wolfpack/reports/S-001-1.md"), [])
        out = self.wp("next")
        self.assertIn("the report says partial; the rest goes to a new step", out)
        self.assertIn("S-001-2 · builder/code", out)
        self.assertEqual(self.steps()[:2], [("builder", "code", "partial"), ("builder", "code", "open")])
        task = (self.project.wp / "tasks" / "S-001-2.md").read_text()
        self.assertIn("Continue S-001-1 (the report says partial). What is left: AC-2: the empty state; tests for AC-2",
                      task)
        self.assertIn(".wolfpack/reports/S-001-1.md: its `## For the next step` and what it left (`## Remaining`)", task)
        self.assertEqual(task.count(".wolfpack/reports/S-001-1.md"), 1)
        self.assertIn("status: done", (self.project.wp / "tasks" / "S-001-1.md").read_text())

    def test_continue_picks_up_a_builder_that_ended_without_a_report(self):
        self.assertIn("wp next --continue", self.wp("next"))
        out = self.wp("next", "--continue")
        self.assertIn("the agent ended without a report", out)
        task = (self.project.wp / "tasks" / "S-001-2.md").read_text()
        self.assertIn("`wp diff S-001 --stat`: what is already changed", task)


@needs_git
class ContinuationLabelTest(NextBase):
    def test_a_continuation_names_the_step_it_continues(self):
        self.wp("slice", "new", "--title", "X", "--criterion", "c", "--check", f"unit: {CHECK}", "--start")
        self.wp("next")
        out = self.wp("next", "--continue")
        self.assertIn("S-001-2 · builder/code (step 2 of 2, continues S-001-1)", out)


@needs_git
class OutsideSandboxTest(NextBase):
    def setUp(self):
        super().setUp()
        prof = self.project.file("profile.md")
        prof.write_text(prof.read_text().replace("- outside-sandbox: Pending", "- outside-sandbox: git push, npm run render"))
        self.wp("slice", "new", "--title", "X", "--criterion", "c", "--check", f"unit: {CHECK}", "--start")
        self.wp("next")

    def test_the_task_names_them_and_the_builder_is_stopped_before_it_tries(self):
        task = (self.project.wp / "tasks" / "S-001-1.md").read_text()
        self.assertIn("only work outside the sandbox, so do not run them: git push, npm run render", task)
        builder = {"agent_id": "b1", "agent_type": "wolfpack:builder"}
        self.assertEqual(self.bash("npm run render -- --scene 3", **builder), "deny")
        self.assertEqual(self.bash("cd video && git push origin main", **builder), "deny")
        self.assertIsNone(self.bash("npm run render-preview", **builder))
        self.assertNotEqual(self.bash("npm run render"), "deny")  # the lead may run it

    def test_wp_next_hands_the_listed_commands_to_the_lead_once(self):
        self.report("S-001-1")
        path = self.project.wp / "reports" / "S-001-1.md"
        head, rest = path.read_text().split("## For the lead to run\n", 1)
        path.write_text(head + "## For the lead to run\n- npm run render -- --scene 3\n" + rest.split("\n", 1)[1])
        out = self.wp("next")
        self.assertIn("only work outside the sandbox", out)
        self.assertIn("  npm run render -- --scene 3", out)
        self.assertNotIn("unit:", out)  # the checks wait for the lead
        self.assertIn("unit: CLEAR", self.wp("next"))


@needs_git
class UsabilityTest(NextBase):
    def test_timeline_shows_each_step_with_its_runs(self):
        self.wp("slice", "new", "--title", "X", "--criterion", "c", "--check", f"unit: {CHECK}", "--start")
        self.wp("next")
        tr = Path(self.tmp.name) / "agent.jsonl"
        prompt = json.dumps({"type": "user", "message": {"content": "Task: .wolfpack/tasks/S-001-1.md"}})
        tr.write_text(prompt + "\n" + "\n".join(json.dumps({"type": "assistant", "message": {"id": f"m{i}", "usage": {
            "input_tokens": 10, "output_tokens": 5}, "content": []}}) for i in range(7)) + "\n")
        hook.on_subagent_stop({"agent_type": "wolfpack:builder", "agent_id": "b1", "agent_transcript_path": str(tr),
                               "last_assistant_message": "", "stop_hook_active": True})
        out = self.wp("status", "--timeline")
        self.assertRegex(out, r"S-001-1\s+builder/code\s+\d{4}-\d\d-\d\dT\S+\s+1\s+7\s+105\s+open")

    def test_redo_with_nothing_to_redo_says_so(self):
        self.assertIn("nothing to redo or continue: no slice is active", self.wp("next", "--redo"))
        self.wp("slice", "new", "--title", "X", "--criterion", "c", "--check", f"unit: {CHECK}", "--start")
        self.wp("next")
        self.assertIn("nothing to redo: no step waits for the user's answer", self.wp("next", "--redo"))

    def test_supersedes_in_one_call(self):
        self.wp("decide", "--title", "SQLite", "--class", "foundational", "--decision", "SQLite", "--why", "one user")
        out = self.wp("decide", "--title", "Postgres", "--class", "foundational", "--decision", "Postgres",
                      "--why", "sync", "--supersedes", "D-001")
        self.assertIn("D-001 → superseded by D-002", out)
        self.assertIn("superseded by D-002", (self.project.wp / "archive" / "decisions" / "D-001.md").read_text())
        self.assertNotIn("D-001", self.project.file("decisions.md").read_text())


@needs_git
class CheckInputsTest(NextBase):
    files = {"app.py": "print('hi')\n", "check.py": "import sys\nsys.exit(0)\n", "docs/readme.md": "x\n",
             "style.css": "a{}\n"}

    def test_a_check_with_inputs_survives_unrelated_changes_and_says_what_made_it_stale(self):
        self.wp("slice", "new", "--title", "X", "--criterion", "c",
                "--check", f"unit: {CHECK} [inputs: app.py, check.py]", "--check", f"render: {CHECK}", "--start")
        fields, body, _ = __import__("wolfpack").read_slice(self.project, "S-001")
        self.assertIn(f"- unit: {CHECK} [inputs: app.py, check.py]", body)
        self.assertEqual(self.run_wp("check")[0], 0)
        (self.root / "docs" / "readme.md").write_text("changed\n")
        out = self.run_wp("status")[1]
        self.assertNotIn("unit (", out)  # its inputs did not change
        self.assertIn("render (STALE: docs/readme.md changed)", out)
        (self.root / "style.css").write_text("a{color:red}\n")
        (self.root / "app.py").write_text("print('ok')\n")
        out = self.run_wp("status")[1]
        self.assertIn("unit (STALE: app.py changed)", out)


@needs_git
class StaleTest(NextBase):
    """A change outside what a check reads does not make it stale."""
    def test_an_artifact_check_binds_to_its_own_path(self):
        from wplib import receipts
        check = fm.parse_check("artifact:prototypes/S-001/")
        (self.root / "prototypes" / "S-001").mkdir(parents=True)
        (self.root / "prototypes" / "S-001" / "a.html").write_text("a")
        before = receipts.check_fingerprint(self.project, check, "whole")
        (self.root / "README.md").write_text("a pinned canvas\n")
        self.assertEqual(receipts.check_fingerprint(self.project, check, "whole"), before)
        (self.root / "prototypes" / "S-001" / "a.html").write_text("b")
        self.assertNotEqual(receipts.check_fingerprint(self.project, check, "whole"), before)

    def test_a_slow_check_without_inputs_gets_a_note(self):
        import wolfpack
        self.wp("slice", "new", "--title", "X", "--criterion", "c", "--check", f"unit: {CHECK}", "--start")
        with mock.patch.object(wolfpack, "SLOW_CHECK", -1):
            code, out = self.run_wp("check")
        self.assertIn("unit took over -1s and names no inputs", out)
        code, out = self.run_wp("check")
        self.assertNotIn("names no inputs", out)


@needs_git
class CommitTest(NextBase):
    files = {"app.py": "x\n", "check.py": "import sys\nsys.exit(0)\n", "web/a.js": "a\n", "voice/take.wav": "w\n"}

    def setUp(self):
        super().setUp()
        import os
        from unittest import mock
        env = {"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "t",
               "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t",
               "GIT_COMMITTER_EMAIL": "t@example.invalid"}
        self.genv = mock.patch.dict(os.environ, env)
        self.genv.start()
        self.addCleanup(self.genv.stop)
        prof = self.project.file("profile.md")
        prof.write_text(prof.read_text().replace("- never-commit: Pending", "- never-commit: voice/**"))

    def git_out(self, *args):
        import subprocess
        return subprocess.run(["git", *args], cwd=self.root, capture_output=True, text=True).stdout

    def test_done_commit_stages_the_slice_only_and_writes_a_conventional_message(self):
        self.wp("slice", "new", "--title", "Add the web player", "--criterion", "c", "--check", f"unit: {CHECK}",
                "--write", "web/**", "--write", "voice/**", "--start")
        (self.root / "web" / "a.js").write_text("player\n")
        (self.root / "voice" / "take.wav").write_text("new take\n")
        (self.root / "app.py").write_text("someone else's change\n")
        self.wp("check")
        out = self.wp("slice", "done", "--commit")
        self.assertIn("committed 1 file(s) and the slice's records: feat: add the web player", out)
        self.assertIn("not staged (never-commit in the profile): voice/take.wav", out)
        self.assertIn("left out (outside the slice's write scope", out)
        self.assertEqual(self.git_out("log", "-1", "--format=%s"), "feat: add the web player\n")
        files = self.git_out("show", "--name-only", "--format=", "HEAD").split()
        self.assertIn("web/a.js", files)
        self.assertNotIn("voice/take.wav", files)
        self.assertNotIn("app.py", files)
        self.assertTrue(any(f.startswith(".wolfpack/") for f in files))


@needs_git
class SourcesTest(NextBase):
    def test_pin_check_and_a_warning_when_the_slice_closes(self):
        live = self.root / "canvas-version.txt"
        live.write_text("v14\n")
        self.wp("source", "pin", "canvas", "v14", "--probe", "cat canvas-version.txt")
        index = self.project.file("sources.md")
        self.assertEqual(forms.check(index.read_text(), ".wolfpack/sources.md"), [])
        self.assertIn("every pinned source matches", self.wp("source", "check"))
        live.write_text("v15\n")
        code, out = self.run_wp("source", "check")
        self.assertEqual(code, 1)
        self.assertIn("canvas: pinned v14, live v15", out)
        self.wp("slice", "new", "--title", "X", "--criterion", "c", "--check", f"unit: {CHECK}", "--start")
        self.wp("check")
        self.assertIn("canvas is pinned at v14 but the live version is v15", self.wp("slice", "done"))
        self.wp("source", "pin", "canvas", "v15")  # the probe is kept
        self.assertIn("cat canvas-version.txt", index.read_text())
        self.wp("source", "note", "canvas", "header spacing differs from v15")
        self.assertIn("header spacing", (self.project.wp / "notes" / "source-canvas.md").read_text())


class SliceSizeTest(NextBase):
    def test_many_criteria_suggest_a_split(self):
        out = self.wp("slice", "new", "--title", "Big", *[a for i in range(7) for a in ("--criterion", f"c{i}")],
                      "--check", f"unit: {CHECK}")
        self.assertIn("note: 7 acceptance criteria", out)
        self.assertNotIn("note:", self.wp("slice", "new", "--title", "Small", "--criterion", "c",
                                          "--check", f"unit: {CHECK}"))


if __name__ == "__main__":
    unittest.main()
