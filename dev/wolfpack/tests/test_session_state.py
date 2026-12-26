"""What a session notes for itself stays out of the committed files, so git can switch and merge."""
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_hooks import SCRIPTS, git, hook, needs_git, wolfpack  # noqa: E402
from test_next import CHECK, NextBase  # noqa: E402
from wplib import friction, paths, store  # noqa: E402


class SessionBase(NextBase):
    def setUp(self):
        super().setUp()
        self.wp("slice", "new", "--title", "Fix cart", "--check", f"unit: {CHECK}", "--write", "app.py")
        self.wp("slice", "start", "S-001")

    def commit(self, message="chore: work"):
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", message)

    def dirty(self):
        return subprocess.run(["git", "status", "--porcelain"], cwd=self.root, capture_output=True, text=True,
                              check=True).stdout

    def session(self, sid="s1"):
        """Every kind of hook, with the events and the ledger fields they write."""
        base = {"cwd": str(self.root), "session_id": sid}
        hook.on_session_start({"source": "startup", **base})
        for _ in range(3):
            hook.on_pre_tool({"tool_name": "Bash", "tool_input": {"command": "git reset --hard"}, **base})
        hook.on_post_tool({"tool_name": "Bash", "tool_input": {"command": "git reset --hard"},
                           "tool_response": {"stdout": ""}, **base})
        hook.on_post_tool({"tool_name": "Bash", "tool_input": {"command": "python3 wolfpack.py slice start S-001"},
                           "tool_response": {"stdout": ""}, **base})
        hook.on_post_tool({"tool_name": "WebFetch", "tool_input": {"url": "https://example.com"},
                           "tool_response": {"result": "text"}, **base})
        hook.on_pre_tool({"tool_name": "Agent", "tool_input": {"prompt": "Task: .wolfpack/tasks/S-001-1.md"}, **base})
        hook.on_notification({"notification_type": "permission_prompt", "message": "permission to use Read", **base})
        hook.on_pre_compact({"trigger": "auto", **base})
        hook.on_stop(base)
        store.issue(self.project, "test", "x")


@needs_git
class CommittedFilesTest(SessionBase):
    def test_a_session_changes_no_committed_file(self):
        self.commit()
        self.session()
        self.assertEqual(self.dirty(), "")
        ledger = self.ledger()
        self.assertTrue(ledger["tainted"])
        self.assertEqual(ledger["handoff"]["active_slice"], "S-001")
        self.assertEqual(ledger["owners"]["S-001"]["session"], "s1")
        self.assertEqual(ledger["newest_release"], paths.plugin_version())
        kinds = {e["event"] for e in store.read_jsonl(self.project.local_events)}
        self.assertLessEqual({"ask", "ask_approved", "tainted", "handoff", "permission_prompt"}, kinds)

    def test_the_stop_gate_keeps_its_notes_without_a_committed_change(self):
        self.commit()
        (self.root / "app.py").write_text("changed\n")
        self.assertEqual(hook.on_stop({"cwd": str(self.root)})["decision"], "block")
        self.assertNotIn("decision", hook.on_stop({"cwd": str(self.root)}))  # held once per state
        self.assertEqual(self.dirty(), " M app.py\n")

    def test_branches_switch_and_merge_after_sessions_on_both(self):
        self.commit()
        git(self.root, "switch", "-q", "-c", "feat/x")
        self.wp("backlog", "add", "--priority", "P1", "--title", "x")
        self.session("s1")
        self.commit()
        self.session("s2")
        git(self.root, "switch", "-q", "main")
        self.session("s3")
        git(self.root, "merge", "-q", "--no-edit", "feat/x")
        self.assertEqual(self.dirty(), "")

    def test_the_slice_commit_leaves_nothing_behind(self):
        self.commit()
        (self.root / "app.py").write_text("print('new')\n")
        git(self.root, "config", "user.name", "t")
        git(self.root, "config", "user.email", "t@example.invalid")
        self.wp("check")
        self.wp("slice", "done", "--commit")
        self.assertEqual(self.dirty(), "")


class LedgerSplitTest(SessionBase):
    def older(self):
        """The same state as 0.2.0 wrote it: everything in ledger.json."""
        ledger = self.ledger()
        ledger.update(tainted=True, builder_task={"task": "S-001-1", "write": ["app.py"]}, newest_release="99.0.0")
        ledger["slices"]["S-001"]["gate"] = {"held": "k"}
        self.project.ledger.write_text(json.dumps(ledger, indent=2, sort_keys=True) + "\n")
        self.project.session.unlink(missing_ok=True)

    def test_an_older_ledger_is_read_and_a_session_alone_does_not_rewrite_it(self):
        self.older()
        before = self.project.ledger.read_text()
        with store.ledger_tx(self.project) as ledger:
            self.assertEqual(ledger["newest_release"], "99.0.0")
            self.assertEqual(ledger["slices"]["S-001"]["gate"], {"held": "k"})
            ledger["tainted"] = False
        self.assertEqual(self.project.ledger.read_text(), before)
        self.assertFalse(self.ledger()["tainted"])  # the session file wins over the old field
        self.assertEqual(self.ledger()["builder_task"]["task"], "S-001-1")

    def test_the_next_real_change_moves_the_fields_out(self):
        self.older()
        with store.ledger_tx(self.project) as ledger:
            ledger["open_questions"] = [{"slice": "S-001", "question": "?"}]
        raw = json.loads(self.project.ledger.read_text())
        self.assertFalse(set(raw) & set(store.SESSION_KEYS))
        self.assertNotIn("gate", raw["slices"]["S-001"])
        self.assertEqual(self.ledger()["slices"]["S-001"]["gate"], {"held": "k"})
        self.assertTrue(self.ledger()["tainted"])

    def test_a_lost_or_torn_session_file_gives_defaults(self):
        self.wp("status", "--soft")
        for text in (None, "{torn", "[]"):
            self.project.session.unlink(missing_ok=True)
            if text:
                self.project.session.write_text(text)
            self.assertFalse(self.ledger()["tainted"])
            self.assertEqual(self.ledger()["active_slice"], "S-001")

    def test_the_friction_report_counts_old_and_new_records(self):
        store.append_jsonl(self.project.events, {"ts": "2026-01-01T00:00:00Z", "event": "warn", "rule": "old"})
        store.append_jsonl(self.project.old_issues, {"ts": "2026-01-01T00:00:00Z", "source": "old", "message": "x"})
        store.event(self.project, "warn", rule="new")
        store.issue(self.project, "new", "x")
        found = friction.collect(self.project)
        self.assertEqual(found["warn"]["examples"], {"old": 1, "new": 1})
        self.assertEqual(found["issue"]["examples"], {"old": 1, "new": 1})
        self.assertEqual(wolfpack.build_status(self.project)["issues"], 2)

    def test_every_event_of_the_hooks_is_local(self):
        kinds = set(re.findall(r'store\.event\(\w+, "(\w+)"', (SCRIPTS / "wolfpack_hook.py").read_text()))
        self.assertGreater(len(kinds), 5)
        self.assertLessEqual(kinds, store.LOCAL_EVENTS)


if __name__ == "__main__":
    unittest.main()
