"""Review-record gate: delivery needs the step-7 record `review.md` next to the CV, newer than its last edit.

Objective checks only (file exists and is fresh, declared runtime, core personas named, a layout line, every finding
resolved as applied or rejected with a reason); whether the review was any good is not judged. The format is
documented in references/steps/7-review.md. Run by `cv.check_cv` after every mechanical gate passed.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

from vitae.core.level import Finding, Level
from vitae.verify.pdf import banner_from_path, family_from_path, in_family_tree

RECORD_NAME = "review.md"
STEP_7 = Path(__file__).resolve().parents[3] / "references" / "steps" / "7-review.md"

_SUBAGENT = r"subagent\s+(?!(?:skipped|none|n/a|na|not run|no|-)\s*$)\S.*"
_LAYOUT = re.compile(rf"(?:{_SUBAGENT}|self|user|none \(no image input\)|not run \(no redesign\))\s*", re.IGNORECASE)
_VISUAL = re.compile(rf"(?:{_SUBAGENT}|self|user|none \(no image input\))\s*", re.IGNORECASE)
GALLERY_NONE = "none"
GALLERY_NO_IMAGE = "none (no image input)"
GALLERY_NOT_RUN = "not run (no sub-agent)"
GALLERY_DRAWS = 3
GALLERY_FORMS = (f"subagent <model>: <id|none>, <id|none>, <id|none> (3 independent draws) | subagent <model>: <id|none> "
                 f"(single draw, WARN) | user: <family-id> | user: none | {GALLERY_NOT_RUN} | {GALLERY_NO_IMAGE}")
_PLACEHOLDER_MODEL = re.compile(r"(?:skipped|none|n/a|na|not run|no|-)", re.IGNORECASE)
# the model may hold spaces, dots, dashes and colons: the result is split off the LAST colon
_GALLERY_SUBAGENT = re.compile(r"subagent\s+(.+):\s*([^:]*)", re.IGNORECASE)
_GALLERY_USER = re.compile(r"user\s*:\s*(\S+)", re.IGNORECASE)
_SUBAGENT_MODEL = re.compile(r"subagent\s+(\S+)", re.IGNORECASE)
ASKED_FORM = "asked: <entry role> — <question put to the candidate>"
# core persona -> (stem a normalized name must start with, as whole words; words allowed after it, None = any).
# reviews.md: "Recruiter, 30-second scan", "Hiring manager of the field", "ATS / parsing expert". A name containing
# `segment` ("nurse recruiter segment", "fintech hiring manager segment") is a market-segment persona, never a core one
_INDUSTRY = {
    "recruiter": ("recruiter", None),
    "hiring manager": ("hiring manager", None),
    "ATS": ("ats", {"expert", "parsing", "check", "reviewer", "fact", "diff"}),
}
_ACADEMIC = {
    "committee member": ("committee member", None),
    "extraction/counts auditor": ("extraction", None),
    "department head": ("department head", None),
}
_FACT_DIFF = ("fact diff", {"reviewer", "check", "ats"})
_ATS_FACT_DIFF = "ats fact diff"
_RESOLVED = re.compile(r"(?:→|->)\s*(?:applied(?:\s*(?!→|->)[(\[:;,.—–-](?:(?!→|->).)*)?\s*|rejected\s*:\s*(\S(?:(?!→|->).)*))$", re.IGNORECASE)
_BULLET = re.compile(r"(\s*)(?:[-*]|\d+[.)])\s+(\S.*)")


def _field(lines: list[str], key: str) -> str | None:
    """The value of the first `key: value` line before `## Findings` (case-insensitive key), None when absent."""
    for ln in lines:
        if ln.lstrip().startswith("##"):
            break
        m = re.match(rf"\s*{key}\s*:\s*(.*?)\s*$", ln, re.IGNORECASE)
        if m:
            return m.group(1)
    return None


def _fields(lines: list[str], key: str) -> list[str]:
    """The values of every `key: value` line before the first `##` heading (case-insensitive key), in order."""
    out: list[str] = []
    for ln in lines:
        if ln.lstrip().startswith("##"):
            break
        m = re.match(rf"\s*{key}\s*:\s*(.*?)\s*$", ln, re.IGNORECASE)
        if m:
            out.append(m.group(1))
    return out


def _parse_asked(lines: list[str]) -> tuple[list[str], list[str]]:
    """The `asked:` header values that read `<role> — <question>` (an em dash with a space on each side, text on both
    sides; the value is kept raw, a role may itself hold an em dash), and the malformed ones."""
    good: list[str] = []
    bad: list[str] = []
    for value in _fields(lines, "asked"):
        (good if " — " in value else bad).append(value)
    return good, bad


def record_path(typ: str) -> str:
    """Where the step-7 record of `typ` lives: `review.md` beside it."""
    return os.path.join(os.path.dirname(os.path.abspath(typ)), RECORD_NAME)


def _gallery_parse(value: str) -> tuple[str, tuple[str, ...]] | None:
    """The blind gallery test's value as (kind, answers): kind `subagent`, `user`, `not run` or `no image`; answers the
    lower-cased family ids or `none` (one or three for `subagent`, one for `user`, empty for the last two). None when the
    value is not one of the accepted forms."""
    from vitae.design.tables import FAMILIES
    v = " ".join(value.split()).lower()
    if v == GALLERY_NOT_RUN:
        return "not run", ()
    if v == GALLERY_NO_IMAGE:
        return "no image", ()
    m = _GALLERY_SUBAGENT.fullmatch(v)
    if m and "," not in m[1] and not _PLACEHOLDER_MODEL.fullmatch(m[1].strip()):
        answers = tuple(a.strip() for a in m[2].split(","))
        if len(answers) in (1, GALLERY_DRAWS) and all(a in (*FAMILIES, GALLERY_NONE) for a in answers):
            return "subagent", answers
    m = _GALLERY_USER.fullmatch(v)
    if m and m[1] in (*FAMILIES, GALLERY_NONE):
        return "user", (m[1],)
    return None


def _gallery_fails(raw: str, typ: str, runtime: str = "", visual: str = "") -> list[str]:
    """CV mode: `gallery:` is the blind test's record (reviews.md § Blind gallery test), the form is GALLERY_FORMS.
    FAILs: a value outside the forms; a `// FAMILY:` banner missing (the base the test compares against); a value that
    contradicts `runtime:` or `visual:`; the CV's own base family recognised."""
    from vitae.design.tables import FAMILIES
    out: list[str] = []
    banner = banner_from_path(typ)
    base = banner or (family_from_path(typ) if in_family_tree(typ) else None)
    if banner is None and not in_family_tree(typ):
        out.append("review record: CV mode requires the `// FAMILY: <base-id>` banner that `--init` copies and "
                   "`--emit-typ` writes (a bespoke design writes `// FAMILY: bespoke`): the blind gallery test "
                   "compares against it")
    elif banner is not None and banner.lower() not in (*FAMILIES, "bespoke"):
        out.append(f"review record: the `// FAMILY: {banner}` banner is not a gallery family; accepted values: "
                   f"{', '.join(FAMILIES)}, bespoke")
    parsed = _gallery_parse(raw)
    if parsed is None:
        out.append(f"review record: `gallery:` must be one of {GALLERY_FORMS}, <family-id> being one of the gallery "
                   f"families ({', '.join(FAMILIES)}) (got {raw or 'nothing'!r})")
        return out
    kind, answers = parsed
    if kind == "subagent" and runtime == "none":
        out.append(f"review record: `gallery: {raw}` names a sub-agent but `runtime: none` says none is available — "
                   f"write `{GALLERY_NOT_RUN}`, or `user: <result>` when the user ran the test")
    if kind == "not run" and runtime == "sub-agents":
        out.append(f"review record: `gallery: {GALLERY_NOT_RUN}` with `runtime: sub-agents` — the runtime can spawn the "
                   "blind reviewer, so run the test")
    if kind in ("subagent", "user") and visual.lower().startswith("none"):
        out.append(f"review record: `gallery: {raw}` reports a test result but `visual: {visual}` says no one in the run "
                   f"can see images — write `{GALLERY_NO_IMAGE}`")
    if kind == "no image" and visual and not visual.lower().startswith("none"):
        out.append(f"review record: `gallery: {GALLERY_NO_IMAGE}` contradicts `visual: {visual}`, which shows images "
                   "were seen — run the blind test or write `not run`/a result")
    hits = sum(a == base.lower() for a in answers) if base else 0
    if kind == "subagent" and len(answers) == GALLERY_DRAWS:
        if hits >= 2:
            out.append(f"review record: blind gallery test: {hits} of {GALLERY_DRAWS} draws ({', '.join(answers)}) recognised "
                       f"the base family {base}: personalise the design further, then run 3 new independent draws")
    elif hits:
        again = ("record 3 independent draws next time" if kind == "subagent"
                 else "then re-run the test with a fresh reviewer")
        out.append(f"review record: blind gallery test recognised the base family {answers[0]}: personalise the design further, "
                   f"{again}")
    return out


