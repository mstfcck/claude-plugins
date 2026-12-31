"""The friction report (`wp feedback`), what it collects and the `/wolfpack:feedback` skill."""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_hooks import HookBase, hook, needs_git  # noqa: E402
from test_next import CHECK, NextBase  # noqa: E402
from wplib import fm, forms, friction, paths, runs, store  # noqa: E402
import wolfpack  # noqa: E402


class FrictionBase(NextBase):
    def ev(self, kind, n=1, **data):
        for _ in range(n):
            store.event(self.project, kind, **data)

    def run_rec(self, task, total, mode="code"):
        store.append_jsonl(self.project.state / "runs.jsonl", {"role": "builder", "run": task, "agent": task,
                                                               "task": task, "mode": mode, "input": total})


class CollectTest(FrictionBase):
    def test_the_hooks_record_stalls_and_repeats(self):
        builder = {"agent_id": "b1", "agent_type": "wolfpack:builder", "cwd": str(self.root)}
        with mock.patch.object(hook, "BUDGET_DEFAULT", 30):
            for n in range(30):
                hook.on_pre_tool({"tool_name": "Bash", "tool_input": {"command": f"echo {n}"}, **builder})
        for _ in range(3):
            hook.on_pre_tool({"tool_name": "Bash", "tool_input": {"command": "make test"}, **builder})
        kinds = [e["event"] for e in store.all_events(self.project)]
        self.assertEqual(kinds.count("over_budget"), 1)
        self.assertEqual(kinds.count("repeat"), 1)
        self.run_rec("S-001-1", 1)
        store.append_jsonl(self.project.state / "runs.jsonl", {"role": "builder", "run": "b1", "agent": "b1",
                                                               "task": "S-001-1"})
        found = friction.collect(self.project)
        self.assertEqual(found["over_budget"]["examples"], {"S-001-1": 1})  # the agent ID is mapped to its task
        self.assertEqual(found["repeat"]["examples"], {"S-001-1 Bash": 1})  # no command text

    def test_the_report_fits_its_template_and_puts_the_most_frequent_first(self):
        self.ev("warn", 3, rule="lead-scope")
        self.ev("ask_approved", 1, rules=["env-read"])
        self.ev("step_continued", 2, task="S-001-1", why="the report says partial")
        self.ev("stop_gate", 1, slice="S-001", decision="allow")  # not a hold: not counted
        store.issue(self.project, "runs", "ValueError: x")
        text = friction.render(self.project, today="2026-12-20")
        self.assertEqual(forms.check(text, ".wolfpack/feedback.md"), [])
        rows = [l for l in forms.section(fm.split(text)[1], "Friction").splitlines() if l.startswith("- ")]
        self.assertTrue(rows[0].startswith("- a convention rule warned: 3 (lead-scope ×3)"))
        self.assertIn("look at: policy/default-policy.json", rows[0])
        self.assertEqual(len(rows), 4)
        self.assertIn("7 friction signals of 4 kinds", text)

    def test_since_drops_older_signals(self):
        store.append_jsonl(self.project.events, {"ts": "2026-01-01T00:00:00Z", "event": "warn", "rule": "old"})
        self.ev("warn", 1, rule="new")
        self.assertEqual(friction.collect(self.project, since="2026-06-01")["warn"]["examples"], {"new": 1})

    def test_heavy_runs_are_those_above_twice_the_median(self):
        for task, total in (("S-001-1", 100_000), ("S-002-1", 110_000), ("S-003-1", 90_000), ("S-004-1", 400_000)):
            self.run_rec(task, total)
        self.assertEqual(friction.heavy_runs(self.project), ["S-004-1 builder/code: $0.80 (median $0.21)"])


@needs_git
class CommandTest(FrictionBase):
    def test_report_notes_and_proposals(self):
        self.ev("warn", 2, rule="lead-scope")
        out = self.wp("feedback")
        self.assertIn("wrote .wolfpack/feedback.md (counts only, no model)", out)
        self.assertIn("a convention rule warned: 2", out)
        self.wp("feedback", "add", "the", "builder", "redid", "the", "tests")
        self.wp("feedback", "propose", "lead-scope: fires on reads → warn only on writes")
        text = (self.project.wp / "feedback.md").read_text()
        self.assertIn("- the builder redid the tests", forms.section(fm.split(text)[1], "Your notes"))
        self.assertIn("- lead-scope: fires on reads", forms.section(fm.split(text)[1], "Proposals"))
        self.assertEqual(forms.check(text, ".wolfpack/feedback.md"), [])
        self.assertIn("## Friction", self.wp("feedback", "--print"))
        self.assertIn("0 with problems", self.wp("lint", "--all"))

    def test_slice_done_points_at_the_report_once_signals_add_up(self):
        self.wp("slice", "new", "--title", "X", "--criterion", "c", "--check", f"unit: {CHECK}", "--start")
        self.wp("check")
        self.ev("warn", friction.HINT_AT, rule="lead-scope")
        self.assertIn("/wolfpack:feedback", self.wp("slice", "done"))
        self.wp("feedback")
        self.assertEqual(friction.new_signals(self.project), 0)


