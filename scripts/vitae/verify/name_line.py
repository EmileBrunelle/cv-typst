"""The name-line gate: under y-sorted extraction, the candidate's name must sit on a line of its own.

`header-two-row(align: "bottom")` puts the contact block beside the name, so a parser that rebuilds lines by
y-position (`pdftotext -layout` is the stand-in) can glue an email, phone or city onto the name, and the name is
the most important parsed field. The default layout ("top") keeps the name on its own row and needs no check;
this gate runs only when the source builds the bottom layout, and WARNs when the name's line carries another token.
"""
from __future__ import annotations

import re
import shutil

from vitae.core import proc
from vitae.core.level import Finding, Level

DOC_NAME_RE = re.compile(r'#let\s+doc-name\s*=\s*"((?:[^"\\]|\\.)*)"')
_BOTTOM_RE = re.compile(r'align\s*:\s*"bottom"')


def uses_bottom_header(src: str) -> bool:
    """True when a `header-two-row(` call in the source passes `align: "bottom"` (the call's own parentheses are
    balanced from its opening, skipping string literals, backslash escapes and `//` / `/* */` comments, whose
    text is dropped before the `align:` search)."""
    for m in re.finditer(r"#?header-two-row\(", src):
        depth, i, in_str = 1, m.end(), False
        kept: list[str] = []
        while i < len(src) and depth:
            c = src[i]
            if c == "\\":
                kept.append(src[i:i + 2])
                i += 2
                continue
            if not in_str and src.startswith("//", i):
                j = src.find("\n", i)
                i = len(src) if j < 0 else j
                continue
            if not in_str and src.startswith("/*", i):
                j = src.find("*/", i + 2)
                i = len(src) if j < 0 else j + 2
                continue
            if c == '"':
                in_str = not in_str
            elif not in_str:
                depth += (c == "(") - (c == ")")
            kept.append(c)
            i += 1
        if _BOTTOM_RE.search("".join(kept)):
            return True
    return False


def name_line_tokens(layout_text: str, name: str) -> tuple[str, list[str]] | None:
    """(the first line holding every word of `name`, its other tokens), or None when no line holds the whole name."""
    words = name.split()
    for line in layout_text.splitlines():
        rest = line.split()
        if words and all(w in rest for w in words):
            for w in words:
                rest.remove(w)
            return line.strip(), rest
    return None


def check_name_line(src: str, pdf: str) -> list[Finding]:
    if not uses_bottom_header(src):
        return []
    m = DOC_NAME_RE.search(src)
    if not m or not m.group(1).strip():
        return [(Level.INFO, "name line not measured: no `#let doc-name = \"...\"` in the source")]
    name = m.group(1)
    if not shutil.which("pdftotext"):
        return [(Level.WARN, "name line not measured: pdftotext is unavailable (header-two-row align: \"bottom\" shares y-bands with the name)")]
    out = proc.run(["pdftotext", "-layout", "-f", "1", "-l", "1", pdf, "-"], proc.POPPLER_S).stdout
    found = name_line_tokens(out, name)
    if found is None:
        return [(Level.INFO, "name line not measured: the name is not on one line of the y-sorted extraction (wrapped or split)")]
    line, extra = found
    if extra:
        return [(Level.WARN, f"name line shares its line with other tokens under y-sorted extraction (`pdftotext -layout`): "
                             f"{' '.join(extra[:6])!r} — an OCR or y-sorting ATS may read the name as \"{line[:80]}\"; "
                             "use header-two-row's default align: \"top\", or move the contact block off the name's y-band")]
    return [(Level.OK, "name line: the name is alone on its line under y-sorted extraction (align: \"bottom\")")]
