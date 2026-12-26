#!/bin/bash
# Hackathon guide launcher for Mac and Codespaces (hackathon-builder engine). bash 3.2 compatible.
# One file serves START-MAC.command, START-CODESPACE.sh and the AUTOPILOT-* copies:
# a name containing AUTOPILOT adds --autopilot; a .command file waits for Enter before closing.
# Never edit inside a kit. Run it with:  bash START-MAC.command   (or double-click on a Mac)
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE" || exit 1
EXTRA=""
case "$(basename "$0")" in *AUTOPILOT*) EXTRA="--autopilot" ;; esac
PAUSE=0
case "$(basename "$0")" in *.command) PAUSE=1 ;; esac

finish() {
  if [ "$PAUSE" = "1" ]; then
    echo ""
    printf "Press Enter to close this window. "
    { read -r _ </dev/tty; } 2>/dev/null || true   # no terminal (Codespace task, tests): skip quietly
  fi
  exit "$1"
}

if [ ! -f "$HERE/lib/start.py" ]; then
  echo ""
  echo "  The other kit files are missing. Unzip the whole zip first (Mac: double-click it;"
  echo "  Codespace: python3 -m zipfile -e <name>.zip .), then start this file inside the unzipped folder."
  finish 2
fi

UV=""
for c in uv "$HOME/.local/bin/uv" "$HOME/.cargo/bin/uv" /opt/homebrew/bin/uv /usr/local/bin/uv; do
  if command -v "$c" >/dev/null 2>&1; then UV="$(command -v "$c")"; break; fi
done

if [ -n "$UV" ]; then
  "$UV" run --no-project --python 3.13 python "$HERE/lib/start.py" $EXTRA "$@"
  finish $?
fi
for p in python3 python; do
  if command -v "$p" >/dev/null 2>&1 && "$p" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' >/dev/null 2>&1; then
    "$p" "$HERE/lib/start.py" $EXTRA "$@"
    finish $?
  fi
done
echo ""
echo "  The course AI pack is not installed here (no uv and no Python 3.9+ found)."
echo "  Install it first (see the email from your teacher), then start this file again."
finish 2
