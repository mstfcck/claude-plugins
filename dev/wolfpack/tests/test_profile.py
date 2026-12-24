"""The discipline matrix as the plugin reads it: parse, validate, and let it drive slices."""
import contextlib
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

DEV = Path(__file__).resolve().parent.parent
REPO = DEV.parent.parent
PLUGIN = REPO / "plugins" / "wolfpack"
sys.path.insert(0, str(PLUGIN / "scripts"))

import wolfpack  # noqa: E402
import wolfpack_hook as hook  # noqa: E402
from wplib import paths, profile  # noqa: E402

TEMPLATE = (PLUGIN / "templates" / "profile.md").read_text()
HAS_GIT = shutil.which("git") is not None


def edit(text, discipline, depth, scope="", why=""):
    lines = []
    for line in text.splitlines():
        if line.startswith(f"| {discipline} |"):
            line = f"| {discipline} | {depth} | {scope} | {why} | |"
        lines.append(line)
    return "\n".join(lines) + "\n"


class ParseTest(unittest.TestCase):
    def test_template_matches_the_packs(self):
        prof = profile.parse(TEMPLATE)
        self.assertEqual(set(prof["rows"]), set(profile.disciplines()))
        self.assertEqual(profile.problems(prof)[0], [])
        self.assertEqual(prof["rows"]["git"]["scope"], "Conventional Commits 1.0.0, Conventional Branch 1.1.0")
        self.assertIsNone(prof["commands"]["test"])

    def test_commands_and_triggers(self):
        text = TEMPLATE.replace("- test: Pending", "- test: npm test   # all of it").replace(
            "## Overrides", "- security: src/auth/**, `api/admin/**`\n- data: db/migrations/**\n\n## Overrides")
        prof = profile.parse(text)
        self.assertEqual(prof["commands"]["test"], "npm test")
        self.assertEqual(prof["triggers"], [("security", "src/auth/**"), ("security", "api/admin/**"),
                                            ("data", "db/migrations/**")])
        self.assertEqual(profile.triggered(prof, ["src/auth/login.js", "src/auth/x/y.js", "README.md"]),
                         {"security": ["src/auth/login.js", "src/auth/x/y.js"]})

    def test_errors(self):
        text = edit(TEMPLATE, "security", "full")                     # full without a level
        text = edit(text, "privacy", "ful")                             # typo turns it off silently
        text = text.replace("| cost | none | | | |\n", "")              # a pack added by a plugin upgrade
        text = text.replace("## Overrides", "- secruity: src/**\n\n## Overrides")
        errors, _ = profile.problems(profile.parse(text))
        joined = "\n".join(errors)
        self.assertIn("no row for cost", joined)
        self.assertIn("privacy: depth `ful`", joined)
        self.assertIn("security: full needs a Scope / level", joined)
        self.assertIn("`secruity: src/**`: unknown discipline", joined)

    def test_full_without_evidence_warns(self):
        _, warnings = profile.problems(profile.parse(edit(TEMPLATE, "security", "full", "ASVS 5.0 L1")))
        self.assertTrue(any("security: full without evidence" in w for w in warnings))


    def test_unconfirmed_level_and_too_many_full_warn(self):
        text = TEMPLATE
        for d in ("security", "privacy", "accessibility", "data", "design"):
            text = edit(text, d, "full", "Pending (proposed: x)", "brief")
        errors, warnings = profile.problems(profile.parse(text))
        self.assertEqual(errors, [])
        self.assertTrue(any("security: level not confirmed yet" in w for w in warnings))
        self.assertTrue(any(w.startswith("5 disciplines at full") for w in warnings))

class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "app.js").write_text("x\n")
        self.wp("init")
        self.project = paths.Project(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def wp(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = wolfpack.main(["--project", str(self.root), "--data-dir", str(self.root / "data"), *args])
        return code, out.getvalue()

    def write_profile(self, text):
        self.project.file("profile.md").write_text(text)

    def test_check_exit_codes(self):
        self.assertEqual(self.wp("profile", "--check")[0], 0)
        self.write_profile(edit(TEMPLATE, "privacy", "ful"))
        code, out = self.wp("profile", "--check")
        self.assertEqual(code, 1)
        self.assertIn("error: privacy: depth `ful`", out)

    def test_slice_new_adds_the_lens_of_a_full_discipline(self):
        self.write_profile(edit(TEMPLATE, "security", "full", "ASVS 5.0 L2", "src/auth/"))
        code, out = self.wp("slice", "new", "--title", "Login", "--discipline", "security",
                            "--discipline", "privacy", "--check", "unit: npm test")
        self.assertEqual(code, 0, out)
        self.assertIn("added lens:security", out)
        fields, body, _ = wolfpack.read_slice(self.project, "S-001")
        self.assertEqual([c["name"] for c in wolfpack.slice_checks(fields, body)], ["unit", "lens:security"])

    def test_a_lens_the_profile_does_not_ask_for_needs_a_reason(self):
        code, out = self.wp("slice", "new", "--title", "X", "--check", "unit: true", "--check", "lens:security")
        self.assertEqual(code, 1)
        self.assertIn("--review-reason", out)
        code, out = self.wp("slice", "new", "--title", "X", "--check", "unit: true", "--check", "lens:code",
                            "--review-reason", "the user asked for a code review")
        self.assertEqual(code, 0, out)

    def test_digest_names_profile_errors_after_adapt(self):
        text = TEMPLATE.replace("- test: Pending", "- test: npm test").replace("| cost | none | | | |\n", "")
        self.write_profile(text)
        self.assertIn("profile.md has 1 problem(s), e.g. no row for cost", hook.digest(self.project, "startup"))

    @unittest.skipUnless(HAS_GIT, "git not installed")
    def test_check_notes_a_path_trigger_without_its_lens(self):
        git = lambda *a: subprocess.run(["git", *a], cwd=self.root, check=True, capture_output=True)  # noqa: E731
        git("init", "-q", "-b", "main")
        git("add", "-A")
        git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init")
        text = edit(TEMPLATE, "security", "full", "ASVS 5.0 L2", "src/auth/")
        self.write_profile(text.replace("## Overrides", "- security: src/auth/**\n\n## Overrides"))
        self.wp("slice", "new", "--title", "Copy", "--check", "unit: true")
        self.wp("slice", "start", "S-001")
        (self.root / "src" / "auth").mkdir(parents=True)
        (self.root / "src" / "auth" / "login.js").write_text("y\n")
        code, out = self.wp("check")
        self.assertIn("path trigger → security, full", out)
        self.assertIn("src/auth/login.js", out)


if __name__ == "__main__":
    unittest.main()
