"""Long Gemini work in its own tab: it blocks no other tool, and the result is saved without Claude."""

from __future__ import annotations

import asyncio
import contextlib
import json
import shlex
import time
from contextvars import ContextVar
from pathlib import Path
from typing import Any, Awaitable, Callable

from .activity import watch
from .protocol import log

# The tab of the job that the current asyncio task works for. None means the tab all other tools share.
JOB_PAGE: ContextVar[Any] = ContextVar("job_page", default=None)

Step = Callable[[], Awaitable[Any]]
MAX_ERRORS_IN_A_ROW = 3


class Jobs:
    def __init__(self, browser: Any) -> None:
        self.browser = browser
        self.jobs: list[dict[str, Any]] = []
        self._tasks: set[asyncio.Task[None]] = set()

    async def start(
        self, kind: str, prompt: str, url: str, submit: Step, collect: Step, interval: float, timeout: float
    ) -> dict[str, Any]:
        """Send the prompt in a new tab, then return. `collect` runs until it returns the result."""
        page = await (await self.browser.get_context()).new_page()
        self.browser.job_pages.add(page)
        watch(page)
        token = JOB_PAGE.set(page)
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            details = await submit()
            job = {"id": self._new_id(kind), "kind": kind, "prompt": prompt[:80], "status": "RUNNING", "url": page.url, **details}
            self.jobs.append(job)
            task = asyncio.create_task(self._watch(job, page, collect, interval, timeout))  # keeps JOB_PAGE
            self._tasks.add(task)
            task.add_done_callback(self._tasks.discard)
        except BaseException:
            self.browser.job_pages.discard(page)
            self.browser.current_page = page  # stays open, so that browser_snapshot can look at the problem
            raise
        finally:
            JOB_PAGE.reset(token)
        path = shlex.quote(self._file(job).as_posix())
        return {
            **job,
            "note": "Runs in the background and saves the result itself. Go on with other work; do not poll. "
            "To be told when it ends, run wait_command with Bash in the background.",
            "wait_command": f"for i in $(seq 1000); do [ -f {path} ] && break; sleep 5; done; cat {path}",
        }

    def list(self) -> dict[str, Any]:
        return {"jobs": self.jobs}

    async def close(self) -> None:
        tasks = list(self._tasks)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        for job in self.jobs:
            if job["status"] == "RUNNING":
                job.update(status="STOPPED", error="Claude Code closed. Gemini may still finish it: open the url.")
                self._write(job)

    def _new_id(self, kind: str) -> str:
        base = f"{time.strftime('%Y%m%d-%H%M%S')}-{kind}"
        taken = sum(job["id"].startswith(base) for job in self.jobs)
        return f"{base}-{taken + 1}" if taken else base

    def _file(self, job: dict[str, Any]) -> Path:
        return self.browser.output.root / "jobs" / f"{job['id']}.json"

    async def _watch(self, job: dict[str, Any], page: Any, collect: Step, interval: float, timeout: float) -> None:
        deadline = time.monotonic() + timeout
        errors = 0
        try:
            while True:
                await asyncio.sleep(interval)
                try:
                    result = await collect()
                    errors = 0
                except JobFailed:
                    raise
                except Exception:
                    errors += 1
                    if errors >= MAX_ERRORS_IN_A_ROW:
                        raise
                    continue
                job["url"] = page.url
                if result is not None:
                    job.update(result, status="COMPLETED")
                    break
                if time.monotonic() > deadline:
                    raise JobFailed(f"Not finished after {round(timeout / 60)} minutes. Its tab is still open.")
        except Exception as exc:
            job.update(status="FAILED", error=str(exc)[:500])
        else:
            await self._close_tab(page)
        self.browser.job_pages.discard(page)
        self._write(job)

    async def _close_tab(self, page: Any) -> None:
        with contextlib.suppress(Exception):
            if len(page.context.pages) == 1:  # without a tab, Chrome refuses new connections
                await page.context.new_page()
            await page.close()

    def _write(self, job: dict[str, Any]) -> None:
        try:
            self.browser.output.write_new(self._file(job), json.dumps(job, ensure_ascii=False).encode("utf-8"))
        except OSError as exc:
            log(f"Could not write the job file: {exc}")


class JobFailed(RuntimeError):
    """Waiting longer will not help."""
