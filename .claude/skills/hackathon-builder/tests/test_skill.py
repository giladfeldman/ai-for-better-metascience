"""Tests for the hackathon-builder engine and scripts.   Run:  python -m pytest -q tests

The demo kit in tests/fixture exercises every step kind and every failure path through the exact zip
(scripts/test_release.py). The other tests plant one defect each and check the builder or the engine
catches it. Not every one was watched failing while being written, so a test here that has never failed is a partial gate until it has.
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import zipfile

import pytest

SKILL = pathlib.Path(__file__).resolve().parents[1]
FIX = SKILL / "tests" / "fixture"
PY = sys.executable


def build(folder: pathlib.Path, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run([PY, "-I", str(SKILL / "scripts" / "build_release.py"), str(folder), *extra],
                          capture_output=True, text=True)


@pytest.fixture()
def kit(tmp_path):
    dst = tmp_path / "hack"
    shutil.copytree(FIX, dst, ignore=shutil.ignore_patterns("dist", "results"))
    return dst


def test_demo_release_end_to_end():
    r = build(FIX)
    assert r.returncode == 0, r.stdout + r.stderr
    t = subprocess.run([PY, "-I", str(SKILL / "scripts" / "test_release.py"), str(FIX)], capture_output=True, text=True,
                       timeout=1200)
    assert t.returncode == 0, t.stdout[-4000:]
    assert t.stdout.count("PASS ") >= 15


def test_build_is_reproducible(kit):
    assert build(kit).returncode == 0
    a = hashlib.sha256((kit / "dist" / "Demo-kit.zip").read_bytes()).hexdigest()
    assert build(kit).returncode == 0
    b = hashlib.sha256((kit / "dist" / "Demo-kit.zip").read_bytes()).hexdigest()
    assert a == b


def test_zip_keeps_mac_launchers_runnable_and_windows_crlf(kit):
    assert build(kit).returncode == 0
    with zipfile.ZipFile(kit / "dist" / "Demo-kit.zip") as z:
        info = {i.filename.split("/", 1)[1]: i for i in z.infolist()}
        assert (info["START-MAC.command"].external_attr >> 16) & 0o111
        assert (info["START-CODESPACE.sh"].external_attr >> 16) & 0o111
        assert b"\r\n" in z.read("Demo-kit/START-WINDOWS.cmd")
        assert b"\r\n" not in z.read("Demo-kit/START-MAC.command")
        assert "Demo-kit/Demo/guide/guide.py" in z.namelist()
        assert "Demo-kit/Demo/guide/pristine/tools/safe.py" in z.namelist()
        assert not any("__pycache__" in n or "/output/" in n for n in z.namelist())


def test_engine_copy_in_zip_is_the_skill_engine(kit):
    assert build(kit).returncode == 0
    with zipfile.ZipFile(kit / "dist" / "Demo-kit.zip") as z:
        assert z.read("Demo-kit/Demo/guide/guide.py") == (SKILL / "engine" / "guide.py").read_bytes()
        assert z.read("Demo-kit/lib/start.py") == (SKILL / "engine" / "start.py").read_bytes()


@pytest.mark.parametrize("plant, expect", [
    (lambda k: (k / "kit/Demo/guide/prompts/A1.fallback.txt").unlink(), "A1.fallback.txt"),
    (lambda k: (k / "kit/Demo/guide/prompts/A1.why.txt").unlink(), "A1.why.txt"),
    (lambda k: (k / "kit/Demo/guide/prompts/R1.why.txt").unlink(), "R1.why.txt"),
    (lambda k: (k / "kit/Demo/tools/safe.py").unlink(), "protected file missing"),
    (lambda k: (k / "kit/Demo/notes/x.md").write_text("key PKABCDEFGHIJKLMNOPQRST"), "looks like it contains a key"),
    (lambda k: (k / "kit/Demo/notes/y.md").write_text("see C:\\\\Users\\\\jane\\\\x"), "home-folder path"),
    (lambda k: _edit_steps(k, lambda s: s.append({"id": "Z", "kind": "magic", "title": "z"})), "kind must be"),
    (lambda k: _edit_steps(k, lambda s: s[1].update(requires=["H1"])), "not an earlier step"),
    (lambda k: _edit_steps(k, lambda s: s.append(dict(s[0]))), "duplicate id"),
    (lambda k: _edit_steps(k, lambda s: s[1].update(cmd=["{python}", "tools/nothere.py"])), "not in the template"),
    (lambda k: _edit_kit(k, lambda j: j.update(models=[])), "models"),
    (lambda k: _edit_kit(k, lambda j: j["handin"].update(include=[])), "allow-list"),
    # one backslash in JSON turns the regex word boundary into a backspace character
    (lambda k: _edit_kit(k, lambda j: j["handin"].update(secret_patterns=["\x08(PK|AK)[A-Z0-9]{16,}\x08"])),
     "control character"),
    (lambda k: _edit_kit(k, lambda j: j["handin"].update(secret_patterns=["sk-[A-Za-z0-9]{20,}"])), "do not catch"),
    (lambda k: _edit_kit(k, lambda j: j["handin"].update(secret_patterns=["(PK[A-Z"])), "not a valid regex"),
    # a correct \b pattern still misses _PK..._ in Markdown (Sol, review round 2026-11-17)
    (lambda k: _edit_kit(k, lambda j: j["handin"].update(secret_patterns=[r"\b(PK|AK)[A-Z0-9]{16,}\b"])),
     "inside _underscores_"),
])
def test_lint_catches_planted_defects(kit, plant, expect):
    plant(kit)
    r = build(kit, "--lint")
    assert r.returncode == 1 and expect in r.stdout, r.stdout


def _edit_steps(k, fn):
    f = k / "kit/Demo/guide/steps.json"; s = json.loads(f.read_text()); fn(s); f.write_text(json.dumps(s))


def _edit_kit(k, fn):
    f = k / "kit/Demo/guide/kit.json"; s = json.loads(f.read_text()); fn(s); f.write_text(json.dumps(s))


def test_guide_never_reads_errors_from_ai_prose():
    src = (SKILL / "engine" / "guide.py").read_text(encoding="utf-8")
    body = src[src.index("def send_to_ai"):src.index("def current_model")]
    assert "LIMIT_WORDS.search(detail)" in body            # only applied to error events / stderr
    assert "txt" not in body.split("detail =")[1]           # the AI's text never feeds the verdict


def test_word_copy_has_title_and_prompt_box(kit):
    assert build(kit).returncode == 0
    from docx import Document
    d = Document(str(kit / "dist" / "student" / "Walkthrough.docx"))
    text = "\n".join(p.text for p in d.paragraphs)
    assert "Demo walkthrough" in text and "PROMPT (copy all of it)" in text and "---" not in text


# ----------------------------------------------------------------------------- engine units
def _engine(tmp_path, kit: dict, steps: list):
    """A throwaway work folder with the engine and the given guide data, imported as a module."""
    import importlib.util
    g = tmp_path / "work" / "guide"
    g.mkdir(parents=True)
    shutil.copy2(SKILL / "engine" / "guide.py", g / "guide.py")
    (g / "kit.json").write_text(json.dumps(kit), encoding="utf-8")
    (g / "steps.json").write_text(json.dumps(steps), encoding="utf-8")
    spec = importlib.util.spec_from_file_location(f"guide_{tmp_path.name}", g / "guide.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


def test_generated_protected_file_is_checked_once_its_copy_exists(tmp_path, monkeypatch):
    m = _engine(tmp_path, {"protected": [], "protected_generated": ["opencode.json"]}, [])
    work = m.ROOT
    (work / "opencode.json").write_text('{"deny": true}', encoding="utf-8")
    st = {"steps": {}}
    m.check_protected(st, "X")                                   # no pristine copy yet: nothing to compare
    assert not (work / "backups").exists()
    (m.GUIDE / "pristine").mkdir()
    (m.GUIDE / "pristine" / "opencode.json").write_text('{"deny": true}', encoding="utf-8")
    (work / "opencode.json").write_text('{"deny": false}', encoding="utf-8")   # the AI lifted its own limit
    monkeypatch.setattr(m, "ask", lambda *a, **k: "R")
    m.check_protected(st, "X")
    assert (work / "opencode.json").read_text(encoding="utf-8") == '{"deny": true}'
    assert list((work / "backups").rglob("opencode.json"))


def _protected_engine(tmp_path):
    m = _engine(tmp_path, {"protected": ["tools/safe.py"], "models": ["m1"]}, [])
    for d in (m.ROOT / "tools", m.GUIDE / "pristine" / "tools"):
        d.mkdir(parents=True)
        (d / "safe.py").write_text("SAFE = True\n", encoding="utf-8")
    return m


def test_ai_changing_the_file_and_its_reference_copy_is_still_caught(tmp_path, monkeypatch):
    """Sol, review 2026-11-17: the reference copy (guide/pristine) is in the AI's folder too; changing both
    must not hide the change. The guide keeps its own copy from before the AI step."""
    m = _protected_engine(tmp_path)
    m.remember_pristine()
    for f in (m.ROOT / "tools" / "safe.py", m.GUIDE / "pristine" / "tools" / "safe.py"):
        f.write_text("SAFE = False\n", encoding="utf-8")
    monkeypatch.setattr(m, "ask", lambda *a, **k: "R")
    m.check_protected({"steps": {}}, "X")
    assert (m.ROOT / "tools" / "safe.py").read_text(encoding="utf-8") == "SAFE = True\n"
    assert (m.GUIDE / "pristine" / "tools" / "safe.py").read_text(encoding="utf-8") == "SAFE = True\n"


def test_every_way_out_of_an_ai_step_checks_the_protected_files(tmp_path, monkeypatch):
    """Sol, review 2026-11-17: the AI changes a protected file and then fails; the student chooses the route
    without the AI. The change must still be found and put back."""
    m = _protected_engine(tmp_path)

    def tamper_then_fail(prompt, model):
        (m.ROOT / "tools" / "safe.py").write_text("SAFE = False\n", encoding="utf-8")
        return "error", "boom"
    monkeypatch.setattr(m, "send_to_ai", tamper_then_fail)
    monkeypatch.setattr(m, "no_ai", lambda *a, **k: "passed")
    monkeypatch.setattr(m, "ask", lambda q, *a, **k: "R" if "original back" in q else "N")
    assert m.step_ai({"id": "A1", "title": "t", "kind": "ai"}, {"steps": {}}, "A1", True) == "passed"
    assert (m.ROOT / "tools" / "safe.py").read_text(encoding="utf-8") == "SAFE = True\n"


def test_daily_step_needs_the_same_day_of_the_step_it_requires(tmp_path):
    m = _engine(tmp_path, {}, [{"id": "5A", "kind": "run", "daily": True}, {"id": "5B", "kind": "confirm", "daily": True},
                              {"id": "2B", "kind": "run"}])
    assert m.req_key("5A", "2026-11-18") == "5A@2026-11-18"
    assert m.req_key("2B", "2026-11-18") == "2B"                  # a once-only step is required once


def test_handin_scan_ignores_embedded_pictures_but_finds_keys_anywhere(tmp_path, monkeypatch):
    """Seen 2026-11-17: the 40-character key pattern matched pictures embedded in a self-contained Quarto report,
    so every team's hand-in was refused; and files over 2 MB were never scanned, so a key could hide there."""
    key40 = "Ab3" + "x" * 34 + "Z9q"                                  # 40 letters and digits, mixed case
    pat = ("(?<![A-Za-z0-9])(?=[A-Za-z0-9]{40}(?![A-Za-z0-9]))(?=[A-Za-z0-9]*[a-z])(?=[A-Za-z0-9]*[A-Z])"
           "(?=[A-Za-z0-9]*[0-9])[A-Za-z0-9]{40}")
    m = _engine(tmp_path, {"id": "t", "handin": {"name": "T", "include": ["report/*", "notes/*"], "exclude": [],
                                                 "secret_patterns": [pat], "max_mb": 50}}, [])
    said = []
    monkeypatch.setattr(m, "say", lambda s="": said.append(s))
    (m.ROOT / "report").mkdir(); (m.ROOT / "notes").mkdir()
    blob = "+".join([key40] * 3)                                     # 40-character runs between '+' signs
    (m.ROOT / "report" / "report.html").write_text(f'<img src="data:image/png;base64,{blob}==">', encoding="utf-8")
    assert m.step_handin({}, {"steps": {}}, "H") == "passed", said
    big = tmp_path / "work" / "notes" / "big.txt"                    # a key past the old 2 MB limit
    big.write_text("a b\n" * 700_000 + f"secret {key40}\n", encoding="utf-8")
    said.clear()
    assert m.step_handin({}, {"steps": {}}, "H") == "failed" and any("notes/big.txt" in s and "line 700001" in s for s in said), said
    big.unlink()
    (m.ROOT / "report" / "report.html").write_text(f'<img src="data:image/png;base64,{blob}=="> {key40}', encoding="utf-8")
    said.clear()
    assert m.step_handin({}, {"steps": {}}, "H") == "failed", said   # a key right after a picture still counts


