"""Check Windows batch files for the two mistakes that make a double-click "do nothing".

1. A ")" in an echo/text line inside a ( ... ) block closes the block early. cmd then stops with
   ". was unexpected at this time." and the window closes before anyone can read it.
   Seen 2026-11-17: START-STUDIO-WINDOWS.cmd, "echo ... (uv not found)." inside "if not defined UV (".
2. LF-only line endings. cmd reads batch files by byte offset and can jump to the wrong place on
   labels and blocks when lines end in LF only. Ship batch files with CRLF.

Usage: python check_batch.py FILE_OR_FOLDER ...   (exit 1 if any problem)
"""
import pathlib
import re
import sys


def problems(path: pathlib.Path) -> list[str]:
    raw = path.read_bytes()
    out = []
    if b"\n" in raw and raw.count(b"\r\n") != raw.count(b"\n"):
        out.append("line endings are LF, not CRLF")
    depth = 0
    for n, line in enumerate(raw.decode("utf-8", "replace").splitlines(), 1):
        s = line.strip()
        low = s.lower()
        if not s or low.startswith(("rem ", "::")) or low == "rem":
            continue
        text = re.sub(r"\^.", "", s)                      # escaped characters do not count
        text = re.sub(r'"[^"]*"', "", text)               # nor anything inside quotes
        is_echo = re.match(r"(@?echo)(\s|\.|$)", low) is not None
        if depth > 0 and is_echo and (")" in text[4:] or "(" in text[4:]):
            out.append(f"line {n}: unescaped bracket in text inside a ( ) block; write ^( and ^)")
        if not is_echo:
            depth += text.count("(") - text.count(")")
            depth = max(depth, 0)
    return out


def main(args: list[str]) -> int:
    files = []
    for a in args:
        p = pathlib.Path(a)
        files += sorted(p.rglob("*.cmd")) + sorted(p.rglob("*.bat")) if p.is_dir() else [p]
    bad = 0
    for f in files:
        if ".venv" in f.parts or "node_modules" in f.parts:
            continue
        for msg in problems(f):
            print(f"{f}: {msg}")
            bad += 1
    print(f"{len(files)} batch file(s) checked, {bad} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
