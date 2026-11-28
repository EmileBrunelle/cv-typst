"""verify_academic gate and CLI: what `_run_gate` hands to each stage and reports, and the exact exit codes of `main`."""
import contextlib
import os
import sys
from dataclasses import dataclass, field

import pytest
import vitae.verify.academic.cli as cli
import vitae.verify.academic.gate as gate
from vitae.core.env import PdfCheck
from vitae.core.level import Level

TOML = '[meta]\nname = "Ada Marie Doe"\n'

GateResult = tuple[bool, list[tuple[bool | None, str]], list[str]]


@dataclass
class Cfg:
    """What the faked stages answer."""
    preflight: PdfCheck = field(default_factory=lambda: PdfCheck(True, "poppler"))
    pdftotext: bool = True
    failed: list[str] = field(default_factory=list[str])
    results: list[tuple[str, bool, str]] = field(default_factory=list[tuple[str, bool, str]])
    headings: list[tuple[str, bool, str]] = field(default_factory=list[tuple[str, bool, str]])
    pages: int = 3
    cli_pages: str | int | None = "3"
    pngs: list[str] = field(default_factory=lambda: ["p1.png"])
    hidden: list[tuple[bool | None, str]] = field(default_factory=list[tuple[bool | None, str]])
    fill: str = "fill 80%"


@dataclass
class CliState:
    gate: GateResult = (True, [], [])
    record: list[tuple[Level, str]] = field(default_factory=list[tuple[Level, str]])
    layout: str | None = None
    calls: dict[str, tuple[object, ...]] = field(default_factory=dict[str, tuple[object, ...]])


@pytest.fixture
def stages(tmp_path, monkeypatch):
    """Every stage faked; `calls` records what the gate passed to it, `cfg` is what the fakes answer."""
    calls: dict[str, tuple[object, ...]] = {}
    cfg = Cfg()
    toml = tmp_path / "d.toml"
    toml.write_text(TOML, encoding="utf-8")

    def rec(name, answer):
        def fn(*a):
            calls[name] = a
            return answer(*a) if callable(answer) else answer
        return fn

    monkeypatch.setattr(gate, "preflight", lambda: cfg.preflight)
    monkeypatch.setattr(gate.shutil, "which", lambda n: "/usr/bin/" + n if cfg.pdftotext and n == "pdftotext" else None)
    monkeypatch.setattr(gate, "build_sections_spec", rec("sections", lambda d: ["SECTIONS"]))
    monkeypatch.setattr(gate, "declared_statuses", rec("statuses", lambda d: ["Sous presse"]))
    monkeypatch.setattr(gate, "compile_or_messages", rec("compile", lambda t, o: ("", cfg.failed)))
    monkeypatch.setattr(gate, "extract_layout_text", rec("extract", lambda o: "TEXT"))
    monkeypatch.setattr(gate, "printed_headings", rec("printed", lambda d: (("EXTRA",), ["Declared"])))
    monkeypatch.setattr(gate, "analyze", rec("analyze", lambda *a: (list(cfg.results), cfg.pages)))
    monkeypatch.setattr(gate, "check_headings_table", rec("table", lambda d: list(cfg.headings)))
    monkeypatch.setattr(gate, "count_pages", rec("count_pages", lambda o, b: cfg.cli_pages))
    monkeypatch.setattr(gate, "render_pngs", rec("render", lambda t, d: cfg.pngs))
    monkeypatch.setattr(gate.measure_fill, "measure", rec("measure", lambda p: cfg.fill))
    monkeypatch.setattr(gate, "hidden_text_msgs", rec("hidden", lambda p: list(cfg.hidden)))
    return str(toml), calls, cfg


# ---------------------------------------------------------------- gate: dependencies
def test_gate_without_preflight_is_a_failure_with_the_doctor_pointer(stages):
    toml, calls, cfg = stages
    cfg.preflight = PdfCheck(False, "poppler")
    assert gate._run_gate("cv.typ", toml) == (False, [(True, "missing dependency -- see --doctor output above")], [])
    assert "compile" not in calls


def test_gate_without_pdftotext_is_a_failure_even_if_preflight_passed(stages):
    toml, calls, cfg = stages
    cfg.pdftotext = False
    assert gate._run_gate("cv.typ", toml) == (False, [(True, "missing dependency -- see --doctor output above")], [])
    assert "compile" not in calls


# ---------------------------------------------------------------- gate: what each stage receives
def test_gate_passes_the_real_data_to_each_stage(stages):
    toml, calls, _ = stages
    gate._run_gate("my.typ", toml)
    data = {"meta": {"name": "Ada Marie Doe"}}
    assert calls["sections"] == (data,) and calls["statuses"] == (data,)
    assert calls["table"] == (data,) and calls["printed"] == (data,)
    assert calls["analyze"] == ("TEXT", ["SECTIONS"], "Doe", ("EXTRA",), ["Sous presse"], ["Declared"])


