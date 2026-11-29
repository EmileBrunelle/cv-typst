"""Checks on declared lib.typ arguments: a summary figure repeated in a bullet, an `expected` date already past."""
from datetime import date
from pathlib import Path

import pytest
from vitae.core.base import BulletLayout, BulletLine, Extent, Mark, Pos
from vitae.core.context import VerifyContext
from vitae.core.level import Level
from vitae.verify.declared import (
    _declared_month,
    bullets_outside,
    check_expected_past,
    check_summary_figures,
    pending_asked,
    section_text,
    stale_asked,
)
from vitae.verify.gates import _expected_past, _has_expected, _has_summary, _summary_figures

TODAY = date(2026, 11, 28)


# ---- summary figures repeated in bullets
def test_figure_in_summary_and_in_a_bullet_is_flagged_once_and_named() -> None:
    w = check_summary_figures("Cut costs by 40% across 12 teams", ["Reduced spend 40% in Q3", "Also 40% again"])
    assert len(w) == 1 and '"40%"' in w[0]


def test_figure_only_in_the_summary_is_silent() -> None:
    assert check_summary_figures("Cut costs by 40%", ["Shipped the billing rewrite"]) == []


def test_years_are_not_figures() -> None:
    assert check_summary_figures("Since 2015, 10 years of work", ["Joined in 2015", "Led 2015-03 migration"]) == []


def test_unit_and_separator_variants_read_alike() -> None:
    assert len(check_summary_figures("Managed $1,500 weekly", ["Budget of $1500 per week"])) == 1
    assert len(check_summary_figures("Saved 50k", ["Saved 50,000 yearly"])) == 1
    assert len(check_summary_figures("1.500 clients", ["1500 clients served"])) == 1


def test_a_unit_symbol_makes_a_different_figure() -> None:
    assert check_summary_figures("Raised 40%", ["Led 40 people"]) == []
    assert check_summary_figures("Raised $5", ["Hired 5 more"]) == []
    assert check_summary_figures("Over 40", ["Won 40+ awards"]) == []
    assert len(check_summary_figures("Raised 40%", ["Up 40% again"])) == 1
    assert len(check_summary_figures("Saved \u20ac50", ["Saved \u20ac50 yearly"])) == 1


def test_a_range_is_one_figure_not_two_endpoints() -> None:
    assert check_summary_figures("10-20 clients", ["Closed 20 deals"]) == []
    assert check_summary_figures("10\u201320 clients", ["Closed 10 deals"]) == []
    w = check_summary_figures("10\u201320 clients", ["Served 10-20 accounts"])
    assert len(w) == 1 and '"10\u201320"' in w[0]


def test_ranges_match_only_on_both_endpoints_and_not_a_single_figure() -> None:
    assert check_summary_figures("10-20 clients", ["Served 10-30 accounts"]) == []
    assert check_summary_figures("Closed 10 deals", ["Served 10-20 accounts"]) == []


def test_year_inside_a_range_is_not_a_figure() -> None:
    assert check_summary_figures("Active 2019\u20132023", ["Shipped in 2019", "Wrapped 2023"]) == []
    assert check_summary_figures("Active 2019-2023", ["Budget 2023 units"]) == []


def test_bare_single_digits_and_phones_are_no_signal() -> None:
    assert check_summary_figures("3 teams, call 514-555-1234", ["3 squads", "Hotline 514-555-1234"]) == []


def test_no_bullets_or_no_summary_figures_is_silent() -> None:
    assert check_summary_figures("Cut costs by 40%", []) == []
    assert check_summary_figures("Seasoned engineer", ["40% faster"]) == []


# ---- bounding the summary in the extraction
TXT = "Jane Roe\nPROFILE\nCut costs 40%\nover two lines\nExperience\nShipped 40%\n"


def test_section_text_runs_to_the_next_title_case_insensitively() -> None:
    assert section_text(TXT, ["Profile", "Experience"], 0) == "Cut costs 40%\nover two lines"
    assert section_text(TXT, ["Profile", "Experience"], 1) == "Shipped 40%\n"


