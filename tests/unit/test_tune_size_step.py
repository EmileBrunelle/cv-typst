"""--tune fill order on an under-full page: body size (inside the family's declared range) before spacing.
The compile/measure probe and preflight are injected; the fake page is `base + 12 * (size - 10.5) + 40 * rhythm`
tall in fill percent, so growing the size and stretching the rhythm both raise the fill."""
from pathlib import Path

import pytest
from vitae.core.env import PdfCheck
from vitae.verify import tune as T
from vitae.verify.typst import doc_body_size, read_par, read_rhythm

pytestmark = pytest.mark.usefixtures("tuner_original_compiles")

BANNER = "// FAMILY: color-band — test\n"
CV = (BANNER + "#let rhythm = 1.000\n#let section(t) = block[#text(size: 13pt)[#t]]\n#set text(size: 10.5pt, lang: \"en\")\n"
      "#set par(leading: 0.600em, spacing: 0.700em)\n#set list(spacing: 0.500em)\nbody\n")


def install(monkeypatch, *, slope=12.0, base=40.0, log=None, breakat=1000.0, unmeasured=False):
    monkeypatch.setattr(T, "preflight", lambda: PdfCheck(True, "pypdf"))

    def probe(typ, candidate, expected, backend):
        assert expected == 1 and backend == "pypdf"                      # the page count and backend are passed through
        Path(typ).write_text(candidate, encoding="utf-8")
        size = doc_body_size(candidate)
        assert size is not None
        r = read_rhythm(candidate) or 1.0
        par = read_par(candidate)
        assert par is not None
        lead = par[0]
        if log is not None:
            log.append((size, r, lead))
        h = base + slope * (size - 10.5) + 40 * r + 20 * lead
        if unmeasured:
            return True, None
        return (True, round(h)) if h <= breakat else (False, None)
    monkeypatch.setattr(T, "_probe_text", probe)


def write(tmp_path, text=CV):
    p = tmp_path / "cv.typ"
    p.write_text(text, encoding="utf-8")
    return p


def test_range_is_the_family_recipe_plus_half_a_point(tmp_path):
    assert T.body_size_range(str(write(tmp_path)), CV) == (10.5, 11.0)
    margin = CV.replace("color-band", "margin-index").replace("10.5pt", "11pt")
    assert T.body_size_range(str(write(tmp_path, margin)), margin) is None    # capped at 11pt: no room above the recipe


def test_no_family_or_no_explicit_size_declares_no_range(tmp_path):
    bare = CV.replace(BANNER, "")
    assert T.body_size_range(str(write(tmp_path, bare)), bare) is None
    nosize = CV.replace('#set text(size: 10.5pt, lang: "en")\n', "")
    assert T.body_size_range(str(write(tmp_path, nosize)), nosize) is None


def test_size_grows_before_any_spacing_and_stops_in_the_window(tmp_path, monkeypatch, capsys):
    p = write(tmp_path)
    log: list[tuple[float, float, float]] = []
    install(monkeypatch, log=log)                    # neutral fill 40+40+12 = 92; 10.75 -> 95
    code, _ = T.tune(str(p), T.FillTarget(1, 94, 96))
    text = p.read_text(encoding="utf-8")
    assert code == 0 and doc_body_size(text) == 10.75
    assert read_rhythm(text) == 1.0 and read_par(text) == (0.6, 0.7)          # spacing untouched
    assert all(r == 1.0 and lead == 0.6 for _, r, lead in log)                # no spacing probe was ever made
    assert "body size 10.75pt" in capsys.readouterr().out


def test_stretched_rhythm_is_brought_back_when_the_size_does_the_work(tmp_path, monkeypatch):
    p = write(tmp_path, CV.replace("rhythm = 1.000", "rhythm = 1.200"))
    install(monkeypatch)
    code, _ = T.tune(str(p), T.FillTarget(1, 94, 96))
    assert code == 0 and read_rhythm(p.read_text(encoding="utf-8")) == 1.0


@pytest.mark.parametrize("base", [30.0, 5.0])
def test_size_never_exceeds_the_family_maximum(tmp_path, monkeypatch, base):
    p = write(tmp_path)
    log: list[tuple[float, float, float]] = []
    install(monkeypatch, base=base, log=log, slope=1.0)     # size alone cannot reach the window
    T.tune(str(p), T.FillTarget(1, 94, 96))
    assert max(s for s, _, _ in log) <= 11.0 + 1e-9
    assert read_par(p.read_text(encoding="utf-8")) == (0.6, 0.7) or doc_body_size(p.read_text(encoding="utf-8")) == 11.0


