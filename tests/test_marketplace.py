"""Checks that apply to every plugin in the marketplace. Python 3.11+, stdlib only."""
import json
import re
import subprocess
import sys
import tempfile
import unicodedata
import unittest
import zipfile
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "dev"))
import plugins as tool  # noqa: E402
import style  # noqa: E402

MARKET = json.loads((REPO / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
PLUGINS = sorted(p for p in (REPO / "plugins").iterdir() if p.is_dir())


def manifest(plugin):
    return json.loads((plugin / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))


class MarketplaceTest(unittest.TestCase):
    def test_every_plugin_is_listed_once(self):
        self.assertEqual(sorted(e["name"] for e in MARKET["plugins"]), [p.name for p in PLUGINS])
        for entry in MARKET["plugins"]:
            with self.subTest(plugin=entry["name"]):
                self.assertEqual(entry["source"], f"./plugins/{entry['name']}")

    def test_the_frontmatter_is_valid_yaml(self):
        """Each `key: value` line of a skill, agent or command: a plain value must not look like more YAML."""
        for plugin in PLUGINS:
            for path in [*plugin.glob("skills/*/SKILL.md"), *plugin.glob("agents/*.md"), *plugin.glob("commands/*.md")]:
                head = path.read_text(encoding="utf-8").split("\n---", 1)[0].splitlines()[1:]
                for line in head:
                    m = re.match(r"[\w-]+: +(.+)$", line)
                    if not m:
                        continue
                    value = m.group(1).strip()
                    with self.subTest(file=str(path.relative_to(REPO)), line=line[:60]):
                        if value[0] == '"':
                            self.assertRegex(value, r'^"(?:[^"\\]|\\.)*"$')
                        elif value[0] == "'":
                            self.assertRegex(value, r"^'(?:[^']|'')*'$")
                        elif value[0] not in "[{|>":
                            self.assertNotRegex(value, r"^[&*!%@`#,?-]\s?|: |:$| #")

    def test_the_list_agrees_with_the_manifests(self):
        for entry in MARKET["plugins"]:
            with self.subTest(plugin=entry["name"]):
                data = manifest(REPO / entry["source"])
                self.assertEqual(data["name"], entry["name"])
                self.assertEqual(data["description"], entry["description"])
                self.assertNotIn("version", entry, "the version belongs in plugin.json only")

    def test_each_plugin_has_the_common_files_and_fields(self):
        for plugin in PLUGINS:
            with self.subTest(plugin=plugin.name):
                self.assertEqual(manifest(plugin).get("icon"), "./logo.png")
                logo = (plugin / "logo.png").read_bytes()
                self.assertEqual(logo[:8], b"\x89PNG\r\n\x1a\n")
                self.assertEqual((int.from_bytes(logo[16:20]), int.from_bytes(logo[20:24])), (512, 512))
                for name in ("README.md", "LICENSE", "CHANGELOG.md"):
                    self.assertTrue((plugin / name).is_file(), name)
                for field in ("version", "description", "author", "repository", "license"):
                    self.assertTrue(manifest(plugin).get(field), field)
                self.assertIn(f"claude plugin install {plugin.name} --marketplace mstfcck/claude-plugins",
                              (plugin / "README.md").read_text(encoding="utf-8"))

    def test_no_local_paths_or_system_files_ship(self):
        listed = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "plugins"], cwd=REPO,
                                capture_output=True, text=True, check=True).stdout.splitlines()
        for rel in listed:
            path = REPO / rel
            if not path.is_file():
                continue
            with self.subTest(file=rel):
                self.assertNotIn(path.name, (".DS_Store", "Thumbs.db"))
                self.assertIsNone(re.search(rb"/Users/[a-z]|/home/[a-z]+/", path.read_bytes()), "a local path")


