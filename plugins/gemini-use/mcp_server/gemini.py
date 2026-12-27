"""Complete Gemini Web (gemini.google.com/app) automation engine."""

from __future__ import annotations

import asyncio
import base64
import mimetypes
import os
import re
import time
from pathlib import Path
from typing import Any, Awaitable, Callable
from urllib.parse import urlsplit

from .activity import TICK_MS, settled, watch
from .browser import BrowserManager
from .jobs import JOB_PAGE, JobFailed, Jobs
from .ui_selectors import (
    IMAGE_FORMAT_LABELS,
    IMAGE_OPTION_CHIPS,
    IMAGE_OPTION_ITEMS,
    AUTO_MODEL_LABELS,
    CANVAS_CONTENT_SELECTORS,
    CANVAS_PANEL_SELECTORS,
    DEEP_RESEARCH_EXPORT_LABELS,
    DEEP_RESEARCH_START_LABELS,
    DESELECT_TOOL_SELECTORS,
    DIALOG_SELECTORS,
    GEMINI_APP_URL,
    GEMINI_BASE_URL,
    LOGIN_URL_FRAGMENTS,
    MENU_ITEM_SELECTOR,
    MODEL_OPTION_SELECTOR,
    MODEL_PICKER_SELECTORS,
    PLUS_MENU_SELECTORS,
    PROMPT_INPUT_SELECTORS,
    RESPONSE_ACTION_LABELS,
    RESPONSE_TEXT_SELECTORS,
    SEARCH_CHAT_SELECTORS,
    SEND_BUTTON_SELECTORS,
    SIDEBAR_CLOSED_SELECTOR,
    SIDEBAR_SECTIONS,
    SIDEBAR_TOGGLE_SELECTORS,
    SIGNED_IN_SELECTOR,
    SIGNED_OUT_NOTE,
    SIGNED_OUT_SELECTOR,
    STOP_BUTTON_SELECTORS,
    TEMP_CHAT_SELECTORS,
    THINKING_LEVEL_LABELS,
    THINKING_LEVEL_MENU_SELECTOR,
    TOOL_MODE_LABELS,
    UPLOAD_MENU_LABELS,
    UPLOAD_PROGRESS_SELECTORS,
)


MENU_ITEMS_JS = """
(selector) => Array.from(document.querySelectorAll(selector)).map((el, index) => {
  const box = el.getBoundingClientRect();
  return {
    index,
    visible: box.width > 0 && box.height > 0,
    lines: (el.innerText || '').split('\\n').map(s => s.replace(/\\s+/g, ' ').trim()).filter(Boolean),
    disabled: Boolean(el.disabled) || el.getAttribute('aria-disabled') === 'true',
    checked: el.getAttribute('aria-checked') === 'true' || el.getAttribute('aria-selected') === 'true',
  };
}).filter(item => item.visible && item.lines.length)
"""


# The stop button comes and goes, so an unanswered prompt or an empty answer also counts as in progress.
PENDING_RESPONSE_JS = """
() => {
  const queries = document.querySelectorAll('user-query').length;
  const responses = document.querySelectorAll('model-response');
  if (responses.length < queries) return true;
  const last = responses[responses.length - 1];
  if (!last) return false;
  const text = Array.from(last.querySelectorAll('message-content')).map(m => m.innerText || '').join('').trim();
  return !text && !last.querySelector('response-element, img, video, audio');
}
"""


MARKDOWN_JS = r"""
  const inline = (node) => {
    if (node.nodeType === Node.TEXT_NODE) return node.textContent.replace(/\s+/g, ' ');
    if (node.nodeType !== Node.ELEMENT_NODE || node.matches('button, mat-icon, script, style, immersive-entry-chip')) return '';
    const text = Array.from(node.childNodes).map(inline).join('');
    if (!text.trim()) return text;
    if (node.tagName === 'CODE') return '`' + text + '`';
    if (node.matches('strong, b')) return `**${text.trim()}**`;
    if (node.matches('em, i')) return `*${text.trim()}*`;
    if (node.matches('a[href^="http"]')) return `[${text.trim()}](${node.href})`;
    return text;
  };
  const block = (node, depth) => {
    if (node.nodeType === Node.TEXT_NODE) return node.textContent.trim();
    if (node.nodeType !== Node.ELEMENT_NODE || node.matches('immersive-entry-chip')) return '';  // a Canvas has its own file
    const heading = node.tagName.match(/^H([1-6])$/);
    if (heading) return '#'.repeat(Number(heading[1])) + ' ' + inline(node).trim();
    if (node.tagName === 'CODE-BLOCK' && node.querySelector('pre')) {
      const language = (node.querySelector('span:not(button span, pre span)')?.innerText || '').trim().split('\n')[0].toLowerCase();
      return '```' + language.replace(/\s+/g, '-') + '\n' + node.querySelector('pre').innerText.trim() + '\n```';
    }
    if (node.tagName === 'PRE') return '```\n' + node.innerText.trim() + '\n```';
    if (node.matches('ul, ol')) {
      return Array.from(node.children).filter(li => li.tagName === 'LI').map((li, i) => {
        const nested = Array.from(li.querySelectorAll(':scope > ul, :scope > ol'));
        const own = Array.from(li.childNodes).filter(c => !nested.includes(c)).map(inline).join('').trim();
        const mark = node.tagName === 'OL' ? `${i + 1}.` : '-';
        return ['  '.repeat(depth) + `${mark} ${own}`, ...nested.map(n => block(n, depth + 1))].join('\n');
      }).join('\n');
    }
    if (node.tagName === 'TABLE') {
      const rows = Array.from(node.rows).map(r => '| ' + Array.from(r.cells).map(c => inline(c).trim().replace(/\|/g, '\\|')).join(' | ') + ' |');
      if (rows.length) rows.splice(1, 0, '|' + ' --- |'.repeat(node.rows[0].cells.length));
      return rows.join('\n');
    }
    if (node.querySelector('h1, h2, h3, h4, h5, h6, p, ul, ol, table, pre, code-block')) {
      return Array.from(node.childNodes).map(c => block(c, depth)).filter(Boolean).join('\n\n');
    }
    return inline(node).trim();
  };
"""

RESEARCH_REPORT_JS = r"""
() => {
  const panel = document.querySelector('deep-research-immersive-panel');
  const root = panel && panel.querySelector('message-content .markdown, message-content');
  if (!root || !root.getBoundingClientRect().width) return null;
""" + MARKDOWN_JS + r"""  const markdown = block(root, 0).trim();
  if (!markdown) return null;
  const links = Array.from(panel.querySelectorAll('deep-research-source-lists a[href^="http"]')).map(a => a.href);
  return { markdown, sources: Array.from(new Set(links)) };
}
"""


ANSWER_MARKDOWN_JS = r"""
() => {  // answer-markdown
  const answers = document.querySelectorAll('model-response message-content');
  const root = answers[answers.length - 1];
  if (!root) return '';
""" + MARKDOWN_JS + r"""
  return block(root, 0).trim();
}
"""

# The code editor draws only the lines on the screen, so its text comes from its model, never from the page.
CANVAS_JS = r"""
async () => {  // canvas-content
  const visible = (el) => { const box = el.getBoundingClientRect(); return box.width > 0 && box.height > 0; };
  const last = (selector, root = document) => Array.from(root.querySelectorAll(selector)).filter(visible).pop();
  const text = last('immersive-editor .ProseMirror');
  const code = last('immersive-entry-chip mat-button-toggle[value="code"] button, .monaco-editor');
  const textIsLast = text && (!code || code.compareDocumentPosition(text) & Node.DOCUMENT_POSITION_FOLLOWING);
  const chip = textIsLast ? null : code?.closest('immersive-entry-chip, code-immersive-panel');
  const toggle = chip && last('mat-button-toggle[value="code"] button', chip);
  const titleOf = (el) => (el?.querySelector('[class*="title"]')?.innerText || '').trim().split('\n')[0];
  if (chip) {
    const preview = toggle && toggle.getAttribute('aria-checked') !== 'true';
    if (preview) toggle.click();
    let model;
    for (let i = 0; i < 40 && !model?.getValueLength(); i++) {
      await new Promise(resolve => setTimeout(resolve, 200));
      model = window.monaco?.editor.getEditors?.().find(e => chip.contains(e.getDomNode()))?.getModel();
    }
    const result = model?.getValueLength()
      ? { content: model.getValue(), language: model.getLanguageId(), title: titleOf(chip) }
      : { error: "The Canvas code could not be read in full. Use Export, then 'Download code' in the Canvas." };
    if (preview) last('mat-button-toggle[value="preview"] button', chip)?.click();
    return result;
  }
  if (!text) return null;
""" + MARKDOWN_JS + r"""
  return { content: block(text, 0).trim(), language: 'markdown', title: titleOf(text.closest('immersive-entry-chip')) };
}
"""

CODE_EXTENSIONS = {
    "python": ".py", "py": ".py", "javascript": ".js", "js": ".js", "typescript": ".ts", "ts": ".ts",
    "bash": ".sh", "sh": ".sh", "shell": ".sh", "powershell": ".ps1", "json": ".json", "yaml": ".yaml", "yml": ".yml",
    "html": ".html", "css": ".css", "sql": ".sql", "markdown": ".md", "md": ".md", "java": ".java", "kotlin": ".kt",
    "go": ".go", "rust": ".rs", "c": ".c", "cpp": ".cpp", "csharp": ".cs", "swift": ".swift", "ruby": ".rb", "php": ".php",
}