def test_section_text_without_the_title_line_is_none() -> None:
    assert section_text(TXT, ["Summary", "Experience"], 0) is None


def test_unknown_end_of_a_non_last_section_is_silence_not_the_whole_document() -> None:
    assert section_text(TXT, ["Profile", "Nowhere"], 0) is None


def test_the_end_is_the_immediately_next_section_never_a_later_one() -> None:
    txt = "PROFILE\nCut 40%\nEXP E R I E N C E\nShipped 40%\nSkills\nSQL\n"
    assert section_text(txt, ["Profile", "Experience", "Skills"], 0) is None
    assert section_text(txt, ["Profile", "Skills"], 0) == "Cut 40%\nEXP E R I E N C E\nShipped 40%"


def test_the_last_section_runs_to_the_end_of_the_document() -> None:
    assert section_text(TXT, ["Profile", "Experience"], 1) == "Shipped 40%\n"
    assert section_text(TXT, ["Profile"], 0) == "Cut costs 40%\nover two lines\nExperience\nShipped 40%\n"


# ---- expected dates
def head(text: str, dates: str | None = None) -> Mark:
    return {"text": text} if dates is None else {"text": text, "expected": True, "dates": dates}


def month_head(value: bool | str, dates: str = "May 2026") -> Mark:
    return {"text": "B.Sc.", "expected": value, "dates": dates}


def test_expected_year_before_today_is_flagged_and_names_the_entry() -> None:
    w = check_expected_past([head("B.Sc. Physics", "2024 – expected 2025")], TODAY)
    assert len(w) == 1 and "B.Sc. Physics" in w[0] and "2026" in w[0]


def test_expected_year_equal_to_today_is_silent() -> None:
    assert check_expected_past([head("B.Sc.", "2022 – 2026")], TODAY) == []


def test_expected_future_year_is_silent() -> None:
    assert check_expected_past([head("B.Sc.", "2027")], TODAY) == []


def test_undeclared_head_is_never_judged() -> None:
    assert check_expected_past([head("Analyst"), {"text": "Old", "dates": "2001"}], TODAY) == []


def test_latest_year_decides() -> None:
    assert check_expected_past([head("A", "2019 – 2027")], TODAY) == []
    assert len(check_expected_past([head("A", "2027 – 2019 (2025)")], TODAY)) == 0
    assert len(check_expected_past([head("A", "2019 – 2025")], TODAY)) == 1


def test_date_text_without_a_year_is_not_judged() -> None:
    assert check_expected_past([head("A", "soon")], TODAY) == []


def test_iso_month_before_today_is_flagged_and_names_entry_and_month() -> None:
    w = check_expected_past([month_head("2026-05")], TODAY)       # same year: `true` would stay silent
    assert len(w) == 1 and "B.Sc." in w[0] and "2026-05" in w[0] and "2026-11" in w[0]


def test_iso_month_equal_to_today_month_is_silent() -> None:
    assert check_expected_past([month_head("2026-11")], TODAY) == []


def test_iso_month_after_today_is_silent() -> None:
    assert check_expected_past([month_head("2026-12"), month_head("2027-01"), month_head("2030-05")], TODAY) == []


def test_iso_month_judged_across_the_year_boundary() -> None:
    jan = date(2026, 1, 15)
    assert len(check_expected_past([month_head("2025-12")], jan)) == 1
    assert check_expected_past([month_head("2026-01")], jan) == []
    assert check_expected_past([month_head("2026-02")], jan) == []
    assert len(check_expected_past([month_head("2025-12")], date(2026, 12, 31))) == 1
    assert check_expected_past([month_head("2026-12")], date(2026, 12, 31)) == []


def test_iso_month_ignores_the_date_text() -> None:
    assert check_expected_past([month_head("2027-01", "2019")], TODAY) == []
    assert len(check_expected_past([month_head("2026-05", "")], TODAY)) == 1


