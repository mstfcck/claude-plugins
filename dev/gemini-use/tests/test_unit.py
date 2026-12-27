"""Comprehensive unit & integration tests for Gemini Use Claude Code plugin."""

from __future__ import annotations

import asyncio
import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from support import PLUGIN_ROOT

from mcp_server.output import OutputFolder, slugify
from mcp_server.server import create_server
from mock_browser import SAMPLE_PNG_B64, MockBrowser, MockPage


class TestPluginStructureAndSchemas(unittest.TestCase):
    def test_plugin_manifest_valid(self) -> None:
        manifest_path = PLUGIN_ROOT / ".claude-plugin" / "plugin.json"
        self.assertTrue(manifest_path.is_file())
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        for key in ("name", "version", "description"):
            self.assertIn(key, data)
            self.assertTrue(data[key])
        self.assertEqual(data["name"], "gemini-use")

    def test_mcp_json_valid(self) -> None:
        mcp_path = PLUGIN_ROOT / ".mcp.json"
        self.assertTrue(mcp_path.is_file())
        data = json.loads(mcp_path.read_text(encoding="utf-8"))
        srv = data["mcpServers"]["gemini-use"]
        self.assertIn("${CLAUDE_PLUGIN_ROOT}/mcp_server/launcher.py", srv["args"][0])

    def test_skill_and_commands_have_frontmatter(self) -> None:
        skill = PLUGIN_ROOT / "skills" / "gemini-use" / "SKILL.md"
        self.assertTrue(skill.is_file())
        content = skill.read_text(encoding="utf-8")
        self.assertTrue(content.startswith("---"))
        self.assertIn("name: gemini-use", content)
        cmd_files = list((PLUGIN_ROOT / "commands").glob("*.md"))
        self.assertGreaterEqual(len(cmd_files), 6)
        for cf in cmd_files:
            txt = cf.read_text(encoding="utf-8")
            self.assertTrue(txt.startswith("---"), f"Missing frontmatter in {cf.name}")
            self.assertIn("description:", txt)

    def test_all_tool_schemas_valid_json_schema(self) -> None:
        try:
            from jsonschema import Draft202012Validator
        except ImportError:
            Draft202012Validator = None
        server = create_server(mock_browser=MockBrowser())
        self.assertEqual(len(server.tools), 27)
        for name, tool in server.tools.items():
            self.assertEqual(tool.input_schema.get("type"), "object", f"{name} root must be object")
            if Draft202012Validator is not None:
                Draft202012Validator.check_schema(tool.input_schema)