def test_size_at_its_maximum_then_spacing_takes_over(tmp_path, monkeypatch, capsys):
    p = write(tmp_path)
    log: list[tuple[float, float, float]] = []
    install(monkeypatch, base=36.0, slope=2.0, log=log)     # 10.5 -> 96-... : size 11 gives 77+1=78; rhythm closes the rest
    code, _ = T.tune(str(p), T.FillTarget(1, 94, 96))
    text = p.read_text(encoding="utf-8")
    sizes = [s for s, r, _ in log if r == 1.0]
    assert code == 0 and doc_body_size(text) == 11.0 and (read_rhythm(text) or 1.0) > 1.0
    first_spacing = next(i for i, (_, r, lead) in enumerate(log) if r != 1.0 or lead != 0.6)
    assert all(s == 11.0 for s, _, _ in log[first_spacing:])        # spacing only once the size is spent
    assert 10.75 in sizes and 11.0 in sizes


def test_page_in_range_takes_no_size_step(tmp_path, monkeypatch):
    p = write(tmp_path)
    log: list[tuple[float, float, float]] = []
    install(monkeypatch, base=44.0, log=log)                # neutral fill 96: already in range
    code, _ = T.tune(str(p), T.FillTarget(1, 94, 96))
    assert code == 0 and doc_body_size(p.read_text(encoding="utf-8")) == 10.5
    assert {s for s, _, _ in log} == {10.5}


def test_overfull_page_takes_no_size_step(tmp_path, monkeypatch):
    p = write(tmp_path)
    log: list[tuple[float, float, float]] = []
    install(monkeypatch, base=70.0, log=log)                # neutral fill 122 > 96
    T.tune(str(p), T.FillTarget(1, 94, 96))
    assert {s for s, _, _ in log} == {10.5}


def test_unknown_family_leaves_the_size_alone(tmp_path, monkeypatch):
    p = write(tmp_path, CV.replace(BANNER, ""))
    log: list[tuple[float, float, float]] = []
    install(monkeypatch, log=log)
    T.tune(str(p), T.FillTarget(1, 94, 96))
    assert {s for s, _, _ in log} == {10.5}


def test_nothing_reaches_the_target_restores_the_file_and_proposes_the_lowered_target(tmp_path, monkeypatch, capsys):
    p = write(tmp_path)
    install(monkeypatch, base=0.0, slope=1.0)               # far under even at every cap
    code, footer = T.tune(str(p), T.FillTarget(1, 94, 96))
    out = capsys.readouterr().out
    assert code == 1 and p.read_text(encoding="utf-8") == CV
    assert footer == T.FOOTER_TUNE_UNDER and "UNDER-FILLED" in out
    assert out.index("1) A fact is missing") < out.index("2) ") < out.index("3) Only if the facts are exhausted")
    assert "tried the body size up to 11pt" in out
    assert "never below 60%" in out or "none: under 60%" in out


def test_a_size_that_overshoots_the_window_is_not_kept(tmp_path, monkeypatch):
    p = write(tmp_path)
    log: list[tuple[float, float, float]] = []
    install(monkeypatch, base=33.0, slope=24.0, log=log)    # 10.5 -> 85; 10.75 -> 91 (under); 11 -> 97 (over fmax)
    code, _ = T.tune(str(p), T.FillTarget(1, 94, 96))
    text = p.read_text(encoding="utf-8")
    moved = [s for s, r, lead in log if (r, lead) != (1.0, 0.6)]         # probes that moved the spacing
    assert code == 0 and doc_body_size(text) == 10.75
    assert moved and set(moved) == {10.75}                               # spacing took over at the last size under fmax


def test_a_first_size_that_overshoots_leaves_the_size_alone(tmp_path, monkeypatch):
    p = write(tmp_path)
    log: list[tuple[float, float, float]] = []
    install(monkeypatch, base=40.0, slope=40.0, log=log)    # 10.5 -> 92 (under); 10.75 -> 102 (over)
    T.tune(str(p), T.FillTarget(1, 94, 96))
    assert doc_body_size(p.read_text(encoding="utf-8")) == 10.5 and 11.0 not in {s for s, _, _ in log}


def test_a_size_that_breaks_the_page_count_stops_the_ladder(tmp_path, monkeypatch):
    p = write(tmp_path)
    log: list[tuple[float, float, float]] = []
    install(monkeypatch, base=30.0, slope=40.0, log=log, breakat=88.0)   # 10.5 -> 82; 10.75 -> 92 > 88: page count off
    T.tune(str(p), T.FillTarget(1, 94, 96))
    assert 10.75 in {s for s, _, _ in log} and 11.0 not in {s for s, _, _ in log}
    assert doc_body_size(p.read_text(encoding="utf-8")) == 10.5            # cannot reach 94: restored


