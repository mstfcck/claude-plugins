"""Where the plugin is, for the tests. Import this before mcp_server."""
import sys
from pathlib import Path

TESTS = Path(__file__).resolve().parent
PLUGIN_ROOT = TESTS.parents[2] / "plugins" / "gemini-use"
sys.path.insert(0, str(PLUGIN_ROOT))
