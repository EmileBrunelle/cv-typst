"""verify's name-line gate: with `header-two-row(align: "bottom")`, WARN when the name shares its `pdftotext -layout`
line with other tokens; silent for the default layout. Measured on compiled PDFs."""
import shutil

import pytest
import typst
from _paths import ROOT
from vitae.core.level import Level
from vitae.verify.name_line import check_name_line, name_line_tokens, uses_bottom_header

SRC = r'''#import "lib.typ": *
#set page(width: 16cm, height: auto, margin: 1cm)
#set text(size: 10pt)
#let doc-name = "Jane Roe"
#header-two-row(
  [#text(size: 24pt, weight: "bold")[#doc-name]],
  [#text(size: 10.5pt)[Analyst]],
  text(size: 9pt)[#contact-rows(2)Springfield \ jane\@roe.test],
  ALIGN
)
LATER
'''


def test_uses_bottom_header_reads_the_call_only():
    assert uses_bottom_header('#header-two-row([a], [b], text[(x)], align: "bottom")')
    assert not uses_bottom_header('#header-two-row([a], [b], text[(x)])\n#grid(align: "bottom")')
    assert not uses_bottom_header("no header at all")


def test_uses_bottom_header_ignores_comments_in_the_call():
    line = '#header-two-row([a], [b], // a note ) with "a quote\n  align: "bottom")'
    block = '#header-two-row([a], /* ) " */ [b], align: "bottom")'
    assert uses_bottom_header(line)
    assert uses_bottom_header(block)
    assert not uses_bottom_header('#header-two-row([a], [b]) // align: "bottom"\n')
    assert not uses_bottom_header('#header-two-row([a], /* align: "bottom" */ [b])')


def test_name_line_tokens():
    assert name_line_tokens("Jane Roe     Springfield\nAnalyst", "Jane Roe") == ("Jane Roe     Springfield", ["Springfield"])
    assert name_line_tokens("Jane Roe\nAnalyst", "Jane Roe") == ("Jane Roe", [])
    assert name_line_tokens("Analyst", "Jane Roe") is None


def _build(tmp_path, align):
    for f in ("lib.typ", "icons.typ"):
        shutil.copy(ROOT / "templates" / f, tmp_path / f)
    src = SRC.replace("ALIGN", f'align: "{align}",' if align else "")
    (tmp_path / "t.typ").write_text(src, encoding="utf-8")
    pdf = tmp_path / "t.pdf"
    typst.compile(str(tmp_path / "t.typ"), output=str(pdf))
    return src, str(pdf)


@pytest.mark.skipif(shutil.which("pdftotext") is None, reason="pdftotext (poppler) not installed")
def test_bottom_layout_with_contacts_beside_the_name_warns(tmp_path):
    src, pdf = _build(tmp_path, "bottom")
    (level, msg), = check_name_line(src, pdf)
    assert level == Level.WARN and ("Springfield" in msg or "jane" in msg), msg


@pytest.mark.skipif(shutil.which("pdftotext") is None, reason="pdftotext (poppler) not installed")
def test_default_layout_is_not_checked_and_its_name_line_is_clean(tmp_path):
    src, pdf = _build(tmp_path, None)
    assert check_name_line(src, pdf) == []
    from vitae.core import proc
    out = proc.run(["pdftotext", "-layout", pdf, "-"], proc.POPPLER_S).stdout
    tokens = name_line_tokens(out, "Jane Roe")
    assert tokens is not None, out
    assert tokens[1] == [], out
