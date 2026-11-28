"""verify_academic spec (declared side) and parse (rendered side): defaults, validation messages, classification."""
import pytest
import vitae.verify.academic.parse as va_parse
import vitae.verify.academic.spec as va_spec


def full_counts(**over):
    counts = {"education": 0, "appointments": 0, "honours": 0, "funding": 0, "supervision": 0, "teaching": 0,
              "service": 0, "knowledge_mobilization": 0, "references": 0,
              "publications": {"journal": 0, "conference": 0, "preprint": 0},
              "talks": {"plenary": 0, "invited": 0, "conference": 0, "seminar": 0, "poster": 0}}
    counts.update(over)
    return counts


def by_heading(data):
    return {s["heading"]: s for s in va_spec.build_sections_spec(data)}


# ---------------------------------------------------------------- spec: dget
def test_dget_walks_nested_tables_and_defaults_when_absent():
    d = {"a": {"b": 3}}
    assert va_spec.dget(d, ("a", "b")) == 3
    assert va_spec.dget(d, ("a", "x")) == 0                       # default default
    assert va_spec.dget(d, ("a", "x"), default=None) is None
    assert va_spec.dget(d, ("a", "b", "c"), default="d") == "d"     # a level that is not a table
    assert va_spec.dget(d, (), default="d") == d


# ---------------------------------------------------------------- spec: build_sections_spec
def test_sections_spec_covers_every_section_in_order_with_its_flags():
    secs = va_spec.build_sections_spec({"counts": full_counts(education=2)})
    assert [s["heading"] for s in secs] == [d[0] for d in va_spec.SECTION_DEFS]
    spec = {s["heading"]: s for s in secs}
    assert spec["EDUCATION"] == {"heading": "EDUCATION", "count": 2, "undated_prefix": 0, "numbered": False, "nondated": False}
    assert spec["PUBLICATIONS: JOURNAL ARTICLES"]["numbered"] is True
    assert spec["INVITED TALKS"]["numbered"] is False
    assert [h for h, s in spec.items() if s.get("nondated")] == ["REFERENCES"]


def test_sections_spec_reads_counts_and_prefixes_by_path():
    data = {"counts": full_counts(publications={"journal": 4, "conference": 3, "preprint": 2}, talks={
        "plenary": 1, "invited": 5, "conference": 6, "seminar": 7, "poster": 8}),
        "undated_prefix": {"publications": {"journal": 1, "preprint": 2}, "talks": {"invited": 3}}}
    spec = by_heading(data)
    assert [spec[h]["count"] for h in ("PUBLICATIONS: JOURNAL ARTICLES", "PUBLICATIONS: PEER-REVIEWED CONFERENCE PROCEEDINGS",
                                       "PUBLICATIONS: PREPRINTS", "INVITED PLENARY TALKS", "INVITED TALKS")] == [4, 3, 2, 1, 5]
    assert [spec[h]["undated_prefix"] for h in ("PUBLICATIONS: JOURNAL ARTICLES", "PUBLICATIONS: PEER-REVIEWED CONFERENCE PROCEEDINGS",
                                                "PUBLICATIONS: PREPRINTS", "INVITED TALKS", "CONFERENCE TALKS")] == [1, 0, 2, 3, 0]


def test_sections_spec_a_prefix_on_a_section_without_prefix_path_is_ignored():
    spec = by_heading({"counts": full_counts(), "undated_prefix": {"education": 5}})
    assert spec["EDUCATION"]["undated_prefix"] == 0


def test_sections_spec_zero_is_a_valid_declared_count():
    assert by_heading({"counts": full_counts()})["TEACHING"]["count"] == 0


def test_sections_spec_missing_count_raises_naming_the_path():
    counts = full_counts(publications={"journal": 0, "preprint": 0})
    with pytest.raises(ValueError, match=r"^TOML missing counts\.publications\.conference$"):
        va_spec.build_sections_spec({"counts": counts})


def test_sections_spec_without_a_counts_table_raises_for_the_first_section():
    with pytest.raises(ValueError, match=r"^TOML missing counts\.education$"):
        va_spec.build_sections_spec({})


