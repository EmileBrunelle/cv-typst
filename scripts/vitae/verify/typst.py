"""cv.typ parsing, separated from the checks that use it and from rendering.

Pure text in, values out: every function here reads Typst source (comments and
non-markup stripped, `#set par/text/list` leading and size) and returns values. Nothing here prints,
opens a PDF or looks at page geometry; verify.py owns the checks, the reporting
and the rendering, and imports these names explicitly.

This module imports only vitae.core (never verify). No module state beyond compiled regular expressions.
"""
from __future__ import annotations

import re
from bisect import bisect_left
from dataclasses import dataclass


def mask_non_markup(src: str) -> str:
    """src with every region where `~` is not markup blanked to spaces, newlines
    kept (so line numbers stay true): // and nested /* */ comments, "strings",
    ``` raw spans (multi-line too), $math$, and `\\~`-style escapes."""
    out: list[str] = []
    i, n = 0, len(src)

    def blank(j: int) -> None:
        nonlocal i
        out.append("".join(ch if ch == "\n" else " " for ch in src[i:j]))
        i = j

    while i < n:
        c = src[i]
        if c == "\\":
            blank(min(i + 2, n))
        elif c == "`":
            e = 1
            while i + e < n and src[i + e] == "`":
                e += 1
            close = src.find("`" * e, i + e)
            blank(n if close < 0 else close + e)
        elif src.startswith("/*", i):
            depth, j = 1, i + 2
            while j < n and depth:
                if src.startswith("/*", j):
                    depth += 1; j += 2
                elif src.startswith("*/", j):
                    depth -= 1; j += 2
                else:
                    j += 1
            blank(j)
        # Same URL-scheme exception as strip_typst_comments.
        elif src.startswith("//", i) and (i == 0 or src[i - 1] != ":"):
            j = src.find("\n", i)
            blank(n if j < 0 else j)
        elif c == '"':
            j = i + 1
            while j < n and src[j] not in '"\n':
                j += 2 if src[j] == "\\" else 1
            blank(j + 1 if j < n and src[j] == '"' else i + 1)
        elif c == "$":
            j = i + 1
            while j < n and src[j] != "$":
                j += 2 if src[j] == "\\" else 1
            blank(min(j + 1, n) if j < n else i + 1)
        else:
            out.append(c)
            i += 1
    return "".join(out)


_PAR_OPEN = re.compile(r"^#set\s+par\(", re.MULTILINE)
_PARENS = re.compile(r"[()]")
# `#set par(... leading: Xem ... spacing: Yem)`, the pair --tune rewrites. It only matches leading before spacing
# and em units: accepting the reverse order would make write_par swap the two values (the unit tests pin this).
# The atomic group commits to the FIRST `leading: Xem` of the rule: a later one can only be followed by fewer `spacing:`
# than the first, so retrying it when `spacing:` is missing found nothing and rescanned the rule once per `leading:`.
PAR_RE = re.compile(r"(?>(#set\s+par\([^)]*?leading:\s*)([0-9.]+)(?=em))(em[^)]*?spacing:\s*)([0-9.]+)(em)")


def _par_rule_spans(masked: str) -> list[tuple[int, int]]:
    """(start, end) of every column-0 `#set par(... leading: ...)` rule in a mask_non_markup'd text. Linear in the
    text: the closing parenthesis of every rule comes from one pass with a stack, and the `leading:` arguments are
    found once in the whole text (they cannot overlap each other) then looked up by bisection per rule. A rule that
    never closes runs to the end of the text, less its last character."""
    starts = list(_PAR_OPEN.finditer(masked))
    if not starts:
        return []
    close: dict[int, int] = {}
    stack: list[int] = []
    for p in _PARENS.finditer(masked):
        if p.group() == "(":
            stack.append(p.start())
        elif stack:
            close[stack.pop()] = p.start()
    # `masked[:-1]`: an unclosed rule's arguments stop one character short of the text, which is where a trailing
    # `\b` is judged; a closed rule's arguments end at its `)`, a non-word character, so both read the same.
    leads = list(_LEAD_ARG.finditer(masked[:-1]))
    lead_at = [m.start() for m in leads]
    spans: list[tuple[int, int]] = []
    for m in starts:
        end = close.get(m.end() - 1, len(masked) - 1)
        # the match may start on the `(` itself (the `^` of a slice of the arguments)
        k = bisect_left(lead_at, m.end() - 1)
        if k < len(leads) and leads[k].end() <= end:
            spans.append((m.start(), end + 1))
    return spans