class SinceTest(FrictionBase):
    def test_since_and_reset_cover_every_section(self):
        self.ev("warn", 2, rule="lead-scope")
        self.wp("feedback", "add", "an old note")
        for task in ("S-001-1", "S-002-1", "S-003-1", "S-004-1"):
            self.run_rec(task, 100_000 if task != "S-004-1" else 900_000)
        with store.ledger_tx(self.project) as ledger:
            ledger["slices"]["S-001"] = {"steps": [{"mode": "fix", "extra": True, "created": "2026-01-01"}]}
        report = friction.render(self.project)
        self.assertIn("an old note", report)
        self.assertIn("S-004-1 builder/code", report)
        self.assertIn("S-001", report)
        self.assertIn("feedback reset", self.wp("feedback", "reset"))
        self.ev("warn", 1, rule="builder-scope")
        self.wp("feedback", "add", "a new note")
        report = friction.render(self.project)
        self.assertNotIn("an old note", report)
        self.assertIn("a new note", report)
        self.assertNotIn("lead-scope", report)
        self.assertIn("builder-scope", report)
        self.assertNotIn("S-004-1", report)
        self.assertNotIn("sent the work back for a fix", report)
        self.assertTrue(any(e["event"] == "feedback_note" and e["text"] == "an old note"
                            for e in store.all_events(self.project)))  # nothing was deleted


class ReportTest(FrictionBase):
    def test_cost_is_grouped_by_the_slice_id(self):
        for task in ("S-027-3", "S-027-review-design", "S-027-rereview"):
            store.append_jsonl(self.project.state / "runs.jsonl", {"role": "verifier", "run": task, "task": task,
                                                                   "model": "claude-sonnet-5-5", "input": 500_000})
        self.assertEqual(dict(friction.cost_by_slice(self.project)), {"S-027": 3.0})

    def test_a_question_to_the_user_is_not_a_permission_prompt(self):
        for tool in ("AskUserQuestion", "Publish"):
            hook.on_notification({"notification_type": "permission_prompt", "cwd": str(self.root),
                                  "message": f"Claude needs your permission to use {tool}"})
        self.assertEqual(friction.collect(self.project)["permission"]["examples"], {"Publish": 1})


class HeldAgentTest(FrictionBase):
    def test_the_report_says_why_an_agent_was_held(self):
        (self.project.wp / "tasks").mkdir(exist_ok=True)
        out = hook.on_subagent_stop({"agent_type": "wolfpack:challenger", "cwd": str(self.root),
                                     "last_assistant_message": "Done.", "stop_hook_active": False})
        self.assertEqual(out["decision"], "block")
        found = friction.collect(self.project)["agent_block"]["examples"]
        self.assertEqual(list(found), ["challenger (no output file with a verdict)"])


class VerdictLineTest(unittest.TestCase):
    def test_bold_verdicts_count(self):
        for line in ("Verdict: GO", "**Verdict:** GO-WITH-CHANGES", "**Verdict: NO-GO**", "_Verdict_: CLEAR"):
            self.assertTrue(wolfpack.VERDICT_LINE.search(line), line)
        self.assertFalse(wolfpack.VERDICT_LINE.search("Verdict: Pending"))


class OwnAskTest(HookBase):
    """A permission prompt that Wolfpack's own ask caused is not counted as Claude Code's."""
    def setUp(self):
        super().setUp()
        self.wp("init")

    def test_wolfpack_s_ask_is_not_claude_code_s(self):
        self.assertEqual(self.decision("mcp__vercel__deploy", project="a"), "ask")
        hook.on_notification({"notification_type": "permission_prompt", "cwd": str(self.root),
                              "message": "Claude needs your permission to use mcp__vercel__deploy"})
        self.assertNotIn("permission", friction.collect(self.project))
        hook.on_notification({"notification_type": "permission_prompt", "cwd": str(self.root),
                              "message": "Claude needs your permission to use Deploy"})  # a display name
        self.assertNotIn("permission", friction.collect(self.project))


class MeasureTest(FrictionBase):
    def test_permission_prompts_are_counted_by_tool(self):
        hook.on_notification({"notification_type": "permission_prompt", "cwd": str(self.root),
                              "message": "Claude needs your permission to use Bash"})
        hook.on_notification({"notification_type": "idle_prompt", "cwd": str(self.root), "message": "waiting"})
        found = friction.collect(self.project)
        self.assertEqual(found["permission"]["examples"], {"Bash": 1})

    def test_cost_by_slice_and_waits_are_in_the_summary(self):
        store.append_jsonl(self.project.state / "runs.jsonl", {"role": "builder", "run": "a", "task": "S-002-1",
                                                               "model": "claude-sonnet-5-5", "input": 500_000})
        store.append_jsonl(self.project.events, {"event": "slice_await", "slice": "S-002",
                                                 "ts": "2026-12-20T10:00:00+00:00"})
        store.append_jsonl(self.project.events, {"event": "slice_resume", "slice": "S-002",
                                                 "ts": "2026-12-20T11:30:00+00:00"})
        report = friction.render(self.project)
        self.assertIn("Agent runs cost about $1.00 (estimate from list prices); most: S-002 $1.00.", report)
        self.assertIn("The work waited for the user 1 times, 1.5 hours in all.", report)


