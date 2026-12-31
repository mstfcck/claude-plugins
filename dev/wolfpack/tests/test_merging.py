"""Branches that worked at the same time: `wp merge`, `wp renumber`, `wp chain --repair` and the number ranges.
The merges here are real git merges."""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_hooks import git, hook, needs_git  # noqa: E402
from test_next import CHECK, NextBase  # noqa: E402
from wplib import fm, merging, receipts, records, store  # noqa: E402


@needs_git
class BranchBase(NextBase):
    def setUp(self):
        super().setUp()
        for key, value in (("name", "t"), ("email", "t@example.invalid")):  # CI has no git identity
            git(self.root, "config", f"user.{key}", value)
        self.commit("chore: start")
        self.main = self.out("rev-parse", "--abbrev-ref", "HEAD").strip()
        if self.main != "main":
            git(self.root, "branch", "-m", "main")

    def out(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, capture_output=True, text=True).stdout

    def commit(self, message):
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", message)

    def switch(self, name, new=False):
        git(self.root, "switch", "-q", *(["-c"] if new else []), name)

    def merge(self, name):
        """The exit code of `git merge`; 1 is a conflict."""
        return subprocess.run(["git", "merge", "-q", "--no-edit", name], cwd=self.root, capture_output=True).returncode

    def slice(self, title, done=True, name=None):
        out = self.wp("slice", "new", "--title", title, "--criterion", "c", "--check", f"unit: {CHECK}", "--start")
        sid = name or next(w for w in out.replace(":", " ").split() if w.startswith("S-"))
        self.wp("check", sid)
        if done:
            self.wp("slice", "done", sid)
        return sid

    def fixes(self, name):
        with store.ledger_tx(self.project) as ledger:
            counts = ledger.setdefault("fix_counts", {})
            counts[name] = counts.get(name, 0) + 1

    def two_branches(self, left="200", right="300"):
        """main has a backlog of two; both branches add to every list, and `right` is merged into `left`."""
        self.wp("backlog", "add", "--priority", "P1", "--title", "old one")
        self.wp("backlog", "add", "--priority", "P1", "--title", "old two")
        self.fixes("unit")
        self.commit("chore: base")
        for name, ids, close in (("right", right, "B-002"), ("left", left, "B-001")):
            self.switch("main")
            self.switch(name, new=True)
            self.wp("ids", ids)
            self.wp("backlog", "close", close, "--status", "done")
            self.wp("backlog", "add", "--priority", "P2", "--title", f"from {name}")
            self.wp("decide", "--title", f"pick {name}", "--class", "directional", "--decision", "d", "--why", "w")
            self.slice(f"work {name}")
            self.fixes("unit")
            self.commit(f"feat: {name}")
        return self.merge("right")