# Longer answers go to a file, and Claude gets only their start.
MAX_ANSWER_CHARS = 4000
PREVIEW_CHARS = 500

# Gemini's own error messages. Others are found too, but only after a while without a result.
ERROR_ANSWER = re.compile(
    r"encounter(ing|ed) an error|hard time fulfilling|at full capacity|something went wrong|try again later"
    r"|bir hata(yla| ile)? |bir sorun oluştu|tam kapasite|daha sonra tekrar dene", re.IGNORECASE
)

PAGE_SECONDS = 20  # for the page to draw its controls; a slow connection needs most of it
MENU_SECONDS = 3   # for an open menu to fill, or a choice to show
SETTLE_SECONDS = 10  # for the page to finish its requests and changes after a step

NOT_STARTED_SECONDS = 45  # a new chat gets its address within seconds, unless Gemini ignores the prompt

# These took up to 11 minutes for a one-line prompt from this plugin, and showed nothing for the first minutes.
SLOW_MODELS = ("neon", "carbon")
SLOW_ANSWER_SECONDS = 30 * 60

JOB_KINDS = {"create_image": "image", "create_video": "video", "create_music": "music", "canvas": "canvas", "deep_research": "research"}
MEDIA_KINDS = ("image", "video", "music")


class NotAvailableError(RuntimeError):
    """The page shows the feature, but does not allow it now."""


def _find_item(items: list[dict[str, Any]], labels: list[str]) -> dict[str, Any] | None:
    """The menu item with a line equal to a label, or else the first that contains one."""
    wanted = [label.casefold() for label in labels]
    for item in items:
        if any(line.casefold() in wanted for line in item["lines"]):
            return item
    for item in items:
        if any(label in " ".join(item["lines"]).casefold() for label in wanted):
            return item
    return None


def _label(item: dict[str, Any]) -> str:
    return " ".join(item["lines"])