def _tuned_par(text: str) -> re.Match[str] | None:
    """PAR_RE match of the rule the gate measures (the LAST column-0 `#set par(... leading: ...)`), None when
    there is none or that rule is not in the `leading: Xem ... spacing: Yem` form the tuner can rewrite.
    Offsets are those of `text` (masking keeps them)."""
    masked = mask_non_markup(text)
    spans = _par_rule_spans(masked)
    return PAR_RE.match(masked, spans[-1][0]) if spans else None


def read_par(text: str) -> tuple[float, float] | None:
    """(leading, spacing) in em of the rule the gate measures (see _tuned_par), None when it is not tunable."""
    m = _tuned_par(text)
    if not m:
        return None
    return float(m.group(2)), float(m.group(4))


def write_par(text: str, leading: float, spacing: float) -> str:
    """text with the rule the gate measures (see _tuned_par) rewritten to these values (three decimals);
    other rules, earlier `#set par` lines included, are untouched. Only the two numbers are replaced, at
    the offsets of the masked match, so a comment or string inside the rule survives byte for byte."""
    m = _tuned_par(text)
    if not m:
        return text
    return f"{text[:m.start(2)]}{leading:.3f}{text[m.end(2):m.start(4)]}{spacing:.3f}{text[m.end(4):]}"


_RHYTHM_LINE = re.compile(r"^#let\s+rhythm(?![\w-]).*$", re.MULTILINE)
_RHYTHM_RE = re.compile(r"(#let rhythm = )([0-9]+(?:\.[0-9]+)?|\.[0-9]+)[ \t\r]*;?[ \t\r]*")


def _rhythm_line(text: str) -> tuple[int, str] | None:
    """(offset, masked text) of the LAST column-0 `#let rhythm` line (Typst uses the last binding, as the
    gate does for par), None when the file has none. Searched outside comments and strings."""
    last = None
    for m in _RHYTHM_LINE.finditer(mask_non_markup(text)):
        last = (m.start(), m.group(0))
    return last


def _rhythm_match(text: str) -> re.Match[str] | None:
    """Match of the last column-0 `#let rhythm = <number>` line (the pt-gap multiplier of the family's
    section / entry code; an integer, a trailing `;` and a trailing comment are accepted), None when the
    file has none or its last one is not in that form (see rhythm_unparsed). Offsets are those of `text`."""
    found = _rhythm_line(text)
    if found is None:
        return None
    return _RHYTHM_RE.fullmatch(found[1])       # masked line: same offsets as the raw one


def rhythm_unparsed(text: str) -> bool:
    """True when the file has a column-0 `#let rhythm` line (its last one) that read_rhythm cannot read."""
    return _rhythm_line(text) is not None and _rhythm_match(text) is None


def read_rhythm(text: str) -> float | None:
    m = _rhythm_match(text)
    return float(m.group(2)) if m else None


def write_rhythm(text: str, rhythm: float) -> str:
    """text with the `#let rhythm` value set (three decimals); unchanged when the file has no such line."""
    found = _rhythm_line(text)
    m = _rhythm_match(text)
    if not m or found is None:
        return text
    a, b = found[0] + m.start(2), found[0] + m.end(2)
    return f"{text[:a]}{rhythm:.3f}{text[b:]}"


def par_scope(text: str) -> int:
    """Offset from which the tuner's list-spacing scaling applies: the start of the tuned par rule when the
    file has several (a list set before it belongs to another page's rhythm), 0 when it has one."""
    masked = mask_non_markup(text)
    spans = _par_rule_spans(masked)
    return spans[-1][0] if len(spans) > 1 else 0


# The set rules doc_par_list_size reads; only at column 0, so a rule inside a #let or #show body never counts.
_SET_RE = re.compile(r"^#set\s+(par|text|list|enum)\(")
# The number is `[0-9]*\.?[0-9]+` written without the nested quantifiers (backtracking over a run of digits took
# quadratic time): the same strings, the same captured text.
_LEAD_ARG = re.compile(r"(?:^|[,(\s])leading\s*:\s*([0-9]+(?:\.[0-9]+)?|\.[0-9]+)\s*(em|pt)\b")
_SPACING_KEY = re.compile(r"(?:^|[,(\s])spacing\s*:\s*")
_SPACING_VAL = re.compile(r"([0-9]+(?:\.[0-9]+)?|\.[0-9]+)\s*(em|pt)\b")