class CostTest(unittest.TestCase):
    def test_cache_reads_are_weighted_by_price(self):
        usd, assumed = runs.cost({"model": "claude-sonnet-5-5", "input": 1_000_000, "cache_read": 10_000_000,
                                  "cache_write": 0, "output": 100_000})
        self.assertAlmostEqual(usd, 2.0 + 1.0 + 1.0)
        self.assertFalse(assumed)
        self.assertTrue(runs.cost({"model": "some-other-model", "input": 1})[1])

    def test_current_models_have_their_own_price(self):
        for model, usd in (("claude-fable-5-2", 48.2), ("claude-opus-5-6", 24.2), ("claude-sonnet-5-6", 12.1),
                           ("claude-haiku-5-5", 0.61)):
            got, assumed = runs.cost({"model": model, "input": 1_000_000, "output": 1_000_000,
                                      "cache_read": 1_000_000})
            self.assertAlmostEqual(got, usd, msg=model)
            self.assertFalse(assumed, model)

    def test_an_unknown_version_costs_as_its_family(self):
        for model, usd in (("claude-opus-9", 4.0), ("anthropic.claude-haiku-9", 0.10), ("claude-fable-9", 8.0),
                           ("another-model", 2.0), (None, 2.0)):
            got, assumed = runs.cost({"model": model, "input": 1_000_000})
            self.assertAlmostEqual(got, usd, msg=str(model))
            self.assertTrue(assumed, str(model))


class HeavyRunSourceTest(FrictionBase):
    def test_a_heavy_run_says_where_its_cost_came_from(self):
        for task in ("S-001-1", "S-002-1", "S-003-1"):
            self.run_rec(task, 100_000, mode="design")
        store.append_jsonl(self.project.state / "runs.jsonl", {
            "role": "builder", "run": "S-004-1", "agent": "S-004-1", "task": "S-004-1", "mode": "design",
            "input": 900_000, "calls": 212, "peak_context": 180_000, "image_reads": 14,
            "tools": {"Read": 90, "Bash": 70, "Edit": 20, "Write": 2}})
        with store.ledger_tx(self.project) as ledger:
            ledger["slices"]["S-004"] = {"steps": [{"mode": "fix", "for": ["visual"]},
                                                   {"mode": "fix", "for": ["visual", "unit"]}]}
        self.assertEqual(friction.heavy_runs(self.project), [
            "S-004-1 builder/design: $1.80 (median $0.20); 212 calls, context up to 180k, "
            "tools Read 90 Bash 70 Edit 20, 14 images read, fixes in S-004 for visual ×2, unit"])

    def test_the_transcript_gives_tool_counts_and_image_reads(self):
        path = self.root / "t.jsonl"
        lines = [{"type": "assistant", "message": {"id": f"m{i}", "usage": {"input_tokens": 10}, "content": [
            {"type": "tool_use", "name": "Read", "input": {"file_path": f"/x/shot{i}.png"}}]}} for i in range(3)]
        lines.append({"type": "assistant", "message": {"id": "m9", "content": [
            {"type": "tool_use", "name": "Bash", "input": {"command": "ls"}}]}})
        path.write_text("\n".join(json.dumps(l) for l in lines))
        totals = runs.parse(path)
        self.assertEqual((totals["tools"], totals["image_reads"]), ({"Read": 3, "Bash": 1}, 3))

    def test_a_long_note_is_kept_and_a_longer_one_is_cut_with_a_warning(self):
        self.assertNotIn("characters", self.wp("feedback", "add", "a" * 900))
        out = self.wp("feedback", "add", "b" * 1200)
        self.assertIn("only the first 1000 are kept", out)
        notes = friction.texts(self.project, "feedback_note")
        self.assertEqual([len(n) for n in notes], [900, 1000])


class SkillTest(unittest.TestCase):
    def test_each_look_at_path_exists_in_the_plugin(self):
        import re
        for kind, (_, where) in friction.SIGNALS.items():
            for path in re.findall(r"[\w./<>-]+\.(?:md|py|json)", where):
                path = path.replace("<agent>", "builder")
                if not path.startswith(".wolfpack/"):
                    folder = "skills/wolfpack/playbooks/" if "/" not in path else ""
                    self.assertTrue((paths.PLUGIN_ROOT / (folder + path)).exists(), f"{kind}: {path}")

    def test_the_skill_forks_and_reads_only_the_report(self):
        text = (paths.PLUGIN_ROOT / "skills" / "feedback" / "SKILL.md").read_text()
        fields = fm.split(text)[0]
        self.assertEqual((fields["context"], fields["disable-model-invocation"]), ("fork", "true"))
        self.assertIn("feedback --print`", text)
        self.assertIn("feedback propose", text)
        self.assertIn("Do not read the project's code", text)


if __name__ == "__main__":
    unittest.main()