class IssueFormTest(unittest.TestCase):
    """The forms are YAML, which the standard library cannot read, so this reads their lines."""

    FORMS = sorted(p for p in (REPO / ".github" / "ISSUE_TEMPLATE").glob("*.yml") if p.name != "config.yml")

    def test_the_forms_offer_every_plugin(self):
        names = [e["name"] for e in MARKET["plugins"]]
        found = 0
        for form in self.FORMS:
            block = re.search(r"(?m)^    id: plugin\n(?:    .*\n)*?      options:\n((?:        - .*\n)+)",
                              form.read_text(encoding="utf-8"))
            if block:
                found += 1
                options = re.findall(r"- (.*)", block[1])
                with self.subTest(form=form.name):
                    # A plugin name has no spaces; the other choices are sentences.
                    self.assertEqual([o for o in options if " " not in o], names)
        self.assertEqual(found, 3, "the bug, result and idea forms ask for the plugin")

    def test_claude_md_names_fields_that_exist(self):
        labels = set()
        for form in self.FORMS:
            labels.update(re.findall(r"(?m)^      label: (.*)$", form.read_text(encoding="utf-8")))
        template = (REPO / ".github" / "PULL_REQUEST_TEMPLATE.md").read_text(encoding="utf-8")
        labels.update(re.findall(r"(?m)^## (.*)$", template))
        rules = (REPO / "CLAUDE.md").read_text(encoding="utf-8")
        rules = rules.split("## When the work starts from an issue")[1].split("## Ask the user first")[0]
        rules = rules.replace('"None"', "")
        for name in re.findall(r'"([^"]+)"', rules):
            with self.subTest(field=name):
                self.assertTrue(any(label.startswith(name) for label in labels))


class LinkTest(unittest.TestCase):
    def test_links_to_files_work(self):
        listed = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "*.md"], cwd=REPO,
                                capture_output=True, text=True, check=True).stdout.splitlines()
        for rel in listed:
            path = REPO / rel
            if not path.is_file() or "/evals/" in rel or "/fixtures/" in rel:
                continue
            text = re.sub(r"(?ms)^\s*(`{3,}).*?^\s*\1$|`[^`\n]*`", "", path.read_text(encoding="utf-8"))
            for target in re.findall(r"\]\(([^)\s#]+)[^)]*\)", text):
                if not re.match(r"[a-z]+:|<", target):
                    with self.subTest(file=rel, link=target):
                        self.assertTrue((path.parent / target).exists())


class LanguageTest(unittest.TestCase):
    # Files that hold words of another language as data: labels, names and test input.
    MAY_HAVE_OTHER_LETTERS = {
        "dev/gemini-use/tests/test_unit.py",
        "dev/wolfpack/bench/feature_compare.py",
        "plugins/gemini-use/mcp_server/gemini.py",
        "plugins/gemini-use/mcp_server/output.py",
        "plugins/gemini-use/mcp_server/ui_selectors.py",
        "plugins/wolfpack/skills/wolfpack/packs/design/ref/checklist.md",
        "plugins/wolfpack/skills/wolfpack/packs/licensing/ref/name-and-trademark.md",
        "plugins/wolfpack/skills/wolfpack/packs/privacy/ref/laws-to-check.md",
    }

    def test_everything_is_in_english(self):
        listed = subprocess.run(["git", "ls-files", "-z", "-co", "--exclude-standard"], cwd=REPO,
                                capture_output=True, text=True, check=True).stdout.split("\0")
        for rel in listed:
            path = REPO / rel
            # A PNG holds pixels, not words.
            if not path.is_file() or path.suffix == ".png" or rel in self.MAY_HAVE_OTHER_LETTERS:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            other = {c for c in text if ord(c) > 127 and c != "\u0394" and unicodedata.category(c)[0] == "L"}
            with self.subTest(file=rel):
                self.assertEqual(other, set(), "write it in English, or add the file to the list above")


