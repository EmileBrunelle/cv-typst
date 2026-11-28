"""verify_academic checks A-E: the exact boundaries (page counts, first page vs later, line counts, year order)."""
import pytest
import vitae.verify.academic.checks as va_checks
import vitae.verify.academic.parse as va_parse
from vitae.verify.academic.spec import Footer, Section


def sec(heading: str, count: int, prefix: int = 0, numbered: bool = False, nondated: bool | None = None) -> Section:
    if nondated is None:
        return {"heading": heading, "count": count, "undated_prefix": prefix, "numbered": numbered}
    return {"heading": heading, "count": count, "undated_prefix": prefix, "numbered": numbered, "nondated": nondated}


def chrono(text: str, sections: list[Section], statuses: tuple[str, ...] | list[str] = (),
           nondated: set[str] | frozenset[str] = frozenset({"REFERENCES"})):
    headings = {s["heading"] for s in sections}
    _, stream, _, _ = va_parse.classify(text, headings, "", statuses, nondated)
    return va_checks.check_counts_and_chrono(stream, sections, headings, statuses, nondated)


def only(results, check_id):
    return [(ok, m) for c, ok, m in results if c == check_id]


# ---------------------------------------------------------------- E: running head
@pytest.mark.parametrize("total", [1, 2])
def test_running_head_is_not_checked_up_to_two_pages(total):
    # the per-page lists are deliberately wrong/empty: up to 2 pages they are never read
    assert va_checks.check_running_head([], [], total) == [
        ("E", True, f"{total} page(s) -- running head/pagination applies beyond 2 pages, not checked")]


def test_running_head_is_checked_from_three_pages():
    footers: list[Footer] = [(1, 3), (2, 3), (3, 3)]
    res = va_checks.check_running_head(footers, [True] * 3, 3)
    assert [r[:2] for r in res] == [("E", True)] * 3
    assert [m.split(":")[0] for _, _, m in res] == ["page 1/3", "page 2/3", "page 3/3"]


def test_running_head_message_names_page_state_and_expected_footer():
    res = va_checks.check_running_head([(1, 3), (3, 3), (3, 3)], [True, False, True], 3)
    assert res[1] == ("E", False, "page 2/3: surname MISSING, footer (3, 3) (expected (2, 3))")
    assert res[0][2] == "page 1/3: surname present, footer (1, 3) (expected (1, 3))"


@pytest.mark.parametrize("footers, surnames, bad", [
    ([(1, 3), (2, 3), (3, 3)], [True, False, True], [1]),      # surname missing on one page only
    ([(1, 3), (2, 3), (3, 3)], [False, False, False], [0, 1, 2]),
    ([(1, 3), (2, 4), (3, 3)], [True] * 3, [1]),                # wrong total
    ([(1, 3), (3, 3), (3, 3)], [True] * 3, [1]),                # wrong page number
    ([(1, 3), (2, 3), None], [True] * 3, [2]),                  # no footer at all
    ([(1, 3), (2, 3), (3, 3)], [True] * 3, []),
])
def test_running_head_fails_exactly_the_bad_pages(footers, surnames, bad):
    res = va_checks.check_running_head(footers, surnames, 3)
    assert [i for i, (_, ok, _) in enumerate(res) if not ok] == bad


def test_running_head_on_a_long_document_numbers_every_page():
    n = 6
    res = va_checks.check_running_head([(i, n) for i in range(1, n + 1)], [True] * n, n)
    assert len(res) == n and all(ok for _, ok, _ in res)


# ---------------------------------------------------------------- D: straddle
HEADS = {"EDUCATION", "TEACHING"}


def test_straddle_never_looks_at_the_first_page():
    assert va_checks.check_no_straddle([["continuation of nothing"]], HEADS) == []
    res = va_checks.check_no_straddle([["continuation"], ["2020  entry"]], HEADS)
    assert res == [("D", True, 'page 2 first content line: "2020  entry"')]


def test_straddle_numbers_pages_from_the_real_index_and_skips_empty_pages():
    res = va_checks.check_no_straddle([["x"], [], ["still the sentence"]], HEADS)
    assert res == [("D", False, 'page 3 first content line: "still the sentence"')]


@pytest.mark.parametrize("line, ok", [
    ("EDUCATION", True),                 # a heading
    ("  TEACHING", True),                # a heading even if indented: matched stripped
    ("2020  Entry", True),               # entry start, flush left
    ("2019-2024  Entry", True),
    ("  2020  Entry", False),            # year but indented: continuation column
    ("the rest of the sentence", False),
    ("OTHER HEADING", False),            # upper case but not in the set
    ("In press  Doe", False),            # status not declared
])
def test_straddle_first_line_must_be_heading_or_flush_entry(line, ok):
    assert va_checks.check_no_straddle([["p1"], [line]], HEADS)[0][1] is ok


