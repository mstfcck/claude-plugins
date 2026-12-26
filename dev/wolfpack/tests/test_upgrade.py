"""`wp setup`: a new project, and a project that an older or a newer Wolfpack wrote."""
import json
import re
import shutil
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_hooks import HookBase, hook  # noqa: E402
from wplib import fm, forms, paths, store  # noqa: E402

MINE = paths.plugin_version()


class SetupBase(HookBase):
    def ledger_set(self, **values):
        data = json.loads(self.project.ledger.read_text())
        for key, value in values.items():
            data.pop(key, None)
            if value is not None:
                data[key] = value
        self.project.ledger.write_text(json.dumps(data))

    def ledger_get(self, key):
        return json.loads(self.project.ledger.read_text()).get(key)

    def setup_ok(self):
        code, out = self.run_wp("setup")
        self.assertEqual(code, 0, out)
        return out

    def run_wp(self, *args):
        import contextlib
        import io
        import wolfpack
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = wolfpack.main(["--project", str(self.root), "--data-dir", str(self.data), *args])
        return code, out.getvalue()

    def start(self):
        return hook.on_session_start({"source": "startup", "cwd": str(self.root)})

    def snapshot(self):
        return {str(p.relative_to(self.project.wp)): p.read_bytes() for p in sorted(self.project.wp.rglob("*"))
                if p.is_file() and p.name not in (".lock", "events.jsonl", "ledger.json", "issues.jsonl", "session.json")}

    def older(self):
        """What a project from an older version can look like: no setup_version, a missing file, folder, field
        and section, and the user's own content."""
        self.setup_ok()
        self.ledger_set(setup_version=None, plugin_version="0.0.9")
        self.project.session.unlink(missing_ok=True)  # older versions kept everything in ledger.json
        self.project.file("backlog.md").unlink()
        shutil.rmtree(self.project.wp / "notes")
        prof = self.project.file("profile.md")
        text = prof.read_text().replace("- test: Pending", "- test: npm test")
        text = re.sub(r"(?m)^max_lines:.*\n", "", text)
        text = re.sub(r"(?ms)^## Path triggers.*?(?=^## )", "", text)
        prof.write_text(text.replace("## Overrides\n", "## Overrides\n- keep tabs (user, 2026-12-01)\n"))


