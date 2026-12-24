"""Async Playwright CDP browser controller + self-healing DOM snapshot engine."""

from __future__ import annotations

import asyncio
import re
from typing import Any

from . import chrome
from .output import OutputFolder
from .protocol import log


SNAPSHOT_JS = """
(maxElements) => {
  const interactiveSelector = [
    'a[href]', 'button', 'input', 'textarea', 'select',
    '[role="button"]', '[role="menuitem"]', '[role="menuitemradio"]',
    '[role="menuitemcheckbox"]', '[role="option"]', '[role="tab"]',
    '[role="link"]', '[role="textbox"]', '[contenteditable="true"]',
    '[tabindex]:not([tabindex="-1"])'
  ].join(',');

  const nodes = Array.from(document.querySelectorAll(interactiveSelector));
  const results = [];
  let idx = 1;

  for (const el of nodes) {
    if (results.length >= maxElements) break;
    const rect = el.getBoundingClientRect();
    const style = window.getComputedStyle(el);
    if (rect.width < 2 || rect.height < 2 || style.visibility === 'hidden' || style.display === 'none' || parseFloat(style.opacity || '1') === 0) {
      continue;
    }
    const label = (
      el.getAttribute('aria-label') || el.getAttribute('title') ||
      el.getAttribute('placeholder') || el.innerText || el.textContent || ''
    ).replace(/\\s+/g, ' ').trim().slice(0, 120);

    el.setAttribute('data-claude-idx', String(idx));
    results.push({
      index: idx,
      tag: el.tagName.toLowerCase(),
      role: el.getAttribute('role') || el.tagName.toLowerCase(),
      label,
      href: el.getAttribute('href') || null,
      disabled: Boolean(el.disabled || el.getAttribute('aria-disabled') === 'true'),
      expanded: el.getAttribute('aria-expanded'),
      selected: el.getAttribute('aria-selected') || el.getAttribute('aria-checked'),
      box: { x: Math.round(rect.x), y: Math.round(rect.y), w: Math.round(rect.width), h: Math.round(rect.height) },
    });
    idx += 1;
  }

  return { url: window.location.href, title: document.title, elements: results };
}
"""