class TestOutputFolder(unittest.TestCase):
    def test_files_go_to_the_project_and_stay_out_of_git(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": tmp}):
            os.environ.pop("GEMINI_DOWNLOAD_DIR", None)
            root = Path(tmp) / ".gemini-use"
            out = OutputFolder()
            self.assertFalse(root.exists())  # nothing is made before the first file
            self.assertEqual(out.save("image", "A", ".png", b"1").parent, root / "images")
            self.assertEqual((root / ".gitignore").read_text(encoding="utf-8"), "*\n")
            (root / ".gitignore").unlink()  # the user wants these files in git
            out.save("image", "B", ".png", b"1")
            self.assertFalse((root / ".gitignore").exists())
            self.assertEqual(out.save_as("docs/a.md", b"1"), Path(tmp).resolve() / "docs" / "a.md")

    def test_titles_become_safe_names(self) -> None:
        self.assertEqual(slugify("Galata Kulesi’nin Işığı: ../Çığ?"), "galata-kulesi-nin-isigi-cig")
        self.assertEqual(slugify("../.."), "gemini")
        self.assertEqual(slugify("東京タワー"), "東京タワー")


class TestMCPProtocolAndAllTools(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        os.environ["GEMINI_POLL_INTERVAL"] = "0.01"
        self.tmpdir = tempfile.TemporaryDirectory()
        self.mock_browser = MockBrowser()
        self.server = create_server(download_dir=self.tmpdir.name, mock_browser=self.mock_browser)

    async def asyncTearDown(self) -> None:
        self.tmpdir.cleanup()

    async def _call(self, tool_name: str, arguments: dict | None = None) -> tuple[bool, dict | str]:
        resp = await self.server.handle_message(
            {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool_name, "arguments": arguments or {}}}
        )
        assert resp is not None
        res = resp["result"]
        text = res["content"][0]["text"]
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            parsed = text
        return res["isError"], parsed

    async def test_handshake_and_error_handling(self) -> None:
        init = await self.server.handle_message(
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}}
        )
        self.assertEqual(init["result"]["protocolVersion"], "2025-03-26")
        self.assertIsNone(await self.server.handle_message({"jsonrpc": "2.0", "method": "notifications/initialized"}))
        self.assertEqual((await self.server.handle_message({"jsonrpc": "2.0", "id": 2, "method": "ping"}))["result"], {})
        self.assertEqual((await self.server.handle_message({"jsonrpc": "2.0", "id": 3, "method": "nope"}))["error"]["code"], -32601)
        self.assertEqual((await self.server.handle_message({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "ghost"}}))["error"]["code"], -32602)
        is_err, msg = await self._call("gemini_ask", {})
        self.assertTrue(is_err)
        self.assertIn("Missing required parameter: 'prompt'", msg)
        is_err, msg = await self._call("gemini_select_tool", {"tool": "invalid_mode"})
        self.assertTrue(is_err)
        self.assertIn("must be one of", msg)

    async def test_status_open_model_and_chat(self) -> None:
        err, data = await self._call("gemini_status")
        self.assertFalse(err)
        self.assertEqual(data["current_model"], "Neon High")

        err, data = await self._call("gemini_select_model", {"list_only": True})
        self.assertFalse(err)
        self.assertIn("For daily use Pro", data["available_models"])
        self.assertNotIn("unavailable_models", data)

        err, data = await self._call("gemini_select_model", {"model": "Pro"})
        self.assertFalse(err)
        self.assertEqual(data["selected_model"], "Pro")

        err, data = await self._call("gemini_open", {"new_chat": True, "temporary": True})
        self.assertFalse(err)
        self.assertTrue(data["temporary"])

        err, data = await self._call("gemini_ask", {"prompt": "Write a hello script", "model": "Thinking", "tool_mode": "search_google"})
        self.assertFalse(err)
        self.assertEqual(data["status"], "COMPLETED")
        self.assertEqual(data["code_blocks_count"], 1)

        err, read_all = await self._call("gemini_read_response", {"all_messages": True})
        self.assertFalse(err)
        self.assertEqual(read_all["message_count"], 2)

        err, dl_code = await self._call("gemini_response_action", {"action": "download_code"})
        self.assertFalse(err)
        self.assertEqual(dl_code["saved_count"], 1)
        self.assertTrue(Path(dl_code["files"][0]).is_file())

        err, stop_res = await self._call("gemini_stop_generation")
        self.assertFalse(err)
        self.assertFalse(stop_res["stopped"])

    async def test_uploads_drive_and_more_uploads(self) -> None:
        sample_file = Path(self.tmpdir.name) / "notes.txt"
        sample_file.write_text("hello gemini", encoding="utf-8")

        err, up = await self._call("gemini_upload_files", {"file_paths": [str(sample_file)]})
        self.assertFalse(err)
        self.assertEqual(up["count"], 1)

        err, drv = await self._call("gemini_add_from_drive", {"query": "Quarterly Report", "select_first": True})
        self.assertFalse(err)
        self.assertTrue(drv["selected"])

        err, more = await self._call("gemini_more_uploads", {})
        self.assertFalse(err)
        self.assertIn("GitHub", more["visible_options"])

        err, more_click = await self._call("gemini_more_uploads", {"option": "Import code"})
        self.assertFalse(err)
        self.assertEqual(more_click["selected_option"], "Import code")

    async def test_deep_research_lifecycle(self) -> None:
        err, start = await self._call("gemini_deep_research", {"action": "start", "topic": "Agentic Harness", "auto_approve": False})
        self.assertFalse(err)
        self.assertEqual(start["phase"], "AWAITING_APPROVAL")

        err, st1 = await self._call("gemini_deep_research", {"action": "status"})
        self.assertFalse(err)
        self.assertEqual(st1["phase"], "AWAITING_APPROVAL")

        err, appr = await self._call("gemini_deep_research", {"action": "approve"})
        self.assertFalse(err)
        self.assertEqual(appr["phase"], "RESEARCHING")

        err, st2 = await self._call("gemini_deep_research", {"action": "status"})
        self.assertFalse(err)
        self.assertEqual(st2["phase"], "COMPLETED")
        self.assertIn("Complete verified findings.", Path(st2["saved_to"]).read_text(encoding="utf-8"))
        self.assertNotIn("Complete verified findings.", json.dumps(st2))  # only the file has the text

        err, exp = await self._call("gemini_deep_research", {"action": "export_docs"})
        self.assertFalse(err)
        self.assertTrue(exp["exported"])

    async def test_canvas_and_media_downloads(self) -> None:
        err, ask_canvas = await self._call("gemini_ask", {"prompt": "Build a dashboard", "tool_mode": "canvas"})
        self.assertFalse(err)
        self.assertTrue(ask_canvas["canvas_open"])

        canvas_out = Path(self.tmpdir.name) / "canvas_app.html"
        err, canvas_res = await self._call("gemini_canvas", {"action": "read", "save_path": str(canvas_out)})
        self.assertFalse(err)
        self.assertTrue(canvas_out.is_file())
        self.assertIn("Canvas Output: Build a dashboard", canvas_out.read_text(encoding="utf-8"))

        err, _ = await self._call("gemini_ask", {"prompt": "Minimalist blueprint logo", "tool_mode": "create_image", "wait_for_completion": True})
        self.assertFalse(err)
        err, dl = await self._call("gemini_media", {"action": "download_latest"})
        self.assertFalse(err)
        self.assertEqual(dl["downloaded_count"], 1)
        self.assertTrue(Path(dl["files"][0]["path"]).is_file())

        for act in ("open_library", "open_images", "open_videos"):
            err, _ = await self._call("gemini_media", {"action": act})
            self.assertFalse(err)

    async def test_media_that_the_page_cannot_read_is_fetched_from_google_only(self) -> None:
        page = self.mock_browser.contexts[0].pages[0]
        url = "https://contribution.usercontent.google.com/download?c=1"
        page.generated_media = [{"kind": "video", "src": url}]
        _, dl = await self._call("gemini_media", {"action": "download_latest"})
        self.assertEqual(dl["files"][0]["mime"], "video/mp4")
        self.assertEqual(Path(dl["files"][0]["path"]).read_bytes(), b"video-bytes")

        for src in ("https://example.com/a.mp4", "https://evilgoogle.com/a.mp4", "http://x.google.com/a.mp4", "blob:https://gemini.google.com/1"):
            page.generated_media = [{"kind": "video", "src": src}]
            _, dl = await self._call("gemini_media", {"action": "download_latest"})
            self.assertEqual((dl["downloaded_count"], dl["failed"]), (0, ["video"]), src)
        self.assertEqual(page.context.fetched, [url])

        page.generated_media = []
        page.answer_pending = True
        _, dl = await self._call("gemini_media", {"action": "download_latest"})
        self.assertIn("still generating", dl["note"])

    async def test_an_empty_answer_is_not_complete(self) -> None:
        page = self.mock_browser.contexts[0].pages[0]
        page.answer_pending = True
        _, data = await self._call("gemini_read_response")
        self.assertEqual(data["status"], "GENERATING")
        _, data = await self._call("gemini_deep_research", {"action": "status"})
        self.assertEqual(data["phase"], "PLANNING")
        page.deep_research_approved = True
        _, data = await self._call("gemini_deep_research", {"action": "status"})
        self.assertEqual(data["phase"], "RESEARCHING")

    async def test_the_research_report_is_read_from_the_panel(self) -> None:
        page = self.mock_browser.contexts[0].pages[0]
        page.responses, page.deep_research_approved = ["I've completed your research."], True
        page.research_report = {"markdown": "# Title\n\nText", "sources": ["https://example.com/a"]}
        _, data = await self._call("gemini_deep_research", {"action": "status"})  # opens the closed panel
        self.assertEqual((data["phase"], data["headings"], data["source_count"]), ("COMPLETED", ["Title"], 1))
        saved = Path(data["saved_to"])
        self.assertEqual(saved.parent, Path(self.tmpdir.name).resolve() / "research")
        self.assertTrue(saved.name.endswith("-title.md"))
        self.assertIn("- <https://example.com/a>", saved.read_text(encoding="utf-8"))
        _, again = await self._call("gemini_deep_research", {"action": "status"})  # polling makes no copies
        self.assertEqual((again["saved_to"], len(list(saved.parent.iterdir()))), (str(saved), 1))

    async def test_each_kind_has_its_own_folder(self) -> None:
        page = self.mock_browser.contexts[0].pages[0]
        page._title = "Quiet Light Song - Google Gemini"
        root = Path(self.tmpdir.name).resolve()
        for kind, folder in (("image", "images"), ("video", "videos"), ("music", "music")):
            page.generated_media = [{"kind": kind, "mime": "video/mp4", "b64": "YQ=="}, {"kind": kind, "mime": "video/mp4", "b64": "Yg=="}]
            _, dl = await self._call("gemini_media", {"action": "download_latest"})
            paths = [Path(f["path"]) for f in dl["files"]]
            self.assertEqual({p.parent for p in paths}, {root / folder})
            self.assertTrue(paths[0].name.endswith("-quiet-light-song.mp4") and paths[1].name.endswith("-quiet-light-song-2.mp4"))
        page.canvas_open, page.canvas_content = True, "<html></html>"
        _, canvas = await self._call("gemini_canvas", {"action": "save"})
        self.assertEqual((Path(canvas["saved_to"]).parent, Path(canvas["saved_to"]).suffix), (root / "canvas", ".html"))
        self.assertNotIn("saved_to", (await self._call("gemini_canvas", {"action": "read"}))[1])
        page.canvas = {"content": "print(1)", "language": "python", "title": "My Tool"}
        _, canvas = await self._call("gemini_canvas", {"action": "save"})
        self.assertTrue(canvas["saved_to"].endswith("-my-tool.py"))
        page.canvas = {"error": "could not be read in full"}  # no file rather than half of the code
        self.assertTrue((await self._call("gemini_canvas", {"action": "save"}))[0])
        page.code_blocks = [{"index": 0, "language": "python", "content": "1"}]
        _, code = await self._call("gemini_response_action", {"action": "download_code"})
        self.assertEqual(Path(code["files"][0]).parent, root / "code")
        _, shot = await self._call("browser_screenshot", {})
        self.assertEqual(Path(shot["path"]).parent, root / "screenshots")

    async def _finished_job(self, job_id: str) -> dict:
        for _ in range(300):
            _, data = await self._call("gemini_jobs")
            job = next(j for j in data["jobs"] if j["id"] == job_id)
            if job["status"] != "RUNNING":
                return job
            await asyncio.sleep(0.01)
        self.fail("The job did not end")

    async def test_media_and_research_run_in_the_background(self) -> None:
        context = self.mock_browser.contexts[0]
        err, image = await self._call("gemini_ask", {"prompt": "A blue logo", "tool_mode": "create_image"})
        self.assertFalse(err, image)
        _, research = await self._call("gemini_deep_research", {"action": "start", "topic": "Towers"})
        self.assertEqual((image["status"], research["status"]), ("RUNNING", "RUNNING"))
        self.assertEqual(len(context.pages), 3)
        _, answer = await self._call("gemini_ask", {"prompt": "Hello"})  # the shared tab is free meanwhile
        self.assertIn("Answer to: Hello", answer["response"])
        self.assertEqual(context.pages[0].user_queries, ["Hello"])

        image, research = await self._finished_job(image["id"]), await self._finished_job(research["id"])
        self.assertEqual(Path(image["files"][0]["path"]).parent.name, "images")
        self.assertEqual(Path(research["saved_to"]).parent.name, "research")
        await asyncio.sleep(0.02)
        self.assertEqual(len(context.pages), 1)  # the job tabs are closed
        note = json.loads((Path(self.tmpdir.name) / "jobs" / f"{image['id']}.json").read_text(encoding="utf-8"))
        self.assertEqual(note["status"], "COMPLETED")

    async def test_a_job_without_a_result_fails_and_keeps_its_tab(self) -> None:
        context = self.mock_browser.contexts[0]
        with mock.patch.object(MockPage, "_submit_prompt", lambda page: page.responses.append("I cannot do that.")):
            _, job = await self._call("gemini_ask", {"prompt": "A logo", "tool_mode": "create_image"})
        job = await self._finished_job(job["id"])
        self.assertEqual(job["status"], "FAILED")
        self.assertIn("I cannot do that.", job["error"])
        self.assertEqual(len(context.pages), 2)

    async def test_an_error_answer_ends_a_job_at_once(self) -> None:
        text = "I seem to be encountering an error. Can I try something else for you?"
        with mock.patch.object(MockPage, "_submit_prompt", lambda page: page.responses.append(text)):
            for extra in ({"tool_mode": "create_video"}, {"wait_for_completion": False}):
                _, job = await self._call("gemini_ask", {"prompt": "A boat", **extra})
                job = await asyncio.wait_for(self._finished_job(job["id"]), 1)  # not after the usual 200 looks
                self.assertEqual(job["status"], "FAILED")
                self.assertIn("answered with an error", job["error"])
                self.assertNotIn("saved_to", job)

    async def test_running_jobs_are_reported_when_the_server_stops(self) -> None:
        context = self.mock_browser.contexts[0]
        context.pages[0].answer_pending = True
        _, job = await self._call("gemini_ask", {"prompt": "A logo", "tool_mode": "create_image"})
        for close in self.server._shutdown_callbacks:
            await close()
        note = json.loads((Path(self.tmpdir.name) / "jobs" / f"{job['id']}.json").read_text(encoding="utf-8"))
        self.assertEqual(note["status"], "STOPPED")

    async def test_long_answers_go_to_a_file(self) -> None:
        page = self.mock_browser.contexts[0].pages[0]
        page.responses = ["# Long\n\n" + "word " * 2000]
        _, data = await self._call("gemini_read_response")
        self.assertLess(len(json.dumps(data)), 1200)
        self.assertEqual(Path(data["saved_to"]).read_text(encoding="utf-8"), page.responses[0])
        page.responses = ["Short"]
        _, data = await self._call("gemini_read_response")
        self.assertEqual((data["response"], "saved_to" in data), ("Short", False))
        _, saved = await self._call("gemini_response_action", {"action": "save_answer"})
        self.assertEqual(Path(saved["saved_to"]).read_text(encoding="utf-8"), "Short")

    async def test_calls_for_the_shared_tab_take_turns_and_others_do_not_wait(self) -> None:
        order: list[str] = []
        release = asyncio.Event()

        async def slow() -> dict:
            order.append("slow starts")
            await release.wait()
            order.append("slow ends")
            return {}

        async def quick() -> dict:
            order.append("quick")
            return {}

        self.server.tools["gemini_status"].handler = lambda _args: slow()
        self.server.tools["gemini_list_chats"].handler = lambda _args: quick()
        first = asyncio.create_task(self._call("gemini_status"))
        second = asyncio.create_task(self._call("gemini_list_chats"))
        await asyncio.sleep(0.01)
        err, _ = await asyncio.wait_for(self._call("gemini_jobs"), 1)
        self.assertFalse(err)
        self.assertEqual(order, ["slow starts"])
        release.set()
        await asyncio.gather(first, second)
        self.assertEqual(order, ["slow starts", "slow ends", "quick"])

    async def test_a_google_block_page_stops_the_tools(self) -> None:
        context = self.mock_browser.contexts[0]
        await self._call("browser_tabs", {"action": "new", "url": "https://www.google.com/sorry/index?continue=x"})
        err, msg = await self._call("gemini_ask", {"prompt": "Hello"})
        self.assertTrue(err)
        self.assertIn("unusual traffic", msg)
        self.assertEqual(context.pages[0].user_queries, [])  # the other Gemini tab got nothing

    async def test_a_closed_sidebar_is_opened(self) -> None:
        page = self.mock_browser.contexts[0].pages[0]
        page.sidebar_closed = True
        await self._call("gemini_list_chats")
        self.assertFalse(page.sidebar_closed)

    async def test_an_upload_is_waited_for(self) -> None:
        page = self.mock_browser.contexts[0].pages[0]
        sample = Path(self.tmpdir.name) / "a.txt"
        sample.write_text("x", encoding="utf-8")
        page.uploads_in_progress = 5
        err, _ = await self._call("gemini_upload_files", {"file_paths": [str(sample)]})
        self.assertFalse(err)
        self.assertEqual(page.uploads_in_progress, 0)
        page.uploads_in_progress = 10_000
        err, msg = await self._call("gemini_upload_files", {"file_paths": [str(sample)]})
        self.assertTrue(err)
        self.assertIn("did not finish", msg)

    async def test_notebooks_scheduled_gems_and_chats(self) -> None:
        err, nbs = await self._call("gemini_notebooks", {"action": "list"})
        self.assertFalse(err)
        self.assertIn("AI Frameworks", [n["name"] for n in nbs["notebooks"]])

        err, opened = await self._call("gemini_notebooks", {"action": "open", "name": "Claude"})
        self.assertFalse(err)
        self.assertIn("claude", opened["url"])

        err, created = await self._call("gemini_notebooks", {"action": "create", "name": "New Research"})
        self.assertFalse(err)
        self.assertEqual(created["created_name"], "New Research")

        err, sched = await self._call("gemini_scheduled", {"action": "list"})
        self.assertFalse(err)
        self.assertIn("Daily AI Briefing", sched["items"][0]["text"])

        err, gems = await self._call("gemini_gems", {"action": "list"})
        self.assertFalse(err)
        self.assertEqual(len(gems["gems"]), 2)

        err, gem_open = await self._call("gemini_gems", {"action": "open", "name": "Code Reviewer"})
        self.assertFalse(err)
        self.assertIn("code-reviewer", gem_open["url"])

        err, chats = await self._call("gemini_list_chats", {"query": "Automation"})
        self.assertFalse(err)
        self.assertEqual(chats["count"], 1)

        err, chat_open = await self._call("gemini_open_chat", {"title": "Browser Automation Plugin"})
        self.assertFalse(err)
        self.assertIn("chat-1", chat_open["url"])

        err, sec = await self._call("gemini_navigate_section", {"section": "activity"})
        self.assertFalse(err)
        self.assertIn("activity", sec["url"])

    async def test_browser_automation_and_self_healing_snapshot(self) -> None:
        snap_img = Path(self.tmpdir.name) / "snap.png"
        err, snap = await self._call("browser_snapshot", {"max_elements": 20, "save_screenshot_path": str(snap_img)})
        self.assertFalse(err)
        self.assertEqual(len(snap["elements"]), 3)
        self.assertTrue(snap_img.is_file())

        err, click_idx = await self._call("browser_interact", {"action": "click", "snapshot_index": 2})
        self.assertFalse(err)
        self.assertEqual(click_idx["action"], "click")

        err, read_ext = await self._call("browser_open_and_read", {"url": "https://example.com/specs", "include_links": True})
        self.assertFalse(err)
        self.assertIn("https://example.com/specs", read_ext["text"])

        err, tabs_new = await self._call("browser_tabs", {"action": "new", "url": "https://github.com"})
        self.assertFalse(err)
        self.assertEqual(tabs_new["url"], "https://github.com")

        err, tabs_list = await self._call("browser_tabs", {"action": "list"})
        self.assertFalse(err)
        self.assertEqual(len(tabs_list["tabs"]), 2)

        err, tabs_close = await self._call("browser_tabs", {"action": "close", "url_contains": "github"})
        self.assertFalse(err)
        self.assertEqual(tabs_close["closed_url"], "https://github.com")

        err, _ = await self._call("browser_tabs", {"action": "close", "index": 0})
        self.assertFalse(err)
        err, tabs_list = await self._call("browser_tabs", {"action": "list"})
        self.assertEqual([t["url"] for t in tabs_list["tabs"]], ["about:blank"])  # never without a tab

        err, shot = await self._call("browser_screenshot", {"full_page": True})
        self.assertFalse(err)
        self.assertTrue(Path(shot["path"]).is_file())

    async def _signed_out(self) -> MockPage:
        page = self.mock_browser.contexts[0].pages[0]
        page.signed_in = False
        page.disabled_labels = {"Pro", "Upload files", "Add from Drive", "Create image", "Create video", "Canvas", "Deep research"}
        return page

    async def test_status_reports_the_sign_in(self) -> None:
        _, data = await self._call("gemini_status")
        self.assertIs(data["signed_in"], True)
        self.assertNotIn("note", data)

        page = await self._signed_out()
        err, data = await self._call("gemini_status")
        self.assertFalse(err)
        self.assertIs(data["signed_in"], False)
        self.assertIn("plain prompts", data["note"])

        page.dialog = "Before you continue to Google"
        _, data = await self._call("gemini_status")
        self.assertIn("Before you continue", data["blocking_dialog"])
        err, msg = await self._call("gemini_ask", {"prompt": "Hello"})
        self.assertTrue(err)
        self.assertIn("Before you continue", msg)
        self.assertEqual(page.user_queries, [])

    async def test_signed_out_plain_prompts_work_and_the_rest_explains_itself(self) -> None:
        page = await self._signed_out()
        err, data = await self._call("gemini_ask", {"prompt": "Hello"})
        self.assertFalse(err)
        self.assertIn("Answer to: Hello", data["response"])
        self.assertIs(data["signed_in"], False)

        sample = Path(self.tmpdir.name) / "a.txt"
        sample.write_text("x", encoding="utf-8")
        for extra in ({"model": "Pro"}, {"tool_mode": "create_image"}, {"files": [str(sample)]}):
            err, msg = await self._call("gemini_ask", {"prompt": "Again", **extra})
            self.assertTrue(err, extra)
            self.assertIn("Nobody is signed in", msg)
        self.assertEqual(page.user_queries, ["Hello"])  # nothing was sent with the wrong model or tool
        self.assertEqual(page.uploaded_files, [])

        _, data = await self._call("gemini_select_model", {"list_only": True})
        self.assertEqual(data["unavailable_models"], ["For daily use Pro"])
        self.assertNotIn("For daily use Pro", data["available_models"])

        await self._call("browser_tabs", {"action": "switch", "index": 0})  # the refused job left its own tab in front
        page.sidebar_chats = []
        _, data = await self._call("gemini_list_chats")
        self.assertEqual((data["count"], data["signed_in"]), (0, False))

    async def test_auto_is_used_unless_the_user_names_a_model(self) -> None:
        page = self.mock_browser.contexts[0].pages[0]
        page.available_models.append("Auto")
        ask = lambda **extra: self._call("gemini_ask", {"prompt": "Hello", **extra})  # noqa: E731
        self.assertEqual((await ask())[1]["model"], "Auto")
        self.assertEqual((await ask(model="Pro"))[1]["model"], "Pro")
        self.assertEqual((await ask())[1]["model"], "Auto")  # one prompt's model does not stay
        await self._call("gemini_select_model", {"model": "Pro"})
        self.assertEqual((await ask())[1]["model"], "Pro")
        await self._call("gemini_select_model", {"model": "Auto"})
        self.assertEqual((await ask())[1]["model"], "Auto")
        page.available_models.remove("Auto")
        page.current_model = "Fast"
        self.assertEqual((await ask(model="Fast"))[1]["model"], "Fast")

    async def test_a_refused_prompt_is_sent_once_more_with_auto(self) -> None:
        page = self.mock_browser.contexts[0].pages[0]
        send = MockPage._submit_prompt
        refusal = "I encountered an error doing what you asked. Could you try again?"

        def refuse_pro(p: MockPage) -> None:
            send(p)
            if p.current_model == "Pro":
                p.responses[-1] = refusal

        def refuse_all(p: MockPage) -> None:
            send(p)
            p.responses[-1] = refusal

        page.available_models.append("Auto")
        with mock.patch.object(MockPage, "_submit_prompt", refuse_pro):
            err, data = await self._call("gemini_ask", {"prompt": "Hello", "model": "Pro"})
        self.assertFalse(err)
        self.assertEqual((data["model"], data["refused_by"], page.user_queries), ("Auto", "Pro", ["Hello", "Hello"]))
        self.assertIn("Answer to: Hello", data["response"])
        self.assertIn("sent again with Auto", data["model_note"])

        page.user_queries.clear()
        with mock.patch.object(MockPage, "_submit_prompt", refuse_all):
            err, data = await self._call("gemini_ask", {"prompt": "Hello", "timeout_seconds": 1})
        self.assertEqual((data["response"], page.user_queries), (refusal, ["Hello"]))  # Auto itself: no second try

    async def test_the_prompt_stays_as_it_is_when_auto_takes_over(self) -> None:
        page = self.mock_browser.contexts[0].pages[0]
        page.available_models += ["Auto", "Carbon"]
        send = MockPage._submit_prompt

        def refuse(p: MockPage) -> None:
            send(p)
            if p.current_model != "Auto":
                p.responses[-1] = f"{p.current_model}: I encountered an error."

        with mock.patch.object(MockPage, "_submit_prompt", refuse):
            err, data = await self._call("gemini_ask", {"prompt": "Hello", "model": "Carbon", "wait_for_completion": True})
        self.assertFalse(err, data)
        self.assertEqual((data["model"], page.user_queries), ("Auto", ["Hello", "Hello"]))

    async def test_the_same_answer_twice_is_a_new_answer(self) -> None:
        for wait in (True, True, False, False):
            ask = self._call("gemini_ask", {"prompt": "Say OK", "wait_for_completion": wait, "timeout_seconds": 20})
            err, data = await asyncio.wait_for(ask, 5)  # it does not use up its time
            self.assertFalse(err, data)
            if not wait:
                data = await self._finished_job(data["id"])
            self.assertEqual(data["status"], "COMPLETED", data)

    async def test_an_old_answer_is_not_taken_for_the_new_one(self) -> None:
        page = self.mock_browser.contexts[0].pages[0]
        page.responses.append("The old answer")

        def silent(p: MockPage) -> None:
            p.typed_buffer = ""

        with mock.patch.object(MockPage, "_submit_prompt", silent):
            started = time.monotonic()
            await self._call("gemini_ask", {"prompt": "Hello", "timeout_seconds": 1})
        self.assertGreaterEqual(time.monotonic() - started, 1)

    async def test_a_thinking_level_is_chosen_with_a_model(self) -> None:
        page = self.mock_browser.contexts[0].pages[0]
        page.available_models += ["Auto", "Helium"]
        numbers = iter(range(9))  # each answer is a new one
        ask = lambda **extra: self._call("gemini_ask", {"prompt": f"Hello {next(numbers)}", **extra})  # noqa: E731
        for level, shown in (("high", "Helium High"), ("medium", "Helium Medium"), ("low", "Helium")):
            err, data = await ask(model="Helium", thinking_level=level)
            self.assertFalse(err, data)
            self.assertEqual(data["model"], shown)

        _, data = await self._call("gemini_select_model", {"model": "Helium", "thinking_level": "high"})
        self.assertEqual(data["selected_model"], "Helium High")
        page.thinking_level = "Low"  # somebody changed it in the window
        self.assertEqual((await ask())[1]["model"], "Helium High")  # the choice holds for the session
        opened = page.menus_opened
        await self._call("gemini_select_model", {"thinking_level": "high"})
        self.assertEqual(page.menus_opened - opened, 1)  # only for the model: the level is right already

    async def test_a_thinking_level_that_cannot_be_set_sends_nothing(self) -> None:
        page = self.mock_browser.contexts[0].pages[0]
        page.available_models += ["Auto", "Helium"]
        for model in ({}, {"model": "Auto"}):
            err, msg = await self._call("gemini_ask", {"prompt": "Hello", "thinking_level": "high", **model})
            self.assertTrue(err)
            self.assertIn("Auto sets the thinking level itself", msg)
        page.ignore_level_clicks = True
        err, msg = await self._call("gemini_ask", {"prompt": "Hello", "model": "Helium", "thinking_level": "high"})
        self.assertTrue(err)
        self.assertIn("did not switch to the thinking level", msg)
        page.thinking_levels = []
        err, msg = await self._call("gemini_ask", {"prompt": "Hello", "model": "Helium", "thinking_level": "high"})
        self.assertTrue(err)
        self.assertIn("does not offer this thinking level", msg)
        self.assertEqual(page.user_queries, [])
        self.assertFalse(page.model_menu_open)

    async def test_neon_and_carbon_are_waited_for_in_the_background(self) -> None:
        real_init, send = MockPage.__init__, MockPage._submit_prompt
        sent: list[str] = []

        def with_models(p: MockPage, *args: Any, **kwargs: Any) -> None:
            real_init(p, *args, **kwargs)
            p.available_models += ["Auto", "Carbon"]

        def silent(p: MockPage) -> None:
            sent.append(p.current_model)
            if p.current_model == "Auto":
                send(p)
            else:
                p.typed_buffer, p.generating = "", True

        patches = (mock.patch.object(MockPage, "__init__", with_models), mock.patch.object(MockPage, "_submit_prompt", silent))
        with patches[0], patches[1], mock.patch("mcp_server.gemini.NOT_STARTED_SECONDS", 0):
            err, job = await self._call("gemini_ask", {"prompt": "Hello", "model": "Carbon", "new_chat": True})
            self.assertFalse(err, job)
            self.assertEqual((job["kind"], job["status"], job["model"]), ("answer", "RUNNING", "Carbon"))
            await asyncio.sleep(0.3)
            self.assertEqual(sent, ["Carbon"])  # silence alone does not count as a refusal
            with mock.patch("mcp_server.gemini.SLOW_ANSWER_SECONDS", 0):
                job = await self._finished_job(job["id"])
        self.assertEqual((job["status"], job["model"], job["refused_by"], sent), ("COMPLETED", "Auto", "Carbon", ["Carbon", "Auto"]), job)

    async def test_the_fallback_goes_by_the_model_the_prompt_was_sent_with(self) -> None:
        page = self.mock_browser.contexts[0].pages[0]
        page.available_models.append("Auto")
        send = MockPage._submit_prompt
        sent: list[str] = []

        def refuse(p: MockPage) -> None:
            sent.append(p.current_model)
            send(p)
            if len(sent) == 1:
                p.responses[-1] = "I encountered an error."
                p.current_model = "Auto"  # the user picks another model in the window

        with mock.patch.object(MockPage, "_submit_prompt", refuse):
            err, data = await self._call("gemini_ask", {"prompt": "Hello", "model": "Pro"})
        self.assertFalse(err, data)
        self.assertEqual((sent, data["model"], data["refused_by"]), (["Pro", "Auto"], "Auto", "Pro"))

    async def test_aspect_ratio_and_format_are_chosen_and_kept_for_auto(self) -> None:
        context = self.mock_browser.contexts[0]
        real_init, send = MockPage.__init__, MockPage._submit_prompt
        sent: list[list[str]] = []

        def with_auto(p: MockPage, *args: Any, **kwargs: Any) -> None:
            real_init(p, *args, **kwargs)
            p.available_models.append("Auto")

        def submit(p: MockPage) -> None:
            send(p)
            sent.append(p.sent_image_options[-1])
            if p.current_model == "Pro":
                p.generated_media = []
                p.responses[-1] = "I encountered an error."
            else:
                p.generated_media = [{"kind": "image", "mime": "image/gif", "b64": SAMPLE_PNG_B64}]

        ask = {"prompt": "A boat", "tool_mode": "create_image"}
        with mock.patch.object(MockPage, "__init__", with_auto), mock.patch.object(MockPage, "_submit_prompt", submit):
            err, job = await self._call("gemini_ask", {**ask, "model": "Pro", "aspect_ratio": "16:9", "image_format": "gif"})
            self.assertFalse(err, job)
            job = await self._finished_job(job["id"])
            self.assertEqual((job["status"], sent), ("COMPLETED", [["16:9", "GIF"]] * 2), job)
            self.assertTrue(job["files"][0]["path"].endswith(".gif"))

            sent.clear()
            _, job = await self._call("gemini_ask", ask)
            await self._finished_job(job["id"])
            self.assertEqual(sent, [[]])  # not asked for: Gemini's own default stays

            def no_wide(p: MockPage, *args: Any, **kwargs: Any) -> None:
                with_auto(p, *args, **kwargs)
                p.image_options = [["1:1"], ["Image"]]

            sent.clear()
            with mock.patch.object(MockPage, "__init__", no_wide):
                err, msg = await self._call("gemini_ask", {**ask, "aspect_ratio": "16:9"})
            self.assertTrue(err)
            self.assertIn("It offers: ['1:1', 'Image']. Nothing was sent.", str(msg))
            self.assertEqual(sent, [])
        err, msg = await self._call("gemini_ask", {"prompt": "Hi", "aspect_ratio": "16:9"})
        self.assertTrue(err)
        self.assertIn("only with tool_mode create_image", str(msg))
        self.assertTrue(context.pages)

    async def test_a_refused_job_is_sent_once_more_with_auto(self) -> None:
        send = MockPage._submit_prompt
        sent: list[str] = []

        def refuse(models: tuple[str, ...]) -> Any:
            def submit(p: MockPage) -> None:
                sent.append(p.current_model)
                send(p)
                if p.current_model in models:
                    p.generated_media = []
                    p.responses[-1] = f"{p.current_model}: I encountered an error."
            return submit

        real_init = MockPage.__init__

        def with_auto(p: MockPage, *args: Any, **kwargs: Any) -> None:
            real_init(p, *args, **kwargs)
            p.available_models.append("Auto")

        for models, status in ((("Pro",), "COMPLETED"), (("Pro", "Auto"), "FAILED")):
            sent.clear()
            with mock.patch.object(MockPage, "__init__", with_auto), mock.patch.object(MockPage, "_submit_prompt", refuse(models)):
                err, job = await self._call("gemini_ask", {"prompt": "A boat", "tool_mode": "create_image", "model": "Pro"})
                self.assertFalse(err, job)
                job = await self._finished_job(job["id"])
            self.assertEqual((job["status"], sent), (status, ["Pro", "Auto"]), job)
            if status == "COMPLETED":
                self.assertEqual((job["model"], job["refused_by"], len(job["files"])), ("Auto", "Pro", 1))

    async def test_a_model_that_does_not_switch_is_an_error(self) -> None:
        page = self.mock_browser.contexts[0].pages[0]
        page.ignore_model_clicks = True
        err, msg = await self._call("gemini_ask", {"prompt": "Hello", "model": "Pro"})
        self.assertTrue(err)
        self.assertIn("did not switch", msg)
        self.assertEqual(page.user_queries, [])
        err, msg = await self._call("gemini_select_model", {"model": "No such model"})
        self.assertTrue(err)
        self.assertIn("not found", msg)

    async def test_an_active_tool_is_not_switched_off(self) -> None:
        page = self.mock_browser.contexts[0].pages[0]
        for _ in range(2):
            err, _data = await self._call("gemini_select_tool", {"tool": "canvas"})
            self.assertFalse(err)
            self.assertEqual(page.active_tool, "canvas")
        self.assertEqual(page.clicked_labels.count("Canvas"), 1)
        _, data = await self._call("gemini_select_tool", {"tool": "canvas", "clear": True})
        self.assertTrue(data["cleared"])

    async def test_gemini_and_browser_tools_share_a_tab(self) -> None:
        context = self.mock_browser.contexts[0]
        first, second = context.pages[0], MockPage("https://gemini.google.com/app/second")
        context._pages.append(second)
        await self._call("gemini_status")
        _, snap = await self._call("browser_snapshot")
        self.assertEqual(snap["url"], first.url)

        await self._call("browser_tabs", {"action": "switch", "index": 1})
        _, status = await self._call("gemini_status")
        self.assertEqual(status["url"], second.url)
        _, tabs = await self._call("browser_tabs", {"action": "list"})
        self.assertEqual([t["current"] for t in tabs["tabs"]], [False, True])

        second.closed = True
        _, snap = await self._call("browser_snapshot")
        self.assertEqual(snap["url"], first.url)

    async def test_the_chat_limit_applies_after_the_filter(self) -> None:
        _, chats = await self._call("gemini_list_chats", {"query": "Skill", "limit": 1})
        self.assertEqual([c["title"] for c in chats["chats"]], ["Skill Creator Expert"])

    async def test_login_wall_guard(self) -> None:
        self.mock_browser.contexts[0].pages[0].url = "https://accounts.google.com/ServiceLogin"
        err, msg = await self._call("gemini_status")
        self.assertTrue(err)
        self.assertIn("Google login required", msg)


if __name__ == "__main__":
    unittest.main()
