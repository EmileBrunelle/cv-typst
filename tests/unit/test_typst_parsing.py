"""verify.typst: parsing of Typst source (`spacing:` argument, document body size)."""
import pytest
from vitae.verify.typst import _spacing_arg, body_size_span, doc_body_size, heading_size, write_body_size


@pytest.mark.parametrize("args, found, groups", [
    ("spacing: 0.5em", True, ("0.5", "em")),
    ("leading: 1em, spacing: 2pt", True, ("2", "pt")),
    ("spacing:\n 3em", True, ("3", "em")),
    ("spacing: auto", True, None),          # found but non-numeric
    ("box(spacing: 1pt)", False, None),     # nested call's own argument
    ("leading: 1em", False, None),
    ("", False, None),
])
def test_spacing_arg(args, found, groups):
    ok, m = _spacing_arg(args)
    assert ok is found
    assert (m.groups() if m else None) == groups


@pytest.mark.parametrize("text, expected", [
    ("#set text(size: 10pt)\n#set par(leading: 0.5em)\nBody", 10.0),
    ("#set text(size: 9.5pt)\n#set text(size: 12pt)\nx", 12.0),     # the last one wins
    ("Just body", None),
    ("", None),
])
def test_doc_body_size(text, expected):
    assert doc_body_size(text) == expected


@pytest.mark.parametrize("size, shown", [(10.5, "10.5"), (11.0, "11"), (10.75, "10.75"), (10.0, "10"), (10.125, "10.12")])
def test_write_body_size_formats_the_number(size, shown):
    out = write_body_size('#set text(font: "A", size: 10pt, lang: "en")\nBody\n', size)
    assert out == f'#set text(font: "A", size: {shown}pt, lang: "en")\nBody\n'


def test_write_body_size_edits_only_the_last_top_level_body_size():
    text = ("#set text(size: 9pt)\n#let h(b) = [\n#set text(size: 20pt)\n b]\n"
            "#set text(size: 10.5pt)\n#set par(leading: 1em)\nBody\n#set text(size: 30pt)\n")
    out = write_body_size(text, 11.0)
    assert out == text.replace("size: 10.5pt", "size: 11pt")
    assert doc_body_size(out) == 11.0


@pytest.mark.parametrize("text", ["No set rule\n", "#set text(font: \"A\")\nBody\n", "// #set text(size: 10pt)\nBody\n", ""])
def test_write_body_size_without_an_explicit_size_is_identity(text):
    assert body_size_span(text) is None and write_body_size(text, 11.0) == text


def test_write_body_size_leaves_crlf_and_the_rest_byte_exact():
    text = "#set text(size: 10pt)\r\n#set par(leading: 0.6em)\r\nBody\r\n"
    assert write_body_size(text, 10.75) == text.replace("10pt", "10.75pt")


def test_body_size_span_ignores_nested_scopes_and_reads_nested_parens():
    text = ('#set text(font: ("A", "B"), size: 10pt, lang: "en")\n'
            "#let h(b) = {\n#set text(size: 20pt)\n b}\n#set par(leading: 1em)\nBody\n")
    span = body_size_span(text)
    assert span is not None and text[span[0]:span[1]] == "10"
    multi = '#set text(\n  font: ("A"),\n  size: 9.5pt,\n)\nBody\n'
    span = body_size_span(multi)
    assert span is not None and multi[span[0]:span[1]] == "9.5"


def test_body_size_span_at_the_edges_of_the_text():
    assert write_body_size("#set text(size: 10pt)", 11.0) == "#set text(size: 11pt)"            # no trailing newline
    assert write_body_size("\n#set text(size: 10pt)\nBody\n", 11.0) == "\n#set text(size: 11pt)\nBody\n"
    assert write_body_size('#set text(size: 10pt)\n#let f(b) = {\nb\n}\nBody', 12.0).startswith("#set text(size: 12pt)")


def test_body_size_span_stops_at_the_first_body_line():
    text = "#set text(size: 10pt)\nBody\n#set text(size: 12pt)\n"
    assert write_body_size(text, 11.0) == "#set text(size: 11pt)\nBody\n#set text(size: 12pt)\n"


@pytest.mark.parametrize("text, want", [
    ("#let section(t) = block[\n  #text(size: 12.1pt)[#t]\n  #text(size: 9pt)[x]\n]\n#let other = text(size: 5pt)[]\nBody", 9.0),
    ("#let section(t, body) = block[#text(size: 13pt)[#t]]", 13.0),
    ("#let section(t) = block[#t]\n#let x = text(size: 5pt)[]\n", None),
    ("#text(size: 12pt)[no section device]\n", None),
    ("// #let section(t) = text(size: 12pt)[]\n", None),
    ("  #let section(t) = text(size: 5pt)[]\n#let section(t) = text(size: 13pt)[]\n", 13.0),     # column 0 only
])
def test_heading_size_reads_the_section_definition_only(text, want):
    assert heading_size(text) == want