def test_true_stays_year_level_next_to_iso_heads() -> None:
    got = check_expected_past([head("Y", "May 2026"), head("Z", "2025"), month_head("2026-05")], TODAY)
    assert len(got) == 2 and '"Z"' in got[0] and "B.Sc." in got[1]


def test_undeclared_or_false_head_does_not_stop_the_scan() -> None:
    got = check_expected_past([head("Analyst"), month_head(False), month_head("2026-05")], TODAY)
    assert len(got) == 1 and "2026-05" in got[0]


def test_year_message_shows_the_date_text_trimmed() -> None:
    w = check_expected_past([head("A", "  2024 – expected 2025 ")], TODAY)
    assert "(2024 – expected 2025)" in w[0]


def test_expected_true_without_a_date_text_is_not_judged() -> None:
    h: Mark = {"text": "A", "expected": True}
    assert check_expected_past([h], TODAY) == []


def test_false_declaration_is_not_judged() -> None:
    assert check_expected_past([month_head(False, "2001")], TODAY) == []


def test_malformed_declaration_is_reported_never_a_crash() -> None:
    for bad in ("2026-13", "2026-00", "2026-5", "26-05", "2026/05", "2026-05-01", " 2026-05", "May 2026", "", "true",
                "２０２６-０５"):
        w = check_expected_past([month_head(bad)], TODAY)
        assert len(w) == 1 and 'expected: must be true or "YYYY-MM"' in w[0] and "B.Sc." in w[0], bad


def test_non_string_declaration_is_not_a_month() -> None:
    assert _declared_month(5) is None and _declared_month(None) is None and _declared_month(True) is None
    assert _declared_month("2026-05") == (2026, 5) and _declared_month("0001-12") == (1, 12)


# ---- the gate adapter: summary bounded in the extraction, bullets read from their located lines
def _ctx(summary: bool) -> VerifyContext:
    sec: Mark = {"text": "Profile", "page": 1, "y": 1.0, "summary": True} if summary else {"text": "Profile", "page": 1, "y": 1.0}
    line = BulletLine(1, Extent(0.0, 1.0), 9.0, "Cut spend 40% in Q3")
    layout = BulletLayout([], [], [(Pos(1, 0.0, 0.0), [line])])
    return VerifyContext(typ="", pdf="", txt=TXT, src="", backend=None, secs=[sec, {"text": "Experience"}], bullets=layout)


def test_gate_warns_on_a_declared_summary_figure_found_in_a_bullet() -> None:
    ctx = _ctx(True)
    assert _has_summary(ctx)
    got = _summary_figures(ctx)
    assert len(got) == 1 and got[0][0] is Level.WARN and '"40%"' in got[0][1]


def test_gate_does_not_apply_without_a_declaration() -> None:
    assert not _has_summary(_ctx(False))


def test_bullets_inside_the_summary_do_not_count_as_another_place() -> None:
    ctx = _ctx(True)
    assert bullets_outside("Cut spend 40% in Q3\nmore", [["Cut spend 40% in Q3"], ["Other"]]) == ["Other"]
    inner = VerifyContext(typ="", pdf="", txt="PROFILE\nCut spend 40% in Q3\nExperience\nShipped\n", src="", backend=None,
                          secs=ctx.secs, bullets=ctx.bullets)
    assert _summary_figures(inner) == []          # the only bullet sits inside the summary itself


def test_unbounded_summary_gives_no_flood() -> None:
    ctx = _ctx(True)
    lost = VerifyContext(typ="", pdf="", txt="PROFILE\nCut 40%\nEXP E R I E N C E\nCut spend 40% in Q3\n", src="", backend=None,
                         secs=ctx.secs, bullets=ctx.bullets)
    assert _summary_figures(lost) == []


# ---- the expected-date gate adapter
def _heads_ctx(declared: bool) -> VerifyContext:
    h: Mark = {"text": "B.Sc.", "kind": "entry", "expected": True, "dates": "2024"} if declared else {"text": "B.Sc.", "kind": "entry"}
    return VerifyContext(typ="", pdf="", txt="", src="", backend=None, heads=[h])


