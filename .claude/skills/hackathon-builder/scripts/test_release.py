"""Test the exact zip that ships: extract it fresh for every scenario and drive the guide end to end.

Usage:  python -I test_release.py <hackathon folder> [--only NAME] [--base DIR] [--keep]

1. Reads dist/RELEASE.json and checks the zip's SHA-256 against it (a rebuilt zip is a different release).
2. Built-in scenarios (every kit):
     launcher   the platform's own launcher (START-WINDOWS.cmd here on Windows, START-CODESPACE.sh under bash)
                runs through uv and prints the guide status
     inzip      start.py run from a "zip preview" path explains that the zip must be unzipped first
     damaged    a kit file deleted after unzipping is detected and named
     update     re-running the kit replaces a changed kit file (keeping a backup) and never touches student files
3. The kit's own scenarios: <hackathon>/tests/scenarios/*.json, each
     {"name", "label": "STUB|...", "args": [...], "env": {...}, "answers": [...], "fresh_home": true,
      "pre": [[cmd...]], "expect_exit": 0, "expect_status": {"step": "passed"}, "expect_files": [...],
      "expect_output": ["text"], "forbid_output": ["text"], "timeout": 900, "stdin": "typed into interactive steps"}
   or "runs": [{"args", "answers", "env", "stdin"}, ...] for several sessions (e.g. two trading days).
   Guide questions are answered from "answers"; "stdin" reaches commands that run attached to the terminal.
   The AI is scripts/stub_opencode.py unless the scenario sets "real_ai": true.
4. Writes <hackathon>/tests/results/<time>.json and prints Markdown rows for TEST-RESULTS.md, each with the
   evidence label and the first 12 characters of the zip hash.
Sandboxes go under ~/hb-tests (an ordinary path, not Temp, like a student's), deleted unless --keep.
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
import time
import zipfile

SKILL = pathlib.Path(__file__).resolve().parents[1]
STUB = SKILL / "scripts" / "stub_opencode.py"
IS_WIN = os.name == "nt"


def extract(zpath: pathlib.Path, dest: pathlib.Path) -> pathlib.Path:
    with zipfile.ZipFile(zpath) as z:
        z.extractall(dest)
        top = z.namelist()[0].split("/")[0]
    kit = dest / top
    if not IS_WIN:                                     # zipfile does not restore mode bits; unzip/Finder do
        for f in kit.glob("*.sh"):
            f.chmod(0o755)
        for f in kit.glob("*.command"):
            f.chmod(0o755)
    return kit


def run(argv, cwd, env, timeout=900, stdin_text=""):
    t0 = time.time()
    try:
        r = subprocess.run(argv, cwd=cwd, env=env, input=stdin_text, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
        return r.returncode, r.stdout + r.stderr, round(time.time() - t0, 1)
    except subprocess.TimeoutExpired as e:
        out = (e.stdout or "") if isinstance(e.stdout, str) else ""
        return 124, out + f"\n(TIMEOUT after {timeout} s)", round(time.time() - t0, 1)


def base_env(box: pathlib.Path, fresh_home: bool) -> dict:
    env = dict(os.environ, GUIDE_WORK_DIR=str(box / "work"), GUIDE_NO_CLIPBOARD="1", NO_COLOR="1",
               PYTHONIOENCODING="utf-8", GUIDE_OPENCODE=f"{sys.executable}|{STUB}")
    env["HACKATHON_SHARE"] = "off"                      # a test never asks, and never sends to the real address
    env["HACKATHON_FREE_AI_CACHE"] = str(box / "free-ai.json")
    for k in ("CODESPACES", "CODESPACE_NAME"):
        env.pop(k, None)
    # Mac Terminal, Codespaces and Git Bash set PWD to the folder the student started in; OpenCode trusts it.
    env["PWD"] = str(box)                              # not the work folder: the guide must set it for its children
    if fresh_home:
        home = box / "home"; home.mkdir(parents=True, exist_ok=True)
        env.update(HOME=str(home), USERPROFILE=str(home))
    return env


def builtin(name: str, zpath: pathlib.Path, box: pathlib.Path) -> tuple[bool, str, float]:
    kit = extract(zpath, box)
    env = base_env(box, fresh_home=False)
    py = [sys.executable, str(kit / "lib" / "start.py")]
    if name == "launcher":
        if IS_WIN:
            argv = ["cmd", "/c", str(kit / "START-WINDOWS.cmd"), "--status"]
        else:
            argv = ["bash", str(kit / "START-CODESPACE.sh"), "--status"]
        code, out, secs = run(argv, kit, env, 600, stdin_text="\n")
        ok = "where you are" in out and (box / "work" / "guide" / "guide.py").exists()
        return ok, out[-1500:], secs
    if name == "inzip":
        fake = box / "Temp" / "kit.zip" / "x"
        fake.mkdir(parents=True)
        (fake / "lib").mkdir(); shutil.copy2(kit / "lib" / "start.py", fake / "lib" / "start.py")
        code, out, secs = run([sys.executable, str(fake / "lib" / "start.py")], fake, env, 60)
        return code == 2 and "inside the zip" in out, out, secs
    if name == "damaged":
        rel = json.loads((kit / "lib" / "release.json").read_text(encoding="utf-8"))
        victim = sorted(rel["files"])[0]
        (kit / victim).unlink()
        code, out, secs = run(py + ["--setup-only"], kit, env, 60)
        return code == 2 and victim in out, out, secs
    if name == "update":
        code, out, secs = run(py + ["--setup-only"], kit, env, 120)
        if code:
            return False, out, secs
        rel = json.loads((kit / "lib" / "release.json").read_text(encoding="utf-8"))
        work = box / "work"
        owned = (work / "guide" / "steps.json")
        owned.write_text(owned.read_text(encoding="utf-8") + "\n", encoding="utf-8")   # a changed kit file
        # A student file is one no kit_owned glob covers (the first non-guide file may be kit-owned, e.g. AGENTS.md).
        inner = [k[len(rel["template"]) + 1:] for k in sorted(rel["files"]) if k.startswith(rel["template"] + "/")]
        student = next((work / i for i in inner
                        if not any(fnmatch.fnmatch(i, g) for g in rel.get("kit_owned", ["guide/*"]))), None)
        if student is None:
            return False, "no student-owned file in the kit to test with", secs
        student.write_text("STUDENT EDIT\n", encoding="utf-8")
        code, out2, secs2 = run(py + ["--setup-only"], kit, env, 120)
        backups = list((work / "backups").rglob("steps.json"))
        restored = owned.read_text(encoding="utf-8") == (kit / rel["template"] / "guide" / "steps.json").read_text(encoding="utf-8")
        kept = student.read_text(encoding="utf-8") == "STUDENT EDIT\n"
        ok = code == 0 and restored and kept and len(backups) == 1
        return ok, f"restored={restored} student_kept={kept} backups={len(backups)}\n{out2}", secs + secs2
    raise ValueError(name)


def scenario(sc: dict, zpath: pathlib.Path, box: pathlib.Path, folder: pathlib.Path) -> tuple[bool, str, float]:
    kit = extract(zpath, box)
    env = base_env(box, sc.get("fresh_home", True))

    def fill(v: str) -> str:
        return str(v).replace("{stub_dir}", str(STUB.parent)).replace("{box}", str(box)).replace("{hackathon}", str(folder))
    env.update({k: fill(v) for k, v in sc.get("env", {}).items()})
    if sc.get("real_ai"):
        env.pop("GUIDE_OPENCODE", None)
    notes = []
    code, out, secs = run([sys.executable, str(kit / "lib" / "start.py"), "--setup-only"], kit, env, 120)
    for cmd in sc.get("pre", []):
        c, o, s = run([sys.executable if a == "{python}" else fill(a) for a in cmd], box / "work", env, sc.get("timeout", 900))
        notes.append(f"pre {cmd[-1][:40]}: exit {c}")
        secs += s
    out = ""
    for n, rn in enumerate(sc.get("runs") or [{"args": sc.get("args", []), "answers": sc.get("answers")}]):
        if rn.get("answers") is not None:
            af = box / f"answers{n}.txt"; af.write_text("\n".join(rn["answers"]) + "\n", encoding="utf-8")
            env["GUIDE_ANSWERS"] = str(af)
        env.update({k: fill(v) for k, v in rn.get("env", {}).items()})   # e.g. a later simulated trading day
        code, o, s = run([sys.executable, str(kit / "lib" / "start.py")] + rn.get("args", []), kit, env, sc.get("timeout", 900),
                         stdin_text=rn.get("stdin", sc.get("stdin", "")))   # what a person types into interactive steps
        out += f"\n===== run {n + 1} =====\n" + o
        secs += s
    ok = True
    if code != sc.get("expect_exit", 0):
        ok = False; notes.append(f"exit {code} (expected {sc.get('expect_exit', 0)})")
    state = json.loads((box / "work" / "state" / "guide-state.json").read_text(encoding="utf-8")) \
        if (box / "work" / "state" / "guide-state.json").exists() else {"steps": {}}
    for step, want in sc.get("expect_status", {}).items():
        got = next((v["status"] for k, v in state["steps"].items() if k == step or k.startswith(step + "@")), "not run")
        if got != want:
            ok = False; notes.append(f"{step}: {got} (expected {want})")
    for f in sc.get("expect_files", []):
        if not list((box / "work").glob(f)):
            ok = False; notes.append(f"missing {f}")
    for t in sc.get("expect_output", []):
        if t not in out:
            ok = False; notes.append(f"output lacks {t!r}")
    for f in sc.get("forbid_files", []):
        if list((box / "work").glob(f)):
            ok = False; notes.append(f"unexpected file {f}")
    for t in sc.get("forbid_output", []):
        if t in out:
            ok = False; notes.append(f"output contains forbidden {t!r}")
    return ok, "; ".join(notes) + "\n" + out[-3000:], secs


def main(argv: list[str]) -> int:
    folder = pathlib.Path(argv[0]).resolve()
    only = argv[argv.index("--only") + 1] if "--only" in argv else None
    keep = "--keep" in argv
    base = pathlib.Path(argv[argv.index("--base") + 1]) if "--base" in argv else pathlib.Path.home() / "hb-tests"
    cfg = json.loads((folder / "hackathon.json").read_text(encoding="utf-8"))
    dist = folder / cfg.get("dist", "dist")
    rel = json.loads((dist / "RELEASE.json").read_text(encoding="utf-8"))
    zpath = dist / rel["zip"]
    digest = hashlib.sha256(zpath.read_bytes()).hexdigest()
    if digest != rel["zip_sha256"]:
        print(f"The zip does not match RELEASE.json ({digest[:12]} vs {rel['zip_sha256'][:12]}): rebuild first."); return 2
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    cases = [("launcher", None), ("inzip", None), ("damaged", None), ("update", None)]
    for f in sorted((folder / "tests" / "scenarios").glob("*.json")):
        sc = json.loads(f.read_text(encoding="utf-8"))
        cases.append((sc["name"], sc))
    results = []
    platform = "Windows" if IS_WIN else ("Codespace-container" if os.environ.get("CODESPACES") or pathlib.Path("/.dockerenv").exists() else sys.platform)
    for name, sc in cases:
        if only and name != only:
            continue
        box = base / f"{cfg['id']}-{stamp}-{name}"
        box.mkdir(parents=True, exist_ok=True)
        try:
            ok, detail, secs = (builtin(name, zpath, box) if sc is None else scenario(sc, zpath, box, folder))
        except Exception as e:                       # a crash in the harness is a failed test, not a pass
            ok, detail, secs = False, f"harness error: {e!r}", 0
        label = (sc or {}).get("label", "STUB" if name != "launcher" else "LOCAL-OS")
        results.append({"name": name, "ok": ok, "label": label, "seconds": secs, "platform": platform,
                        "detail": detail[-3000:]})
        print(f"{'PASS' if ok else 'FAIL'}  {name:<28} {secs:>7.1f}s  [{label}]")
        if not ok:
            print("      " + detail[:1500].replace("\n", "\n      "))
        if not keep and ok:
            shutil.rmtree(box, ignore_errors=True)
    out = folder / "tests" / "results"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{stamp}.json").write_text(json.dumps({"zip_sha256": digest, "version": rel["version"], "platform": platform,
                                                    "python": sys.version.split()[0], "results": results}, indent=2), encoding="utf-8")
    print(f"\nRows for TEST-RESULTS.md (zip {digest[:12]}, kit {rel['version']}, {platform}, {dt.date.today()}):")
    for r in results:
        print(f"| {r['name']} | {platform} | {r['label']} | {'RUN-PASS' if r['ok'] else 'RUN-FAIL'} | {r['seconds']:.1f} s | {digest[:12]} |")
    return 0 if all(r["ok"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