class BrowserManager:
    """Manages a persistent CDP connection to the user's local Chrome browser."""

    def __init__(
        self,
        cdp_url: str | None = None,
        download_dir: str | None = None,
        mock_browser: Any | None = None,
    ) -> None:
        self.cdp_url = cdp_url or chrome.default_cdp_url()
        self.output = OutputFolder(download_dir)
        self._connecting = asyncio.Lock()  # calls run at the same time, but need one connection
        self._playwright: Any = None
        self._browser: Any = mock_browser
        self._is_mock = mock_browser is not None
        self.job_pages: set[Any] = set()  # tabs of background jobs; no other tool may take them
        self.current_page: Any = None  # the tab that the gemini_* and browser_* tools share

    async def start_chrome(self) -> dict[str, Any]:
        if self._is_mock:
            return {"status": "already_running", "cdp_url": self.cdp_url, "browser": "mock"}
        return await chrome.start_chrome(self.cdp_url)

    async def connect(self) -> Any:
        async with self._connecting:
            return await self._connect()

    async def _connect(self) -> Any:
        if self._browser is not None:
            if getattr(self._browser, "is_connected", lambda: True)():
                await self._ensure_page()
                return self._browser
        if self._is_mock:
            return self._browser

        try:
            from playwright.async_api import async_playwright
        except ImportError as exc:
            raise RuntimeError(
                "Playwright is not installed. Run /gemini-use:setup, then restart Claude Code."
            ) from exc

        if self._playwright is None:
            self._playwright = await async_playwright().start()

        await self._ensure_page()
        try:
            self._browser = await self._playwright.chromium.connect_over_cdp(self.cdp_url)
            log(f"Connected to Chrome CDP at {self.cdp_url}")
            return self._browser
        except Exception as exc:
            if await asyncio.to_thread(chrome.probe, self.cdp_url):
                raise RuntimeError(
                    f"Chrome is running at {self.cdp_url}, but the connection failed. "
                    f"Starting it again will not help. Underlying error: {exc}"
                ) from exc
            raise RuntimeError(
                f"Could not connect to Chrome CDP at {self.cdp_url}. "
                "Call gemini_start_chrome to start Chrome, then try again. "
                f"Underlying error: {exc}"
            ) from exc

    async def _ensure_page(self) -> None:
        if self._is_mock:
            return
        try:
            if await asyncio.to_thread(chrome.ensure_page, self.cdp_url):
                log("Chrome had no open tab, so a new one was opened")
        except (OSError, ValueError) as exc:  # connecting reports the real problem
            log(f"Could not check Chrome's tabs: {exc}")

    async def get_context(self) -> Any:
        browser = await self.connect()
        contexts = browser.contexts
        if not contexts:
            raise RuntimeError("No open browser context found in Chrome. Open at least one Chrome window.")
        return contexts[0]

    async def get_active_page(self) -> Any:
        context = await self.get_context()
        pages = [page for page in context.pages if page not in self.job_pages]
        if not pages:
            self.current_page = await context.new_page()
        elif self.current_page not in pages:
            self.current_page = pages[-1]
        return self.current_page

    async def list_tabs(self) -> list[dict[str, Any]]:
        context = await self.get_context()
        current = await self.get_active_page()
        tabs: list[dict[str, Any]] = []
        for idx, page in enumerate(context.pages):
            try:
                title = await page.title()
            except Exception:
                title = ""
            tabs.append({"index": idx, "url": page.url, "title": title, "current": page is current})
        return tabs

    async def manage_tabs(
        self,
        action: str,
        index: int | None = None,
        url_contains: str | None = None,
        url: str | None = None,
    ) -> dict[str, Any]:
        context = await self.get_context()
        pages = context.pages
        if action == "list":
            return {"tabs": await self.list_tabs()}
        if action == "new":
            page = self.current_page = await context.new_page()
            if url:
                await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            await page.bring_to_front()
            return {"action": "new", "url": page.url, "title": await page.title()}

        target = self._resolve_tab(pages, index=index, url_contains=url_contains)
        if action == "switch":
            self.current_page = target
            await target.bring_to_front()
            return {"action": "switch", "url": target.url, "title": await target.title()}
        if action == "close":
            closed_url = target.url
            if len(pages) == 1:  # without a tab, Chrome refuses new connections
                await context.new_page()
            await target.close()
            return {"action": "close", "closed_url": closed_url}
        raise ValueError(f"Unsupported tab action: {action}")

    @staticmethod
    def _resolve_tab(
        pages: list[Any], index: int | None = None, url_contains: str | None = None
    ) -> Any:
        if not pages:
            raise RuntimeError("No open tabs available.")
        if index is not None:
            if index < 0 or index >= len(pages):
                raise ValueError(f"Tab index {index} out of range (0..{len(pages) - 1}).")
            return pages[index]
        if url_contains:
            needle = url_contains.lower()
            for page in pages:
                if needle in (page.url or "").lower():
                    return page
            raise RuntimeError(f"No tab URL matched '{url_contains}'.")
        return pages[-1]

    async def snapshot(
        self,
        page: Any | None = None,
        max_elements: int = 80,
        save_screenshot_path: str | None = None,
    ) -> dict[str, Any]:
        target = page or await self.get_active_page()
        data = await target.evaluate(SNAPSHOT_JS, max_elements)
        if save_screenshot_path:
            data["screenshot"] = str(self.output.save_as(save_screenshot_path, await target.screenshot()))
        return data

    async def screenshot(
        self,
        path: str | None = None,
        full_page: bool = False,
        page: Any | None = None,
    ) -> dict[str, Any]:
        target = page or await self.get_active_page()
        data = await target.screenshot(full_page=full_page)
        out = self.output.save_as(path, data) if path else self.output.save("screenshot", await target.title(), ".png", data)
        return {"path": str(out), "url": target.url, "full_page": full_page}

    async def open_and_read(
        self,
        url: str,
        wait_selector: str | None = None,
        wait_ms: int = 1500,
        max_chars: int = 20000,
        keep_open: bool = False,
        include_links: bool = False,
    ) -> dict[str, Any]:
        context = await self.get_context()
        page = await context.new_page()
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            if wait_selector:
                await page.locator(wait_selector).first.wait_for(state="visible", timeout=15000)
            elif wait_ms > 0:
                await page.wait_for_timeout(wait_ms)

            title = await page.title()
            text = re.sub(r"\n{3,}", "\n\n", await page.locator("body").inner_text()).strip()
            result: dict[str, Any] = {
                "url": page.url,
                "title": title,
                "char_count": len(text),
                "truncated": len(text) > max_chars,
                "text": text[:max_chars],
            }
            if include_links:
                result["links"] = await page.evaluate(
                    """() => Array.from(document.querySelectorAll('a[href]')).slice(0, 60)
                      .map(a => ({ text: (a.innerText || a.getAttribute('aria-label') || '').trim().slice(0, 80), href: a.href }))
                      .filter(x => x.text && x.href)"""
                )
            return result
        finally:
            if keep_open:
                self.current_page = page
            else:
                await page.close()

    async def interact(
        self,
        action: str,
        selector: str | None = None,
        snapshot_index: int | None = None,
        label: str | None = None,
        text: str | None = None,
        key: str | None = None,
        url: str | None = None,
        script: str | None = None,
        scroll_y: int = 600,
        wait_ms: int = 1000,
        tab_index: int | None = None,
    ) -> dict[str, Any]:
        context = await self.get_context()
        page = (
            self._resolve_tab(context.pages, index=tab_index)
            if tab_index is not None
            else await self.get_active_page()
        )
        self.current_page = page
        await page.bring_to_front()

        if action == "goto":
            if not url:
                raise ValueError("action='goto' requires 'url'.")
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            return {"action": "goto", "url": page.url, "title": await page.title()}
        if action == "wait":
            await page.wait_for_timeout(wait_ms)
            return {"action": "wait", "waited_ms": wait_ms, "url": page.url}
        if action == "scroll":
            await page.evaluate("(dy) => window.scrollBy(0, dy)", scroll_y)
            return {"action": "scroll", "scroll_y": scroll_y, "url": page.url}
        if action == "press":
            if not key:
                raise ValueError("action='press' requires 'key'.")
            await page.keyboard.press(key)
            return {"action": "press", "key": key, "url": page.url}
        if action == "eval_js":
            if not script:
                raise ValueError("action='eval_js' requires 'script'.")
            return {"action": "eval_js", "result": await page.evaluate(script), "url": page.url}

        locator = await self._resolve_locator(
            page, selector=selector, snapshot_index=snapshot_index, label=label
        )
        if action == "click":
            await locator.click(timeout=10000)
            return {"action": "click", "url": page.url}
        if action == "type":
            if text is None:
                raise ValueError("action='type' requires 'text'.")
            await locator.click(timeout=10000)
            await page.keyboard.insert_text(text)
            return {"action": "type", "typed_chars": len(text), "url": page.url}
        if action == "select":
            if text is None:
                raise ValueError("action='select' requires 'text'.")
            await locator.select_option(label=text)
            return {"action": "select", "selected": text, "url": page.url}
        raise ValueError(f"Unsupported interact action: {action}")

    async def _resolve_locator(
        self,
        page: Any,
        selector: str | None = None,
        snapshot_index: int | None = None,
        label: str | None = None,
    ) -> Any:
        if snapshot_index is not None:
            loc = page.locator(f'[data-claude-idx="{snapshot_index}"]').first
            if await loc.count() > 0:
                return loc
            raise RuntimeError(f"Snapshot element #{snapshot_index} not found. Run browser_snapshot again.")
        if selector:
            return page.locator(selector).first
        if label:
            pattern = re.compile(re.escape(label), re.IGNORECASE)
            for role in ("button", "link", "menuitem", "tab", "option", "textbox"):
                loc = page.get_by_role(role, name=pattern).first
                if await loc.is_visible():
                    return loc
            return page.get_by_text(pattern).first
        raise ValueError("Provide one of: snapshot_index, selector, or label.")

    async def close(self) -> None:
        if self._is_mock:
            return
        for obj, method in ((self._browser, "close"), (self._playwright, "stop")):
            try:
                if obj is not None:
                    await getattr(obj, method)()
            except Exception:
                pass
        self._browser = None
        self._playwright = None
