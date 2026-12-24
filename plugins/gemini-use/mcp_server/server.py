"""Entry point for the Gemini Use MCP server."""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    plugin_root = str(Path(__file__).resolve().parent.parent)
    if plugin_root not in sys.path:
        sys.path.insert(0, plugin_root)

from mcp_server import __version__
from mcp_server.browser import BrowserManager
from mcp_server.gemini import GeminiController
from mcp_server.protocol import MCPServer
from mcp_server.tools import register_tools


def create_server(
    cdp_url: str | None = None,
    download_dir: str | None = None,
    mock_browser: Any | None = None,
) -> MCPServer:
    server = MCPServer(name="gemini-use", version=__version__)
    browser = BrowserManager(cdp_url=cdp_url, download_dir=download_dir, mock_browser=mock_browser)
    gemini = GeminiController(browser)
    register_tools(server, browser, gemini)
    server.on_shutdown(gemini.jobs.close)
    server.on_shutdown(browser.close)
    return server


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Gemini Use MCP Server")
    parser.add_argument("--cdp-url", default=None, help="Chrome CDP URL (default: http://127.0.0.1:9222)")
    parser.add_argument("--download-dir", default=None, help="Directory for media/code downloads")
    parser.add_argument("--mock", action="store_true", help="Run with simulated Gemini Web browser.")
    args = parser.parse_args(argv)

    mock_browser = None
    if args.mock:
        from mock_browser import MockBrowser  # dev/gemini-use/tests, on PYTHONPATH
        mock_browser = MockBrowser()

    server = create_server(cdp_url=args.cdp_url, download_dir=args.download_dir, mock_browser=mock_browser)
    asyncio.run(server.serve_stdio())


if __name__ == "__main__":
    main()