def test_straddle_accepts_a_declared_status_start():
    assert va_checks.check_no_straddle([["p1"], ["In press  Doe"]], HEADS, ["In press"])[0][1] is True


def test_straddle_message_is_cut_at_sixty_characters():
    line = "x" * 100
    res = va_checks.check_no_straddle([["p1"], [line]], HEADS)
    assert res[0][2] == f'page 2 first content line: "{"x" * 60}"'


def test_straddle_judges_only_the_first_line_of_each_page():
    res = va_checks.check_no_straddle([["p1"], ["2020  ok", "dangling"], ["dangling"]], HEADS)
    assert [ok for _, ok, _ in res] == [True, False]


# ---------------------------------------------------------------- C: orphan heading
def stream(*rows):
    return [(pi, raw, raw.strip(), start) for pi, raw, start in rows]


def test_orphan_heading_counts_lines_up_to_page_end_and_names_the_need():
    st = stream((0, "EDUCATION", True), (0, "2020 a", True), (0, "2019 b", True))
    assert va_checks.check_no_orphan_heading(st, HEADS, {}) == [
        ("C", True, 'heading "EDUCATION": 2 line(s) follow it on its page (needs >= 2)')]


@pytest.mark.parametrize("declared, following, ok, needs", [
    (None, 1, False, 2), (None, 2, True, 2),    # undeclared: flat 2
    (0, 0, False, 1), (0, 1, True, 1),          # declared 0: a bare heading always fails
    (1, 0, False, 1), (1, 1, True, 1),          # one entry: one line is enough
    (2, 1, False, 2), (2, 2, True, 2),
    (9, 1, False, 2), (9, 2, True, 2),          # capped at 2
])
def test_orphan_heading_required_lines_scale_with_declared_count(declared, following, ok, needs):
    st = stream((0, "EDUCATION", True), *[(0, f"2020 e{i}", True) for i in range(following)])
    counts = {} if declared is None else {"EDUCATION": declared}
    assert va_checks.check_no_orphan_heading(st, HEADS, counts) == [
        ("C", ok, f'heading "EDUCATION": {following} line(s) follow it on its page (needs >= {needs})')]


def test_orphan_heading_ignores_lines_on_the_next_page():
    st = stream((0, "EDUCATION", True), (0, "2020 a", True), (1, "2019 b", True), (1, "2018 c", True))
    assert va_checks.check_no_orphan_heading(st, HEADS, {})[0][1] is False   # only one line on its own page


def test_orphan_heading_stops_at_the_next_heading_and_checks_each():
    st = stream((0, "EDUCATION", True), (0, "TEACHING", True), (0, "2020 a", True), (0, "2019 b", True))
    res = va_checks.check_no_orphan_heading(st, HEADS, {})
    assert [(ok, m.split(":")[0]) for _, ok, m in res] == [(False, 'heading "EDUCATION"'), (True, 'heading "TEACHING"')]


def test_orphan_heading_skips_leading_non_heading_lines():
    st = stream((0, "Dupont CV", False), (0, "intro", False), (0, "EDUCATION", True), (0, "2020 a", True), (0, "2019 b", True))
    res = va_checks.check_no_orphan_heading(st, HEADS, {})
    assert len(res) == 1 and res[0][1] is True


def test_orphan_heading_last_line_of_the_document_fails():
    assert va_checks.check_no_orphan_heading(stream((0, "EDUCATION", True)), HEADS, {})[0][1] is False


# ---------------------------------------------------------------- A: counts and numbering
EDU = sec("EDUCATION", 2)
TEA = sec("TEACHING", 1)


def test_count_round_trip_message_and_pass():
    text = "EDUCATION\n2020  a\n2019  b\n"
    assert only(chrono(text, [EDU]), "A") == [(True, "EDUCATION: declared 2, extracted 2")]


def test_count_mismatch_fails_and_stops_further_checks_of_the_section():
    res = chrono("EDUCATION\n2019  a\n2020  b\n2021  c\n", [EDU])
    assert res == [("A", False, "EDUCATION: declared 2, extracted 3")]


