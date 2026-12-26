"""Make the public repository of a hackathon from the course templates, or bring its shared files up to date.

    python new_public_repo.py <folder> --name many-analysts --title "Many analysts"      a new folder
    python new_public_repo.py <folder> --update                                          only the shared files

Texts are written once and then belong to the hackathon. Shared files (tools, skills, slide system, sharing, contribution rules)
stay the same everywhere: tools/shared.json records them, and tools/check.py fails when one was changed in a hackathon.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
SRC = SKILL / "public"
SHARED = ["tools/check.py", "tools/words.json", "tools/build_zip.py", "tools/word_copies.py", "START-WINDOWS.cmd", "START-MAC.command", "start/start.py", "share/message.json", "share/privacy.py", "share/share.py", "CONTRIBUTING.md", "CODE_OF_CONDUCT.md",
          "SECURITY.md", "LICENSE", ".gitignore", ".gitattributes", ".github/PULL_REQUEST_TEMPLATE.md", ".github/workflows/real-computers.yml", ".github/ISSUE_TEMPLATE/problem.yml", ".github/ISSUE_TEMPLATE/idea.yml"]
SLIDES = ["build_deck.py", "check_deck.py", "deck_common.py", "make_template.py", "render.ps1", "requirements.txt", "template.pptx"]
ADDRESS = SKILL / "receiver" / "address.json"      # the course author's own copy has it; without it no hackathon asks or sends anything
RECEIVER = json.loads(ADDRESS.read_text(encoding="utf-8")) if ADDRESS.exists() else {"address": "", "hackathons": []}


def sources():
    """{path in the new repository: source file}, with {{NAME}} still in it."""
    out = {f: SRC / f for f in SHARED}
    for f in SRC.glob(".claude/skills/*/SKILL.md"):
        out[f.relative_to(SRC).as_posix()] = f
    for f in SLIDES:
        out[f"slides/system/{f}"] = SKILL / "slides" / f
    out["slides/system/HOW-TO.md"] = SKILL / "references" / "slides.md"
    out["tools/md_to_docx.py"] = SKILL / "scripts" / "md_to_docx.py"
    out["free-ai.json"] = SKILL / "free-ai" / "free-ai.json"
    out["free-ai/free_ai.py"] = SKILL / "free-ai" / "free_ai.py"
    return out


def put(src, dst, words):
    dst.parent.mkdir(parents=True, exist_ok=True)
    data = src.read_bytes()
    if b"\0" not in data[:4000]:
        t = data.decode("utf-8").replace("\r\n", "\n")
        for k, v in words.items():
            t = t.replace("{{" + k + "}}", v)
        if dst.name == "HOW-TO.md":
            t = t.replace("See `slides/example/deck.yaml` for six finished slides.", "Your slides are in `slides/deck.yaml`. A new repository starts with six examples in it.").replace("`slides/example/deck.yaml`", "`slides/deck.yaml`").replace("python slides/build_deck.py", "python slides/system/build_deck.py").replace("python slides/check_deck.py", "python slides/system/check_deck.py")
        if dst.name == "message.json" and words["NAME"] in RECEIVER["hackathons"]:
            t = t.replace('"receiver": ""', '"receiver": "' + RECEIVER["address"] + '"')
        data = t.encode()
        if dst.suffix == ".cmd":      # Windows reads these files wrongly without its own line ends
            data = data.replace(b"\n", b"\r\n")
    dst.write_bytes(data)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("folder", type=Path)
    a.add_argument("--name")
    a.add_argument("--title")
    a.add_argument("--version", default="1.0.0")
    a.add_argument("--update", action="store_true")
    o = a.parse_args()
    if o.update:
        cfg = json.loads((o.folder / "tools/check.json").read_text(encoding="utf-8"))
        words = {"NAME": cfg["name"]}
    else:
        if not o.name or not o.title:
            raise SystemExit("--name and --title are needed for a new repository")
        if o.folder.exists() and any(o.folder.iterdir()):
            raise SystemExit(f"{o.folder} is not empty; use --update to refresh the shared files")
        words = {"NAME": o.name, "TITLE": o.title, "VERSION": o.version}
        for f in SRC.rglob("*"):
            rel = f.relative_to(SRC).as_posix()
            if f.is_file() and "__pycache__" not in rel and rel not in SHARED and not rel.startswith(".claude/"):
                put(f, o.folder / rel, words)
    changed, record = [], {}
    for rel, src in sources().items():
        rel = rel.replace("{{NAME}}", words["NAME"])
        dst = o.folder / rel
        old = dst.read_bytes() if dst.exists() else None
        put(src, dst, {"NAME": words["NAME"]})
        if old != dst.read_bytes():
            changed.append(rel)
        record[rel] = hashlib.sha256(dst.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").encode()).hexdigest()
    version = (SKILL / "public" / "VERSION").read_text().strip()
    (o.folder / "tools/shared.json").write_text(json.dumps({"version": version, "files": record}, indent=1) + "\n", encoding="utf-8", newline="\n")
    (o.folder / "VERSION").unlink(missing_ok=True)
    print(f"{o.folder}: shared version {version}, {len(changed)} shared file(s) written or changed")
    for c in changed if o.update else []:
        print("  ", c)


if __name__ == "__main__":
    sys.exit(main())
