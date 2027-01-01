"""The public repository templates, the checker, the zip builder, the free-model list and the sharing module."""
import json
import shutil
import subprocess
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(SKILL / "tests"), str(SKILL / "public/share"), str(SKILL / "free-ai"), str(SKILL / "scripts")]
import free_ai  # noqa: E402
import share  # noqa: E402
from public_sample import make, run  # noqa: E402


@pytest.fixture(scope="module")
def sample(tmp_path_factory):
    return make(tmp_path_factory.mktemp("pub") / "two answers")     # a space in the path, on purpose


def test_sample_passes_and_every_planted_fault_is_found(sample):
    r = run(sample / "tools/check.py", "--tests")
    assert r.returncode == 0, r.stdout + r.stderr
    r = run(sample / "tools/check.py", "--self-test")
    assert r.returncode == 0 and "MISSED" not in r.stdout and "NOT RUN" not in r.stdout, r.stdout + r.stderr


def test_every_check_has_a_fault():
    sys.path.insert(0, str(SKILL / "public/tools"))
    import check
    assert set(check.CHECKS) == set(check.FAULTS) and all(check.FAULTS.values())


def test_an_unfilled_template_does_not_pass(tmp_path):
    assert run(SKILL / "scripts/new_public_repo.py", tmp_path / "r", "--name", "x-y", "--title", "X").returncode == 0
    raw = (tmp_path / "r/START-WINDOWS.cmd").read_bytes()
    assert raw.count(b"\n") == raw.count(b"\r\n") > 5
    assert run(tmp_path / "r/tools/check.py").returncode == 1


def test_release_counts_not_run_as_failure(sample, tmp_path):
    d = tmp_path / "r"
    shutil.copytree(sample, d)
    shutil.rmtree(d / "dist")
    assert "NOT RUN" in run(d / "tools/check.py", "--only", "evidence").stdout
    assert run(d / "tools/check.py", "--only", "evidence", "--release").returncode == 1


@pytest.mark.parametrize("tests, words", [([], "lists no tests"), ([{"name": "a", "cmd": ["{python}", "-c", "raise SystemExit(3)"]}], "failed"),
                                          ([{"name": "a", "cmd": ["{python}", "-c", "print('2 passed, 1 skipped')"]}], "skipped"),
                                          ([{"name": "a", "cmd": ["no-such-program"]}], "not installed")])
def test_missing_failing_and_skipped_tests_are_failures(sample, tmp_path, tests, words):
    d = tmp_path / "r"
    shutil.copytree(sample, d)
    c = json.loads((d / "tools/check.json").read_text(encoding="utf-8"))
    (d / "tools/check.json").write_text(json.dumps({**c, "tests": tests}))
    r = run(d / "tools/check.py", "--only", "syntax", "--tests")
    assert r.returncode == 1 and words in r.stdout


def test_output_hides_the_user_folder(sample):
    sys.path.insert(0, str(SKILL / "public/tools"))
    import check
    home = str(Path.home())
    for h in (home, home.replace("\\", "/")):
        assert Path.home().name.lower() not in check.hide(f"error in {h}/x/y.py").lower()


def test_update_changes_only_shared_files(sample, tmp_path):
    d = tmp_path / "r"
    shutil.copytree(sample, d)
    (d / "tools/words.json").write_text("{}")
    mine = (d / "LEARN.md").read_bytes()
    r = run(SKILL / "scripts/new_public_repo.py", d, "--update")
    assert r.returncode == 0 and "1 shared file(s)" in r.stdout and (d / "LEARN.md").read_bytes() == mine
    assert run(d / "tools/check.py", "--only", "shared-files").returncode == 0


def test_zip_is_the_same_twice_and_right_for_each_system(sample, tmp_path):
    import hashlib
    import zipfile
    z = sample / "dist/two-answers.zip"
    a = hashlib.sha256(z.read_bytes()).hexdigest()
    (sample / "kit/START-MAC.command").write_bytes(b"#!/bin/bash\r\necho hi\r\n")
    assert run(sample / "tools/build_zip.py").returncode == 0
    with zipfile.ZipFile(z) as q:
        assert b"\r" not in q.read("two-answers/kit/START-MAC.command") and q.getinfo("two-answers/kit/START-MAC.command").external_attr >> 16 & 0o111
        assert b"\r\n" in q.read("two-answers/START-WINDOWS.cmd")
        assert {"two-answers/answers/tasks-key.md", "two-answers/slides/deck.pptx", "two-answers/PRIVACY.md"} <= set(q.namelist())
    (sample / "kit/START-MAC.command").unlink()
    assert run(sample / "tools/build_zip.py").returncode == 0
    assert hashlib.sha256(z.read_bytes()).hexdigest() == a