def _phase(tmp_path, monkeypatch, *, fmin=94, fmax=96, base=40.0, slope=12.0, breakat=1000.0, unmeasured=False):
    p = write(tmp_path)
    install(monkeypatch, base=base, slope=slope, breakat=breakat, unmeasured=unmeasured)
    return T._size_phase(str(p), CV, T.FillTarget(1, fmin, fmax), "pypdf")


def test_phase_result_carries_size_fill_and_won(tmp_path, monkeypatch, capsys):
    step = _phase(tmp_path, monkeypatch)                                  # neutral 92; 10.75 -> 95: in the window
    assert (step.size, step.fill, step.won) == (10.75, 95, True)
    assert doc_body_size(step.text) == 10.75 and "  body size 10.75pt -> fill 95%\n" in capsys.readouterr().out


def test_phase_without_a_step_returns_the_input_text_and_a_false_won(tmp_path, monkeypatch):
    for base, unmeasured in ((44.0, False), (70.0, False), (40.0, True)):   # in range, over-full, unmeasured at the base
        step = _phase(tmp_path, monkeypatch, base=base, unmeasured=unmeasured)
        assert step == T.SizeStep(CV, None, None, False) and step.won is False


def test_phase_base_exactly_at_fmin_is_in_range(tmp_path, monkeypatch):
    assert _phase(tmp_path, monkeypatch, base=42.0, fmax=99).size is None   # neutral fill 94 == fmin: nothing to add


def test_phase_size_landing_exactly_on_fmax_or_fmin_wins(tmp_path, monkeypatch):
    assert _phase(tmp_path, monkeypatch, base=41.0, slope=12.0, fmin=96, fmax=96).fill == 96    # 10.75 -> 96 == fmin == fmax
    step = _phase(tmp_path, monkeypatch, base=40.0, slope=12.0, fmin=95, fmax=95)               # 92 -> 95
    assert (step.size, step.fill, step.won) == (10.75, 95, True)


def test_phase_overshoot_stops_without_keeping_the_size(tmp_path, monkeypatch, capsys):
    step = _phase(tmp_path, monkeypatch, base=40.0, slope=40.0)             # 10.75 -> 102 > fmax
    assert step == T.SizeStep(CV, None, None, False, 10.75) and "10.75pt -> fill 102%" in capsys.readouterr().out


def test_phase_page_count_off_is_reported(tmp_path, monkeypatch, capsys):
    step = _phase(tmp_path, monkeypatch, base=30.0, slope=40.0, breakat=88.0)
    assert step.size is None and "body size 10.75pt -> page count off" in capsys.readouterr().out


def test_phase_brings_a_stretched_rhythm_back_to_one(tmp_path, monkeypatch):
    install(monkeypatch)
    text = CV.replace("rhythm = 1.000", "rhythm = 1.200")
    step = T._size_phase(str(write(tmp_path, text)), text, T.FillTarget(1, 94, 96), "pypdf")
    assert read_rhythm(step.text) == 1.0


def test_size_note():
    assert T._size_note(None) == "" and T._size_note(11.0) == " / body size 11pt"


def test_under_lines_names_the_fact_first_then_the_lowered_target():
    out = T._under_lines("my cv.typ", T.FillTarget(2, 94, 96), 88, 11.0, 0.98, " --allow-placeholders")
    assert out.startswith("      the page is UNDER-FILLED. 1) A fact is missing")
    assert "or ASK the candidate for it" in out and "never pad or invent" in out
    assert "2) The tuner tried the body size up to 11pt (the family's own range). " in out
    assert "(leading 0.98em at most)" in out and "3) Only if the facts are exhausted: fewer pages" in out
    assert "(88%): `verify.py --tune 'my cv.typ' 2 88 96 --allow-placeholders` (never below 60%)" in out


def test_under_lines_without_a_size_step_and_under_the_floor():
    out = T._under_lines("cv.typ", T.FillTarget(1, 94, 96), 59, None, 1.0, "")
    assert "tried the body size" not in out and "2) Body size, rhythm and leading were tried" in out
    assert "none: under 60% a fact is missing, or fewer pages" in out and "--tune cv.typ 1 59" not in out
    edge = T._under_lines("cv.typ", T.FillTarget(1, 94, 96), 60, None, 1.0, "")
    assert "`verify.py --tune cv.typ 1 60 96` (never below 60%)" in edge