class MergeTest(BranchBase):
    def check_merged(self):
        self.assertEqual(self.out("ls-files", "-u"), "")
        self.assertEqual(receipts.verify_chain(self.project), (True, None))
        self.assertEqual([r["title"] for r in records.backlog_rows(self.project)], ["from left", "from right"])
        self.assertEqual({r["title"] for r in records.decision_rows(self.project)}, {"pick left", "pick right"})
        ledger = json.loads(self.project.ledger.read_text())
        self.assertEqual(ledger["fix_counts"], {"unit": 3})
        self.assertEqual(set(ledger["slices"]), {"S-200", "S-300"})
        text = self.project.file("backlog.md").read_text()
        self.assertNotIn("old", text)
        self.assertNotIn("<<<<", text)

    def test_only_the_ledger_stops_git_and_wp_merge_finishes_it(self):
        self.assertEqual(self.two_branches(), 1)
        self.assertEqual(set(merging.unmerged(self.project)), {"state/ledger.json"})
        code, out = self.run_wp("merge")
        self.assertEqual(code, 0, out)
        self.assertIn("fits together", out)
        self.check_merged()

    def test_without_the_git_attributes_each_state_file_is_merged_too(self):
        (self.project.wp / ".gitattributes").unlink()
        self.assertEqual(self.two_branches(), 1)
        self.assertIn("state/receipts.jsonl", merging.unmerged(self.project))
        code, out = self.run_wp("merge")
        self.assertEqual(code, 0, out)
        self.check_merged()

    def test_nothing_writes_a_half_merged_ledger(self):
        self.two_branches()
        half = self.project.ledger.read_text()
        self.assertIn("<<<<<<<", half)
        code, out = self.run_wp("backlog", "add", "--priority", "P1", "--title", "x")
        self.assertEqual(code, 1)
        self.assertIn("wp merge", out)
        hook.on_session_start({"source": "startup", "session_id": "s", "cwd": str(self.root)})
        with store.ledger_tx(self.project) as ledger:
            ledger["tainted"] = True
        self.assertEqual(self.project.ledger.read_text(), half)

    def test_other_files_are_left_for_a_person(self):
        for name in ("a", "b"):
            self.switch("main")
            self.switch(name, new=True)
            self.project.file("lessons.md").write_text(f"{name}\n")
            self.commit(f"docs: {name}")
        self.assertEqual(self.merge("a"), 1)
        code, out = self.run_wp("merge")
        self.assertEqual(code, 1)
        self.assertIn(".wolfpack/lessons.md", out)
        self.assertIn("lessons.md", self.out("ls-files", "-u"))

    def test_a_slice_that_only_its_file_calls_active_is_named(self):
        self.slice("open", done=False)
        with store.ledger_tx(self.project) as ledger:
            ledger["active_slice"] = None
        for command in ("merge", "status", "ci"):
            self.assertIn("S-001: its file says active", self.run_wp(command)[1])

    def test_ledger_values_that_both_changed(self):
        base = {"fix_counts": {"a": 2}, "open_questions": [1, 2], "active_slice": None, "slices": {}}
        ours = {"fix_counts": {"a": 0}, "open_questions": [2, 3], "active_slice": "S-1", "slices": {"S-9": {"x": 1}}}
        theirs = {"fix_counts": {"a": 0, "b": 1}, "open_questions": [1, 4], "active_slice": "S-2",
                  "slices": {"S-9": {"x": 1, "y": 2}}}
        out, kept = merging.merge_ledger(*map(json.dumps, (base, ours, theirs)))
        self.assertEqual(out, {"fix_counts": {"a": 0, "b": 1}, "open_questions": [3, 4], "active_slice": "S-1",
                               "slices": {"S-9": {"x": 1}}})
        self.assertEqual(kept, ["active_slice", "slices.S-9"])


class RenumberTest(BranchBase):
    def same_number(self):
        for name in ("right", "left"):
            self.switch("main")
            self.switch(name, new=True)
            self.wp("ids", "200")
            with mock.patch.object(records, "branch_numbers", return_value=set()):  # nobody pushed yet
                self.slice(f"work {name}")
            self.commit(f"feat: {name}")

    def test_a_number_that_two_branches_made(self):
        self.same_number()
        signed = self.project.receipts.read_text()
        self.assertEqual(self.merge("right"), 1)
        out = self.run_wp("merge")[1]
        self.assertIn("S-200 was made more than once", out)
        self.assertIn("merge is open", self.run_wp("renumber", "S-200")[1])
        git(self.root, "merge", "--abort")
        code, out = self.run_wp("renumber", "S-200", "S-300")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.project.receipts.read_text(), signed)
        self.assertEqual({r["slice"] for r in receipts.read(self.project)}, {"S-300"})
        self.assertFalse((self.project.slices / "S-200.md").exists())
        self.assertEqual(fm.split((self.project.slices / "S-300.md").read_text())[0]["id"], "S-300")
        self.commit("chore: renumber")
        self.merge("right")
        code, out = self.run_wp("merge")
        self.assertEqual(code, 0, out)
        self.assertNotIn("more than once", out)
        by_slice = {}
        for r in receipts.read(self.project):
            by_slice.setdefault(r["slice"], []).append(r["run_id"])
        self.assertEqual({k: len(v) for k, v in by_slice.items()}, {"S-200": 1, "S-300": 1})
        self.assertTrue(receipts.verify_chain(self.project)[0])

    def test_an_open_slice_goes_on_under_its_new_number(self):
        self.switch("work", new=True)
        self.slice("open", done=False)
        self.commit("feat: open")
        self.wp("renumber", "S-001", "S-400")
        self.assertEqual(self.ledger()["active_slice"], "S-400")
        self.assertTrue(all(s["task"].startswith("S-400-") for s in self.ledger()["slices"]["S-400"]["steps"]))
        self.wp("check")
        self.assertIn("S-400 done", self.wp("slice", "done"))

    def test_decisions_and_the_lines_of_main(self):
        self.project.file("lessons.md").write_text("Main speaks of D-001 already.\n")
        self.commit("docs: lesson")
        self.switch("work", new=True)
        self.wp("decide", "--title", "t", "--class", "directional", "--decision", "d", "--why", "w")
        self.wp("renumber", "D-001")
        self.assertEqual([r["id"] for r in records.decision_rows(self.project)], ["D-002"])
        self.assertTrue((self.project.wp / "decisions" / "D-002.md").exists())
        self.assertIn("D-001", self.project.file("lessons.md").read_text())

    def test_what_main_has_and_what_is_taken_stay(self):
        self.slice("old")
        self.commit("feat: old")
        self.switch("work", new=True)
        self.assertIn("already in main", self.run_wp("renumber", "S-001")[1])
        self.slice("new")
        self.assertIn("is taken", self.run_wp("renumber", "S-002", "S-001")[1])
        self.assertIn("no record", self.run_wp("renumber", "S-077")[1])


