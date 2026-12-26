"""Build one hackathon release: lint the guide data, stage the kit, stamp the engine, zip it reproducibly,
make the Word copies, and write dist/RELEASE.json with the zip's SHA-256 (tests must name that hash).

Usage:  python -I build_release.py <hackathon folder>          (reads <folder>/hackathon.json)
        python -I build_release.py <hackathon folder> --lint   (checks only, builds nothing)

hackathon.json keys: id, title, version, template (source of the work folder, e.g. "kit/MyKit"),
zip_folder, work_dir {default, codespace}, kit_owned [globs], exclude [globs], launchers [names],
student_docs [globs], instructor_docs [globs], lib_extra [paths copied into lib/].
Nothing held back: these optional keys put more into the student zip, next to the
launchers (outside the work folder, so the AI working in it does not see them by default):
  zip_extra   [globs]  files copied as they are (the class deck .pptx)
  zip_docs    [globs]  student .md files: their Word copy goes in (students cannot open .md)
  zip_answers [globs]  answer keys / run sheets: .md and Word copy go in under answers/ (zip_answers_dir)
Every shipped file (the zip_docs Markdown, Word copies, decks; .docx/.pptx read inside) is scanned, every match:
an e-mail address, a key or a personal home-folder path stops the build. allowed_emails [list] in hackathon.json
names addresses that may ship (e.g. the teacher's public contact); default none.
Exit codes: 0 built, 1 lint errors (listed), 2 bad config.
"""
from __future__ import annotations

import datetime as dt
import fnmatch
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import sys
import zipfile

SKILL = pathlib.Path(__file__).resolve().parents[1]
ENGINE = SKILL / "engine"
SHARE = SKILL / "public" / "share"
FREE_LIST = SKILL / "free-ai" / "free-ai.json"
sys.path[:0] = [str(SHARE), str(SKILL / "free-ai")]
import free_ai  # noqa: E402
import privacy  # noqa: E402
KINDS = {"info", "run", "ai", "confirm", "handin"}
DEFAULT_LAUNCHERS = ["START-WINDOWS.cmd", "AUTOPILOT-WINDOWS.cmd", "START-MAC.command", "AUTOPILOT-MAC.command",
                     "START-CODESPACE.sh", "AUTOPILOT-CODESPACE.sh"]
DEFAULT_EXCLUDE = ["*__pycache__*", "*.pyc", ".venv/*", "*/.venv/*", "state/*", "backups/*", "handin/*",
                   "output/*", ".quarto/*", "*.docx", ".DS_Store", "Thumbs.db", "guide/installed.json",
                   "log/guide-log.md", "log/setup.log"]
SECRET = re.compile(r"(?<![A-Za-z0-9])(PK|AK|CK)[A-Z0-9]{16,}(?![A-Za-z0-9])|(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{30,}|AIza[A-Za-z0-9_-]{35}")  # no word boundary: _KEY_ in Markdown has none
FIXED_TIME = (2026, 1, 1, 0, 0, 0)          # every zip entry gets this time, so the same files give the same hash
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z0-9.-]*[A-Za-z]{2,}")
HOME_PATH = re.compile(r"C:\\+Users\\+[a-z]|C:/+Users/+[a-z]|/Users/[a-z]+/|/home/[a-z]+/", re.I)  # \\ too (Markdown, JSON)


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b.replace(b"\r\n", b"\n")).hexdigest()