def test_entries_stop_at_the_next_heading():
    text = "EDUCATION\n2020  a\n2019  b\nTEACHING\n2018  c\n"
    res = only(chrono(text, [EDU, TEA]), "A")
    assert res == [(True, "EDUCATION: declared 2, extracted 2"), (True, "TEACHING: declared 1, extracted 1")]


def test_a_repeated_heading_counts_from_its_first_occurrence_only():
    text = "EDUCATION\n2020  a\n2019  b\nTEACHING\n2018  c\nEDUCATION\n"
    res = only(chrono(text, [EDU, TEA]), "A")
    assert res[0] == (True, "EDUCATION: declared 2, extracted 2")


def test_continuation_lines_are_not_entries():
    text = "EDUCATION\n2020  a\n        continuation\n2019  b\n"
    assert only(chrono(text, [EDU]), "A")[0][0] is True


def test_missing_heading_fails_with_the_declaration_hint():
    res = chrono("TEACHING\n2018  c\n", [EDU, TEA])
    assert res[0][:2] == ("A", False)
    assert res[0][2].startswith("EDUCATION: declared 2 but this heading was not found in the PDF text")
    assert "declare it under [headings]" in res[0][2]
    assert [m for c, _, m in res if c == "A" and "TEACHING" in m] == ["TEACHING: declared 1, extracted 1"]


def test_missing_heading_with_zero_declared_is_an_empty_section_not_a_failure():
    res = chrono("TEACHING\n2018  c\n", [sec("EDUCATION", 0), TEA])
    assert res[0] == ("A", True, "EDUCATION: declared 0, extracted 0")


def test_missing_undated_heading_is_counted_not_reported_as_missing():
    res = chrono("EDUCATION\n2020  a\n2019  b\n", [EDU, sec("REFERENCES", 2)])
    assert res[-1] == ("A", False, "REFERENCES: declared 2, extracted 0")


def test_undated_prefix_needs_a_declared_status():
    text = "PUBS\nIn press  Doe\n2020  Doe\n"
    pubs = sec("PUBS", 2, prefix=1)
    msg = "PUBS: undated_prefix is 1 but [meta] entry_status is not declared, so an entry that starts with a word instead of a year cannot be recognised"
    assert (("A", False, msg)) in chrono(text, [pubs])
    assert all(m != msg for _, _, m in chrono(text, [pubs], statuses=["In press"]))


def test_numbering_must_run_down_from_the_declared_count():
    text = "PUBS\n2021  [2] a\n2020  [1] b\n"
    assert only(chrono(text, [sec("PUBS", 2, numbered=True)]), "A")[-1] == (
        True, "PUBS: entry numbers [2, 1] (expected [2, 1])")


@pytest.mark.parametrize("body, nums", [
    ("2021  [1] a\n2020  [2] b\n", [1, 2]),
    ("2021  [2] a\n2020  no number\n", [2, None]),
])
def test_wrong_numbering_fails_with_the_found_and_expected_numbers(body, nums):
    res = only(chrono("PUBS\n" + body, [sec("PUBS", 2, numbered=True)]), "A")
    assert res[-1] == (False, f"PUBS: entry numbers {nums} (expected [2, 1])")


def test_numbering_is_skipped_when_the_section_is_not_numbered_or_empty():
    assert len(only(chrono("PUBS\n2021  [9] a\n", [sec("PUBS", 1)]), "A")) == 1
    assert len(only(chrono("PUBS\nTEACHING\n", [sec("PUBS", 0, numbered=True), TEA]), "A")) == 2


# ---------------------------------------------------------------- B: antechronology
def test_nondated_section_gets_no_check_b():
    res = chrono("REFERENCES\nA. Name\nB. Name\n", [sec("REFERENCES", 2)])
    assert [c for c, _, _ in res] == ["A"]


def test_a_section_flagged_nondated_in_the_spec_skips_b_even_with_a_dated_name():
    res = chrono("EDUCATION\nfirst\nsecond\n", [sec("EDUCATION", 2, nondated=True)], nondated={"EDUCATION"})
    assert [c for c, _, _ in res] == ["A"]


def test_spans_message_uses_the_date_token_not_the_whole_line():
    res = chrono("EDUCATION\n2019-2024  Thesis 2030 abc\n2015  Bachelor\n", [EDU])
    assert only(res, "B") == [(True, "EDUCATION: spans after prefix 0 -> [(2019, 2024), (2015, 2015)]")]