def _spacing_arg(args: str) -> tuple[bool, re.Match[str] | None]:
    """(found, numeric match) for a `spacing:` argument at nesting depth 0 of `args` (a nested
    `box(spacing: ..)` is not the set-rule's own argument); found with no match = non-numeric."""
    depth = 0
    at: list[int] = []
    for ch in args:
        at.append(depth)
        if ch in "([{":
            depth += 1
        elif ch in ")]}" and depth:
            depth -= 1
    for km in _SPACING_KEY.finditer(args):
        pos = km.start() + (km.group(0).find("spacing"))
        if at[pos] == 0:
            return True, _SPACING_VAL.match(args, km.end())
    return False, None
_SIZE_ARG = re.compile(r"(?:^|[,(\s])size\s*:\s*([0-9]+(?:\.[0-9]+)?|\.[0-9]+)\s*pt\b")


def scale_list_spacing(text: str, factor: float, after: int = 0) -> str:
    """text with every top-level `#set list(... spacing: X)` (numeric, em or pt) multiplied by factor
    (three decimals, unit kept); text with no explicit numeric list spacing comes back unchanged.
    Same top-level scope as doc_par_list_size, so a nested `box(spacing:)` is never touched; only rules
    starting at offset `after` or later are scaled."""
    masked = mask_non_markup(text)
    out: list[str] = []
    last, depth, i, n = 0, 0, 0, len(masked)
    while i < n:
        j = masked.find("\n", i)
        j = n if j < 0 else j
        line = masked[i:j]
        m = _SET_RE.match(line) if depth == 0 else None
        if depth == 0 and not m and line.strip() and not re.match(r"#(set|show|import|let)\b", line):
            break
        if m and m.group(1) == "list":
            k, d = i + m.end(), 1
            while k < n and d:
                d += (masked[k] == "(") - (masked[k] == ")")
                k += 1
            args = masked[i + m.end():k - 1]
            _, sp = _spacing_arg(args)
            if sp and i >= after:
                a, b = i + m.end() + sp.start(1), i + m.end() + sp.end(1)
                out.append(text[last:a])
                out.append("%.3f" % (float(sp.group(1)) * factor))
                last = b
        for ch in line:
            if ch in "([{":
                depth += 1
            elif ch in ")]}" and depth:
                depth -= 1
        i = j + 1
    out.append(text[last:])
    return "".join(out)


def doc_par_list(text: str) -> tuple[float | None, float | None]:
    """(leading, list spacing) in em; see doc_par_list_size."""
    return doc_par_list_size(text)[:2]


def doc_body_size(text: str) -> float | None:
    """The document's top-level body text size in pt (the last top-level `#set text(size: X pt)`
    before the body, same reader as the leading), None when there is none."""
    return doc_par_list_size(text)[2]


def doc_par_list_size(text: str) -> tuple[float | None, float | None, float | None]:
    """(leading, list spacing, body size): leading and list spacing in em, body size in pt, each None when the
    document sets none.

    Leading is that of the LAST top-level `#set par(... leading: ...)` before the body, in any argument order;
    list spacing is read the same way from `#set list(... spacing: ...)` and is None when it is not numeric
    (`auto`). Top-level means column 0 and outside any #let / #show body. A value in pt is converted to em with the
    text size set so far, 11 pt (Typst's default) before any `#set text(size: X pt)`. The returned body size is
    the last explicit one only, never that default."""
    masked = mask_non_markup(text)
    depth, size, lead, lsp, i, n = 0, 11.0, None, None, 0, len(masked)
    explicit: float | None = None
    while i < n:
        j = masked.find("\n", i)
        j = n if j < 0 else j
        line = masked[i:j]
        m = _SET_RE.match(line) if depth == 0 else None
        if depth == 0 and not m and line.strip() and not re.match(r"#(set|show|import|let)\b", line):
            break                                # first top-level content: the body starts
        if m:
            k, d = i + m.end(), 1                # balanced scan of the call's arguments
            while k < n and d:
                d += (masked[k] == "(") - (masked[k] == ")")
                k += 1
            args = masked[i + m.end():k - 1]
            if m.group(1) == "text":
                sm = _SIZE_ARG.search(args)
                if sm:
                    size = explicit = float(sm.group(1))
            elif m.group(1) == "par":
                lm = _LEAD_ARG.search(args)
                if lm:
                    v = float(lm.group(1))
                    lead = v if lm.group(2) == "em" else v / size
            elif m.group(1) == "list":
                found, sp = _spacing_arg(args)
                if sp:
                    v = float(sp.group(1))
                    lsp = v if sp.group(2) == "em" else v / size
                elif found:
                    lsp = None                   # `spacing: auto` etc.: effective spacing unknown
        for ch in line:
            if ch in "([{":
                depth += 1
            elif ch in ")]}" and depth:
                depth -= 1
        i = j + 1
    return lead, lsp, explicit


