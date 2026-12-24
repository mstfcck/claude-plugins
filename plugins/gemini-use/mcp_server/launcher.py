"""Cross-platform launcher that switches to the plugin's virtual environment if there is one.

GEMINI_VENV_DIR (set in .mcp.json) is in the plugin's data folder, which survives plugin updates.
A .venv in the plugin folder is the fallback for local development.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def _find_venv_python(plugin_root: Path) -> Path | None:
    configured = os.environ.get("GEMINI_VENV_DIR")
    for venv in ([Path(configured)] if configured else []) + [plugin_root / ".venv"]:
        for name in ("bin/python", "bin/python3", "Scripts/python.exe"):
            if (venv / name).is_file():
                return venv / name
    return None


def _running_in(venv_python: Path) -> bool:
    """Compare the environments, not the binaries: a venv's python is a symlink to the base python."""
    return Path(sys.prefix).resolve() == venv_python.parent.parent.resolve()


def main() -> None:
    plugin_root = Path(__file__).resolve().parent.parent
    server_script = plugin_root / "mcp_server" / "server.py"
    venv_python = _find_venv_python(plugin_root)

    if (
        venv_python is not None
        and not _running_in(venv_python)
        and os.environ.get("GEMINI_MCP_NO_VENV") != "1"
    ):
        if os.name == "nt":
            raise SystemExit(subprocess.call([str(venv_python), str(server_script), *sys.argv[1:]]))
        os.execv(str(venv_python), [str(venv_python), str(server_script), *sys.argv[1:]])

    if str(plugin_root) not in sys.path:
        sys.path.insert(0, str(plugin_root))
    from mcp_server.server import main as server_main
    server_main(sys.argv[1:])


if __name__ == "__main__":
    main()
