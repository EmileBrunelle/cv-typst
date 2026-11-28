"""core.md: section headings are at least HEADING_BODY_RATIO x the body size. The heading is read from the template's
`#let section(`, the body from the family's declared `page.body`, so the recipe cannot contradict the rule that
the gate's WARN and the tuner's size cap rely on."""
import pytest
from _paths import ROOT
from vitae.core.base import HEADING_BODY_RATIO
from vitae.design.tables import FAMILIES
from vitae.verify.typst import heading_size

# margin-index sets its title at 10.5pt in a 2.5cm margin column, under its 11pt body: 12.7pt (1.15x) wraps the
# column's words (measured: the placeholder "[Target-field]" breaks mid-word), so the recipe needs an owner decision on
# the column width. Listed so the test fails the day it is fixed and the entry must go.
KNOWN_BELOW = {"margin-index"}
TEMPLATES = sorted((ROOT / "templates" / "families").glob("*/*.typ"))


def test_every_family_template_was_found():
    assert len({p.parent.name for p in TEMPLATES}) == 14


def test_known_exceptions_are_still_exceptions():
    for fam in KNOWN_BELOW:
        text = (ROOT / "templates" / "families" / fam / "resume.typ").read_text(encoding="utf-8")
        heading = heading_size(text)
        assert heading is not None and heading / float(FAMILIES[fam]["page"]["body"].removesuffix("pt")) < HEADING_BODY_RATIO


@pytest.mark.parametrize("path", [p for p in TEMPLATES if p.parent.name not in KNOWN_BELOW], ids=lambda p: f"{p.parent.name}/{p.name}")
def test_heading_is_at_least_1_15_times_the_body(path):
    text = path.read_text(encoding="utf-8")
    heading, body = heading_size(text), float(FAMILIES[path.parent.name]["page"]["body"].removesuffix("pt"))
    assert heading is not None
    assert heading / body >= HEADING_BODY_RATIO - 1e-9, f"{heading}pt heading over {body}pt body"
