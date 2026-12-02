// vitae template — fill the data, keep the system.
// Design rules: references/design/core.md · ATS rules: references/ats.md
// Verify after EVERY edit: python3 scripts/verify.py resume.typ 1 94 96

// ---------- Shared mechanics (templates/lib.typ) ----------
// The verified MECHANICS live in lib.typ and are imported, never re-typed:
// the entry emission order that keeps a date from floating to the end of the
// extraction, the one-paragraph skills row, the unbreakable mark+value box,
// the platform marks as inline SVG, the single-ROW alignment grid, the palette
// derivation. Each one is a verified answer to a trap in references/ats.md, and
// re-implementing one per CV is how a fixed trap comes back.
//
// The DEVICES below — the heading device, the header composition, the skills
// shape, the accent role — are deliberately NOT in the lib: they belong to the
// design FAMILY the recipe draws (references/design/families/<family>.md).
// What this template ships is a placeholder that belongs to no family, and
// shipping it as-is is the defect the whole system exists to prevent.
//
// HAND-OFF IS TWO FILES: this .typ and lib.typ beside it. Typst has no bundler.
#import "lib.typ": *
// vertical rhythm: 1.000 as designed; a tuner stretches every pt gap through it
#let rhythm = 1.000

// ---------- Tokens ----------
#let accent = rgb("#7d2231")        // one accent, ≥4.5:1 on white, survives B&W
// The harmonised mini-palette: an accent never travels alone, and the grays are
// biased toward its hue (a pure neutral gray beside a warm accent reads as a
// mismatch). `soft` is decorative only — never set text in it.
#let pal = derive(accent)
#let soft = pal.soft
#let muted = pal.ink
#let dark = pal.dark

#let ic-col = muted        // the family decides this colour (core.md)
#let mk = marks(ic-col)    // email · LinkedIn · GitHub · site, in every family

// Paper: "us-letter" (Canada/USA) or "a4" (most of the rest) — see regional.md
#set page(paper: "us-letter", margin: (x: 1.5cm, top: 1.2cm, bottom: 1.2cm))
#set page(..wd-page) if workday
// lang drives hyphenation/smart quotes: "en", "fr", "de"…
// PDF/UA-1 needs a document title: the person's name. Fill it once here; the header below reuses it.
#let doc-name = "Firstname Lastname"
#set document(title: doc-name, author: doc-name)
#set text(font: ("Carlito", "Noto Sans", "Liberation Sans"), size: 10.5pt,
  lang: "en", fill: dark, hyphenate: false)
// Primary fill-tuning knobs ↓ (±0.01-0.03em steps)
#set par(justify: false, leading: 0.573em, spacing: 0.653em)

// ---------- Primitives ----------
// One unbreakable block per section: never split across pages.
// `airy: true` = roomier rhythm for sparse pages of a multi-page version.
#let section(t, body, airy: false) = block(breakable: false,
  above: if airy { 19pt * rhythm } else { 16pt * rhythm }, below: 0pt)[
  #grid(columns: (auto, auto), column-gutter: 7pt, align: horizon,
    box(width: 4pt, height: 9pt, fill: accent),   // accent tick (vector: emits no text)
    text(font: ("Montserrat", "Noto Sans", "Liberation Sans"),
      size: 12.5pt, weight: "bold", fill: accent)[#upper(t)],
  )
  #v(3pt * rhythm)
  #line(length: 100%, stroke: 0.7pt + luma(180))  // single thin hairline
  #v(5pt * rhythm)
  #body
]

// Bold role + bold muted dates right; accent org + muted descriptor below.
// The MECHANIC (grid, emission order role -> date -> org line, sticky) is
// lib.typ's `entry`; the styling passed in is what a family owns. Whether the
// organization, the dates or neither carries the accent is the family's call.
// EDUCATION USES THIS SAME HELPER — one date convention per document.
#let job(role, org, dates, note, expected: false) = entry(role, org, dates, note, expected: expected,
  org-st: it => text(fill: accent, weight: "semibold", it),
  date-st: it => text(size: 9pt, fill: muted, weight: "bold", it),
  note-st: it => text(fill: muted, it),
  below: 4pt, rhythm: rhythm)

// Linear skill line — NEVER a data grid (ATS extracts grids column-by-column).
// French: use [#cat~:] for the non-breaking space before the colon.
// Markup (*bold*, #box) inside items only works if you pass [content],
// e.g. #skill("[Category]", [\[item\], *\[item\]*]) — a "string" renders it literally.
#let skill(cat, items) = srow(text(weight: "semibold")[#cat:], items)

#set list(marker: list-marker("dash", accent, bold: true), indent: 10pt,
  spacing: 0.785em, body-indent: 6pt)

// ---------- Header (centered; platform marks only, no generic icons) ----------
// The marks are vector and emit no text; the readable URL beside each one is
// what an ATS reads. Colour them per the chosen family (core.md § Contact icons).
#align(center)[
  #text(font: ("Montserrat", "Noto Sans", "Liberation Sans"),
    size: 23pt, weight: "bold")[#doc-name]
  #v(-2pt)
  // Title and degree only as the facts state them; check protected titles (rule 4).
  #text(size: 11pt, fill: accent, weight: "medium")[[Target title, as in the facts or posting] — [Degree, always when stated]]
  #v(-4pt)
  #text(size: 9.5pt, fill: muted)[
    #contact(none)[\[City, Region\]]
    #h(5pt)#drawn-marker("dot", auto)#h(5pt) #contact(none)[#link("tel:+15555550100")[(555) 555-0100]]
    #h(5pt)#drawn-marker("dot", auto)#h(5pt) #contact-rows(2)#contact(mk.mail)[#link("mailto:me@example.com")[me\@example.com]] \
    #contact(mk.web)[\[profile or portfolio — only if in the facts\]]
  ]
]

