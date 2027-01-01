"""Templates as schemas, index + detail + archive, and the template check."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_hooks import HookBase, hook  # noqa: E402
from wplib import fm, forms, paths, records, store  # noqa: E402

TEMPLATES = sorted(p.stem for p in paths.TEMPLATES.glob("*.md") if fm.split(p.read_text())[0].get("type"))


class TemplateTest(unittest.TestCase):
    def test_every_template_has_the_common_fields_and_its_own_type(self):
        self.assertTrue({"brief", "profile", "decision", "backlog-item", "slice", "task", "report", "review",
                         "research", "decisions", "backlog"} <= set(TEMPLATES))
        for kind in TEMPLATES:
            fields, _ = forms.load(kind)
            for key in forms.COMMON:
                self.assertIn(key, fields, kind)
            self.assertEqual(fields["type"], kind)
            self.assertTrue(str(fields["max_lines"]).isdigit(), kind)
            for value in fields.values():
                self.assertNotIsInstance(value, dict, f"{kind}: no nested frontmatter")

    def test_a_fresh_file_fits_its_template(self):
        for kind in TEMPLATES:
            text = forms.instantiate(kind, {"id": "X-001", "slice": "S-001", "topic": "t", "subject": "S-001",
                                            "lens": "code", "year": "2026"}, log="2026-12-17 script: made.")
            self.assertEqual(forms.check(text), [], kind)

    def test_task_and_report_follow_the_spec(self):
        self.assertEqual([h for h, _ in forms.sections(forms.load("task")[1])],
                         ["Objective", "Acceptance criteria", "Decisions", "Read", "Write only", "Done when", "How", "Log"])
        self.assertEqual(forms.load("task")[0]["max_lines"], "150")
        self.assertEqual(forms.load("report")[0]["max_lines"], "80")
        self.assertEqual(forms.choices(forms.load("report")[0]["status"]), ["done", "partial", "blocked", "needs-user"])


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.text = forms.instantiate("report", {"id": "S-001-1"}, log="2026-12-17 builder: done.")

    def test_wrong_value_missing_section_and_bad_log(self):
        text = self.text.replace("status: done", "status: finished").replace("## Questions\n", "## Asked\n")
        text = text.replace("- 2026-12-17 builder: done.", "- yesterday: done")
        problems = forms.check(text)
        self.assertTrue(any("`status: finished` is not one of done, partial, blocked, needs-user" in p for p in problems))
        self.assertTrue(any("`## Questions` is missing" in p for p in problems))
        self.assertTrue(any("log entry" in p for p in problems))

    def test_table_rows_need_the_header_width(self):
        text = self.text.replace("|---|---|---|\n", "|---|---|---|\n| AC-1 | yes |\n", 1)
        self.assertTrue(any("row 3 has 2 cells, the header 3" in p for p in forms.check(text)))
        ok = self.text.replace("|---|---|---|\n", "|---|---|---|\n| AC-1 | yes | a \\| b |\n", 1)
        self.assertEqual(forms.check(ok), [])

    def test_line_limit_path_and_log_last(self):
        long = self.text + "\n".join("x" for _ in range(80))
        self.assertTrue(any("the limit is 80" in p for p in forms.check(long)))
        self.assertTrue(any("must be the last section" in p for p in forms.check(long + "\n## Extra\n")))
        self.assertTrue(any("but the file is" in p for p in forms.check(self.text, ".wolfpack/reports/other.md")))

    def test_optional_sections_may_be_left_out(self):
        text = forms.instantiate("review", {"subject": "S-001", "lens": "code"})
        for title in ("Rows", "Outside the change", "Not verifiable here"):
            text = text.replace(f"## {title}\n", "")
        self.assertEqual(forms.check(text), [])


class BacklogTest(HookBase):
    def setUp(self):
        super().setUp()
        self.wp("init")

    def test_add_top_show_close(self):
        self.wp("backlog", "add", "--priority", "P2", "--title", "Dark mode")
        out = self.wp("backlog", "add", "--priority", "P1", "--title", "Percent codes | wrong",
                      "--detail", "WELCOME10 gives 190 for 200.")
        self.assertIn("added B-002 (P1) → .wolfpack/backlog/B-002.md", out)
        self.assertEqual(self.wp("backlog", "top", "1").strip(), "B-002 P1 Percent codes | wrong (backlog/B-002.md)")
        self.assertIn("WELCOME10", self.wp("backlog", "show", "B-002"))
        index = self.project.file("backlog.md")
        self.assertIn("| B-002 | P1 | Percent codes \\| wrong | backlog/B-002.md |", index.read_text())
        self.assertEqual(forms.check(index.read_text(), ".wolfpack/backlog.md"), [])
        self.wp("backlog", "close", "B-002", "--status", "done", "--note", "fixed in S-003")
        self.assertNotIn("B-002", index.read_text())
        archive = self.project.wp / "archive" / f"backlog-{store.now()[:4]}.md"
        self.assertIn("| B-002 | P1 | Percent codes \\| wrong | done |", archive.read_text())
        self.assertIn("status: done", (self.project.wp / "archive" / "backlog" / "B-002.md").read_text())
        self.assertIn("WELCOME10", self.wp("backlog", "show", "B-002"))  # archived detail still readable
        self.assertIn("added B-003", self.wp("backlog", "add", "--priority", "P0", "--title", "x"))

    def test_a_long_index_warns_and_never_refuses(self):
        for i in range(48):
            out = self.wp("backlog", "add", "--priority", "P2", "--title", f"item {i}")
        self.assertIn("review the P2 items", out)

    def test_lint_reports_the_touched_file_only(self):
        brief = self.project.file("brief.md")
        brief.write_text(brief.read_text().replace("status: draft", "status: ready"))
        out = self.wp_fail("lint", str(brief))
        self.assertIn("`status: ready` is not one of draft, sealed", out)
        self.assertIn("1 file(s) checked, 1 with problems", out)
        brief.write_text(brief.read_text().replace("status: ready", "status: draft"))
        self.assertIn("0 with problems", self.wp("lint", "--all"))

    def test_post_tool_names_template_problems_of_the_written_file(self):
        brief = self.project.file("brief.md")
        brief.write_text(brief.read_text().replace("## Users\n", "## People\n"))
        out = hook.on_post_tool({"tool_name": "Edit", "tool_input": {"file_path": str(brief)}, "cwd": str(self.root)})
        self.assertIn("`## Users` is missing", out["hookSpecificOutput"]["additionalContext"])
        (self.project.wp / "notes.md").write_text("# free notes\n")  # no template: no note
        self.assertIsNone(hook.on_post_tool({"tool_name": "Write", "cwd": str(self.root),
                                             "tool_input": {"file_path": str(self.project.wp / "notes.md")}}))

    def wp_fail(self, *args):
        import contextlib
        import io
        import wolfpack
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = wolfpack.main(["--project", str(self.root), *map(str, args)])
        self.assertEqual(code, 1, out.getvalue())
        return out.getvalue()


class CiTest(HookBase):
    """A pull-request workflow that runs a copy of the CLI, without Claude Code."""

    def test_init_ci_writes_the_workflow_and_a_runnable_copy(self):
        import subprocess
        out = self.wp("init", "--ci")
        self.assertIn("wrote .github/workflows/wolfpack.yml", out)
        workflow = (self.root / ".github" / "workflows" / "wolfpack.yml").read_text()
        self.assertIn("actions/checkout@v7", workflow)
        self.assertIn("pin it to GitHub Actions", workflow)
        self.assertIn("a skipped required job counts as passed", workflow)
        self.assertIn("CODEOWNERS", out)
        self.assertIn("python3 .wolfpack/ci/scripts/wolfpack.py --project . ci", workflow)
        prof = self.project.file("profile.md")
        prof.write_text(prof.read_text().replace("- test: Pending", f"- test: {sys.executable} -c pass"))
        ci = [sys.executable, str(self.project.wp / "ci" / "scripts" / "wolfpack.py"), "--project", str(self.root), "ci"]
        env = {k: v for k, v in __import__("os").environ.items() if not k.startswith("CLAUDE_")}
        run = subprocess.run(ci, capture_output=True, text=True, env=env)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn("wolfpack ci: passed", run.stdout)
        prof.write_text(prof.read_text().replace("-c pass", "-c 'raise SystemExit(3)'").replace(
            "| security | none |", "| security | ful |"))
        self.wp("slice", "new", "--title", "Open", "--criterion", "c", "--start")
        run = subprocess.run(ci, capture_output=True, text=True, env=env)
        self.assertEqual(run.returncode, 1)
        self.assertIn("::error::tests failed", run.stdout)
        self.assertIn("::error::profile: security: depth `ful`", run.stdout)
        self.assertIn("::warning::slice S-001 is still open", run.stdout)
        self.assertIn("kept .github/workflows/wolfpack.yml", self.wp("init", "--ci"))
        self.assertIn("0 with problems", self.wp("lint", "--all"))  # the copied templates are not project files


if __name__ == "__main__":
    unittest.main()
