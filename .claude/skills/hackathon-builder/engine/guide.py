"""Hackathon step-by-step guide - one implementation for Windows, Mac and Codespaces.

Engine of the hackathon-builder skill (engine/). Standard library
only; runs on the Python that uv provides (the course AI pack installs uv on every platform).
A kit ships a stamped copy in <work folder>/guide/guide.py with its own data files:

  guide/kit.json     id, title, version, protected files, hand-in rules, finish_line (step id), models (optional)
  guide/free-ai.json the free models of the course (free_ai.py reads it and looks for a newer list)
  guide/share.py     short messages and problem reports, only after the learner's yes (message.json says what)
  guide/steps.json   the steps, in order (see references/engine-contract.md)
  guide/prompts/     <id>.txt (prompt) .why.txt .check.txt .info.txt .fallback.txt .error.txt

  python guide/guide.py              learn mode: the student pastes each AI prompt into OpenCode
  python guide/guide.py --autopilot  the guide sends the AI prompts itself
  python guide/guide.py --status     show every step and its result

Never edit a kit's copy: change the skill's engine and rebuild the kit.
Test hooks (environment): GUIDE_ANSWERS=<file of answers, one per line>, GUIDE_OPENCODE=<opencode command>,
GUIDE_NO_CLIPBOARD=1, GUIDE_SILENT_SEC, GUIDE_MAX_SEC.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import threading
import time
import zipfile

ENGINE_VERSION = "1.1.0"
DATA_URI = re.compile(r"data:[\w/+.-]+;base64,[A-Za-z0-9+/=]+")   # embedded pictures/fonts in HTML reports
GUIDE = pathlib.Path(__file__).resolve().parent
ROOT = GUIDE.parent
# Every child (OpenCode, node, git, the kit's scripts) must work in the work folder. OpenCode takes its folder from
# the PWD variable when it is set, not from the real current folder; Mac Terminal, Codespaces and Git Bash set PWD
# to the folder the student started in (the download folder), so the AI edited the wrong copy (probed 2026-11-18,
# OpenCode 1.18.11, Hackathon 6). Setting it here covers every subprocess the guide starts.
os.environ["PWD"] = str(ROOT)
STATE_F = ROOT / "state" / "guide-state.json"
LOG_F = ROOT / "log" / "guide-log.md"
IS_WIN = os.name == "nt"
PASSING = {"passed", "waived"}
SILENT_SEC = int(os.environ.get("GUIDE_SILENT_SEC", "480"))      # no sign of AI work for 8 min -> stop it
MAX_SEC = int(os.environ.get("GUIDE_MAX_SEC", "1500"))           # 25 min in total -> stop it
RC_DEFERRED, RC_NOTHING = 10, 3                                   # exit codes a step command may use

if IS_WIN:
    os.system("")                                                 # turns on colour codes in the Windows console
for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


# ----------------------------------------------------------------------------- output and input
def say(msg: str = "") -> None:
    print(msg, flush=True)


def colour(code: str, msg: str) -> str:
    return msg if os.environ.get("NO_COLOR") else f"\033[{code}m{msg}\033[0m"


def title(msg: str) -> None:
    say(""); say(colour("1;36", "=" * 78)); say(colour("1;36", "  " + msg)); say(colour("1;36", "=" * 78))


def box(label: str, text: str) -> None:
    say(colour("1;33", f"----- {label} " + "-" * max(0, 70 - len(label))))
    say(text.rstrip())
    say(colour("1;33", "-" * 78))


_ANSWERS: list[str] | None = None


def ask(prompt: str, choices: str = "", default: str = "") -> str:
    """Ask one question. choices = allowed first letters (empty = free text). Test hook: GUIDE_ANSWERS."""
    global _ANSWERS
    if _ANSWERS is None and os.environ.get("GUIDE_ANSWERS"):
        _ANSWERS = pathlib.Path(os.environ["GUIDE_ANSWERS"]).read_text(encoding="utf-8").splitlines()
    while True:
        if _ANSWERS is not None:
            if not _ANSWERS:
                say(prompt + " [no scripted answer left: quitting]"); raise SystemExit(5)
            ans = _ANSWERS.pop(0); say(f"{prompt} {ans}")
        else:
            try:
                ans = input(prompt + " ")
            except EOFError:
                raise SystemExit(5)
        ans = ans.strip() or default
        if not choices or (ans[:1].upper() in choices.upper() and ans):
            return ans
        say(f"  Please type one of: {', '.join(choices.upper())}")


def read_text(name: str) -> str:
    f = GUIDE / "prompts" / name
    return f.read_text(encoding="utf-8").strip() if f.exists() else ""


def copy_to_clipboard(text: str) -> bool:
    if os.environ.get("GUIDE_NO_CLIPBOARD"):
        return False
    cmds = ([["powershell", "-NoProfile", "-Command", "$input | Set-Clipboard"]] if IS_WIN else
            [["pbcopy"], ["wl-copy"], ["xclip", "-selection", "clipboard"]])
    for c in cmds:
        if shutil.which(c[0]):
            try:
                subprocess.run(c, input=text, text=True, encoding="utf-8", timeout=15, check=True,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return True
            except Exception:
                continue
    return False


# ----------------------------------------------------------------------------- data files and state
def load_json(f: pathlib.Path, default):
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def helper(name: str):
    """free_ai.py and share.py stand beside this file in a built kit; without them the guide still works."""
    f = GUIDE / f"{name}.py"
    if not f.exists():
        return None
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, f)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


FREE, SHARE = helper("free_ai"), helper("share")
TRIED: set[str] = set()                    # models that did not answer since the guide was started
TRIES: dict[str, int] = {}                 # step -> how often it failed since the guide was started
KIT = load_json(GUIDE / "kit.json", {})
STEPS: list[dict] = load_json(GUIDE / "steps.json", [])


def load_state() -> dict:
    st = load_json(STATE_F, {})
    st.setdefault("steps", {})
    return st


def save_state(st: dict) -> None:
    STATE_F.parent.mkdir(parents=True, exist_ok=True)
    st["engine"], st["kit_version"] = ENGINE_VERSION, KIT.get("version", "?")
    tmp = STATE_F.with_suffix(".tmp")
    tmp.write_text(json.dumps(st, indent=2), encoding="utf-8")
    os.replace(tmp, STATE_F)


def log(step: str, status: str, detail: str = "") -> None:
    LOG_F.parent.mkdir(parents=True, exist_ok=True)
    new = not LOG_F.exists()
    with open(LOG_F, "a", encoding="utf-8") as f:
        if new:
            f.write("# Guide log (written by the guide, not by the AI)\n\n| time | step | result | detail |\n|---|---|---|---|\n")
        f.write(f"| {dt.datetime.now().isoformat(timespec='seconds')} | {step} | {status} | {detail.replace('|', '/')} |\n")


def record(st: dict, key: str, status: str, **extra) -> None:
    st["steps"][key] = {"status": status, "at": dt.datetime.now().isoformat(timespec="seconds"), **extra}
    save_state(st)
    log(key, status, ", ".join(f"{k}={v}" for k, v in extra.items()))


# ----------------------------------------------------------------------------- messages and reports (only after a yes)
def place_of(out: str) -> str:
    """The last line of the kit's OWN code in an error text, as file:line. Never a path."""
    hits = re.findall(r'([A-Za-z0-9_]+\.(?:py|R|mjs))(?:", line |:|#)(\d{1,5})', out)
    ours = load_json(GUIDE / "installed.json", {}).get("files", {})        # never the learner's own files: their names are theirs
    own = {pathlib.PurePosixPath(f).name for f in ours} | {"guide.py", "start.py"}
    return next((f"{n}:{ln}" for n, ln in reversed(hits) if n in own), "")


