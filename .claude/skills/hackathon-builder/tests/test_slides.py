"""The slide builder and checker. Every check is watched failing on one planted fault."""
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

SLIDES = Path(__file__).resolve().parents[1] / "slides"
EXAMPLE = SLIDES / "example" / "deck.yaml"
sys.path.insert(0, str(SLIDES))
pytest.importorskip("pptx")
import build_deck  # noqa: E402
import check_deck  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.util import Inches, Pt  # noqa: E402

NOTES = "Say what this slide is for, what to ask the room, and what someone working alone should write down now."


def deck(*slides):
    return {"title": "Test deck", "slides": [dict({"notes": NOTES}, **s) for s in slides]}


def make(tmp_path, d):
    src = tmp_path / "deck.yaml"
    src.write_text(yaml.safe_dump(d, allow_unicode=True), encoding="utf-8")
    return build_deck.build(src)


LAST = {"kind": "reflect", "title": "What will you do next time?", "body": [{"text": "Write it down."}],
        "foot": "Free to use, change and share (AGPL-3.0)  ·  scirenity.com"}


def every_block():
    s = "2 min"
    return deck(
        {"kind": "goals", "title": "By the end you can do three things", "body": [
            {"table": [["You can", "You show it by"], ["spot a planted error", "a list with a fix for each"], ["place your estimate", "one mark on the chart"]]}]},
        {"kind": "question", "title": "Does the order of choices matter?", "body": [{"text": "Think of **one** choice you made today."}]},
        {"kind": "demo", "time": s, "title": "Ask the AI to find the first error", "body": [
            {"paste": "Read draft.md and analysis.R. List one place where they disagree. Show both lines."}, {"text": "It shows both lines before it says which is wrong."}]},
        {"kind": "check", "time": s, "title": "Which claim does the interval support?", "left": [
            {"chart": {"type": "bar", "x_title": "Method", "y_title": "Errors found", "alt": "Bar chart of errors found: 3 by hand, 5 with the AI.", "categories": ["By hand", "With AI"], "series": [{"name": "Errors", "values": [3, 5]}]}}],
         "right": [{"chart": {"type": "line", "percent": True, "alt": "Line chart of agreement over three rounds for two groups.", "categories": ["1", "2", "3"],
                              "series": [{"name": "Alone", "values": [40, 45, 50]}, {"name": "Pairs", "values": [42, 60, 75]}]}}]},
        {"kind": "further", "title": "Try it on your own data", "body": [{"pairs": [["Copy", "the plan file"], ["Change", "one choice at a time"]]}]},
        LAST)


def test_example_deck_passes(tmp_path):
    out = build_deck.build(EXAMPLE, tmp_path / "x.pptx")
    bad, n, texts = check_deck.check(str(out))
    assert bad == [] and n == 6 and texts > 40


def test_every_kind_and_block_passes(tmp_path):
    out = make(tmp_path, every_block())
    assert check_deck.check(str(out))[0] == []
    used = {k for f in (every_block(), yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))) for s in f["slides"]
            for key in ("left", "right", "body") for b in s.get(key) or [] for k in b if k != "at"}
    kinds = {s["kind"] for f in (every_block(), yaml.safe_load(EXAMPLE.read_text(encoding="utf-8"))) for s in f["slides"]}
    assert used == set(build_deck.BLOCKS) and kinds == set(build_deck.KINDS) | {"opening"}, "a block or kind has no test"


def test_axes_can_have_titles(tmp_path):
    make(tmp_path, every_block())
    f = next(tmp_path.rglob("*.pptx"))
    ch = next(x.chart for sl in Presentation(f).slides for x in sl.shapes if x.has_chart and x.chart.value_axis.has_title)
    assert (ch.category_axis.axis_title.text_frame.text, ch.value_axis.axis_title.text_frame.text) == ("Method", "Errors found")