class GeminiController:
    """High-level controller for Gemini Web over Playwright CDP."""

    def __init__(self, browser: BrowserManager) -> None:
        self.browser = browser
        self.jobs = Jobs(browser)
        self.chosen_model: str | None = None  # what the user picked with gemini_select_model; else Auto
        self.chosen_level: str | None = None
        self.poll_interval = float(os.environ.get("GEMINI_POLL_INTERVAL", "0.5"))

    @staticmethod
    def _is_login_url(url: str) -> bool:
        low = (url or "").lower()
        return any(frag.lower() in low for frag in LOGIN_URL_FRAGMENTS)

    @classmethod
    def _assert_logged_in(cls, page: Any) -> None:
        current_url = page.url or ""
        if cls._is_login_url(current_url):
            raise RuntimeError(
                "Google login required! Please sign in manually inside the CDP Chrome "
                f"window ({current_url}), then retry."
            )

    async def get_gemini_page(self, url: str | None = None, force_navigate: bool = False) -> Any:
        job_page = JOB_PAGE.get()
        if job_page is not None:
            self._assert_not_blocked(job_page)
            self._assert_logged_in(job_page)
            return job_page
        context = await self.browser.get_context()
        page = None
        login_page = None
        current = self.browser.current_page
        if current in context.pages:
            self._assert_not_blocked(current)  # or another tab would get the prompt
        for p in sorted(context.pages, key=lambda candidate: candidate is not current):  # the shared tab first
            if p in self.browser.job_pages:
                continue
            p_url = p.url or ""
            if p_url.startswith(GEMINI_BASE_URL):
                page = p
                break
            if self._is_login_url(p_url):
                login_page = p

        if page is None and login_page is not None and not force_navigate:
            await login_page.bring_to_front()
            self._assert_logged_in(login_page)

        target = url or GEMINI_APP_URL
        if page is None:
            page = await context.new_page()
            watch(page)
            await page.goto(target, wait_until="domcontentloaded", timeout=30000)
        elif force_navigate:
            watch(page)
            await page.goto(target, wait_until="domcontentloaded", timeout=30000)

        self.browser.current_page = page
        await page.bring_to_front()
        self._assert_not_blocked(page)
        self._assert_logged_in(page)
        return page

    @staticmethod
    def _assert_not_blocked(page: Any) -> None:
        address = urlsplit(page.url or "")
        if (address.hostname or "").startswith("www.google.") and address.path.startswith("/sorry"):
            raise RuntimeError(
                "Google stopped this tab because of unusual traffic and asks for a human check. Do not try to pass it "
                "and do not retry. Tell the user: they can answer it in the Chrome window, or close that tab and wait a while."
            )

    async def _signed_in(self, page: Any) -> bool | None:
        """None when the page shows neither the account link nor the sign-in link."""
        if await page.locator(SIGNED_IN_SELECTOR).count():
            return True
        if await page.locator(SIGNED_OUT_SELECTOR).count():
            return False
        return None

    async def _wait_for(self, page: Any, check: Callable[[], Awaitable[Any]], seconds: float) -> Any:
        """The first true result of `check`, or its last one when the time is up."""
        for _ in range(int(seconds * 1000 / TICK_MS)):
            found = await check()
            if found:
                return found
            await page.wait_for_timeout(TICK_MS)
        return await check()

    async def _wait_until_loaded(self, page: Any, seconds: float = MENU_SECONDS) -> None:
        """Gemini draws the model picker and the account link a moment after the page loads, and goes on loading."""
        label = None

        async def picker_settled() -> bool:
            nonlocal label
            before, label = label, await self._detect_current_model(page)
            return bool(label) and label == before  # the first label can still change to the account's model

        async def account_shown() -> bool:
            return await self._signed_in(page) is not None

        await self._wait_for(page, picker_settled, seconds)
        await self._wait_for(page, account_shown, MENU_SECONDS)
        await settled(page, SETTLE_SECONDS)

    async def _menu_items(self, page: Any, selector: str) -> list[dict[str, Any]]:
        """The items of an open menu, once two looks in a row show the same. Empty if there is none."""
        items: list[dict[str, Any]] = []

        async def complete() -> bool:
            nonlocal items
            before, items = items, await page.evaluate(MENU_ITEMS_JS, selector)
            return bool(items) and items == before

        await self._wait_for(page, complete, MENU_SECONDS)
        return items

    async def _open_menu(self, page: Any, button: Any, selector: str) -> list[dict[str, Any]]:
        """Click until the menu is there: the page can show a button before it listens to clicks."""
        for _ in range(3):
            await button.click(timeout=5000)
            items = await self._menu_items(page, selector)
            if items:
                return items
            await page.keyboard.press("Escape")
        return []

    async def _close_menu(self, page: Any, selector: str) -> None:
        """Until it is gone, a menu covers the button that opens it. A submenu needs an Escape of its own."""
        for _ in range(2):
            await page.keyboard.press("Escape")
            if await self._wait_until_closed(page, selector):
                return

    async def _wait_until_closed(self, page: Any, selector: str) -> bool:
        async def closed() -> bool:
            return not await page.evaluate(MENU_ITEMS_JS, selector)

        return await self._wait_for(page, closed, MENU_SECONDS)

    async def _usable_item(self, page: Any, selector: str, labels: list[str], items: list[dict[str, Any]]) -> Any:
        """The item with a label. An item can come late, or be off until the account is loaded."""

        async def usable() -> bool:
            nonlocal items
            item = _find_item(items, labels)
            if item is None or item["disabled"]:
                items = await page.evaluate(MENU_ITEMS_JS, selector) or items
                return False
            return True

        if await self._signed_in(page) is not False:
            await self._wait_for(page, usable, MENU_SECONDS)
        return _find_item(items, labels)

    async def _read_list(self, page: Any, script: str) -> list[Any]:
        """The entries that a section of the page shows; it fills a moment after it opens."""
        entries: list[Any] = []

        async def complete() -> bool:
            nonlocal entries
            before, entries = entries, await page.evaluate(script)
            return bool(entries) and entries == before

        await self._wait_for(page, complete, MENU_SECONDS)
        return entries

    async def _click_when_shown(self, page: Any, labels: list[str], roles: tuple[str, ...]) -> str | None:
        return await self._wait_for(page, lambda: self._click_by_labels(page, labels, roles=roles), MENU_SECONDS)

    async def _open_dialog(self, page: Any) -> str | None:
        dialog = await self._first_visible(page, DIALOG_SELECTORS)
        if dialog is None:
            return None
        return re.sub(r"\s+", " ", await dialog.inner_text()).strip()[:160] or "(no text)"

    async def _assert_no_dialog(self, page: Any) -> None:
        dialog = await self._open_dialog(page)
        if dialog:
            raise RuntimeError(f"A dialog covers Gemini. Ask the user to answer it in the Chrome window: \"{dialog}\"")

    async def _not_available(self, page: Any, what: str, items: list[dict[str, Any]]) -> NotAvailableError:
        usable = [_label(i) for i in items if not i["disabled"]]
        reason = SIGNED_OUT_NOTE if await self._signed_in(page) is False else "The account may not include it, or a limit was reached."
        return NotAvailableError(f"{what} is not available now. {reason} Usable in this menu: {usable or 'nothing'}.")

    async def _click_plus_item(self, page: Any, labels: list[str], what: str) -> str:
        """Open the '+' menu and click an item, unless it is already on."""
        items = await self._open_plus_menu(page)
        item = await self._usable_item(page, MENU_ITEM_SELECTOR, labels, items)
        if item is None or item["disabled"]:
            error = await self._not_available(page, what, items)
            await self._close_menu(page, MENU_ITEM_SELECTOR)
            raise error
        if item["checked"]:
            await self._close_menu(page, MENU_ITEM_SELECTOR)
        else:
            await page.locator(MENU_ITEM_SELECTOR).nth(item["index"]).click(timeout=5000)
        return _label(item)

    async def _note_if_signed_out(self, page: Any, result: dict[str, Any]) -> dict[str, Any]:
        if await self._signed_in(page) is False:
            result.update(signed_in=False, note=SIGNED_OUT_NOTE)
        return result

    async def _first_visible(self, page: Any, selectors: list[str]) -> Any | None:
        for sel in selectors:
            try:
                loc = page.locator(sel).first
                if await loc.is_visible():
                    return loc
            except Exception:
                continue
        return None

    async def _click_by_labels(
        self,
        page: Any,
        labels: list[str],
        roles: tuple[str, ...] = ("menuitem", "menuitemradio", "option", "button", "link", "tab"),
        exact: bool = False,
    ) -> str | None:
        for label in labels:
            pattern = re.compile(rf"^{re.escape(label)}$" if exact else re.escape(label), re.IGNORECASE)
            for role in roles:
                try:
                    loc = page.get_by_role(role, name=pattern).first
                    if await loc.is_visible():
                        await loc.click(timeout=5000)
                        return label
                except Exception:
                    continue
            try:
                loc = page.get_by_text(pattern).first
                if await loc.is_visible():
                    await loc.click(timeout=5000)
                    return label
            except Exception:
                continue
        return None

    async def _ensure_sidebar_open(self, page: Any) -> None:
        closed = page.locator(SIDEBAR_CLOSED_SELECTOR).first
        if await closed.is_visible():  # closed, it still shows icons, but no chats
            await closed.click(timeout=3000)
            for _ in range(20):
                await page.wait_for_timeout(250)
                if await page.locator('[data-test-id="conversation"]').count():
                    break
            return
        for label in SIDEBAR_SECTIONS["new_chat"]["labels"]:
            try:
                if await page.get_by_text(re.compile(re.escape(label), re.IGNORECASE)).first.is_visible():
                    return
            except Exception:
                pass
        toggle = await self._first_visible(page, SIDEBAR_TOGGLE_SELECTORS)
        if toggle is not None:
            await toggle.click(timeout=3000)
            await page.wait_for_timeout(400)

    async def _open_plus_menu(self, page: Any) -> list[dict[str, Any]]:
        await self._assert_no_dialog(page)
        if _find_item(await page.evaluate(MENU_ITEMS_JS, MENU_ITEM_SELECTOR), UPLOAD_MENU_LABELS["upload_files"]):
            return await self._menu_items(page, MENU_ITEM_SELECTOR)
        trigger = await self._wait_for(page, lambda: self._first_visible(page, PLUS_MENU_SELECTORS), PAGE_SECONDS)
        if trigger is None:
            plus_btn = page.get_by_role(
                "button", name=re.compile(r"add|plus|upload|tool|ekle|araç", re.IGNORECASE)
            ).first
            if await plus_btn.is_visible():
                trigger = plus_btn
        if trigger is None:
            raise RuntimeError("Could not find the '+' tools/upload menu button. Use browser_snapshot.")
        items = await self._open_menu(page, trigger, MENU_ITEM_SELECTOR)
        if not items:
            raise RuntimeError("The '+' menu did not open. Use browser_snapshot.")
        return items

    async def _is_generating(self, page: Any) -> bool:
        if await self._first_visible(page, STOP_BUTTON_SELECTORS) is not None:
            return True
        return bool(await page.evaluate(PENDING_RESPONSE_JS))

    async def _extract_latest_text(self, page: Any) -> str:
        for sel in RESPONSE_TEXT_SELECTORS:
            try:
                nodes = page.locator(sel)
                count = await nodes.count()
                if count > 0:
                    text = await nodes.nth(count - 1).inner_text()
                    if text and text.strip():
                        return text.strip()
            except Exception:
                continue
        return ""

    async def _latest_answer(self, page: Any) -> tuple[int, str]:
        """The number of answers and the last one: Gemini can give the same answer twice."""
        return await page.locator(RESPONSE_TEXT_SELECTORS[0]).count(), await self._extract_latest_text(page)

    async def _extract_code_blocks(self, page: Any, only_latest: bool = True) -> list[dict[str, str]]:
        js = """
        (onlyLatest) => {
          const containers = onlyLatest
            ? (() => { const all = document.querySelectorAll('model-response'); return all.length ? [all[all.length - 1]] : [document]; })()
            : [document];
          const blocks = [];
          for (const root of containers) {
            root.querySelectorAll('pre').forEach((pre, i) => {
              const codeEl = pre.querySelector('code') || pre;
              const langMatch = (codeEl.className || '').match(/language-([a-zA-Z0-9_+-]+)/);
              const header = pre.closest('code-block')?.querySelector('.code-block-decoration, .header, span')?.innerText?.trim();
              const language = (langMatch && langMatch[1]) || header || 'text';
              const content = (codeEl.innerText || codeEl.textContent || '').trim();
              if (content) blocks.push({ index: i, language, content });
            });
          }
          return blocks;
        }
        """
        try:
            return await page.evaluate(js, only_latest)
        except Exception:
            return []

    async def _detect_current_model(self, page: Any) -> str | None:
        picker = await self._first_visible(page, MODEL_PICKER_SELECTORS)
        if picker is None:
            return None
        try:
            txt = (await picker.inner_text()).strip()
            return re.sub(r"\s+", " ", txt) or None
        except Exception:
            return None

    async def _detect_canvas_open(self, page: Any) -> bool:
        return (await self._first_visible(page, CANVAS_PANEL_SELECTORS)) is not None

    async def status(self) -> dict[str, Any]:
        page = await self.get_gemini_page()
        await self._wait_until_loaded(page)
        result = {
            "connected": True,
            "signed_in": await self._signed_in(page),
            "url": page.url,
            "title": await page.title(),
            "prompt_ready": (await self._first_visible(page, PROMPT_INPUT_SELECTORS)) is not None,
            "generating": await self._is_generating(page),
            "current_model": await self._detect_current_model(page),
            "canvas_open": await self._detect_canvas_open(page),
        }
        dialog = await self._open_dialog(page)
        if dialog:
            result["blocking_dialog"] = f"The user must answer this in the Chrome window: {dialog}"
        return await self._note_if_signed_out(page, result)

    async def open(self, url: str | None = None, new_chat: bool = True, temporary: bool = False) -> dict[str, Any]:
        target = url or GEMINI_APP_URL
        page = await self.get_gemini_page(url=target, force_navigate=(new_chat or bool(url)))
        await self._wait_until_loaded(page)

        if temporary:
            temp_btn = await self._first_visible(page, TEMP_CHAT_SELECTORS)
            if temp_btn is not None:
                await temp_btn.click(timeout=5000)
                await page.wait_for_timeout(600)
            else:
                return {
                    "url": page.url,
                    "temporary_requested": True,
                    "temporary_activated": False,
                    "note": "Temporary chat button not found directly; run browser_snapshot.",
                }

        return {
            "url": page.url,
            "title": await page.title(),
            "current_model": await self._detect_current_model(page),
            "temporary": temporary,
        }

    async def select_model(self, model: str | None = None, list_only: bool = False) -> dict[str, Any]:
        page = await self.get_gemini_page()
        await self._wait_until_loaded(page, PAGE_SECONDS)
        await self._assert_no_dialog(page)
        picker = await self._first_visible(page, MODEL_PICKER_SELECTORS)
        if picker is None:
            raise RuntimeError("Model selector dropdown not found. Use browser_snapshot.")

        previous = await self._detect_current_model(page)
        if model and not list_only and (previous or "").casefold() == model.casefold():
            return {"previous_model": previous, "selected_model": previous}
        options = await self._open_model_menu(page, picker)
        listing: dict[str, Any] = {"available_models": [_label(o) for o in options if not o["disabled"]]}
        unavailable = [_label(o) for o in options if o["disabled"]]
        if unavailable:
            listing["unavailable_models"] = unavailable

        if list_only or not model:
            await self._close_menu(page, MODEL_OPTION_SELECTOR)
            return await self._note_if_signed_out(page, {"current_model": previous, **listing})

        option = await self._usable_item(page, MODEL_OPTION_SELECTOR, [model], options)
        if option is None or option["disabled"]:
            error = (
                RuntimeError(f"Model '{model}' not found. Available models: {listing['available_models']}")
                if option is None
                else await self._not_available(page, f"Model '{_label(option)}'", options)
            )
            await self._close_menu(page, MODEL_OPTION_SELECTOR)
            raise error

        await self._choose_model_option(page, picker, option)
        return {"previous_model": previous, "selected_model": await self._detect_current_model(page) or model, **listing}

    async def _choose_model_option(self, page: Any, picker: Any, option: dict[str, Any]) -> None:
        """Click an option of the open model menu, and wait until the page has taken it over."""
        if option["checked"]:
            await self._close_menu(page, MODEL_OPTION_SELECTOR)
            return
        await page.locator(MODEL_OPTION_SELECTOR).nth(option["index"]).click(timeout=5000)
        if not await self._wait_until_closed(page, MODEL_OPTION_SELECTOR):
            await self._close_menu(page, MODEL_OPTION_SELECTOR)

        async def shown() -> bool:
            label = (await self._detect_current_model(page) or "").casefold()
            return any(line.casefold() == label for line in option["lines"])

        if not await self._wait_for(page, shown, MENU_SECONDS):
            # The button can have a shorter name than the menu. By position: a "New" badge can go away.
            now = await self._open_model_menu(page, picker)
            await self._close_menu(page, MODEL_OPTION_SELECTOR)
            if not any(o["checked"] and o["index"] == option["index"] for o in now):
                raise RuntimeError(f"Gemini did not switch to '{_label(option)}'. It still uses '{await self._detect_current_model(page)}'.")
        await settled(page, SETTLE_SECONDS)  # Gemini saves the choice and loads what the model needs

    async def choose_model(self, model: str | None = None, list_only: bool = False, thinking_level: str | None = None) -> dict[str, Any]:
        """The gemini_select_model tool: the choice also holds for the next prompts of this session."""
        if list_only:
            return await self.select_model(list_only=True)
        model = model or (self.chosen_model if thinking_level else None)
        self._check_level(model, thinking_level)
        result = await self.select_model(model=model)
        if thinking_level:
            result["selected_model"] = await self._select_thinking_level(await self.get_gemini_page(), thinking_level)
        if model:
            self.chosen_model, self.chosen_level = model, thinking_level
        return result

    def _check_level(self, model: str | None, level: str | None) -> None:
        if level and (not model or self._is_auto(model)):
            raise ValueError("Auto sets the thinking level itself. To choose a level, also name a model, for example Helium.")

    async def _select_thinking_level(self, page: Any, level: str) -> str | None:
        """Set how long the current model thinks. Returns the model as the page now shows it."""
        labels = [label.casefold() for label in THINKING_LEVEL_LABELS[level]]

        async def set_now() -> bool:
            shown = (await self._detect_current_model(page) or "").casefold().split()
            if level != "low":
                return any(label in shown for label in labels)
            return bool(shown) and not any(name.casefold() in shown for names in THINKING_LEVEL_LABELS.values() for name in names)

        if await set_now():
            return await self._detect_current_model(page)
        for _ in range(2):  # the second look checks the choice in the menu, if the button does not show it
            option = await self._open_level_menu(page, labels)
            if option["checked"]:
                await self._close_menu(page, MODEL_OPTION_SELECTOR)
                await settled(page, SETTLE_SECONDS)
                return await self._detect_current_model(page)
            await page.locator(MODEL_OPTION_SELECTOR).nth(option["index"]).click(timeout=5000)
            if not await self._wait_until_closed(page, MODEL_OPTION_SELECTOR):
                await self._close_menu(page, MODEL_OPTION_SELECTOR)
            if await self._wait_for(page, set_now, MENU_SECONDS):
                await settled(page, SETTLE_SECONDS)
                return await self._detect_current_model(page)
        raise RuntimeError(f"Gemini did not switch to the thinking level '{level}'. Nothing was sent.")

    async def _open_level_menu(self, page: Any, labels: list[str]) -> dict[str, Any]:
        """Open the model menu and its submenu. Returns the item of the level."""
        picker = await self._first_visible(page, MODEL_PICKER_SELECTORS)
        if picker is None:
            raise RuntimeError("Model selector dropdown not found. Use browser_snapshot.")
        await self._open_model_menu(page, picker)
        found: dict[str, Any] | None = None

        async def shown() -> bool:
            nonlocal found
            items = await page.evaluate(MENU_ITEMS_JS, MODEL_OPTION_SELECTOR)
            found = next((i for i in items if i["lines"][0].casefold() in labels), None)
            return found is not None

        submenu = await page.evaluate(MENU_ITEMS_JS, THINKING_LEVEL_MENU_SELECTOR)
        if submenu:
            await page.locator(THINKING_LEVEL_MENU_SELECTOR).nth(submenu[-1]["index"]).click(timeout=5000)
            await self._wait_for(page, shown, MENU_SECONDS)
        if found is None or found["disabled"]:
            await self._close_menu(page, MODEL_OPTION_SELECTOR)
            raise NotAvailableError(f"Gemini does not offer this thinking level for '{await self._detect_current_model(page)}' now. Nothing was sent.")
        return found

    async def _select_auto(self, page: Any) -> None:
        """Use Auto if Gemini offers it now. Signed out, it may not; then the current model stays."""
        await self._wait_until_loaded(page, PAGE_SECONDS)
        if await self._uses_auto(page):
            return
        labels = [label.casefold() for label in AUTO_MODEL_LABELS]
        picker = await self._first_visible(page, MODEL_PICKER_SELECTORS)
        if picker is None:
            return
        options = await self._open_model_menu(page, picker)
        for option in options:
            if any(line.casefold() in labels for line in option["lines"]) and not option["disabled"]:
                await self._choose_model_option(page, picker, option)
                return
        await self._close_menu(page, MODEL_OPTION_SELECTOR)

    async def _open_model_menu(self, page: Any, picker: Any) -> list[dict[str, Any]]:
        options = await self._open_menu(page, picker, MODEL_OPTION_SELECTOR)
        if not options:
            raise RuntimeError("The model menu did not open. Use browser_snapshot.")
        return options

    async def select_tool(self, tool: str, clear: bool = False) -> dict[str, Any]:
        page = await self.get_gemini_page()
        if clear:
            close_btn = await self._first_visible(page, DESELECT_TOOL_SELECTORS)
            if close_btn is not None:
                await close_btn.click(timeout=3000)
                return {"cleared": True}
            return {"cleared": False, "note": "No active tool chip close button was visible."}

        if tool not in TOOL_MODE_LABELS:
            raise ValueError(f"Unknown tool '{tool}'. Valid tools: {list(TOOL_MODE_LABELS.keys())}")

        clicked = await self._click_plus_item(page, TOOL_MODE_LABELS[tool], f"Tool '{tool}'")
        await self._wait_for(page, lambda: self._first_visible(page, DESELECT_TOOL_SELECTORS), 2)
        await settled(page, SETTLE_SECONDS)
        return {"tool": tool, "matched_label": clicked, "active": True}

    async def upload_files(self, file_paths: list[str]) -> dict[str, Any]:
        if not file_paths:
            raise ValueError("Provide at least one local file path.")
        resolved: list[str] = []
        for raw_path in file_paths:
            p = Path(raw_path).expanduser().resolve()
            if not p.exists():
                raise FileNotFoundError(f"File not found: {p}")
            resolved.append(str(p))

        page = await self.get_gemini_page()
        uploaded_via = "file_chooser"
        try:
            await self._open_plus_menu(page)  # first, so that the time below is for the file chooser only
            async with page.expect_file_chooser(timeout=15000) as fc_info:
                await self._click_plus_item(page, UPLOAD_MENU_LABELS["upload_files"], "Uploading files")
            file_chooser = await fc_info.value
            await file_chooser.set_files(resolved)
        except NotAvailableError:
            raise
        except Exception:
            file_input = page.locator('input[type="file"]').first
            if await file_input.count() == 0:
                raise RuntimeError("Could not trigger file upload via '+' menu or input[type='file'].")
            await file_input.set_input_files(resolved)
            uploaded_via = "direct_input"

        await page.wait_for_timeout(1200)
        for _ in range(240):  # up to a minute: a prompt sent earlier would go without the file
            if await self._first_visible(page, UPLOAD_PROGRESS_SELECTORS) is None:
                break
            await page.wait_for_timeout(250)
        else:
            raise RuntimeError("The upload did not finish within a minute. Check the page with browser_snapshot.")
        await settled(page, SETTLE_SECONDS)
        return {"uploaded_files": resolved, "count": len(resolved), "method": uploaded_via}

    async def add_from_drive(self, query: str | None = None, select_first: bool = False) -> dict[str, Any]:
        page = await self.get_gemini_page()
        clicked = await self._click_plus_item(page, UPLOAD_MENU_LABELS["add_from_drive"], "Adding from Drive")

        await page.wait_for_timeout(1500)
        info: dict[str, Any] = {"picker_opened": True, "matched_label": clicked, "query": query, "selected": False}

        if query:
            picker_frame = next((f for f in page.frames if "picker" in (f.url or "").lower()), None)
            if picker_frame is not None:
                search_box = picker_frame.locator('input[type="text"], input[aria-label*="Search" i]').first
                if await search_box.is_visible():
                    await search_box.click()
                    await search_box.fill(query)
                    await page.keyboard.press("Enter")
                    await page.wait_for_timeout(1200)
                    info["searched_in_picker"] = True
                    if select_first:
                        item = picker_frame.locator('[role="option"], [role="gridcell"], [role="row"]').first
                        if await item.is_visible():
                            await item.dblclick()
                            await page.wait_for_timeout(800)
                            info["selected"] = True
            else:
                info["note"] = "Drive picker opened. Use browser_snapshot or @Google Drive in gemini_ask."
        return info

    async def more_uploads(self, option: str | None = None) -> dict[str, Any]:
        page = await self.get_gemini_page()
        await self._click_plus_item(page, UPLOAD_MENU_LABELS["more_uploads"], "More uploads")

        if option:
            sub_clicked = await self._click_when_shown(page, [option], roles=("menuitem", "button", "option"))
            if not sub_clicked:
                raise RuntimeError(f"Submenu option '{option}' not found under More uploads.")
            await page.wait_for_timeout(500)
            return {"opened": True, "selected_option": sub_clicked}

        await page.wait_for_timeout(450)
        items = await page.evaluate(
            """() => Array.from(document.querySelectorAll('[role="menuitem"], .mat-mdc-menu-item'))
              .filter(el => el.getBoundingClientRect().width > 0)
              .map(el => (el.innerText || '').replace(/\\s+/g, ' ').trim())
              .filter(Boolean)"""
        )
        return {"opened": True, "visible_options": items}

    def waits(self, tool_mode: str | None, wait_for_completion: bool | None, model: str | None = None) -> bool:
        """Media and the slow models take minutes, so they run in the background unless the caller wants to wait."""
        if wait_for_completion is not None:
            return wait_for_completion
        return JOB_KINDS.get(tool_mode or "") not in MEDIA_KINDS and not self._is_slow(model or self.chosen_model)

    @staticmethod
    def _is_slow(model: str | None) -> bool:
        return any(name in (model or "").casefold() for name in SLOW_MODELS)

    @staticmethod
    def _is_auto(model: str | None) -> bool:
        return (model or "").casefold() in [label.casefold() for label in AUTO_MODEL_LABELS]

    async def _uses_auto(self, page: Any) -> bool:
        return self._is_auto(await self._detect_current_model(page))

    async def _refused(self, page: Any, before: tuple[int, str], sent_at: float, new_chat: bool, model: str | None) -> str | None:
        """Why there will be no answer: Gemini's error, no reaction in a new chat, or a slow model that is out of time."""
        latest = await self._latest_answer(page)
        answer = latest[1]
        if answer and latest != before:
            error = len(answer) < 300 and ERROR_ANSWER.search(answer) and not await self._is_generating(page)
            return answer if error else None
        waited = time.monotonic() - sent_at
        if self._is_slow(model):  # silence means nothing here
            return f"(no answer in {SLOW_ANSWER_SECONDS // 60} minutes)" if waited > SLOW_ANSWER_SECONDS else None
        if new_chat and waited > NOT_STARTED_SECONDS and page.url.split("?")[0].rstrip("/") == GEMINI_APP_URL:
            return f"(no reaction in {NOT_STARTED_SECONDS} seconds)"
        return None

    async def _switch_to_auto(self, page: Any, reason: str, new_chat: bool, refused_by: str | None) -> dict[str, Any] | None:
        """Prepare to send a refused prompt again with Auto. None if Auto was used already or is not offered."""
        if self._is_auto(refused_by):
            return None
        await self.stop_generation()
        await self._select_auto(page)
        if not await self._uses_auto(page):
            return None
        if new_chat:  # without the failed attempt in the chat
            await page.goto(GEMINI_APP_URL, wait_until="domcontentloaded", timeout=30000)
            await self._wait_until_loaded(page)
        return {
            "refused_by": refused_by,
            "model_note": f"{refused_by} did not answer the prompt, so it was sent again with Auto. Tell the user. The reason: {reason!r}",
        }

    async def _select_image_options(self, page: Any, options: list[list[str]]) -> None:
        """Choose the aspect ratio and the format in the menus below the prompt box. Each option is a list of its labels."""
        chips = page.locator(IMAGE_OPTION_CHIPS)
        for _ in range(12):
            if await chips.count():
                break
            await page.wait_for_timeout(250)
        for labels in options:
            offered: list[str] = []
            if not await self._select_image_option(page, chips, labels, offered):
                raise RuntimeError(f"Gemini does not offer '{labels[0]}' for images now. It offers: {offered}. Nothing was sent.")

    async def _select_image_option(self, page: Any, chips: Any, labels: list[str], offered: list[str]) -> bool:
        wanted = [label.casefold() for label in labels]
        for number in range(await chips.count()):
            for attempt in range(2):  # the second look checks that the choice holds
                await chips.nth(number).click(timeout=5000)
                await page.wait_for_timeout(500)
                items = await page.evaluate(MENU_ITEMS_JS, IMAGE_OPTION_ITEMS)
                item = next((i for i in items if any(line.casefold() in wanted for line in i["lines"])), None)
                if item is None or item["checked"] or item["disabled"] or attempt:
                    await page.keyboard.press("Escape")
                    await page.wait_for_timeout(300)
                    if item is None:
                        offered += [_label(i) for i in items]
                        break
                    return bool(item["checked"])
                await page.locator(IMAGE_OPTION_ITEMS).nth(item["index"]).click(timeout=5000)
                await page.wait_for_timeout(500)
        return False

    async def _submit(
        self, prompt: str, tool_mode: str | None, model: str | None, files: list[str] | None, auto: bool = False,
        options: list[list[str]] | None = None, level: str | None = None,
    ) -> tuple[Any, tuple[int, str], str | None]:
        """Send the prompt. Returns the page, the latest answer before it, and the model it was sent with."""
        page = await self.get_gemini_page()
        await self._assert_no_dialog(page)
        if model is None:
            model, level = self.chosen_model, level or self.chosen_level
        if model and not auto:
            await self.select_model(model=model)
            if level:
                await self._select_thinking_level(page, level)
        else:
            await self._select_auto(page)
        used = await self._detect_current_model(page)
        if tool_mode and tool_mode != "none":
            await self.select_tool(tool=tool_mode)
        if files:
            await self.upload_files(files)

        input_box = await self._wait_for(page, lambda: self._first_visible(page, PROMPT_INPUT_SELECTORS), PAGE_SECONDS)
        if input_box is None:
            raise RuntimeError("Gemini prompt input box not found. Check the page with browser_snapshot.")

        await input_box.click(timeout=5000)
        if options:
            await self._select_image_options(page, options)
            await input_box.click(timeout=5000)
        await page.keyboard.insert_text(prompt)

        async def text_is_there() -> bool:
            return bool((await input_box.evaluate("el => el.value ?? el.innerText") or "").strip())

        if not await self._wait_for(page, text_is_there, MENU_SECONDS):
            raise RuntimeError("The prompt did not reach Gemini's input box. Nothing was sent.")
        await settled(page, SETTLE_SECONDS)
        # The send button comes with the text. The click waits until the button is on.
        send_btn = await self._wait_for(page, lambda: self._first_visible(page, SEND_BUTTON_SELECTORS), MENU_SECONDS)
        before = await self._latest_answer(page)
        if send_btn is not None:
            await send_btn.click(timeout=15000)
        else:
            await page.keyboard.press("Enter")
        await page.wait_for_timeout(1500)
        return page, before, used

    async def _ask_in_background(
        self, prompt: str, kind: str, tool_mode: str | None = None, model: str | None = None,
        files: list[str] | None = None, new_chat: bool = True, save_path: str | None = None, output_dir: str | None = None,
        options: list[list[str]] | None = None, level: str | None = None,
    ) -> dict[str, Any]:
        """Send the prompt in a tab of its own and save the result when it is ready."""
        current = self.browser.current_page
        url = GEMINI_APP_URL
        if not new_chat and current is not None and (current.url or "").startswith(GEMINI_BASE_URL):
            url = current.url  # go on with that chat
        ticks = 0  # how often Gemini was idle without a result
        before = (0, "")
        approved = False
        sent_at = 0.0
        fresh = url == GEMINI_APP_URL
        switched: dict[str, Any] = {}
        used: str | None = None
        animated = IMAGE_FORMAT_LABELS["gif"] in (options or [])  # takes minutes, like a video

        async def submit() -> dict[str, Any]:
            nonlocal before, sent_at, used
            page = await self.get_gemini_page()
            await self._wait_until_loaded(page)
            _, before, used = await self._submit(prompt, tool_mode, model, files, options=options, level=level)
            sent_at = time.monotonic()
            return {"model": used}

        async def collect() -> dict[str, Any] | None:
            nonlocal ticks, approved, before, sent_at, used
            page = await self.get_gemini_page()
            reason = await self._refused(page, before, sent_at, fresh, used)
            if reason:
                try:
                    switch = None if switched else await self._switch_to_auto(page, reason, fresh, used)
                    if switch:
                        switched.update(switch)
                        _, before, used = await self._submit(prompt, tool_mode, None, files, auto=True, options=options)
                        sent_at, ticks, approved = time.monotonic(), 0, False
                        return None
                except Exception as exc:  # never send it a third time
                    raise JobFailed(f"Gemini refused the prompt ({reason!r}), and sending it again with Auto failed: {exc}") from exc
                also = f" {switched['refused_by']} had refused it too." if switched else ""
                raise JobFailed(f"Gemini answered with an error.{also} Its tab is still open. Its answer: {reason!r}")
            if kind == "research":
                if await self._research_phase(page) == "AWAITING_APPROVAL":
                    if not approved:
                        approved = await self._click_by_labels(page, DEEP_RESEARCH_START_LABELS, roles=("button",)) is not None
                    return None
            if await self._is_generating(page):
                ticks = 0
                return None
            latest = await self._latest_answer(page)
            answer = latest[1]
            result = None
            if kind == "research":
                report = await self._research_report(page) if approved else None
                result = await self._report_result(page, report, save_path) if report else None
            elif kind in MEDIA_KINDS:
                media = await self.media("download_latest", output_dir=output_dir, only=kind, animated=animated)
                result = {"files": media["files"]} if media["files"] and not media.get("failed") else None
            elif kind == "canvas" and await self._detect_canvas_open(page):
                await page.wait_for_timeout(1000)
                result = {"saved_to": (await self.canvas("save", save_path=save_path))["saved_to"]}
            elif kind == "answer" and ticks:  # the second look, so the text is complete
                if answer and latest != before:
                    result = await self._save_answer(page, output_dir)
            ticks += 1
            patience = {"image": 200 if animated else 20, "video": 200, "music": 200, "research": 8}.get(kind, 20)
            if result is None and ticks > patience:
                raise JobFailed(f"Gemini made no {kind}. Its tab is still open. Its last answer: {answer[:300]!r}")
            if result is not None and switched:
                result = {**result, **switched, "model": used}
            return result

        research = kind == "research"
        minutes = 75 if research else 60 if self._is_slow(model or self.chosen_model) else 30  # 60: also time for Auto
        return await self.jobs.start(
            kind, prompt, url, submit, collect,
            interval=self.poll_interval * (30 if research else 6), timeout=minutes * 60,
        )

    async def ask(
        self,
        prompt: str,
        tool_mode: str | None = None,
        model: str | None = None,
        files: list[str] | None = None,
        new_chat: bool = False,
        wait_for_completion: bool | None = None,
        timeout_seconds: int = 180,
        output_dir: str | None = None,
        aspect_ratio: str | None = None,
        image_format: str | None = None,
        thinking_level: str | None = None,
    ) -> dict[str, Any]:
        options = ([[aspect_ratio]] if aspect_ratio else []) + ([IMAGE_FORMAT_LABELS[image_format]] if image_format else [])
        if options and tool_mode != "create_image":
            raise ValueError("aspect_ratio and image_format work only with tool_mode create_image.")
        self._check_level(model or self.chosen_model, thinking_level)
        if not self.waits(tool_mode, wait_for_completion, model):
            return await self._ask_in_background(
                prompt, JOB_KINDS.get(tool_mode or "", "answer"), tool_mode, model, files, new_chat, output_dir=output_dir,
                options=options, level=thinking_level,
            )
        if new_chat:
            await self.open(new_chat=True)
        page, before, used = await self._submit(prompt, tool_mode, model, files, options=options, level=thinking_level)
        sent_at = time.monotonic()
        switched: dict[str, Any] = {}

        deadline = time.monotonic() + timeout_seconds
        last_seen = before
        stable_ticks = 0

        while time.monotonic() < deadline:
            generating = await self._is_generating(page)
            reason = None if switched else await self._refused(page, before, sent_at, new_chat, used)
            if reason:
                switched = await self._switch_to_auto(page, reason, new_chat, used) or {}
                if not switched:
                    break
                _, before, used = await self._submit(prompt, tool_mode, None, files, auto=True, options=options)
                last_seen, stable_ticks = before, 0
                continue
            current = await self._latest_answer(page)
            if not generating and current[1] and current != before:
                if current == last_seen:
                    stable_ticks += 1
                    if stable_ticks >= 2:
                        break
                else:
                    stable_ticks = 0
                    last_seen = current
            else:
                last_seen = current
                stable_ticks = 0
            await asyncio.sleep(self.poll_interval)

        final_text = await self._extract_latest_text(page)
        code_blocks = await self._extract_code_blocks(page, only_latest=True)
        result = {
            "status": "GENERATING" if await self._is_generating(page) else "COMPLETED",
            "url": page.url,
            "model": used,
            "tool_mode": tool_mode or "none",
            "code_blocks_count": len(code_blocks),
            "canvas_open": await self._detect_canvas_open(page),
            **switched,
        }
        result.update(await self._answer(page, final_text, finished=result["status"] == "COMPLETED"))
        return await self._note_if_signed_out(page, result)

    async def _answer(self, page: Any, text: str, finished: bool = True) -> dict[str, Any]:
        """The answer, or for a long one its start and the file with all of it."""
        if await self._detect_canvas_open(page):  # the answer also contains the Canvas
            text = await page.evaluate(ANSWER_MARKDOWN_JS) or text
        if len(text) <= MAX_ANSWER_CHARS:
            return {"response": text}
        short = {"char_count": len(text), "response_start": text[:PREVIEW_CHARS]}
        return {**short, **(await self._save_answer(page))} if finished else short

    async def _save_answer(self, page: Any, output_dir: str | None = None) -> dict[str, Any]:
        text = await page.evaluate(ANSWER_MARKDOWN_JS) or await self._extract_latest_text(page)
        if not text:
            raise RuntimeError("There is no answer to save.")
        out = self.browser.output.save("answer", await self._chat_title(page), ".md", text.encode("utf-8"), folder=output_dir)
        return {"saved_to": str(out)}

    async def read_response(self, all_messages: bool = False, include_code_blocks: bool = False) -> dict[str, Any]:
        page = await self.get_gemini_page()
        result: dict[str, Any] = {
            "status": "GENERATING" if await self._is_generating(page) else "COMPLETED",
            "url": page.url,
            "model": await self._detect_current_model(page),
            "canvas_open": await self._detect_canvas_open(page),
        }
        if all_messages:
            messages = await page.evaluate(
                """() => {
                  const turns = [];
                  document.querySelectorAll('user-query, model-response').forEach((n, idx) => {
                    const role = n.tagName.toLowerCase() === 'user-query' ? 'user' : 'model';
                    const text = (n.innerText || '').trim();
                    if (text) turns.push({ index: idx, role, text });
                  });
                  return turns;
                }"""
            )
            result["message_count"] = len(messages)
            if sum(len(m["text"]) for m in messages) <= MAX_ANSWER_CHARS:
                result["messages"] = messages
            else:
                text = "\n\n".join(f"## {m['role'].capitalize()}\n\n{m['text']}" for m in messages)
                out = self.browser.output.save("answer", f"{await self._chat_title(page)} chat", ".md", text.encode("utf-8"))
                result["saved_to"] = str(out)
        else:
            text = await self._extract_latest_text(page)
            result.update(await self._answer(page, text, finished=result["status"] == "COMPLETED"))
        if include_code_blocks:
            result["code_blocks"] = await self._extract_code_blocks(page, only_latest=not all_messages)
        return result

    async def stop_generation(self) -> dict[str, Any]:
        page = await self.get_gemini_page()
        stop_btn = await self._first_visible(page, STOP_BUTTON_SELECTORS)
        if stop_btn is None:
            return {"stopped": False, "note": "No active generation was running."}
        await stop_btn.click(timeout=3000)
        await page.wait_for_timeout(400)
        return {"stopped": True, "url": page.url}

    async def list_chats(self, query: str | None = None, limit: int = 30) -> dict[str, Any]:
        page = await self.get_gemini_page()
        await self._wait_until_loaded(page)
        await self._ensure_sidebar_open(page)
        chats = await self._read_list(page,
            """() => {
              const items = new Map();
              for (const el of document.querySelectorAll(
                '[data-test-id="conversation"] a[href*="/app/"], .conversation-items-container a[href*="/app/"], nav a[href*="/app/"]'
              )) {
                const title = (el.innerText || el.getAttribute('aria-label') || '').replace(/\\s+/g, ' ').trim();
                const href = el.getAttribute('href');
                if (!title || items.has(href)) continue;
                const row = el.closest('[data-test-id="conversation"]') || el;  // the pin sits next to the link
                const pinned = Boolean(row.querySelector('mat-icon[fonticon="push_pin"], mat-icon[fonticon="keep"]'));
                items.set(href, { title, href, pinned });
              }
              return Array.from(items.values());
            }"""
        )
        if query:
            q = query.lower()
            chats = [c for c in chats if q in c["title"].lower()]
        chats = chats[:limit]
        return await self._note_if_signed_out(page, {"count": len(chats), "chats": chats})

    async def open_chat(self, title: str | None = None, url: str | None = None) -> dict[str, Any]:
        if url:
            return await self.open(url=url, new_chat=False)
        if not title:
            raise ValueError("Provide either 'title' or 'url'.")
        page = await self.get_gemini_page()
        await self._ensure_sidebar_open(page)
        clicked = await self._click_by_labels(page, [title], roles=("link", "button"))
        if not clicked:
            search_btn = await self._first_visible(page, SEARCH_CHAT_SELECTORS)
            if search_btn is not None:
                await search_btn.click(timeout=3000)
                await page.wait_for_timeout(400)
                await page.keyboard.insert_text(title)
                clicked = await self._click_when_shown(page, [title], roles=("link", "button", "option"))
        if not clicked:
            raise RuntimeError(f"Chat matching '{title}' not found in sidebar.")
        await page.wait_for_timeout(1000)
        return {"opened": True, "matched": clicked, "url": page.url}

    async def navigate_section(self, section: str) -> dict[str, Any]:
        if section not in SIDEBAR_SECTIONS:
            raise ValueError(f"Unknown section '{section}'. Valid sections: {list(SIDEBAR_SECTIONS.keys())}")
        spec = SIDEBAR_SECTIONS[section]
        page = await self.get_gemini_page()
        await self._ensure_sidebar_open(page)
        clicked = await self._click_by_labels(page, spec["labels"], roles=("link", "button", "menuitem"))  # type: ignore[arg-type]
        if not clicked and spec.get("url"):
            await page.goto(str(spec["url"]), wait_until="domcontentloaded", timeout=30000)
            clicked = str(spec["url"])
        if not clicked:
            raise RuntimeError(f"Could not navigate to section '{section}'.")
        await page.wait_for_timeout(1000)
        return {"section": section, "url": page.url, "title": await page.title()}

    async def notebooks(self, action: str, name: str | None = None) -> dict[str, Any]:
        page = await self.get_gemini_page()
        await self._ensure_sidebar_open(page)
        if action == "list":
            items = await self._read_list(page,
                """() => {
                  const results = [];
                  let inSection = false;
                  for (const el of document.querySelectorAll('a[href*="notebook"], [data-test-id*="notebook"], nav [role="listitem"], nav a, nav button')) {
                    const txt = (el.innerText || '').replace(/\\s+/g, ' ').trim();
                    const href = el.getAttribute('href') || '';
                    if (/^Notebooks$|^Not defterleri$/i.test(txt)) { inSection = true; continue; }
                    if (href.includes('notebook') || (inSection && txt && !/^All$|^Tümü$/i.test(txt))) {
                      if (/^New notebook$|^Yeni not defteri$|^All notebooks$|^Tüm not defterleri$/i.test(txt)) continue;
                      results.push({ name: txt, href });
                    }
                  }
                  return results;
                }"""
            )
            return await self._note_if_signed_out(page, {"action": "list", "notebooks": items})
        if action == "all":
            return await self.navigate_section("all_notebooks")
        if action == "create":
            res = await self.navigate_section("new_notebook")
            if name:
                await page.wait_for_timeout(800)
                title_input = page.locator(
                    'input[placeholder*="title" i], input[placeholder*="name" i], '
                    'input[aria-label*="notebook" i], [contenteditable="true"]'
                ).first
                if await title_input.is_visible():
                    await title_input.click()
                    await page.keyboard.insert_text(name)
                    await page.keyboard.press("Enter")
                    res["created_name"] = name
            return {"action": "create", **res}
        if action == "open":
            if not name:
                raise ValueError("action='open' requires 'name'.")
            clicked = await self._click_when_shown(page, [name], roles=("link", "button"))
            if not clicked:
                raise RuntimeError(f"Notebook '{name}' not found in sidebar.")
            await page.wait_for_timeout(1000)
            return {"action": "open", "name": name, "url": page.url}
        raise ValueError(f"Unsupported notebooks action: {action}")

    async def scheduled(self, action: str = "list") -> dict[str, Any]:
        nav = await self.navigate_section("scheduled")
        page = await self.get_gemini_page()
        if action == "open":
            return {"action": "open", **nav}
        if action == "list":
            items = await self._read_list(page,
                """() => {
                  // Only this section: <main> also holds the sidebar with the chat titles.
                  const tab = document.querySelector('scheduled-tasks-tab');
                  const cards = tab
                    ? tab.querySelectorAll('.schedules-list-item:not(.suggested-schedule-item)')
                    : document.querySelectorAll('.scheduled-action-card');
                  return Array.from(cards).map((c, i) => ({ index: i, text: (c.innerText || '').replace(/\\s+/g, ' ').trim().slice(0, 400) }));
                }"""
            )
            listing: dict[str, Any] = {"action": "list", "url": page.url, "items": items}
            if not items:
                listing["note"] = "No scheduled actions found. Gemini's own suggestions are left out."
            return await self._note_if_signed_out(page, listing)
        raise ValueError(f"Unsupported scheduled action: {action}")

    async def gems(self, action: str = "list", name: str | None = None, url: str | None = None) -> dict[str, Any]:
        if action == "open" and url:
            return await self.open(url=url, new_chat=True)
        await self.navigate_section("customize")
        page = await self.get_gemini_page()
        if action == "list":
            items = await self._read_list(page,
                """() => {
                  const seen = new Set();
                  const out = [];
                  for (const el of document.querySelectorAll('a[href*="/gem/"], [data-test-id*="gem"]')) {
                    const title = (el.innerText || el.getAttribute('aria-label') || '').replace(/\\s+/g, ' ').trim();
                    const href = el.getAttribute('href') || '';
                    if (!title || seen.has(title + '|' + href)) continue;
                    seen.add(title + '|' + href);
                    out.push({ name: title, href });
                  }
                  return out;
                }"""
            )
            return await self._note_if_signed_out(page, {"action": "list", "url": page.url, "gems": items})
        if action == "open":
            if not name:
                raise ValueError("Provide either 'name' or 'url' to open a Gem.")
            clicked = await self._click_when_shown(page, [name], roles=("link", "button"))
            if not clicked:
                raise RuntimeError(f"Gem '{name}' not found on Customize/Gems page.")
            await page.wait_for_timeout(1000)
            return {"action": "open", "name": name, "url": page.url}
        raise ValueError(f"Unsupported gems action: {action}")

    async def deep_research(
        self,
        action: str,
        topic: str | None = None,
        auto_approve: bool = True,
        new_chat: bool = True,
        timeout_seconds: int = 90,
        save_path: str | None = None,
        model: str | None = None,
    ) -> dict[str, Any]:
        if action == "start":
            if not topic:
                raise ValueError("action='start' requires 'topic'.")
            if auto_approve:
                return await self._ask_in_background(topic, "research", "deep_research", model, new_chat=new_chat, save_path=save_path)
            plan_res = await self.ask(
                prompt=topic,
                tool_mode="deep_research",
                model=model,
                new_chat=new_chat,
                wait_for_completion=True,
                timeout_seconds=timeout_seconds,
            )
            page = await self.get_gemini_page()
            await page.wait_for_timeout(800)
            plan = plan_res.get("response") or plan_res.get("response_start", "")
            return {"phase": await self._research_phase(page), "url": page.url, "plan": plan}
        page = await self.get_gemini_page()
        if action == "approve":
            clicked = await self._click_when_shown(page, DEEP_RESEARCH_START_LABELS, roles=("button",))
            if not clicked:
                raise RuntimeError("Could not find 'Start research' button.")
            await page.wait_for_timeout(800)
            return {"phase": "RESEARCHING", "clicked": clicked, "url": page.url}
        if action == "status":
            phase = await self._research_phase(page)
            result = {"phase": phase, "url": page.url}
            if phase == "AWAITING_APPROVAL":
                result["plan"] = await self._extract_latest_text(page)
            elif phase == "COMPLETED":
                report = await self._research_report(page)
                if report:
                    return {**result, **(await self._report_result(page, report, save_path))}
                result["note"] = "The report panel could not be read, so nothing was saved. This is the chat's last answer."
                result.update(await self._answer(page, await self._extract_latest_text(page)))
            return result
        if action == "export_docs":
            clicked = await self._click_by_labels(page, DEEP_RESEARCH_EXPORT_LABELS, roles=("button", "menuitem"))
            if not clicked:
                await self._click_by_labels(page, RESPONSE_ACTION_LABELS["share"], roles=("button",))
                clicked = await self._click_when_shown(page, DEEP_RESEARCH_EXPORT_LABELS, roles=("menuitem", "button"))
            if not clicked:
                raise RuntimeError("Could not find 'Export to Docs' button.")
            return {"exported": True, "clicked": clicked, "url": page.url}
        raise ValueError(f"Unsupported deep_research action: {action}")

    async def _research_phase(self, page: Any) -> str:
        """PLANNING, AWAITING_APPROVAL, RESEARCHING or COMPLETED.

        The plan and its start button stay on the page after the approval, so only a plan in the latest answer waits for it.
        """
        plan = await page.evaluate(
            """() => {
              const widget = 'deep-research-confirmation-widget';
              const responses = document.querySelectorAll('model-response');
              const last = responses[responses.length - 1];
              const unanswered = responses.length < document.querySelectorAll('user-query').length;
              if (!unanswered && last && last.querySelector(widget)) return 'waiting';
              return document.querySelector(widget) ? 'approved' : 'none';
            }"""
        )
        if plan == "waiting":
            return "AWAITING_APPROVAL"
        if await self._is_generating(page):
            return "RESEARCHING" if plan == "approved" else "PLANNING"
        return "COMPLETED"

    async def _research_report(self, page: Any) -> dict[str, Any] | None:
        """The report is in a side panel; the chat only says that it is ready."""
        report = await page.evaluate(RESEARCH_REPORT_JS)
        if report is None:
            chip = page.locator("immersive-entry-chip").last
            if not await chip.count():
                return None
            await chip.click(timeout=5000)
            for _ in range(20):
                await page.wait_for_timeout(250)
                report = await page.evaluate(RESEARCH_REPORT_JS)
                if report is not None:
                    break
        return report

    async def _report_result(self, page: Any, report: dict[str, Any], save_path: str | None) -> dict[str, Any]:
        """Not the text itself: it is in the file."""
        return {
            "saved_to": str(await self._save_report(page, report, save_path)),
            "char_count": len(report["markdown"]),
            "headings": re.findall(r"^#+ (.+)", report["markdown"], re.MULTILINE)[:20],
            "source_count": len(report["sources"]),
        }

    async def _save_report(self, page: Any, report: dict[str, Any], save_path: str | None) -> Path:
        text = f"{report['markdown']}\n\n---\n\nGemini chat: {page.url}\n"
        if report["sources"]:
            text += "\n## Pages Gemini opened\n\n" + "".join(f"- <{url}>\n" for url in report["sources"])
        data = text.encode("utf-8")
        if save_path:
            return self.browser.output.save_as(save_path, data)
        heading = re.match(r"#+ (.+)", report["markdown"])
        return self.browser.output.save("research", heading[1] if heading else await self._chat_title(page), ".md", data)

    async def _chat_title(self, page: Any) -> str:
        return re.sub(r"( - )?Google Gemini$", "", await page.title())

    async def canvas(self, action: str = "read", save_path: str | None = None) -> dict[str, Any]:
        page = await self.get_gemini_page()
        panel = await self._first_visible(page, CANVAS_PANEL_SELECTORS)
        if panel is None:
            return {"canvas_open": False, "content": "", "note": "No Canvas side panel is currently visible."}

        found = await page.evaluate(CANVAS_JS) or {}
        if found.get("error"):
            raise RuntimeError(found["error"])
        content = found.get("content", "")
        for sel in CANVAS_CONTENT_SELECTORS if not content else []:
            try:
                loc = page.locator(sel).first
                if await loc.is_visible():
                    txt = await loc.inner_text()
                    if txt and txt.strip():
                        content = txt.strip()
                        break
            except Exception:
                continue
        if not content:
            content = (await panel.inner_text()).strip()

        result: dict[str, Any] = {"canvas_open": True, "action": action, "char_count": len(content)}
        if action == "export":
            await self._click_by_labels(
                page, ["Export to Docs", "Share & export", "Download", "Dışa aktar", "İndir"], roles=("button", "menuitem")
            )
        if save_path:
            result["saved_to"] = str(self.browser.output.save_as(save_path, content.encode("utf-8")))
        elif action == "save":
            is_page = content.lower().startswith(("<!doctype html", "<html"))
            ext = ".html" if is_page else CODE_EXTENSIONS.get(found.get("language") or "md", ".txt")
            title = found.get("title") or await self._chat_title(page)
            out = self.browser.output.save("canvas", title, ext, content.encode("utf-8"))
            result["saved_to"] = str(out)
        elif action == "read":
            result["content"] = content
        return result

    async def media(self, action: str, output_dir: str | None = None, only: str | None = None, animated: bool = False) -> dict[str, Any]:
        """`animated`: the image is a GIF, which Gemini may also show as a video; a still copy of it is not accepted."""
        if action == "open_library":
            return await self.navigate_section("library")
        if action == "open_images":
            return await self.navigate_section("images")
        if action == "open_videos":
            return await self.navigate_section("videos")
        if action != "download_latest":
            raise ValueError(f"Unsupported media action: {action}")

        page = await self.get_gemini_page()
        media_items = await page.evaluate(
            """async (animated) => {
              const responses = document.querySelectorAll('model-response');
              const root = responses[responses.length - 1];
              if (!root) return [];  // anything else on the page is decoration
              const found = [];
              const seen = new Set();
              // Gemini revokes the blob: address once the image has loaded, so read the pixels instead.
              const fromCanvas = (img) => {
                try {
                  const canvas = document.createElement('canvas');
                  canvas.width = img.naturalWidth;
                  canvas.height = img.naturalHeight;
                  canvas.getContext('2d').drawImage(img, 0, 0);
                  return { mime: 'image/png', b64: canvas.toDataURL('image/png').split(',')[1] };
                } catch { return null; }
              };
              const add = async (kind, el, fallback) => {
                const src = el.src || el.getAttribute('src');
                if (!src || seen.has(src)) return;
                seen.add(src);
                const data = (await toBase64(src)) || (fallback && fallback(el)) || {};
                found.push({ kind, alt: el.alt || '', src, ...data });
              };
              const toBase64 = async (src) => {
                if (!src) return null;
                if (src.startsWith('data:')) {
                  const [meta, b64] = src.split(',');
                  return { mime: (meta.match(/data:([^;]+)/) || [])[1] || 'application/octet-stream', b64 };
                }
                try {
                  const resp = await fetch(src, { credentials: 'include' });
                  if (!resp.ok) return null;
                  const blob = await resp.blob();
                  const bytes = new Uint8Array(await blob.arrayBuffer());
                  let binary = '';
                  for (let i = 0; i < bytes.length; i += 0x8000) binary += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
                  return { mime: blob.type || 'application/octet-stream', b64: btoa(binary) };
                } catch { return null; }
              };
              for (const img of Array.from(root.querySelectorAll('img')).filter(i => (i.naturalWidth >= 128 || i.getBoundingClientRect().width >= 128) && i.src)) {
                await add('image', img, animated ? null : fromCanvas);
              }
              // Music comes as a video with a still picture.
              for (const v of root.querySelectorAll('video, video source')) await add(v.closest('generated-music') ? 'music' : 'video', v);
              for (const a of root.querySelectorAll('audio, audio source')) await add('audio', a);
              return found;
            }""",
            animated,
        )

        saved: list[dict[str, Any]] = []
        failed: list[str] = []
        title = await self._chat_title(page)
        for item in media_items:
            if only and item["kind"] != only and not (animated and item["kind"] == "video"):
                continue  # for example the still picture of a video
            if item.get("b64"):
                data = base64.b64decode(item["b64"])
            else:
                fetched = await self._fetch_media(page, item.get("src", ""))
                if fetched is None:
                    failed.append(item.get("kind", "media"))
                    continue
                item["mime"], data = fetched
            mime = item.get("mime") or "application/octet-stream"
            ext = mimetypes.guess_extension(mime) or {"image": ".png", "video": ".mp4", "music": ".mp4", "audio": ".mp3"}.get(item.get("kind", ""), ".bin")
            if ext == ".jpe":
                ext = ".jpg"
            fpath = self.browser.output.save(item["kind"], title, ext, data, folder=output_dir)
            saved.append({"kind": item.get("kind"), "mime": mime, "path": str(fpath), "bytes": len(data)})
        result: dict[str, Any] = {"downloaded_count": len(saved), "files": saved}
        if failed:
            result["failed"] = failed
            result["note"] = "Gemini shows this media, but it could not be downloaded. Use the download button through browser_snapshot."
        elif not saved:
            result["note"] = (
                "Gemini is still generating. Try again later."
                if await self._is_generating(page)
                else "The latest answer has no image, video or audio."
            )
        return result

    async def _fetch_media(self, page: Any, src: str) -> tuple[str, bytes] | None:
        """Videos are on another Google address that the page itself may not read; the browser's session may."""
        host = urlsplit(src).hostname or ""
        if not src.startswith("https://") or not host.endswith((".google.com", ".googleusercontent.com")):
            return None
        try:
            response = await page.context.request.get(src, timeout=60000)
            mime = response.headers.get("content-type", "").split(";")[0].strip()
            if not response.ok or not mime.startswith(("image/", "video/", "audio/")):
                return None
            return mime, await response.body()
        except Exception:
            return None

    async def response_action(
        self, action: str, label: str | None = None, output_dir: str | None = None
    ) -> dict[str, Any]:
        page = await self.get_gemini_page()
        if action == "download_code":
            blocks = await self._extract_code_blocks(page, only_latest=True)
            title = await self._chat_title(page)
            saved_files: list[str] = []
            for blk in blocks:
                ext = CODE_EXTENSIONS.get((blk.get("language") or "").lower(), ".txt")
                fpath = self.browser.output.save("code", title, ext, blk["content"].encode("utf-8"), folder=output_dir)
                saved_files.append(str(fpath))
            return {"saved_count": len(saved_files), "files": saved_files}
        if action == "save_answer":
            return await self._save_answer(page, output_dir)
        if action == "click_button":
            if not label:
                raise ValueError("action='click_button' requires 'label'.")
            clicked = await self._click_by_labels(page, [label])
            if not clicked:
                raise RuntimeError(f"Button/element '{label}' not found.")
            return {"clicked": clicked}
        if action in RESPONSE_ACTION_LABELS:
            clicked = await self._click_by_labels(page, RESPONSE_ACTION_LABELS[action], roles=("button", "menuitem"))
            if not clicked and action in ("export_docs", "draft_gmail"):
                await self._click_by_labels(page, RESPONSE_ACTION_LABELS["share"], roles=("button",))
                clicked = await self._click_when_shown(page, RESPONSE_ACTION_LABELS[action], roles=("menuitem", "button"))
            if not clicked:
                raise RuntimeError(f"Action '{action}' button not found on the active response.")
            return {"action": action, "clicked": clicked}
        raise ValueError(f"Unsupported response_action: {action}")
