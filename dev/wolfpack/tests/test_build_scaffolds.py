import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

DEV = Path(__file__).resolve().parent.parent
REPO = DEV.parent.parent
sys.path.insert(0, str(DEV / "bench"))

import build_scaffolds as bs  # noqa: E402

sys.path.insert(0, str(REPO / "plugins" / "wolfpack" / "scripts"))
from wplib import gitfp, store  # noqa: E402
from wplib.paths import Project  # noqa: E402


class ScaffoldTest(unittest.TestCase):
    def test_scaffolds_are_current(self):
        self.assertEqual(bs.main(["--check"]), 0)

    def test_every_mapped_fixture_exists(self):
        mapping = json.loads(bs.MAP.read_text(encoding="utf-8"))
        for case, fixture in mapping.items():
            if case.startswith("_"):
                continue
            if isinstance(fixture, dict):
                self.assertTrue((bs.STATES / f"{fixture['state']}.py").is_file(), fixture)
            else:
                self.assertTrue((bs.FIXTURES / fixture).is_dir(), fixture)
            self.assertTrue((bs.EVALS / case).is_dir(), case)

    @unittest.skipUnless(shutil.which("bash") and shutil.which("git"), "needs bash and git")
    def test_scaffold_reproduces_fixture(self):
        script = bs.render("api")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.sh"
            path.write_text(script, encoding="utf-8")
            work = Path(tmp) / "ws"
            work.mkdir()
            subprocess.run(["bash", str(path)], cwd=work, check=True, capture_output=True)
            for rel, data in bs.fixture_files(bs.FIXTURES / "api"):
                self.assertEqual((work / rel).read_bytes(), data, rel)
            log = subprocess.run(["git", "log", "--oneline"], cwd=work, capture_output=True, text=True)
            self.assertIn("chore: fixture", log.stdout)

    def test_manifest_seeds_point_at_real_files(self):
        manifest = json.loads((DEV / "fixtures" / "manifest.json").read_text(encoding="utf-8"))
        for name, entry in manifest.items():
            if name.startswith("_"):
                continue
            self.assertTrue((DEV / "fixtures" / name).is_dir(), name)
            self.assertFalse((DEV / "fixtures" / name / ".wolfpack").exists(), name)


class StateScaffoldTest(unittest.TestCase):
    """A state scaffold must land on the same commit and work fingerprint the recipe saw,
    or the Stop gate sees phantom changes in every run."""

    @unittest.skipUnless(shutil.which("bash") and shutil.which("git"), "needs bash and git")
    def test_shoplite_scaffold_matches_recipe(self):
        script = bs.render_state("shoplite")
        recorded = next(l for l in script.splitlines() if l.startswith("# Work fingerprint")).split(": ")[1]
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "fixture.sh").write_text(script, encoding="utf-8")
            work = Path(tmp) / "ws"
            work.mkdir()
            env = {"PATH": os.environ["PATH"], "HOME": tmp}
            subprocess.run(["bash", str(Path(tmp) / "fixture.sh")], cwd=work, env=env, check=True)
            self.assertEqual(gitfp.fingerprint(work), recorded)
            ledger = store.load_ledger(Project(work))
            self.assertEqual(ledger["active_slice"], "S-002")
            self.assertEqual(ledger["slices"]["S-002"]["start_fp"], recorded)

    def test_render_is_stable(self):
        bs.render_state.cache_clear()
        first = bs.render_state("shoplite")
        bs.render_state.cache_clear()
        self.assertEqual(first, bs.render_state("shoplite"))


class FixtureBehaviourTest(unittest.TestCase):
    """The seeded bug must stay reproducible, or the bug-fix eval measures nothing."""

    @unittest.skipUnless(shutil.which("node"), "needs node")
    def test_webapp_percent_bug_is_seeded(self):
        run = subprocess.run(["node", "--test"], cwd=DEV / "fixtures" / "webapp", capture_output=True, text=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("190", run.stdout + run.stderr)

    def test_api_tests_pass(self):
        run = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
                             cwd=DEV / "fixtures" / "api", capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)


if __name__ == "__main__":
    unittest.main()
