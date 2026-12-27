"""Realistic async Playwright CDP mock simulating Gemini Web UI for offline testing."""

from __future__ import annotations

import base64
import re
from contextlib import asynccontextmanager
from typing import Any

SAMPLE_PNG_B64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk"
    "+A8AAQUBAScY42YAAAAASUVORK5CYII="
)


PLUS_MENU_LABELS = [
    "Upload files", "Add from Drive", "More uploads", "Search Google",
    "Create image", "Create video", "Create music", "Canvas", "Deep research", "Guided learning",
]


class MockKeyboard:
    def __init__(self, page: MockPage) -> None:
        self.page = page

    async def insert_text(self, text: str) -> None:
        self.page.typed_buffer += text

    async def press(self, key: str) -> None:
        self.page.pressed_keys.append(key)
        if key == "Escape" and self.page.level_menu_open:  # the submenu closes first
            self.page.level_menu_open = False
        elif key == "Escape":
            self.page.plus_menu_open = False
            self.page.model_menu_open = False
        elif key == "Enter" and self.page.typed_buffer:
            self.page._submit_prompt()


class MockFileChooser:
    def __init__(self, page: MockPage) -> None:
        self.page = page

    async def set_files(self, files: list[str]) -> None:
        self.page.uploaded_files.extend(files)


class _FileChooserInfo:
    def __init__(self, page: MockPage) -> None:
        self._chooser = MockFileChooser(page)

    @property
    async def value(self) -> MockFileChooser:
        return self._chooser


