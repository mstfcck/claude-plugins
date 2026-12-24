#!/usr/bin/env bash
set -euo pipefail

PORT="${CHROME_CDP_PORT:-9222}"
PROFILE_DIR="${GEMINI_USE_PROFILE:-$HOME/.gemini-use/chrome-profile}"
START_URL="${1:-https://gemini.google.com/app}"

if [[ "$OSTYPE" == "darwin"* ]]; then
  CHROME_BIN="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
elif command -v google-chrome >/dev/null 2>&1; then
  CHROME_BIN="$(command -v google-chrome)"
elif command -v chromium >/dev/null 2>&1; then
  CHROME_BIN="$(command -v chromium)"
else
  echo "Error: Google Chrome / Chromium not found." >&2
  exit 1
fi

if [[ ! -x "$CHROME_BIN" ]]; then
  echo "Error: Google Chrome not found at $CHROME_BIN. Install it, then try again." >&2
  exit 1
fi

mkdir -p "$PROFILE_DIR"
chmod 700 "$PROFILE_DIR"  # it holds the Google sign-in

echo "Launching Chrome with CDP on port $PORT (profile: $PROFILE_DIR)..."
exec "$CHROME_BIN" \
  --remote-debugging-port="$PORT" \
  --user-data-dir="$PROFILE_DIR" \
  --no-first-run \
  "$START_URL"