// ---------- Profile ----------
// Workday mode (--input workday=1): drops Profile/Summary, tracks the section name.
#let section = wd-section(section)
// Profile: only what the facts state (role, field, level, outcome); length follows
// the facts; no trait sentence.

// Tip: #box[*[term]*] keeps a fragile token unbroken.
#section("Profile", summary: true)[
[Role and field, as the facts state them.] [Strongest verifiable fact from the
facts, with its number if the facts give one.] [One sentence the facts support,
with the field's key terms in *bold*.]
]

// ---------- Experience in the target field FIRST ----------
// Roles and bullets: only as many as the facts give; drop a role or section the facts don't support.
#section("[Target-field] Experience")[

#job("[Role]", "[Employer]", "[Mon YYYY or YYYY, as stated] – [Mon YYYY or YYYY, as stated, or present]",
  "[City, Region] · [descriptor, only if the facts or the employer's site say it] · [contract or mode, if stated]")
- [Action verb] [what, from the facts][, outcome, if stated].
- [Action verb] [what, from the facts][, outcome, if stated].
- [Action verb] [what, from the facts][, outcome, if stated].
- [Action verb] [what, from the facts][, outcome, if stated].

#job("[Role]", "[Employer]", "[Mon YYYY or YYYY, as stated] – [Mon YYYY or YYYY, as stated]",
  "[City, Region] · [descriptor, only if stated] · [contract or mode, if stated]")
- [Action verb] [what, from the facts][, outcome, if stated].
- [Action verb] [what, from the facts][, outcome, if stated].
- [Action verb] [what, from the facts][, outcome, if stated].
- [Action verb] [what, from the facts][, outcome, if stated].

#job("[Role]", "[Employer]", "[Mon YYYY or YYYY, as stated] – [Mon YYYY or YYYY, as stated]",
  "[City, Region] · [descriptor, only if stated] · [contract or mode, if stated]")
- [Action verb] [what, from the facts][, outcome, if stated].
- [Action verb] [what, from the facts][, outcome, if stated].
- [Action verb] [what, from the facts][, outcome, if stated].
]

// ---------- Off-target roles: separated, honest, never leading ----------
// Roles and bullets: only as many as the facts give; drop a role or section the facts don't support.
#section("Other Experience")[
#job("[Role]", "[Employer]", "[Mon YYYY or YYYY, as stated] – [Mon YYYY or YYYY, as stated]",
  "[City, Region] · [descriptor, only if stated] · [contract or mode, if stated]")
- [Action verb] [what, from the facts][, outcome, if stated].
- [Action verb] [what, from the facts][, outcome, if stated].
- [Action verb] [what, from the facts][, outcome, if stated].
]

// ---------- Education: the SAME entry shape as the jobs (dates right-flush) ----------
// One date convention per document. TWO verified conditions keep this
// bullet-less entry's date from floating to the end of the extraction, and
// both are needed (references/ats.md): (1) a line of text AFTER the date in
// the emission order — the institution + descriptor line below; (2) a date
// run about as WIDE as the other right-flushed dates: "2015 – 2019" and
// "Graduated 2019" extract in place, a bare "2019" or "Jun 2019" is narrow
// enough to fall out of the date column and gets emitted last (verified both
// ways). Never un-align the date to fix that trap. Re-run the date grep after
// any layout change.
#section("Education")[
#job("[Credential, as printed]", "[Institution]", "[YYYY] – [YYYY]",
  "[City, Region] · [one real fact the facts give: course, mention or grade] · [second fact the facts give, if any]")
]

// ---------- Skills: a few rows, one per category the facts support, items as the facts word them (no gloss, no expansion); fewer rows when facts are thin ----------
#section("Technical Skills")[
#skill("[Category from the facts]", "[item], [item], [item], [item], [item]")
#skill("[Category from the facts]", "[item], [item], [item], [item]")
#skill("[Category from the facts]", "[item], [item], [item], [item], [item], [item]")
]

// ---------- Languages: as the facts state them; "Bilingual" only if two are fluent/native. Keep only if the facts list a language beyond the CV's own, or the market/posting asks; else delete the section ----------
// Optional section: keep it only per the Languages rule in references/steps/4-draft.md, otherwise delete it.
#section("Languages")[
[Language] ([level as stated]) #h(8pt)#drawn-marker("dot", accent)#h(8pt) [Language] ([level as stated])
]

// ---------- 2-page version recipe ----------
// 1. Under Profile, optionally a highlights block: linear lines (never a grid),
//    "– item" chips separated by #h(14pt), only items that repeat nothing.
// 2. Fuller bullets (as many as the facts give per role), languages with the
//    levels as stated.
// 3. Place a deliberate #pagebreak() at the section boundary that leaves
//    page 1 fullest (typically after Education); page assignment must be
//    deterministic, never left to auto-flow.
// 4. Balance unequal pages: #set text/#set par are document-global — re-set
//    them locally after the #pagebreak(), and/or use section(..., airy: true)
//    on the sparse page. Re-run the fill measurement on EVERY page.