def _read_record(typ: str) -> list[str] | None:
    try:
        return Path(record_path(typ)).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return None


def read_asked(typ: str) -> list[str]:
    """The raw well-formed `asked:` values of the record beside `typ` (empty when it is missing, unreadable or has none)."""
    lines = _read_record(typ)
    return _parse_asked(lines)[0] if lines is not None else []


def _split_personas(value: str) -> list[str]:
    """Comma-separated names, normalized: lower case, parentheses dropped, hyphens, underscores and slashes read as
    spaces, trimmed."""
    return [" ".join(re.sub(r"[-_/+]+", " ", re.sub(r"[()]", " ", p.lower())).split()) for p in value.split(",") if p.strip()]


def _is_core(name: str, stem: str, after: set[str] | None) -> bool:
    """A persona name is the core persona when it starts with `stem` as whole words, is no segment persona, and (when
    `after` is given) carries no other words after the stem."""
    if "segment" in name or not (name == stem or name.startswith(stem + " ")):
        return False
    return after is None or set(name[len(stem):].split()) <= after


def _has(personas: list[str], core: tuple[str, set[str] | None]) -> bool:
    return any(_is_core(p, *core) for p in personas)


def _findings_block(lines: list[str]) -> list[str] | None:
    """The lines under `## Findings` up to the next `## ` heading; None when the heading is absent."""
    for i, ln in enumerate(lines):
        if re.match(r"##\s+findings\b", ln.strip(), re.IGNORECASE):
            out: list[str] = []
            for nxt in lines[i + 1:]:
                if nxt.startswith("## "):
                    break
                out.append(nxt)
            return out
    return None


