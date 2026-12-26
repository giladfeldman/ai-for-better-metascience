"""md_to_docx: wrapped list items and indented paragraphs stay one paragraph (a bug that was found)."""
import importlib.util
import os
import sys
from pathlib import Path

from docx import Document

SCRIPT = Path(os.environ.get("MD_TO_DOCX", Path(__file__).resolve().parents[1] / "scripts" / "md_to_docx.py"))


def load():
    spec = importlib.util.spec_from_file_location("md_to_docx_under_test", SCRIPT)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


MD = """# Title

1. First step that is long and
   wraps onto a second line.
2. Second step.

   An indented paragraph that belongs to step 2
   and wraps too.

- A bullet that
  wraps.
- Short bullet.

A plain paragraph
that wraps.
"""


def paras(tmp_path):
    src = tmp_path / "t.md"; src.write_text(MD, encoding="utf-8")
    out = tmp_path / "t.docx"; load().convert(src, out)
    return [p for p in Document(out).paragraphs if p.text.strip()]


def test_wrapped_items_are_one_paragraph(tmp_path):
    texts = [p.text for p in paras(tmp_path)]
    assert "1. First step that is long and wraps onto a second line." in texts
    assert "A bullet that wraps." in texts
    assert "A plain paragraph that wraps." in texts
    assert not any(t.startswith("wraps") for t in texts), texts


def test_indented_paragraph_keeps_list_indent(tmp_path):
    p = next(p for p in paras(tmp_path) if p.text.startswith("An indented paragraph"))
    assert p.text.endswith("and wraps too.")
    assert p.paragraph_format.left_indent is not None and p.paragraph_format.left_indent > 0