class SetupTest(SetupBase):
    def test_a_new_project_is_initialized_and_stays_as_it_is(self):
        self.assertIn("initialized .wolfpack/ in build mode", self.setup_ok())
        self.assertEqual(self.ledger_get("setup_version"), MINE)
        before = self.snapshot()
        self.assertIn("already follows this version", self.setup_ok())
        self.assertEqual(self.snapshot(), before)
        self.assertEqual((self.root / "app.py").read_text(), "print('hi')\n")

    def test_an_older_project_gets_what_is_missing_and_keeps_its_content(self):
        self.older()
        out = self.setup_ok()
        self.assertIn(f"Wolfpack 0.0.9 -> {MINE}", out)
        self.assertIn("added: backlog.md: new file", out)
        self.assertIn("added: profile.md: field `max_lines`; section `Path triggers`", out)
        text = self.project.file("profile.md").read_text()
        self.assertEqual(forms.check(text, ".wolfpack/profile.md"), [])
        self.assertIn("- test: npm test", text)
        self.assertIn("- keep tabs (user, 2026-12-01)", text)
        titles = [t for t, _ in forms.sections(fm.split(text)[1])]
        self.assertEqual(titles, ["Commands", "Disciplines", "Path triggers", "Overrides", "Log"])
        self.assertTrue((self.project.wp / "notes").is_dir())
        self.assertIn("already follows this version", self.setup_ok())

    def test_a_new_discipline_is_left_to_the_lead(self):
        self.setup_ok()
        prof = self.project.file("profile.md")
        text = re.sub(r"(?m)^\| privacy .*\n", "", prof.read_text())
        prof.write_text(text)
        out = self.setup_ok()
        self.assertIn("needs a judgement", out)
        self.assertIn("profile.md: no row for privacy", out)
        self.assertEqual(prof.read_text(), text)

    def test_a_sealed_brief_keeps_its_content_and_its_hash(self):
        import wolfpack
        self.setup_ok()
        brief = self.project.file("brief.md")
        text = re.sub(r"(?ms)^## Constraints.*?(?=^## )", "", brief.read_text())
        text = re.sub(r"(?m)^(owner|status):.*\n", "", text)
        brief.write_text(text)
        digest = wolfpack.brief_hash(text)
        self.ledger_set(brief_hash=digest)
        out = self.setup_ok()
        self.assertIn("the sealed brief has no `## Constraints`", out)
        self.assertEqual(wolfpack.brief_hash(brief.read_text()), digest)
        self.assertEqual(fm.split(brief.read_text())[0]["status"], "sealed")

    def test_slices_are_named_not_changed_and_finished_ones_are_history(self):
        self.setup_ok()
        for sid, status in (("S-001", "planned"), ("S-002", "done")):
            text = forms.instantiate("slice", {"id": sid, "title": "T", "objective": "o"}, fields={"status": status})
            (self.project.slices / f"{sid}.md").write_text(text.replace("## Acceptance criteria\nPending\n", ""))
        before = self.snapshot()
        out = self.setup_ok()
        self.assertIn("slices/S-001.md: section `## Acceptance criteria` is missing", out)
        self.assertNotIn("S-002", out)
        self.assertEqual(self.snapshot(), before)

    def test_an_old_ci_copy_is_named(self):
        self.setup_ok()
        copy = self.project.wp / "ci" / ".claude-plugin" / "plugin.json"
        copy.parent.mkdir(parents=True)
        copy.write_text('{"version": "0.0.9"}')
        self.assertIn("the copy for pull requests is Wolfpack 0.0.9", self.setup_ok())


class UpdateNoteTest(SetupBase):
    def test_a_project_that_needs_setup_is_named_until_it_ran(self):
        self.older()
        for _ in range(2):
            self.assertIn(f"updated here, 0.0.9 -> {MINE}. Tell the user: this project needs `/wolfpack:setup`",
                          self.start())
        self.setup_ok()
        self.assertNotIn("updated here", self.start())

    def test_an_update_without_work_is_told_once(self):
        self.setup_ok()
        self.ledger_set(setup_version="0.0.9")
        self.assertIn("nothing to do in this project", self.start())
        self.assertNotIn("updated here", self.start())

    def test_a_project_on_this_version_gets_no_note(self):
        self.setup_ok()
        self.assertNotIn("updated here", self.start())


NEWER = max(store.SCHEMA_VERSION, store.OLD_LINE) + 1


class NewerStateTest(SetupBase):
    def setUp(self):
        super().setUp()
        self.setup_ok()
        self.ledger_set(schema_version=NEWER)

    def test_nothing_writes_state_of_a_newer_format(self):
        before = self.project.ledger.read_text()
        for args in (("setup",), ("migrate",), ("init",), ("backlog", "add", "--priority", "P1", "--title", "x")):
            code, out = self.run_wp(*args)
            self.assertEqual(code, 1, out)
            self.assertIn("a newer Wolfpack wrote it. Update the plugin", out)
        self.assertEqual(self.project.ledger.read_text(), before)

    def test_reading_still_works_and_the_session_says_so(self):
        code, out = self.run_wp("status", "--soft")
        self.assertEqual(code, 0, out)
        self.assertIn("Update the plugin", out)
        self.assertEqual(json.loads(self.run_wp("status", "--json")[1])["mode"], "build")
        self.assertIn("Update the plugin", self.start())
        self.assertEqual(self.ledger_get("schema_version"), NEWER)


if __name__ == "__main__":
    unittest.main()