def test_gate_compiles_the_typ_to_a_pdf_that_every_later_stage_reads(stages):
    toml, calls, _ = stages
    gate._run_gate("my.typ", toml)
    typ, pdf = calls["compile"]
    assert typ == "my.typ" and os.path.basename(pdf) == "cv.pdf"
    assert calls["extract"] == (pdf,) and calls["hidden"] == (pdf,)
    assert calls["count_pages"] == (pdf, "poppler")
    assert calls["render"] == ("my.typ", os.path.dirname(pdf))


def test_gate_surname_is_the_last_space_separated_word(stages, tmp_path):
    toml, calls, _ = stages
    with open(toml, "w", encoding="utf-8") as f:
        f.write('[meta]\nname = "Solo"\n')
    gate._run_gate("my.typ", toml)
    assert calls["analyze"][2] == "Solo"


def test_gate_compile_failure_reports_each_message_as_a_failure(stages):
    toml, calls, cfg = stages
    cfg.failed = ["bad one", "bad two"]
    assert gate._run_gate("cv.typ", toml) == (False, [(True, "bad one"), (True, "bad two")], [])
    assert "extract" not in calls


# ---------------------------------------------------------------- gate: result mapping
def test_gate_headings_table_results_come_before_the_checks_and_fail_flags_are_inverted(stages):
    toml, _, cfg = stages
    cfg.headings = [("A", False, "heading table bad")]
    cfg.results = [("A", True, "count ok"), ("C", False, "orphan")]
    ok, msgs, _ = gate._run_gate("cv.typ", toml)
    assert ok is False
    assert msgs == [(True, "heading table bad"), (False, "count ok"), (True, "orphan")]


def test_gate_passes_when_every_check_holds_and_hidden_text_only_warns(stages):
    toml, _, cfg = stages
    cfg.results = [("A", True, "count ok")]
    cfg.hidden = [(None, "warn text")]
    ok, msgs, _ = gate._run_gate("cv.typ", toml)
    assert ok is True and msgs == [(False, "count ok"), (None, "warn text")]


def test_gate_fails_on_a_hidden_text_failure_alone(stages):
    toml, _, cfg = stages
    cfg.results = [("A", True, "count ok")]
    cfg.hidden = [(True, "hidden!")]
    ok, msgs, _ = gate._run_gate("cv.typ", toml)
    assert ok is False and msgs[-1] == (True, "hidden!")


def test_gate_fails_on_a_headings_table_failure_alone(stages):
    toml, _, cfg = stages
    cfg.headings = [("A", False, "x")]
    assert gate._run_gate("cv.typ", toml)[0] is False


# ---------------------------------------------------------------- gate: reported-only lines
def test_gate_reports_pages_and_fill_and_never_fails_on_them(stages):
    toml, calls, _ = stages
    ok, _, reported = gate._run_gate("cv.typ", toml)
    assert ok is True and reported == ["3 page(s)", "last-page fill: fill 80%"]
    assert calls["measure"] == ("p1.png",)


def test_gate_measures_the_last_rendered_page(stages):
    toml, calls, cfg = stages
    cfg.pngs = ["p1.png", "p2.png", "p3.png"]
    gate._run_gate("cv.typ", toml)
    assert calls["measure"] == ("p3.png",)


@pytest.mark.parametrize("cli_pages, noted", [("3", False), (3, False), ("4", True), (None, False), ("", False)])
def test_gate_notes_a_pdfinfo_page_count_only_when_it_differs(stages, cli_pages, noted):
    toml, _, cfg = stages
    cfg.cli_pages = cli_pages
    _, _, reported = gate._run_gate("cv.typ", toml)
    assert (f"note: pdfinfo reports {cli_pages} page(s)" in reported) is noted


def test_gate_without_any_png_fails_with_a_vitae_message_and_no_fill_line(stages):
    toml, calls, cfg = stages
    cfg.pngs = []
    ok, msgs, reported = gate._run_gate("cv.typ", toml)
    assert ok is False and (True, "vitae: no PNG rendered, so the last-page fill is unmeasured") in msgs
    assert reported == ["3 page(s)"] and "measure" not in calls


# ---------------------------------------------------------------- gate: hidden_text_msgs and run_gate
def test_gate_surname_is_cut_on_single_spaces(stages):
    toml, calls, _ = stages
    with open(toml, "w", encoding="utf-8") as f:
        f.write('[meta]\nname = "Ada Doe "\n')
    gate._run_gate("my.typ", toml)
    assert calls["analyze"][2] == ""


