#!/usr/bin/env bash
# Usage: install.sh [venv-dir]   (default: .venv in the plugin folder, for local development)
set -euo pipefail

PLUGIN_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_DIR="${1:-$PLUGIN_ROOT/.venv}"

python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' || {
  echo "Error: Python 3.11 or newer is required, found $(python3 --version 2>&1)." >&2
  exit 1
}

echo "[1/3] Creating the Python virtual environment in $VENV_DIR ..."
mkdir -p "$(dirname "$VENV_DIR")"
python3 -m venv "$VENV_DIR"

echo "[2/3] Installing dependencies (playwright) ..."
"$VENV_DIR/bin/python" -m pip install --upgrade pip >/dev/null
"$VENV_DIR/bin/python" -m pip install -r "$PLUGIN_ROOT/requirements.txt"

echo "[3/3] Running the self-test ..."
cd "$PLUGIN_ROOT"
PYTHONDONTWRITEBYTECODE=1 "$VENV_DIR/bin/python" -m unittest discover -s tests

echo ""
echo "Setup complete. Next: restart Claude Code, start Chrome with gemini_start_chrome (or scripts/start-chrome.sh), and sign in to Gemini there once."
