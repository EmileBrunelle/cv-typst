"""Workday copy (`--input workday=1`): a section the wd-section rule omits (Profile, Summary, ...) is omitted even when
its title carries the section number the source prints ("1 Profil", "2.1. Summary", "01 — Profile", "II. Résumé"),
and a section outside the list is kept, numbered or not."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import typst
from harness import ROOT
from vitae.core.env import pdf_backend
from vitae.verify.pdf import extract_text

HEAD = ('#import "lib.typ": *\n#set page(width: 14cm, height: 20cm, margin: 1cm)\n'
        '#let section = wd-section((t, body, airy: false) => block[#strong(t) \\ #body])\n')


def workday_text(tmp_path: Path, sections: str, workday: bool = True) -> str:
    for f in ("lib.typ", "icons.typ"):
        shutil.copy(ROOT / "templates" / f, tmp_path)
    src = tmp_path / "w.typ"
    src.write_text(HEAD + sections, encoding="utf-8")
    pdf = tmp_path / "w.pdf"
    typst.compile(str(src), output=str(pdf), format="pdf", sys_inputs={"workday": "1"} if workday else {})
    return extract_text(str(pdf), pdf_backend())


@pytest.mark.parametrize("title", [
    "1 Profil", "1. Profil", "01 — Profil", "II. Profil", "Profil",           # FR, numbered and not
    "1 Profile", "XII. Profile", "2.1. Summary", "3) Professional Summary", "Summary"])        # EN
def test_omitted_section_stays_omitted_when_numbered(toolchain: str, tmp_path: Path, title: str) -> None:
    got = workday_text(tmp_path, f'#section("{title}", summary: true)[PROFBODY]\n#section("Experience")[EXPBODY]\n')
    assert "PROFBODY" not in got and "EXPBODY" in got, got


@pytest.mark.parametrize("title", ["[1 Profil]", "[1 #text(fill: red)[Profil]]", "[#text(fill: red)[1] #strong[Profil]]",
                                   "text(fill: red)[Profil]"])
def test_content_title_is_matched_too(toolchain: str, tmp_path: Path, title: str) -> None:
    got = workday_text(tmp_path, f'#section({title})[PROFBODY]\n#section("Experience")[EXPBODY]\n')
    assert "PROFBODY" not in got and "EXPBODY" in got, got


@pytest.mark.parametrize("title", ["Experience", "1 Experience", "2024 Projects", "2024 Summary", "2024 Projets", "Mix. Summary", "CV) Profil", "2.1 Expérience professionnelle"])
def test_other_sections_are_kept_numbered_or_not(toolchain: str, tmp_path: Path, title: str) -> None:
    got = workday_text(tmp_path, f'#section("{title}")[KEEPBODY]\n')
    assert "KEEPBODY" in got, got


def test_normal_copy_keeps_the_numbered_profile(toolchain: str, tmp_path: Path) -> None:
    got = workday_text(tmp_path, '#section("1 Profil")[PROFBODY]\n', workday=False)
    assert "PROFBODY" in got, got


def test_clause_index_family_section_path(toolchain: str, tmp_path: Path) -> None:
    """The family as emitted (it draws its own clause number; the title passed to wd-section is a bare string):
    Profil is dropped in the workday copy and kept in the normal one."""
    src = (ROOT / "templates/families/clause-index/resume.typ").read_text(encoding="utf-8")
    src = src.replace('"../../', '"').replace('#section("Summary", summary: true)', '#section("Profil", summary: true)')
    for f in ("lib.typ", "icons.typ"):
        shutil.copy(ROOT / "templates" / f, tmp_path)
    (tmp_path / "ci.typ").write_text(src, encoding="utf-8")
    texts = {}
    for wd in (True, False):
        pdf = tmp_path / f"ci-{wd}.pdf"
        typst.compile(str(tmp_path / "ci.typ"), output=str(pdf), format="pdf", sys_inputs={"workday": "1"} if wd else {})
        texts[wd] = extract_text(str(pdf), pdf_backend())
    assert "Role and field" in texts[False] and "Role and field" not in texts[True], texts
    assert "Experience" in texts[True]
