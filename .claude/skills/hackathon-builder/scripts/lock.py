"""A machine-wide lock so two test sessions never drive real OpenCode at the same time (they share its config,
auth and the free models' per-IP limit, and one session's results would be charged to the other).

Usage:  python -I lock.py acquire <who> [--wait 1800]   exit 0 when held, 1 on timeout
        python -I lock.py release <who>
        python -I lock.py status
A lock older than 2 hours is stale and is taken over (and says so). Always release when done.
"""
from __future__ import annotations

import json
import os
import pathlib
import sys
import time

LOCK = pathlib.Path.home() / ".config" / "metascience" / "opencode-test.lock"
STALE = 2 * 3600


def read() -> dict | None:
    try:
        return json.loads(LOCK.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def main(a: list[str]) -> int:
    cmd = a[0] if a else "status"
    cur = read()
    if cmd == "status":
        print(json.dumps(cur) if cur else "free"); return 0
    who = a[1]
    if cmd == "release":
        if cur and cur.get("who") == who:
            LOCK.unlink(); print("released")
        else:
            print(f"not held by {who}: {cur}")
        return 0
    wait = int(a[a.index("--wait") + 1]) if "--wait" in a else 1800
    end = time.time() + wait
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    while True:
        cur = read()
        if cur and time.time() - cur.get("at", 0) > STALE:      # held across separate commands: age is the only test
            print(f"taking over a stale lock: {cur}"); LOCK.unlink(missing_ok=True); cur = None
        if not cur:
            try:
                fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, json.dumps({"who": who, "at": time.time()}).encode()); os.close(fd)
                print(f"held by {who}"); return 0
            except FileExistsError:
                pass
        if time.time() > end:
            print(f"timeout; held by {read()}"); return 1
        time.sleep(10)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
