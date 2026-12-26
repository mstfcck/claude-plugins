"""Steps from tags, `wp next` task packages, reports, the builder scope and the SubagentStop checks."""
import contextlib
import io
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_hooks import HookBase, git, hook, needs_git, wolfpack  # noqa: E402
from wplib import fm, forms, store, tasks  # noqa: E402

CHECK = f"{sys.executable} check.py"


class NextBase(HookBase):
    files = {"app.py": "print('hi')\n",
             "check.py": "import sys\nsys.exit(0 if 'bad' not in open('app.py').read() else 1)\n"}

    def setUp(self):
        super().setUp()
        self.wp("init")

    def run_wp(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = wolfpack.main(["--project", str(self.root), *map(str, args)])
        return code, out.getvalue()

    def report(self, tid, status="done", questions=()):
        text = forms.instantiate("report", {"id": tid}, fields={"status": status}, log="2026-12-17 builder: did it.")
        for q in questions:
            text = text.replace("| # | Question | Options | Recommended |\n|---|---|---|---|\n",
                                f"| # | Question | Options | Recommended |\n|---|---|---|---|\n| 1 | {q} | a, b | a |\n")
        (self.project.wp / "reports" / f"{tid}.md").write_text(text)

    def review(self, sid, lens, verdict):
        text = forms.instantiate("review", {"subject": sid, "lens": lens, "scope": "the change"},
                                 fields={"status": verdict.lower()}, log="2026-12-17 verifier: reviewed.")
        (self.project.wp / "reviews").mkdir(exist_ok=True)
        (self.project.wp / "reviews" / f"{sid}-{lens}.md").write_text(text.replace("Verdict: Pending", f"Verdict: {verdict}"))

    def steps(self, sid="S-001"):
        return [(s["role"], s["mode"], s["status"]) for s in self.ledger()["slices"][sid]["steps"]]

    def full(self, discipline, level="L2"):
        prof = self.project.file("profile.md")
        prof.write_text(prof.read_text().replace(f"| {discipline} | none | |", f"| {discipline} | full | {level} |")
                        .replace(f"| {discipline} | light | |", f"| {discipline} | full | {level} |"))


class PlanTest(unittest.TestCase):
    def test_tags_decide_the_steps(self):
        lens = [{"name": "lens:accessibility", "lens": "accessibility"}]
        self.assertEqual([(s["role"], s["mode"]) for s in tasks.plan(["ui"], lens)],
                         [("builder", "design"), ("builder", "code"), ("verifier", "accessibility")])
        self.assertEqual([s["mode"] for s in tasks.plan(["schema"], [])], ["architecture", "code"])
        self.assertEqual([s["mode"] for s in tasks.plan([], [], first_greenfield=True)], ["architecture", "code"])
        self.assertEqual([s["mode"] for s in tasks.plan(["auth"], [])], ["code"])
        self.assertEqual(tasks.disciplines_for(["ui", "auth", "personal-data"]),
                         ["accessibility", "design", "privacy", "security"])


class SliceTagsTest(NextBase):
    def test_touches_add_disciplines_artifact_and_lens_from_the_profile(self):
        self.full("accessibility", "WCAG 2.2 AA")
        out = self.wp("slice", "new", "--title", "Remove", "--criterion", "a real button", "--touches", "ui",
                      "--check", f"unit: {CHECK}", "--write", "src/**")
        self.assertIn("lens:accessibility", out)
        fields, body, _ = wolfpack.read_slice(self.project, "S-001")
        self.assertEqual(fields["touches"], ["ui"])
        self.assertEqual(fields["disciplines"], ["accessibility", "design"])
        self.assertEqual([c["name"] for c in wolfpack.slice_checks(fields, body)],
                         ["artifact:prototypes/S-001/", f"unit", "lens:accessibility"])
        self.assertIn("## Write scope\n- src/**\n", body)
        self.assertEqual(forms.check((self.project.slices / "S-001.md").read_text(), ".wolfpack/slices/S-001.md"), [])

    def test_unknown_tag_is_refused_and_the_test_command_is_the_default_check(self):
        code, out = self.run_wp("slice", "new", "--title", "X", "--touches", "frontend")
        self.assertEqual(code, 1)
        self.assertIn("known: ui", out)
        self.assertIn("leave --touches out", out)
        self.wp("slice", "new", "--title", "Typo", "--criterion", "reads sensitive", "--check", f"unit: {CHECK}",
                "--start")
        self.assertEqual(self.steps("S-001"), [("builder", "code", "open")])
        prof = self.project.file("profile.md")
        prof.write_text(prof.read_text().replace("- test: Pending", f"- test: {CHECK}"))
        self.assertIn(f"test: {CHECK}", self.wp("slice", "new", "--title", "Y", "--criterion", "c"))

    def test_a_read_only_wolfpack_folder_gives_one_line_not_a_traceback(self):
        import errno
        from unittest import mock
        err = OSError(errno.EROFS, "Read-only file system", str(self.project.wp / "slices" / "S-001.md"))
        with mock.patch.object(store, "atomic_write", side_effect=err):
            code, out = self.run_wp("slice", "new", "--title", "X", "--criterion", "c")
        self.assertEqual(code, 1)
        self.assertEqual(out.strip().splitlines(), [
            f"refused: cannot write .wolfpack/: Read-only file system ({self.project.wp / 'slices' / 'S-001.md'})"])
        self.assertNotIn("Traceback", out)
        with mock.patch("pathlib.Path.mkdir", side_effect=PermissionError(errno.EACCES, "Permission denied",
                                                                          str(self.project.wp / "tasks"))):
            code, out = self.run_wp("init")
        self.assertEqual(code, 1)
        self.assertIn("refused: cannot write .wolfpack/: Permission denied", out)

    def test_artifact_check_needs_the_file_and_a_design_decision(self):
        self.wp("slice", "new", "--title", "UI", "--criterion", "c", "--touches", "ui", "--start")
        code, out = self.run_wp("check", "--only", "artifact:prototypes/S-001/")
        self.assertEqual(code, 1)
        self.assertIn("nothing at prototypes/S-001/", out)
        self.assertIn("no design decision for S-001", out)
        (self.root / "prototypes" / "S-001").mkdir(parents=True)
        (self.root / "prototypes" / "S-001" / "a.html").write_text("<p>a</p>")
        self.wp("decide", "--design", "--slice", "S-001", "--class", "directional", "--title", "Concept A",
                "--decision", "A", "--why", "picked")
        code, out = self.run_wp("check", "--only", "artifact:prototypes/S-001/")
        self.assertEqual(code, 1)
        self.assertIn("no prototypes/S-001/spec.md (the design spec)", out)
        (self.root / "prototypes" / "S-001" / "spec.md").write_text(
            forms.instantiate("design-spec", {"slice": "S-001"}, log="2026-12-19 builder: spec."))
        code, out = self.run_wp("check", "--only", "artifact:prototypes/S-001/")
        self.assertEqual(code, 0, out)
        self.assertIn("CLEAR", out)


@needs_git
class NextTest(NextBase):
    def test_the_whole_loop(self):
        self.full("accessibility", "WCAG 2.2 AA")
        prof = self.project.file("profile.md")
        prof.write_text(prof.read_text().replace("| design | none |", "| design | light |"))
        self.wp("slice", "new", "--title", "Remove", "--objective", "A shopper removes a line.",
                "--criterion", "Remove takes the line out", "--touches", "ui", "--check", f"unit: {CHECK}",
                "--write", "app.py", "--start")
        self.assertEqual(self.steps(), [("builder", "design", "open"), ("builder", "code", "open"),
                                        ("verifier", "accessibility", "open")])
        out = self.wp("next")
        self.assertIn("`wolfpack:builder` agent with model `sonnet`", out)
        task = (self.project.wp / "tasks" / "S-001-1.md").read_text()
        self.assertEqual(forms.check(task, ".wolfpack/tasks/S-001-1.md"), [])
        self.assertIn("<!-- from: playbooks/design.md -->", task)
        self.assertIn("- prototypes/S-001/**", task)
        self.assertIn("- AC-1: Remove takes the line out", task)
        self.assertIn("waiting for its report", self.wp("next"))
        # design done: the user's pick comes first
        (self.root / "prototypes" / "S-001").mkdir(parents=True)
        (self.root / "prototypes" / "S-001" / "a.html").write_text("<p>a</p>")
        (self.root / "prototypes" / "S-001" / "spec.md").write_text(
            forms.instantiate("design-spec", {"slice": "S-001"}, log="2026-12-19 builder: spec."))
        self.report("S-001-1")
        self.assertIn("Record the pick", self.wp("next"))
        self.wp("decide", "--design", "--slice", "S-001", "--class", "directional", "--title", "Concept A",
                "--decision", "Star on the right", "--why", "the user picked it")
        out = self.wp("next")
        self.assertIn("S-001-2 · builder/code", out)
        code_task = (self.project.wp / "tasks" / "S-001-2.md").read_text()
        self.assertIn("- D-001: Concept A: Star on the right", code_task)
        self.assertIn("prototypes/S-001/spec.md: the design to build", code_task)
        self.assertIn(".wolfpack/reports/S-001-1.md: its `## For the next step`", code_task)
        self.assertIn("<!-- from: packs/design/INDEX.md (light) -->", code_task)
        self.assertIn("packs/accessibility/INDEX.md (light)", code_task)  # full: the checklist and a review
        self.assertNotIn("packs/security/INDEX.md (light)", code_task)  # not touched
        self.assertEqual(self.ledger()["builder_task"], {"task": "S-001-2", "write": ["app.py", ".wolfpack/reports/S-001-2.md"]})
        # code done but the check fails: a fix task with the log
        (self.root / "app.py").write_text("bad\n")
        self.report("S-001-2")
        code, out = self.run_wp("next")
        self.assertEqual(code, 0, out)
        self.assertIn("unit: BLOCK", out)
        self.assertIn("builder/fix", out)
        fix = [s for s in self.ledger()["slices"]["S-001"]["steps"] if s["mode"] == "fix"][0]
        fix_task = (self.project.wp / "tasks" / f"{fix['task']}.md").read_text()
        self.assertIn("Make the failing checks pass: unit", fix_task)
        self.assertIn(".wolfpack/state/logs/", fix_task)
        # fixed: the review comes next
        (self.root / "app.py").write_text("ok\n")
        self.report(fix["task"])
        out = self.wp("next")
        self.assertIn("unit: CLEAR", out)
        self.assertIn("`wolfpack:verifier`", out)
        review_task = (self.project.wp / "tasks" / "S-001-3.md").read_text()
        self.assertIn("<!-- from: packs/accessibility/INDEX.md (lens review) -->", review_task)
        self.assertIn("step: review", review_task)
        # a blocking review: one fix and one re-review; the review's receipt is recorded by `next`
        self.review("S-001", "accessibility", "BLOCK")
        out = self.wp("next")
        self.assertIn("lens:accessibility on S-001: BLOCK", out)
        self.assertIn("builder/fix", out)
        modes = [(s["mode"], bool(s.get("rereview"))) for s in self.ledger()["slices"]["S-001"]["steps"]]
        self.assertEqual(modes[-2:], [("fix", False), ("accessibility", True)])
        fix2 = self.ledger()["slices"]["S-001"]["steps"][-2]["task"]
        (self.root / "app.py").write_text("ok, accessible\n")
        self.report(fix2)
        out = self.wp("next")
        rereview = (self.project.wp / "tasks" / f"{self.ledger()['slices']['S-001']['steps'][-1]['task']}.md").read_text()
        self.assertIn("re-check only its BLOCK findings", rereview)
        self.assertIn("--since-review accessibility", rereview)
        # still blocking after the re-review: the user decides
        self.review("S-001", "accessibility", "BLOCK")
        out = self.wp("next")
        self.assertIn("still blocks after a re-review", out)
        self.assertIn("slice await", out)
        self.review("S-001", "accessibility", "CLEAR")
        self.wp("receipt", "--review", str(self.project.wp / "reviews" / "S-001-accessibility.md"))
        out = self.wp("next")
        self.assertIn("every step and check is done", out)
        self.assertIn("new thread", out)
        self.wp("slice", "done")
        for path in (self.project.wp / "tasks").glob("*.md"):
            self.assertEqual(forms.check(path.read_text(), f".wolfpack/tasks/{path.name}"), [], path.name)

    def test_a_question_in_the_report_goes_to_the_user_and_redo_writes_the_task_again(self):
        self.wp("slice", "new", "--title", "Rate", "--criterion", "c", "--check", f"unit: {CHECK}", "--start")
        self.wp("next")
        self.report("S-001-1", "needs-user", questions=["Round up or down?"])
        out = self.wp("next")
        self.assertIn("needs the user", out)
        self.assertIn("Round up or down?", out)
        self.assertIn("status: needs-user", (self.project.wp / "tasks" / "S-001-1.md").read_text())
        self.wp("decide", "--slice", "S-001", "--class", "directional", "--title", "Rounding", "--decision", "Down",
                "--why", "the user said so", "--user-words", "always down")
        out = self.wp("next", "--redo")
        self.assertIn("S-001-1 · builder/code", out)
        self.assertFalse((self.project.wp / "reports" / "S-001-1.md").exists())
        archived = self.project.wp / "archive" / "reports" / "S-001-1-1.md"
        self.assertEqual(forms.check(archived.read_text(), ".wolfpack/archive/reports/S-001-1-1.md"), [])
        self.assertIn("D-001: Rounding: Down", (self.project.wp / "tasks" / "S-001-1.md").read_text())

    def test_no_acceptance_criteria_no_code_task(self):
        self.wp("slice", "new", "--title", "Vague", "--check", f"unit: {CHECK}", "--start")
        code, out = self.run_wp("next")
        self.assertEqual(code, 1)
        self.assertIn("no acceptance criteria", out)

    def test_without_a_slice_it_points_at_the_next_thing(self):
        self.assertIn("adapt playbook", self.wp("next"))
        prof = self.project.file("profile.md")
        prof.write_text(prof.read_text().replace("- test: Pending", f"- test: {CHECK}"))
        self.wp("backlog", "add", "--priority", "P1", "--title", "Export to CSV")
        out = self.wp("next")
        self.assertIn("B-001 P1 Export to CSV", out)
        self.assertIn("--touches", out)
        self.wp("slice", "new", "--title", "Later", "--criterion", "c")
        self.assertIn("wp slice start S-001", self.wp("next"))


class ResearchAndChallengeTest(NextBase):
    use_git = False
    files = {}

    def test_research_task_for_the_scout(self):
        out = self.wp("research", "store-rules", "--question", "Can a TV app sell subscriptions?", "--model", "sonnet")
        self.assertIn("`wolfpack:scout` agent with model `sonnet`", out)
        task = (self.project.wp / "tasks" / "research-store-rules.md").read_text()
        self.assertEqual(forms.check(task, ".wolfpack/tasks/research-store-rules.md"), [])
        self.assertIn(".wolfpack/research/store-rules.md", task)

    def test_discovery_ends_with_the_challenger(self):
        self.assertEqual(self.ledger()["mode"], "discover")
        self.assertIn("fill the brief", self.wp("next"))
        brief = self.project.file("brief.md")
        text = brief.read_text()
        for s in wolfpack.REQUIRED_BRIEF:
            text = text.replace(f"## {s}\nPending", f"## {s}\nFilled {s}")
        brief.write_text(text)
        out = self.wp("next")
        self.assertIn("`wolfpack:challenger`", out)
        task = (self.project.wp / "tasks" / "brief-challenge.md").read_text()
        self.assertEqual(forms.check(task, ".wolfpack/tasks/brief-challenge.md"), [])
        self.assertIn("NO-GO", task)
        review = forms.instantiate("review", {"subject": "brief", "lens": "product", "scope": "the brief"},
                                   fields={"status": "block", "owner": "challenger"}, log="2026-12-17 challenger: x.")
        (self.project.wp / "reviews").mkdir(exist_ok=True)
        path = self.project.wp / "reviews" / "brief-product.md"
        path.write_text(review.replace("Verdict: Pending", "Verdict: NO-GO"))
        code, out = self.run_wp("receipt", "--review", str(path))
        self.assertEqual(code, 1)
        self.assertIn("brief · product: NO-GO", out)
        self.assertIn("NO-GO", self.wp("next"))
        # a changed brief needs a new challenge
        brief.write_text(brief.read_text().replace("Filled Users", "Parents only"))
        self.assertIn("`wolfpack:challenger`", self.wp("next"))


class SubagentStopTest(NextBase):
    def transcript(self, prompt, reads=()):
        lines = [{"type": "user", "message": {"content": prompt}}]
        for path in reads:
            lines.append({"type": "assistant", "message": {"id": f"m{path}", "usage": {"input_tokens": 1},
                          "content": [{"type": "tool_use", "name": "Read", "input": {"file_path": path}}]}})
        path = Path(self.tmp.name) / "agent.jsonl"
        path.write_text("\n".join(json.dumps(l) for l in lines))
        return str(path)

    def stop(self, agent, transcript, message="Done."):
        return hook.on_subagent_stop({"agent_type": agent, "agent_id": "a1", "agent_transcript_path": transcript,
                                      "last_assistant_message": message, "stop_hook_active": False})

    def test_builder_must_read_its_task_and_write_a_fitting_report(self):
        self.wp("slice", "new", "--title", "X", "--criterion", "c", "--check", f"unit: {CHECK}", "--start")
        self.wp("next")
        task = str(self.project.wp / "tasks" / "S-001-1.md")
        out = self.stop("wolfpack:builder", self.transcript("Task: .wolfpack/tasks/S-001-1.md"))
        self.assertIn("read your task file", out["reason"])
        self.assertIn("write your report", out["reason"])
        self.report("S-001-1")
        bad = self.project.wp / "reports" / "S-001-1.md"
        bad.write_text(bad.read_text().replace("status: done", "status: finished"))
        out = self.stop("wolfpack:builder", self.transcript("Task: .wolfpack/tasks/S-001-1.md", [task]))
        self.assertIn("fix your report", out["reason"])
        self.report("S-001-1")
        self.assertIsNone(self.stop("wolfpack:builder", self.transcript("Task: .wolfpack/tasks/S-001-1.md", [task])))
        runs = [json.loads(l) for l in (self.project.state / "runs.jsonl").read_text().splitlines()]
        self.assertEqual((runs[-1]["role"], runs[-1]["mode"], runs[-1]["task"], runs[-1]["agent"]),
                         ("builder", "code", "S-001-1", "a1"))  # the agent ID: `wp next` resumes it

    def test_challenger_needs_a_verdict(self):
        (self.project.wp / "reviews").mkdir(exist_ok=True)
        path = self.project.wp / "reviews" / "brief-product.md"
        path.write_text("# brief\n")
        msg = "Review at .wolfpack/reviews/brief-product.md"
        self.assertEqual(self.stop("wolfpack:challenger", self.transcript("go"), msg)["decision"], "block")
        path.write_text("# brief\nVerdict: GO-WITH-CHANGES\n")
        self.assertIsNone(self.stop("wolfpack:challenger", self.transcript("go"), msg))

    def test_builder_writes_outside_its_scope_get_a_warning_not_a_block(self):
        self.wp("slice", "new", "--title", "X", "--criterion", "c", "--check", f"unit: {CHECK}", "--write", "src/**",
                "--start")
        self.wp("next")
        extra = {"agent_id": "a1", "agent_type": "wolfpack:builder"}
        out = self.pre("Write", file_path=str(self.root / "docs" / "x.md"), content="x", _extra=extra)
        self.assertNotIn("permissionDecision", out["hookSpecificOutput"])
        self.assertIn("outside the task's `Write only` scope", out["hookSpecificOutput"]["additionalContext"])
        self.assertIsNone(self.pre("Write", file_path=str(self.root / "src" / "a.py"), content="x", _extra=extra))
        self.assertIsNone(self.pre("Write", file_path=str(self.project.wp / "reports" / "S-001-1.md"), content="x",
                                   _extra=extra))
        lead = self.pre("Write", file_path=str(self.root / "docs" / "x.md"), content="x")  # the main thread
        self.assertNotIn("permissionDecision", lead["hookSpecificOutput"])
        self.assertIn("You lead", lead["hookSpecificOutput"]["additionalContext"])
        self.assertIsNone(self.pre("Write", file_path=str(self.project.wp / "brief.md"), content="x"))

    def test_the_lead_warning_is_a_convention_a_project_can_turn_off(self):
        (self.project.wp / "policy.json").write_text('{"disable": ["lead-scope"]}')
        self.assertIsNone(self.pre("Write", file_path=str(self.root / "docs" / "x.md"), content="x"))


if __name__ == "__main__":
    unittest.main()