def test_expected_gate_warns_through_the_context_with_the_injected_date() -> None:
    ctx = _heads_ctx(True)
    assert _has_expected(ctx)
    got = _expected_past(ctx, TODAY)
    assert len(got) == 1 and got[0][0] is Level.WARN and "B.Sc." in got[0][1]
    assert _expected_past(ctx, date(2024, 6, 1)) == []


def test_expected_gate_judges_an_iso_month_with_the_injected_date() -> None:
    h: Mark = {"text": "B.Sc.", "kind": "entry", "expected": "2026-05", "dates": "May 2026"}
    ctx = VerifyContext(typ="", pdf="", txt="", src="", backend=None, heads=[h])
    assert _has_expected(ctx)
    assert len(_expected_past(ctx, TODAY)) == 1 and _expected_past(ctx, date(2026, 5, 31)) == []


def test_expected_gate_does_not_apply_without_a_declaration() -> None:
    assert not _has_expected(_heads_ctx(False))
    assert not _has_expected(VerifyContext(typ="", pdf="", txt="", src="", backend=None))


# ---- asked: a recorded question to the candidate clears the WARN
def test_asked_role_clears_the_warn_for_that_entry_only() -> None:
    heads: list[Mark] = [month_head("2026-05"), {"text": "M.Sc.", "expected": True, "dates": "2024"}]
    got = check_expected_past(heads, TODAY, frozenset({"B.Sc. — q?"}))
    assert len(got) == 1 and "M.Sc." in got[0]


@pytest.mark.parametrize("role", ["b.sc.", "B.Sc. (Hons)", "B.Sc", "The B.Sc.", ""])
def test_near_miss_role_does_not_clear_the_warn(role: str) -> None:
    assert len(check_expected_past([month_head("2026-05")], TODAY, frozenset({f"{role} — q?"}))) == 1


def test_asked_role_is_compared_after_strip_of_the_head_text() -> None:
    h: Mark = {"text": " B.Sc. ", "expected": "2026-05", "dates": ""}
    assert check_expected_past([h], TODAY, frozenset({"B.Sc. — q?"})) == []


def test_stale_asked_lists_roles_without_an_expected_head() -> None:
    heads: list[Mark] = [month_head("2026-05"), {"text": "Analyst"}, {"text": "Gone", "expected": False}]
    assert stale_asked(heads, frozenset({"B.Sc. — q", "Analyst — q", "Gone — q", "b.sc. — q"})) == ["Analyst — q", "Gone — q", "b.sc. — q"]
    assert stale_asked(heads, frozenset({"B.Sc. — q?"})) == []


def _asked_ctx(tmp_path: Path, record: str | None, heads: list[Mark]) -> VerifyContext:
    typ = tmp_path / "cv.typ"
    typ.write_text("x", encoding="utf-8")
    if record is not None:
        (tmp_path / "review.md").write_text(record, encoding="utf-8")
    return VerifyContext(typ=str(typ), pdf="", txt="", src="", backend=None, heads=heads)


def test_gate_asked_entry_gives_no_warn_but_a_pending_info(tmp_path: Path) -> None:
    ctx = _asked_ctx(tmp_path, "asked: B.Sc. — Did you graduate in May?\n## Findings\n", [month_head("2026-05")])
    got = _expected_past(ctx, TODAY)
    assert [lvl for lvl, _ in got] == [Level.INFO]
    assert 'question about "B.Sc." is pending' in got[0][1] and "open questions" in got[0][1]


def test_gate_asked_entry_not_yet_past_adds_no_note(tmp_path: Path) -> None:
    ctx = _asked_ctx(tmp_path, "asked: B.Sc. — q?\n", [month_head("2026-12")])
    assert _expected_past(ctx, TODAY) == []


