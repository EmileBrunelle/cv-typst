"""The standard one-file gate refuses an academic CV (exit 2, one redirect line) instead of judging a genre it is not
calibrated for. Mutation-checked: removing `refuse_academic` from `check_cv` or from `--tune` fails these tests."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from vitae.verify import cli as verify_cli

ACADEMIC = "// vitae-academic: v1\n#set page(paper: \"a4\")\nHello\n"
RESUME = "#set page(paper: \"a4\")\nHello\n"


def _run(monkeypatch: pytest.MonkeyPatch, argv: list[str]) -> tuple[int, str | None]:
    monkeypatch.setattr(sys, "argv", ["verify.py", *argv])
    return verify_cli.main()


@pytest.fixture(autouse=True)
def no_compile(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*a: object, **k: object) -> None:
        raise AssertionError("the gate started work on an academic CV")
    monkeypatch.setattr("vitae.verify.cv.preflight", boom, raising=False)
    monkeypatch.setattr("vitae.verify.tune.tune", boom, raising=False)


@pytest.mark.parametrize("argv", [["{f}", "2"], ["--tune", "{f}", "2", "90", "95"]], ids=["gate", "tune"])
def test_text_mode_redirects_with_exit_2(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
                                         tmp_path: Path, argv: list[str]) -> None:
    f = tmp_path / "cv.typ"
    f.write_text(ACADEMIC, encoding="utf-8")
    with pytest.raises(SystemExit) as e:
        _run(monkeypatch, [a.replace("{f}", str(f)) for a in argv])
    cap = capsys.readouterr()
    assert e.value.code == 2
    assert cap.out == ""
    assert len(cap.err.strip().splitlines()) == 1
    assert f"{f}: academic CV" in cap.err and "scripts/verify_academic.py" in cap.err


def test_json_mode_emits_error_object(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
                                      tmp_path: Path) -> None:
    f = tmp_path / "cv.typ"
    f.write_text(ACADEMIC, encoding="utf-8")
    rc, footer = _run(monkeypatch, [str(f), "2", "--json"])
    obj = json.loads(capsys.readouterr().out)
    assert (rc, footer) == (2, None)
    assert obj["verdict"] == "ERROR" and obj["exit_code"] == 2
    assert "academic CV" in obj["error"] and "verify_academic.py" in obj["error"]


def test_normal_resume_is_not_refused(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    from vitae.verify.cv import refuse_academic
    f = tmp_path / "cv.typ"
    f.write_text(RESUME, encoding="utf-8")
    assert refuse_academic(str(f)) is None     # returns: no SystemExit ...
    out = capsys.readouterr()
    assert (out.out, out.err) == ("", "")      # ... and no redirect line


def test_an_academic_cv_is_refused_with_the_redirect_line(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    """The refusing counterpart of the test above: the same call, an academic file, exit 2 and one stderr line."""
    from vitae.verify.cv import refuse_academic
    f = tmp_path / "cv.typ"
    f.write_text(ACADEMIC, encoding="utf-8")
    with pytest.raises(SystemExit) as e:
        refuse_academic(str(f))
    assert e.value.code == 2
    err = capsys.readouterr().err
    assert err.count("\n") == 1 and "verify_academic.py" in err
