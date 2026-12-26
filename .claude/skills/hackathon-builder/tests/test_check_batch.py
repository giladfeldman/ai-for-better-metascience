"""Batch files must not stop on a bracket and must ship with CRLF (seen 2026-11-17, Studio start file)."""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import check_batch  # noqa: E402

COURSE = HERE.parents[3]


def test_the_broken_studio_start_file_is_caught():
    found = check_batch.problems(HERE / "fixtures" / "broken-brackets.cmd")
    assert any("line 25" in m for m in found) and any("LF" in m for m in found), found


def test_every_shipped_batch_file_in_the_course_is_clean():
    bad = []
    for f in list(COURSE.rglob("*.cmd")) + list(COURSE.rglob("*.bat")):
        if {".venv", "node_modules", "archive", "fixtures", "tmp"} & set(f.parts):
            continue
        if f.parent.name == "launchers":      # engine source; the release builder writes CRLF copies
            bad += [f"{f}: {m}" for m in check_batch.problems(f) if "LF" not in m]
        else:
            bad += [f"{f}: {m}" for m in check_batch.problems(f)]
    assert not bad, bad
