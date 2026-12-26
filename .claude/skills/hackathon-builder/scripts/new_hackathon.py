"""Scaffold a new hackathon folder from templates/ (never overwrites an existing file).

Usage:  python -I new_hackathon.py <folder> --id <id> --title "<title>" --template <WorkFolderName>
Placeholders {{ID}}, {{TITLE}}, {{WORK}}, {{DATE}} are filled in file contents and paths.
"""
from __future__ import annotations

import argparse
import datetime as dt
import pathlib
import sys

TPL = pathlib.Path(__file__).resolve().parents[1] / "templates"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("folder"); ap.add_argument("--id", required=True); ap.add_argument("--title", required=True)
    ap.add_argument("--template", required=True, help="name of the student's work folder, e.g. MyKit")
    a = ap.parse_args()
    subs = {"{{ID}}": a.id, "{{TITLE}}": a.title, "{{WORK}}": a.template, "{{DATE}}": dt.date.today().isoformat()}
    dest = pathlib.Path(a.folder)
    made = kept = 0
    for f in sorted(TPL.rglob("*")):
        if not f.is_file():
            continue
        rel = f.relative_to(TPL).as_posix()
        for k, v in subs.items():
            rel = rel.replace(k, v)
        out = dest / rel
        if out.exists():
            kept += 1; continue
        out.parent.mkdir(parents=True, exist_ok=True)
        txt = f.read_text(encoding="utf-8")
        for k, v in subs.items():
            txt = txt.replace(k, v)
        out.write_text(txt, encoding="utf-8"); made += 1
    print(f"{made} files created, {kept} existing files left alone, in {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