def _findings(block: list[str]) -> list[str]:
    """The findings in a block: one string per bullet (`-`, `*`, `1.`, `1)`) that is not nested under another, its
    indented continuation lines joined on. A bullet nested deeper than the finding above it belongs to that finding;
    an indented bullet with no finding above it (after prose or at the block start) is a finding of its own."""
    items: list[list[str]] = []
    cur: list[str] | None = None
    cur_indent = 0
    sub = False
    for ln in block:
        m = _BULLET.fullmatch(ln)
        indent = len(m.group(1).expandtabs()) if m else 0
        if m and (cur is None or indent <= cur_indent):
            cur, cur_indent, sub = [m.group(2).strip()], indent, False
            items.append(cur)
        elif m:
            sub = True
        elif ln.strip() and ln[0] in " \t":
            if cur is not None and not sub:
                cur.append(ln.strip())
        elif ln.strip():
            cur = None
    return [" ".join(i) for i in items]


def check_review_record(typ: str, sources: tuple[str, ...] | list[str] = (), panel: str = "industry") -> list[Finding]:
    """Findings for `review.md` beside `typ`: FAIL lines when the record does not make step 7 verifiable, else an
    INFO summary (plus a WARN when it lists no findings). `sources` are the other files the CV is built from (the
    academic data.toml): the record must be newer than each. `panel` is `industry` or `academic` (reviews.md)."""
    cv_name = os.path.basename(typ)
    path = record_path(typ)
    where = os.path.join(os.path.dirname(typ) or ".", RECORD_NAME)
    if os.path.exists(path) and not os.path.isfile(path):
        return [(Level.FAIL, f"review record unreadable: {where} (not a regular file)")]
    if not os.path.isfile(path):
        return [(Level.FAIL, f"review record missing: step 7 is next — read {STEP_7}, run it, write {where}")]
    for src in (typ, *sources):
        if os.path.isfile(src) and os.path.getmtime(path) < os.path.getmtime(src):
            return [(Level.FAIL, f"review record older than {os.path.basename(src)}: update {RECORD_NAME} after the last edit")]
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as e:
        return [(Level.FAIL, f"review record unreadable: {where} ({e})")]

    fails: list[str] = []
    runtime = (_field(lines, "runtime") or "").lower()
    if runtime not in ("sub-agents", "none"):
        fails.append(f"review record: `runtime:` must be `sub-agents` or `none` (got {runtime or 'nothing'!r}) — see {STEP_7}")
    personas = _split_personas(_field(lines, "personas") or "")
    academic = panel == "academic"
    core = _ACADEMIC if academic else _INDUSTRY
    if runtime == "sub-agents":
        missing = [name for name, c in core.items() if not _has(personas, c)]
    elif runtime == "none" and academic:
        missing = [name for name in ("extraction/counts auditor", "department head") if not _has(personas, core[name])]
    elif runtime == "none":
        has_ats = _has(personas, core["ATS"]) or _has(personas, _FACT_DIFF) or _ATS_FACT_DIFF in personas
        missing = ([] if has_ats else ["ATS (or fact-diff)"]) + ([] if _has(personas, core["hiring manager"]) else ["hiring manager"])
    else:
        missing = []
    if missing:
        fails.append(f"review record: `personas:` lacks {', '.join(missing)}")
    covered = [c.strip() for c in (_field(lines, "cv") or "").split(",") if c.strip()]
    if cv_name not in covered:
        fails.append(f"review record: `cv:` must list {cv_name} (one record per CV set, comma-separated basenames; "
                     f"got {', '.join(covered) or 'nothing'})")
    layout = _field(lines, "layout") or ""
    layout_none = runtime == "sub-agents" and layout.lower().startswith("none")
    if not _LAYOUT.fullmatch(layout):
        fails.append("review record: `layout:` must be one of subagent <model> | self | user | "
                     f"none (no image input) | not run (no redesign) (got {layout or 'nothing'!r})")
    elif runtime == "sub-agents" and layout.lower().startswith(("self", "not run")):
        fails.append("review record: `layout:` with `runtime: sub-agents` must be subagent <model> | "
                     f"user — the layout reviewer always runs on the full path (got {layout!r})")
    visual = _field(lines, "visual") or ""
    if not _VISUAL.fullmatch(visual):
        fails.append("review record: `visual:` must be one of subagent <model> | self | user | "
                     f"none (no image input) (got {visual or 'nothing'!r})")
    gallery = _field(lines, "gallery") or ""
    if not academic:
        fails.extend(_gallery_fails(gallery, typ, runtime, visual))
    _asked, malformed = _parse_asked(lines)
    fails.extend(f"review record: malformed `asked:` line (got {value!r}) — the form is `{ASKED_FORM}`, "
                 "with a space, an em dash and a space between the two parts" for value in malformed)

    block = _findings_block(lines)
    applied = rejected = 0
    if block is None:
        fails.append("review record: no `## Findings` section")
    else:
        found = _findings(block)
        if not found and any(ln.strip() for ln in block):
            fails.append("review record: the Findings section has text but no parseable finding — one bullet per finding "
                         "(`-`, `*` or `1.`), each ending `→ applied` or `→ rejected: <reason>`")
        for text in found:
            res = _RESOLVED.search(text)
            if res:
                rejected += res.group(1) is not None
                applied += res.group(1) is None
            else:
                fails.append(f"review record: finding not resolved (end it with `→ applied` or `→ rejected: <reason>`): {text[:100]}")
    if fails:
        return [(Level.FAIL, f) for f in fails]
    out: list[Finding] = []
    layout_model, visual_model = _SUBAGENT_MODEL.match(layout), _SUBAGENT_MODEL.match(visual)
    if layout_model and visual_model and layout_model[1].lower() != visual_model[1].lower():
        out.append((Level.WARN, f"review record: `visual: {visual}` and `layout: {layout}` name different sub-agent models — "
                                "step 6 runs the sub-agent on your own model, so both should name the same one"))
    gallery_kind = _gallery_parse(gallery) if not academic else None
    if gallery_kind and gallery_kind[0] in ("not run", "no image"):
        why = ("the runtime cannot spawn a blind reviewer and the main agent knows the base, so it cannot test itself"
               if gallery_kind[0] == "not run" else "no one in the run can see images")
        out.append((Level.WARN, f"review record: `gallery: {_clean(gallery)}` — the blind gallery test was not run ({why}), "
                                "so nothing checked that the design departs from its base family"))
    if gallery_kind and gallery_kind[0] == "subagent" and len(gallery_kind[1]) == 1:
        out.append((Level.WARN, f"review record: `gallery: {_clean(gallery)}` — single draw — run "
                                f"{GALLERY_DRAWS} independent draws: one draw is noisy"))
    if layout_none:
        out.append((Level.WARN, "review record: `layout: none (no image input)` on a sub-agent runtime is self-declared: no one "
                                "in the run can see images, so the layout review was not run — check the render yourself before "
                                "sending"))
    if applied + rejected == 0:
        out.append((Level.WARN, "review record lists no findings"))
    out.append((Level.INFO, f"review record: runtime {runtime}, {len(personas)} personas, "
                            f"{applied} finding(s) applied, {rejected} rejected"))
    return out