@pytest.mark.parametrize("bad", ["2", 1.5, True, None])
def test_sections_spec_count_must_be_an_integer(bad):
    counts = full_counts(education=bad)
    if bad is None:
        with pytest.raises(ValueError, match=r"missing counts\.education"):
            va_spec.build_sections_spec({"counts": counts})
        return
    with pytest.raises(ValueError, match=r"^TOML counts\.education must be an integer$"):
        va_spec.build_sections_spec({"counts": counts})


@pytest.mark.parametrize("bad", ["1", 0.5, False])
def test_sections_spec_prefix_must_be_an_integer(bad):
    data: va_spec.Toml = {"counts": full_counts(), "undated_prefix": {"publications": {"journal": bad}}}
    with pytest.raises(ValueError, match=r"^TOML undated_prefix\.publications\.journal must be an integer$"):
        va_spec.build_sections_spec(data)


def test_sections_spec_declared_heading_replaces_the_english_one_unless_blank():
    data = {"counts": full_counts(), "headings": {"education": "Formation", "teaching": "   ", "service": 3,
                                                  "publications": {"journal": "Articles"}}}
    spec = by_heading(data)
    assert "Formation" in spec and "EDUCATION" not in spec
    assert "TEACHING" in spec and "SERVICE AND EVALUATION" in spec          # blank / non-string: English kept
    assert spec["Articles"]["numbered"] is True and spec["Articles"]["count"] == 0


# ---------------------------------------------------------------- spec: check_headings_table
def table(raw):
    return va_spec.check_headings_table({"headings": raw})


def test_headings_table_valid_and_absent_tables_pass():
    assert va_spec.check_headings_table({}) == []
    assert table({"education": "Formation", "affiliations": "Rattachements", "publications": {"journal": "Articles"}}) == []
    assert table({"publications": {}}) == []


def test_headings_table_must_be_a_table():
    assert table("x") == [("A", False, "[headings] must be a table")]


def test_headings_table_unknown_key_lists_the_known_ones():
    ((cid, ok, msg),) = table({"hobbies": "Loisirs"})
    assert (cid, ok) == ("A", False)
    assert msg.startswith("[headings] hobbies: not a section of [counts] (known: ")
    known = [".".join(c) for c in sorted({d[1] for d in va_spec.SECTION_DEFS} | {("affiliations",)})]
    assert msg.endswith(f"(known: {', '.join(known)})")


def test_headings_table_nested_unknown_key_is_named_with_its_path():
    res = table({"education": {"x": "y"}})
    assert [m.split(":")[0] for _, _, m in res] == ["[headings] education.x"]


@pytest.mark.parametrize("val", ["", "  ", 3])
def test_headings_table_value_must_be_a_non_empty_string(val):
    assert table({"education": val}) == [("A", False, "[headings] education: must be a non-empty string")]


def test_headings_table_reports_every_bad_key_not_just_the_first():
    res = table({"publications": "Articles", "hobbies": "Loisirs", "education": ""})
    assert sorted(m.split(":")[0] for _, _, m in res) == ["[headings] education", "[headings] hobbies", "[headings] publications"]


def test_headings_table_string_where_a_table_belongs_is_reported_once():
    assert table({"publications": "Articles"}) == [
        ("A", False, "[headings] publications: expects a table of subsections, not a string")]


# ---------------------------------------------------------------- spec: printed_headings / declared_statuses
def test_printed_headings_defaults_to_the_english_affiliations_heading():
    assert va_spec.printed_headings({}) == (va_spec.EXTRA_HEADINGS, [])
    assert va_spec.printed_headings({"headings": "oops"}) == (va_spec.EXTRA_HEADINGS, [])


def test_printed_headings_lists_declared_strings_and_the_custom_affiliations():
    extra, declared = va_spec.printed_headings({"headings": {
        "education": "Formation", "affiliations": "Rattachements", "teaching": " ", "service": 4,
        "publications": {"journal": "Articles"}}})
    assert extra == ("Rattachements",)
    assert sorted(declared) == ["Articles", "Formation", "Rattachements"]


