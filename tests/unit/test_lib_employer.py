"""lib.typ `employer` / `employer-role` / `grp` / `grp-gap`: a multi-role employer and bullet-group labels.
Layout is measured on compiled PDFs (`pdftotext -bbox`), never read off the source."""
import json
import re
import shutil
import subprocess
import sys

import pytest
import typst
from _paths import ROOT

HEAD = r'''#import "lib.typ": *
#set text(size: 10pt)
#set list(spacing: 0.7em)
'''
TWO_ROLES = r'''#employer("Acme Corp", "Springfield, ST", rhythm: RHY)[
#employer-role("Senior Developer", "Full-time", "Jan 2023 – Present", "Example stack", rhythm: RHY)[
- #grp[Alerts] Built the alerts service
- Added retries
#grp-gap(rhythm: RHY)
- #grp(sep: "·")[Tools] Built an internal tool
- Final bullet
]
#employer-role("Developer Intern", "Co-op", "Jan 2022 – Aug 2022", none, rhythm: RHY)[
- Built a feature
]
]
'''
PLAIN_AFTER = r'''#employer("Acme Corp", "Springfield, ST")[
#employer-role("Senior Developer", "Full-time", "2023 – Present", none)[
- One
- Two
]
]
#entry("Plain Role", "Other Org", "2020 – 2021", none)
'''

def _build(tmp_path, body, page='#set page(width: 12cm, height: auto, margin: 1cm)\n', rhythm="1.0"):
    shutil.copy(ROOT / "templates" / "lib.typ", tmp_path / "lib.typ")
    shutil.copy(ROOT / "templates" / "icons.typ", tmp_path / "icons.typ")
    typ = tmp_path / "t.typ"
    typ.write_text(HEAD + page + body.replace("RHY", rhythm), encoding="utf-8")
    return typ


