"""Sessions that start above the project, in a fresh clone, or next to other sessions on their own branches."""
import os
import shutil
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_hooks import hook  # noqa: E402
from test_next import CHECK, NextBase  # noqa: E402
from wplib import fm, paths, receipts, records, store, upgrade  # noqa: E402

EDIT_STATE = "sed -i s/a/b/ {}.wolfpack/state/ledger.json"


class AboveTheProjectTest(NextBase):
    def setUp(self):
        super().setUp()
        self.top = self.root.parent.resolve() / f"{self.root.name}-top"
        self.top.mkdir()
        self.app = self.top / "app"
        self.root.rename(self.app)
        self.addCleanup(lambda: self.app.exists() and self.app.rename(self.root))
        (self.top / "other").mkdir()
        env = mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(self.top)})
        env.start()
        self.addCleanup(env.stop)

    def tearDown(self):
        shutil.rmtree(self.top, ignore_errors=True)

    def bash(self, command, cwd=None):
        out = hook.on_pre_tool({"tool_name": "Bash", "tool_input": {"command": command}, "session_id": "s",
                                "cwd": str(cwd or self.top)})
        return ((out or {}).get("hookSpecificOutput") or {}).get("permissionDecision")

    def second(self):
        (self.top / "other" / ".wolfpack").mkdir()

    def test_the_only_project_below_is_guarded(self):
        self.assertEqual(self.bash(EDIT_STATE.format("app/")), "deny")
        self.assertEqual(self.bash(EDIT_STATE.format(""), self.app), "deny")
        text = hook.on_session_start({"source": "startup", "cwd": str(self.top)})
        self.assertIn(f"Project folder: {self.app}", text)

    def test_with_two_projects_the_call_decides(self):
        self.second()
        self.assertEqual(self.bash(EDIT_STATE.format("app/")), "deny")
        self.assertEqual(self.bash("cd app && " + EDIT_STATE.format("")), "deny")
        self.assertEqual(hook.current_project({"cwd": str(self.top / "other")}).root, self.top / "other")
        self.assertEqual(hook.current_project({"tool_name": "Write", "cwd": str(self.top),
                                               "tool_input": {"file_path": str(self.app / "new" / "a.py")}}).root, self.app)
        self.assertEqual(hook.current_project({"cwd": str(self.top)}).root, self.top)
        text = hook.on_session_start({"source": "startup", "cwd": str(self.top)})
        self.assertIn("app, other", text)

    def test_a_project_above_the_session_folder_is_not_taken(self):
        inner = self.app / "vendor"
        inner.mkdir()
        with mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(inner)}):
            self.assertEqual(paths.find_project(str(inner)), inner)

    def test_the_cli_finds_the_only_project_too(self):
        with mock.patch.dict(os.environ):
            os.environ.pop("CLAUDE_PROJECT_DIR")
            self.assertEqual(paths.find_project(str(self.top)), self.app)


class NotesTest(NextBase):
    def report(self):
        return (self.project.wp / "feedback.md").read_text()

    def clone(self):
        """What a new clone does not have."""
        for path in self.project.logs.glob("*"):
            path.unlink()

    def test_notes_and_proposals_survive_a_new_clone(self):
        self.wp("feedback", "add", "a note")
        self.wp("feedback", "propose", "a proposal")
        self.clone()
        self.wp("feedback")
        self.assertIn("- a note", self.report())
        self.assertIn("- a proposal", self.report())

    def test_notes_that_only_the_report_or_the_local_log_has_are_kept(self):
        self.wp("feedback", "add", "in the report")
        self.clone()
        self.project.events.write_text("")
        store.append_jsonl(self.project.local_events, {"ts": store.now(), "event": "feedback_note", "text": "local"})
        self.wp("feedback")
        self.clone()
        for _ in range(2):
            self.wp("feedback")
            self.assertEqual(self.report().count("- in the report"), 1)
            self.assertEqual(self.report().count("- local"), 1)

    def test_no_note_leaves_the_report_without_a_word(self):
        for i in range(15):
            self.wp("feedback", "add", f"note {i}.")
        self.assertIn("- note 0.", self.report())
        for i in range(15, 32):
            self.wp("feedback", "add", f"note {i}.")
        self.assertIn("The oldest 2 are not shown", self.report())
        self.assertNotIn("- note 1.", self.report())
        self.assertEqual(sum(e.get("event") == "feedback_note" for e in store.read_jsonl(self.project.events)), 32)

    def test_a_reset_holds_in_a_new_clone(self):
        self.wp("feedback", "add", "old")
        store.event(self.project, "warn", rule="rule-of-old")
        self.wp("feedback", "reset")
        self.wp("feedback", "add", "new")
        self.assertNotIn("rule-of-old", self.report())
        self.clone()
        self.wp("feedback")
        self.assertNotIn("- old", self.report())
        self.assertIn("- new", self.report())