@pytest.mark.parametrize("aff", ["", "  ", 5])
def test_printed_headings_blank_affiliations_falls_back_to_english(aff):
    assert va_spec.printed_headings({"headings": {"affiliations": aff}})[0] == va_spec.EXTRA_HEADINGS


def test_declared_statuses_absent_or_malformed_meta_means_years_only():
    assert va_spec.declared_statuses({}) == []
    assert va_spec.declared_statuses({"meta": "x"}) == []
    assert va_spec.declared_statuses({"meta": {"name": "A"}}) == []


def test_declared_statuses_returns_the_declared_words():
    assert va_spec.declared_statuses({"meta": {"entry_status": ["Sous presse", "Soumis"]}}) == ["Sous presse", "Soumis"]
    assert va_spec.declared_statuses({"meta": {"entry_status": []}}) == []


@pytest.mark.parametrize("raw", ["Sous presse", [1], ["ok", 2], 3])
def test_declared_statuses_must_be_a_list_of_strings(raw):
    with pytest.raises(ValueError, match=r"^\[meta\] entry_status must be a list of strings$"):
        va_spec.declared_statuses({"meta": {"entry_status": raw}})


# ---------------------------------------------------------------- parse: entry_start_re / parse_span
@pytest.mark.parametrize("line, token", [
    ("2019-2024  Thesis", "2019-2024"),
    ("2021 Thesis", "2021"),
    ("2019-24  Thesis", "2019"),          # only a full second year extends the range
])
def test_entry_start_token_is_the_year_or_range(line, token):
    m = va_parse.entry_start_re().match(line)
    assert m and m.group(0) == token


@pytest.mark.parametrize("line", ["20190  x", "201  x", "x 2019", " 2019 x", "2019a x"])
def test_entry_start_rejects_non_year_starts(line):
    assert va_parse.entry_start_re().match(line) is None


def test_entry_start_prefers_the_longest_declared_status():
    m = va_parse.entry_start_re(["In press", "In press accepted"]).match("In press accepted  Doe")
    assert m and m.group(0) == "In press accepted"


def test_entry_start_ignores_blank_statuses():
    rx = va_parse.entry_start_re(["", "  "])
    assert rx.match("2020 x") and rx.match("  x") is None and rx.match(" ") is None


@pytest.mark.parametrize("token, span", [
    ("2025", (2025, 2025)), ("2019-2024", (2019, 2024)), ("2024-2019", (2019, 2024)), ("forthcoming", None), ("", None)])
def test_parse_span(token, span):
    assert va_parse.parse_span(token) == span


# ---------------------------------------------------------------- parse: pages and classify
@pytest.mark.parametrize("text, pages", [
    ("a\fb", ["a", "b"]),
    ("a\fb\f", ["a", "b"]),            # the trailing form feed ends the last page, it does not open another
    ("a\fb\f\n  \n", ["a", "b"]),      # blank tail
    ("a\f\fb", ["a", "", "b"]),        # a blank page in the middle stays
    ("", []),
    ("only", ["only"]),
])
def test_parse_pages(text, pages):
    assert va_parse.parse_pages(text) == pages


def test_classify_strips_running_head_and_footer_and_records_them_per_page():
    text = "Dupont\nEDUCATION\n2020  a\n  3 / 5  \n\f2019  b\n"
    pages, _, footers, surnames = va_parse.classify(text, {"EDUCATION"}, "Dupont")
    assert pages == [["EDUCATION", "2020  a"], ["2019  b"]]
    assert footers == [(3, 5), None]
    assert surnames == [True, False]


def test_classify_running_head_is_the_exact_surname_line_only():
    _, _, _, surnames = va_parse.classify("Dupont, J.\nEDUCATION\n", {"EDUCATION"}, "Dupont")
    assert surnames == [False]
    pages, _, _, _ = va_parse.classify("Dupont\nEDUCATION\n", {"EDUCATION"}, "")
    assert pages == [["Dupont", "EDUCATION"]]          # no surname declared: nothing is a running head