def _words(typ):
    """[(page, text, ymin, ymax)] of the compiled PDF, reading order."""
    if shutil.which("pdftotext") is None:
        pytest.skip("pdftotext (poppler) not installed")
    pdf = typ.with_suffix(".pdf")
    typst.compile(str(typ), output=str(pdf))
    xml = subprocess.run(["pdftotext", "-bbox", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
    out, page = [], 0
    for line in xml.splitlines():
        if "<page " in line:
            page += 1
        m = re.search(r'yMin="([\d.]+)" xMax="[\d.]+" yMax="([\d.]+)">(.*)</word>', line)
        if m:
            out.append((page, m.group(3), float(m.group(1)), float(m.group(2))))
    return out


def _y(words, token, nth=0):
    hits = [w for w in words if w[1] == token]
    return hits[nth]


def _compile_two(tmp_path, rhythm="1.0"):
    return _build(tmp_path, TWO_ROLES, rhythm=rhythm)


def test_fixture_compiles_with_one_employer_and_two_roles(tmp_path):
    typ = _compile_two(tmp_path)
    pdf = typst.compile(str(typ))
    assert pdf[:4] == b"%PDF"
    heads = json.loads(typst.Compiler(str(typ)).query("<vitae-head>"))
    # the employer line is a head too (kind "employer"): verify reads it as a block boundary
    assert [(h["value"]["kind"], h["value"]["text"]) for h in heads] == [
        ("employer", "Acme Corp"), ("entry", "Senior Developer"), ("entry", "Developer Intern")]
    assert [h["value"]["org"] for h in heads if h["value"]["kind"] == "entry"] == ["Full-time", "Co-op"]


def test_gap_between_stacked_roles_matches_a_plain_entry_and_clears_the_inner_gap_ratio(tmp_path):
    w = _words(_compile_two(tmp_path))
    # whitespace between lines (what verify.py's group-proximity check compares), not the baseline pitch
    inner = _y(w, "Final")[2] - _y(w, "Tools")[3]               # one single-line bullet to the next
    outer = _y(w, "Developer", 1)[2] - _y(w, "Final")[3]        # last bullet -> next role's head
    assert outer >= 1.2 * inner, (outer, inner)
    inter_role = _y(w, "Developer", 1)[2] - _y(w, "Final")[2]
    # a role boundary is never tighter than the plain entry's (it also leaves headroom for a `grp-gap` inside the role)
    wp = _words(_build(tmp_path, PLAIN_AFTER))
    plain = _y(wp, "Plain")[2] - _y(wp, "Two")[2]
    assert plain <= inter_role < plain + 6, (inter_role, plain)


def test_first_role_keeps_the_tight_gap_under_the_employer_line(tmp_path):
    w = _words(_compile_two(tmp_path))
    under_employer = _y(w, "Senior")[2] - _y(w, "Acme")[2]
    inter_role = _y(w, "Developer", 1)[2] - _y(w, "Final")[2]
    assert under_employer < inter_role


def test_inter_role_gap_and_group_gap_scale_with_rhythm(tmp_path):
    def measure(r):
        w = _words(_build(tmp_path, TWO_ROLES, rhythm=r))
        return (_y(w, "Developer", 1)[2] - _y(w, "Final")[2], _y(w, "Tools")[2] - _y(w, "retries")[2],
                _y(w, "Senior")[2] - _y(w, "Acme")[2])
    a, b = measure("1.0"), measure("2.0")
    assert b[1] > a[1]                 # grp-gap stretched
    assert b[2] > a[2]                 # employer line's `below` stretched
    assert abs(a[0] - b[0]) < 1.0      # the auto entry gap is the entry's own formula (not rhythm-scaled), as `entry`'s


def _page_of(words, token):
    return _y(words, token)[0]


def test_a_role_near_the_page_bottom_moves_whole_to_the_next_page(tmp_path):
    bullets = "\n".join(f"- Filler line number {i}" for i in range(30))
    body = ('#employer("Acme Corp", "X")[\n'
            f'#employer-role("First Role", "Full-time", "2023 – 2024", none)[\n{bullets}\n]\n'
            '#employer-role("Second Role", "Co-op", "2022", none)[\n- Alpha one\n- Beta two\n- Gamma three\n]\n]\n')
    page = '#set page(width: 12cm, height: 12cm, margin: 1cm)\n'
    w = _words(_build(tmp_path, body, page=page))
    # bring the second role to a bottom: find a filler count after which Second Role would straddle
    pages = {t: _page_of(w, t) for t in ("Second", "Alpha", "Beta", "Gamma")}
    assert len(set(pages.values())) == 1, pages        # never split across pages
    # sweep the first role's length: whenever the second role is on page 2 its bullets are with it,
    # and at least one length makes it move (so the unbreakability is actually exercised)
    moved = False
    for n in range(14, 34):
        fill = "\n".join(f"- Filler line number {i}" for i in range(n))
        body = ('#employer("Acme Corp", "X")[\n'
                f'#employer-role("First Role", "Full-time", "2023 – 2024", none)[\n{fill}\n]\n'
                '#employer-role("Second Role", "Co-op", "2022", none)[\n- Alpha one\n- Beta two\n- Gamma three\n]\n]\n')
        w = _words(_build(tmp_path, body, page=page))
        pg = {t: _page_of(w, t) for t in ("Second", "Alpha", "Beta", "Gamma")}
        assert len(set(pg.values())) == 1, (n, pg)
        moved = moved or pg["Second"] == 2
    assert moved


def test_employer_line_is_not_orphaned_at_a_page_bottom(tmp_path):
    page = '#set page(width: 12cm, height: 12cm, margin: 1cm)\n'
    seen_page2 = False
    for n in range(8, 30):
        fill = "\n".join(f"- Filler line number {i}" for i in range(n))
        body = (f'#block(breakable: true)[\n{fill}\n]\n'
                '#employer("Acme Corp", "X")[\n#employer-role("Only Role", "Full-time", "2023", none)[\n- A\n- B\n]\n]\n')
        w = _words(_build(tmp_path, body, page=page))
        assert _page_of(w, "Acme") == _page_of(w, "Only"), n
        seen_page2 = seen_page2 or _page_of(w, "Acme") == 2
    assert seen_page2


@pytest.mark.parametrize("call", [
    '#employer("Acme", none)[#employer-role("R", "Full-time", "2023", none)[- x]]',
    '#employer("Acme", "")[#employer-role("R", none, "2023", "")[- x]]',
    '#employer("Acme", "X")[#employer-role("R", "Full-time", none, none)[]]',
    '#employer("Acme", "X")[#employer-role("R", "", "", none, [])]',
])
def test_empty_note_place_and_body_compile(tmp_path, call):
    typ = _build(tmp_path, call)
    assert typst.compile(str(typ))[:4] == b"%PDF"


def test_group_label_sep_is_optional_and_style_injectable(tmp_path):
    typ = _build(tmp_path, "")
    typ.write_text('#import "lib.typ": *\n#let id = it => it\n'
                   '#metadata((repr(grp(st: id)[A]), repr(grp(sep: "·", st: id)[B]))) <out>\n', encoding="utf-8")
    out = json.loads(typst.Compiler(str(typ)).query("<out>"))[0]["value"]
    assert "·" not in out[0]
    assert "·" in out[1]


# ---------------------------------------------------------------- employer boundary hierarchy

def _real_shape(n_employers=2):
    """Shaped like the real builds: an employer with 3 roles (the first with 10 bullets in 5 `grp` groups
    split by `grp-gap`), then a second one."""
    def long_role(name, kind, dates):
        groups = "\n#grp-gap(rhythm: RHY)\n".join(
            f"- #grp[Group{g}] Bullet {g}a with some words to fill the line properly here\n"
            f"- Bullet {g}b has more words so that it is a different line" for g in range(5))
        return f'#employer-role("{name}", "{kind}", "{dates}", none, rhythm: RHY)[\n{groups}\n]\n'
    def short(name, kind, dates):
        return (f'#employer-role("{name}", "{kind}", "{dates}", none, rhythm: RHY)[\n'
                '- Short one here\n- Short two here\n]\n')
    out = ""
    for e in ("Alpha", "Beta", "Gamma")[:n_employers]:
        out += (f'#employer("{e} Corp", "Town, ST", rhythm: RHY)[\n' + long_role("Lead Role", "Full-time", "2023 – 2024")
                + short("Mid Role", "Full-time", "2021 – 2023") + short("First Role", "Co-op", "2020") + "]\n")
    return out


REAL_PAGE = ('#set page(width: 21.59cm, height: 27.94cm, margin: 1.6cm)\n'
             '#set text(font: "Liberation Sans", size: 10pt)\n#set par(leading: 0.55em, spacing: 0.65em)\n'
             '#set list(spacing: 0.55em)\n')


def test_employer_boundary_reads_stronger_than_role_boundary_than_bullet_gap(tmp_path):
    w = _words(_build(tmp_path, _real_shape(), page=REAL_PAGE))
    pitch = _y(w, "two", 0)[2] - _y(w, "one", 0)[3]            # whitespace between two bullets
    bullet_to_role = _y(w, "Mid")[2] - _y(w, "Bullet", 9)[3]     # last bullet of Lead Role -> Mid Role head
    bullet_to_employer = _y(w, "Beta")[2] - _y(w, "two", 1)[3]   # last bullet of First Role -> next employer line
    assert bullet_to_employer > bullet_to_role > pitch, (bullet_to_employer, bullet_to_role, pitch)
    # the employer line stays glued to its own first role (not orphaned from it)
    below_employer = _y(w, "Lead", 1)[2] - _y(w, "Beta")[3]
    assert below_employer < bullet_to_role, (below_employer, bullet_to_role)


def test_verify_finds_no_group_proximity_or_entry_separation_warning(tmp_path):
    typ = _build(tmp_path, _real_shape(), page=REAL_PAGE)
    pdf = typ.with_suffix(".pdf")
    typst.compile(str(typ), output=str(pdf))
    run = subprocess.run([sys.executable, str(ROOT / "scripts" / "verify.py"), "--gates", str(typ), str(pdf),
                          "--root", str(tmp_path)], check=False, capture_output=True, text=True)
    out = run.stdout + run.stderr
    assert "group proximity" in out and "group proximity: entries barely" not in out, out
    assert not re.search(r"^(WARN|FAIL)\s+(group|section) proximity", out, re.MULTILINE), out
    ratios = [float(m) for m in re.findall(r'DETAIL group "[^"]*" p\d+ lines=\d+ internal=[\d.]+pt between=[\d.]+pt ratio=([\d.]+)', out)]
    assert ratios and min(ratios) >= 1.2, ratios


def test_explicit_employer_above_is_honoured_and_scaled_by_rhythm(tmp_path):
    def gap(r, above=""):
        body = ('#employer-role("R", "Full-time", "2023", none)[\n- Last bullet\n]\n'
                f'#employer("Zed", none{above}, rhythm: {r})[#employer-role("S", "Co-op", "2022", none)[- x]]\n')
        w = _words(_build(tmp_path, body))
        return _y(w, "Zed")[2] - _y(w, "Last")[3]
    assert gap(1.0, ", above: 30pt") > gap(1.0) + 5
    assert gap(2.0) > gap(1.0)
