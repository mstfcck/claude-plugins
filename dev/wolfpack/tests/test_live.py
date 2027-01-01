"""The live view: the same snapshot as text for the chat and as a page that only its link opens."""
import json
import re
import sys
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_hooks import hook, needs_git  # noqa: E402
from test_next import CHECK, NextBase  # noqa: E402
from wplib import live, store  # noqa: E402


@needs_git
class SnapshotTest(NextBase):
    def setUp(self):
        super().setUp()
        self.wp("slice", "new", "--title", "Password <b>reset</b>", "--criterion", "c", "--check", f"unit: {CHECK}", "--start")
        self.wp("next")

    def run_rec(self, run, **extra):
        store.append_jsonl(self.project.state / "runs.jsonl", {
            "role": "builder", "run": run, "task": "S-001-1", "mode": "code", "model": "claude-sonnet-5-6", "calls": 4,
            "input": 0, "cache_read": 0, "cache_write": 0, "output": 100_000, "peak_context": 64_000, **extra})

    def contents(self):
        return {p: p.read_bytes() for p in self.project.wp.rglob("*") if p.is_file()}

    def test_it_shows_the_steps_and_the_agents_and_changes_nothing(self):
        with store.ledger_tx(self.project) as ledger:
            ledger["running"] = {"S-001-1": {"slice": "S-001", "t": time.time() - 64},
                                 "S-001-9": {"slice": "S-001", "t": time.time() - live.RUNNING_TTL - 1}}  # lost
        before = self.contents()
        s = live.snapshot(self.project)
        self.assertEqual([(a["role"], a["mode"], a["task"]) for a in s["agents"]], [("builder", "code", "S-001-1")])
        self.assertEqual(s["slices"][0]["steps"][0]["state"], "running")
        out = live.text(s)
        for part in ("**Agents at work:** 1", "| builder code | S-001-1 | 1m 4s |", "S-001 Password", "| builder code | ● running |",
                     "○ unit (not run yet)"):
            self.assertIn(part, out)
        self.assertEqual(self.contents(), before)

    def test_a_check_is_passed_only_for_the_current_code(self):
        (self.root / "app.py").write_text("good\n")
        self.wp("check")
        state = live.snapshot(self.project)["slices"][0]["checks"][0]["state"]
        self.assertEqual(state, "passed")
        (self.root / "app.py").write_text("good\n# changed\n")
        self.assertEqual(live.snapshot(self.project)["slices"][0]["checks"][0]["state"], "stale")
        self.assertIn("unit (code changed since)", self.wp("live"))

    def test_a_cumulative_run_counts_once_and_the_cost_is_estimated(self):
        self.run_rec("a", output=1000)
        self.run_rec("a")
        self.run_rec("b", model="another-model")
        role = live.snapshot(self.project)["roles"][0]
        self.assertEqual((role["name"], role["runs"], role["output"], role["assumed"]), ("builder · code", 2, 200_000, True))
        self.assertIn("about $2.00", self.wp("live"))

    def test_a_question_stands_first(self):
        self.wp("slice", "await", "Which mail service?")
        out = self.wp("live")
        self.assertIn("> **S-001 waits for you:** Which mail service?", out)
        self.assertLess(out.index("Which mail"), out.index("Agents at work"))

    def test_the_data_for_the_pane_has_the_declared_fields(self):
        self.run_rec("a")
        data = json.loads(self.wp("live", "--json"))
        types = (live.PAGE.parents[2] / "types" / "index.d.ts").read_text(encoding="utf-8")
        for part in (data, data["slices"][0], data["slices"][0]["steps"][0], data["slices"][0]["checks"][0]):
            self.assertTrue({"project", "title", "role", "name"} & set(part))
        declared = re.search(r"export type Snapshot = \{(.*?)\n\}", types, re.S).group(1)
        self.assertLessEqual(set(re.findall(r"^  (\w+):", declared, re.M)), set(data))
        declared = re.search(r"export type Slice = \{(.*?)\n\}", types, re.S).group(1)
        self.assertLessEqual(set(re.findall(r"^  (\w+):", declared, re.M)), set(data["slices"][0]))
        for name, states in (("StepState", live.STATES), ("CheckState", live.CHECKS)):
            line = re.search(rf"export type {name} = (.*)", types).group(1)
            self.assertEqual(set(re.findall(r"'(\w+)'", line)), set(states))

    def test_text_of_the_project_cannot_add_markup(self):
        self.wp("slice", "await", "Pick | one\n\n# [here](http://x) <img>")
        out = self.wp("live")
        self.assertIn(r"Pick \| one \# \[here\](http://x) \<img\>", out)
        self.assertIn(r"Password \<b\>reset\</b\>", out)

    def test_a_worktree_has_the_name_of_its_project(self):
        self.assertEqual(live.name_of(Path("/w/shop/.claude/worktrees/bridge-1")), "shop")
        self.assertEqual(live.name_of(Path("/w/shop")), "shop")

    def test_the_time_limit_is_the_one_of_the_hooks(self):
        self.assertEqual(live.RUNNING_TTL, hook.RUNNING_TTL)

    def test_every_state_has_a_word_on_the_page(self):
        page = live.PAGE.read_text(encoding="utf-8")
        for state in (*live.STATES, *live.CHECKS):
            self.assertRegex(page, rf"\b{state}: \[")
        self.assertNotIn("innerHTML", page)  # titles and questions come from the project