def error_kind(code: int, out: str) -> str:
    for kind, rx in (("disk_full", r"No space left|not enough space"), ("permission", r"PermissionError|Access is denied|Permission denied"),
                     ("network", r"URLError|ConnectionError|getaddrinfo|\bENOTFOUND\b|cannot open URL|timed out|Could not resolve"),
                     ("missing_tool", r"could not start |ModuleNotFoundError|there is no package called|command not found|is not recognized"),
                     ("file_missing", r"FileNotFoundError|No such file")):
        if re.search(rx, out, re.I):
            return kind
    return "script_error" if code else "check_failed"


def tell(what: str, step: str = "", error: str = "none", out: str = "", model: str = "", seconds: float | None = None) -> None:
    """One short message, if the learner said yes. Never stops or slows the guide."""
    if not SHARE:
        return
    try:
        sid = step.split("@")[0]
        n = TRIES[sid] = TRIES.get(sid, 0) + (what == "step_failed")
        SHARE.event(ROOT, event=what, hackathon=KIT.get("id", ""), version=str(KIT.get("version", "")), step=sid, error=error,
                    place=place_of(out), model=model.partition("/")[2], attempt=SHARE.bucket_attempt(n), run=os.environ.get("HACKATHON_RUN", "again"),
                    minutes=SHARE.bucket_minutes(None if seconds is None else round(seconds / 60)))
    except Exception:
        pass


def can_report() -> bool:
    try:
        return bool(SHARE and SHARE.receiver()) and os.environ.get("HACKATHON_SHARE", "").lower() not in ("off", "no", "0")
    except Exception:
        return False


def report(step: dict, out: str) -> None:
    """A problem report: the learner sees the whole text on a page and sends it or not."""
    SHARE.report.hackathon, SHARE.report.version = KIT.get("id", ""), str(KIT.get("version", ""))
    text = (f"Step {step['id']} ({step['title']}), kit {KIT.get('version')}, guide {ENGINE_VERSION}, {SHARE.system()}, Python {sys.version.split()[0]}\n"
            "What I saw or tried (write it here if you like):\n\nWhat the kit printed:\n" + out[-20_000:])
    say("  A page opened in your browser with the report. Read it, change it, and send it or not.")
    code = SHARE.report(text)
    say(f"  Sent. Your code is {code}." if code else "  Nothing was sent.")


def find_uv() -> str:
    """uv as the course AI pack installs it: on PATH, or in ~/.local/bin or ~/.cargo/bin (a fresh install is
    often not on PATH until the next window)."""
    found = shutil.which("uv")
    if found:
        return found
    exe = "uv.exe" if IS_WIN else "uv"
    for d in (pathlib.Path.home() / ".local" / "bin", pathlib.Path.home() / ".cargo" / "bin"):
        if (d / exe).exists():
            return str(d / exe)
    return "uv"


