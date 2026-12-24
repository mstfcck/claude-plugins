import json
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

DEV = Path(__file__).resolve().parent.parent
REPO = DEV.parent.parent
sys.path.insert(0, str(DEV / "bench"))

import token_bill as tb  # noqa: E402


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text).lstrip("\n"), encoding="utf-8")


class FrontmatterTest(unittest.TestCase):
    def test_scalars_lists_and_blocks(self):
        fields, body = tb.parse_frontmatter(textwrap.dedent("""\
            ---
            name: router
            description: "Routes: product work"
            disable-model-invocation: true
            tools: [Read, Grep]
            skills:
              - a
              - b
            when_to_use: >
              first line
              second line
            ---
            Body here
            """))
        self.assertEqual(fields["name"], "router")
        self.assertEqual(fields["description"], "Routes: product work")
        self.assertIs(fields["disable-model-invocation"], True)
        self.assertEqual(fields["tools"], ["Read", "Grep"])
        self.assertEqual(fields["skills"], ["a", "b"])
        self.assertEqual(fields["when_to_use"], "first line second line")
        self.assertEqual(body.strip(), "Body here")

    def test_no_frontmatter(self):
        self.assertEqual(tb.parse_frontmatter("plain"), ({}, "plain"))


class BillTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.plugin = Path(self.tmp.name) / "p"
        write(self.plugin / ".claude-plugin" / "plugin.json", '{"name": "p"}')
        self.fixtures = Path(self.tmp.name) / "fixtures"
        self.fixtures.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def bill(self):
        return tb.build_bill(self.plugin, self.fixtures)

    def test_hidden_skills_cost_nothing(self):
        write(self.plugin / "skills" / "router" / "SKILL.md", """
            ---
            name: router
            description: Product work router
            ---
            body
            """)
        write(self.plugin / "skills" / "status" / "SKILL.md", """
            ---
            name: status
            description: A long description that must not be paid for
            disable-model-invocation: true
            ---
            body
            """)
        passive = self.bill()["passive"]
        by_name = {e["name"]: e for e in passive["entries"]}
        self.assertTrue(by_name["router"]["listed"])
        self.assertEqual(by_name["status"]["chars"], 0)
        self.assertEqual(passive["chars"], by_name["router"]["chars"])

    def test_listing_is_truncated_like_claude_code(self):
        write(self.plugin / "skills" / "big" / "SKILL.md", f"""
            ---
            name: big
            description: {'x' * 3000}
            ---
            """)
        entry = self.bill()["passive"]["entries"][0]
        self.assertEqual(entry["chars"], len("big") + tb.LISTING_DESC_CAP + tb.LISTING_OVERHEAD)

    def test_preloads_are_counted(self):
        write(self.plugin / "skills" / "charter" / "SKILL.md", "---\nname: charter\ndescription: c\n---\n" + "y" * 400)
        write(self.plugin / "agents" / "dev.md", """
            ---
            name: dev
            description: developer
            skills:
              - charter
            ---
            """)
        pre = self.bill()["bodies"]["preloads"]
        self.assertIn("dev", pre)
        self.assertGreater(pre["dev"]["chars"], 400)

    def test_budget_breaches(self):
        for i in range(2):
            write(self.plugin / "skills" / f"s{i}" / "SKILL.md", f"---\nname: s{i}\ndescription: d\n---\n")
        write(self.plugin / "skills" / "s0" / "playbooks" / "long.md", "line\n" * 130)
        breaches = tb.check_budgets(self.bill(), {"max_listed_skills": 1, "playbook_lines": 120})
        self.assertEqual(len(breaches), 2)
        self.assertTrue(any("model-invocable skills" in b for b in breaches))
        self.assertTrue(any("playbook 'long'" in b for b in breaches))

    def test_agent_bodies_are_measured_against_their_budget(self):
        write(self.plugin / "agents" / "small.md", "---\nname: small\ndescription: d\n---\n" + "a" * 100)
        write(self.plugin / "agents" / "big.md", "---\nname: big\ndescription: d\n---\n" + "b" * 300)
        bill = self.bill()
        self.assertEqual(bill["bodies"]["agents"], {"big": 300, "small": 100})
        breaches = tb.check_budgets(bill, {"agent_body_chars": {"default": 200, "small": 50}})
        self.assertEqual(sorted(breaches), ["agent 'big' body chars: 300 > 200", "agent 'small' body chars: 100 > 50"])

    def test_hooks_counted_per_event(self):
        write(self.plugin / "hooks" / "hooks.json", json.dumps({"hooks": {
            "PreToolUse": [{"matcher": "Write", "hooks": [{"type": "command", "command": "a"}]},
                           {"matcher": "Bash", "hooks": [{"type": "command", "command": "b"}]}],
            "Stop": [{"hooks": [{"type": "command", "command": "c"}]}]}}))
        hooks = self.bill()["hooks"]
        self.assertEqual(hooks, {"events": {"PreToolUse": 2, "Stop": 1}, "handlers": 3})

    def test_digest_pending_until_hook_exists(self):
        self.assertTrue(self.bill()["digest"]["status"].startswith("pending"))

    def test_digest_measured_per_fixture_state(self):
        write(self.plugin / "scripts" / "wolfpack_hook.py", "import sys\nprint('x' * 10)\n")
        (self.fixtures / "empty").mkdir()
        (self.fixtures / "empty" / ".gitkeep").write_text("")
        write(self.fixtures / "repo" / "main.py", "print(1)\n")
        write(self.fixtures / "inited" / ".wolfpack" / "brief.md", "x\n")
        cases = self.bill()["digest"]["cases"]
        self.assertEqual(cases["empty"]["state"], "empty")
        self.assertEqual(cases["repo"]["state"], "uninitialized")
        self.assertEqual(cases["inited"]["state"], "initialized")
        self.assertEqual(cases["repo"]["chars"], 11)
        breaches = tb.check_budgets(self.bill(), {"digest_chars": 1200, "digest_chars_empty": 240,
                                                  "digest_chars_uninitialized": 0})
        self.assertEqual(breaches, ["digest 'repo' chars: 11 > 0"])


class RealPluginTest(unittest.TestCase):
    def test_repository_plugin_is_within_budget(self):
        rc = tb.main([str(REPO / "plugins" / "wolfpack"), "--budgets", str(DEV / "bench" / "budgets.json"),
                      "--fixtures", str(DEV / "fixtures")])
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
