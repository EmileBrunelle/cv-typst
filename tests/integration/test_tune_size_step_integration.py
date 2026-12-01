"""--tune's body-size step on real files (no probe mock), and the 12.1pt section headings of the three families whose
recipe heading was raised to keep core.md's 1.15x rule.

Run under tests/ci_fonts.sh like the other integration checks: the fill window depends on the fonts."""
from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest
from harness import ROOT
from vitae.core.base import FOOTER_TUNE_UNDER
from vitae.core.env import preflight
from vitae.design.tables import FAMILIES, LABEL_VARIANTS
from vitae.verify import tune as T
from vitae.verify.pdf import compile_pdf, word_boxes
from vitae.verify.typst import doc_body_size

TEMPLATES = ROOT / "templates"


def _family_copy(family: str, dest: Path, text: str | None = None) -> Path:
    """A copy of the family's resume.typ in `dest`, laid out like templates/ so ../../lib.typ resolves."""
    fam = dest / "templates" / "families" / family
    fam.mkdir(parents=True)
    for name in ("lib.typ", "icons.typ"):
        shutil.copy(TEMPLATES / name, dest / "templates" / name)
    typ = fam / "cv.typ"
    typ.write_text(text if text is not None else (TEMPLATES / "families" / family / "resume.typ").read_text(encoding="utf-8"),
                   encoding="utf-8", newline="")
    return typ


def _fill(typ: Path) -> int | None:
    pf = preflight()
    return T._probe_text(str(typ), typ.read_text(encoding="utf-8"), 1, pf.backend)[1]


def _thin(family: str) -> str:
    """The family's resume.typ with its first two placeholder bullets removed: a page under its fill window."""
    out, dropped = [], 0
    for line in (TEMPLATES / "families" / family / "resume.typ").read_text(encoding="utf-8").split("\n"):
        if line.startswith("- [Action verb]") and dropped < 2:
            dropped += 1
            continue
        out.append(line)
    assert dropped == 2
    return "\n".join(out)


def test_underfull_page_grows_its_body_size_and_lands_in_the_window(tmp_path: Path) -> None:
    typ = _family_copy("editorial-serif", tmp_path, _thin("editorial-serif"))
    code, _ = T.tune(str(typ), T.FillTarget(1, 94, 96))
    text = typ.read_text(encoding="utf-8")
    size = doc_body_size(text)
    assert code == 0 and size is not None and 10.5 < size <= 11.0       # grew, inside the family's range
    ok, _ = compile_pdf(str(typ), str(tmp_path / "out.pdf"))
    fill = _fill(typ)
    assert ok and fill is not None and 94 <= fill <= 96


def test_unreachable_target_restores_the_file_byte_exact(tmp_path: Path) -> None:
    original = _thin("editorial-serif")
    typ = _family_copy("editorial-serif", tmp_path, original)
    code, footer = T.tune(str(typ), T.FillTarget(1, 99, 100))
    assert code == 1 and footer == FOOTER_TUNE_UNDER
    assert typ.read_bytes() == original.encode("utf-8")


def _titles() -> list[str]:
    found: set[str] = set(LABEL_VARIANTS["profile"]) | set(LABEL_VARIANTS["skills"])
    for f in (TEMPLATES / "families").glob("*/*.typ"):
        found |= set(re.findall(r'#section\("([^"\[]+)"', f.read_text(encoding="utf-8")))
    return sorted(found, key=len)[-3:]       # the three longest: none carries a placeholder bracket


@pytest.mark.parametrize("family", ["color-band", "hard-edge", "engraved-card"])
def test_longest_section_titles_stay_on_one_line_at_the_raised_heading_size(family: str, tmp_path: Path) -> None:
    assert FAMILIES[family]["page"]["body"] == "10.5pt"
    src = (TEMPLATES / "families" / family / "resume.typ").read_text(encoding="utf-8")
    for n, title in enumerate(_titles()):
        typ = _family_copy(family, tmp_path / str(n), re.sub(r'#section\("[^"]+"\)', f'#section("{title}")', src, count=1))
        pdf = tmp_path / f"{n}.pdf"
        ok, err = compile_pdf(str(typ), str(pdf))
        assert ok, err
        pages = word_boxes(str(pdf), True)
        assert pages is not None
        words = title.upper().split()
        # the title's words, case-insensitively, in reading order on page 1: all on one baseline
        line = [b for b, w in pages[0] if w.upper() in words]
        first = next((i for i in range(len(pages[0])) if [w.upper() for _, w in pages[0][i:i + len(words)]] == words), None)
        assert first is not None, f"{family}: title {title!r} not found as consecutive words"
        ys = {round(b[1]) for b, _ in pages[0][first:first + len(words)]}
        assert len(ys) == 1, f"{family}: {title!r} wraps onto {len(ys)} lines"
        assert line