class PageTest(NextBase):
    def get(self, url, method="GET"):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, method=method), timeout=5) as r:
                return r.status, r.read().decode(), r.headers
        except urllib.error.HTTPError as exc:
            with exc:
                return exc.code, exc.read().decode(), exc.headers

    def serve(self):
        server = live.Server(self.project, "127.0.0.1", 0, "secret")
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02})
        thread.start()
        self.addCleanup(lambda: (server.shutdown(), thread.join(), server.server_close()))
        return server, f"http://127.0.0.1:{server.server_port}"

    def test_only_the_link_with_the_key_opens_it(self):
        _, base = self.serve()
        for path in ("/", "/data", "/ping", "/?key=wrong", "/data?key="):
            status, body, _ = self.get(base + path)
            self.assertEqual(status, 403, path)
            self.assertNotIn("secret", body)
        self.assertEqual(self.get(base + "/stop?key=wrong", "POST")[0], 403)
        status, body, headers = self.get(base + "/?key=secret")
        self.assertEqual(status, 200)
        self.assertIn("<title>Wolfpack</title>", body)
        self.assertIn("default-src 'none'", headers["Content-Security-Policy"])
        self.assertEqual(json.loads(self.get(base + "/data?key=secret")[1])["project"], self.project.root.name)
        self.assertEqual(self.get(base + "/../ledger.json?key=secret")[0], 404)

    def test_a_record_that_cannot_be_read_is_an_error_not_the_end(self):
        server, base = self.serve()
        real, live.snapshot = live.snapshot, lambda project: {}["x"]
        try:
            self.assertEqual(self.get(base + "/data?key=secret")[0], 503)
        finally:
            live.snapshot = real
        self.assertEqual(self.get(base + "/data?key=secret")[0], 200)

    def test_it_ends_when_nobody_looks(self):
        server = live.Server(self.project, "127.0.0.1", 0, "secret")
        self.addCleanup(server.server_close)
        server.asked -= live.IDLE + 1
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
        thread.start()
        thread.join(5)
        self.assertFalse(thread.is_alive())

    def test_page_starts_once_keeps_its_link_and_stops(self):
        self.addCleanup(live.stop, self.project)
        first = self.wp("live", "--page")
        link = next(w for w in first.split() if w.startswith("http://127.0.0.1:"))
        self.assertEqual(self.get(link)[0], 200)
        self.assertIn(f"open already: {link}", self.wp("live", "--page"))
        self.assertEqual((self.project.state / "logs" / "live.json").stat().st_mode & 0o077, 0)
        self.assertIn("is stopped", self.wp("live", "--stop"))
        self.assertIn("no page", self.wp("live", "--stop"))
        self.assertEqual(live._read_state(self.project)["key"], link.split("key=")[1])


if __name__ == "__main__":
    unittest.main()
