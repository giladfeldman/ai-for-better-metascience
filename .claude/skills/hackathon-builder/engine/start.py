"""Install or update a hackathon kit into the student's work folder, then start the guide.

Engine of the hackathon-builder skill. Stdlib only. The launchers (START-*/AUTOPILOT-*) run:
    uv run --no-project --python 3.13 python lib/start.py [--autopilot] [--status] [--undo] [--setup-only]

Zip layout (built by scripts/build_release.py):
    <kit>/START-WINDOWS.cmd  START-MAC.command  START-CODESPACE.sh  (+ AUTOPILOT-*)
    <kit>/lib/start.py       this file
    <kit>/lib/release.json   id, version, template folder, work folder, kit-owned globs, sha256 of every file
    <kit>/<Template>/        the work folder as it is first installed (guide/ inside it)

Updating is safe to repeat: a kit-owned file (engine, prompts, vetted scripts) that differs from the new
release is replaced and the old copy kept in backups/update-<time>/; a student file (plan, report,
notes, output) is never overwritten. GUIDE_WORK_DIR overrides the work folder (tests).
"""
from __future__ import annotations

import datetime as dt
import fnmatch
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys

LIB = pathlib.Path(__file__).resolve().parent
KIT = LIB.parent
for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def say(msg: str = "") -> None:
    print(msg, flush=True)


def sha(f: pathlib.Path) -> str:
    return hashlib.sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def fail(msg: str) -> int:
    say(""); say("  " + msg.replace("\n", "\n  ")); say("")
    return 2


def work_dir(rel: dict) -> pathlib.Path:
    if os.environ.get("GUIDE_WORK_DIR"):
        return pathlib.Path(os.environ["GUIDE_WORK_DIR"]).expanduser()
    wd = rel.get("work_dir", {})
    if os.environ.get("CODESPACES") == "true" or os.environ.get("CODESPACE_NAME"):
        base = pathlib.Path(os.environ.get("METASCIENCE_DIR", "/workspaces/MetaScience"))
        return pathlib.Path(wd.get("codespace", str(base / rel["template"]))).expanduser()
    return pathlib.Path(wd.get("default", "~/" + rel["template"])).expanduser()


def install(rel: dict, dest: pathlib.Path) -> tuple[int, int, int, list[str]]:
    """Returns (new files, updated kit files, kept student files, backed-up paths)."""
    src_root = KIT / rel["template"]
    owned = rel.get("kit_owned", [])
    old = {}
    inst_f = dest / "guide" / "installed.json"
    if inst_f.exists():
        try:
            old = json.loads(inst_f.read_text(encoding="utf-8")).get("files", {})
        except ValueError:
            old = {}
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    new = upd = kept = 0
    backed: list[str] = []
    for relpath, digest in rel["files"].items():
        if not relpath.startswith(rel["template"] + "/"):
            continue
        inner = relpath[len(rel["template"]) + 1:]
        src, dst = KIT / relpath, dest / inner
        if not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst); new += 1
            continue
        if sha(dst) == digest:
            continue
        if any(fnmatch.fnmatch(inner, g) for g in owned):
            if old.get(inner) != sha(dst):        # changed since we installed it: keep a copy
                b = dest / "backups" / f"update-{stamp}" / inner
                b.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(dst, b); backed.append(inner)
            shutil.copy2(src, dst); upd += 1
        else:
            kept += 1
    inst_f.parent.mkdir(parents=True, exist_ok=True)
    inst_f.write_text(json.dumps({"id": rel["id"], "version": rel["version"], "installed": stamp,
                                  "files": {k[len(rel["template"]) + 1:]: v for k, v in rel["files"].items()
                                            if k.startswith(rel["template"] + "/")}}, indent=2), encoding="utf-8")
    return new, upd, kept, backed


def helper(dest: pathlib.Path, name: str):
    """share.py or free_ai.py from the kit. A problem in one of them must never stop the hackathon."""
    f = dest / "guide" / f"{name}.py"
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location(name, f)
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        return mod
    except Exception:
        return None


def tell_setup(rel: dict, dest: pathlib.Path, what: str, error: str) -> None:
    """Only after an earlier yes: when the setup fails there is no page to ask on."""
    share = helper(KIT / rel["template"], "share")
    if share:
        share.event(LIB, event=what, hackathon=rel["id"], version=rel["version"], error=error, run="first" if not dest.exists() else "again")


def main() -> int:
    args = sys.argv[1:]
    rel_f = LIB / "release.json"
    path_txt = str(KIT).lower()
    if not rel_f.exists() or (".zip" in path_txt and ("\\temp\\" in path_txt or "/tmp/" in path_txt)):
        return fail("This window was started from inside the zip file, so the other files are missing.\n"
                    "Close it, unzip the zip first (Windows: right-click > Extract All; Mac: double-click it),\n"
                    "then start the file inside the unzipped folder.")
    rel = json.loads(rel_f.read_text(encoding="utf-8"))
    missing = [r for r in rel["files"] if not (KIT / r).exists()]
    bad = [r for r in rel["files"] if (KIT / r).exists() and sha(KIT / r) != rel["files"][r]]
    if missing or bad:
        say("  Some kit files are missing or damaged (an incomplete unzip, or a cloud-sync folder):")
        for r in (missing + bad)[:8]:
            say("    " + r)
        return fail("Delete this folder, download the zip again, unzip it to your Desktop or Documents\n"
                    "(not inside OneDrive or iCloud), and start again.")
    dest = work_dir(rel)
    say(f"  {rel.get('title', rel['id'])}: kit version {rel['version']}")
    first = not dest.exists()
    try:
        new, upd, kept, backed = install(rel, dest)
    except OSError as e:
        tell_setup(rel, dest, "setup_failed", "disk_full" if e.errno == 28 else "permission" if isinstance(e, PermissionError) else "other")
        return fail(f"Could not write to {dest}: {e}\nClose any program that has these files open and try again.")
    if first:
        say(f"  Installed your work folder: {dest}")
    elif new or upd:
        say(f"  Updated your work folder {dest}: {new} new and {upd} updated kit files; your own files are untouched.")
        if backed:
            say(f"  You had changed {len(backed)} kit file(s); your versions are in backups/ inside the work folder.")
    if "--setup-only" in args:
        return 0
    guide = dest / "guide" / "guide.py"
    if not guide.exists():
        return fail(f"The guide is missing from {dest}. Start this file again; it will repair the folder.")
    share, env = helper(dest, "share"), dict(os.environ, PWD=str(dest), HACKATHON_RUN="first" if first else "again")
    free = helper(dest, "free_ai")
    if free and "--status" not in args and "--undo" not in args:
        free.refresh()                               # a newer list of free models, when there is one (4 seconds at most)
    if share and "--status" not in args and "--undo" not in args:
        share.ask_if_needed()                        # one question, once; no answer means nothing is sent
        share.event(dest, event="start", hackathon=rel["id"], version=rel["version"], run=env["HACKATHON_RUN"])
        if first or upd:
            share.event(dest, event="setup_ok", hackathon=rel["id"], version=rel["version"], run=env["HACKATHON_RUN"])
    # PWD too: OpenCode trusts PWD over the real folder (see guide.py, where it is set again for every child).
    return subprocess.run([sys.executable, str(guide)] + [a for a in args if a != "--setup-only"], cwd=dest, env=env).returncode


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