def test_unknown_family_underfill_message_has_no_size_claim(tmp_path, monkeypatch, capsys):
    p = write(tmp_path, CV.replace(BANNER, ""))
    install(monkeypatch, base=0.0, slope=1.0)
    T.tune(str(p), T.FillTarget(1, 94, 96))
    assert "tried the body size" not in capsys.readouterr().out


def test_phase_with_no_declared_range_is_a_plain_no_step(tmp_path, monkeypatch):
    text = CV.replace(BANNER, "")
    install(monkeypatch)
    assert T._size_phase(str(write(tmp_path, text)), text, T.FillTarget(1, 94, 96), "pypdf") == T.SizeStep(text, None, None, False)


def test_phase_unmeasured_fill_at_a_size_step_stops_the_ladder(tmp_path, monkeypatch):
    p = write(tmp_path)
    monkeypatch.setattr(T, "_probe_text", lambda typ, cand, exp, be: (True, 90) if doc_body_size(cand) == 10.5 else (True, None))
    assert T._size_phase(str(p), CV, T.FillTarget(1, 94, 96), "pypdf") == T.SizeStep(CV, None, None, False, 10.75)


def _with_heading(size: str) -> str:
    return CV.replace("size: 13pt", f"size: {size}pt")


@pytest.mark.parametrize("heading, top", [("12.5", 12.5 / 1.15), ("13", 11.0), ("12.1", 12.1 / 1.15), ("12.075", None), ("12", None), ("12.08", 12.08 / 1.15)])
def test_body_cap_keeps_the_heading_at_1_15_times_the_body(tmp_path, heading, top):
    text = _with_heading(heading)
    got = T.body_size_range(str(write(tmp_path, text)), text)
    assert got == (None if top is None else (10.5, pytest.approx(top)))


def test_ladder_stops_where_the_heading_ratio_would_break(tmp_path, monkeypatch):
    text = _with_heading("12.5")                              # cap 10.87: 10.75 allowed, 11 not
    p = write(tmp_path, text)
    log: list[tuple[float, float, float]] = []
    install(monkeypatch, base=33.0, slope=2.0, log=log)       # size alone never reaches the window
    T.tune(str(p), T.FillTarget(1, 94, 96))
    sizes = {s for s, _, _ in log}
    assert 10.75 in sizes and 11.0 not in sizes
    assert all(12.5 / s >= 1.15 - 1e-9 for s in sizes if s > 10.5)


def test_color_band_like_heading_skips_the_size_step(tmp_path, monkeypatch):
    text = _with_heading("12.1")                              # cap 10.52 -> 10.5 + 0.25 would give 12.1/10.75 = 1.126
    p = write(tmp_path, text)
    log: list[tuple[float, float, float]] = []
    install(monkeypatch, log=log)
    T.tune(str(p), T.FillTarget(1, 94, 96))
    assert {s for s, _, _ in log} == {10.5}


def test_exempt_family_is_not_capped_by_its_heading(tmp_path, monkeypatch):
    text = _with_heading("12.1")                              # capped to 10.52 unless the family is declared exempt
    path = str(write(tmp_path, text))
    assert T.body_size_range(path, text) == (10.5, pytest.approx(12.1 / 1.15))
    monkeypatch.setattr(T, "MARGIN_HEADING_FAMILIES", frozenset({"color-band"}))
    assert T.body_size_range(path, text) == (10.5, 11.0)


@pytest.mark.parametrize("section", ["#let section(t) = block[#text(size: 1.2em)[#t]]\n", ""])
def test_unreadable_heading_size_skips_the_size_step(tmp_path, monkeypatch, section):
    text = CV.replace("#let section(t) = block[#text(size: 13pt)[#t]]\n", section)
    path = str(write(tmp_path, text))
    assert T.body_size_range(path, text) is None
    log: list[tuple[float, float, float]] = []
    install(monkeypatch, log=log)
    T.tune(path, T.FillTarget(1, 94, 96))
    assert {s for s, _, _ in log} == {10.5}                   # spacing path only
    monkeypatch.setattr(T, "MARGIN_HEADING_FAMILIES", frozenset({"color-band"}))
    assert T.body_size_range(path, text) == (10.5, 11.0)      # an exempt family needs no heading size


def test_underfill_message_names_the_size_tried_even_when_the_first_step_broke_the_page(tmp_path, monkeypatch, capsys):
    p = write(tmp_path)
    install(monkeypatch, base=30.0, slope=40.0, breakat=88.0)      # 10.75 -> page count off, nothing kept
    code, _ = T.tune(str(p), T.FillTarget(1, 94, 96))
    out = capsys.readouterr().out
    assert code == 1 and "tried the body size up to 10.75pt" in out
