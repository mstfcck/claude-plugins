"""Run statistics: tokens and cache per role, read from transcripts by the Stop hooks."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_hooks import HookBase, hook  # noqa: E402
from wplib import runs  # noqa: E402


def assistant(mid, usage, content=(), model="claude-sonnet-5-5"):
    return {"type": "assistant", "message": {"id": mid, "model": model, "usage": usage, "content": list(content)}}


def usage(inp, out, read=0, write=0):
    return {"input_tokens": inp, "output_tokens": out, "cache_read_input_tokens": read,
            "cache_creation_input_tokens": write}


class RunsTest(HookBase):
    def setUp(self):
        super().setUp()
        self.wp("init")

    def transcript(self, name, lines):
        path = Path(self.tmp.name) / name
        path.write_text("\n".join(json.dumps(l) for l in lines) + "\n", encoding="utf-8")
        return str(path)

    def test_parse_counts_each_message_once(self):
        path = self.transcript("t.jsonl", [
            {"type": "user", "message": {"content": "go"}},
            assistant("m1", usage(10, 1, read=0, write=3000), [{"type": "text", "text": "a"}]),
            assistant("m1", usage(10, 50, read=0, write=3000), [{"type": "tool_use", "name": "Skill",
                                                                 "input": {"skill": "wolfpack"}}]),
            assistant("m2", usage(5, 20, read=3000, write=100),
                      [{"type": "tool_use", "name": "Read", "input": {"file_path": ".wolfpack/tasks/S-001-1.md"}}]),
            "not json",
        ])
        t = runs.parse(path)
        self.assertEqual(t["calls"], 2)
        self.assertEqual((t["input"], t["output"], t["cache_read"], t["cache_write"]), (15, 70, 3000, 3100))
        self.assertEqual(t["first_context"], 3010)
        self.assertEqual(t["first_cache_read"], 0)
        self.assertEqual(t["peak_context"], 3105)
        self.assertTrue(t["router_loaded"])
        self.assertEqual(t["reads"], [".wolfpack/tasks/S-001-1.md"])
        self.assertEqual(t["model"], "claude-sonnet-5-5")

    def test_only_the_long_calls_of_haiku_cost_more(self):
        calls = [usage(20_000, 1000, read=80_000), usage(1, 1000, read=80_000, write=20_000)]  # at, over the limit
        for model, long_usd in (("claude-haiku-5-5", 5 * 0.0038001), ("claude-sonnet-5-6", 0.068002)):
            path = self.transcript("t.jsonl", [assistant(f"m{i}", u, model=model) for i, u in enumerate(calls)])
            t = runs.parse(path)
            self.assertEqual(t["long"], {"input": 1, "output": 1000, "cache_read": 80_000, "cache_write": 20_000})
            runs.record(self.project, "scout", path, model)
            rec = json.loads((self.project.state / "runs.jsonl").read_text(encoding="utf-8").splitlines()[-1])
            short_usd = {"claude-haiku-5-5": 0.0033, "claude-sonnet-5-6": 0.058}[model]
            self.assertAlmostEqual(runs.cost(rec)[0], short_usd + long_usd, msg=model)

    def test_a_run_without_long_calls_records_none(self):
        self.assertNotIn("long", runs.parse(self.transcript("t.jsonl", [assistant("m", usage(100_000, 5))])))

    def test_unreadable_transcript_records_nothing(self):
        self.assertIsNone(runs.record(self.project, "lead", str(Path(self.tmp.name) / "none.jsonl"), "s1"))
        self.assertFalse((self.project.state / "runs.jsonl").exists())

    def test_hooks_record_lead_and_agents_and_stats_keep_the_last_record(self):
        lead = self.transcript("lead.jsonl", [assistant("a", usage(100, 10, write=5000))])
        hook.on_stop({"session_id": "s1", "transcript_path": lead})
        lead = self.transcript("lead.jsonl", [assistant("a", usage(100, 10, write=5000)),
                                              assistant("b", usage(20, 30, read=5000))])
        hook.on_stop({"session_id": "s1", "transcript_path": lead})  # same session: cumulative
        for i, read in enumerate((0, 1800)):
            agent = self.transcript(f"v{i}.jsonl", [assistant("x", usage(30, 5, read=read, write=2000 - read))])
            hook.on_subagent_stop({"agent_type": "wolfpack:verifier", "agent_id": f"v{i}",
                                   "agent_transcript_path": agent, "last_assistant_message": "", "stop_hook_active": True})
        s = runs.summary(self.project)
        self.assertEqual(s["lead"]["runs"], 1)
        self.assertEqual(s["lead"]["output"], 40)
        self.assertEqual(s["lead"]["peak_context"], 5100)
        self.assertEqual(s["verifier"]["runs"], 2)
        self.assertEqual(s["verifier"]["first_cache_read"], [0, 1800])
        out = self.wp("stats")
        self.assertIn("verifier", out)
        self.assertIn("1800", out)
        self.assertIn("router loaded in 0 of 1 lead sessions", out)

    def test_a_large_lead_context_is_named_once_per_session(self):
        small = self.transcript("s.jsonl", [assistant("a", usage(10, 1, read=70_000))])
        self.assertIsNone(hook.on_stop({"session_id": "s1", "transcript_path": small}))
        big = self.transcript("b.jsonl", [assistant("a", usage(10, 1, read=85_000))])
        out = hook.on_stop({"session_id": "s1", "transcript_path": big})
        self.assertIn("about 85k tokens", out["systemMessage"])
        self.assertIn("new thread", out["systemMessage"])
        self.assertIsNone(hook.on_stop({"session_id": "s1", "transcript_path": big}))
        self.assertIn("systemMessage", hook.on_stop({"session_id": "s2", "transcript_path": big}))

    def test_a_broken_record_never_breaks_the_stop_hook(self):
        (self.project.state / "runs.jsonl").mkdir()  # appending fails
        lead = self.transcript("lead.jsonl", [assistant("a", usage(1, 1))])
        self.assertIsNone(hook.on_stop({"session_id": "s1", "transcript_path": lead}))
        issues = self.project.issues.read_text()
        self.assertIn("runs", issues)


if __name__ == "__main__":
    unittest.main()