class MockLocator:
    def __init__(self, page: MockPage, *, selector: str | None = None, role: str | None = None, name: Any = None, text: Any = None, index: int = 0) -> None:
        self.page = page
        self.selector = selector
        self.role = role
        self.name = name
        self.text = text
        self.index = index

    @property
    def first(self) -> MockLocator:
        return self

    last = first

    def nth(self, idx: int) -> MockLocator:
        return MockLocator(self.page, selector=self.selector, role=self.role, name=self.name, text=self.text, index=idx)

    def _matches_pattern(self, candidate: str) -> bool:
        target = self.name if self.name is not None else self.text
        if target is None:
            return False
        if isinstance(target, re.Pattern):
            return bool(target.search(candidate))
        return str(target).lower() in candidate.lower()

    async def count(self) -> int:
        if self.selector == "model-response message-content":
            return len(self.page.responses)
        if self.selector and self.selector.startswith("[data-claude-idx="):
            m = re.search(r'"(\d+)"', self.selector)
            return 1 if (m and int(m.group(1)) in self.page.snapshot_elements) else 0
        if self.selector == 'input[type="file"]':
            return 1
        if self.selector == "input-companion-chip button":
            return len(self.page.image_options) if self.page.active_tool == "create image" else 0
        if self.selector and "SignOutOptions" in self.selector:
            return 1 if self.page.signed_in else 0
        if self.selector and "ServiceLogin" in self.selector:
            return 0 if self.page.signed_in else 1
        return 1 if await self.is_visible() else 0

    async def is_visible(self) -> bool:
        p = self.page
        if self.selector:
            s = self.selector
            if p.clock < p.drawn_at and any(part in s for part in ("contenteditable", "Open upload", "bard-mode-switcher")):
                return False
            if "side-nav-sparkle-button" in s:
                return p.sidebar_closed
            if "dialog" in s:
                return p.dialog is not None
            if s == "immersive-entry-chip":
                return p.research_report is not None
            if "uploader-file-preview" in s:
                p.uploads_in_progress = max(0, p.uploads_in_progress - 1)
                return p.uploads_in_progress > 0
            if "contenteditable" in s and p.url.startswith("https://gemini.google.com"):
                return True
            if "Send" in s or "send-button" in s:
                return p.url.startswith("https://gemini.google.com")
            if "Stop" in s or "stop-button" in s:
                return p.generating
            if "Open upload" in s or "upload-card-button" in s:
                return p.url.startswith("https://gemini.google.com")
            if "bard-mode-switcher" in s:
                return p.url.startswith("https://gemini.google.com")
            if "immersive-editor" in s:
                return p.canvas_open
            if "Temporary chat" in s:
                return p.url.startswith("https://gemini.google.com")
            if "Deselect" in s:
                return p.active_tool is not None
            if 'input[placeholder*="title"' in s:
                return p.creating_notebook
            if 'input[type="text"]' in s or '[role="option"]' in s:
                return p.drive_picker_open
            if s.startswith("[data-claude-idx="):
                return await self.count() > 0
            return False
        return any(self._matches_pattern(lbl) for lbl in p._visible_labels())

    async def wait_for(self, state: str = "visible", timeout: int = 5000) -> None:
        return None

    async def inner_text(self) -> str:
        p = self.page
        if self.selector and "dialog" in self.selector:
            return p.dialog or ""
        if self.selector == "body":
            return p.body_text
        if self.selector == "model-response message-content":
            return p.responses[self.index] if p.responses else ""
        if self.selector and "bard-mode-switcher" in self.selector:
            return p.current_model if p.thinking_level == "Low" else f"{p.current_model}\n{p.thinking_level}"
        if self.selector and "immersive-editor" in self.selector:
            return p.canvas_content
        return ""

    async def evaluate(self, script: str) -> str:
        return self.page.typed_buffer

    async def click(self, timeout: int = 5000) -> None:
        p = self.page
        if self.selector:
            s = self.selector
            if s == "immersive-entry-chip":
                p.research_panel_open = True
            elif s == "input-companion-chip button":
                p.open_image_menu = self.index
            elif "input-companion-item" in s:
                p.chosen_image_options[p.open_image_menu] = p.image_options[p.open_image_menu][self.index]
            elif "side-nav-sparkle-button" in s:
                p.sidebar_closed = False
            elif "aria-haspopup" in s and "gem-menu-item" in s:
                p.level_menu_open = True
            elif '[role="menuitemradio"]' in s and p.menu_items(s)[self.index]["lines"][0] in p.thinking_levels:
                if not p.ignore_level_clicks:
                    p.thinking_level = p.menu_items(s)[self.index]["lines"][0]
                p.model_menu_open = p.level_menu_open = False
            elif '[role="menuitemradio"]' in s:
                p._handle_label_click(p.menu_items(s)[self.index]["lines"][-1])
            elif "Send" in s or "send-button" in s:
                p._submit_prompt()
            elif "Stop" in s or "stop-button" in s:
                p.generating = False
            elif "Open upload" in s or "upload-card-button" in s:
                p.open_menu("plus_menu_open")
            elif "bard-mode-switcher" in s:
                p.open_menu("model_menu_open")
            elif "Temporary chat" in s:
                p.temporary_chat = True
                p.url = "https://gemini.google.com/app?temp=1"
            elif "Deselect" in s:
                p.active_tool = None
            elif s.startswith("[data-claude-idx="):
                p.clicked_labels.append(s)
            return
        for lbl in p._visible_labels():
            if self._matches_pattern(lbl):
                p._handle_label_click(lbl)
                return
        raise RuntimeError(f"MockLocator could not find visible match for {self.name or self.text}")

    async def dblclick(self, timeout: int = 5000) -> None:
        self.page.drive_selected = True

    async def fill(self, value: str) -> None:
        self.page.drive_search_query = value

    async def set_input_files(self, files: list[str]) -> None:
        self.page.uploaded_files.extend(files)

    async def select_option(self, label: str) -> None:
        self.page.selected_options.append(label)


class MockFrame:
    def __init__(self, page: MockPage, url: str) -> None:
        self.page = page
        self.url = url

    def locator(self, selector: str) -> MockLocator:
        return MockLocator(self.page, selector=selector)


class MockResponse:
    ok = True
    headers = {"content-type": "video/mp4"}

    async def body(self) -> bytes:
        return b"video-bytes"


class MockRequestContext:
    """page.context.request: the browser's own session."""

    def __init__(self) -> None:
        self.request = self
        self.fetched: list[str] = []

    async def get(self, url: str, timeout: int = 0) -> MockResponse:
        self.fetched.append(url)
        return MockResponse()


class MockRequest:
    resource_type = "xhr"
    url = "https://gemini.google.com/_/BardChatUi/data/batchexecute"