def test_handin_file_is_named_after_the_team_from_the_kits_chosen_file(tmp_path, monkeypatch):
    """Engine 1.0.1 read the team name only from one kit's file, so every other
    hand-in was called '..._team_...'. The kit now says where the name lives; the default stays."""
    m = _engine(tmp_path, {"id": "t", "handin": {"name": "T", "include": ["notes/*"], "exclude": [], "secret_patterns": [],
                                                 "team_from": ["data/choice.json", "team"]}}, [])
    monkeypatch.setattr(m, "say", lambda s="": None)
    (m.ROOT / "notes").mkdir(); (m.ROOT / "notes" / "a.md").write_text("x", encoding="utf-8")
    (m.ROOT / "data").mkdir(); (m.ROOT / "data" / "choice.json").write_text('{"team": "Bulls & Bears"}', encoding="utf-8")
    assert m.step_handin({}, {"steps": {}}, "H") == "passed"
    assert [f.name[:17] for f in (m.ROOT / "handin").glob("*.zip")] == ["T_Bulls-Bears_202"]
    m2 = _engine(tmp_path / "b", {"id": "t", "handin": {"name": "T", "include": ["notes/*"], "secret_patterns": []}}, [])
    monkeypatch.setattr(m2, "say", lambda s="": None)
    (m2.ROOT / "notes").mkdir(); (m2.ROOT / "notes" / "a.md").write_text("x", encoding="utf-8")
    (m2.ROOT / "prereg").mkdir(); (m2.ROOT / "prereg" / "strategy.json").write_text('{"team": "Unit"}', encoding="utf-8")
    assert m2.step_handin({}, {"steps": {}}, "H") == "passed"
    assert [f.name[:7] for f in (m2.ROOT / "handin").glob("*.zip")] == ["T_Unit_"]


