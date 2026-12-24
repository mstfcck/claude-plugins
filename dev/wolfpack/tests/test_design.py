"""The design step: Claude Design or local files, by the builder or by the lead."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_hooks import HookBase, hook, needs_git  # noqa: E402
from test_next import CHECK, NextBase  # noqa: E402
from wplib import forms  # noqa: E402


@needs_git
class DesignStepTest(NextBase):
    def test_wp_next_offers_the_host_design_tool(self):
        prof = self.project.file("profile.md")
        prof.write_text(prof.read_text().replace("| design | none |", "| design | light |"))
        self.wp("slice", "new", "--title", "X", "--criterion", "c", "--touches", "ui", "--check", f"unit: {CHECK}",
                "--start")
        out = self.wp("next")
        self.assertIn("builder/design", out)
        self.assertIn("The builder draws with Claude Design when its tools include it", out)
        self.assertIn("design-tool.md", out)
        task = (self.project.wp / "tasks" / "S-001-1.md").read_text()
        self.assertIn("## 1. Plan before drawing", task)
        self.assertIn("## 5. Look at it", task)


class LeadDesignTest(HookBase):
    def setUp(self):
        super().setUp()
        self.wp("init")

    def write(self, rel):
        out = hook.on_pre_tool({"tool_name": "Write", "cwd": str(self.root), "session_id": "s1",
                                "tool_input": {"file_path": str(self.root / rel), "content": "x"}})
        return ((out or {}).get("hookSpecificOutput") or {}).get("additionalContext") or ""

    def test_the_lead_may_write_the_design_output(self):
        self.assertEqual(self.write("prototypes/S-001/spec.md"), "")
        self.assertIn("You lead", self.write("src/app.py"))

    def test_a_design_spec_by_the_lead_fits_the_template(self):
        text = forms.instantiate("design-spec", {"slice": "S-001"}, fields={"owner": "lead"},
                                 log="2026-12-21 lead: spec from the Claude Design file.")
        self.assertEqual(forms.check(text, "prototypes/S-001/spec.md", kind="design-spec"), [])

    def test_a_report_by_the_lead_fits_the_template(self):
        text = forms.instantiate("report", {"id": "S-001-1"}, fields={"status": "done", "owner": "lead"},
                                 log="2026-12-21 lead: designed with Claude Design.")
        self.assertEqual(forms.check(text, ".wolfpack/reports/S-001-1.md"), [])


@needs_git
class CanvasLinkTest(NextBase):
    """After a design step drawn in Claude Design, `wp next` names the canvas to show the user."""
    def test_the_pick_prompt_names_the_canvas(self):
        prof = self.project.file("profile.md")
        prof.write_text(prof.read_text().replace("| design | none |", "| design | light |"))
        self.wp("slice", "new", "--title", "X", "--criterion", "c", "--touches", "ui", "--check", f"unit: {CHECK}",
                "--start")
        self.wp("next")
        folder = self.root / "prototypes" / "S-001"
        folder.mkdir(parents=True)
        (folder / "index.md").write_text("Canvas: https://claude.ai/artifact/V1EMgKryVVCe4HbEPG1BPd\n")
        self.report("S-001-1")
        out = self.wp("next")
        self.assertIn("the Claude Design canvas https://claude.ai/artifact/V1EMgKryVVCe4HbEPG1BPd", out)
        out = self.wp("next")  # the code step waits for the pick
        self.assertIn("Record the pick", out)
        self.assertNotIn("builder/code", out)
        self.wp("decide", "--design", "--slice", "S-001", "--class", "directional", "--title", "Concept A",
                "--decision", "A", "--why", "the user picked it")
        self.assertIn("builder/code", self.wp("next"))


class ArtifactToolsTest(HookBase):
    """From the Claude Desktop run (the claude-artifacts MCP tools)."""
    def setUp(self):
        super().setUp()
        self.wp("init")

    def test_a_design_type_s_instructions_are_not_cut(self):
        big = "x\n" * 5000
        for tool, cut in (("mcp__claude-artifacts__create_from_type", False), ("mcp__other__fetch", True)):
            out = hook.on_post_tool({"tool_name": tool, "tool_input": {"slug": "a"}, "tool_response": big,
                                     "cwd": str(self.root)})
            self.assertEqual(bool((out or {}).get("hookSpecificOutput", {}).get("updatedMCPToolOutput")
                                  or (out or {}).get("hookSpecificOutput", {}).get("updatedToolOutput")), cut, tool)

    def test_the_host_s_plan_tool_is_not_a_repeat(self):
        for _ in range(4):
            out = hook.on_pre_tool({"tool_name": "mcp__ccd_turn__update_plan", "tool_input": {"plan": "same"},
                                    "cwd": str(self.root)})
            self.assertIsNone(out)


class AgentToolsTest(unittest.TestCase):
    def test_the_builder_and_the_verifier_can_use_claude_design(self):
        agents = Path(__file__).resolve().parents[3] / "plugins" / "wolfpack" / "agents"
        self.assertIn("Artifact, Skill", (agents / "builder.md").read_text())
        self.assertIn("mcp__claude-artifacts__publish_files", (agents / "builder.md").read_text())
        self.assertIn("mcp__claude-artifacts__read_file", (agents / "verifier.md").read_text().split("\n")[3])
        self.assertIn("Artifact", (agents / "verifier.md").read_text().split("\n")[3])


if __name__ == "__main__":
    unittest.main()