class PackageTest(unittest.TestCase):
    def test_a_zip_holds_the_plugin_with_the_manifest_at_its_root(self):
        with tempfile.TemporaryDirectory() as one, tempfile.TemporaryDirectory() as two:
            for plugin in PLUGINS:
                with self.subTest(plugin=plugin.name):
                    target = tool.package(plugin.name, Path(one))
                    self.assertEqual(target.name, f"{plugin.name}-{manifest(plugin)['version']}.zip")
                    with zipfile.ZipFile(target) as archive:
                        names = archive.namelist()
                        self.assertEqual(json.loads(archive.read(".claude-plugin/plugin.json")), manifest(plugin))
                    self.assertTrue({"README.md", "LICENSE", "CHANGELOG.md"} <= set(names))
                    self.assertFalse([n for n in names if n.endswith((".DS_Store", ".pyc", ".zip"))])
                    self.assertEqual(target.read_bytes(), tool.package(plugin.name, Path(two)).read_bytes())


class VersionTest(unittest.TestCase):
    """In a small repository of its own, with one plugin."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        patch = mock.patch.object(tool, "REPO", self.root)
        patch.start()
        self.addCleanup(patch.stop)
        self.plugin = self.root / "plugins" / "demo"
        (self.plugin / ".claude-plugin").mkdir(parents=True)
        (self.plugin / ".claude-plugin" / "plugin.json").write_text('{\n  "name": "demo",\n  "version": "0.1.0"\n}\n')
        (self.plugin / "tool.py").write_text('__version__ = "0.1.0"\n')
        self.log = self.plugin / "CHANGELOG.md"
        self.log.write_text("# Changelog\n\n## [0.1.0] - 2026-01-01\n\nFirst.\n")
        tool.git("init", "-q")
        self.commit()

    def commit(self):
        tool.git("add", "-A")
        tool.git("-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false",
                 "commit", "-qm", "x")

    def test_a_change_after_a_release_needs_a_new_version(self):
        self.assertEqual(tool.problems("demo"), [])
        tool.git("tag", "demo--v0.1.0")
        self.assertEqual(tool.problems("demo"), [])
        (self.plugin / "tool.py").write_text('__version__ = "0.1.0"\nx = 1\n')
        self.assertIn("make bump-demo", tool.problems("demo")[0])
        self.log.write_text("# Changelog\n\n## [Unreleased]\n\n### Fixed\n\n- It.\n\n## [0.1.0] - 2026-01-01\n\nFirst.\n")
        tool.bump("demo", "patch")
        self.assertEqual((tool.version("demo"), tool.problems("demo")), ("0.1.1", []))
        self.assertEqual(tool.sections("demo")["0.1.1"], "### Fixed\n\n- It.")

    def test_wrong_versions_are_found(self):
        (self.plugin / "tool.py").write_text('__version__ = "0.0.9"\n')
        tool.git("tag", "demo--v0.10.0")
        tool.git("tag", "demo--v0.9.0")
        found = " / ".join(tool.problems("demo"))
        self.assertIn("tool.py says 0.0.9", found)
        self.assertIn("lower than 0.10.0", found)

    def test_a_bump_needs_a_changelog_entry_and_a_higher_version(self):
        for step in ("patch", "0.1.0", "0.0.1", "1.0"):
            with self.subTest(step=step), self.assertRaises(SystemExit):
                tool.bump("demo", step)
        self.assertEqual(tool.version("demo"), "0.1.0")


class StyleTest(unittest.TestCase):
    def test_layout_is_fixed_and_code_is_left_alone(self):
        messy = "---\nname: x\n---\n# A\ntext  \n* one\n  more\n* two\n\n\n\n## B\n```sh\n# no\n* no  \n\n\n```\nend\n| a |\n| - |\n| b |"
        clean = "---\nname: x\n---\n# A\n\ntext\n\n- one\n  more\n- two\n\n## B\n\n```sh\n# no\n* no  \n\n\n```\n\nend\n\n| a |\n|---|\n| b |\n"
        self.assertEqual(style.tidy(messy), clean)
        self.assertEqual(style.tidy(clean), clean)

    def test_a_wrapped_number_does_not_become_a_list(self):
        text = "It began in\n2026. Then it grew.\n"
        self.assertEqual(style.tidy(text), text)


if __name__ == "__main__":
    unittest.main()