_LAYOUT_KEYWORD = re.compile(r"subagent|self|user|none \(no image input\)|not run \(no redesign\)", re.IGNORECASE)
_VISUAL_KEYWORD = re.compile(r"subagent|self|user|none \(no image input\)", re.IGNORECASE)
_ANSI_CSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")      # C0 and C1 (tab/newline are whitespace, collapsed below)
LAYOUT_VALUE_MAX = 80


def layout_report_line(typ: str) -> str | None:
    """The `Layout review: …` report line (step 7) for the record beside `typ`, read from its `layout:` field; None
    when the record or the field cannot be read. Called by the gates only after `check_review_record` passed, so the
    gate output the agent pastes carries the line and it never has to be retyped."""
    lines = _read_record(typ)
    if lines is None:
        return None
    return _keyword_line("Layout review", _LAYOUT_KEYWORD, _field(lines, "layout") or "")


def visual_report_line(typ: str) -> str | None:
    """The `Visual pass: …` report line (step 6) for the record beside `typ`, read from its `visual:` field; None when
    the record or the field cannot be read. Printed next to the layout line, to be pasted, never retyped."""
    lines = _read_record(typ)
    if lines is None:
        return None
    return _keyword_line("Visual pass", _VISUAL_KEYWORD, _field(lines, "visual") or "")