def test_gate_near_miss_role_still_warns_and_the_asked_line_is_stale(tmp_path: Path) -> None:
    ctx = _asked_ctx(tmp_path, "asked: b.sc. — q?\n", [month_head("2026-05")])
    got = _expected_past(ctx, TODAY)
    assert [lvl for lvl, _ in got] == [Level.WARN, Level.WARN]
    assert "already past" in got[0][1] and '`asked:` line "b.sc. — q?" matches no entry' in got[1][1]


def test_gate_asked_without_any_expected_entry_is_stale_and_applies(tmp_path: Path) -> None:
    ctx = _asked_ctx(tmp_path, "asked: B.Sc. — q?\n", [{"text": "B.Sc.", "kind": "entry"}])
    assert _has_expected(ctx)
    got = _expected_past(ctx, TODAY)
    assert len(got) == 1 and got[0][0] is Level.WARN and "stale or misspelled" in got[0][1]


def test_gate_without_record_or_asked_behaves_as_before(tmp_path: Path) -> None:
    ctx = _asked_ctx(tmp_path, None, [month_head("2026-05")])
    assert len(_expected_past(ctx, TODAY)) == 1
    assert not _has_expected(_asked_ctx(tmp_path, "runtime: none\n", [{"text": "B.Sc.", "kind": "entry"}]))


def test_malformed_expected_keeps_its_warn_even_when_asked(tmp_path: Path) -> None:
    h = month_head("2026-5")
    assert len(check_expected_past([h], TODAY, frozenset({"B.Sc. — q?"}))) == 1
    ctx = _asked_ctx(tmp_path, "asked: B.Sc. — q?\n", [h])
    got = _expected_past(ctx, TODAY)
    assert [lvl for lvl, _ in got] == [Level.WARN] and 'expected: must be true or "YYYY-MM"' in got[0][1]


def test_role_holding_an_em_dash_matches_its_asked_line(tmp_path: Path) -> None:
    h: Mark = {"text": "Engineer — Acme", "expected": "2026-05", "dates": ""}
    assert check_expected_past([h], TODAY, frozenset({"Engineer — Acme — Still there?"})) == []
    assert len(check_expected_past([h], TODAY, frozenset({"Engineer — Still there?"}))) == 1
    ctx = _asked_ctx(tmp_path, "asked: Engineer — Acme — Still there?\n", [h])
    assert [lvl for lvl, _ in _expected_past(ctx, TODAY)] == [Level.INFO]


def test_question_holding_an_em_dash_still_matches() -> None:
    assert check_expected_past([month_head("2026-05")], TODAY, frozenset({"B.Sc. — Done — or not?"})) == []


def test_role_alone_without_a_question_never_matches() -> None:
    assert len(check_expected_past([month_head("2026-05")], TODAY, frozenset({"B.Sc. — "}))) == 1
    assert len(check_expected_past([month_head("2026-05")], TODAY, frozenset({"B.Sc."}))) == 1


def test_asked_line_belongs_to_the_longest_matching_entry(tmp_path: Path) -> None:
    short: Mark = {"text": "Engineer", "expected": "2026-05", "dates": ""}
    long_: Mark = {"text": "Engineer — Acme", "expected": "2026-05", "dates": ""}
    both = [short, long_]
    got = check_expected_past(both, TODAY, frozenset({"Engineer — Acme — q?"}))
    assert len(got) == 1 and '"Engineer"' in got[0] and "Acme" not in got[0]
    assert pending_asked(both, TODAY, frozenset({"Engineer — Acme — q?"})) == ["Engineer — Acme"]
    got = check_expected_past(both, TODAY, frozenset({"Engineer — q?"}))
    assert len(got) == 1 and '"Engineer — Acme"' in got[0]
    assert pending_asked(both, TODAY, frozenset({"Engineer — q?"})) == ["Engineer"]
    ctx = _asked_ctx(tmp_path, "asked: Engineer — Acme — q?\n", both)
    got = _expected_past(ctx, TODAY)
    assert [lvl for lvl, _ in got] == [Level.WARN, Level.INFO] and "Engineer — Acme" in got[1][1]
    assert stale_asked(both, frozenset({"Engineer — Acme — q?", "Nobody — q"})) == ["Nobody — q"]