@pytest.mark.parametrize("years, ok", [
    (["2021", "2019"], True),
    (["2020", "2020"], True),                  # equal: not a reversal
    (["2019", "2021"], False),                 # prev.end < next.start
    (["2019-2020", "2021"], False),            # end 2020 < start 2021
    (["2020-2026", "2024"], True),             # overlap of an ongoing role
    (["2019-2021", "2021"], True),             # end == start
    (["2021", "2024-2025"], False),
])
def test_antechronology_boundary(years, ok):
    text = "EDUCATION\n" + "".join(f"{y}  entry\n" for y in years)
    assert only(chrono(text, [sec("EDUCATION", len(years))]), "B")[0][0] is ok


def test_reversal_names_the_first_offending_pair():
    text = "EDUCATION\n2022  a\n2020  b\n2021  c\n2025  d\n"
    ok, msg = only(chrono(text, [sec("EDUCATION", 4)]), "B")[0]
    assert ok is False and msg.endswith("  -- reversal at ((2020, 2020), (2021, 2021))")


def test_undated_prefix_entries_are_not_part_of_the_order():
    text = "PUBS\nIn press  Doe\n2021  a\n2019  b\n"
    res = only(chrono(text, [sec("PUBS", 3, prefix=1)], statuses=["In press"]), "B")
    assert res == [(True, "PUBS: spans after prefix 1 -> [(2021, 2021), (2019, 2019)]")]


def test_an_undated_entry_past_the_prefix_fails_b():
    text = "PUBS\nIn press  Doe\n2021  a\nIn press  Roe\n"
    res = only(chrono(text, [sec("PUBS", 3, prefix=1)], statuses=["In press"]), "B")
    assert res == [(False, "PUBS: an entry past the declared undated_prefix (1) has no year")]


def test_check_b_runs_after_a_for_each_section():
    text = "EDUCATION\n2020  a\n2019  b\nTEACHING\n2018  c\n"
    assert [c for c, _, _ in chrono(text, [EDU, TEA])] == ["A", "B", "A", "B"]


# ---------------------------------------------------------------- analyze
DOC = ("Dupont\nEDUCATION\n2020  a\n2019  b\n"
       "AFFILIATIONS AND LANGUAGES\nUniversité X\nFrançais, English\n"
       "REFERENCES\nA. Name\nB. Name\n")


def test_analyze_runs_the_checks_in_order_and_returns_the_page_count():
    results, pages = va_checks.analyze(DOC, [EDU, sec("REFERENCES", 2)], "Dupont")
    assert pages == 1
    ids = [c for c, _, _ in results]
    assert ids == ["A", "B", "A", "C", "C", "E"]      # counts/chrono per section, then C, (no D on one page), E
    assert only(results, "E")[0][0] is True


def test_analyze_total_pages_counts_form_feeds():
    text = "Dupont\nEDUCATION\n2020  a\n2019  b\n\f" + "Dupont\n2018  c\n\f" + "Dupont\n"
    _, pages = va_checks.analyze(text, [sec("EDUCATION", 3)], "Dupont")
    assert pages == 3


def test_analyze_default_nondated_headings_have_no_chronology():
    results, _ = va_checks.analyze(DOC, [EDU, sec("REFERENCES", 2)], "Dupont")
    assert [m.split(":")[0] for c, _, m in results if c == "B"] == ["EDUCATION"]


def test_analyze_spec_nondated_false_forces_chronology_on_references():
    text = "REFERENCES\n2019  a\n2021  b\n"
    results, _ = va_checks.analyze(text, [sec("REFERENCES", 2, nondated=False)], "Dupont")
    assert only(results, "B")[0][0] is False


def test_analyze_spec_nondated_true_exempts_a_custom_heading():
    text = "TEACHING\nfirst\nsecond\n"
    results, _ = va_checks.analyze(text, [sec("TEACHING", 2, nondated=True)], "Dupont")
    assert only(results, "B") == [] and only(results, "A")[0][0] is True


def test_analyze_extra_headings_are_headings_without_chronology():
    results, _ = va_checks.analyze(DOC, [EDU], "Dupont", ("AFFILIATIONS AND LANGUAGES",))
    assert only(results, "A") == [(True, "EDUCATION: declared 2, extracted 2")]     # the extra heading ends EDUCATION
    assert any('heading "AFFILIATIONS AND LANGUAGES"' in m for _, _, m in only_c(results))


def only_c(results):
    return [r for r in results if r[0] == "C"]


def test_analyze_orphan_check_uses_the_declared_counts():
    text = "EDUCATION\n2020  a\n"
    results, _ = va_checks.analyze(text, [sec("EDUCATION", 1)], "Dupont")
    assert only(results, "C") == [(True, 'heading "EDUCATION": 1 line(s) follow it on its page (needs >= 1)')]


