"""verify.gates: the facts-coverage adapter (file read, WARN-only, prefix stripped) and the query notice."""
import os
import stat

import pytest
from vitae.core.context import VerifyContext
from vitae.core.level import Level
from vitae.verify import gates


def _ctx(txt: str, facts: str | None, can_query: bool = True) -> VerifyContext:
    return VerifyContext(typ="x.typ", pdf="x.pdf", txt=txt, src="", backend="pypdf", facts=facts, can_query=can_query)


def _gate(name: str):
    return next(g for g in gates.GATES if g.name == name)


def test_a_figure_missing_from_the_facts_is_a_warn_without_the_old_prefix(tmp_path):
    facts = tmp_path / "facts.md"
    facts.write_text("Analyst at Acme 2020-2022\n", encoding="utf-8")
    out = gates._facts_coverage(_ctx("Analyst at Acme 2020-2022\nGrew sales in 1999\n", str(facts)))
    assert out == [(Level.WARN, 'not in facts file: "1999" — remove it or confirm it with the candidate (rule 1)')]


def test_figures_all_in_the_facts_give_no_finding(tmp_path):
    facts = tmp_path / "facts.md"
    facts.write_text("Analyst 2020 to 2022, 40% growth\n", encoding="utf-8")
    assert gates._facts_coverage(_ctx("Analyst 2020 – 2022\n40% growth\n", str(facts))) == []


def test_every_missing_figure_is_one_warn_in_text_order_and_never_a_fail(tmp_path):
    facts = tmp_path / "facts.md"
    facts.write_text("nothing numeric\n", encoding="utf-8")
    out = gates._facts_coverage(_ctx("Led 2019 launch\nthen 2021 rollout\n", str(facts)))
    assert [lvl for lvl, _ in out] == [Level.WARN, Level.WARN]
    assert ['"2019"' in out[0][1], '"2021"' in out[1][1]] == [True, True]


def test_an_empty_facts_file_flags_the_figures(tmp_path):
    facts = tmp_path / "facts.md"
    facts.write_text("", encoding="utf-8")
    assert len(gates._facts_coverage(_ctx("Since 2015\n", str(facts)))) == 1


def test_a_cv_without_figures_is_silent(tmp_path):
    facts = tmp_path / "facts.md"
    facts.write_text("Analyst 2020\n", encoding="utf-8")
    assert gates._facts_coverage(_ctx("Analyst\nLed a team\n", str(facts))) == []


def test_a_missing_facts_file_is_a_fail_naming_the_path_and_the_reason(tmp_path):
    missing = str(tmp_path / "nope.md")
    [(lvl, msg)] = gates._facts_coverage(_ctx("2020\n", missing))
    assert lvl == Level.FAIL
    assert msg == f"--facts: cannot read {missing} (No such file or directory)"


def test_a_directory_as_facts_is_a_fail_not_a_traceback(tmp_path):
    [(lvl, msg)] = gates._facts_coverage(_ctx("2020\n", str(tmp_path)))
    assert lvl == Level.FAIL and msg.startswith(f"--facts: cannot read {tmp_path} (") and msg.endswith("directory)")


@pytest.mark.skipif(os.name == "nt" or os.geteuid() == 0, reason="needs a permission-denied read")
def test_an_unreadable_facts_file_is_a_fail_with_the_os_reason(tmp_path):
    facts = tmp_path / "facts.md"
    facts.write_text("2020", encoding="utf-8")
    facts.chmod(0)
    try:
        [(lvl, msg)] = gates._facts_coverage(_ctx("2020\n", str(facts)))
    finally:
        facts.chmod(stat.S_IRUSR | stat.S_IWUSR)
    assert lvl == Level.FAIL and msg == f"--facts: cannot read {facts} (Permission denied)"


def test_the_gate_runs_only_when_a_facts_file_was_given():
    g = _gate("facts-coverage")
    assert g.applies(_ctx("", "facts.md")) is True
    assert g.applies(_ctx("", None)) is False
    assert g.applies(_ctx("", "")) is False


def test_the_query_notice_is_a_single_warn_naming_what_was_skipped():
    out = gates._query_notice(_ctx("", None, can_query=False))
    assert len(out) == 1 and out[0][0] == Level.WARN
    msg = out[0][1]
    assert msg.endswith("NOT checked (need the typst CLI or typst-py with query)")
    for gate in ("grouping", "date-adjacency", "duplicate-name", "bullet-runts", "spacing-rhythm", "contact-line"):
        assert gate in msg


def test_the_query_notice_runs_only_without_query_and_comes_first_of_the_layout_gates():
    g = _gate("query-notice")
    assert g.applies(_ctx("", None, can_query=False)) is True
    assert g.applies(_ctx("", None, can_query=True)) is False
    assert gates.LAYOUT_GATES[0] is g
    assert _gate("mark-notes").applies(_ctx("", None, can_query=False)) is False
