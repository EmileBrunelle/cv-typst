"""One binary gate for the companion guide (references/companion-guide.md): no orphan heading.

A guide is a multi-page document, not a CV: verify.py's fill/separation/ink thresholds mean nothing on it. The one
objective rule is "a section heading never sits alone at the bottom of a page": on every page but the last, the last
text line of the render must not be a heading of the source. The headings come from `query(heading)` on the .typ
(any level, any language); the lines from the compiled PDF, a running footer (a line that closes several pages up to
its digits, the page number) set aside. No word list: a heading is recognised by being one in the source.

Usage:
    verify_guide.py guide.typ

Exit codes: 0 PASS, 1 FAIL, 2 usage error.

Run as a CLI step of the skill's guide workflow (references/companion-guide.md), never imported by verify.py.
"""
from __future__ import annotations

import argparse
import os
import sys
import tempfile
from collections import Counter
from collections.abc import Sequence
from typing import NoReturn

from vitae.core import limits, proc
from vitae.core.base import Mark
from vitae.core.env import preflight
from vitae.verify.groups.query import HEADING_SELECTOR, typst_query
from vitae.verify.pdf import compile_or_messages, ensure_icons, extract_text
from vitae.verify.source import norm_heading

_TAIL = 3            # lines of a page's end looked at: a heading wraps over a few lines, a footer takes one or two
_NO_DIGITS = str.maketrans("", "", "0123456789")


def _lines(page: str) -> list[str]:
    return [ln.strip() for ln in page.splitlines() if ln.strip()]


def _key(line: str) -> str:
    """A line's identity up to its digits: the page number of a running footer changes, nothing else does."""
    return norm_heading(line).translate(_NO_DIGITS).strip()


def _shown(h: Mark) -> list[str]:
    """What the render can show of a heading: its text with Typst's own numbering ahead when it has one, else the
    bare text (a numbering is declared data of the query, never guessed from the line)."""
    body, num = norm_heading(h["text"]), h.get("num")
    num = num if isinstance(num, str) else None
    return [f"{norm_heading(num)} {body}".strip(), body] if num else [body]


def _running(pages: Sequence[list[str]], own: Sequence[set[str]]) -> set[str]:
    """The footer keys: lines that end every page but at most one (a cover without it), up to their digits (empty
    key: the bare page number). A line whose text is a heading of the page it ends is never one."""
    count: Counter[str] = Counter()
    for lines, mine in zip(pages, own):
        count.update({_key(ln) for ln in lines[-_TAIL:] if norm_heading(ln) not in mine})
    need = max(2, len(pages) - 1)
    return {k for k, n in count.items() if n >= need}


def orphan_headings(pages: Sequence[str], headings: Sequence[Mark]) -> list[str]:
    """A message per page (the last one excepted) whose last text line is a heading that the source places on that
    page. `pages` are the extracted page texts, `headings` the native headings with their page. A heading wrapped
    over several lines counts when its lines are exactly the page's last ones.

    Unlike academic check C (a heading needs >= 2 declared lines under it on its page, over a per-line stream of a
    declared entry list), this reads any guide: only the page's last line is tested, headings come from the source."""
    unmeasurable = [f'heading "{h["text"]}": number not measurable (numbering function returns complex content)'
                    for h in headings if h.get("numbered") is True and not isinstance(h.get("num"), str)]
    if unmeasurable:
        return unmeasurable
    per_page = [_lines(p) for p in pages]
    shown = [{t: h["text"] for h in headings if h.get("page") == n for t in _shown(h)}
             for n in range(1, len(per_page) + 1)]
    running = _running(per_page, [set(m) for m in shown])
    out: list[str] = []
    for number, lines in enumerate(per_page[:-1], 1):
        mine = shown[number - 1]
        body = [ln for ln in lines if _key(ln) not in running or norm_heading(ln) in mine]
        for take in range(1, min(_TAIL, len(body)) + 1):
            tail = " ".join(norm_heading(ln) for ln in body[-take:])
            if tail in mine:
                out.append(f'heading "{mine[tail]}" is alone at the bottom of page {number}: '
                           'nothing of its section follows it on that page')
                break
    return out


def check_guide(typ: str) -> tuple[bool, list[tuple[bool, str]]]:
    """(ok, messages): (is_fail, text) pairs, is_fail False for an informational OK line."""
    pf = preflight()
    if not pf.ok:
        return False, [(True, "missing dependency — see --doctor output above")]
    if pf.backend not in ("poppler", "pdfium"):
        return False, [(True, "orphan headings cannot be measured: no page-faithful text backend "
                              "(install poppler or pypdfium2); an unmeasured rule is never a pass")]
    ensure_icons(typ)
    with tempfile.TemporaryDirectory() as tmp:
        pdf = os.path.join(tmp, "guide.pdf")
        _, failed = compile_or_messages(typ, pdf)
        if failed:
            return False, [(True, m) for m in failed]
        headings = typst_query(typ, HEADING_SELECTOR)
        if headings is None:
            return False, [(True, "typst query(heading) unavailable: the headings cannot be told from body text")]
        pages = extract_text(pdf, pf.backend).split("\f")
    if pages and not pages[-1].strip():
        pages.pop()                      # the extraction ends every page, the last included, with \f
    bad = orphan_headings(pages, headings)
    if bad:
        return False, [(True, m) for m in bad]
    return True, [(False, f"no orphan heading across {len(pages)} page(s), {len(headings)} heading(s)")]


class _UsageParser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        print(_usage(), file=sys.stderr)
        sys.exit(2)


def _usage() -> str:
    return f"usage: {os.path.basename(sys.argv[0])} guide.typ"


def main() -> None:
    ap = _UsageParser(add_help=False, allow_abbrev=False)
    ap.add_argument("args", nargs="*")
    argv = sys.argv[1:]
    if argv[:1] in (["-h"], ["--help"]):
        print(_usage())
        sys.exit(0)
    parsed = ap.parse_args(["--", *argv])
    if len(parsed.args) != 1:
        ap.error("expected guide.typ")
    typ = parsed.args[0]
    limits.check_size(typ, limits.MAX_TYP_BYTES)
    ok, msgs = proc.guarded(lambda: check_guide(typ))
    for is_fail, msg in msgs:
        print(f"{'FAIL' if is_fail else 'OK  '}  {msg}")
    if ok:
        print("PASS  all gates hold")
    sys.exit(0 if ok else 1)
