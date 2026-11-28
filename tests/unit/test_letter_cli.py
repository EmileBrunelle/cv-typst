"""verify.letter: the argument contract of `main` and the message assembly of `check_letter`."""
import pytest
import vitae.verify.letter as vl
from vitae.core import proc
from vitae.core.env import PdfCheck
from vitae.core.level import Level
from vitae.verify.cv import ALLOW_REFUSED
from vitae.verify.placeholders import TEMPLATES

Msgs = list[tuple[bool | None, str]]


# ---- main: argv -> check_letter(...) call, report lines, exit code
@pytest.fixture
def calls(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str, str, bool]]:
    seen: list[tuple[str, str, str, bool]] = []
    result: tuple[bool, Msgs] = (True, [(False, "1 page")])

    def fake(typ: str, employer: str, job_title: str, allow_placeholders: bool = False) -> tuple[bool, Msgs]:
        seen.append((typ, employer, job_title, allow_placeholders))
        return result

    monkeypatch.setattr(vl, "check_letter", fake)
    return seen


def _run(monkeypatch: pytest.MonkeyPatch, *argv: str) -> int:
    monkeypatch.setattr("sys.argv", ["verify_letter.py", *argv])
    with pytest.raises(SystemExit) as ei:
        vl.main()
    code = ei.value.code
    assert isinstance(code, int)
    return code


def test_main_passes_typ_employer_and_title_in_order(monkeypatch, tmp_path, calls, capsys):
    typ = tmp_path / "l.typ"
    typ.write_text("x", encoding="utf-8")
    assert _run(monkeypatch, str(typ), "Acme Corp", "Senior Dev") == 0
    assert calls == [(str(typ), "Acme Corp", "Senior Dev", False)]
    assert capsys.readouterr().out == "OK    1 page\nPASS  all gates hold\n"


def test_allow_placeholders_is_honoured_anywhere_and_not_a_positional(monkeypatch, tmp_path, calls):
    typ = tmp_path / "l.typ"
    typ.write_text("x", encoding="utf-8")
    assert _run(monkeypatch, "--allow-placeholders", str(typ), "Acme", "Dev") == 0
    assert _run(monkeypatch, str(typ), "Acme", "Dev", "--allow-placeholders") == 0
    assert [c[3] for c in calls] == [True, True]
    assert all(c[1:3] == ("Acme", "Dev") for c in calls)


def test_the_flag_is_case_sensitive(monkeypatch, tmp_path, calls, capsys):
    """`--ALLOW-PLACEHOLDERS` is just a fourth positional: a usage error, never the skip."""
    typ = tmp_path / "l.typ"
    typ.write_text("x", encoding="utf-8")
    assert _run(monkeypatch, str(typ), "Acme", "Dev", "--ALLOW-PLACEHOLDERS") == 2
    assert calls == []


@pytest.mark.parametrize("argv", [(), ("a.typ",), ("a.typ", "Acme"), ("a.typ", "Acme", "Dev", "extra")])
def test_a_wrong_argument_count_is_a_usage_error(monkeypatch, calls, capsys, argv):
    assert _run(monkeypatch, *argv) == 2
    out = capsys.readouterr()
    assert out.out == "" and calls == []
    assert out.err == 'usage: verify_letter.py letter.typ EMPLOYER "EXACT JOB TITLE" [--allow-placeholders]\n'


def test_the_usage_names_the_program_by_its_base_name(monkeypatch, calls, capsys):
    monkeypatch.setattr("sys.argv", ["/some/dir/verify_letter.py"])
    with pytest.raises(SystemExit):
        vl.main()
    assert capsys.readouterr().err.startswith("usage: verify_letter.py ")


@pytest.mark.parametrize("flag", ["-h", "--help"])
def test_help_prints_usage_on_stdout_and_exits_0(monkeypatch, calls, capsys, flag):
    assert _run(monkeypatch, flag) == 0
    out = capsys.readouterr()
    assert out.out == 'usage: verify_letter.py letter.typ EMPLOYER "EXACT JOB TITLE" [--allow-placeholders]\n' and out.err == ""


def test_a_dash_argument_after_the_first_is_a_positional(monkeypatch, tmp_path, calls):
    typ = tmp_path / "l.typ"
    typ.write_text("x", encoding="utf-8")
    assert _run(monkeypatch, str(typ), "-Acme", "-h") == 0
    assert calls[0][1:3] == ("-Acme", "-h")


def test_usage_parser_error_prints_usage_ignoring_the_message(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["x/vl.py"])
    with pytest.raises(SystemExit) as ei:
        vl._UsageParser().error("boom")
    assert ei.value.code == 2
    out = capsys.readouterr()
    assert out.out == "" and out.err.startswith("usage: vl.py ") and "boom" not in out.err


def test_an_oversize_file_is_refused_before_the_gate(monkeypatch, tmp_path, calls):
    typ = tmp_path / "big.typ"
    typ.write_text("x" * 20, encoding="utf-8")
    monkeypatch.setattr(vl.limits, "MAX_TYP_BYTES", 10)
    assert _run(monkeypatch, str(typ), "Acme", "Dev") == 2
    assert calls == []