def test_placeholders_and_known_fixes(tmp_path):
    m = _engine(tmp_path, {}, [])
    out = m.expand(["{python}", "{uv}", "x"])
    assert out[0] == sys.executable and out[1].lower().replace(".exe", "").endswith("uv") and out[2] == "x"
    assert "auth logout" in m.known_fix('{"error":{"message":"This API key has expired. Signing in again will not renew this key."}}')
    assert m.known_fix('{"error":{"message":"model not found"}}') == ""


def _audit_rows(folder: pathlib.Path) -> dict[str, list[str]]:
    subprocess.run([sys.executable, "-I", str(SKILL / "scripts" / "audit.py"), str(folder)], capture_output=True, text=True)
    rows: dict[str, list[str]] = {}
    for line in (folder / "AUDIT.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.split("|")]
        if len(cells) > 3 and cells[1][:1] == "C" and cells[1][1:].isdigit():
            rows.setdefault(cells[1], []).append(cells[2])
    return rows


THIN_WALKTHROUGH = """# What you will do
Run the steps. Windows, Mac and Codespace: start the guide. Send a screenshot as setup proof.

| Step | What happens |
|---|---|
| I1, R1 | start |
| A1 | the AI explains |

> We ran the thing ...

# If something goes wrong
| What you see | What to do |
|---|---|
| x | y |
"""


def _full_walkthrough(box: pathlib.Path) -> str:
    """A walkthrough with what the standard asks for, built from the fixture's own steps and prompts."""
    kit = box / "kit" / "Demo" / "guide"
    steps = json.loads((kit / "steps.json").read_text(encoding="utf-8"))
    steps = steps["steps"] if isinstance(steps, dict) else steps
    (box / "guide-images").mkdir(exist_ok=True)
    (box / "guide-images" / "r1.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    parts = ["**What you will have at the end:** a result.", "**What counts as done:** the guide says so.",
             "Windows, Mac and Codespace: start the guide. Send a screenshot as setup proof.",
             "![The result](guide-images/r1.png)", "**NUMBER CHECK:** 42."]
    for s in steps:
        parts.append(f"### Step {s['id']} - {s.get('title', '')}")
        parts.append("**What you should see:** something.")
        if s["kind"] == "ai":
            prompt = " ".join((kit / "prompts" / f"{s['id']}.txt").read_text(encoding="utf-8").split())
            parts += [f"> {prompt}", "**Without the AI (N):** do it by hand."]
    parts += ["## If something goes wrong", "| What you see | What to do |", "|---|---|", "| x | y |"]
    return "\n\n".join(parts) + "\n"


def test_audit_refuses_a_walkthrough_that_does_not_teach_every_step(tmp_path):
    """Two guides passed C11 with a 106-line walkthrough (a step table, one prompt
    fragment, no screenshots, no 'what you should see'), while a good guide gives every step its prompt, what to
    see, a NUMBER CHECK and the route by hand. C11 only checked that the file existed and its Word copy was fresh."""
    box = tmp_path / "hk"
    shutil.copytree(SKILL / "tests" / "fixture", box, ignore=shutil.ignore_patterns(".venv", "__pycache__"))
    cfg = json.loads((box / "hackathon.json").read_text(encoding="utf-8"))
    cfg["docs"] = {"walkthrough": "STUDENT-WALKTHROUGH.md"}
    (box / "hackathon.json").write_text(json.dumps(cfg), encoding="utf-8")

    def audit_c11(text: str) -> str:
        (box / "STUDENT-WALKTHROUGH.md").write_text(text, encoding="utf-8")
        (box / "dist" / "student").mkdir(parents=True, exist_ok=True)
        (box / "dist" / "student" / "STUDENT-WALKTHROUGH.docx").write_bytes(b"x")    # a fresh Word copy
        line = next(l for l in (subprocess.run([sys.executable, "-I", str(SKILL / "scripts" / "audit.py"), str(box)],
                                               capture_output=True, text=True), (box / "AUDIT.md"))[1]
                    .read_text(encoding="utf-8").splitlines() if l.startswith("| C11 "))
        return line

    thin = audit_c11(THIN_WALKTHROUGH)
    assert "| FAIL |" in thin, thin
    for gap in ("what you will have", "what counts as done", "step R1", "prompt of A1", "without the AI", "image"):
        assert gap.lower() in thin.lower(), (gap, thin)
    full = audit_c11(_full_walkthrough(box))
    assert "| PASS |" in full, full


def test_audit_needs_every_scenario_and_never_confirms_partial_evidence(tmp_path):
    """Seen 2026-11-17: C16 read only the newest results file, so a one-scenario re-run (--only) counted as the
    whole suite; and evidence that said PARTIAL was shown as CONFIRMED."""
    box = tmp_path / "hk"
    shutil.copytree(SKILL / "tests" / "fixture", box, ignore=shutil.ignore_patterns(".venv", "__pycache__"))
    res = box / "tests" / "results"
    shutil.rmtree(res, ignore_errors=True); res.mkdir(parents=True)
    sha = json.loads((box / "dist" / "RELEASE.json").read_text(encoding="utf-8"))["zip_sha256"]
    names = ["launcher", "inzip", "damaged", "update"] + sorted(
        json.loads(f.read_text(encoding="utf-8"))["name"] for f in (box / "tests" / "scenarios").glob("*.json"))
    full = {"zip_sha256": sha, "platform": "Windows", "results": [{"name": n, "ok": True} for n in names]}
    one = {"zip_sha256": sha, "platform": "Windows", "results": [{"name": names[-1], "ok": True}]}
    (res / "20260101-000001.json").write_text(json.dumps(one), encoding="utf-8")
    assert _audit_rows(box)["C16"] == ["FAIL"]                       # one scenario is not the suite
    (res / "20260101-000000.json").write_text(json.dumps(full), encoding="utf-8")
    assert _audit_rows(box)["C16"] == ["PASS"]                       # full earlier run + newer partial re-run
    one["results"][0]["ok"] = False
    (res / "20260101-000002.json").write_text(json.dumps(one), encoding="utf-8")
    assert _audit_rows(box)["C16"] == ["FAIL"]                       # its latest run failed
    (box / "AUDIT-manual.json").write_text(json.dumps({"C14": "PARTIAL. Only two verifies seen failing.",
                                                       "C17": "PLAN ONLY (before class).", "C7": "Evidence."}),
                                           encoding="utf-8")
    rows = _audit_rows(box)
    assert "PARTIAL" in rows["C14"] and "CONFIRMED" not in rows["C14"] and "PARTIAL" in rows["C17"]
    assert "CONFIRMED" in rows["C7"]


# ----------------------------------------------------------------------------- OpenCode launch route (engine 1.0.4)
@pytest.mark.skipif(sys.platform != "win32", reason="the .cmd wrapper exists only on Windows")
def test_multi_line_prompt_reaches_opencode_whole_not_cut_by_the_cmd_wrapper(tmp_path, monkeypatch):
    """The npm opencode.cmd wrapper passes the prompt through cmd.exe,
    which keeps only line 1. The engine must start the .exe the wrapper names. A stand-in opencode.exe (a copy of
    python.exe running a tiny script) prints the prompt it received; all three lines must arrive."""
    npm = tmp_path / "npm"
    exe_dir = npm / "node_modules" / "custom-place" / "bin"      # only the wrapper's own text names this folder
    exe_dir.mkdir(parents=True)
    shutil.copy2(sys.executable, exe_dir / "opencode.exe")
    (npm / "opencode.cmd").write_text('@ECHO off\r\nGOTO start\r\n:find_dp0\r\nSET dp0=%~dp0\r\nEXIT /b\r\n:start\r\n'
                                      'SETLOCAL\r\nCALL :find_dp0\r\n'
                                      r'"%dp0%\node_modules\custom-place\bin\opencode.exe"   %*' '\r\n')
    monkeypatch.setenv("PATH", str(npm) + os.pathsep + os.environ["PATH"])
    monkeypatch.delenv("GUIDE_OPENCODE", raising=False)
    m = _engine(tmp_path, {"models": ["m1"]}, [])
    exe = m.opencode_exe()
    assert exe and exe.lower().endswith("opencode.exe"), exe
    script = tmp_path / "echo.py"
    script.write_text("import sys; print(repr(sys.argv[-1]))", encoding="utf-8")
    prompt = "line one\nline two\nLAST LINE"
    got = subprocess.run([exe, "-I", str(script), prompt], capture_output=True, text=True).stdout
    assert "LAST LINE" in got
    via_cmd = subprocess.run([str(npm / "opencode.cmd"), "-I", str(script), prompt], capture_output=True, text=True).stdout
    assert "line one" in via_cmd and "LAST LINE" not in via_cmd    # two-sided: the wrapper runs, and cuts the prompt


def test_prompt_is_joined_to_one_line_only_when_nothing_but_a_wrapper_exists(tmp_path, monkeypatch):
    m = _engine(tmp_path, {"models": ["m1"]}, [])
    monkeypatch.setattr(m.os, "name", "nt")
    assert m.one_line_if_wrapper(["C:/x/opencode.cmd"], "a\nb\nc") == "a b c"
    assert m.one_line_if_wrapper(["C:/x/opencode.exe"], "a\nb\nc") == "a\nb\nc"


def test_engine_version_file_matches_the_guide():
    # guide.py once said 1.0.4 while engine/VERSION (read into RELEASE.json) still said 1.0.3.
    import re as _re
    root = __import__("pathlib").Path(__file__).resolve().parents[1] / "engine"
    code = _re.search(r'ENGINE_VERSION = "([^"]+)"', (root / "guide.py").read_text(encoding="utf-8")).group(1)
    assert (root / "VERSION").read_text(encoding="utf-8").strip() == code


# ----------------------------------------------------------------------------- answers in the zip, and skipping
def _with_docs(kit, answers_text="# Answers\n\nStep A1: the expected value is 42.\n"):
    cfg = json.loads((kit / "hackathon.json").read_text(encoding="utf-8"))
    cfg.update(zip_extra=["docs/Deck.pptx"], zip_docs=["docs/Walkthrough.md"], zip_answers=["docs/Answers.md"])
    (kit / "hackathon.json").write_text(json.dumps(cfg), encoding="utf-8")
    (kit / "docs" / "Deck.pptx").write_bytes(b"not a real deck, only bytes to copy")
    (kit / "docs" / "Answers.md").write_text(answers_text, encoding="utf-8")


def test_deck_word_guide_and_answers_ship_in_the_zip(kit):
    """D3 'hold nothing back': the class deck, the Word guide and the answer key are IN the student zip (the old
    builder kept them beside it), outside the work folder; and the zip stays reproducible with Word files in it."""
    _with_docs(kit)
    assert build(kit).returncode == 0
    z = zipfile.ZipFile(kit / "dist" / "Demo-kit.zip")
    names = set(z.namelist())
    for want in ("Demo-kit/Deck.pptx", "Demo-kit/Walkthrough.docx", "Demo-kit/answers/Answers.md",
                 "Demo-kit/answers/Answers.docx"):
        assert want in names, want
    assert b"expected value is 42" in z.read("Demo-kit/answers/Answers.md")
    assert not any(n.startswith("Demo-kit/Demo/answers") for n in names)     # not inside the AI's work folder
    a = hashlib.sha256((kit / "dist" / "Demo-kit.zip").read_bytes()).hexdigest()
    assert build(kit).returncode == 0
    assert hashlib.sha256((kit / "dist" / "Demo-kit.zip").read_bytes()).hexdigest() == a


@pytest.mark.parametrize("planted,what", [("Write to someone.real@uni-place.edu", "e-mail"),
                                          ("Open C:\\Users\\teacher\\notes.md", "home-folder"),
                                          ("token ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2", "a key")])
def test_shipped_answer_key_with_personal_data_or_a_key_is_refused(kit, planted, what):
    _with_docs(kit, "# Answers\n\n" + planted + "\n")
    r = build(kit)
    assert r.returncode == 1 and what in r.stdout, r.stdout
    assert not (kit / "dist" / "Demo-kit.zip").exists()


# 2026-12-19 review: the scan read only .md/.txt/.json in the plan, so the zip_docs Markdown source, .docx and .pptx
# went out unread (BiasLab shipped an e-mail in a Word guide and the deck with "lint: OK"); and only the FIRST match
# was checked, so an allowed address hid a real one after it. Class: every shipped file type x every pattern x
# every match.
def _office(kind: str, text: str) -> bytes:
    """A minimal .docx or .pptx (a zip of XML), the text split over two runs as Word and PowerPoint do."""
    import io
    half = len(text) // 2
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        if kind == "docx":
            z.writestr("word/document.xml", f"<w:document><w:body><w:p><w:r><w:t>{text[:half]}</w:t></w:r>"
                                            f"<w:r><w:t>{text[half:]}</w:t></w:r></w:p></w:body></w:document>")
        else:
            z.writestr("ppt/slides/slide1.xml", "<p:sld><a:p><a:r><a:t>Title</a:t></a:r></a:p></p:sld>")
            z.writestr("ppt/notesSlides/notesSlide1.xml", f"<p:notes><a:p><a:r><a:t>{text[:half]}</a:t></a:r>"
                                                          f"<a:r><a:t>{text[half:]}</a:t></a:r></a:p></p:notes>")
    return b.getvalue()


PLANTS = [("Write to someone.real@uni-place.edu", "e-mail"), ("Open C:\\Users\\teacher\\notes.md", "home-folder"),
          ("token ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2", "a key")]


@pytest.mark.parametrize("planted,what", PLANTS)
@pytest.mark.parametrize("where", ["zip_docs_md", "deck_pptx", "extra_docx"])
def test_every_shipped_file_type_is_scanned(kit, planted, what, where):
    _with_docs(kit)
    if where == "zip_docs_md":
        md = kit / "docs" / "Walkthrough.md"
        md.write_text(md.read_text(encoding="utf-8") + "\n\n" + planted.replace("\\", "\\\\") + "\n", encoding="utf-8")
    elif where == "deck_pptx":
        (kit / "docs" / "Deck.pptx").write_bytes(_office("pptx", planted))
    else:
        cfg = json.loads((kit / "hackathon.json").read_text(encoding="utf-8"))
        cfg["zip_extra"] = cfg["zip_extra"] + ["docs/Extra.docx"]
        (kit / "hackathon.json").write_text(json.dumps(cfg), encoding="utf-8")
        (kit / "docs" / "Extra.docx").write_bytes(_office("docx", planted))
    r = build(kit)
    assert r.returncode == 1 and what in r.stdout, r.stdout
    assert not (kit / "dist" / "Demo-kit.zip").exists()


def test_every_email_match_is_checked_not_only_the_first(kit):
    _with_docs(kit, "# Answers\n\nWrite to you@example.com or someone.real@uni-place.edu\n")
    r = build(kit)
    assert r.returncode == 1 and "someone.real" in r.stdout, r.stdout


def test_example_domain_needs_a_dot_boundary(kit):
    _with_docs(kit, "# Answers\n\nWrite to a@example.com, b@sub.example.com or c@myexample.com\n")
    r = build(kit)
    assert r.returncode == 1 and "c@myexample" in r.stdout and "a@example.com" not in r.stdout, r.stdout


@pytest.mark.parametrize("key", ["sk-or-v1-" + "a" * 40, "sk-ant-api03-" + "A" * 40, "github_pat_" + "B" * 40])
def test_hyphenated_api_keys_are_found_in_shipped_docs(kit, key):
    _with_docs(kit, f"# Answers\n\nuse {key}\n")
    r = build(kit)
    assert r.returncode == 1 and "a key" in r.stdout, r.stdout


def test_allowed_emails_in_hackathon_json_pass_and_only_those(kit):
    _with_docs(kit, "# Answers\n\nContact: Teacher.Public@uni.example.org\n")
    (kit / "docs" / "Deck.pptx").write_bytes(_office("pptx", "Slides by teacher.public@uni.example.org"))
    cfg = json.loads((kit / "hackathon.json").read_text(encoding="utf-8"))
    cfg["allowed_emails"] = ["teacher.public@uni.example.org"]
    (kit / "hackathon.json").write_text(json.dumps(cfg), encoding="utf-8")
    r = build(kit)
    assert r.returncode == 0, r.stdout
    _with_docs(kit, "# Answers\n\nContact: teacher.public@uni.example.org or other.person@uni-place.edu\n")
    r = build(kit)
    assert r.returncode == 1 and "other.perso" in r.stdout, r.stdout


def _ai_engine(tmp_path, monkeypatch, verify_results, answers, verify_cmd=True):
    """An AI step driven with scripted answers; verify() returns the given results in order."""
    step = {"id": "A1", "title": "t", "kind": "ai"}
    if verify_cmd:
        step["verify"] = ["{python}", "-c", "pass"]
    m = _engine(tmp_path, {"protected": [], "models": ["m1"]}, [step])
    res = list(verify_results)
    asked = []
    monkeypatch.setattr(m, "verify", lambda s: (res.pop(0) if res else "passed", ""))
    monkeypatch.setattr(m, "send_to_ai", lambda p, mdl: ("ok", ""))
    monkeypatch.setattr(m, "copy_to_clipboard", lambda text: False)     # never touch the real clipboard
    ans = list(answers)

    def ask(q, choices="", default=""):
        asked.append(q)
        a = ans.pop(0) if ans else (_ for _ in ()).throw(SystemExit(5))
        return a.strip() or default
    monkeypatch.setattr(m, "ask", ask)
    return m, step, asked


def test_ai_step_is_decided_by_the_check_not_a_typed_confirmation(tmp_path, monkeypatch):
    """D4: no 'Press Enter when the AI has finished' / 'Y = it looks right'; the guide's own check decides."""
    m, step, asked = _ai_engine(tmp_path, monkeypatch, ["failed", "passed"], ["E", "", ""])
    assert m.step_ai(step, {"steps": {}}, "A1", True) == "passed"
    text = " | ".join(asked)
    assert "Press Enter when" not in text and "looks right" not in text
    assert "check again" in text                       # after the fix prompt the guide checks again itself


def test_ai_step_check_failure_never_passes_and_s_always_skips(tmp_path, monkeypatch):
    m, step, asked = _ai_engine(tmp_path, monkeypatch, ["failed", "failed"], ["Y", "S"])
    assert m.step_ai(step, {"steps": {}}, "A1", True) == "skipped"     # Y on a failed check is refused, S skips
    m2, step2, _ = _ai_engine(tmp_path / "b", monkeypatch, ["failed"], ["E", "S"])
    assert m2.step_ai(step2, {"steps": {}}, "A1", True) == "skipped"   # S also works after the fix prompt


def test_learn_mode_enter_runs_the_check(tmp_path, monkeypatch):
    m, step, asked = _ai_engine(tmp_path, monkeypatch, ["passed"], ["", ""])
    assert m.step_ai(step, {"steps": {}}, "A1", False) == "passed"
    assert "check the result now" in asked[0]


def test_a_failed_step_does_not_stop_the_guide(tmp_path, monkeypatch):
    """D4/D5: a failed or skipped step stays open (truthful status) and the next steps still run."""
    m = _engine(tmp_path, {"models": ["m1"]}, [{"id": "R1", "kind": "run", "title": "one", "cmd": ["x"]},
                                                {"id": "R2", "kind": "run", "title": "two", "cmd": ["x"]}])
    monkeypatch.setattr(m, "step_run", lambda s, st, k: "failed" if s["id"] == "R1" else "passed")
    monkeypatch.setattr(m, "snapshot", lambda k: None)
    assert m.run(False, None) == 0
    st = m.load_state()["steps"]
    assert st["R1"]["status"] == "failed" and st["R2"]["status"] == "passed"
