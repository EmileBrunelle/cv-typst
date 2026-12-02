"""lib.typ `section(rule:)`: "above" (default), "inline" (a thin rule filling the rest of the heading's own line, no rule
above it) and none. Measured on compiled PDFs (`pdftotext -bbox`, `pdftoppm` pixels), and through the whitespace gate:
verify accepts an inline rule as the boundary device and still FAILs a page with no device at all."""
import re
import shutil
import subprocess

import pytest
import typst
from _paths import ROOT
from PIL import Image
from vitae.verify.layout import check_whitespace
from vitae.verify.pdf import word_boxes

pytestmark = pytest.mark.skipif(shutil.which("pdftotext") is None or shutil.which("pdftoppm") is None,
                                reason="poppler not installed")

BULLETS = "\n".join(f"- Built feature {i} for the platform, with a line long enough to wrap around the page." for i in range(4))
NAMES = ("Profile", "Experience", "Education", "Skills", "Projects")
MARGIN = 50.0  # pt
PAGE_W = 612.0


def _build(tmp_path, rule: str, extra: str = "", sections=NAMES, name="t"):
    for f in ("lib.typ", "icons.typ"):
        shutil.copy(ROOT / "templates" / f, tmp_path / f)
    secs = "".join(f'#section("{n}", rule: {rule}{extra})[\n{BULLETS}\n]\n' for n in sections)
    typ = tmp_path / f"{name}.typ"
    typ.write_text('#import "lib.typ": *\n#set page(width: 612pt, height: 792pt, margin: 50pt)\n#set text(size: 10.5pt)\n'
                   + secs, encoding="utf-8")
    pdf = typ.with_suffix(".pdf")
    typst.compile(str(typ), output=str(pdf))
    return pdf


def _px(im, x, y):
    v = im.getpixel((x, y))
    assert isinstance(v, (int, float)), v  # "L" mode: one grey level per pixel
    return v


def _png(pdf, ppi):
    subprocess.run(["pdftoppm", "-r", str(ppi), "-png", "-singlefile", str(pdf), str(pdf.with_suffix(""))], check=True)
    return pdf.with_suffix(".png")


def _word(pdf, text):
    xml = subprocess.run(["pdftotext", "-bbox", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
    m = re.search(r'xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">' + text + "</word>", xml)
    assert m is not None, f"word {text!r} not found in the pdftotext bbox output"
    return tuple(map(float, m.groups()))


def test_inline_rule_sits_on_the_heading_line_and_spans_to_the_right_margin(tmp_path):
    pdf = _build(tmp_path, '"inline"', sections=("Experience",))
    _x0, y0, x1, y1 = _word(pdf, "Experience")
    ppi = 300
    im = Image.open(_png(pdf, ppi)).convert("L")
    k = ppi / 72
    rows = [y for y in range(int(y0 * k) - 4, int(y1 * k) + 4)
            if sum(1 for x in range(int((x1 + 12) * k), int((PAGE_W - MARGIN + 6) * k)) if _px(im, x, y) < 200) > 0.9 * ((PAGE_W - MARGIN - x1 - 12) * k)]
    assert rows, "no rule found to the right of the heading text, on the heading line"
    ym = sum(rows) / len(rows) / k
    assert y0 < ym < y1, (y0, ym, y1)
    # centred on the x-height middle: between the baseline and the cap line, nearer the middle of the lowercase body
    baseline = y1 - 0.2 * (y1 - y0)
    assert 0.15 * (baseline - y0) < baseline - ym < 0.65 * (baseline - y0), (y0, ym, baseline)
    dark = [x for x in range(im.width) if _px(im, x, rows[0]) < 200 and x > x1 * k]
    assert max(dark) / k == pytest.approx(PAGE_W - MARGIN, abs=1.5), "the rule must reach the right margin"
    assert min(dark) / k > x1, "the rule starts to the right of the heading text"


def test_inline_has_no_rule_above_and_saves_its_height(tmp_path):
    inline = _word(_build(tmp_path, '"inline"', name="a"), "Skills")
    above = _word(_build(tmp_path, '"above"', name="b"), "Skills")
    assert inline[1] < above[1] - 5, "inline drops the rule line and its gap above the heading"
    im = Image.open(_png(tmp_path / "a.pdf", 150)).convert("L")
    k = 150 / 72
    y_top = int(inline[1] * k)
    for y in range(y_top - 6, y_top - 1):  # just above the heading's line box: paper only
        assert min(_px(im, x, y) for x in range(int(MARGIN * k), int((PAGE_W - MARGIN) * k))) > 200


def test_default_is_the_rule_above_the_heading(tmp_path):
    pdf = _build(tmp_path, '"above"', name="d")
    y0 = _word(pdf, "Skills")[1]
    im = Image.open(_png(pdf, 150)).convert("L")
    k = 150 / 72
    row_dark = [sum(1 for x in range(int(MARGIN * k), int((PAGE_W - MARGIN) * k)) if _px(im, x, y) < 215)
                for y in range(int((y0 - 14) * k), int(y0 * k))]
    assert max(row_dark) > 0.95 * (PAGE_W - 2 * MARGIN) * k


def test_unknown_rule_value_is_refused(tmp_path):
    with pytest.raises(Exception, match="rule is"):
        _build(tmp_path, '"sideways"', name="e")


def _gate(pdf):
    png = _png(pdf, 90)
    boxes = word_boxes(str(pdf))
    assert boxes is not None
    return list(check_whitespace(str(png), boxes=boxes[0]))


def test_verify_accepts_an_inline_rule_as_the_boundary_device(tmp_path):
    res = _gate(_build(tmp_path, '"inline"', name="g"))
    assert not any(f for f, _ in res), res
    assert any("boundary devices:" in m for _, m in res)


def test_verify_accepts_a_pale_inline_rule(tmp_path):
    res = _gate(_build(tmp_path, '"inline"', extra=', stroke: 0.6pt + rgb("#ddd3c9")', name="p"))
    assert not any(f for f, _ in res), res


def test_verify_still_fails_a_page_with_no_device(tmp_path):
    res = _gate(_build(tmp_path, "none", name="n"))
    assert any(f and "no ink" in m for f, m in res), res


def test_a_link_underline_beside_no_heading_rule_is_not_a_device(tmp_path):
    # body rows underlined mid-section, headings bare: the underline starts under words, never right of a heading
    for f in ("lib.typ", "icons.typ"):
        shutil.copy(ROOT / "templates" / f, tmp_path / f)
    body = "\n".join(f"#underline[https://example.org/a/long/link/{i}/that/runs/most/of/a/line/of/the/page/measure/x]\n" for i in range(3))
    secs = "".join(f'#section("{n}", rule: none)[\n{body}\n]\n' for n in NAMES)
    typ = tmp_path / "u.typ"
    typ.write_text('#import "lib.typ": *\n#set page(width: 612pt, height: 792pt, margin: 50pt)\n#set text(size: 10.5pt)\n' + secs,
                   encoding="utf-8")
    typst.compile(str(typ), output=str(typ.with_suffix(".pdf")))
    res = _gate(typ.with_suffix(".pdf"))
    assert any(f and "no ink" in m for f, m in res), res