def lint(folder: pathlib.Path, cfg: dict) -> list[str]:
    errs: list[str] = []
    tpl = folder / cfg["template"]
    g = tpl / "guide"
    for f in ("kit.json", "steps.json"):
        if not (g / f).exists():
            errs.append(f"missing {cfg['template']}/guide/{f}")
    if errs:
        return errs
    kit = json.loads((g / "kit.json").read_text(encoding="utf-8"))
    steps = json.loads((g / "steps.json").read_text(encoding="utf-8"))
    # A regex written in JSON with ONE backslash is silently changed: "\b" is a backspace, so the word boundary
    # vanished and the key pattern never matched.
    pats = kit.get("handin", {}).get("secret_patterns", [])
    good = []
    for p in pats:
        if any(ord(c) < 32 for c in p):
            errs.append(f"kit.json secret pattern {p!r} holds a control character: write \\\\b, not \\b, in JSON")
            continue
        try:
            good.append(re.compile(p))
        except re.error as e:
            errs.append(f"kit.json secret pattern {p!r} is not a valid regex: {e}")
    if pats:
        planted = {"an Alpaca paper key id": "key PK" + "ABCDEFGH23" * 2 + " end",
                   # review 2026-11-17: a \b pattern misses a key in Markdown emphasis (_ is a word character)
                   "an Alpaca paper key id inside _underscores_": "key _PK" + "ABCDEFGH23" * 2 + "_ end"}
        for what, text in planted.items():
            if not any(rx.search(text) for rx in good):
                errs.append(f"kit.json secret patterns do not catch {what} (planted sample)")
    seen: list[str] = []
    for s in steps:
        sid = s.get("id", "?")
        where = f"step {sid}"
        if not s.get("id") or not s.get("title"):
            errs.append(f"{where}: needs id and title")
        if sid in seen:
            errs.append(f"{where}: duplicate id")
        if s.get("kind") not in KINDS:
            errs.append(f"{where}: kind must be one of {sorted(KINDS)}")
        for r in s.get("requires", []):
            if r not in seen:
                errs.append(f"{where}: requires {r}, which is not an earlier step")
        k = s.get("kind")
        if k == "run" and not s.get("cmd"):
            errs.append(f"{where}: run step needs cmd")
        if k == "confirm" and not (s.get("cmd") and s.get("preview")):
            errs.append(f"{where}: confirm step needs preview and cmd")
        if k == "info" and not ((g / "prompts" / f"{sid}.info.txt").exists() or s.get("text")):
            errs.append(f"{where}: info step needs prompts/{sid}.info.txt")
        if k == "ai":
            for ext in (".txt", ".why.txt", ".check.txt", ".fallback.txt"):
                if not (g / "prompts" / f"{sid}{ext}").exists():
                    errs.append(f"{where}: ai step needs prompts/{sid}{ext}")
        if k in ("run", "confirm") and not (g / "prompts" / f"{sid}.why.txt").exists():
            errs.append(f"{where}: needs prompts/{sid}.why.txt (what the step does, in plain words)")
        for argv in (s.get("cmd") or [], s.get("preview") or [], s.get("verify") or []):
            for a in argv:
                if a.endswith(".py") and not a.startswith("{") and not (tpl / a).exists():
                    errs.append(f"{where}: script {a} is not in the template")
        seen.append(sid)
    for p in kit.get("protected", []):
        if not (tpl / p).exists():
            errs.append(f"kit.json protected file missing: {p}")
    known = {f"{s}/{m}" for s, m in free_ai.models(json.loads(FREE_LIST.read_text(encoding="utf-8")))}
    if "models" in kit and not kit["models"]:
        errs.append("kit.json: models is empty: leave it out to use the course's list (free-ai.json), or name models from it")
    for m in kit.get("models", []):
        if m not in known:
            errs.append(f"kit.json models: {m} is not on the course's list of free models (free-ai.json)")
    if kit.get("finish_line") and kit["finish_line"] not in seen:
        errs.append(f"kit.json finish_line {kit['finish_line']!r} is not a step")
    h = kit.get("handin", {})
    if not h.get("include"):
        errs.append("kit.json: handin.include allow-list is empty")
    for f in tpl.rglob("*"):
        rel = f.relative_to(tpl).as_posix()
        if f.is_file() and not excluded(rel, cfg) and f.suffix in (".py", ".md", ".json", ".txt", ".toml", ".qmd", ".sh", ".cmd"):
            txt = f.read_text(encoding="utf-8", errors="ignore")
            if SECRET.search(txt):
                errs.append(f"{rel}: looks like it contains a key")
            if re.search(r"C:\\\\Users\\\\[a-z]|/Users/[a-z]+/|/home/[a-z]+/", txt) and "example" not in txt.lower():
                errs.append(f"{rel}: contains a personal home-folder path")
    return errs


def excluded(rel: str, cfg: dict) -> bool:
    return any(fnmatch.fnmatch(rel, g) for g in DEFAULT_EXCLUDE + cfg.get("exclude", []))


