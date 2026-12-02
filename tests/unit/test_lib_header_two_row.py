"""lib.typ `header-two-row`: `align: "bottom"` puts the last contact line on the title baseline; the default `"top"` keeps the
name's y-band free of contact words. Measured on compiled PDFs (`pdftotext -bbox`), never read off the source."""
import re
import shutil
import subprocess

import pytest
import typst
from _paths import ROOT

DOC = r'''#import "lib.typ": *
#set page(width: 16cm, height: auto, margin: 1cm)
#set text(size: 10pt)
#header-two-row(
  [#text(size: 24pt, weight: "bold")[NAMEWORD]],
  [#text(size: 10.5pt)[SUBTITLE]],
  text(size: 9pt)[#contact-rows(ROWS)ROW1 \ ROW2 \ LASTLINE],
  row-gutter: 6pt,
  ALIGN
)
LATER
'''


def _words(tmp_path, rows, contact_lines=3, align: str | None = "bottom"):
    for f in ("lib.typ", "icons.typ"):
        shutil.copy(ROOT / "templates" / f, tmp_path / f)
    src = DOC.replace("ROWS", str(rows)).replace("ALIGN", "" if align is None else f'align: "{align}",')
    middle = " \\ ".join(f"ROW{i}" for i in range(2, contact_lines))
    src = src.replace("ROW1 \\ ROW2 \\ LASTLINE", " \\ ".join(["ROW1"] + ([middle] if middle else []) + ["LASTLINE"]))
    typ = tmp_path / "t.typ"
    typ.write_text(src, encoding="utf-8")
    pdf = typ.with_suffix(".pdf")
    typst.compile(str(typ), output=str(pdf))
    xml = subprocess.run(["pdftotext", "-bbox", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
    out = {}
    for m in re.finditer(r'yMin="([\d.]+)" xMax="[\d.]+" yMax="([\d.]+)">(.*?)</word>', xml):
        out[m.group(3)] = (float(m.group(1)), float(m.group(2)))
    return out


def _baseline(box):
    """Poppler's box is [baseline - ascent, baseline + descent]; with a ~0.2 em descent this is the baseline to ~0.1pt."""
    y0, y1 = box
    return y1 - 0.2 * (y1 - y0)


@pytest.mark.skipif(shutil.which("pdftotext") is None, reason="pdftotext (poppler) not installed")
@pytest.mark.parametrize("lines", [3, 2])
def test_last_contact_line_shares_the_title_baseline(tmp_path, lines):
    w = _words(tmp_path, lines, lines)
    delta = abs(_baseline(w["LASTLINE"]) - _baseline(w["SUBTITLE"]))
    assert delta <= 1.0, delta


@pytest.mark.skipif(shutil.which("pdftotext") is None, reason="pdftotext (poppler) not installed")
def test_contact_block_rises_above_the_title_and_reading_order_is_name_title_contact(tmp_path):
    w = _words(tmp_path, 3)
    assert w["ROW1"][0] < w["SUBTITLE"][0] - 10, "contact top must rise above the title line"
    # name, then title, then contacts keep their emission (reading) order in the text layer
    pdf = (tmp_path / "t.pdf")
    txt = subprocess.run(["pdftotext", "-raw", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
    assert txt.index("NAMEWORD") < txt.index("SUBTITLE") < txt.index("ROW1")


@pytest.mark.skipif(shutil.which("pdftotext") is None, reason="pdftotext (poppler) not installed")
def test_a_contact_block_taller_than_the_left_column_pulls_the_title_down(tmp_path):
    w = _words(tmp_path, 7, 7)  # 7 contact lines (~77pt) against a 24pt name over a 10.5pt title
    assert abs(_baseline(w["LASTLINE"]) - _baseline(w["SUBTITLE"])) <= 1.0
    assert w["SUBTITLE"][0] > 60, "the title followed the contacts down"



@pytest.mark.skipif(shutil.which("pdftotext") is None, reason="pdftotext (poppler) not installed")
def test_default_keeps_the_name_band_free_of_contact_words(tmp_path):
    w = _words(tmp_path, 3, align=None)  # no align argument: the ATS-safe default
    base = _baseline(w["NAMEWORD"])  # glyph boxes overlap by a descender; the contact block must start below the name's baseline
    for word in ("ROW1", "ROW2", "LASTLINE"):
        assert w[word][0] >= base, f"{word} reaches into the name's y-band ({w[word]} vs baseline {base})"
    # contact block shares the title's row, top-aligned: its first line is level with the title
    assert abs(_baseline(w["ROW1"]) - _baseline(w["SUBTITLE"])) <= 4.0


@pytest.mark.skipif(shutil.which("pdftotext") is None, reason="pdftotext (poppler) not installed")
def test_bottom_shares_the_name_band_and_default_does_not(tmp_path):
    bottom = _words(tmp_path, 3, align="bottom")
    assert bottom["ROW1"][0] < bottom["NAMEWORD"][1] - 2, "bottom: the contact block rises beside the name"
    top = _words(tmp_path, 3, align="top")
    assert top["ROW1"][0] >= _baseline(top["NAMEWORD"])


def test_unknown_align_is_rejected(tmp_path):
    with pytest.raises(Exception, match="align must be"):
        _words(tmp_path, 3, align="middle")