def body_size_span(text: str) -> tuple[int, int] | None:
    """The span of the number in the last top-level `#set text(size: X pt)` before the body (the one
    doc_body_size reads), None when there is none. Same top-level scope as doc_par_list_size."""
    masked = mask_non_markup(text)
    depth, i, n = 0, 0, len(masked)
    span: tuple[int, int] | None = None
    while i < n:
        j = masked.find("\n", i)
        j = n if j < 0 else j
        line = masked[i:j]
        m = _SET_RE.match(line) if depth == 0 else None
        if depth == 0 and not m and line.strip() and not re.match(r"#(set|show|import|let)\b", line):
            break
        if m:
            k, d = i + m.end(), 1
            while k < n and d:
                d += (masked[k] == "(") - (masked[k] == ")")
                k += 1
            if m.group(1) == "text":
                args = masked[i + m.end():k - 1]
                sm = _SIZE_ARG.search(args)
                if sm:
                    span = (i + m.end() + sm.start(1), i + m.end() + sm.end(1))
        for ch in line:
            if ch in "([{":
                depth += 1
            elif ch in ")]}" and depth:
                depth -= 1
        i = j + 1
    return span


def heading_size(text: str) -> float | None:
    """The smallest `size: X pt` inside the `#let section(...)` definition (the section-heading device: every
    shipped family sets its heading size there), None when the file has no such definition or it sets no size.
    The definition runs to the next column-0 `#` line."""
    masked = mask_non_markup(text)
    m = re.search(r"^#let\s+section\(", masked, re.MULTILINE)
    if m is None:
        return None
    end = masked.find("\n#", m.end())
    sizes = [float(x) for x in re.findall(r"(?:^|[,(\s])size\s*:\s*([0-9]+(?:\.[0-9]+)?|\.[0-9]+)\s*pt\b",
                                          masked[m.end():len(masked) if end < 0 else end])]
    return min(sizes) if sizes else None


def write_body_size(text: str, size: float) -> str:
    """`text` with the top-level body text size set to `size` pt (2 decimals, trailing zeros dropped); unchanged
    when the document sets no explicit body size."""
    span = body_size_span(text)
    if span is None:
        return text
    number = f"{size:.2f}".rstrip("0").rstrip(".")
    return text[:span[0]] + number + text[span[1]:]


@dataclass(frozen=True)
class ListRule:
    """One top-level `#set list(... spacing: <number>)`: the span of its number in the text, the unit, the body size
    (pt) in effect, and the leading (em) in effect for it (None when no par rule with a leading precedes it)."""
    start: int
    end: int
    unit: str
    size: float
    leading: float | None
    spacing_em: float


def list_rules(text: str) -> list[ListRule]:
    """Every top-level `#set list(... spacing: X)` with a numeric spacing, in document order, each with the leading
    in effect at that point (same top-level scope and unit conversion as doc_par_list_size)."""
    masked = mask_non_markup(text)
    rules: list[ListRule] = []
    depth, size, lead, i, n = 0, 11.0, None, 0, len(masked)
    while i < n:
        j = masked.find("\n", i)
        j = n if j < 0 else j
        line = masked[i:j]
        m = _SET_RE.match(line) if depth == 0 else None
        if depth == 0 and not m and line.strip() and not re.match(r"#(set|show|import|let)\b", line):
            break
        if m:
            k, d = i + m.end(), 1
            while k < n and d:
                d += (masked[k] == "(") - (masked[k] == ")")
                k += 1
            args = masked[i + m.end():k - 1]
            if m.group(1) == "text":
                sm = _SIZE_ARG.search(args)
                if sm:
                    size = float(sm.group(1))
            elif m.group(1) == "par":
                lm = _LEAD_ARG.search(args)
                if lm:
                    v = float(lm.group(1))
                    lead = v if lm.group(2) == "em" else v / size
            elif m.group(1) == "list":
                _, sp = _spacing_arg(args)
                if sp:
                    v = float(sp.group(1))
                    a = i + m.end() + sp.start(1)
                    rules.append(ListRule(a, i + m.end() + sp.end(1), sp.group(2), size, lead,
                                          v if sp.group(2) == "em" else v / size))
        for ch in line:
            if ch in "([{":
                depth += 1
            elif ch in ")]}" and depth:
                depth -= 1
        i = j + 1
    return rules
