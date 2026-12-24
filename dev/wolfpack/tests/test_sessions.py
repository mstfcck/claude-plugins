"""Several sessions, slices and agents at once: owners, running agents, resuming, stopping."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_hooks import HookBase, hook, needs_git  # noqa: E402
from test_next import CHECK, NextBase  # noqa: E402
from wplib import forms, paths, store  # noqa: E402


CLI = 'python3 "/p/scripts/wolfpack.py"'


@needs_git
class SessionsTest(NextBase):
    def bash_as(self, session, command, post=False):
        payload = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(self.root), "session_id": session}
        return (hook.on_post_tool if post else hook.on_pre_tool)(payload)

    def test_the_session_that_starts_a_slice_owns_it(self):
        self.wp("slice", "new", "--title", "X", "--criterion", "c", "--check", f"unit: {CHECK}", "--start")
        self.bash_as("s1", 'python3 "/p/scripts/wolfpack.py" slice new --title X --start', post=True)
        self.assertEqual(self.ledger()["owners"]["S-001"]["session"], "s1")
        self.assertIsNone(self.bash_as("s1", 'python3 "/p/scripts/wolfpack.py" next'))
        out = self.bash_as("s2", 'python3 "/p/scripts/wolfpack.py" next')
        self.assertIn("S-001 belongs to another session", out["hookSpecificOutput"]["additionalContext"])
        # another session's open checks do not hold this session's stop
        (self.root / "app.py").write_text("bad\n")
        self.assertIsNone(hook.stop_gate(self.project, "s2"))
        self.assertEqual(hook.stop_gate(self.project, "s1")["decision"], "block")
        # taking it over on purpose
        self.bash_as("s2", 'python3 "/p/scripts/wolfpack.py" slice resume S-001', post=True)
        self.assertEqual(self.ledger()["owners"]["S-001"]["session"], "s2")

    def test_notes_are_a_shared_record(self):
        self.assertTrue((self.project.wp / "notes").is_dir())
        self.wp("note", "add", "canvas-sync", "D-035 applied to the header", "--summary", "Code vs canvas gaps",
                "--by", "session-b")
        self.wp("note", "add", "canvas-sync", "footer still on the old spacing")
        path = self.project.wp / "notes" / "canvas-sync.md"
        self.assertEqual(forms.check(path.read_text(), ".wolfpack/notes/canvas-sync.md"), [])
        self.assertIn("session-b: D-035 applied to the header", path.read_text())
        self.assertIn("canvas-sync", self.wp("note", "list"))
        self.assertIn("footer still", self.wp("note", "show", "canvas-sync"))


@needs_git
class OwnerTest(NextBase):
    def test_a_slice_started_by_a_multi_line_command_gets_its_owner(self):
        self.wp("slice", "new", "--title", "X", "--criterion", "c", "--check", f"unit: {CHECK}", "--start")
        command = f'{CLI} slice new --title "X" \\\n  --criterion "c" \\\n  --start'
        hook.on_post_tool({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(self.root),
                           "session_id": "s1"})
        self.assertEqual(self.ledger()["owners"]["S-001"]["session"], "s1")
        (self.root / "app.py").write_text("bad\n")
        self.assertIsNone(hook.stop_gate(self.project, "s2"))  # not the owner: not held


@needs_git
class ParallelTest(NextBase):
    files = {"app.py": "x\n", "check.py": "import sys\nsys.exit(0)\n", "web/a.js": "a\n", "api/b.py": "b\n"}

    def slice(self, title, *write):
        args = ["slice", "new", "--title", title, "--criterion", "c", "--check", f"unit: {CHECK}"]
        for w in write:
            args += ["--write", w]
        self.wp(*args)

    def test_disjoint_slices_run_side_by_side_and_keep_their_receipts(self):
        self.slice("Web", "web/**")
        self.slice("API", "api/**")
        self.wp("slice", "start", "S-001")
        code, out = self.run_wp("slice", "start", "S-002")
        self.assertIn("--parallel", out)
        out = self.wp("slice", "start", "S-002", "--parallel")
        self.assertIn("S-002 active in parallel with S-001", out)
        self.assertEqual(self.ledger()["parallel"], ["S-002"])
        self.assertIn("in parallel: S-002", self.wp("status"))
        self.assertEqual(self.run_wp("check", "S-001")[0], 0)
        self.assertEqual(self.run_wp("check", "S-002")[0], 0)
        (self.root / "api" / "b.py").write_text("changed\n")  # S-002's work
        out = self.run_wp("status")[1]
        self.assertIn("checks left: none", out)  # S-001's receipt does not go stale
        self.assertIn("unit (STALE: api/b.py changed)", self.run_wp("slice", "done", "S-002")[1])
        self.assertEqual(self.run_wp("check", "S-002")[0], 0)
        self.wp("slice", "done", "S-001")
        self.assertEqual(self.ledger()["active_slice"], "S-002")
        self.assertEqual(self.ledger()["parallel"], [])

    def test_overlapping_or_missing_scopes_are_refused(self):
        self.slice("Web", "web/**")
        self.slice("Web too", "web/components/**")
        self.slice("No scope")
        self.wp("slice", "start", "S-001")
        self.assertIn("overlap", self.run_wp("slice", "start", "S-002", "--parallel")[1])
        self.assertIn("no `## Write scope`", self.run_wp("slice", "start", "S-003", "--parallel")[1])

    def test_each_session_is_held_only_by_its_own_slices(self):
        self.slice("Web", "web/**")
        self.slice("API", "api/**")
        self.wp("slice", "start", "S-001")
        self.wp("slice", "start", "S-002", "--parallel")
        for session, cmd in (("s1", "slice start S-001"), ("s2", "slice start S-002 --parallel")):
            hook.on_post_tool({"tool_name": "Bash", "tool_input": {"command": f"python3 /p/scripts/wolfpack.py {cmd}"},
                               "cwd": str(self.root), "session_id": session})
        (self.root / "api" / "b.py").write_text("changed\n")
        self.assertIsNone(hook.stop_gate(self.project, "s1"))
        self.assertEqual(hook.stop_gate(self.project, "s2")["decision"], "block")


@needs_git
class ResumeParallelTest(NextBase):
    files = {"app.py": "x\n", "check.py": "import sys\nsys.exit(0)\n", "web/a.js": "a\n", "api/b.py": "b\n"}

    def slice(self, title, write):
        self.wp("slice", "new", "--title", title, "--criterion", "c", "--check", f"unit: {CHECK}", "--write", write)

    def test_resuming_a_parallel_slice_keeps_the_active_one(self):
        self.slice("Web", "web/**")
        self.slice("API", "api/**")
        self.wp("slice", "start", "S-001")
        self.wp("slice", "start", "S-002", "--parallel")
        self.wp("slice", "await", "Which API version?", "--id", "S-002")
        self.wp("slice", "resume", "S-002")
        ledger = self.ledger()
        self.assertEqual((ledger["active_slice"], ledger["parallel"]), ("S-001", ["S-002"]))


@needs_git
class RunningBuilderTest(NextBase):
    def setUp(self):
        super().setUp()
        self.wp("slice", "new", "--title", "X", "--criterion", "c", "--check", f"unit: {CHECK}", "--start")
        self.wp("next")
        (self.root / "app.py").write_text("bad\n")

    def pre(self, tool, **tool_input):
        return hook.on_pre_tool({"tool_name": tool, "tool_input": tool_input, "cwd": str(self.root)})

    def test_the_stop_gate_waits_while_a_builder_runs(self):
        self.assertEqual(hook.stop_gate(self.project)["decision"], "block")
        self.assertIsNone(self.pre("Agent", subagent_type="wolfpack:builder", prompt="Task: .wolfpack/tasks/S-001-1.md",
                                   run_in_background=True))
        out = hook.stop_gate(self.project)
        self.assertNotIn("decision", out)
        self.assertIn("S-001-1 still runs", out["systemMessage"])
        hook.done_running(self.project, "S-001-1")
        self.assertIn("checks still open", hook.stop_gate(self.project)["systemMessage"])  # held once already

    def test_a_resume_with_send_message_counts_too(self):
        store.append_jsonl(self.project.state / "runs.jsonl", {"role": "builder", "run": "a1", "agent": "a1",
                                                               "task": "S-001-1"})
        self.pre("SendMessage", to="a1", message="go on")
        self.assertIn("S-001-1", self.ledger()["running"])
        self.pre("Agent", subagent_type="wolfpack:scout", prompt="Task: .wolfpack/tasks/S-001-2.md")
        self.assertNotIn("S-001-2", self.ledger()["running"])

    def test_an_old_mark_expires(self):
        with store.ledger_tx(self.project) as ledger:
            ledger["running"] = {"S-001-1": {"slice": "S-001", "t": 0}}
        self.assertEqual(hook.stop_gate(self.project)["decision"], "block")


@needs_git
class RunningVerifierTest(NextBase):
    def test_the_stop_gate_waits_while_a_review_runs(self):
        self.wp("slice", "new", "--title", "X", "--criterion", "c", "--check", f"unit: {CHECK}", "--start")
        (self.root / "app.py").write_text("bad\n")
        self.assertEqual(hook.stop_gate(self.project)["decision"], "block")
        hook.on_pre_tool({"tool_name": "Agent", "cwd": str(self.root), "tool_input": {
            "subagent_type": "verifier", "prompt": "Task: .wolfpack/tasks/S-001-2.md", "run_in_background": True}})
        self.assertIn("the agent for S-001-2 still runs", hook.stop_gate(self.project)["systemMessage"])
        store.append_jsonl(self.project.state / "runs.jsonl", {"role": "verifier", "run": "v1", "agent": "v1",
                                                               "task": "S-001-3"})
        hook.on_pre_tool({"tool_name": "SendMessage", "cwd": str(self.root), "tool_input": {"to": "v1", "message": "go"}})
        self.assertIn("S-001-3", self.ledger()["running"])


@needs_git
class ResumeTest(NextBase):
    """A builder that stopped, or asked the user, is resumed with SendMessage instead of a new agent."""
    def setUp(self):
        super().setUp()
        self.wp("slice", "new", "--title", "Rate", "--criterion", "c", "--check", f"unit: {CHECK}", "--start")
        self.wp("next")
        store.append_jsonl(self.project.state / "runs.jsonl",
                           {"role": "builder", "run": "a1", "agent": "a1", "task": "S-001-1"})

    def test_no_report_resumes_the_same_agent(self):
        out = self.wp("next")
        self.assertIn("agent ID `a1`", out)
        self.assertIn("SendMessage", out)
        self.assertIn("from where you stopped", out)
        self.assertIn("wp next --continue", out)
        self.assertEqual(len(self.steps()), len(self.ledger()["slices"]["S-001"]["steps"]))
        self.assertEqual(self.steps()[0], ("builder", "code", "open"))

    def test_the_answer_goes_to_the_same_agent_and_a_new_one_only_with_continue(self):
        self.report("S-001-1", "needs-user", questions=["Round up or down?"])
        self.wp("next")
        self.wp("decide", "--slice", "S-001", "--class", "directional", "--title", "Rounding", "--decision", "Down",
                "--why", "the user said so", "--user-words", "always down")
        out = self.wp("next", "--redo")
        self.assertIn("The user answered", out)
        self.assertIn("agent ID `a1`", out)
        self.assertTrue((self.project.wp / "archive" / "reports" / "S-001-1-1.md").exists())
        self.assertNotIn("D-001", (self.project.wp / "tasks" / "S-001-1.md").read_text())
        self.assertIn("The user answered", self.wp("next"))  # still waiting for the resumed agent
        out = self.wp("next", "--continue")  # the agent is gone: the task is written again, with the decision
        self.assertIn("S-001-1 · builder/code", out)
        self.assertIn("D-001: Rounding: Down", (self.project.wp / "tasks" / "S-001-1.md").read_text())

    def test_the_resumed_agent_report_is_taken_as_usual(self):
        self.report("S-001-1", "needs-user", questions=["Round up or down?"])
        self.wp("next")
        self.wp("next", "--redo")
        self.report("S-001-1")
        self.assertIn("S-001-1 builder/code: done", self.wp("next"))


@needs_git
class StopHookActiveTest(HookBase):
    """When a Stop hook already held this turn, Wolfpack notes the open checks instead of holding again."""
    use_git = True

    def setUp(self):
        super().setUp()
        self.wp("init")
        self.wp("slice", "new", "--title", "X", "--criterion", "c", "--check", "unit: false", "--start")
        (self.root / "app.py").write_text("wip\n")

    def test_no_second_hold(self):
        out = hook.on_stop({"stop_hook_active": True, "cwd": str(self.root)})
        self.assertNotIn("decision", out)
        self.assertIn("checks without a passing receipt", out["systemMessage"])


class VersionNoticeTest(HookBase):
    """A session that runs an older Wolfpack than one installed later tells the user to reload."""
    def setUp(self):
        super().setUp()
        self.wp("init")

    def stop(self, session="s1"):
        return hook.on_stop({"stop_hook_active": False, "session_id": session, "cwd": str(self.root)}) or {}

    def test_an_older_session_is_told_once_to_reload(self):
        from wplib import paths
        hook.on_session_start({"source": "startup", "cwd": str(self.root)})
        self.assertEqual(self.ledger()["newest_release"], paths.plugin_version())
        self.assertNotIn("reload-plugins", self.stop().get("systemMessage", ""))
        self.set_ledger(newest_release="99.0.0")  # a later session started with a newer Wolfpack
        hook.on_session_start({"source": "resume", "cwd": str(self.root)})  # an old session does not lower it
        self.assertEqual(self.ledger()["newest_release"], "99.0.0")
        self.assertIn("Wolfpack 99.0.0 is installed, but this session still runs", self.stop()["systemMessage"])
        self.assertNotIn("reload-plugins", self.stop().get("systemMessage", ""))  # once per session
        self.assertIn("/reload-plugins", self.stop("s2")["systemMessage"])

    def test_version_order(self):
        from wplib import paths
        self.assertGreater(paths.version_key("0.10.0"), paths.version_key("0.9.9"))
        self.assertEqual(paths.version_key(None), ())


if __name__ == "__main__":
    unittest.main()
