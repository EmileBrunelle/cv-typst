"""Checks on what the CV DECLARES through lib.typ arguments: the summary section (`section(.., summary: true)`)
and an expected date (`entry(.., expected: true)` or `expected: "YYYY-MM"`). They read digits only and no word of any language: what a
script cannot know (which section is the summary, which date is a plan) comes from the declaration.

A leaf under verify: no `import verify`.
"""
from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import date

from vitae.core.base import Mark
from vitae.verify.text import figures_in, years_in


def section_text(txt: str, titles: Sequence[str], index: int) -> str | None:
    """The extracted lines of section `index`: from its title line (case-insensitive, whole line) to the title
    line of the NEXT section. None when its title is not found as a line (letterspaced, or drawn as a graphic), and
    None when it is not the last section but the next section's title is not found as a line: its end is unknown,
    and skipping to a later title would take the unfound section for the summary."""
    def first(title: str, start: int) -> int | None:
        want = title.strip().casefold()
        return next((i for i in range(start, len(lines)) if lines[i].strip().casefold() == want), None)

    lines = txt.split("\n")
    begin = first(titles[index], 0)
    if begin is None:
        return None
    if index == len(titles) - 1:
        return "\n".join(lines[begin + 1:])
    end = first(titles[index + 1], begin + 1)          # the IMMEDIATELY next section, never a later one
    return None if end is None else "\n".join(lines[begin + 1:end])


def bullets_outside(section: str, bullets: Sequence[Sequence[str]]) -> list[str]:
    """The text of the bullets (each given as its lines) that are not inside `section`: a bullet whose first line
    is a line of the section's text belongs to it, and is not "another place" for the section's own figures."""
    inside = {" ".join(ln.split()) for ln in section.split("\n")}
    return [" ".join(b) for b in bullets if b and " ".join(b[0].split()) not in inside]


def check_summary_figures(summary: str, bullets: Sequence[str]) -> list[str]:
    """One message per figure of the summary text (years, month+year dates and phones excluded; "1.500" and
    "1,500" read alike; 40% is not 40 and 10-20 is one figure) that a bullet repeats: the summary states a claim once, the bullet is where it is proved."""
    in_bullets = [f for b in bullets for f in figures_in(b)]
    found: dict[str, None] = {}
    for f in figures_in(summary):
        if any(f.same(g) for g in in_bullets):
            found[f.token] = None
    return [f'summary figure "{t}" is repeated in a bullet — keep it in one place: state it in the summary '
            "OR prove it in the bullet, not both" for t in found]


_ISO_MONTH = re.compile(r"([0-9]{4})-([0-9]{2})")


def _declared_month(value: object) -> tuple[int, int] | None:
    """(year, month) of an `expected: "YYYY-MM"` declaration; None when it is not one (month outside 1-12 included)."""
    m = _ISO_MONTH.fullmatch(value) if isinstance(value, str) else None
    return (int(m[1]), int(m[2])) if m and 1 <= int(m[2]) <= 12 else None


def _judge(h: Mark, today: date) -> tuple[str, bool] | None:
    """(message, is_malformed) for an entry declared `expected` that is past-date or malformed; None otherwise."""
    exp = h.get("expected")
    if exp is None or exp is False:
        return None
    if exp is True:
        years = years_in(h.get("dates", ""))
        if years and max(years) < today.year:
            return (f'entry "{h["text"]}" is declared expected but its date ({h.get("dates", "").strip()}) '
                    f"is already past ({today.year}) — if the facts do not say whether it is done, ask the candidate and record the question as `asked:` in review.md; then update it, or drop expected: true once it is done"), False
        return None
    if (month := _declared_month(exp)) is None:
        return f'entry "{h["text"]}": expected: must be true or "YYYY-MM" (got {exp!r})', True
    if month < (today.year, today.month):
        return (f'entry "{h["text"]}" is declared expected {exp} but that month is already past '
                f"({today.year}-{today.month:02d}) — if the facts do not say whether it is done, ask the candidate and record the question as `asked:` in review.md; then update it, or drop expected once it is done"), False
    return None


def _matches(text: str, raw: str) -> bool:
    """Whether the raw `asked:` value `<role> — <question>` starts with the entry text (stripped), ` — `, and a question."""
    prefix = text.strip() + " — "
    return raw.startswith(prefix) and bool(raw[len(prefix):].strip())


def asked_texts(heads: Sequence[Mark], asked: frozenset[str]) -> frozenset[str]:
    """The (stripped) texts of the entries the raw `asked:` values are about. Each value belongs to the LONGEST text
    among the entries declared `expected` that it matches (a role may itself hold ` — `: `Engineer — Acme — q` is about
    `Engineer — Acme`, not `Engineer`); a value matching none is about no entry (stale)."""
    texts = {h["text"].strip() for h in heads if h.get("expected")}
    return frozenset(best for raw in asked if (best := max((t for t in texts if _matches(t, raw)), key=len, default="")))


def check_expected_past(heads: Sequence[Mark], today: date, asked: frozenset[str] = frozenset()) -> list[str]:
    """One message per entry declared `expected` whose date is already past. `expected: "YYYY-MM"` is judged to the
    month (a month before today's month is past, the current month is not). `expected: true` is judged at year level
    only: the latest year of the date text before today's year (the same year is never reported, a month is not read,
    a date text without a year is not judged). Any other declaration is reported as malformed, never a crash. A
    past-date entry that `is_asked` (a question recorded as `asked:` in review.md) is not reported; a malformed
    declaration always is."""
    mine = asked_texts(heads, asked)
    judged = (_judge(h, today) for h in heads)
    return [j[0] for h, j in zip(heads, judged, strict=True) if j and (j[1] or h["text"].strip() not in mine)]


def pending_asked(heads: Sequence[Mark], today: date, asked: frozenset[str]) -> list[str]:
    """The texts of past-date entries (never malformed ones) whose question is recorded as `asked:`."""
    mine = asked_texts(heads, asked)
    return [h["text"] for h in heads if (j := _judge(h, today)) and not j[1] and h["text"].strip() in mine]


def stale_asked(heads: Sequence[Mark], asked: frozenset[str]) -> list[str]:
    """The raw `asked:` values that match no entry with `expected:` set: stale or misspelled."""
    return sorted(raw for raw in asked if not asked_texts(heads, frozenset({raw})))
