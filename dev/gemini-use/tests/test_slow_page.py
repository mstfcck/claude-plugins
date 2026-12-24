"""A slow Gemini page: each step waits until the page shows the result of the step before it."""

from __future__ import annotations

import unittest

import support  # noqa: F401  (puts the plugin on the path)

from mcp_server.browser import BrowserManager
from mcp_server.gemini import GeminiController
from mock_browser import MockBrowser


class SlowPageTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        browser = MockBrowser()
        self.page = browser.contexts[0].pages[0]
        self.page.available_models.insert(0, "Auto")
        self.gemini = GeminiController(BrowserManager(mock_browser=browser))
        self.gemini.poll_interval = 0

    async def test_a_model_is_chosen_when_the_picker_comes_late(self) -> None:
        self.page.drawn_at = 8000
        self.assertEqual((await self.gemini.select_model("Pro"))["selected_model"], "Pro")

    async def test_a_model_is_chosen_when_the_first_click_is_lost(self) -> None:
        self.page.listens_at = 2000
        self.assertEqual((await self.gemini.select_model("Pro"))["selected_model"], "Pro")

    async def test_a_model_is_chosen_when_the_menu_fills_slowly(self) -> None:
        self.page.menu_delay = 2500
        result = await self.gemini.select_model("Pro")
        self.assertEqual((result["selected_model"], len(result["available_models"])), ("Pro", 5))

    async def test_a_model_is_chosen_when_the_page_shows_it_late(self) -> None:
        self.page.model_delay = 3000
        self.assertEqual((await self.gemini.select_model("Pro"))["selected_model"], "Pro")

    async def test_a_prompt_with_a_model_and_a_tool_is_sent_from_a_slow_page(self) -> None:
        self.page.drawn_at, self.page.listens_at = 5000, 6000
        self.page.menu_delay, self.page.model_delay = 1500, 2000
        result = await self.gemini.ask("Paper boats", tool_mode="canvas", model="Pro")
        self.assertEqual((result["model"], result["canvas_open"]), ("Pro", True))
        self.assertEqual(self.page.user_queries, ["Paper boats"])

    async def test_the_prompt_waits_until_the_choice_of_the_model_is_saved(self) -> None:
        self.page.save_delay = 4000
        await self.gemini.ask("Paper boats", model="Pro")
        self.assertEqual((self.page.user_queries, self.page.sent_while_saving), (["Paper boats"], False))

    async def test_the_model_menu_opens_once_and_only_when_needed(self) -> None:
        await self.gemini.select_model("Pro")
        self.assertEqual(self.page.menus_opened, 1)
        await self.gemini.select_model("Pro")
        self.assertEqual(self.page.menus_opened, 1)
        await self.gemini.ask("Paper boats")  # back to Auto
        self.assertEqual((self.page.current_model, self.page.menus_opened), ("Auto", 2))

    async def test_a_prompt_that_does_not_reach_the_box_is_not_sent(self) -> None:
        async def lost(text: str) -> None:
            return None

        self.page.keyboard.insert_text = lost
        with self.assertRaisesRegex(RuntimeError, "Nothing was sent"):
            await self.gemini.ask("Paper boats")
        self.assertEqual(self.page.user_queries, [])

    async def test_a_model_that_never_switches_is_still_an_error(self) -> None:
        self.page.ignore_model_clicks = True
        with self.assertRaisesRegex(RuntimeError, "did not switch"):
            await self.gemini.select_model("Pro")


if __name__ == "__main__":
    unittest.main()