class MockPage:
    def __init__(self, url: str = "https://gemini.google.com/app") -> None:
        self.url = url
        # A slow page, in ms of the clock that wait_for_timeout moves.
        self.clock = 0
        self.drawn_at = 0        # before this, there is no model picker, prompt box or "+" button
        self.listens_at = 0      # before this, clicks on them do nothing
        self.menu_delay = 0      # from the click to the first menu item; the others come 250 ms later
        self.model_delay = 0     # from the choice of a model until the page shows it
        self.menu_clicked_at = 0
        self.next_model: tuple[int, str] | None = None
        self.save_delay = 0      # how long the request runs that saves the choice of a model
        self.saving: list[tuple[int, MockRequest]] = []
        self.listeners: dict[str, list[Any]] = {}
        self.sent_while_saving = False
        self.menus_opened = 0
        self._title = "Google Gemini" if "gemini.google.com" in url else "Example Site"
        self.body_text = "Simulated page content for " + url
        self.keyboard = MockKeyboard(self)
        self.closed = False
        self.generating = False
        self.current_model = "Neon High"
        self.available_models = ["Fast", "Thinking", "Pro", "Neon High"]
        self.thinking_levels = ["Low", "Medium", "High"]
        self.thinking_level = "Low"
        self.level_menu_open = False
        self.ignore_level_clicks = False
        self.signed_in = True
        self.sidebar_closed = False
        self.dialog: str | None = None
        self.disabled_labels: set[str] = set()
        self.ignore_model_clicks = False
        self.seen_models = {"Fast", "Pro", "Neon High"}  # the others have a "New" badge until first used
        self.plus_menu_open = False
        self.more_uploads_open = False
        self.model_menu_open = False
        self.active_tool: str | None = None
        self.temporary_chat = False
        self.canvas_open = False
        self.canvas_content = ""
        self.canvas: dict[str, str] | None = None
        self.deep_research_plan_pending = False
        self.deep_research_approved = False
        self.answer_pending = False
        self.research_report: dict[str, Any] | None = None
        self.research_panel_open = False
        self.uploads_in_progress = 0
        self.image_options = [["1:1", "9:16", "3:4", "4:3", "16:9"], ["Image", "GIF"]]
        self.chosen_image_options: dict[int, str] = {}
        self.open_image_menu = 0
        self.sent_image_options: list[list[str]] = []
        self.context = MockRequestContext()
        self.drive_picker_open = False
        self.drive_search_query: str | None = None
        self.drive_selected = False
        self.creating_notebook = False
        self.typed_buffer = ""
        self.uploaded_files: list[str] = []
        self.responses: list[str] = []
        self.user_queries: list[str] = []
        self.code_blocks: list[dict[str, Any]] = []
        self.generated_media: list[dict[str, str]] = []
        self.clicked_labels: list[str] = []
        self.pressed_keys: list[str] = []
        self.selected_options: list[str] = []
        self.snapshot_elements: dict[int, dict[str, Any]] = {}
        self.sidebar_notebooks = ["Gemini", "Claude", "AI Frameworks"]
        self.sidebar_chats = [
            {"title": "Browser Automation Plugin", "href": "/app/chat-1", "pinned": False},
            {"title": "Home Server Hardware Guide", "href": "/app/chat-2", "pinned": True},
            {"title": "Skill Creator Expert", "href": "/app/chat-3", "pinned": False},
        ]
        self.gems_list = [
            {"name": "Code Reviewer", "href": "https://gemini.google.com/gem/code-reviewer"},
            {"name": "Research Analyst", "href": "https://gemini.google.com/gem/research-analyst"},
        ]

    @property
    def frames(self) -> list[MockFrame]:
        return [MockFrame(self, "https://docs.google.com/picker/v2")] if self.drive_picker_open else []

    def menu_items(self, selector: str) -> list[dict[str, Any]]:
        if "input-companion-item" in selector:
            chosen = self.chosen_image_options.get(self.open_image_menu)
            return [{"index": i, "lines": [o], "disabled": False, "checked": o == chosen}
                    for i, o in enumerate(self.image_options[self.open_image_menu])]
        if "aria-haspopup" in selector:
            rows = [["Thinking level"]] if self.model_menu_open and self.thinking_levels else []
            return [{"index": i, "lines": r, "disabled": False, "checked": False} for i, r in enumerate(rows)]
        if self.model_menu_open:
            rows = [["For daily use", m] if m in self.seen_models else ["For daily use", "New", m] for m in self.available_models]
            rows += [[level, "How long it thinks"] for level in self.thinking_levels] if self.level_menu_open else []
        elif self.plus_menu_open and "bard-mode-option" not in selector:
            rows = [[label] for label in PLUS_MENU_LABELS]
        else:
            rows = []
        if self.menu_delay:
            shown_for = self.clock - self.menu_clicked_at - self.menu_delay
            rows = [] if shown_for < 0 else rows[:1] if shown_for < 250 else rows
        return [
            {"index": i, "lines": r, "disabled": r[-1] in self.disabled_labels,
             "checked": self.thinking_level == r[0] or r[-1] == self.current_model or r[-1].lower() == self.active_tool}
            for i, r in enumerate(rows)
        ]

    def _visible_labels(self) -> list[str]:
        labels = [
            "New chat", "Library", "Images", "Scheduled", "Customize", "Videos", "Activity",
            "New notebook", "All notebooks", *self.sidebar_notebooks,
            *[c["title"] for c in self.sidebar_chats], *[g["name"] for g in self.gems_list],
            "Copy", "Share & export", "Export to Docs", "Draft in Gmail", "Modify response",
        ]
        if self.plus_menu_open:
            labels.extend(PLUS_MENU_LABELS)
        if self.more_uploads_open:
            labels.extend(["Import code", "GitHub", "Photos"])
        if self.model_menu_open:
            labels.extend(self.available_models)
        if self.deep_research_plan_pending or self.deep_research_approved:  # it stays after the approval
            labels.append("Start research")
        return labels

    def _handle_label_click(self, label: str) -> None:
        self.clicked_labels.append(label)
        low = label.lower()
        if label in self.available_models and self.model_menu_open:
            if self.save_delay:
                self.saving.append((self.clock + self.save_delay, MockRequest()))
                self.emit("request", self.saving[-1][1])
            if not self.ignore_model_clicks:
                if self.model_delay:
                    self.next_model = (self.clock + self.model_delay, label)
                else:
                    self.current_model = label
                self.seen_models.add(label)
            self.model_menu_open = False
        elif low in ("search google", "create image", "create video", "create music", "canvas", "deep research", "guided learning"):
            self.active_tool = low
            self.plus_menu_open = False
        elif low == "add from drive":
            self.drive_picker_open = True
            self.plus_menu_open = False
        elif low == "more uploads":
            self.more_uploads_open = True
        elif low == "start research":
            self.deep_research_plan_pending = False
            self.deep_research_approved = True
            self.responses.append("I've completed your research.")
            self.research_report = {"markdown": "# Final Report\n\nComplete verified findings.", "sources": []}
        elif low == "new notebook":
            self.creating_notebook = True
            self.url = "https://gemini.google.com/notebook/new"
        elif low in ("library", "images", "scheduled", "customize", "videos", "activity", "all notebooks"):
            self.url = f"https://gemini.google.com/{low.replace(' ', '-')}"
        elif label in self.sidebar_notebooks:
            self.url = f"https://gemini.google.com/notebook/{label.lower().replace(' ', '-')}"
        else:
            for chat in self.sidebar_chats:
                if chat["title"] == label:
                    self.url = "https://gemini.google.com" + chat["href"]
                    return
            for gem in self.gems_list:
                if gem["name"] == label:
                    self.url = gem["href"]
                    return

    def _submit_prompt(self) -> None:
        prompt = self.typed_buffer.strip()
        self.typed_buffer = ""
        self.user_queries.append(prompt)
        self.sent_while_saving |= bool(self.saving)
        self.sent_image_options.append([self.chosen_image_options[i] for i in sorted(self.chosen_image_options)])
        if self.active_tool == "deep research":
            self.deep_research_plan_pending = True
            self.responses.append(f"Research Plan for '{prompt}':\n1. Survey sources\n2. Synthesize")
        elif self.active_tool == "canvas":
            self.canvas_open = True
            self.canvas_content = f"<html><body><h1>Canvas Output: {prompt}</h1></body></html>"
            self.responses.append(f"Created Canvas artifact for: {prompt}")
        elif self.active_tool in ("create image", "create video", "create music"):
            kind = self.active_tool.split()[-1]
            mime = {"image": "image/png", "video": "video/mp4", "music": "audio/mpeg"}[kind]
            self.generated_media = [{"kind": kind, "mime": mime, "b64": SAMPLE_PNG_B64}]
            self.responses.append(f"Generated {kind} for: {prompt}")
        else:
            self.code_blocks = [{"index": 0, "language": "python", "content": f"print({prompt!r})"}]
            self.responses.append(f"[{self.current_model} | tool={self.active_tool or 'none'}] Answer to: {prompt}")

    async def goto(self, url: str, wait_until: str = "domcontentloaded", timeout: int = 30000) -> None:
        self.url = url
        self._title = "Google Gemini" if "gemini.google.com" in url else f"Page: {url}"
        self.body_text = f"Loaded content from {url}\nLine 2 of content."
        if url == "https://gemini.google.com/app":
            self.active_tool = None
            self.chosen_image_options = {}
            self.canvas_open = False
            self.deep_research_plan_pending = False

    async def title(self) -> str:
        return self._title

    async def bring_to_front(self) -> None:
        return None

    async def wait_for_timeout(self, ms: int) -> None:
        self.clock += ms
        if self.next_model and self.clock >= self.next_model[0]:
            self.current_model, self.next_model = self.next_model[1], None
        for item in [item for item in self.saving if self.clock >= item[0]]:
            self.saving.remove(item)
            self.emit("requestfinished", item[1])

    def on(self, event: str, listener: Any) -> None:
        self.listeners.setdefault(event, []).append(listener)

    def emit(self, event: str, request: MockRequest) -> None:
        for listener in self.listeners.get(event, []):
            listener(request)

    def open_menu(self, name: str) -> None:
        if self.clock >= self.listens_at:
            setattr(self, name, True)
            self.menu_clicked_at = self.clock
            self.menus_opened += 1

    async def close(self) -> None:
        self.closed = True

    def locator(self, selector: str) -> MockLocator:
        return MockLocator(self, selector=selector)

    def get_by_role(self, role: str, name: Any = None) -> MockLocator:
        return MockLocator(self, role=role, name=name)

    def get_by_text(self, text: Any) -> MockLocator:
        return MockLocator(self, text=text)

    @asynccontextmanager
    async def expect_file_chooser(self, timeout: int = 5000):
        yield _FileChooserInfo(self)

    async def screenshot(self, full_page: bool = False) -> bytes:
        return base64.b64decode(SAMPLE_PNG_B64)

    async def evaluate(self, script: str, arg: Any = None) -> Any:
        if "dom-changes" in script:
            return 0
        if "canvas-content" in script:
            return self.canvas
        if "answer-markdown" in script:
            return self.responses[-1] if self.responses else ""
        if "data-claude-idx" in script:
            elems = [
                {"index": 1, "tag": "button", "role": "button", "label": "Ask Gemini"},
                {"index": 2, "tag": "button", "role": "button", "label": "Open upload menu"},
                {"index": 3, "tag": "button", "role": "button", "label": self.current_model},
            ]
            self.snapshot_elements = {e["index"]: e for e in elems}
            return {"url": self.url, "title": self._title, "elements": elems}
        if "aria-checked" in script and "lines" in script:
            return self.menu_items(arg)
        if "mat-mdc-menu-item" in script and self.more_uploads_open:
            return ["Import code", "GitHub", "Photos"]
        if "code-block-decoration" in script:
            return list(self.code_blocks)
        if "user-query, model-response" in script:
            turns = []
            for i, (u, m) in enumerate(zip(self.user_queries, self.responses)):
                turns.append({"index": i * 2, "role": "user", "text": u})
                turns.append({"index": i * 2 + 1, "role": "model", "text": m})
            return turns
        if "conversation-items-container" in script:
            return list(self.sidebar_chats)
        if "Notebooks" in script:
            return [{"name": n, "href": f"/notebook/{n.lower()}"} for n in self.sidebar_notebooks]
        if "scheduled-action-card" in script:
            return [{"index": 0, "text": "Daily AI Briefing — Every day at 08:00"}]
        if 'a[href*="/gem/"]' in script:
            return list(self.gems_list)
        if "responses.length < queries" in script:
            return self.answer_pending
        if "deep-research-immersive-panel" in script:
            return self.research_report if self.research_panel_open else None
        if "return 'waiting'" in script:
            if self.deep_research_plan_pending:
                return "waiting"
            return "approved" if self.deep_research_approved else "none"
        if "toBase64" in script:
            return list(self.generated_media)
        if "document.querySelectorAll('a[href]')" in script:
            return [{"text": "Docs", "href": "https://example.com/docs"}]
        if "scrollBy" in script:
            return None
        return "eval-ok"


class MockContext:
    def __init__(self) -> None:
        self._pages: list[MockPage] = [MockPage("https://gemini.google.com/app")]

    @property
    def pages(self) -> list[MockPage]:
        return [p for p in self._pages if not p.closed]

    async def new_page(self) -> MockPage:
        page = MockPage("about:blank")
        page.context = self
        if self._pages:  # one Google session for all tabs
            for name in ("signed_in", "answer_pending", "disabled_labels", "dialog"):
                setattr(page, name, getattr(self._pages[0], name))
        self._pages.append(page)
        return page


class MockBrowser:
    def __init__(self) -> None:
        self._contexts = [MockContext()]
        self._connected = True

    @property
    def contexts(self) -> list[MockContext]:
        return self._contexts

    def is_connected(self) -> bool:
        return self._connected

    async def close(self) -> None:
        self._connected = False
