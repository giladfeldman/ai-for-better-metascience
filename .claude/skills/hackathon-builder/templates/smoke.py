"""Class-network smoke check (10 minutes): run on day -1 and on the class morning, on the class Wi-Fi.

Usage:  python smoke.py            prints one line per check and a GO / PLAN C verdict
Edit SERVICES and MODELS for the hackathon. Uses no keys unless a check says so; sends no personal data.
"""
import json
import shutil
import subprocess
import sys
import time
import urllib.request

SERVICES = [  # (name, url, what a working answer looks like)
    ("OpenCode models list", "https://opencode.ai", 200),
]
MODELS = []          # free models from free-ai.json, best first ("service/model"); one tiny request each


def opencode_exe() -> str | None:
    """The OpenCode program itself. On Windows the npm install puts a .cmd wrapper on PATH, and a prompt sent through
    it passes cmd.exe, which drops every line after the first (measured 2026-12-04, debt d-3bae62). Start the .exe."""
    import os, pathlib, re
    found = shutil.which("opencode")
    if os.name != "nt" or not found or found.lower().endswith(".exe"):
        return found
    base = pathlib.Path(found).parent
    try:
        txt = pathlib.Path(found).read_text(encoding="utf-8", errors="replace") if found.lower().endswith((".cmd", ".bat")) else ""
    except OSError:
        txt = ""
    cands = [base / m for m in re.findall(r'"%~?dp0%?[\\/]*([^"]+?\.exe)"', txt, re.I)]
    cands += [base / "node_modules" / "@opencode" / "cli" / "bin" / "opencode.exe",
              base / "node_modules" / "opencode-ai" / "bin" / "opencode.exe"]
    cands += sorted(base.glob("node_modules/opencode-*/bin/opencode.exe"))
    cands.append(pathlib.Path.home() / ".opencode" / "bin" / "opencode.exe")
    return next((str(c) for c in cands if c.is_file()), found)


def http(url: str) -> tuple[int, float]:
    t = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "course-smoke/1.0"}), timeout=20) as r:
            return r.status, time.time() - t
    except urllib.error.HTTPError as e:
        return e.code, time.time() - t
    except Exception:
        return 0, time.time() - t


def ai(model: str) -> tuple[bool, float, str]:
    oc = opencode_exe()
    if not oc:
        return False, 0.0, "opencode not installed"
    t = time.time()
    try:
        r = subprocess.run([oc, "run", "--format", "json", "-m", model, "Reply with the single word PONG."],
                           capture_output=True, text=True, timeout=180, encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired:
        return False, 180.0, "timeout"
    ok = r.returncode == 0 and "PONG" in r.stdout.upper() and '"type":"error"' not in r.stdout.replace(" ", "")
    return ok, time.time() - t, "" if ok else (r.stdout + r.stderr)[-200:]


def main() -> int:
    bad = []
    for name, url, want in SERVICES:
        code, secs = http(url)
        ok = code == want
        print(f"{'OK  ' if ok else 'FAIL'} {name:<32} {code} in {secs:.1f} s")
        if not ok:
            bad.append(name)
    working = 0
    for m in MODELS:
        ok, secs, why = ai(m)
        working += ok
        print(f"{'OK  ' if ok else 'FAIL'} AI {m:<29} {secs:.1f} s {why}")
    print()
    if bad or working == 0:
        print("VERDICT: PLAN C for the steps that need: " + ", ".join(bad + ([] if working else ["the AI"])))
        return 1
    print(f"VERDICT: GO ({working} of {len(MODELS)} free models answered)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