ONE = {"kind": "idea", "title": "One idea", "body": [{"text": "Short."}]}
BUILD_FAULTS = {
    "long title": ({"title": "This title is far too long to stand on one line of a slide at this size"}, "title needs more"),
    "text too tall": ({"body": [{"text": "word " * 400}]}, "past the bottom"),
    "word too wide": ({"body": [{"text": "x" * 120}]}, "wider than its box"),
    "no notes": ({"notes": ""}, "notes are missing"),
    "unknown kind": ({"kind": "banana"}, "not one of"),
    "unknown block": ({"body": [{"banana": 1}]}, "unknown block"),
    "chart without words": ({"body": [{"chart": {"type": "bar", "categories": ["a"], "series": [{"name": "n", "values": [1]}]}}]}, "'alt'"),
    "picture without source": ({"body": [{"picture": {"file": "a.png", "alt": "a b c d", "licence": "CC0"}}]}, "'source' is missing"),
    "picture not there": ({"body": [{"picture": {"file": "a.png", "alt": "a b c d", "licence": "CC0", "source": "x"}}]}, "not found"),
    "finish line that wraps": ({"finish": "word " * 30, "body": [{"text": "a"}]}, "the finish line needs"),
    "finish bar and long body": ({"finish": "Done", "body": [{"text": "word " * 170}]}, "past the bottom"),
    "missing title": ({"title": None}, ""),
}


@pytest.mark.parametrize("name", BUILD_FAULTS)
def test_builder_stops_and_names_the_slide(tmp_path, name):
    change, words = BUILD_FAULTS[name]
    with pytest.raises(SystemExit) as e:
        make(tmp_path, deck(dict(ONE, **change), LAST))
    assert "slide 1" in str(e.value) and words in str(e.value)
    assert not list(tmp_path.glob("*.pptx"))


def _box(s, text="Hello there", size=20, y=4.0, colour=None, h=.6):
    b = s.shapes.add_textbox(Inches(1), Inches(y), Inches(4), Inches(h))
    r = b.text_frame.paragraphs[0].add_run()
    r.text, r.font.size = text, Pt(size)
    if colour:
        from pptx.dml.color import RGBColor
        r.font.color.rgb = RGBColor.from_string(colour)
    return b


def no_alt(p):
    next(q for s in p.slides for q in s.shapes if q.shape_type == 13)._element.nvPicPr.cNvPr.set("descr", "")


def chart_no_alt(p):
    next(q for s in p.slides for q in s.shapes if q.has_chart)._element.nvGraphicFramePr.cNvPr.set("descr", "")


CHECK_FAULTS = {
    "no notes": (lambda p: setattr(p.slides[1].notes_slide.notes_text_frame, "text", ""), "no real notes"),
    "picture without words": (no_alt, "no description"),
    "chart without words": (chart_no_alt, "no description"),
    "small text": (lambda p: _box(p.slides[5], size=10), "10 point"),
    "text too tall": (lambda p: _box(p.slides[5], "word " * 90), "taller than its box"),
    "low contrast on white": (lambda p: _box(p.slides[5], colour="BBBBBB"), "contrast"),
    "low contrast on the colour block": (lambda p: setattr(_box(p.slides[5], y=.4, colour="333333"), "left", Inches(6)), "contrast"),
    "overlap": (lambda p: (_box(p.slides[5]), _box(p.slides[5], y=4.2)), "overlap"),
    "long title": (lambda p: setattr(p.slides[2].shapes.title.text_frame, "text", "Far too long " * 8), "more than one line"),
    "off the slide": (lambda p: setattr(_box(p.slides[5]), "left", Inches(11)), "runs off"),
    "hidden slide": (lambda p: p.slides[2]._element.set("show", "0"), "hidden"),
    "author": (lambda p: setattr(p.core_properties, "author", "A. Person"), "'author'"),
    "web link": (lambda p: setattr(_box(p.slides[5]).text_frame.paragraphs[0].runs[0].hyperlink, "address", "https://docs.example.com/x"), "web link"),
    "look-alike link": (lambda p: setattr(_box(p.slides[5]).text_frame.paragraphs[0].runs[0].hyperlink, "address", "https://notscirenity.com/"), "web link"),
    "no licence line": (lambda p: next(q for q in p.slides[5].shapes if q.name == "Source line")._element.getparent().remove(
        next(q for q in p.slides[5].shapes if q.name == "Source line")._element), "licence line"),
}


