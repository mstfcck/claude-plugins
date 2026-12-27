"""MCP tool definitions & JSON schemas for Gemini Web + Browser Automation."""

from __future__ import annotations

from typing import Any

from .browser import BrowserManager
from .gemini import GeminiController
from .protocol import MCPServer
from .ui_selectors import ASPECT_RATIOS, IMAGE_FORMAT_LABELS, SIDEBAR_SECTIONS, THINKING_LEVEL_LABELS, TOOL_MODE_LABELS


async def _async(value: Any) -> Any:
    return value


def register_tools(server: MCPServer, browser: BrowserManager, gemini: GeminiController) -> None:
    """Register all 27 Gemini Web & Browser Automation tools on the MCP server."""

    server.add_tool(
        name="gemini_start_chrome",
        description="Start the Chrome window this plugin controls, if it is not running yet. Call it when a tool cannot connect to Chrome. It never signs in: the user does that in the window.",
        input_schema={"type": "object", "properties": {}, "additionalProperties": False},
        handler=lambda _args: browser.start_chrome(),
        shares_tab=lambda _args: False,
    )
    server.add_tool(
        name="gemini_jobs",
        description="List the background jobs of this session: Deep Research, media and prompts sent with wait_for_completion=false. Shows their status, saved files and errors.",
        input_schema={"type": "object", "properties": {}, "additionalProperties": False},
        handler=lambda _args: _async(gemini.jobs.list()),
        shares_tab=lambda _args: False,
    )
    server.add_tool(
        name="gemini_status",
        description="Check CDP connection to Chrome, active Gemini Web tab URL, whether the user is signed in to Google (and what works if not), selected model/tier, Canvas state, and generation status.",
        input_schema={"type": "object", "properties": {}, "additionalProperties": False},
        handler=lambda _args: gemini.status(),
    )
    server.add_tool(
        name="gemini_open",
        description="Open Gemini Web (gemini.google.com/app), start a new chat, open a specific chat/Gem URL, or start a Temporary Chat.",
        input_schema={
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "Optional Gemini chat or Gem URL."},
                "new_chat": {"type": "boolean", "default": True},
                "temporary": {"type": "boolean", "default": False},
            },
            "additionalProperties": False,
        },
        handler=lambda args: gemini.open(url=args.get("url"), new_chat=args.get("new_chat", True), temporary=args.get("temporary", False)),
    )
    server.add_tool(
        name="gemini_ask",
        description="Send a prompt to Gemini Web with optional model switching, '+' tool activation (Search Google, Create image/video/music, Canvas, Deep research, Guided learning), and local file uploads. Waits for the answer, but runs create_image, create_video, create_music and all prompts with Neon or Carbon as a background job that saves the result itself. An answer over 4,000 characters is saved to .gemini-use/answers, and only its start is returned.",
        input_schema={
            "type": "object",
            "properties": {
                "prompt": {"type": "string", "description": "Message to send to Gemini."},
                "tool_mode": {"type": "string", "enum": ["none", *list(TOOL_MODE_LABELS.keys())], "default": "none"},
                "model": {"type": "string", "description": "Only if the user names a model. Default: Auto, or the model chosen with gemini_select_model in this session."},
                "thinking_level": {"type": "string", "enum": list(THINKING_LEVEL_LABELS), "description": "Only if the user wants a level, and only with a model: Auto sets its own. Gemini's default is low."},
                "files": {"type": "array", "items": {"type": "string"}},
                "new_chat": {"type": "boolean", "default": False},
                "wait_for_completion": {"type": "boolean", "description": "false: run as a background job in its own tab and save the result to a file. Default: false for image, video, music, Neon and Carbon, else true."},
                "timeout_seconds": {"type": "integer", "default": 180},
                "output_dir": {"type": "string", "description": "Folder for the files of a background job."},
                "aspect_ratio": {"type": "string", "enum": ASPECT_RATIOS, "description": "Only for create_image, and only if the user wants a certain shape."},
                "image_format": {"type": "string", "enum": list(IMAGE_FORMAT_LABELS), "description": "Only for create_image: a still image, or an animated GIF. Leave out for Gemini's default."},
            },
            "required": ["prompt"],
            "additionalProperties": False,
        },
        handler=lambda args: gemini.ask(
            prompt=args["prompt"], tool_mode=args.get("tool_mode"), model=args.get("model"),
            files=args.get("files"), new_chat=args.get("new_chat", False),
            wait_for_completion=args.get("wait_for_completion"), timeout_seconds=args.get("timeout_seconds", 180),
            output_dir=args.get("output_dir"), aspect_ratio=args.get("aspect_ratio"), image_format=args.get("image_format"),
            thinking_level=args.get("thinking_level"),
        ),
        shares_tab=lambda args: gemini.waits(args.get("tool_mode"), args.get("wait_for_completion"), args.get("model")),
    )
    server.add_tool(
        name="gemini_read_response",
        description="Read the latest Gemini response (or all messages with all_messages=true), including status and Canvas state. A long answer or chat is saved to .gemini-use/answers instead of returned.",
        input_schema={
            "type": "object",
            "properties": {
                "all_messages": {"type": "boolean", "default": False},
                "include_code_blocks": {"type": "boolean", "default": False, "description": "Also list the code blocks, which repeats part of the answer."},
            },
            "additionalProperties": False,
        },
        handler=lambda args: gemini.read_response(all_messages=args.get("all_messages", False), include_code_blocks=args.get("include_code_blocks", False)),
    )
    server.add_tool(
        name="gemini_stop_generation",
        description="Stop an in-progress Gemini response generation.",
        input_schema={"type": "object", "properties": {}, "additionalProperties": False},
        handler=lambda _args: gemini.stop_generation(),
    )
    server.add_tool(
        name="gemini_select_model",
        description="List the models in the prompt bar, with those the account cannot use now, or switch to one, with an optional thinking level, for the next prompts of this session too. Fails if Gemini does not switch. Prompts use Auto unless the user chose a model.",
        input_schema={
            "type": "object",
            "properties": {
                "model": {"type": "string"},
                "thinking_level": {"type": "string", "enum": list(THINKING_LEVEL_LABELS), "description": "Not with Auto."},
                "list_only": {"type": "boolean", "default": False},
            },
            "additionalProperties": False,
        },
        handler=lambda args: gemini.choose_model(model=args.get("model"), list_only=args.get("list_only", False), thinking_level=args.get("thinking_level")),
    )
    server.add_tool(
        name="gemini_select_tool",
        description="Activate (or clear) any tool from the '+' menu: search_google, create_image, create_video, create_music, canvas, deep_research, guided_learning.",
        input_schema={
            "type": "object",
            "properties": {"tool": {"type": "string", "enum": list(TOOL_MODE_LABELS.keys())}, "clear": {"type": "boolean", "default": False}},
            "required": ["tool"],
            "additionalProperties": False,
        },
        handler=lambda args: gemini.select_tool(tool=args["tool"], clear=args.get("clear", False)),
    )
    server.add_tool(
        name="gemini_upload_files",
        description="Upload one or more local files into the active Gemini prompt bar ('+' -> Upload files).",
        input_schema={"type": "object", "properties": {"file_paths": {"type": "array", "items": {"type": "string"}}}, "required": ["file_paths"], "additionalProperties": False},
        handler=lambda args: gemini.upload_files(args["file_paths"]),
    )
    server.add_tool(
        name="gemini_add_from_drive",
        description="Open '+' -> 'Add from Drive' picker and optionally search/select a Google Drive file.",
        input_schema={"type": "object", "properties": {"query": {"type": "string"}, "select_first": {"type": "boolean", "default": False}}, "additionalProperties": False},
        handler=lambda args: gemini.add_from_drive(query=args.get("query"), select_first=args.get("select_first", False)),
    )
    server.add_tool(
        name="gemini_more_uploads",
        description="Open '+' -> 'More uploads' submenu to list options (e.g. Import code, GitHub, Photos) or click one.",
        input_schema={"type": "object", "properties": {"option": {"type": "string"}}, "additionalProperties": False},
        handler=lambda args: gemini.more_uploads(option=args.get("option")),
    )
    server.add_tool(
        name="gemini_deep_research",
        description="Deep Research. 'start' runs the whole research as a background job that saves the report to .gemini-use/research in the project, or to save_path. With auto_approve=false, it returns the plan in the shared tab; then use 'approve' and 'status', which saves the report when it is ready. 'export_docs' clicks 'Export to Docs'.",
        input_schema={
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["start", "approve", "status", "export_docs"]},
                "topic": {"type": "string"},
                "model": {"type": "string", "description": "Only if the user names a model. Default: Auto, or the model chosen with gemini_select_model in this session."},
                "auto_approve": {"type": "boolean", "default": True},
                "new_chat": {"type": "boolean", "default": True},
                "timeout_seconds": {"type": "integer", "default": 90},
                "save_path": {"type": "string"},
            },
            "required": ["action"],
            "additionalProperties": False,
        },
        handler=lambda args: gemini.deep_research(
            action=args["action"], topic=args.get("topic"), auto_approve=args.get("auto_approve", True),
            new_chat=args.get("new_chat", True), timeout_seconds=args.get("timeout_seconds", 90),
            save_path=args.get("save_path"), model=args.get("model"),
        ),
        shares_tab=lambda args: args["action"] != "start" or not args.get("auto_approve", True),
    )
    server.add_tool(
        name="gemini_canvas",
        description="Read or export the active Gemini Canvas side panel, or save it to .gemini-use/canvas in the project (action 'save') or to save_path.",
        input_schema={"type": "object", "properties": {"action": {"type": "string", "enum": ["read", "save", "export"], "default": "read"}, "save_path": {"type": "string"}}, "additionalProperties": False},
        handler=lambda args: gemini.canvas(action=args.get("action", "read"), save_path=args.get("save_path")),
    )
    server.add_tool(
        name="gemini_media",
        description="Download generated images, videos, or music tracks from the latest Gemini response to .gemini-use/images, videos or music in the project (or to output_dir), or open Library/Images/Videos galleries.",
        input_schema={
            "type": "object",
            "properties": {"action": {"type": "string", "enum": ["download_latest", "open_library", "open_images", "open_videos"]}, "output_dir": {"type": "string"}},
            "required": ["action"],
            "additionalProperties": False,
        },
        handler=lambda args: gemini.media(action=args["action"], output_dir=args.get("output_dir")),
    )
    server.add_tool(
        name="gemini_notebooks",
        description="Manage Gemini Notebooks from the left sidebar: list, open by name, create a new notebook, or open All notebooks.",
        input_schema={"type": "object", "properties": {"action": {"type": "string", "enum": ["list", "open", "create", "all"]}, "name": {"type": "string"}}, "required": ["action"], "additionalProperties": False},
        handler=lambda args: gemini.notebooks(action=args["action"], name=args.get("name")),
    )
    server.add_tool(
        name="gemini_scheduled",
        description="Open or list tasks inside Gemini's 'Scheduled' actions section.",
        input_schema={"type": "object", "properties": {"action": {"type": "string", "enum": ["list", "open"], "default": "list"}}, "additionalProperties": False},
        handler=lambda args: gemini.scheduled(action=args.get("action", "list")),
    )
    server.add_tool(
        name="gemini_gems",
        description="List custom Gems in the Customize/Gems page or open a specific Gem by name or direct URL.",
        input_schema={"type": "object", "properties": {"action": {"type": "string", "enum": ["list", "open"], "default": "list"}, "name": {"type": "string"}, "url": {"type": "string"}}, "additionalProperties": False},
        handler=lambda args: gemini.gems(action=args.get("action", "list"), name=args.get("name"), url=args.get("url")),
    )
    server.add_tool(
        name="gemini_list_chats",
        description="List pinned and recent chats from the Gemini left sidebar, with optional substring filter.",
        input_schema={"type": "object", "properties": {"query": {"type": "string"}, "limit": {"type": "integer", "default": 30}}, "additionalProperties": False},
        handler=lambda args: gemini.list_chats(query=args.get("query"), limit=args.get("limit", 30)),
    )
    server.add_tool(
        name="gemini_open_chat",
        description="Open an existing Gemini chat by title (via sidebar or search) or direct URL.",
        input_schema={"type": "object", "properties": {"title": {"type": "string"}, "url": {"type": "string"}}, "additionalProperties": False},
        handler=lambda args: gemini.open_chat(title=args.get("title"), url=args.get("url")),
    )
    server.add_tool(
        name="gemini_navigate_section",
        description="Navigate to any Gemini left-sidebar section: new_chat, library, images, scheduled, customize, videos, activity, new_notebook, all_notebooks.",
        input_schema={"type": "object", "properties": {"section": {"type": "string", "enum": list(SIDEBAR_SECTIONS.keys())}}, "required": ["section"], "additionalProperties": False},
        handler=lambda args: gemini.navigate_section(args["section"]),
    )
    server.add_tool(
        name="gemini_response_action",
        description="Run an action on the latest Gemini response: copy, export_docs, draft_gmail, share, modify, save_answer (as Markdown to .gemini-use/answers in the project, or to output_dir), download_code (to .gemini-use/code in the project, or to output_dir), or click_button.",
        input_schema={
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["copy", "export_docs", "draft_gmail", "share", "modify", "save_answer", "download_code", "click_button"]},
                "label": {"type": "string"},
                "output_dir": {"type": "string"},
            },
            "required": ["action"],
            "additionalProperties": False,
        },
        handler=lambda args: gemini.response_action(action=args["action"], label=args.get("label"), output_dir=args.get("output_dir")),
    )
    server.add_tool(
        name="browser_snapshot",
        description="Inspect visible interactive UI elements on the current tab (the one the gemini_* tools last used, unless browser_tabs switched it) with numbered snapshot indexes for self-healing clicks via browser_interact.",
        input_schema={"type": "object", "properties": {"max_elements": {"type": "integer", "default": 80}, "save_screenshot_path": {"type": "string"}}, "additionalProperties": False},
        handler=lambda args: browser.snapshot(max_elements=args.get("max_elements", 80), save_screenshot_path=args.get("save_screenshot_path")),
    )
    server.add_tool(
        name="browser_screenshot",
        description="Save a PNG screenshot of the current browser tab to .gemini-use/screenshots in the project, or to path.",
        input_schema={"type": "object", "properties": {"path": {"type": "string"}, "full_page": {"type": "boolean", "default": False}}, "additionalProperties": False},
        handler=lambda args: browser.screenshot(path=args.get("path"), full_page=args.get("full_page", False)),
    )
    server.add_tool(
        name="browser_tabs",
        description="List, switch, open, or close tabs in the connected Chrome session.",
        input_schema={
            "type": "object",
            "properties": {"action": {"type": "string", "enum": ["list", "switch", "new", "close"]}, "index": {"type": "integer"}, "url_contains": {"type": "string"}, "url": {"type": "string"}},
            "required": ["action"],
            "additionalProperties": False,
        },
        handler=lambda args: browser.manage_tabs(action=args["action"], index=args.get("index"), url_contains=args.get("url_contains"), url=args.get("url")),
    )
    server.add_tool(
        name="browser_open_and_read",
        description="Open any web page in the authenticated Chrome session (Jira, Notion, GitHub, docs, etc.) and extract clean page text and optional links.",
        input_schema={
            "type": "object",
            "properties": {
                "url": {"type": "string"}, "wait_selector": {"type": "string"}, "wait_ms": {"type": "integer", "default": 1500},
                "max_chars": {"type": "integer", "default": 20000}, "keep_open": {"type": "boolean", "default": False}, "include_links": {"type": "boolean", "default": False},
            },
            "required": ["url"],
            "additionalProperties": False,
        },
        handler=lambda args: browser.open_and_read(
            url=args["url"], wait_selector=args.get("wait_selector"), wait_ms=args.get("wait_ms", 1500),
            max_chars=args.get("max_chars", 20000), keep_open=args.get("keep_open", False), include_links=args.get("include_links", False),
        ),
        shares_tab=lambda args: args.get("keep_open", False),
    )
    server.add_tool(
        name="browser_interact",
        description="Low-level browser action on the active (or specified) tab: goto, click, type, press, scroll, wait, select, eval_js.",
        input_schema={
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["goto", "click", "type", "press", "scroll", "wait", "select", "eval_js"]},
                "snapshot_index": {"type": "integer"}, "selector": {"type": "string"}, "label": {"type": "string"},
                "text": {"type": "string"}, "key": {"type": "string"}, "url": {"type": "string"}, "script": {"type": "string"},
                "scroll_y": {"type": "integer", "default": 600}, "wait_ms": {"type": "integer", "default": 1000}, "tab_index": {"type": "integer"},
            },
            "required": ["action"],
            "additionalProperties": False,
        },
        handler=lambda args: browser.interact(
            action=args["action"], selector=args.get("selector"), snapshot_index=args.get("snapshot_index"),
            label=args.get("label"), text=args.get("text"), key=args.get("key"), url=args.get("url"),
            script=args.get("script"), scroll_y=args.get("scroll_y", 600), wait_ms=args.get("wait_ms", 1000), tab_index=args.get("tab_index"),
        ),
    )
