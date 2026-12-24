"""When a page has finished what it was doing, told by its own events: its requests and its DOM changes."""

from __future__ import annotations

import time
from typing import Any
from weakref import WeakKeyDictionary

TICK_MS = 250
QUIET_TICKS = 2       # so half a second without an event
STREAM_SECONDS = 5    # Gemini keeps a connection open all the time; a request this old is not a step to wait for
NOT_A_STEP = ("play.google.com/log", "/punctual/")  # usage logs and that connection

DOM_CHANGES_JS = """
() => {  // dom-changes
  if (!window.__geminiUseChanges) {
    const seen = window.__geminiUseChanges = { count: 0 };
    new MutationObserver(records => { seen.count += records.length; })
      .observe(document, { subtree: true, childList: true, attributes: true, characterData: true });
  }
  return window.__geminiUseChanges.count;
}
"""


class PageActivity:
    def __init__(self, page: Any) -> None:
        self.requests = 0
        self.open: dict[Any, float] = {}
        page.on("request", self._started)
        page.on("requestfinished", self._ended)
        page.on("requestfailed", self._ended)

    def _started(self, request: Any) -> None:
        if request.resource_type in ("xhr", "fetch", "document") and not any(part in request.url for part in NOT_A_STEP):
            self.requests += 1
            self.open[request] = time.monotonic()

    def _ended(self, request: Any) -> None:
        if self.open.pop(request, None) is not None:
            self.requests += 1

    def busy(self) -> bool:
        return any(time.monotonic() - started < STREAM_SECONDS for started in self.open.values())


_watched: WeakKeyDictionary[Any, PageActivity] = WeakKeyDictionary()


def watch(page: Any) -> PageActivity:
    """Call it before the page loads: requests that started earlier are not seen."""
    if page not in _watched:
        _watched[page] = PageActivity(page)
    return _watched[page]


async def settled(page: Any, seconds: float) -> bool:
    """Wait until no request is open and nothing changes for QUIET_TICKS. False if that did not happen in time."""
    activity = watch(page)
    before, quiet = None, 0
    for _ in range(int(seconds * 1000 / TICK_MS)):
        now = (activity.requests, await page.evaluate(DOM_CHANGES_JS))
        quiet = quiet + 1 if now == before and not activity.busy() else 0
        if quiet >= QUIET_TICKS:
            return True
        before = now
        await page.wait_for_timeout(TICK_MS)
    return False