class OldLineTest(NextBase):
    def setUp(self):
        super().setUp()
        with store.ledger_tx(self.project) as ledger:
            ledger.update(schema_version=store.OLD_LINE, plugin_version="0.8.5", newest_release="0.8.5")
            ledger.pop("setup_version", None)

    def test_nothing_is_converted_without_a_yes(self):
        self.assertNotEqual(store.SCHEMA_VERSION, store.OLD_LINE)
        before = self.project.ledger.read_text()
        for args in (("setup",), ("migrate",), ("backlog", "add", "--priority", "P1", "--title", "x")):
            code, out = self.run_wp(*args)
            self.assertEqual(code, 1, out)
            self.assertIn("setup --convert", out)
            self.assertNotIn("Update the plugin", out)
        self.assertIn("setup --convert", hook.on_session_start({"source": "startup", "cwd": str(self.root)}))
        self.assertEqual(self.project.ledger.read_text(), before)

    def test_convert_keeps_the_content(self):
        files = {p: p.read_bytes() for p in self.project.wp.glob("*.md")}
        code, out = self.run_wp("setup", "--convert")
        self.assertEqual(code, 0, out)
        ledger = store.load_ledger(self.project)
        self.assertEqual((ledger["schema_version"], ledger["setup_version"]),
                         (store.SCHEMA_VERSION, paths.plugin_version()))
        self.assertEqual({p: p.read_bytes() for p in files}, files)
        text = hook.on_session_start({"source": "startup", "cwd": str(self.root)})
        self.assertNotIn("convert", text)
        self.assertIsNone(hook.version_note(self.project, {"session_id": "s"}))


class MergedReceiptsTest(NextBase):
    def add(self, check):
        return receipts.append(self.project, "S-001", check, "CLEAR", "fp", "0")

    def merged(self):
        self.add("base")
        base = self.project.receipts.read_text()
        sides = []
        for side in ("a", "b"):
            self.project.receipts.write_text(base)
            self.add(side + "1")
            self.add(side + "2")
            sides.append(self.project.receipts.read_text()[len(base):])
        self.project.receipts.write_text(base + "".join(sides))

    def test_receipts_of_two_branches_are_one_chain(self):
        self.merged()
        self.assertEqual(receipts.verify_chain(self.project), (True, None))
        self.assertEqual(len(self.add("after")["merges"]), 1)
        self.assertNotIn("merges", self.add("later"))
        self.assertTrue(receipts.verify_chain(self.project)[0])

    def test_after_the_merge_no_receipt_can_be_edited_or_removed(self):
        self.merged()
        self.add("after")
        lines = self.project.receipts.read_text().splitlines(keepends=True)
        for i in range(len(lines) - 1):
            for new in ([], [lines[i].replace("CLEAR", "BLOCK")]):
                self.project.receipts.write_text("".join(lines[:i] + new + lines[i + 1:]))
                self.assertFalse(receipts.verify_chain(self.project)[0], (i, new))


class NumbersTest(NextBase):
    def test_a_range_belongs_to_the_checkout(self):
        self.wp("backlog", "add", "--priority", "P1", "--title", "x")
        before = self.project.ledger.read_text()
        self.wp("ids", "200")
        self.assertEqual(self.project.ledger.read_text(), before)
        self.wp("backlog", "add", "--priority", "P1", "--title", "y")
        self.wp("backlog", "add", "--priority", "P1", "--title", "z")
        self.wp("slice", "new", "--title", "s", "--check", f"unit: {CHECK}")
        self.assertEqual([r["id"] for r in records.backlog_rows(self.project)], ["B-001", "B-200", "B-201"])
        self.assertTrue((self.project.slices / "S-200.md").exists())
        self.wp("ids", "off")
        self.wp("backlog", "add", "--priority", "P1", "--title", "w")
        self.assertEqual(records.backlog_rows(self.project)[-1]["id"], "B-202")

    def test_a_full_range_is_refused(self):
        self.wp("ids", "100")
        (self.project.slices / "S-199.md").write_text("")
        with self.assertRaises(records.Refused):
            records.next_id(self.project, "S", self.project.slices)


class HousekeepingTest(NextBase):
    def test_close_takes_several_items_or_none(self):
        for title in "abc":
            self.wp("backlog", "add", "--priority", "P2", "--title", title)
        self.assertEqual(self.run_wp("backlog", "close", "B-001", "B-009", "--status", "done")[0], 1)
        self.assertEqual(len(records.backlog_rows(self.project)), 3)
        self.wp("backlog", "close", "B-001", "B-003", "--status", "done", "--note", "n")
        self.assertEqual([r["id"] for r in records.backlog_rows(self.project)], ["B-002"])

    def test_setup_corrects_the_path_of_archived_reports(self):
        target = self.project.wp / "archive" / "reports" / "S-001-1-1.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("---\ntype: report\npath: .wolfpack/reports/S-001-1.md\n---\n# R\n")
        self.wp("setup")
        self.assertEqual(fm.split(target.read_text())[0]["path"], ".wolfpack/archive/reports/S-001-1-1.md")
        self.assertEqual(upgrade.plan(self.project)[1], [])


if __name__ == "__main__":
    unittest.main()