def test_classify_stream_flags_headings_and_flush_year_lines_as_starts():
    text = "intro\nEDUCATION\n2020  a\n   2019  indented\ncontinued\n"
    _, stream, _, _ = va_parse.classify(text, {"EDUCATION"}, "X")
    assert [(pi, s, start) for pi, _, s, start in stream] == [
        (0, "intro", False), (0, "EDUCATION", True), (0, "2020  a", True), (0, "2019  indented", False), (0, "continued", False)]


def test_classify_a_year_line_before_any_heading_is_still_an_entry_start():
    _, stream, _, _ = va_parse.classify("2020  a\n", {"EDUCATION"}, "X")
    assert stream[0][3] is True


def test_classify_nondated_sections_make_every_line_an_entry():
    text = "REFERENCES\nA. Name\n   B. Name\nEDUCATION\nword\n"
    _, stream, _, _ = va_parse.classify(text, {"REFERENCES", "EDUCATION"}, "X", nondated={"REFERENCES"})
    assert [start for *_, start in stream] == [True, True, True, True, False]


def test_classify_current_heading_carries_across_pages_and_pages_are_indexed():
    text = "EDUCATION\n2020  a\n\fplain\n\fREFERENCES\n"
    _, stream, _, _ = va_parse.classify(text, {"EDUCATION", "REFERENCES"}, "X")
    assert [(pi, s) for pi, _, s, _ in stream] == [(0, "EDUCATION"), (0, "2020  a"), (1, "plain"), (2, "REFERENCES")]
    assert [start for *_, start in stream] == [True, True, False, True]


def test_classify_declared_status_starts_an_entry():
    _, stream, _, _ = va_parse.classify("PUBS\nIn press  Doe\nSubmitted  Roe\n", {"PUBS"}, "X", ["In press"])
    assert [start for *_, start in stream] == [True, True, False]


def test_classify_keeps_reading_after_a_blank_line_a_running_head_or_a_footer():
    text = "EDUCATION\n\n2020  a\nDupont\n2019  b\n 1 / 2 \n2018  c\n"
    pages, _, footers, surnames = va_parse.classify(text, {"EDUCATION"}, "Dupont")
    assert pages == [["EDUCATION", "2020  a", "2019  b", "2018  c"]] and footers == [(1, 2)] and surnames == [True]


def test_classify_a_footer_shaped_line_is_never_content():
    pages, _, footers, _ = va_parse.classify("EDUCATION\n1/1\n", {"EDUCATION"}, "X")
    assert pages == [["EDUCATION"]] and footers == [(1, 1)]


# ---------------------------------------------------------------- parse: canonical_headings / extract_layout_text
def test_canonical_headings_rewrites_only_declared_headings_up_to_case():
    text = "  formation  \nTeaching\n2020 formation\n"
    assert va_parse.canonical_headings(text, {"Formation"}) == "Formation\nTeaching\n2020 formation\n"
    assert va_parse.canonical_headings(text, set()) == text


def test_extract_layout_text_runs_pdftotext_layout_and_returns_stdout(monkeypatch):
    calls = []

    class Done:
        stdout = "text"

    def fake_run(cmd, timeout):
        calls.append((cmd, timeout))
        return Done()

    monkeypatch.setattr(va_parse.shutil, "which", lambda name: "/usr/bin/pdftotext" if name == "pdftotext" else None)
    monkeypatch.setattr(va_parse.proc, "run", fake_run)
    assert va_parse.extract_layout_text("cv.pdf") == "text"
    assert calls == [(["pdftotext", "-layout", "cv.pdf", "-"], va_parse.proc.POPPLER_S)]


def test_extract_layout_text_without_pdftotext_says_what_is_missing(monkeypatch):
    monkeypatch.setattr(va_parse.shutil, "which", lambda name: None)
    with pytest.raises(RuntimeError, match=r"pdftotext \(poppler-utils\) is required for the -layout column structure"):
        va_parse.extract_layout_text("cv.pdf")