def expand(argv: list[str]) -> list[str]:
    """Placeholders in steps.json commands: {python} = the Python running the guide, {uv} = uv."""
    return [sys.executable if a == "{python}" else find_uv() if a == "{uv}" else a for a in argv]


def shown(argv: list[str]) -> str:
    return " ".join(argv).replace("{python}", "python").replace("{uv}", "uv")


# ----------------------------------------------------------------------------- running commands
def run_cmd(argv: list[str], timeout: int = 900, interactive: bool = False, show: bool = True) -> tuple[int, str]:
    """Run a fixed command in the work folder. Output is shown live and returned. Never raises."""
    argv = expand(argv)
    if interactive:                       # keys and confirmations: the student types into the command
        try:
            return subprocess.run(argv, cwd=ROOT, timeout=timeout).returncode, ""
        except (OSError, subprocess.TimeoutExpired) as e:
            return 124, str(e)
    try:
        p = subprocess.Popen(argv, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                             text=True, encoding="utf-8", errors="replace", **POPEN_GROUP,
                             env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1"))
    except OSError as e:
        return 127, f"could not start {argv[0]}: {e}"
    out: list[str] = []

    def pump() -> None:
        for line in p.stdout:
            out.append(line)
            if show:
                print("  " + line.rstrip(), flush=True)
    t = threading.Thread(target=pump, daemon=True); t.start()
    try:
        p.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        kill_tree(p)
        t.join(5)
        return 124, "".join(out) + f"\n(stopped after {timeout} s)"
    t.join(10)
    return p.returncode, "".join(out)


POPEN_GROUP = {} if IS_WIN else {"start_new_session": True}   # so a stuck AI can be stopped with its children


def kill_tree(p: subprocess.Popen) -> None:
    if IS_WIN:
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
        return
    try:
        os.killpg(p.pid, 9)
    except OSError:
        p.kill()


# ----------------------------------------------------------------------------- protected files
def sha(f: pathlib.Path) -> str:
    return hashlib.sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest() if f.exists() else "missing"


_BASE: dict[str, bytes] = {}       # the guide's own copy of each pristine file, read BEFORE the AI could touch it


def _protected_files() -> list[str]:
    # protected_generated: files the kit's own setup writes (e.g. the AI's settings); setup also writes their
    # pristine copy, so they are checked once that copy exists (and a kit update leaves the copy alone)
    return KIT.get("protected", []) + [p for p in KIT.get("protected_generated", []) if (GUIDE / "pristine" / p).exists()]


def remember_pristine() -> None:
    """Keep the pristine copies in memory (called before every AI step). guide/pristine is inside the work folder,
    which the AI can write to: comparing with it alone misses an AI that changes a file AND its copy (review
    2026-11-17)."""
    for p in _protected_files():
        if p not in _BASE and (GUIDE / "pristine" / p).exists():
            _BASE[p] = (GUIDE / "pristine" / p).read_bytes()


def _digest(b: bytes) -> str:
    return hashlib.sha256(b.replace(b"\r\n", b"\n")).hexdigest()


def check_protected(st: dict, step_key: str) -> None:
    """After an AI step: the files the AI must not change are compared with the guide's copy of the pristine files."""
    remember_pristine()
    files = _protected_files()
    copies = [p for p in _BASE if sha(GUIDE / "pristine" / p) != _digest(_BASE[p])]
    for p in copies:                                    # the reference copy itself was changed: put it back first
        (GUIDE / "pristine" / p).parent.mkdir(parents=True, exist_ok=True)
        (GUIDE / "pristine" / p).write_bytes(_BASE[p])
    changed = sorted(set(p for p in files if sha(ROOT / p) != (_digest(_BASE[p]) if p in _BASE else sha(GUIDE / "pristine" / p)))
                     | set(copies))
    if not changed:
        return
    if copies:
        log(step_key, "pristine-restored", " ".join(copies))
    say(colour("1;31", "\n  The AI changed files it must not change:"))
    for p in changed:
        say(f"    {p}")
    say("  " + KIT.get("protected_why", "These files keep the kit's method and checks correct; the AI may only change "
                                     "the files its prompt names."))
    say("  If you asked for this change (a fix or an idea of yours), keep it; otherwise put the original back.")
    a = ask("  R = put the original back (your version is kept in backups/)   K = keep the change (say why in the report):", "RK", "R")
    if a.upper().startswith("R"):
        stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        for p in changed:
            src, dst = ROOT / p, ROOT / "backups" / stamp / p
            if src.exists():
                dst.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(src, dst)
            (ROOT / p).parent.mkdir(parents=True, exist_ok=True)
            if p in _BASE:
                (ROOT / p).write_bytes(_BASE[p])
            else:
                shutil.copy2(GUIDE / "pristine" / p, ROOT / p)
        say(f"  Restored. The AI's versions are in backups/{stamp}/.")
        log(step_key, "protected-restored", " ".join(changed))
    else:
        log(step_key, "protected-kept", " ".join(changed))
        st.setdefault("protected_changes", []).append({"step": step_key, "files": changed})
        save_state(st)


# ----------------------------------------------------------------------------- the AI (OpenCode)
LIMIT_WORDS = re.compile(r"usage limit|rate limit|free usage|429|too many requests|quota", re.I)
# Error events with a known fix on the student's own computer (read from OpenCode's error event, never the answer)
KNOWN_FIXES = [
    (re.compile(r"key.{0,80}expired|expired.{0,80}key", re.I | re.S),
     "OpenCode is signed in with an old OpenCode key that has expired; the free models work without signing in.\n"
     "  Fix: in a terminal run   opencode auth logout   and choose OpenCode. Then choose R here."),
]


def known_fix(detail: str) -> str:
    return next((hint for rx, hint in KNOWN_FIXES if rx.search(detail)), "")


def opencode_exe() -> str | None:
    """The OpenCode program itself (engine 1.0.4, debt d-3bae62). On Windows the npm install puts a .cmd wrapper
    on PATH; a prompt sent through it passes cmd.exe, which drops every line after the first (measured 2026-12-04:
    a 3-line prompt arrived as line 1 only) and mangles & | < > ^ %. So start the opencode.exe the wrapper names."""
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


def opencode_cmd() -> list[str]:
    o = os.environ.get("GUIDE_OPENCODE")
    if o:
        return o.split("|")
    return [opencode_exe() or "opencode"]


def one_line_if_wrapper(argv: list[str], prompt: str) -> str:
    """Last resort when only a .cmd/.bat wrapper exists: join the lines, so nothing after line 1 is lost."""
    if os.name == "nt" and argv[0].lower().endswith((".cmd", ".bat")) and "\n" in prompt:
        say("    (OpenCode only reachable through its .cmd wrapper: the prompt is sent as one line)")
        return " ".join(line.strip() for line in prompt.splitlines() if line.strip())
    return prompt


def send_to_ai(prompt: str, model: str) -> tuple[str, str]:
    """Send one prompt with `opencode run --format json`. Returns (result, detail), result in
    ok | limit | error | silent | timeout. Errors are read from JSON error events and the exit
    code only - never from the AI's own words (it may well write 'API key' in a correct answer)."""
    oc = opencode_cmd()
    argv = oc + ["run", "--format", "json", *KIT.get("opencode_args", []), "-m", model, one_line_if_wrapper(oc, prompt)]
    try:
        p = subprocess.Popen(argv, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                             text=True, encoding="utf-8", errors="replace", **POPEN_GROUP)
    except OSError as e:
        return "error", f"could not start OpenCode: {e}"
    last = [time.time()]
    errors: list[str] = []
    events = [0]

    def pump() -> None:
        for line in p.stdout:
            last[0] = time.time()
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            kind = ev.get("type", "")      # only text and tool events count as an answer (not start/finish)
            if kind == "error" or (isinstance(ev.get("error"), dict) and ev["error"]):
                err = ev.get("error") or ev
                errors.append(json.dumps(err)[:400])
            elif kind in ("tool_use", "tool"):
                name = (ev.get("part") or {}).get("tool") or ev.get("tool") or "tool"
                say(f"    AI used {name}"); events[0] += 1
            elif kind == "text":
                txt = ((ev.get("part") or {}).get("text") or "").strip()
                if txt:
                    say("    AI: " + txt[:300].replace("\n", " ")); events[0] += 1
    err_lines: list[str] = []
    t1 = threading.Thread(target=pump, daemon=True); t1.start()
    t2 = threading.Thread(target=lambda: err_lines.extend(p.stderr), daemon=True); t2.start()
    start = time.time()
    while p.poll() is None:
        time.sleep(1)
        if time.time() - last[0] > SILENT_SEC:
            kill_tree(p); return "silent", f"no sign of work for {SILENT_SEC} seconds"
        if time.time() - start > MAX_SEC:
            kill_tree(p); return "timeout", f"still working after {MAX_SEC} seconds"
    t1.join(5); t2.join(5)
    detail = " ".join(errors) or "".join(err_lines)[-400:]
    if errors or p.returncode != 0:
        return ("limit" if LIMIT_WORDS.search(detail) else "error"), detail.strip() or f"exit {p.returncode}"
    if events[0] == 0:
        return "error", "OpenCode gave no answer"
    return "ok", f"{events[0]} events"


def current_model(st: dict) -> str:
    models = usable_models()
    return st.get("model") if st.get("model") in models else models[0]


def usable_models() -> list[str]:
    """The kit's own order when kit.json has one, else the course's list: OpenCode's free models, then the services
    this computer has a free key for."""
    if KIT.get("models"):
        return KIT["models"]
    have = FREE.connected()
    return ["/".join(m) for m in FREE.models() if m[0] in have]


def next_model(st: dict) -> str | None:
    """A model that has not failed yet, from another service when there is one: a used-up service is used up for all its models."""
    cur = current_model(st)
    rest = [m for m in usable_models() if m != cur and m not in TRIED]
    return next((m for m in rest if m.partition("/")[0] != cur.partition("/")[0]), rest[0] if rest else None)


# ----------------------------------------------------------------------------- step kinds
def step_info(step: dict, st: dict, key: str) -> str:
    box("READ THIS", read_text(f"{step['id']}.info.txt") or step.get("text", ""))
    ask("  Enter = next step:")
    return "passed"


def verify(step: dict) -> tuple[str, str]:
    """Run the step's automatic check. Returns (status, output)."""
    if not step.get("verify"):
        return "passed", ""
    say("  Checking the result automatically ...")
    code, out = run_cmd(step["verify"], timeout=step.get("timeout", 900))
    if code == 0 or code == RC_NOTHING:
        return "passed", out
    if code == RC_DEFERRED:
        return "deferred", out
    return "failed", out


def step_run(step: dict, st: dict, key: str) -> str:
    why = read_text(f"{step['id']}.why.txt")
    if why:
        box("WHAT THIS STEP DOES", why)
    while True:
        say(colour("1", f"  Running: {shown(step['cmd'])}"))
        t0 = time.time()
        code, out = run_cmd(step["cmd"], timeout=step.get("timeout", 900), interactive=step.get("interactive", False))
        secs = round(time.time() - t0)
        if code == RC_DEFERRED:
            say(colour("1;33", "  Not possible yet - see the message above. The guide will offer this step again next time."))
            return "deferred"
        if code in (0, RC_NOTHING):
            status, vout = verify(step)
            if status == "passed":
                check = read_text(f"{step['id']}.check.txt")
                if check:
                    box("WHAT YOU SHOULD SEE", check)
                st["steps"].setdefault(key, {})["seconds"] = secs
                return "passed"
            if status == "deferred":
                return "deferred"
            say(colour("1;31", "  The automatic check did not pass."))
            out = vout
        else:
            say(colour("1;31", f"  The command stopped with an error (exit {code})."))
        tell("step_failed", key, error_kind(code if code not in (0, RC_NOTHING) else 0, out), out, seconds=time.time() - t0)
        err = read_text(f"{step['id']}.error.txt") or read_text("error.txt")
        if err:
            box("IF YOU WANT THE AI'S HELP, PASTE THIS INTO OPENCODE", err)
        more = can_report()
        a = ask("  R = run it again   S = skip this step for now   " + ("P = report the problem   " if more else "") + "Q = save and quit:",
                "RSQ" + "P" * more, "R")
        while a.upper().startswith("P"):
            report(step, out)
            a = ask("  R = run it again   S = skip this step for now   Q = save and quit:", "RSQ", "R")
        if a.upper().startswith("S"):
            return "skipped"
        if a.upper().startswith("Q"):
            raise SystemExit(0)


def step_confirm(step: dict, st: dict, key: str) -> str:
    """A step with consequences outside the computer (an order). The preview command prints what would
    happen and a line 'CONFIRM: <word>'; the student must type that word. Never automatic, not even in
    autopilot."""
    why = read_text(f"{step['id']}.why.txt")
    if why:
        box("WHAT THIS STEP DOES", why)
    code, out = run_cmd(step["preview"], timeout=step.get("timeout", 300))
    if code == RC_NOTHING:
        say("  Nothing to do today."); return "passed"
    if code == RC_DEFERRED:
        return "deferred"
    m = re.search(r"^CONFIRM:\s*(\S+)", out, re.M)
    if code != 0 or not m:
        say(colour("1;31", "  The preview failed; nothing was sent.")); return "failed"
    word = m.group(1)
    a = ask(f"  To go ahead, type {word} and press Enter (anything else = do not send):")
    if a.strip().upper() != word.upper():
        say("  Not sent."); return "skipped"
    # interactive: the command inherits this window, so it can tell that a person is at the keyboard
    code, out = run_cmd(step["cmd"] + ["--confirmed", word], timeout=step.get("timeout", 300), interactive=True)
    if code in (0, RC_NOTHING):
        return verify(step)[0]
    say(colour("1;31", "  It did not go through - read the message above. Running the step again is safe: it never sends twice."))
    return "failed"


def step_ai(step: dict, st: dict, key: str, autopilot: bool) -> str:
    """Every way out of an AI step - passed, skipped, the route without the AI after an error, quitting - checks
    the protected files (review 2026-11-17: the route without the AI used to skip the check)."""
    remember_pristine()
    try:
        return _step_ai(step, st, key, autopilot)
    finally:
        check_protected(st, key)


def _step_ai(step: dict, st: dict, key: str, autopilot: bool) -> str:
    sid = step["id"]
    prompt = read_text(f"{sid}.txt")
    why, check, fallback = read_text(f"{sid}.why.txt"), read_text(f"{sid}.check.txt"), read_text(f"{sid}.fallback.txt")
    t0 = time.time()
    mode = "autopilot" if autopilot else "learn"
    recheck = False
    while True:
        if recheck:                      # after a fix prompt: check again, do not send the step's prompt again
            recheck = False
        else:
            box("PROMPT (copy all of it)", prompt)
            if why:
                box("WHY IT IS WRITTEN THIS WAY", why)
            if mode == "learn":
                copied = copy_to_clipboard(prompt)
                say(("  The prompt is copied. " if copied else "  Select the prompt above and copy it. ")
                    + f"Paste it into OpenCode (in your {ROOT.name} folder), press Enter there,")
                say("  and wait until the AI has finished. You may change the prompt first - that is part of learning.")
                say("  Then press Enter: the guide checks the result itself and tells you what it found.")
                a = ask("  Enter = check the result now   A = let the guide send it   N = do it without the AI   S = skip   Q = quit:",
                        "DANSQ", "D")
                c = a.upper()[:1]
                if c == "Q":
                    raise SystemExit(0)
                if c == "S":
                    return "skipped"
                if c == "N":
                    return no_ai(step, fallback, st, key)
                if c == "A":
                    mode = "autopilot"
            if mode == "autopilot":
                model = current_model(st)
                say(f"  Sending the prompt to {model} ... (this can take a few minutes; do not close the window)")
                result, detail = send_to_ai(prompt, model)
                log(key, "ai-" + result, f"model={model} {detail[:120]}")
                if result != "ok":
                    say(colour("1;31", {"limit": "  The free AI says its free limit is used up for now.",
                                        "silent": "  The AI showed no sign of work for a long time, so the guide stopped it.",
                                        "timeout": "  The AI took too long, so the guide stopped it.",
                                        "error": "  OpenCode reported an error."}[result]))
                    say("  " + detail[:300])
                    if known_fix(detail):
                        say(colour("1;33", "  " + known_fix(detail)))
                    tell("step_failed", key, {"limit": "ai_limit", "error": "other"}.get(result, "ai_silent"), model=model, seconds=time.time() - t0)
                    TRIED.add(model)
                    nxt = next_model(st)
                    page = FREE.key_page(have=FREE.connected()) if FREE and not nxt else None
                    if page:
                        say(f"  Every free model on this computer has been tried. You can make a free key at {page[1]} ({page[0]}; never enter a bank card)"
                            " and connect it in OpenCode, or do the step without the AI.")
                    opts = ("M = try the next model (" + nxt + ")   " if nxt else "") + "N = do it without the AI   R = try again   Q = quit:"
                    a = ask("  " + opts, ("M" if nxt else "") + "NRQ", "N")
                    c = a.upper()[:1]
                    if c == "M" and nxt:
                        st["model"] = nxt; save_state(st)
                    elif c == "N":
                        return no_ai(step, fallback, st, key)
                    elif c == "Q":
                        raise SystemExit(0)
                    continue
        check_protected(st, key)
        if check:
            box("CHECK THE RESULT", check)
        status, vout = verify(step)
        if status == "deferred":
            return "deferred"
        if status != "passed":
            tell("step_failed", key, "check_failed", vout, seconds=time.time() - t0)
        # The guide's own check decides, never a typed "it looks right"; S = skip, always.
        if status == "passed" and not step.get("verify"):
            say(colour("1;33", "  This step has no automatic check: look at the result yourself."))
        elif status == "passed":
            say(colour("1;32", "  The automatic check passed."))
        else:
            say(colour("1;31", "  The automatic check did not pass (its message is above)."))
        if status == "passed":
            a = ask("  Enter = next step   E = something still looks wrong (get the fix prompt)   R = send again   S = skip:",
                    "YENRS", "Y")
        else:
            a = ask("  E = get the fix prompt for the AI   N = do it without the AI   R = send again   S = skip for now:",
                    "YENRS", "E")
        c = a.upper()[:1]
        if c == "S":
            return "skipped"
        if c == "Y" and status == "passed":
            st["steps"].setdefault(key, {})["seconds"] = round(time.time() - t0)
            return "passed"
        if c == "Y":
            say("  The automatic check still fails, so the step is not done yet. Choose E, N, R, or S to skip it.")
            recheck = True
            continue
        if c == "N":
            return no_ai(step, fallback, st, key)
        if c == "E":
            box("PASTE THIS INTO OPENCODE, THEN DESCRIBE WHAT IS WRONG", read_text(f"{sid}.error.txt") or read_text("fix.txt")
                or "Something is wrong with the last step: <describe what you see>. Explain the cause, fix it, and tell me how to check it.")
            b = ask("  Paste it into OpenCode and wait for the answer. Enter = check again   S = skip for now:", "DS", "D")
            if b.upper().startswith("S"):
                return "skipped"
            recheck = True
            continue
        # R: send again (allowed: AI steps only change files inside the folder; protected files are checked)


def no_ai(step: dict, fallback: str, st: dict, key: str) -> str:
    """The route without the AI: the free AI can be down for the whole class, and the lesson must survive."""
    box("WITHOUT THE AI", fallback or "Do this step yourself, using the prompt above as your instructions.")
    a = ask("  Enter = check my work now   S = skip for now:", "DS", "D")
    check_protected(st, key)                 # before the step's own check runs: it must be the kit's version
    if a.upper().startswith("S"):
        return "skipped"
    status, _ = verify(step)
    if status != "passed":
        say(colour("1;31", "  The automatic check does not pass yet (its message is above). The step stays open."))
        return status
    if not step.get("verify"):
        say(colour("1;33", "  This step has no automatic check: look at the result yourself."))
    st["steps"].setdefault(key, {})["route"] = "no-ai"
    return "passed"


def step_handin(step: dict, st: dict, key: str) -> str:
    rules = KIT.get("handin", {})
    files = student_files()
    secrets = [re.compile(p) for p in rules.get("secret_patterns", [])]
    home = str(pathlib.Path.home())
    problems = []
    for f, rel in files:
        # Every file is scanned, whatever its size (a size limit let a key hide in a big file). Pictures and fonts
        # embedded in a self-contained report (data:...;base64,...) are long letter-digit runs that look like keys:
        # they are blanked first, keeping line numbers (seen 2026-11-17: every Quarto report was refused).
        txt = DATA_URI.sub(lambda m: "data:," + "\n" * m.group(0).count("\n"), f.read_text(encoding="utf-8", errors="ignore"))
        hit = next((m for r in secrets for m in [r.search(txt)] if m), None)
        if hit:
            problems.append(f"{rel}: looks like it contains a key (line {txt.count(chr(10), 0, hit.start()) + 1}, "
                            f"starts '{hit.group(0)[:4]}...')")
        if home in txt or home.replace("\\", "/") in txt:
            problems.append(f"{rel}: contains your home-folder path ({home})")
    if problems:
        say(colour("1;31", "  The hand-in would contain private data, so it was not made:"))
        for p in problems:
            say("    " + p)
        say("  Remove it from those files (or ask the teacher), then run this step again.")
        return "failed"
    # where the team name lives is the kit's choice (kit.json handin.team_from = [file, key]); one kit keeps it in
    # its plan. A fixed path named every hand-in of one kit "..._team_...".
    src, field = rules.get("team_from", ["prereg/strategy.json", "team"])
    team = re.sub(r"[^A-Za-z0-9]+", "-", str(load_json(ROOT / src, {}).get(field) or "team")).strip("-") or "team"
    out = ROOT / "handin" / f"{rules.get('name', 'handin')}_{team}_{dt.date.today().isoformat()}.zip"
    out.parent.mkdir(exist_ok=True)
    summary = {"kit": KIT.get("id"), "kit_version": KIT.get("version"), "engine": ENGINE_VERSION,
               "made": dt.datetime.now().isoformat(timespec="seconds"), "steps": st["steps"],
               "protected_changes": st.get("protected_changes", [])}
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f, rel in files:
            z.write(f, rel)
        z.writestr("HANDIN-SUMMARY.json", json.dumps(summary, indent=2))
    mb = out.stat().st_size / 1e6
    if mb > rules.get("max_mb", 20):
        say(colour("1;31", f"  The hand-in is {mb:.1f} MB, over the {rules.get('max_mb', 20)} MB limit.")); return "failed"
    say(colour("1;32", f"  Hand-in made: {out}  ({mb:.1f} MB, {len(files)} files)"))
    say("  Upload this one file to the course page. It holds no keys and no environment folder.")
    return "passed"


# ----------------------------------------------------------------------------- snapshots (undo)
SNAP_DIR = ROOT / "state" / "snapshots"


def student_files() -> list[tuple[pathlib.Path, str]]:
    rules = KIT.get("handin", {})
    inc, exc = rules.get("include", []), rules.get("exclude", [])
    out = []
    for f in sorted(ROOT.rglob("*")):
        rel = f.relative_to(ROOT).as_posix()
        if f.is_file() and any(fnmatch.fnmatch(rel, g) for g in inc) and not any(fnmatch.fnmatch(rel, g) for g in exc):
            out.append((f, rel))
    return out


def snapshot(key: str) -> None:
    """After every passed step: a zip of the student's files, so a later AI mistake can be undone."""
    SNAP_DIR.mkdir(parents=True, exist_ok=True)
    name = f"{dt.datetime.now().strftime('%Y%m%d-%H%M%S')}_{re.sub(r'[^A-Za-z0-9@.-]', '_', key)}.zip"
    with zipfile.ZipFile(SNAP_DIR / name, "w", zipfile.ZIP_DEFLATED) as z:
        for f, rel in student_files():
            if f.stat().st_size < 5_000_000:
                z.write(f, rel)
    for old in sorted(SNAP_DIR.glob("*.zip"))[:-30]:
        old.unlink()


def undo() -> int:
    snaps = sorted(SNAP_DIR.glob("*.zip"))
    if not snaps:
        say("  No snapshots yet: a snapshot is saved after every step that passes."); return 0
    say("  Saved snapshots (newest last):")
    for i, s in enumerate(snaps[-10:], 1):
        say(f"    {i}. {s.stem}")
    a = ask("  Number of the snapshot to go back to (Enter = cancel):", "", "")
    if not a.isdigit() or not 1 <= int(a) <= len(snaps[-10:]):
        say("  Nothing changed."); return 0
    snap = snaps[-10:][int(a) - 1]
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    for f, rel in student_files():                       # keep today's files before going back
        dst = ROOT / "backups" / f"before-undo-{stamp}" / rel
        dst.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(f, dst)
    with zipfile.ZipFile(snap) as z:
        z.extractall(ROOT)
    say(f"  Files are back as they were at {snap.stem}. Today's versions are in backups/before-undo-{stamp}/.")
    log("undo", "restored", snap.stem)
    return 0


# ----------------------------------------------------------------------------- main loop
def instance_of(step: dict) -> str | None:
    if not step.get("daily"):
        return None
    code, out = run_cmd(step.get("instance", ["{python}", "-c", "import datetime;print(datetime.date.today())"]),
                        timeout=120, show=False)
    lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
    return lines[-1] if code == 0 and lines else None


def req_key(req: str, inst: str | None) -> str:
    """A daily step that requires another daily step needs that step on the SAME day (5B needs today's 5A)."""
    other = next((s for s in STEPS if s["id"] == req), {})
    return f"{req}@{inst}" if inst and other.get("daily") else req


def show_status(st: dict) -> None:
    title(f"{KIT.get('title', 'Hackathon')} - where you are")
    for s in STEPS:
        recs = {k: v for k, v in st["steps"].items() if k == s["id"] or k.startswith(s["id"] + "@")}
        if not recs:
            say(f"  {'not yet':<10} {s['id']:<5} {s['title']}")
        for k, v in recs.items():
            say(f"  {v['status']:<10} {k:<5} {s['title']}" + (f"  [{v['route']}]" if v.get("route") else ""))


def run(autopilot: bool, only: str | None) -> int:
    st = load_state()
    title(f"{KIT.get('title', 'Hackathon')}  -  kit {KIT.get('version', '?')}, guide {ENGINE_VERSION}"
          + ("  -  AUTOPILOT" if autopilot else ""))
    say(f"  Work folder: {ROOT}")
    if st["steps"]:
        say("  Welcome back. The guide continues where you stopped (close this window at any time).")
    total = len(STEPS)
    for n, step in enumerate(STEPS, 1):
        if only and step["id"] != only:
            continue
        inst = instance_of(step)
        if step.get("daily") and inst is None:
            say(colour("1;31", f"  Step {step['id']}: could not find today's trading date (internet?). Skipped for now."))
            continue
        key = step["id"] + (f"@{inst}" if inst else "")
        prev = st["steps"].get(key, {})
        if not only and prev.get("status") in PASSING:
            continue
        missing = [r for r in step.get("requires", []) if st["steps"].get(req_key(r, inst), {}).get("status") not in PASSING]
        if missing:
            say(colour("1;33", f"\n  Step {step['id']} ({step['title']}) waits for step {', '.join(missing)} to pass first."))
            if step.get("blocks_rest", True):
                break
            continue
        st["steps"].get(key, {}).pop("route", None)               # a step done again is counted by how it is done now
        failures = TRIES.get(step["id"], 0)
        title(f"Step {step['id']}  ({n} of {total})  {step['title']}" + (f"  -  trading day {inst}" if inst else ""))
        kind = step["kind"]
        try:
            if kind == "info":
                status = step_info(step, st, key)
            elif kind == "run":
                status = step_run(step, st, key)
                for p in KIT.get("protected_generated", []):    # kit setup may write these again: take its new copy
                    _BASE.pop(p, None)
            elif kind == "confirm":
                status = step_confirm(step, st, key)
            elif kind == "ai":
                status = step_ai(step, st, key, autopilot)
            elif kind == "handin":
                status = step_handin(step, st, key)
            else:
                say(f"  Unknown step kind {kind}: tell the teacher."); status = "blocked"
        except KeyboardInterrupt:
            say("\n  Stopped. Your progress is saved."); return 0
        extra = {k: v for k, v in st["steps"].get(key, {}).items() if k in ("seconds", "route")}
        record(st, key, status, mode="autopilot" if autopilot else "learn", **extra)
        if status == "failed" and TRIES.get(step["id"], 0) == failures:       # hand-in, confirm, by hand: not told yet
            tell("step_failed", key, "check_failed")
        if status == "skipped" or extra.get("route") == "no-ai":
            tell("step_skipped" if status == "skipped" else "step_no_ai", key)
        if status == "passed" and step["id"] == KIT.get("finish_line") and not st.get("told_finish_line"):
            st["told_finish_line"] = True; save_state(st)
            tell("finish_line", key)
        if status == "passed":
            snapshot(key)
        if status == "failed" and not step.get("optional"):
            # Never forced to finish a stage. The step stays open (status 'failed',
            # truthful); steps that need its result wait, the others go on.
            say(colour("1;33", f"  Step {step['id']} did not pass its check and stays open. The guide goes on; "
                               f"redo it later with --step {step['id']} (or start the guide again)."))
    show_status(st)
    required = [s for s in STEPS if not s.get("optional") and not s.get("daily")]
    left = [s["id"] for s in required if st["steps"].get(s["id"], {}).get("status") not in PASSING]
    if left:
        say(f"\n  Still to do: steps {', '.join(left)}. Start the guide again at any time; it continues here.")
    else:
        say(colour("1;32", "\n  Every required step has passed."))
        if not st.get("told_finished"):
            st["told_finished"] = True; save_state(st)
            tell("finished")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Hackathon step-by-step guide")
    ap.add_argument("--autopilot", action="store_true", help="the guide sends the AI prompts itself")
    ap.add_argument("--status", action="store_true", help="show the steps and their results")
    ap.add_argument("--step", help="do (or redo) one step by its id")
    ap.add_argument("--undo", action="store_true", help="go back to a saved snapshot of your files")
    ap.add_argument("--version", action="store_true")
    a = ap.parse_args()
    if a.undo:
        return undo()
    if a.version:
        say(f"guide {ENGINE_VERSION}, kit {KIT.get('id')} {KIT.get('version')}"); return 0
    if not STEPS:
        say("The guide's data files are missing (guide/steps.json). Unzip the kit again."); return 2
    if a.status:
        show_status(load_state()); return 0
    return run(a.autopilot, a.step)


if __name__ == "__main__":
    sys.exit(main())
