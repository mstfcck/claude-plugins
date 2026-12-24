"""The four agents: cheap to list, scoped to their output, pointing at real things."""
import json
import sys
import unittest
from pathlib import Path

DEV = Path(__file__).resolve().parent.parent
REPO = DEV.parent.parent
PLUGIN = REPO / "plugins" / "wolfpack"
AGENTS = PLUGIN / "agents"
PACKS = PLUGIN / "skills" / "wolfpack" / "packs"
sys.path.insert(0, str(DEV / "bench"))
sys.path.insert(0, str(PLUGIN / "scripts"))

import token_bill  # noqa: E402
import wolfpack_hook  # noqa: E402

FIELDS = {"name", "description", "tools", "model", "effort", "maxTurns", "color"}
NAMES = ("builder", "challenger", "scout", "verifier")
IGNORED_FOR_PLUGINS = {"hooks", "mcpServers", "permissionMode", "initialPrompt"}


def agent(name):
    return token_bill.read_md(AGENTS / f"{name}.md")


def tools(fields):
    return {t.strip() for t in str(fields["tools"]).split(",")}


class AgentTest(unittest.TestCase):
    def test_the_four_roles(self):
        self.assertEqual({p.stem for p in AGENTS.glob("*.md")}, set(NAMES))

    def test_frontmatter(self):
        for name in NAMES:
            fields, body = agent(name)
            self.assertEqual(fields["name"], name)
            self.assertLessEqual(set(fields), FIELDS, name)
            self.assertFalse(set(fields) & IGNORED_FOR_PLUGINS, name)
            self.assertLessEqual(len(fields["description"]), 300, name)
            self.assertTrue(fields["description"].startswith("Wolfpack projects only"), name)
            self.assertNotIn("skills", fields, "a preloaded skill is paid on every start")
            self.assertIn("task", body.lower(), f"{name} takes its work as a task file")

    def test_tools_cannot_spawn_agents_and_only_the_builder_edits(self):
        for name in NAMES:
            t = tools(agent(name)[0])
            self.assertFalse(t & {"Agent", "Task"}, name)
            self.assertIn("Write", t, name)
            if name != "builder":
                self.assertFalse(t & {"Edit", "MultiEdit", "NotebookEdit"}, name)
        self.assertIn("Edit", tools(agent("builder")[0]))
        self.assertFalse(tools(agent("verifier")[0]) & {"WebFetch", "WebSearch"},
                         "the verifier judges the code, not the web; it stays untainted")

    def test_output_folders_match_the_hooks_and_the_policy(self):
        policy = json.loads((PLUGIN / "policy" / "default-policy.json").read_text())
        scope = next(r for r in policy["rules"] if r["id"] == "single-writer")["agents"]
        self.assertEqual(set(wolfpack_hook.OUTPUT_DIRS), {f"wolfpack:{n}" for n in NAMES})
        for full, folder in scope.items():  # the builder writes code, so the policy does not pin it to one folder
            self.assertEqual(wolfpack_hook.OUTPUT_DIRS[full], folder)
        self.assertNotIn("wolfpack:builder", scope)
        for full, folder in wolfpack_hook.OUTPUT_DIRS.items():
            _, body = agent(full.split(":")[1])
            self.assertIn(folder, body)
        matcher = json.loads((PLUGIN / "hooks" / "hooks.json").read_text())["hooks"]["SubagentStop"][0]["matcher"]
        for full in wolfpack_hook.OUTPUT_DIRS:
            self.assertRegex(full, matcher)

    def test_the_verifier_caps_minor_findings(self):
        # A review without a cap went through more than fifty rounds (claude.dev, 2026-12-16).
        self.assertIn("at most five P1 findings", agent("verifier")[1])

    def test_outputs_follow_the_templates(self):
        for name, template in (("builder", "report"), ("scout", "research"), ("verifier", "review"),
                               ("challenger", "review")):
            self.assertIn(f"${{CLAUDE_PLUGIN_ROOT}}/templates/{template}.md", agent(name)[1], name)

    def test_verifier_reads_the_lens_from_the_packs(self):
        fields, body = agent("verifier")
        self.assertIn("${CLAUDE_PLUGIN_ROOT}/skills/wolfpack/packs/<lens>/INDEX.md", body)
        self.assertIn("Verdict: CLEAR | BLOCK | INCONCLUSIVE", body)
        for index in PACKS.glob("*/INDEX.md"):
            self.assertIn(f"## The lens review (`lens:{index.parent.name}`)", index.read_text())

    def test_the_verifier_reads_the_change_through_the_cli(self):
        # The system git can fail in sandboxes (xcrun); `wp diff` uses the real binary and the slice base.
        body = agent("verifier")[1]
        self.assertIn('python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wolfpack.py" diff <slice>', body)
        self.assertIn("wp diff", (PLUGIN / "skills" / "wolfpack" / "playbooks" / "verify.md").read_text())

if __name__ == "__main__":
    unittest.main()
