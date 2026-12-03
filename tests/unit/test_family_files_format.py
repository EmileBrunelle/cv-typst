"""references/design/families/*.md follow the format in CONTRIBUTING.md ("Family file format")."""
import re
from collections.abc import Callable, Mapping
from functools import cache
from types import MappingProxyType

import pytest
from _paths import ROOT
from vitae.design.tables import FAMILIES

pytestmark = pytest.mark.markdown

DIR = ROOT / "references" / "design" / "families"
HEADER = re.compile(r"^## (\d+)\. (\S+) — .+ · register: \S.*$")
BULLET = re.compile(r"^- \*\*([^*]+)\*\*(:| \(.*\)[.:])?")
CORE = ("Heading device", "Skills block", "Accent role", "Icons", "Header", "Type", "Accents", "Verified")
# Every label in its only legal position; optional ones sit in the slot shown.
ORDER = ("Heading device", "Skills block", "Accent role", "Icons", "List marker", "Header",
         "Family variant", "Section order", "Type", "Accents", "Gabarit", "Verified")


def problems(stem: str, text: str) -> list[str]:
    lines = text.rstrip().splitlines()
    if not lines:
        return ["empty"]
    head = HEADER.match(lines[0]) if lines else None
    out = []
    if not head:
        out.append("header")
    elif head.group(2) != stem:
        out.append("stem")
    bullets = [m for ln in lines if (m := BULLET.match(ln))]
    labels = [m.group(1) for m in bullets]
    if not all(m.group(2) for m in bullets):
        out.append("label punctuation")
    unknown = [x for x in labels if x not in ORDER]
    if unknown:
        out.append(f"unknown {unknown}")
    if labels != [x for x in ORDER if x in labels]:
        out.append("order or duplicate")
    if missing := [x for x in CORE if x not in labels]:
        out.append(f"missing {missing}")
    if not lines[-1].startswith("- Markets:"):
        out.append("Markets bullet last")
    return out


def numbers(files: Mapping[str, str]) -> list[str]:
    return [m.group(1) for t in files.values() if (m := HEADER.match(t.lstrip().split("\n", 1)[0]))]


@cache
def texts() -> Mapping[str, str]:
    # Read-only: the cache is shared by every test, so a test that mutated it would leak into the others.
    return MappingProxyType({p.stem: p.read_text(encoding="utf-8") for p in sorted(DIR.glob("*.md"))})


@pytest.mark.parametrize("stem", sorted(texts()))
def test_family_file_format(stem: str) -> None:
    assert problems(stem, texts()[stem]) == []


def test_numbers_are_unique_and_stems_match_the_roster() -> None:
    nums = numbers(texts())
    assert len(set(nums)) == len(nums)
    assert set(texts()) == set(FAMILIES)


@pytest.mark.parametrize(("label", "mutate"), [
    ("swapped core labels", lambda t: t.replace("- **Type**", "- @@").replace("- **Header**", "- **Type**").replace("- @@", "- **Header**")),
    ("optional out of slot", lambda t: t.replace("- **Verified**", "- **List marker**: x\n- **Verified**", 1)),
    ("unknown label", lambda t: t.replace("- **Icons**", "- **Bogus**: x\n- **Icons**", 1)),
    ("missing core label", lambda t: t.replace("- **Icons**", "- Icons", 1)),
    ("renamed stem", lambda t: t.replace(" swiss-grid ", " swiss-gridx ", 1)),
    ("bad punctuation", lambda t: t.replace("- **Icons**:", "- **Icons** -", 1)),
    ("empty file", lambda t: ""),
    ("no Markets bullet", lambda t: t.rstrip().rsplit("\n", 1)[0] + "\n"),
    ("bad header", lambda t: t.replace("## 1.", "# 1.", 1)),
])
def test_the_checker_rejects_a_broken_file(label: str, mutate: Callable[[str], str]) -> None:
    text = texts()["swiss-grid"]
    assert problems("swiss-grid", mutate(text)) != [], label


def test_the_checker_rejects_a_duplicate_number_and_an_extra_file() -> None:
    files = dict(texts())
    files["extra"] = files["swiss-grid"].replace("swiss-grid", "extra")
    assert len(set(numbers(files))) != len(numbers(files))
    assert set(files) != set(FAMILIES)


def test_trailing_blank_lines_are_ignored() -> None:
    assert problems("swiss-grid", texts()["swiss-grid"] + "\n\n") == []