class ChainTest(BranchBase):
    def broken(self, commit=True):
        """A script renames the slice inside the receipts; the last one is made after that."""
        self.slice("one")
        for _ in range(3):
            self.wp("waive", "unit", "--id", "S-001", "--reason", "r")
        self.commit("feat: one")
        self.good = self.project.receipts.read_text()
        lines = self.good.splitlines(keepends=True)
        self.project.receipts.write_text("".join(lines[:1] + [l.replace("S-001", "S-009") for l in lines[1:3]] + lines[3:]))
        self.assertFalse(receipts.verify_chain(self.project)[0])

    def test_the_originals_come_back(self):
        self.broken()
        self.assertIn("put back 2", self.wp("chain", "--repair"))
        self.assertEqual(self.project.receipts.read_text(), self.good)
        self.assertIn("nothing to repair", self.wp("chain", "--repair"))

    def test_an_edited_line_that_a_later_receipt_names_stays_but_does_not_count(self):
        self.broken()
        lines = self.project.receipts.read_text().splitlines()
        self.project.receipts.write_text("\n".join(lines[:3]) + "\n")  # its last line is an edited one
        self.wp("waive", "unit", "--id", "S-001", "--reason", "later")
        self.wp("chain", "--repair")
        self.assertEqual(receipts.verify_chain(self.project), (True, None))
        self.assertIn("S-009", self.project.receipts.read_text())
        self.assertEqual({r["slice"] for r in receipts.read(self.project)}, {"S-001"})

    def test_a_new_receipt_does_not_name_the_ends_of_a_broken_chain(self):
        self.broken()
        self.wp("waive", "unit", "--id", "S-001", "--reason", "later")
        self.assertNotIn("merges", list(store.read_jsonl(self.project.receipts))[-1])

    def push(self):
        out = hook.on_pre_tool({"tool_name": "Bash", "tool_input": {"command": "git push origin work"},
                                "session_id": "s", "cwd": str(self.root)})
        return (out or {}).get("hookSpecificOutput", {})

    def test_a_push_waits_for_the_repair_but_only_when_there_is_one(self):
        self.broken()
        self.assertEqual(self.push().get("permissionDecision"), "deny")
        self.assertIn("chain --repair", self.push()["permissionDecisionReason"])
        self.wp("chain", "--repair")
        self.assertNotEqual(self.push().get("permissionDecision"), "deny")
        lines = self.project.receipts.read_text().splitlines(keepends=True)
        self.project.receipts.write_text(lines[0] + lines[1].replace('"prev": "', '"prev": "0'))
        self.assertIn("not in the git history", self.run_wp("chain", "--repair")[1])
        self.assertNotEqual(self.push().get("permissionDecision"), "deny")