@pytest.fixture(scope="module")
def example(tmp_path_factory):
    return build_deck.build(EXAMPLE, tmp_path_factory.mktemp("d") / "x.pptx")


@pytest.mark.parametrize("name", CHECK_FAULTS)
def test_checker_sees_the_planted_fault(example, tmp_path, name):
    plant, words = CHECK_FAULTS[name]
    p = Presentation(str(example))
    plant(p)
    p.save(str(tmp_path / "bad.pptx"))
    assert any(words in b for b in check_deck.check(str(tmp_path / "bad.pptx"))[0])


@pytest.mark.parametrize("where", ["notes", "slide", "alt", "split"])
def test_forbidden_word_is_found_everywhere(example, tmp_path, where):
    p = Presentation(str(example))
    s = p.slides[1]
    if where == "notes":
        s.notes_slide.notes_text_frame.text += " Ask Jane Placeholder."
    elif where == "slide":
        _box(s, "Jane Placeholder", y=6.2)
    elif where == "alt":
        next(q for q in s.shapes if q.shape_type == 13)._element.nvPicPr.cNvPr.set("descr", "a photo of Jane Placeholder")
    else:      # one name in two pieces of text, as PowerPoint often saves it
        b = _box(s, "Jane Place", y=6.2)
        b.text_frame.paragraphs[0].add_run().text = "holder"
    p.save(str(tmp_path / "bad.pptx"))
    assert any("forbidden" in b for b in check_deck.check(str(tmp_path / "bad.pptx"), ["jane placeholder"])[0])
    assert not any("forbidden" in b for b in check_deck.check(str(example), ["jane placeholder"])[0])


def test_text_that_yaml_cannot_read_names_the_line(tmp_path):
    f = tmp_path / "deck.yaml"
    f.write_text("title: x\nslides:\n  - kind: check\n    body:\n      - table: [[In the plan, Error?]]\n", encoding="utf-8")
    p = subprocess.run([sys.executable, str(SLIDES / "build_deck.py"), str(f)], capture_output=True, text=True)
    assert p.returncode and "deck.yaml, line 5: this line cannot be read" in p.stderr and "Traceback" not in p.stderr


def test_empty_deck_is_not_a_pass(tmp_path):
    Presentation(str(SLIDES / "template.pptx")).save(str(tmp_path / "e.pptx"))
    assert any("nothing was checked" in b for b in check_deck.check(str(tmp_path / "e.pptx"))[0])


def test_command_line_exit_codes(example, tmp_path):
    run = lambda *a: subprocess.run([sys.executable, str(SLIDES / "check_deck.py"), *map(str, a)], capture_output=True, text=True, encoding="utf-8", errors="replace")  # noqa: E731
    assert run(example).returncode == 0
    empty = tmp_path / "w.txt"
    empty.write_text("# nothing\n")
    assert run(example, "--forbid", empty).returncode != 0


def test_text_in_tables_and_groups_is_checked(example, tmp_path):
    prs = Presentation(example)
    s = prs.slides[1]
    t = s.shapes.add_table(1, 1, Inches(1), Inches(7), Inches(1), Inches(.3))
    run = t.table.cell(0, 0).text_frame.paragraphs[0].add_run()
    run.text, run.font.size = "small", Pt(9)
    box = s.shapes.add_group_shape().shapes.add_textbox(Inches(1), Inches(7), Inches(1), Inches(.3))
    run = box.text_frame.paragraphs[0].add_run()
    run.text, run.font.size = "tiny", Pt(8)
    prs.save(tmp_path / "x.pptx")
    bad = " ".join(check_deck.check(tmp_path / "x.pptx")[0])
    assert "9 point in a table" in bad and "8 point" in bad