def test_report_prefixes_and_failure_exit(monkeypatch, tmp_path, capsys):
    msgs: Msgs = [(False, "fine"), (None, "careful"), (True, "broken")]
    monkeypatch.setattr(vl, "check_letter", lambda *a, **k: (False, msgs))
    typ = tmp_path / "l.typ"
    typ.write_text("x", encoding="utf-8")
    assert _run(monkeypatch, str(typ), "A", "B") == 1
    assert capsys.readouterr().out == "OK    fine\nWARN  careful\nFAIL  broken\n"


def test_a_tool_timeout_inside_the_gate_is_one_fail_line(monkeypatch, tmp_path, capsys):
    def hang(*a: object, **k: object) -> tuple[bool, Msgs]:
        raise proc.ToolTimeout("typst", 3)
    monkeypatch.setattr(vl, "check_letter", hang)
    typ = tmp_path / "l.typ"
    typ.write_text("x", encoding="utf-8")
    assert _run(monkeypatch, str(typ), "A", "B") == 1
    assert capsys.readouterr().out.startswith("FAIL  typst timed out after 3 s")


# ---- check_letter
def _stub(monkeypatch, *, pages="1", text="Acme Dev", hidden=(), placeholders=()):
    monkeypatch.setattr(vl, "preflight", lambda: PdfCheck(True, "pypdf"))
    monkeypatch.setattr(vl, "ensure_icons", lambda typ: None)
    monkeypatch.setattr(vl, "compile_or_messages", lambda typ, pdf: ("", []))
    monkeypatch.setattr(vl, "count_pages", lambda pdf, backend: pages)
    monkeypatch.setattr(vl, "extract_text", lambda pdf, backend: text)
    monkeypatch.setattr(vl, "check_hidden_text", lambda pdf: list(hidden))
    monkeypatch.setattr(vl, "make_context", lambda *a, **k: None)
    monkeypatch.setattr(vl, "placeholder_gate", lambda ctx: list(placeholders))


def _typ(tmp_path, name="letter.typ"):
    p = tmp_path / name
    p.write_text("x", encoding="utf-8")
    return str(p)


def test_allow_placeholders_outside_templates_is_refused_without_the_fail_prefix(monkeypatch, tmp_path):
    _stub(monkeypatch)
    ok, msgs = vl.check_letter(_typ(tmp_path), "Acme", "Dev", allow_placeholders=True)
    assert not ok
    assert msgs == [(True, ALLOW_REFUSED.removeprefix("FAIL  "))]
    assert not msgs[0][1].startswith("FAIL") and msgs[0][1].startswith("--allow-placeholders is only")


def test_allow_placeholders_inside_templates_skips_the_gate_with_a_warn(monkeypatch):
    _stub(monkeypatch, placeholders=[(Level.FAIL, "sample left")])
    ok, msgs = vl.check_letter(str(TEMPLATES / "letter.typ"), "Acme", "Dev", allow_placeholders=True)
    assert ok
    assert [m for lvl, m in msgs if lvl is None] == [
        "placeholder gate skipped (--allow-placeholders): only for the shipped templates, never a real letter"]
    assert all("sample left" not in m for _, m in msgs)


def test_a_missing_dependency_is_one_fail(monkeypatch, tmp_path):
    _stub(monkeypatch)
    monkeypatch.setattr(vl, "preflight", lambda: PdfCheck(False, None))
    assert vl.check_letter(_typ(tmp_path), "A", "B") == (False, [(True, "missing dependency — see --doctor output above")])


def test_a_compile_failure_returns_its_messages_as_fails(monkeypatch, tmp_path):
    _stub(monkeypatch)
    monkeypatch.setattr(vl, "compile_or_messages", lambda typ, pdf: ("", ["boom 1", "boom 2"]))
    assert vl.check_letter(_typ(tmp_path), "Acme", "Dev") == (False, [(True, "boom 1"), (True, "boom 2")])


@pytest.mark.parametrize("pages", ["2", "0", "10"])
def test_anything_but_exactly_one_page_fails(monkeypatch, tmp_path, pages):
    _stub(monkeypatch, pages=pages)
    ok, msgs = vl.check_letter(_typ(tmp_path), "Acme", "Dev")
    assert not ok and (True, f"letter is {pages} page(s), must be exactly 1") in msgs


def test_a_clean_letter_reports_each_gate_as_ok(monkeypatch, tmp_path):
    _stub(monkeypatch)
    ok, msgs = vl.check_letter(_typ(tmp_path), "Acme", "Dev")
    assert ok and msgs == [(False, "1 page"), (False, 'employer "Acme" found'), (False, 'job title "Dev" found')]