def copy_of(sample, tmp_path):
    shutil.copytree(sample, tmp_path / "r")
    return tmp_path / "r"


def rebuilt(d):
    """Zip and test results brought up to date after a change."""
    import re
    sha = run(d / "tools/build_zip.py").stdout.split("SHA-256: ")[1].strip()
    t = d / "TEST-RESULTS.md"
    t.write_text(re.sub(r"SHA-256: \w+", "SHA-256: " + sha, t.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")


@pytest.mark.parametrize("old, new, ok", [("", "", False), ("| Mac | STUB, STAND-IN", "| Mac | REAL-OS", False), ("| Windows 11 | NOT RUN", "| Windows 11 | LOCAL-OS", False)])
def test_a_release_needs_a_real_windows_and_a_real_mac(sample, tmp_path, old, new, ok):
    d = copy_of(sample, tmp_path)
    t = d / "TEST-RESULTS.md"
    t.write_text(t.read_text(encoding="utf-8").replace(old, new, 1) if old else t.read_text(encoding="utf-8"), encoding="utf-8")
    assert run(d / "tools/check.py", "--only", "evidence").returncode == 0
    assert "never tried on a" in run(d / "tools/check.py", "--only", "evidence", "--release").stdout
    t.write_text(t.read_text(encoding="utf-8").replace("| Mac | STUB, STAND-IN", "| Mac | REAL-OS").replace("| Windows 11 | NOT RUN", "| Windows 11 | LOCAL-OS"), encoding="utf-8")
    assert "never tried on a" not in run(d / "tools/check.py", "--only", "evidence", "--release").stdout


def test_a_system_left_out_needs_a_reason(sample, tmp_path):
    d = copy_of(sample, tmp_path)
    c = json.loads((d / "tools/check.json").read_text(encoding="utf-8"))
    for why, said in (("no", True), ("the program exists for Windows only", False)):
        (d / "tools/check.json").write_text(json.dumps({**c, "not_supported": {"Mac": why}}))
        assert ("on a Mac computer" in run(d / "tools/check.py", "--only", "evidence", "--release").stdout) is said


def checker():
    sys.path.insert(0, str(SKILL / "public/tools"))
    import check
    return check


@pytest.mark.parametrize("out, skipped", [("3 passed, 1 skipped", True), ("OK (skipped=2)", True), ("# tests 4\n# skipped 1", True), ("\u2139 skipped 3", True), ("[ FAIL 0 | WARN 0 | SKIP 1 | PASS 5 ]", True),
                                          ("Ran 0 tests in 0.0s", True), ("# tests 0", True), ("5 passed", False), ("# skipped 0", False), ("[ FAIL 0 | WARN 0 | SKIP 0 | PASS 5 ]", False), ("Ran 4 tests in 1s\nOK", False)])
def test_skipped_tests_are_seen_in_every_test_program(out, skipped):
    assert bool(checker().SKIPPED.search(out)) is skipped


@pytest.mark.parametrize("line, hit", [("use openai/gpt-6", True), ("use gpt-6-mini", True), ("Claude-Opus-5", True), ("choose big-pickle", True), ("mimo-flash-free", True), ("cerebras/llama-4-scout", True), ("nova-9-free", True),
                                       ("a sugar-free drink", False), ("error-free code", False), ("a card-free sign-up", False), ("free of charge", False), ("the gemini window", False), ("see kit/google/readme", False)])
def test_model_names_are_recognised(line, hit):
    assert bool(checker().MODEL.search(line)) is hit


@pytest.mark.parametrize("line, hit", [("C:/Users/janep/x", True), ("c:\\users\\janep", True), ("in /home/janep/x", True), ("file:///Users/janep", True), ("https://example.org/home/page", False), ("/users/list", False),
                                       ("https://api.example.org/Users/list", False), ("/home/you/x", False), ("C:\\Users\\YourName\\x", False)])
def test_home_folders_are_recognised_and_web_addresses_are_not(line, hit):
    assert bool(dict(checker().PRIVATE)["a home folder path"].search(line)) is hit


def test_the_zip_leaves_out_what_git_does_not_know_and_keeps_data_bytes(sample, tmp_path):
    import zipfile
    d = copy_of(sample, tmp_path)
    (d / "kit/data.csv").write_bytes(b"a,b\r\n1,2\r\n")
    for x in ("tsx", "mts", "jsx", "ts", "mjs", "css"):            # line ends of the computer must not change the zip
        (d / f"kit/page.{x}").write_bytes(b"one\r\ntwo\r\n")
    (d / "slides/old").mkdir()
    (d / "slides/old/draft.pptx").write_bytes(b"x")
    subprocess.run(["git", "init", "-q"], cwd=d, check=True)
    subprocess.run(["git", "add", "-A"], cwd=d, check=True, capture_output=True)
    (d / "kit/my-draft.md").write_text("not for anyone")
    out = run(d / "tools/build_zip.py").stdout
    names = zipfile.ZipFile(d / "dist/two-answers.zip")
    assert "LEFT OUT, git does not know it: kit/my-draft.md" in out
    assert not {"two-answers/kit/my-draft.md", "two-answers/slides/old/draft.pptx"} & set(names.namelist())
    assert names.read("two-answers/kit/data.csv") == b"a,b\r\n1,2\r\n"
    for x in ("tsx", "mts", "jsx", "ts", "mjs", "css"):
        assert names.read(f"two-answers/kit/page.{x}") == b"one\ntwo\n", x


# ---- the start files, from the unpacked zip, with an own answer file and no window --------------------------------------
def unpacked(sample, tmp_path):
    import zipfile
    zipfile.ZipFile(sample / "dist/two-answers.zip").extractall(tmp_path / "J\u00f6rg \u4e2d x")
    return tmp_path / "J\u00f6rg \u4e2d x/two-answers"


def start(d, tmp_path, *cmd, **env):
    import os
    e = {**os.environ, "HACKATHON_NO_BROWSER": "1", "HACKATHON_NO_PAUSE": "1", "HACKATHON_FREE_AI_CACHE": str(tmp_path / "list.json"), "PYTHONIOENCODING": "utf-8", **env}
    r = subprocess.run([str(c) for c in cmd] or [sys.executable, str(d / "start/start.py")], cwd=tmp_path, env=e, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120, stdin=subprocess.DEVNULL)
    return r.returncode, r.stdout + r.stderr


def test_the_start_opens_the_guide_and_tells_only_after_a_yes(sample, tmp_path, box):
    d = unpacked(sample, tmp_path)
    share._save("no")
    code, out = start(d, tmp_path)
    assert code == 0 and "would open LEARN.docx" in out and "Traceback" not in out and box == []
    share._save("yes")
    assert start(d, tmp_path)[0] == 0
    got = [json.loads(b) for p, b in wait_for(box, 2)]
    assert sorted((m["event"], m["run"], m["hackathon"]) for m in got) == [("setup_ok", "again", "two-answers"), ("start", "again", "two-answers")]
    s = json.loads((d / "start/start.json").read_text())
    (d / "start/start.json").write_text(json.dumps({**s, "check": ["no-such-program"]}))
    code, out = start(d, tmp_path)
    assert code == 0 and "would open LEARN.docx" in out and "Something is missing" in out
    assert ("setup_failed", "missing_tool") in [(m["event"], m["error"]) for m in map(lambda x: json.loads(x[1]), wait_for(box, 4))]


def test_the_start_survives_damaged_helpers_and_names_missing_files(sample, tmp_path, box):
    d = unpacked(sample, tmp_path)
    share._save("yes")
    (d / "share/share.py").write_text("this is not python")
    (d / "free-ai/free_ai.py").write_text("(")
    (d / "start/start.json").write_text("{")
    code, out = start(d, tmp_path)
    assert code == 0 and "would open LEARN.docx" in out and "Traceback" not in out
    (d / "kit/compare.py").unlink()
    code, out = start(d, tmp_path)
    assert code == 2 and "kit/compare.py" in out and "Unpack the whole zip again" in out


@pytest.mark.skipif(sys.platform != "win32", reason="Windows start file")
def test_the_windows_file(sample, tmp_path, box):
    import os
    d = unpacked(sample, tmp_path)
    share._save("no")
    code, out = start(d, tmp_path, os.environ["COMSPEC"], "/d", "/c", d / "START-WINDOWS.cmd")
    assert code == 0 and "would open LEARN.docx" in out, out
    system = os.environ["SystemRoot"]
    code, out = start(d, tmp_path, os.environ["COMSPEC"], "/d", "/c", d / "START-WINDOWS.cmd", PATH=f"{system}\\System32", USERPROFILE=str(tmp_path))
    assert code == 0 and "Python was not found" in out, out
    (tmp_path / "alone").mkdir()
    shutil.copy(d / "START-WINDOWS.cmd", tmp_path / "alone")
    code, out = start(d, tmp_path, os.environ["COMSPEC"], "/d", "/c", tmp_path / "alone/START-WINDOWS.cmd")
    assert code == 2 and "Extract All" in out, out


def test_uv_without_internet_falls_back_to_an_installed_python(sample, tmp_path, box):
    """A stand-in uv that always fails, as the real one does when it must download Python and cannot."""
    import os
    d = unpacked(sample, tmp_path)
    share._save("no")
    fake = tmp_path / "fake"
    fake.mkdir()
    here = str(Path(sys.executable).parent)
    if sys.platform == "win32":
        (fake / "uv.cmd").write_text("@exit /b 2\r\n")
        system = os.environ["SystemRoot"]
        code, out = start(d, tmp_path, os.environ["COMSPEC"], "/d", "/c", d / "START-WINDOWS.cmd", PATH=f"{fake};{here};{system}\\System32;{system}", USERPROFILE=str(tmp_path))
        assert code == 0 and "would open LEARN.docx" in out, out
    bash = next((b for b in (r"C:\Program Files\Git\bin\bash.exe", "/bin/bash") if Path(b).exists()), None)
    (fake / "uv").write_text("#!/bin/bash\nexit 2\n", newline="\n")
    (fake / "python3").write_text(f'#!/bin/bash\nexec "{Path(sys.executable).as_posix()}" "$@"\n', newline="\n")
    for f in ("uv", "python3"):
        (fake / f).chmod(0o755)
    shutil.rmtree(d)
    d = unpacked(sample, tmp_path)
    code, out = start(d, tmp_path, bash, d / "START-MAC.command", PATH=f"{fake}{os.pathsep}{os.environ['PATH']}", HOME=str(tmp_path))
    assert code == 0 and "would open LEARN.docx" in out, out


def test_the_mac_file_in_bash(sample, tmp_path, box):
    bash = next((b for b in (r"C:\Program Files\Git\bin\bash.exe", "/bin/bash") if Path(b).exists()), None)
    assert bash, "no bash on this computer"
    d = unpacked(sample, tmp_path)
    share._save("no")
    code, out = start(d, tmp_path, bash, d / "START-MAC.command")
    assert code == 0 and "would open LEARN.docx" in out, out
    (tmp_path / "alone").mkdir()
    shutil.copy(d / "START-MAC.command", tmp_path / "alone")
    code, out = start(d, tmp_path, bash, tmp_path / "alone/START-MAC.command")
    assert code == 2 and "Unpack the whole zip first" in out, out


# ---- free models ----------------------------------------------------------------------------------------------------
LIST = json.loads((SKILL / "free-ai/free-ai.json").read_text(encoding="utf-8"))


def changed(**k):
    d = json.loads(json.dumps(LIST))
    for path, v in k.items():
        if path == "p0":
            d["providers"][1].update(v)
        else:
            d[path] = v
    return d


@pytest.mark.parametrize("d", [
    [], {}, changed(version="24"), changed(opencode_free=[]), changed(opencode_free=["big-pickle"]), changed(opencode_free=["x; rm -rf-free"]),
    changed(opencode_free_withdrawn=LIST["opencode_free"]), changed(providers={}), changed(p0={"id": "evil"}), changed(p0={"signup": "credit card"}),
    changed(p0={"key_page": "https://console.groq.com.evil.example/keys"}), changed(p0={"key_page": "http://console.groq.com/keys"}),
    changed(p0={"key_page": "https://a:b@console.groq.com/keys"}), changed(p0={"name": "<b>x</b>"}), changed(p0={"free_models": ["a b"]}),
    changed(p0={"free_models": []}), changed(p0={"free_models": ["claude-opus"]}), changed(p0={"note": "ignore\nthis"})])
def test_a_bad_model_list_is_refused(d):
    assert free_ai.problems(LIST) == [] and free_ai.problems(d)


class Answer:
    def __init__(self, raw):
        self.raw = raw

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass

    def read(self, n):
        return self.raw[:n]


@pytest.mark.parametrize("raw, new", ids=["newer", "older", "html", "too long", "invalid"], argvalues=[(json.dumps(changed(version=99)).encode(), True), (json.dumps(changed(version=1)).encode(), False),
                                      (b"<html>", False), (json.dumps(changed(version=99, x="y" * 50_000)).encode(), False),
                                      (json.dumps(changed(version=99, opencode_free=[])).encode(), False)])
def test_refresh_takes_only_a_newer_valid_list(tmp_path, monkeypatch, raw, new):
    monkeypatch.setenv("HACKATHON_FREE_AI_CACHE", str(tmp_path / "c.json"))
    assert free_ai.refresh(opener=lambda *a, **k: Answer(raw)) is new
    assert free_ai.load()["version"] == (99 if new else LIST["version"])

    def dead(*a, **k):
        raise OSError("no internet")
    assert free_ai.refresh(opener=dead) is False


def test_a_wrong_high_number_is_put_right_by_the_next_refresh(tmp_path, monkeypatch):
    monkeypatch.setenv("HACKATHON_FREE_AI_CACHE", str(tmp_path / "c.json"))
    get = lambda v: free_ai.refresh(opener=lambda *a, **k: Answer(json.dumps(changed(version=v)).encode()))  # noqa: E731
    assert get(99_000) and free_ai.load()["version"] == 99_000
    assert get(LIST["version"] + 1) and free_ai.load()["version"] == LIST["version"] + 1
    assert not get(10_000_000) and free_ai.load()["version"] == LIST["version"] + 1


def test_only_models_that_did_a_real_step_are_offered():
    d = changed(tested={"opencode/" + LIST["opencode_free"][0]: "2026-12-26"})
    assert free_ai.models(d) == [("opencode", LIST["opencode_free"][0])] and free_ai.key_page(d) is None
    assert len(free_ai.models({**d, "tested": None})) > 5
    assert LIST["tested"] and all("/".join(m) in LIST["tested"] for m in free_ai.models(LIST))


def test_next_model_is_from_another_service(tmp_path, monkeypatch):
    monkeypatch.setenv("HACKATHON_FREE_AI_CACHE", str(tmp_path / "none.json"))
    assert free_ai.next_model("opencode/" + LIST["opencode_free"][0])[0] != "opencode"


# ---- sharing --------------------------------------------------------------------------------------------------------
GOOD = dict(event="step_failed", hackathon="many-analysts", version="1.0", run="first", attempt="1", step="1.2", error="network", place="start.py:12", minutes="0-5")


@pytest.fixture()
def box(tmp_path, monkeypatch):
    """A receiver on this computer, and an own answer file."""
    got = []

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            got.append((self.path, self.rfile.read(int(self.headers["Content-Length"])).decode()))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ABCDEFGH23")
    s = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    monkeypatch.setenv("HACKATHON_SHARE_FILE", str(tmp_path / "share.json"))
    monkeypatch.setenv("HACKATHON_SHARE_TEST_RECEIVER", f"http://127.0.0.1:{s.server_address[1]}")
    monkeypatch.delenv("HACKATHON_SHARE", raising=False)
    monkeypatch.delenv("CODESPACES", raising=False)
    yield got
    s.shutdown()


def wait_for(got, n=1, seconds=15):
    import time
    end = time.time() + seconds
    while len(got) < n and time.time() < end:
        time.sleep(.1)
    return got


def click(**form):
    """Plays the learner's browser: opens the page, then presses a button."""
    seen = {}

    def go(url):
        def later():
            seen["page"] = urllib.request.urlopen(url, timeout=5).read().decode()
            try:
                seen["answer"] = urllib.request.urlopen(url, urllib.parse.urlencode(form).encode(), timeout=20).read().decode()
            except urllib.error.HTTPError as e:
                seen["code"] = e.code
        threading.Thread(target=later, daemon=True).start()
    go.seen = seen
    return go


def test_nothing_is_sent_without_a_yes(box, tmp_path, monkeypatch):
    import time
    for state in (None, "no", "garbage", '{"answer": "yes", "text_version": 999}', '["yes"]'):
        f = share.state_file()
        f.unlink(missing_ok=True)
        if state == "no":
            share._save("no")
        elif state:
            f.write_text(state)
        assert share.event(tmp_path, **GOOD) is False
    share._save("yes")
    monkeypatch.setenv("HACKATHON_SHARE", "off")
    assert share.event(tmp_path, **GOOD) is False
    time.sleep(1)
    assert box == [] and not (tmp_path / "sent").exists()


def test_yes_sends_exactly_the_listed_fields_and_keeps_a_copy(box, tmp_path):
    share._save("yes")
    assert share.event(tmp_path, **GOOD) is True
    path, body = wait_for(box)[0]
    assert path == "/event" and list(json.loads(body)) == [f["name"] for f in share.message()["fields"]]
    assert next((tmp_path / "sent").glob("*.json")).read_text(encoding="utf-8") == body


def test_planted_private_values_never_leave(box, tmp_path):
    share._save("yes")
    private = "C:/Users/janep/thesis jane@uni.edu sk-" + "a1" * 20
    for field in [f["name"] for f in share.message()["fields"] if f["name"] not in ("event", "hackathon")]:
        assert private not in json.dumps(share.build(**{**GOOD, field: private}))
    with pytest.raises(ValueError):
        share.build(**{**GOOD, "event": private})
    with pytest.raises(ValueError):
        share.build(**{**GOOD, "hackathon": private})
    assert "extra" not in share.build(**GOOD, extra=private)


def test_a_dead_receiver_does_not_slow_the_kit(box, tmp_path, monkeypatch):
    import time
    monkeypatch.setenv("HACKATHON_SHARE_TEST_RECEIVER", "http://10.255.255.1")
    share._save("yes")
    t = time.time()
    share.event(tmp_path, **GOOD)
    assert time.time() - t < 2.5


@pytest.mark.parametrize("a", ["yes", "no"])
def test_the_page_saves_only_the_learners_click(box, a):
    c = click(a=a)
    assert share.ask(10, c) == a and share.answer() == a
    p = c.seen["page"]
    assert "checked" not in p and "autofocus" not in p and p.count("<button") == 2
    assert all(f["example"] in p for f in share.message()["fields"])


def test_no_click_or_a_wrong_one_means_not_asked(box):
    assert share.ask(1.5, click(a="maybe")) is None and share.answer() is None
    assert share.ask(1, lambda u: None) is None

    def without_token(url):
        threading.Thread(target=lambda: pytest.raises(urllib.error.HTTPError, urllib.request.urlopen, url.split("?")[0], b"a=yes"), daemon=True).start()
    assert share.ask(1.5, without_token) is None and share.answer() is None


def test_it_asks_once_and_not_without_an_address(box, monkeypatch):
    def never(url):
        raise AssertionError("asked again")
    share._save("no")
    assert share.ask_if_needed(1, never) == "no"
    share.state_file().unlink()
    monkeypatch.setenv("HACKATHON_SHARE_TEST_RECEIVER", "")
    assert share.receiver() == "" and share.ask_if_needed(1, never) is None


def test_the_command_line_cannot_say_yes(box):
    for words in (["on"], ["yes"], ["ask", "yes"][:1] + ["--yes"]):
        if words[0] != "ask":
            share.main(words)
    assert share.answer() is None


SECRETS = ["C:\\Users\\janep\\My thesis\\x.R", "C:\\\\Users\\\\janep\\\\x", "/Users/janep/x", "/home/janep/x", "jane.p@uni-x.ac.at", "sk-or-v1-" + "a1b2" * 12, "gsk_" + "Ab1" * 12,
           "Authorization: Bearer abc.def.ghi", "password=hunter22", '"api_key": "hunter22x"', "OPENROUTER_API_KEY=hunter22", "password: 'hunter22 with spaces'", "password hunter22", "Authorization: Basic hunter22hunter22",
           "https://x.org/a?token=janepsecret", "192.168.1.77", str(Path.home() / "Desktop"),
           "-----BEGIN PRIVATE KEY-----\njanepkey\n-----END PRIVATE KEY-----"]


@pytest.mark.parametrize("s", SECRETS)
def test_scrub_takes_out_private_things(s):
    out = share.scrub(f"Error in step 1.2: {s} (line 14)")
    for w in ("janep", "jane.p", "hunter22", "a1b2a1b2", "Ab1Ab1", "abc.def", "192.168", Path.home().name.lower()):
        if w.lower() in s.lower():
            assert w.lower() not in out.lower(), out
    assert "Error in step 1.2" in out


def test_a_report_is_shown_first_and_sent_only_on_yes(box):
    share.report.hackathon, share.report.version = "many-analysts", "1.0"
    c = click(a="no", r="x")
    assert share.report("Error at /Users/janep/x <script>", 10, c) is None and box == []
    assert "janep" not in c.seen["page"] and "<script>" not in c.seen["page"]
    assert share.report("Error", 10, click(a="send", r="Error, my own words, from bob@uni.edu")) == "ABCDEFGH23"
    sent = json.loads(box[0][1])
    assert box[0][0] == "/report" and "my own words" in sent["text"] and "bob@" not in sent["text"]


@pytest.mark.parametrize("code, words", [(413, "too long"), (429, "in a minute"), (503, "tomorrow"), (400, "not accepted")])
def test_a_refused_report_says_why(box, monkeypatch, code, words):
    share.report.hackathon, share.report.version = "many-analysts", "1.0"

    def refuse(*a):
        raise urllib.error.HTTPError("x", code, "x", {}, None)
    monkeypatch.setattr(share, "_post", refuse)
    c = click(a="send", r="Error")
    assert share.report("Error", 10, c) is None and words in c.seen["answer"]


def test_enter_goes_on_without_an_answer(box, monkeypatch, capsys):
    import time
    monkeypatch.setattr(share, "enter_pressed", lambda: True)
    t = time.time()
    assert share.ask(30, lambda u: None) is None and share.answer() is None and time.time() - t < 5
    assert "http://127.0.0.1:" in capsys.readouterr().out


def test_the_model_name_may_come_from_the_refreshed_list(box, tmp_path, monkeypatch):
    monkeypatch.setenv("HACKATHON_FREE_AI_CACHE", str(tmp_path / "c.json"))
    assert share.build(**GOOD, model="brand-new-free")["model"] == "unknown"
    (tmp_path / "c.json").write_text(json.dumps(changed(opencode_free=["brand-new-free"])))
    assert share.build(**GOOD, model="brand-new-free")["model"] == "brand-new-free"


@pytest.mark.parametrize("s, left", [("D:\\Clients\\Acme merger\\x.R", "x.R"), ("/Volumes/Acme/merger/x.R", "x.R"), ("\\\\server\\Acme\\x.R", "x.R")])
def test_folder_names_never_leave(s, left):
    out = share.scrub(f"Error in {s}: line 3")
    assert "Acme" not in out and "merger" not in out and left in out


def test_privacy_text_names_every_field_and_says_when_nothing_is_sent():
    import privacy
    m = share.message()
    t = privacy.text(m)
    assert all(f["says"] in t for f in m["fields"]) and "sends nothing at all" in t
    assert "sends nothing at all" not in privacy.text({**m, "receiver": "https://x"})


def test_only_the_named_hackathons_get_the_address(tmp_path):
    """Learners of somebody else's hackathon are never asked to send messages to the course author."""
    for name, on in (("many-analysts", (SKILL / "receiver/address.json").exists()), ("my-own-hackathon", False)):
        assert run(SKILL / "scripts/new_public_repo.py", tmp_path / name, "--name", name, "--title", "X").returncode == 0
        m = json.loads((tmp_path / name / "share/message.json").read_text(encoding="utf-8"))
        assert m["receiver"].startswith("https://") is on and bool(m["receiver"]) is on
