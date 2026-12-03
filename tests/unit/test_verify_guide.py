"""verify.guide: a heading alone at the bottom of a page FAILs; real Typst fixtures compiled and read back."""
import shutil
import sys

import pytest
import vitae.verify.guide as vg
from _paths import ROOT
from vitae.core.base import Mark
from vitae.core.env import preflight
from vitae.verify.groups.query import HEADING_SELECTOR, typst_query

FIX = ROOT / "tests" / "fixtures" / "guide"
needs_typst_pdf = pytest.mark.skipif(
    shutil.which("typst") is None and not preflight().ok, reason="no typst / pdf text backend")


def _gate(name: str) -> tuple[bool, list[str]]:
    ok, msgs = vg.check_guide(str(FIX / name))
    return ok, [m for _, m in msgs]


@needs_typst_pdf
def test_heading_stranded_at_the_bottom_of_page_one_fails_naming_it():
    ok, msgs = _gate("orphan.typ")
    assert not ok
    assert len(msgs) == 1 and '"Stranded"' in msgs[0] and "page 1" in msgs[0]


@needs_typst_pdf
def test_heading_followed_by_content_passes():
    ok, msgs = _gate("followed.typ")
    assert ok, msgs


@needs_typst_pdf
def test_heading_closing_the_last_page_is_not_this_gates_failure():
    ok, msgs = _gate("last-page.typ")
    assert ok, msgs


@needs_typst_pdf
def test_body_text_equal_to_a_heading_of_the_next_page_is_not_an_orphan():
    ok, msgs = _gate("body-lookalike.typ")
    assert ok, msgs


@needs_typst_pdf
@pytest.mark.parametrize("name, heading", [("numbered.typ", "Stranded title"), ("numbered-custom.typ", "Stranded title")])
def test_numbered_heading_orphan_fails(name, heading):
    ok, msgs = _gate(name)
    assert not ok and len(msgs) == 1 and f'"{heading}"' in msgs[0]


@needs_typst_pdf
def test_repeated_stems_orphaned_on_two_pages_are_not_taken_for_a_footer():
    ok, msgs = _gate("repeated-stem.typ")
    assert not ok and len(msgs) == 2 and '"Notes 1"' in msgs[0] and '"Notes 2"' in msgs[1]


@needs_typst_pdf
def test_one_page_guide_with_a_footer_passes():
    ok, msgs = _gate("one-page.typ")
    assert ok, msgs


@needs_typst_pdf
def test_compile_error_exits_one(monkeypatch, capsys, tmp_path):
    typ = tmp_path / "bad.typ"
    typ.write_text("#unknown-function()\n", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["verify_guide.py", str(typ)])
    with pytest.raises(SystemExit) as e:
        vg.main()
    assert e.value.code == 1 and "FAIL" in capsys.readouterr().out


def test_repeated_stem_footer_guard_on_synthetic_pages():
    pages = ["a\nNotes 1\n", "b\nNotes 2\n", "c\nGuide\n"]
    out = vg.orphan_headings(pages, [_h("Notes 1", 1), _h("Notes 2", 2)])
    assert len(out) == 2


def test_numbering_is_matched_from_the_declared_number():
    pages = ["a\nA.1.1. Title\n", "b\nx\n"]
    h: Mark = {"text": "Title", "page": 1, "level": 2, "num": "A.1.1."}
    assert len(vg.orphan_headings(pages, [h])) == 1


@needs_typst_pdf
def test_numbering_function_returning_simple_content_is_read_and_the_orphan_fails():
    ok, msgs = _gate("numbered-content.typ")
    assert not ok and len(msgs) == 1 and '"Stranded title"' in msgs[0] and "alone at the bottom" in msgs[0]


@needs_typst_pdf
def test_numbering_with_complex_content_fails_as_not_measurable():
    ok, msgs = _gate("numbered-complex.typ")
    assert not ok and msgs and all("not measurable" in m for m in msgs)


@needs_typst_pdf
@pytest.mark.parametrize("name", ["numbered-content.typ", "numbered-complex.typ"])
def test_query_keeps_every_heading_whatever_the_numbering_returns(name):
    marks = typst_query(str(FIX / name), HEADING_SELECTOR)
    assert marks is not None and [m["text"] for m in marks] == ["One", "Stranded title"]


@needs_typst_pdf
def test_two_pages_with_a_footer_each_and_no_orphan_pass():
    ok, msgs = _gate("two-pages-ok.typ")
    assert ok, msgs


@needs_typst_pdf
@pytest.mark.parametrize("kind", ["int", "none", "array", "sym", "empty"])
def test_query_keeps_every_heading_for_any_numbering_result_type(kind):
    marks = typst_query(str(FIX / f"numfn-{kind}.typ"), HEADING_SELECTOR)
    assert marks is not None and [m["text"] for m in marks] == ["One", "Stranded title"]


@needs_typst_pdf
def test_empty_content_numbering_orphan_fails_as_a_plain_orphan():
    ok, msgs = _gate("numfn-empty.typ")
    assert not ok and len(msgs) == 1 and "alone at the bottom" in msgs[0] and "not measurable" not in msgs[0]


# ---- orphan_headings on synthetic pages: footer, wrapped heading, page of the heading
def _h(text: str, page: int) -> Mark:
    return {"text": text, "page": page, "level": 1}


def test_footer_after_the_heading_is_set_aside_and_a_wrapped_heading_is_found():
    pages = ["Body\nVery long chapter\ntitle wrapped\nGuide 1\n\n", "Body two\nGuide 2\n\n", "Last\nGuide 3\n\n"]
    out = vg.orphan_headings(pages, [_h("Very long chapter title wrapped", 1)])
    assert len(out) == 1 and "page 1" in out[0]


def test_heading_text_on_another_page_than_the_source_places_it_does_not_count():
    pages = ["Body\nContents\nGuide 1\n", "Body two\nGuide 2\n", "x\nGuide 3\n"]
    assert vg.orphan_headings(pages, [_h("Contents", 2)]) == []


def test_single_page_has_nothing_to_check():
    assert vg.orphan_headings(["Intro\nChapter\n"], [_h("Chapter", 1)]) == []


# ---- CLI
def test_cli_exit_codes(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["verify_guide.py"])
    with pytest.raises(SystemExit) as e:
        vg.main()
    assert e.value.code == 2 and "usage" in capsys.readouterr().err


@needs_typst_pdf
def test_cli_fails_on_the_orphan_fixture(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["verify_guide.py", str(FIX / "orphan.typ")])
    with pytest.raises(SystemExit) as e:
        vg.main()
    assert e.value.code == 1 and "FAIL" in capsys.readouterr().out