def stage(folder: pathlib.Path, cfg: dict, out: pathlib.Path) -> dict:
    tpl = folder / cfg["template"]
    name = tpl.name
    if out.exists():
        shutil.rmtree(out)
    (out / "lib").mkdir(parents=True)
    files: dict[str, str] = {}
    for f in sorted(tpl.rglob("*")):
        rel = f.relative_to(tpl).as_posix()
        if f.is_file() and not excluded(rel, cfg):
            dst = out / name / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dst)
    g = out / name / "guide"
    shutil.copy2(ENGINE / "guide.py", g / "guide.py")
    for f in (SKILL / "free-ai" / "free_ai.py", FREE_LIST, SHARE / "share.py", SHARE / "message.json"):
        shutil.copy2(f, g / f.name)
    (out / "PRIVACY.md").write_text(privacy.text(json.loads((SHARE / "message.json").read_text(encoding="utf-8")), "guide/share.py"), encoding="utf-8", newline="\n")
    kit = json.loads((g / "kit.json").read_text(encoding="utf-8"))
    kit["version"] = cfg["version"]; kit["id"] = cfg["id"]; kit.setdefault("title", cfg["title"])
    (g / "kit.json").write_text(json.dumps(kit, indent=2), encoding="utf-8")
    for p in kit.get("protected", []):                       # the copies the guide restores from
        d = g / "pristine" / p
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(tpl / p, d)
    for extra in cfg.get("lib_extra", []):
        shutil.copy2(folder / extra, out / "lib" / pathlib.Path(extra).name)
    shutil.copy2(ENGINE / "start.py", out / "lib" / "start.py")
    win = (ENGINE / "launchers" / "START-WINDOWS.cmd").read_text(encoding="utf-8")
    sh = (ENGINE / "launchers" / "START-MAC.command").read_text(encoding="utf-8")
    for n in cfg.get("launchers", DEFAULT_LAUNCHERS):
        body = win.replace("\r\n", "\n").replace("\n", "\r\n") if n.endswith(".cmd") else sh.replace("\r\n", "\n")
        (out / n).write_bytes(body.encode("utf-8"))
    for f in sorted((out / name).rglob("*")):
        if f.is_file():
            files[f.relative_to(out).as_posix()] = sha_bytes(f.read_bytes())
    rel = {"id": cfg["id"], "title": cfg["title"], "version": cfg["version"], "engine": (ENGINE / "VERSION").read_text().strip(),
           "template": name, "work_dir": cfg["work_dir"], "kit_owned": cfg.get("kit_owned", ["guide/*"]), "files": files}
    (out / "lib" / "release.json").write_text(json.dumps(rel, indent=1), encoding="utf-8")
    return rel


def fixed_docx(b: bytes) -> bytes:
    """A Word file is itself a zip whose entries carry the build time: rewrite it with FIXED_TIME so the same
    Markdown always gives the same bytes (and the release zip stays reproducible)."""
    import io
    src = zipfile.ZipFile(io.BytesIO(b))
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for i in src.infolist():
            info = zipfile.ZipInfo(i.filename, FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, src.read(i.filename))
    return out.getvalue()


ALWAYS_OK_EMAIL = ("example.invalid", "example.com", "users.noreply.github.com")


def shipped_text(src: pathlib.Path) -> str:
    """Everything a student can read in a shipped file. Word and PowerPoint files are zips of XML: every part is read
    (slides, speaker notes, comments, link targets): its text with the run tags removed (Word splits 'name@example.com'
    over several runs, so the raw XML would show a false half address) and each attribute value (mailto:/file: links). Anything else is read as text."""
    data = src.read_bytes()
    if src.suffix.lower() in (".docx", ".pptx", ".xlsx", ".docm", ".pptm") and zipfile.is_zipfile(src):
        parts = []
        with zipfile.ZipFile(src) as z:
            for n in z.namelist():
                if n.endswith((".xml", ".rels")):
                    xml = z.read(n).decode("utf-8", errors="ignore")
                    text = re.sub(r"<[^>]+>", "", re.sub(r"</(w|a):p>|<(w|a):br/>|<w:tab/>", "\n", xml))
                    parts += [text] + re.findall(r'="([^"]*)"', xml)   # text, then attribute values (link targets)
        return "\n".join(parts)
    return data.decode("utf-8", errors="ignore")


def scan_shipped(src: pathlib.Path, allowed: set[str]) -> list[str]:
    """Every match of every pattern (not only the first): an e-mail address not allowed in hackathon.json
    "allowed_emails" (or an example domain), a key, a personal home-folder path."""
    txt = shipped_text(src)
    out = []
    for rx, what in ((EMAIL, "an e-mail address"), (SECRET, "a key"), (HOME_PATH, "a personal home-folder path")):
        for m in rx.finditer(txt):
            v = m.group(0)
            if rx is EMAIL:
                dom = v.lower().rsplit("@", 1)[1]
                if v.lower() in allowed or any(dom == d or dom.endswith("." + d) for d in ALWAYS_OK_EMAIL):
                    continue
            out.append(f"{src.name}: holds {what} ({v[:12]}...): not shipped; remove it, leave the file out"
                       + (", or list the address in hackathon.json allowed_emails" if rx is EMAIL else ""))
    return out