def asked_report_lines(typ: str) -> list[str]:
    """One `Open question: <raw value>` line per well-formed `asked:` entry, cleaned like the layout value."""
    return [f"Open question: {_clean(raw)}" for raw in read_asked(typ)]


def gallery_report_line(typ: str) -> str | None:
    """The `Gallery test: …` report line for the record beside `typ`, read from its `gallery:` field; None when the
    record or the field cannot be read or is not an accepted form. Printed with the other keyword lines."""
    lines = _read_record(typ)
    if lines is None:
        return None
    parsed = _gallery_parse(_clean(_field(lines, "gallery") or ""))
    if parsed is None:
        return None
    kind, answers = parsed
    result = ", ".join(answers)
    if kind == "not run":
        return f"Gallery test: {GALLERY_NOT_RUN}"
    if kind == "no image":
        return f"Gallery test: {GALLERY_NO_IMAGE}"
    if kind == "user":
        return f"Gallery test: user: {result}"
    m = _GALLERY_SUBAGENT.fullmatch(_clean(_field(lines, "gallery") or ""))
    model = m[1].strip() if m else ""
    return f"Gallery test: subagent {model}: {result}"


def _clean(raw: str) -> str:
    """Control characters and ANSI escapes dropped, whitespace collapsed (a record value is printed into a terminal)."""
    return " ".join(_CONTROL.sub("", _ANSI_CSI.sub("", raw)).split())


def _keyword_line(label: str, keyword: re.Pattern[str], raw: str) -> str | None:
    value = _clean(raw)
    if len(value) > LAYOUT_VALUE_MAX:
        value = value[:LAYOUT_VALUE_MAX].rstrip() + "…"
    m = keyword.match(value)
    if not m:
        return None
    return f"{label}: {m.group(0).lower()}{value[m.end():]}"
