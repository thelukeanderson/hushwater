#!/bin/sh
# Render tools/og.html to icons/og.png (1200x630) with headless Chrome.
cd "$(dirname "$0")/.." || exit 1
CHROME="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
PROFILE="$(mktemp -d)"
"$CHROME" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1 --user-data-dir="$PROFILE" \
  --window-size=1200,630 --screenshot="$PWD/icons/og.png" "file://$PWD/tools/og.html" >/dev/null 2>&1
rm -rf "$PROFILE"
ls -la icons/og.png
