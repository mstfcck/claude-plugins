"""Work in proportion: call budgets, check bars with a tolerance, and weighing a costly bar."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_hooks import hook, needs_git  # noqa: E402
from test_next import CHECK, NextBase  # noqa: E402
from wplib import fm, store  # noqa: E402


class CallBudgetNoteTest(NextBase):
    """No turn limit for the builder; a note when it stops changing files instead."""
    def call(self, tool, agent="b1", agent_type="wolfpack:builder", n=0):
        args = {"file_path": str(self.root / "app.py")} if tool in ("Read", "Edit") else {"command": f"echo {n}"}
        if tool == "Edit":
            args.update(old_string="a", new_string="b")
        out = hook.on_pre_tool({"tool_name": tool, "tool_input": args, "cwd": str(self.root),
                                "agent_id": agent, "agent_type": agent_type})
        return ((out or {}).get("hookSpecificOutput") or {}).get("additionalContext") or ""

    def test_a_note_at_the_call_budget_and_every_10_calls_after(self):
        """A call budget per run replaces the no-write stall note."""
        notes = [self.call("Edit" if n % 5 == 0 else "Read" if n % 2 else "Bash", n=n) for n in range(1, 111)]
        self.assertEqual([i + 1 for i, n in enumerate(notes) if "budget is 100" in n], [100, 110])
        self.assertIn("status `partial`", notes[99])
        self.assertEqual(self.call("Read", "v1", "wolfpack:verifier"), "")

    def test_no_turn_limit_in_the_agent_or_the_task(self):
        import wolfpack_hook
        agent = (Path(wolfpack_hook.paths.PLUGIN_ROOT) / "agents" / "builder.md").read_text()
        self.assertNotIn("maxTurns", agent)
        self.wp("slice", "new", "--title", "X", "--criterion", "c", "--check", f"unit: {CHECK}", "--start")
        self.wp("next")
        self.assertNotIn("turns", (self.project.wp / "tasks" / "S-001-1.md").read_text())


@needs_git
class CallBudgetTest(NextBase):
    """The call budget of a run comes from the recorded runs of its mode."""
    def calls(self, n):
        builder = {"agent_id": "b1", "agent_type": "wolfpack:builder", "cwd": str(self.root)}
        for i in range(n):
            hook.on_pre_tool({"tool_name": "Bash", "tool_input": {"command": f"echo {i}"}, **builder})
        return [e for e in store.read_jsonl(self.project.events) if e["event"] == "over_budget"]

    def test_three_times_the_median_of_the_mode(self):
        prof = self.project.file("profile.md")
        prof.write_text(prof.read_text().replace("| design | none |", "| design | light |"))
        self.wp("slice", "new", "--title", "X", "--criterion", "c", "--touches", "ui", "--check", f"unit: {CHECK}",
                "--start")
        self.wp("next")
        for i, calls in enumerate((15, 20, 25)):
            store.append_jsonl(self.project.state / "runs.jsonl", {"role": "builder", "run": f"r{i}", "mode": "design",
                                                                   "calls": calls})
        self.assertEqual(self.calls(59), [])
        ev = self.calls(1)
        self.assertEqual((ev[0]["budget"], ev[0]["mode"]), (60, "design"))

    def test_the_default_before_3_runs(self):
        self.wp("slice", "new", "--title", "X", "--criterion", "c", "--check", f"unit: {CHECK}", "--start")
        self.wp("next")
        self.assertEqual(self.calls(99), [])
        self.assertEqual(self.calls(1)[0]["budget"], 100)


class BarTest(unittest.TestCase):
    def test_a_check_carries_its_bar(self):
        check = fm.parse_check("golden: npm run golden [inputs: video/**] [bar: dE < 2 (WCAG 2.2)]")
        self.assertEqual(check, {"name": "golden", "run": "npm run golden", "inputs": ["video/**"],
                                 "bar": "dE < 2 (WCAG 2.2)"})
        self.assertEqual(fm.parse_check(fm.format_check(check)), check)


@needs_git
class BarInTaskTest(NextBase):
    def test_the_code_task_names_the_bar(self):
        self.wp("slice", "new", "--title", "X", "--criterion", "c", "--check",
                f"unit: {CHECK} [bar: no visible change at 100% zoom (team rule)]", "--start")
        self.wp("next")
        task = (self.project.wp / "tasks" / "S-001-1.md").read_text()
        self.assertIn("its bar: no visible change at 100% zoom (team rule). Meet it; do not polish past it", task)


@needs_git
class WeighTest(NextBase):
    def setUp(self):
        super().setUp()
        self.wp("slice", "new", "--title", "X", "--criterion", "c", "--check", f"unit: {CHECK}", "--start")
        self.wp("next")
        with store.ledger_tx(self.project) as ledger:
            ledger["fix_counts"] = {"unit": 2}  # two fixes in earlier slices
        (self.root / "app.py").write_text("bad\n")
        self.report("S-001-1")

    def test_the_third_fix_for_one_check_is_weighed_by_the_lead(self):
        out = self.wp("next")
        self.assertIn("unit sent the work back 3 times. Weigh the bar before more work; you decide it", out)
        self.assertNotIn("needs the user", out)  # the lead decides; nobody waits
        self.assertNotIn("task: .wolfpack/tasks/S-001-2.md", out)
        self.assertEqual(self.ledger()["fix_counts"]["unit"], 0)
        weighed = [e for e in store.read_jsonl(self.project.events) if e["event"] == "rule_weighed"]
        self.assertEqual([(e["slice"], e["checks"]) for e in weighed], [("S-001", ["unit"])])
        fix = self.ledger()["slices"]["S-001"]["steps"][-1]
        self.assertEqual((fix["mode"], fix["weigh"]["checks"], fix["for"]), ("fix", ["unit"], ["unit"]))
        out = self.wp("next", "--redo")  # the lead keeps the bar
        self.assertIn("task: .wolfpack/tasks/S-001-2.md", out)

    def test_a_waived_bar_needs_no_fix(self):
        self.wp("next")
        self.wp("waive", "unit", "--reason", "the user: not worth it")
        out = self.wp("next", "--redo")
        self.assertIn("S-001-2: not needed", out)
        self.assertIn("every step and check is done", out)


class ChainTest(NextBase):
    @needs_git
    def test_a_third_run_of_one_step_is_weighed(self):
        self.wp("slice", "new", "--title", "X", "--criterion", "c", "--check", f"unit: {CHECK}", "--start")
        self.wp("next")
        self.assertIn("S-001-2", self.wp("next", "--continue"))  # the first continuation goes on
        out = self.wp("next", "--continue")
        self.assertIn("code work needed 3 runs (continued 2 times). Weigh the bar", out)
        self.assertIn("task: .wolfpack/tasks/S-001-3.md", self.wp("next", "--redo"))


@needs_git
class ProportionFindingTest(NextBase):
    def test_a_review_that_questions_a_bar_is_named(self):
        self.full("accessibility", "WCAG 2.2 AA")
        self.wp("slice", "new", "--title", "Y", "--criterion", "c", "--touches", "ui", "--check", f"unit: {CHECK}",
                "--start")
        sid = self.ledger()["active_slice"]
        with store.ledger_tx(self.project) as ledger:
            steps = ledger["slices"][sid]["steps"]
            for s in steps:
                if s["role"] == "builder":
                    s["status"] = "done"
            review = next(s for s in steps if s["role"] == "verifier")
            review["issued"] = True
        (self.root / "app.py").write_text("ok\n")
        self.run_wp("check", sid)  # the artifact check fails; only the review matters here
        self.review(sid, "accessibility", "CLEAR")
        path = self.project.wp / "reviews" / f"{sid}-accessibility.md"
        path.write_text(path.read_text().replace("## Findings\n", "## Findings\n1. P1 proportion contrast: 4 fixes, "
                                                                  "AA is enough (WCAG 2.2)\n"))
        self.wp("receipt", "--review", str(path))
        self.assertIn("a review questions a bar as out of proportion", self.wp("next", sid))


class ProportionAgentsTest(unittest.TestCase):
    """The builder and the challenger carry the proportion rule too."""
    def test_the_rule_is_in_both_agents(self):
        agents = Path(__file__).resolve().parents[3] / "plugins" / "wolfpack" / "agents"
        self.assertIn("meet it, do not polish past it", (agents / "builder.md").read_text())
        self.assertIn("P1 `proportion` finding", (agents / "challenger.md").read_text())


if __name__ == "__main__":
    unittest.main()