def ship_docs(folder: pathlib.Path, cfg: dict, stage_dir: pathlib.Path, dist: pathlib.Path) -> list[str]:
    """D3: the deck, the student Word guides and the answer keys go into the zip. Returns problems (empty = fine)."""
    problems: list[str] = []
    ans = cfg.get("zip_answers_dir", "answers")
    conv = SKILL / "scripts" / "md_to_docx.py"
    plan: list[tuple[pathlib.Path, str]] = []
    for gl in cfg.get("zip_extra", []):
        hits = sorted(folder.glob(gl))
        if not hits:
            problems.append(f"zip_extra {gl!r} matches no file")
        plan += [(f, f.name) for f in hits]
    for key, sub in (("zip_docs", ""), ("zip_answers", ans + "/")):
        for gl in cfg.get(key, []):
            hits = sorted(folder.glob(gl))
            if not hits:
                problems.append(f"{key} {gl!r} matches no file")
            for md in hits:
                out = dist / "zipdocs"
                r = subprocess.run([sys.executable, "-I", str(conv), str(md), "--out", str(out)], capture_output=True, text=True)
                if r.returncode:
                    problems.append(f"{md.name}: Word copy failed: {r.stdout} {r.stderr}")
                    continue
                plan.append((out / md.with_suffix(".docx").name, sub + md.with_suffix(".docx").name))
                if sub:                                     # answer keys: the Markdown too (searchable, diffable)
                    plan.append((md, sub + md.name))
    allowed = {e.strip().lower() for e in cfg.get("allowed_emails", []) if isinstance(e, str) and e.strip()}
    scanned = sorted({md for gl in cfg.get("zip_docs", []) for md in folder.glob(gl)})   # the Markdown behind each Word copy
    for src in scanned + [s for s, _ in plan]:
        problems += scan_shipped(src, allowed)
    for src, rel in plan:
        dst = stage_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        data = src.read_bytes()
        dst.write_bytes(fixed_docx(data) if src.suffix == ".docx" else data)
    if (dist / "zipdocs").exists():
        shutil.rmtree(dist / "zipdocs")
    return problems


def make_zip(stage_dir: pathlib.Path, zpath: pathlib.Path) -> None:
    top = stage_dir.name
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(stage_dir.rglob("*")):
            if not f.is_file():
                continue
            arc = f"{top}/{f.relative_to(stage_dir).as_posix()}"
            info = zipfile.ZipInfo(arc, FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            mode = 0o755 if f.suffix in (".command", ".sh") else 0o644   # Mac keeps the launchers runnable
            info.external_attr = (0o100000 | mode) << 16
            info.create_system = 3                                      # unix, so the mode bits are read
            z.writestr(info, f.read_bytes())


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__); return 2
    folder = pathlib.Path(argv[0]).resolve()
    try:
        cfg = json.loads((folder / "hackathon.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"bad or missing hackathon.json: {e}"); return 2
    errs = lint(folder, cfg)
    if errs:
        print("LINT FAILED:"); [print("  - " + e) for e in errs]; return 1
    print("lint: OK")
    if "--lint" in argv:
        return 0
    dist = folder / cfg.get("dist", "dist")
    dist.mkdir(exist_ok=True)
    zip_folder = cfg.get("zip_folder", pathlib.Path(cfg["template"]).name + "-kit")
    st = dist / "stage" / zip_folder
    rel = stage(folder, cfg, st)
    problems = ship_docs(folder, cfg, st, dist)
    if problems:
        print("NOT BUILT (docs for the zip):"); [print("  - " + e) for e in problems]
        shutil.rmtree(dist / "stage", ignore_errors=True)
        return 1
    zpath = dist / f"{zip_folder}.zip"
    make_zip(st, zpath)
    digest = hashlib.sha256(zpath.read_bytes()).hexdigest()
    docs = []
    conv = SKILL / "scripts" / "md_to_docx.py"
    for key, sub in (("student_docs", "student"), ("instructor_docs", "instructor")):
        for gl in cfg.get(key, []):
            for md in sorted(folder.glob(gl)):
                r = subprocess.run([sys.executable, "-I", str(conv), str(md), "--out", str(dist / sub)],
                                   capture_output=True, text=True)
                if r.returncode:
                    print(r.stdout, r.stderr); return 1
                docs.append(f"{sub}/{md.with_suffix('.docx').name}")
                # People browse the hackathon folder, not dist/: a Word copy sits next to every .md.
                shutil.copy2(dist / sub / md.with_suffix(".docx").name, md.with_suffix(".docx"))
    info = {"id": cfg["id"], "version": cfg["version"], "engine": rel["engine"], "zip": zpath.name, "zip_sha256": digest,
            "zip_bytes": zpath.stat().st_size, "kit_files": len(rel["files"]), "docs": docs,
            "built": dt.datetime.now().isoformat(timespec="seconds")}
    (dist / "RELEASE.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    shutil.rmtree(dist / "stage")
    print(f"built {zpath.name}  {zpath.stat().st_size / 1e6:.2f} MB  sha256 {digest[:16]}  ({len(rel['files'])} kit files, {len(docs)} Word files)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