def test_employer_and_title_are_each_checked_with_their_own_label(monkeypatch, tmp_path):
    _stub(monkeypatch, text="only Acme here")
    ok, msgs = vl.check_letter(_typ(tmp_path), "Acme", "Dev")
    assert not ok
    assert (False, 'employer "Acme" found') in msgs and (True, 'job title "Dev" not found in the letter text') in msgs
    ok2, msgs2 = vl.check_letter(_typ(tmp_path), "Zed", "Acme")
    assert not ok2 and (True, 'employer "Zed" not found in the letter text') in msgs2
    assert (False, 'job title "Acme" found') in msgs2


def test_the_placeholder_gate_gets_the_letter_text_and_source(monkeypatch, tmp_path):
    _stub(monkeypatch)
    seen: dict[str, object] = {}

    def ctx(typ: str, pdf: str, txt: str, src: str, backend: str | None, **kw: object) -> str:
        seen.update(txt=txt, src=src, backend=backend, can_query=kw.get("can_query"))
        return "CTX"

    monkeypatch.setattr(vl, "make_context", ctx)
    monkeypatch.setattr(vl, "placeholder_gate", lambda c: [] if c == "CTX" else [(Level.FAIL, "wrong ctx")])
    ok, _ = vl.check_letter(_typ(tmp_path), "Acme", "Dev")
    assert ok and seen == {"txt": "Acme Dev", "src": "x", "backend": "pypdf", "can_query": False}


def test_a_placeholder_fail_fails_the_letter_and_a_warn_does_not(monkeypatch, tmp_path):
    _stub(monkeypatch, placeholders=[(Level.FAIL, "sample X"), (Level.WARN, "maybe Y"), (Level.OK, "fine Z")])
    ok, msgs = vl.check_letter(_typ(tmp_path), "Acme", "Dev")
    assert not ok
    assert (True, "sample X") in msgs and (None, "maybe Y") in msgs
    assert (None, "fine Z") in msgs      # neither FAIL: printed as a non-failing line


def test_placeholder_warns_alone_keep_the_letter_passing(monkeypatch, tmp_path):
    _stub(monkeypatch, placeholders=[(Level.WARN, "maybe Y")])
    ok, msgs = vl.check_letter(_typ(tmp_path), "Acme", "Dev")
    assert ok and (None, "maybe Y") in msgs


def test_hidden_text_fail_fails_and_warn_does_not(monkeypatch, tmp_path):
    _stub(monkeypatch, hidden=[(Level.WARN, "tiny")])
    ok, msgs = vl.check_letter(_typ(tmp_path), "Acme", "Dev")
    assert ok and msgs[-1] == (None, "tiny")
    _stub(monkeypatch, hidden=[(Level.WARN, "tiny"), (Level.FAIL, "white")])
    ok, msgs = vl.check_letter(_typ(tmp_path), "Acme", "Dev")
    assert not ok and msgs[-2:] == [(None, "tiny"), (True, "white")]


def test_help_flag_wins_over_extra_arguments(monkeypatch, calls, capsys):
    """Only the first argument is a mode flag: what follows `-h` is ignored, not parsed as a letter run."""
    assert _run(monkeypatch, "-h", "a.typ", "Acme", "Dev") == 0
    assert capsys.readouterr().out.startswith("usage: verify_letter.py ") and calls == []


def test_every_gate_reads_the_same_pdf_the_compile_wrote(monkeypatch, tmp_path):
    """One scratch PDF path, absolute and outside the working directory, shared by compile, page count, extraction,
    the placeholder context and the hidden-text check; the context also gets the letter's own path."""
    _stub(monkeypatch)
    seen: dict[str, list[str]] = {"pdf": []}
    typ = _typ(tmp_path)

    def compile_(t: str, pdf: str) -> tuple[str, list[str]]:
        seen["pdf"].append(pdf)
        return "", []

    def pages(pdf: str, backend: str | None) -> str:
        seen["pdf"].append(pdf)
        return "1"

    def ctx(t: str, pdf: str, txt: str, src: str, backend: str | None, **kw: object) -> tuple[str, str]:
        seen["pdf"].append(pdf)
        return (t, pdf)

    monkeypatch.setattr(vl, "compile_or_messages", compile_)
    monkeypatch.setattr(vl, "count_pages", pages)
    monkeypatch.setattr(vl, "extract_text", lambda pdf, backend: seen["pdf"].append(pdf) or "Acme Dev")
    monkeypatch.setattr(vl, "make_context", ctx)
    monkeypatch.setattr(vl, "check_hidden_text", lambda pdf: seen["pdf"].append(pdf) or [])
    placeholder_ctx: list[tuple[str, str]] = []
    monkeypatch.setattr(vl, "placeholder_gate", lambda c: placeholder_ctx.append(c) or [])
    ok, _ = vl.check_letter(typ, "Acme", "Dev")
    assert ok
    assert len(seen["pdf"]) == 5 and len(set(seen["pdf"])) == 1
    pdf_path = seen["pdf"][0]
    assert pdf_path.startswith("/") and pdf_path.endswith(".pdf") and not pdf_path.startswith(str(tmp_path))
    assert placeholder_ctx == [(typ, pdf_path)]