def test_analyze_folds_only_declared_headings_case_insensitively():
    text = "formation\n2020  a\n2019  b\n"
    spec = [sec("Formation", 2)]
    assert only(va_checks.analyze(text, spec, "Dupont", (), (), ["Formation"])[0], "A")[0][0] is True
    assert only(va_checks.analyze(text, spec, "Dupont")[0], "A")[0][0] is False


def test_analyze_passes_statuses_to_every_check():
    text = "Dupont\nPUBS\nIn press  Doe\n2021  a\n"
    results, _ = va_checks.analyze(text, [sec("PUBS", 2, prefix=1)], "Dupont", (), ["In press"])
    assert all(ok for _, ok, _ in results)


# ---------------------------------------------------------------- later sections are judged after an earlier failure
def test_a_count_mismatch_does_not_hide_the_next_section():
    text = "EDUCATION\n2020  a\nTEACHING\n2018  c\n"
    res = chrono(text, [EDU, TEA])
    assert [(c, ok) for c, ok, _ in res] == [("A", False), ("A", True), ("B", True)]


def test_a_missing_heading_does_not_hide_the_next_section():
    res = chrono("TEACHING\n2018  c\n", [EDU, TEA])
    assert [(c, ok) for c, ok, _ in res] == [("A", False), ("A", True), ("B", True)]


def test_an_undated_entry_failure_does_not_hide_the_next_section():
    text = "PUBS\nIn press  Doe\nTEACHING\n2018  c\n"
    res = chrono(text, [sec("PUBS", 1), TEA], statuses=["In press"])
    assert [(c, ok) for c, ok, _ in res] == [("A", True), ("B", False), ("A", True), ("B", True)]


def test_a_nondated_section_does_not_hide_the_next_section():
    text = "REFERENCES\nA. Name\nTEACHING\n2018  c\n"
    res = chrono(text, [sec("REFERENCES", 1), TEA])
    assert [(c, ok) for c, ok, _ in res] == [("A", True), ("A", True), ("B", True)]


def test_a_single_numbered_entry_is_numbered_one():
    res = only(chrono("PUBS\n2021  [1] a\n", [sec("PUBS", 1, numbered=True)]), "A")
    assert res[-1] == (True, "PUBS: entry numbers [1] (expected [1])")


def test_overlapping_ranges_that_end_later_are_not_a_reversal():
    text = "EDUCATION\n2020-2026  a\n2024-2030  b\n"
    assert only(chrono(text, [sec("EDUCATION", 2)]), "B")[0][0] is True


def test_reversal_message_is_the_spans_line_plus_the_pair():
    text = "EDUCATION\n2019  a\n2021  b\n"
    assert only(chrono(text, [sec("EDUCATION", 2)]), "B") == [(
        False, "EDUCATION: spans after prefix 0 -> [(2019, 2019), (2021, 2021)]  -- reversal at ((2019, 2019), (2021, 2021))")]


# ---------------------------------------------------------------- analyze: what it forwards
def test_analyze_spec_default_nondated_references_are_counted_one_line_per_entry():
    results, _ = va_checks.analyze(DOC, [EDU, sec("REFERENCES", 2)], "Dupont")
    assert (True, "REFERENCES: declared 2, extracted 2") in only(results, "A")


def test_analyze_removes_the_running_head_and_reads_the_footers_on_long_documents():
    pages = [f"Dupont\n{body}\n{i} / 3\n" for i, body in enumerate(["EDUCATION\n2020  a\n2019  b", "2018  c", "2017  d"], 1)]
    results, total = va_checks.analyze("\f".join(pages), [sec("EDUCATION", 4)], "Dupont")
    assert total == 3
    assert [ok for c, ok, _ in results if c == "E"] == [True, True, True]
    assert all(ok for _, ok, _ in results)


def test_analyze_straddle_check_gets_the_headings_and_statuses():
    text = "PUBS\nIn press  Doe\n\fTEACHING\n2018  c\n\fIn press  Roe\n"
    results, _ = va_checks.analyze(text, [sec("PUBS", 1), sec("TEACHING", 1)], "Dupont", (), ["In press"])
    assert [ok for c, ok, _ in results if c == "D"] == [True, True]       # page 2 opens on a heading, page 3 on a status
    plain, _ = va_checks.analyze(text, [sec("PUBS", 1), sec("TEACHING", 1)], "Dupont")
    assert [ok for c, ok, _ in plain if c == "D"] == [True, False]
