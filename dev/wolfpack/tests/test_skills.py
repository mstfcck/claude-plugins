"""Structure checks for the router, playbooks and shortcuts: what the model reads must point at real things."""
import re
import sys
import unittest
from pathlib import Path

DEV = Path(__file__).resolve().parent.parent
REPO = DEV.parent.parent
PLUGIN = REPO / "plugins" / "wolfpack"
SKILLS = PLUGIN / "skills"
PLAYBOOKS = SKILLS / "wolfpack" / "playbooks"
sys.path.insert(0, str(DEV / "bench"))
sys.path.insert(0, str(PLUGIN / "scripts"))

import token_bill  # noqa: E402
import wolfpack  # noqa: E402

EXPECTED = {"discover", "adapt", "design", "architect", "tests", "build", "fix", "verify", "ship", "learn", "sessions", "design-tool"}
LEAD = {"discover", "adapt", "verify", "ship", "learn", "sessions", "design-tool"}  # the lead reads these; the rest reach the builder in tasks


def subcommands():
    ap = wolfpack.parser()
    action = next(a for a in ap._actions if a.__class__.__name__ == "_SubParsersAction")
    return set(action.choices)


def option_strings(ap=None):
    """Every --flag the CLI accepts, in any subcommand."""
    ap = ap or wolfpack.parser()
    out = set()
    for action in ap._actions:
        out.update(o for o in action.option_strings if o.startswith("--"))
        choices = getattr(action, "choices", None)
        for child in (choices.values() if isinstance(choices, dict) else []):
            if hasattr(child, "_actions"):
                out |= option_strings(child)
    return out


def body(path):
    return token_bill.parse_frontmatter(path.read_text(encoding="utf-8"))


class RouterTest(unittest.TestCase):
    def setUp(self):
        self.text = (SKILLS / "wolfpack" / "SKILL.md").read_text(encoding="utf-8")
        self.fields, _ = body(SKILLS / "wolfpack" / "SKILL.md")

    def test_every_playbook_exists_and_is_routed(self):
        found = {p.stem for p in PLAYBOOKS.glob("*.md")}
        self.assertEqual(found, EXPECTED)
        routed = set(re.findall(r"\| `([\w-]+)\.md` \|", self.text))
        self.assertEqual(routed, LEAD)
        import wplib.tasks as tasks
        self.assertEqual({p[:-3] for p in tasks.PLAYBOOKS.values()}, EXPECTED - LEAD)

    def test_state_cli_is_preapproved_with_the_same_path_the_body_uses(self):
        self.assertIn('Bash(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wolfpack.py" *)', self.fields.get("allowed-tools", ""))
        self.assertIn('python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wolfpack.py"', self.text)

    def test_description_says_when_not_to_fire(self):
        self.assertIn("should not be used", self.fields["description"])


class PlaybookTest(unittest.TestCase):
    def test_playbooks_use_no_substitution_variables(self):
        # Playbooks are read with the Read tool, which does not substitute ${...}.
        for path in PLAYBOOKS.glob("*.md"):
            self.assertNotRegex(path.read_text(encoding="utf-8"), r"\$\{CLAUDE_", path.name)

    def test_wp_commands_exist(self):
        known = subcommands()
        flags = option_strings()
        packs = SKILLS / "wolfpack" / "packs"
        for path in [*PLAYBOOKS.glob("*.md"), *SKILLS.glob("*/SKILL.md"), *packs.glob("*/INDEX.md"), *packs.glob("*/ref/*.md")]:
            text = path.read_text(encoding="utf-8")
            for span in re.findall(r"`wp [^`]+`", text):
                for flag in re.findall(r"(--[a-z][a-z-]*)", span):
                    self.assertIn(flag, flags, f"{path.name}: {span}")
            for sub in re.findall(r"`wp (?:--data-dir \"[^\"]+\" )?([a-z]+)", text):
                self.assertIn(sub, known, f"{path.name}: wp {sub}")
            for sub in re.findall(r"wolfpack\.py\"? (?:--data-dir \"[^\"]+\" )?([a-z]+)", text):
                self.assertIn(sub, known, f"{path.name}: wolfpack.py {sub}")


class ShortcutTest(unittest.TestCase):
    def test_shortcuts_cost_nothing_until_typed(self):
        for name in ("status", "learn", "next", "idea", "setup"):
            fields, _ = body(SKILLS / name / "SKILL.md")
            self.assertIs(fields.get("disable-model-invocation"), True, name)
            self.assertIn("wolfpack.py", fields.get("allowed-tools", ""), name)

    def test_injected_commands_cannot_fail_outside_a_project(self):
        for name in ("status", "learn", "next", "idea", "setup"):
            text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
            for cmd in re.findall(r"!`([^`]+)`", text):
                self.assertTrue("--soft" in cmd or "--scope user" in cmd or "--scope project" in cmd, cmd)


if __name__ == "__main__":
    unittest.main()
