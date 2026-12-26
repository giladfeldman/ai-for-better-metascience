"""The built demo kit with sharing and the course's model list, against a receiver on this computer."""
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(SKILL / "tests"), str(SKILL / "public/share"), str(SKILL / "free-ai")]
import free_ai  # noqa: E402
import share  # noqa: E402
from test_public import box, wait_for  # noqa: E402,F401

STUB = SKILL / "scripts" / "stub_opencode.py"


@pytest.fixture(scope="module")
def kit(tmp_path_factory):
    d = tmp_path_factory.mktemp("k")
    shutil.copytree(SKILL / "tests/fixture", d / "h", ignore=shutil.ignore_patterns("dist", "results"))
    c = json.loads((d / "h/hackathon.json").read_text(encoding="utf-8"))
    (d / "h/hackathon.json").write_text(json.dumps({**c, "version": "1.0.1"}))
    g = d / "h/kit/Demo/guide/kit.json"
    k = json.loads(g.read_text(encoding="utf-8"))
    k.pop("models")
    g.write_text(json.dumps({**k, "finish_line": "R1"}))
    r = subprocess.run([sys.executable, "-I", str(SKILL / "scripts/build_release.py"), str(d / "h")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    zipfile.ZipFile(d / "h/dist/Demo-kit.zip").extractall(d)
    return d / "Demo-kit"


def go(kit, tmp_path, answers, *args, **env):
    (tmp_path / "answers.txt").write_text("\n".join(answers) + "\n")
    stub = next(SKILL.rglob("stub*opencode*.py"), STUB)
    e = {**os.environ, "GUIDE_WORK_DIR": str(tmp_path / "work"), "GUIDE_NO_CLIPBOARD": "1", "NO_COLOR": "1", "HACKATHON_NO_BROWSER": "1",
         "GUIDE_ANSWERS": str(tmp_path / "answers.txt"), "GUIDE_OPENCODE": f"{sys.executable}|{stub}", "PYTHONIOENCODING": "utf-8",
         "XDG_DATA_HOME": str(tmp_path / "data"), "HACKATHON_FREE_AI_CACHE": str(tmp_path / "list.json"), **env}
    e.pop("CI", None)
    r = subprocess.run([sys.executable, str(kit / "lib/start.py"), *args], capture_output=True, text=True, encoding="utf-8", errors="replace", env=e, timeout=120)
    return r.stdout + r.stderr


def test_the_kit_carries_the_list_the_sharing_code_and_the_privacy_text(kit):
    for f in ("free_ai.py", "free-ai.json", "share.py", "message.json"):
        assert (kit / "Demo/guide" / f).is_file()
    assert "sends nothing at all" in (kit / "PRIVACY.md").read_text(encoding="utf-8")


def test_after_a_yes_the_guide_reports_what_happened_and_nothing_else(kit, tmp_path, box):   # noqa: F811
    share._save("yes")
    out = go(kit, tmp_path, ["", "M", "N", "S"], "--autopilot", STUB_MODE="limit")
    got = [json.loads(b) for p, b in wait_for(box, 6)]   # two failed models, so six messages
    kinds = sorted(m["event"] for m in got)
    assert {"start", "setup_ok", "finish_line", "step_failed", "step_skipped"} <= set(kinds), (kinds, out[-3000:])
    failed = next(m for m in got if m["event"] == "step_failed")
    assert (failed["step"], failed["error"], failed["hackathon"], failed["version"]) == ("A1", "ai_limit", "demo", "1.0.1")
    assert failed["model"] in {m for s, m in free_ai.models()}
    names = {f["name"] for f in share.message()["fields"]}
    assert all(set(m) == names for m in got)
    for private in (str(tmp_path), Path.home().name, "one-line explanation", "made.txt"):
        assert private.lower() not in json.dumps(got).lower()


def test_without_an_answer_the_guide_sends_nothing(kit, tmp_path, box):   # noqa: F811
    import time
    out = go(kit, tmp_path, ["", "S"])
    assert "Still to do" in out
    time.sleep(2)
    assert box == []


def test_a_receiver_that_does_not_exist_changes_nothing(kit, tmp_path, box):   # noqa: F811
    share._save("yes")
    out = go(kit, tmp_path, ["", "S"], HACKATHON_SHARE_TEST_RECEIVER="http://127.0.0.1:9")
    assert "Still to do" in out and "Traceback" not in out


def test_models_come_from_the_list_and_the_next_one_is_from_a_service_with_a_key(kit, tmp_path, box):   # noqa: F811
    (tmp_path / "data/opencode").mkdir(parents=True)
    (tmp_path / "data/opencode/auth.json").write_text(json.dumps({"google": {"key": "x"}, "anthropic": {"key": "y"}}))
    first = "/".join(free_ai.models()[0])
    out = go(kit, tmp_path, ["", "M", "N", "S"], "--autopilot", STUB_MODE="limit")
    assert f"Sending the prompt to {first}" in out and "next model (google/" in out and "anthropic" not in out
    n = sum(s == "opencode" for s, _ in free_ai.models())
    shutil.rmtree(tmp_path / "work")
    shutil.rmtree(tmp_path / "data")
    out = go(kit, tmp_path, ["", *["M"] * (n - 1), "N", "S"], "--autopilot", STUB_MODE="limit")
    assert "Every free model on this computer has been tried" in out and "never enter a bank card" in out


def test_a_damaged_helper_does_not_stop_the_kit(kit, tmp_path, box):   # noqa: F811
    import importlib.util
    spec = importlib.util.spec_from_file_location("start_x", SKILL / "engine/start.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide/share.py").write_text("this is not python")
    assert m.helper(tmp_path, "share") is None and m.helper(tmp_path, "free_ai") is None


@pytest.mark.parametrize("out, kind, place", [
    ('  File "C:\\Users\\janep\\work\\tools\\make.py", line 14, in x\nFileNotFoundError: x', "file_missing", "make.py:14"),
    ("urllib.error.URLError: getaddrinfo failed", "network", ""), ("could not start uv: x", "missing_tool", ""),
    ("OSError: [Errno 28] No space left on device", "disk_full", ""), ("ValueError at other_file.py:3", "script_error", ""), ("ValueError at my_secret_study.py:3", "script_error", "")])
def test_error_kind_and_place_come_from_fixed_lists(kit, tmp_path, out, kind, place):
    import importlib.util
    spec = importlib.util.spec_from_file_location("guide_kit", kit / "Demo/guide/guide.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    (tmp_path / "installed.json").write_text(json.dumps({"files": {"tools/make.py": "x"}}))
    m.GUIDE = tmp_path
    assert m.error_kind(1, out) == kind and m.place_of(out) == place


def test_a_file_of_the_learner_is_never_named(kit, tmp_path):
    import importlib.util
    d = tmp_path / "work"
    shutil.copytree(kit / "Demo", d)
    (d / "guide/installed.json").write_text(json.dumps({"files": {"tools/make.py": "x"}}))
    (d / "tools").mkdir(exist_ok=True)
    (d / "tools/janes_salary_study.py").write_text("")
    spec = importlib.util.spec_from_file_location("guide_own", d / "guide/guide.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert m.place_of("KeyError at make.py:4") == "make.py:4" and m.place_of("KeyError at janes_salary_study.py:4") == ""