def test_hidden_text_msgs_checks_the_given_pdf(monkeypatch):
    seen = []
    monkeypatch.setattr(gate, "check_hidden_text", lambda pdf: seen.append(pdf) or [])
    assert gate.hidden_text_msgs("x.pdf") == [] and seen == ["x.pdf"]


def test_hidden_text_msgs_maps_fail_to_true_and_the_rest_to_none(monkeypatch):
    monkeypatch.setattr(gate, "check_hidden_text", lambda pdf: [(Level.FAIL, "f"), (Level.WARN, "w"), (Level.OK, "o")])
    assert gate.hidden_text_msgs("x.pdf") == [(True, "f"), (None, "w"), (None, "o")]


def test_run_gate_runs_inside_a_memo_scope_and_forwards_the_result(monkeypatch):
    log = []

    @contextlib.contextmanager
    def memo():
        log.append("enter")
        yield
        log.append("exit")

    def inner(typ, toml):
        log.append(("gate", typ, toml))
        return True, [], ["r"]

    monkeypatch.setattr(gate, "run_memo", memo)
    monkeypatch.setattr(gate, "_run_gate", inner)
    assert gate.run_gate("a.typ", "b.toml") == (True, [], ["r"])
    assert log == ["enter", ("gate", "a.typ", "b.toml"), "exit"]


# ---------------------------------------------------------------- cli
@pytest.fixture
def cli_env(tmp_path, monkeypatch):
    typ, toml = tmp_path / "cv.typ", tmp_path / "d.toml"
    typ.write_text("x", encoding="utf-8")
    toml.write_text(TOML, encoding="utf-8")
    state = CliState()

    def fake_gate(t, p):
        state.calls["gate"] = (t, p)
        return state.gate

    def fake_record(t, sources, panel):
        state.calls["record"] = (t, list(sources), panel)
        return state.record

    monkeypatch.setattr(cli, "run_gate", fake_gate)
    monkeypatch.setattr(cli, "check_review_record", fake_record)
    monkeypatch.setattr(cli, "layout_report_line", lambda t: state.layout)

    def run(*args, prog="verify_academic.py"):
        monkeypatch.setattr(sys, "argv", [prog, *args])
        with pytest.raises(SystemExit) as e:
            cli.main()
        return e.value.code

    return str(typ), str(toml), state, run


def test_pass_exits_zero_and_prints_the_pass_line(cli_env, capsys):
    typ, toml, state, run = cli_env
    assert run(typ, toml) == 0
    assert capsys.readouterr().out == "PASS  all five checks hold\n"
    assert state.calls["gate"] == (typ, toml)
    assert state.calls["record"] == (typ, [toml], "academic")


def test_gate_failure_exits_one_after_printing_every_line_with_its_level(cli_env, capsys):
    typ, toml, state, run = cli_env
    state.gate = (False, [(True, "bad"), (None, "meh"), (False, "fine")], ["3 page(s)"])
    assert run(typ, toml) == 1
    assert capsys.readouterr().out == "FAIL  bad\nWARN  meh\nOK    fine\nINFO  3 page(s)\n"
    assert "record" not in state.calls


def test_info_lines_are_printed_on_a_pass_too(cli_env, capsys):
    typ, toml, state, run = cli_env
    state.gate = (True, [(False, "fine")], ["3 page(s)", "last-page fill: 80%"])
    assert run(typ, toml) == 0
    assert capsys.readouterr().out == "OK    fine\nINFO  3 page(s)\nINFO  last-page fill: 80%\nPASS  all five checks hold\n"


def test_record_findings_are_printed_and_the_layout_line_follows_the_pass(cli_env, capsys):
    typ, toml, state, run = cli_env
    state.record = [(Level.INFO, "review ok"), (Level.WARN, "no findings")]
    state.layout = "Layout review: fine"
    assert run(typ, toml) == 0
    assert capsys.readouterr().out == "INFO  review ok\nWARN  no findings\nPASS  all five checks hold\nLayout review: fine\n"


def test_no_layout_line_when_the_record_has_none(cli_env, capsys):
    typ, toml, state, run = cli_env
    state.record = [(Level.INFO, "review ok")]
    assert run(typ, toml) == 0
    assert capsys.readouterr().out.endswith("PASS  all five checks hold\n")


def test_layout_line_is_not_read_without_a_record(cli_env, capsys):
    typ, toml, state, run = cli_env
    state.layout = "Layout review: fine"
    assert run(typ, toml) == 0
    assert "Layout review" not in capsys.readouterr().out