class OwnRangeTest(BranchBase):
    def test_numbers_on_other_branches_are_taken(self):
        self.switch("other", new=True)
        self.wp("backlog", "add", "--priority", "P1", "--title", "there")
        self.slice("there")
        self.commit("feat: there")
        self.switch("main")
        self.wp("backlog", "add", "--priority", "P1", "--title", "here")
        self.assertEqual(records.backlog_rows(self.project)[-1]["id"], "B-002")
        self.assertEqual(self.slice("here"), "S-002")

    def test_a_branch_of_a_project_with_ranges_takes_one_by_itself(self):
        self.wp("ids", "200")
        self.slice("a")
        self.commit("feat: a")
        self.project.session.unlink()  # a new clone
        self.assertEqual(self.slice("on main"), "S-201")
        self.switch("work", new=True)
        with mock.patch.object(records.random, "choice", side_effect=lambda free: free[1]):
            self.assertEqual(self.slice("b"), "S-300")
        self.assertEqual(self.ledger()["ids_from"], 300)
        self.wp("ids", "off")
        self.assertEqual(self.slice("c"), "S-301")
        self.assertFalse(self.ledger()["ids_from"])


class AfterDoneTest(BranchBase):
    def test_a_commit_in_the_middle_of_a_slice_keeps_its_review(self):
        self.full("security")
        self.wp("slice", "new", "--title", "t", "--criterion", "c", "--touches", "auth", "--check", f"unit: {CHECK}", "--start")
        self.wp("next")
        (self.root / "app.py").write_text("print('new')\n")
        self.report("S-001-1")
        self.wp("next")
        self.review("S-001", "security", "CLEAR")
        self.wp("next")
        for i in range(60):  # more records than a review carries over
            store.event(self.project, "concept", text=str(i))
        self.commit("feat: part one")
        self.assertIn("every step and check is done", self.wp("next"))
        self.assertIn("no change since", self.wp("diff", "S-001", "--since-review", "security"))

    def test_a_small_finding_is_fixed_in_the_same_slice(self):
        self.full("security")
        self.wp("slice", "new", "--title", "t", "--criterion", "c", "--touches", "auth", "--check", f"unit: {CHECK}", "--start")
        self.wp("next")
        self.assertIn("is not done yet", self.run_wp("next", "--fix", "x")[1])
        (self.root / "app.py").write_text("print('new')\n")
        self.report("S-001-1")
        self.wp("next")
        self.review("S-001", "security", "CLEAR")
        path = self.project.wp / "reviews" / "S-001-security.md"
        path.write_text(path.read_text().replace("## Findings\n", "## Findings\n1. P1 limits: app.py:1, no limit, add one\n", 1))
        self.assertIn("next --fix", self.wp("next"))
        out = self.wp("next", "--fix", "add a limit")
        self.assertIn("builder/fix", out)
        task = (self.project.wp / "tasks" / "S-001-3.md").read_text()
        self.assertIn("add a limit", task)
        self.assertIn("reviews/S-001-security.md", task)
        (self.root / "app.py").write_text("print('limit')\n")
        self.report("S-001-3")
        self.assertIn("every step and check is done", self.wp("next"))  # the review carries over a small fix
        self.assertNotIn("sent the work back", self.wp("feedback", "--print"))
        self.wp("slice", "done")
        self.assertIn("no slice is active", self.run_wp("next", "--fix", "x")[1])

    def test_a_reader_that_leaves_does_not_stop_the_work(self):
        self.slice("t", done=False)
        cli = Path(hook.__file__).with_name("wolfpack.py")
        read, write = os.pipe()
        os.close(read)
        run = subprocess.run([sys.executable, "-u", str(cli), "--project", str(self.root), "slice", "done", "S-001", "--commit"],
                             stdout=write, stderr=subprocess.PIPE, text=True)
        os.close(write)
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        self.assertIsNone(self.ledger()["active_slice"])
        self.assertIn("Slice S-001", self.out("log", "-1", "--format=%b"))


if __name__ == "__main__":
    unittest.main()