def test_a_failing_review_record_blocks_delivery_with_exit_one(cli_env, capsys):
    typ, toml, state, run = cli_env
    state.record = [(Level.INFO, "i"), (Level.FAIL, "review.md missing")]
    state.layout = "Layout review: fine"
    assert run(typ, toml) == 1
    assert capsys.readouterr().out == (
        "mechanical gates: PASS  all five checks hold\nINFO  i\nFAIL  review.md missing\n"
        "FAIL  not deliverable: the review record is missing or incomplete (step 7)\n")


@pytest.mark.parametrize("position", [0, 1, 2])
def test_rebuild_skips_the_review_record_wherever_the_flag_sits(cli_env, capsys, position):
    typ, toml, state, run = cli_env
    state.record = [(Level.FAIL, "would block")]
    args = [typ, toml]
    args.insert(position, "--rebuild")
    assert run(*args) == 0
    assert capsys.readouterr().out == (
        "PASS  all five checks hold (review record skipped: --rebuild, candidate rebuild)\n")
    assert "record" not in state.calls and state.calls["gate"] == (typ, toml)


@pytest.mark.parametrize("n_paths", [0, 1, 3])
def test_wrong_number_of_paths_is_a_usage_error_with_exit_two(cli_env, capsys, n_paths):
    *_, state, run = cli_env
    assert run(*["a.typ", "b.toml", "c"][:n_paths]) == 2
    captured = capsys.readouterr()
    assert captured.out == "" and captured.err == (
        "usage: verify_academic.py cv.typ data.toml [--rebuild]\n       verify_academic.py --doctor\n")
    assert "gate" not in state.calls


def test_usage_names_the_program_by_its_basename(cli_env, capsys):
    *_, run = cli_env
    assert run(prog="/some/dir/verify_academic.py") == 2
    assert capsys.readouterr().err.startswith("usage: verify_academic.py cv.typ")


@pytest.mark.parametrize("flag", ["-h", "--help"])
def test_help_prints_usage_on_stdout_and_exits_zero(cli_env, capsys, flag):
    *_, run = cli_env
    assert run(flag) == 0
    captured = capsys.readouterr()
    assert captured.out == "usage: verify_academic.py cv.typ data.toml [--rebuild]\n       verify_academic.py --doctor\n"
    assert captured.err == ""


def test_help_ignores_what_follows_it(cli_env, capsys):
    typ, *_, run = cli_env
    assert run("-h", typ) == 0
    assert capsys.readouterr().out.startswith("usage: verify_academic.py")


def test_the_review_layout_line_is_read_for_the_cv_given(cli_env, monkeypatch):
    typ, toml, state, run = cli_env
    seen = []
    state.record = [(Level.INFO, "ok")]
    monkeypatch.setattr(cli, "layout_report_line", seen.append)
    assert run(typ, toml) == 0 and seen == [typ]


def test_help_is_only_a_mode_flag_in_first_position(cli_env, capsys):
    typ, *_, run = cli_env
    assert run(typ, "-h") == 0          # `-h` later is a path (the gate is faked), never the help text
    assert "usage:" not in capsys.readouterr().out


@pytest.mark.parametrize("preflight_ok, have_pdftotext, code, missing", [
    (True, True, 0, False), (False, True, 1, False), (True, False, 1, True), (False, False, 1, True)])
def test_doctor_exit_code_and_pdftotext_notice(cli_env, capsys, monkeypatch, preflight_ok, have_pdftotext, code, missing):
    *_, run = cli_env
    monkeypatch.setattr(cli, "preflight", lambda: PdfCheck(preflight_ok, "poppler"))
    monkeypatch.setattr(cli.shutil, "which", lambda n: "/usr/bin/" + n if have_pdftotext and n == "pdftotext" else None)
    assert run("--doctor") == code
    out = capsys.readouterr().out
    assert ("MISSING  pdftotext (poppler-utils) -- required for the -layout extraction these checks depend on" in out) is missing


def test_doctor_ignores_the_rest_of_the_command_line(cli_env, monkeypatch):
    typ, toml, state, run = cli_env
    monkeypatch.setattr(cli, "preflight", lambda: PdfCheck(True, "poppler"))
    monkeypatch.setattr(cli.shutil, "which", lambda n: "/usr/bin/" + n)
    assert run("--doctor", typ, toml) == 0 and "gate" not in state.calls


def test_run_wraps_main_in_the_timeout_guard_and_the_profiler(monkeypatch):
    seen = []
    monkeypatch.setattr(cli.profiling, "take_flag", lambda: True)
    monkeypatch.setattr(cli.profiling, "run", lambda fn, enabled: seen.append((fn, enabled)))
    monkeypatch.setattr(cli.proc, "guarded", lambda fn: fn())
    cli.run()
    assert seen == [(cli.main, True)]
