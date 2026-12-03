// vitae — shared MECHANICS. Import with `#import "lib.typ": *`.
//
// WHAT BELONGS HERE and what does not is the whole point of this file:
//
//   MECHANICS live here — the constructs whose *correctness* was verified once
//   and must never be re-derived: the emission order that keeps a date from
//   floating to the end of the extraction, the one-paragraph skills row, the
//   unbreakable mark+value box, the platform marks (fetched into
//   `icons.typ` at build time by scripts/harvest_icons.py), the
//   single-ROW alignment grid. Each one is a verified answer to a trap in
//   references/ats.md. Re-implementing one per family is how a fixed trap
//   comes back.
//
//   DEVICES DO NOT live here — section heading devices, header composition,
//   glyphs, colour roles, the *shape* of the skills row, the fonts. Those are
//   the property of each design family (references/design/families/<id>.md). Mutualising them rebuilds the attractor this whole system
//   exists to break: every CV out of the skill would look like the same CV.
//   A primitive here therefore never chooses a colour, a size or a face — it
//   takes them as parameters, or takes already-styled content.
//
// The hand-off is TWO files: the .typ and this lib.typ beside it (Typst has no
// bundler). Ship both, or inline this file into the .typ before delivering.

// ---------------------------------------------------------------- geometry
// hrow — the single-ROW alignment grid. Safe for extraction (references/ats.md:
// the ban is on multi-ROW data grids). Used by `entry` and by single-row header blocks. The
// swiss-grid / editorial-serif / keyline-corporate / clause-index headers are NOT hrow: they use `header-two-row`
// (default: a name row, then title | contact, so no contact line shares a y-band with the name).
#let hrow(a, b, cols: (1fr, auto), gutter: 14pt,
          align-cells: (left + bottom, right + bottom),
          above: auto, below: auto) = block(above: above, below: below,
  grid(columns: cols, column-gutter: gutter, align: align-cells, a, b))

// header-two-row — the two-zone header of swiss-grid / editorial-serif / keyline-corporate / clause-index.
// `align` picks the layout (ATS tradeoff, references/design/core.md):
//   "top" (DEFAULT, ATS-safe): the name on its OWN row (spanning both columns), then title left | contact block right.
//     The contact block never shares a y-band with the name (OCR, y-sorting and grid extractors merge lines that do).
//   "bottom": name + title stacked on the left, contact block on the right, both bottom-aligned, so the contact
//     block's last line sits on the title's baseline and its top rises beside the name (about 11-21 pt of header
//     height saved). The contact block then SHARES y-bands with the name: use it only when verify's name-line
//     check (`pdftotext -layout`) is clean.
// Reading order in the content stream stays name, title, contact in both. The contact column takes the block's
// natural width up to `cap` of the measure, so a long contact list wraps inside its column and never crushes the
// title; the block declares its rows with `contact-rows(n)`, and the contact-line gate FAILs when it wraps past them.
#let header-two-row(name, title, contact, row-gutter: 6pt, cap: 55%, gutter: 14pt, align: "top") = layout(size => {
  let w = calc.min(measure(contact).width, size.width * cap)
  if align == "bottom" {
    // ONE row, two cells, both bottom-aligned: the left cell stacks name then title (the title is its last line), the
    // right cell is the contact block. Emission order stays name, title, contact (a rowspan would emit the contact
    // before the title). A contact block taller than the left column pulls the title down onto its last line.
    grid(columns: (1fr, w), column-gutter: gutter, align: (left + bottom, right + bottom),
      {
        set par(spacing: 0pt)
        name
        v(row-gutter)
        title
      },
      contact)
  } else {
    assert(align == "top", message: "header-two-row: align must be \"top\" or \"bottom\"")
    grid(columns: (1fr, w), column-gutter: gutter, row-gutter: row-gutter, align: (left + top, right + top),
      grid.cell(colspan: 2, name), title, contact)
  }
})

// photo — a header photo, cropped to a box. Vector/raster image, emits no
// text. Only families whose header has a right-hand cell take one, and only
// where the target market expects one (references/regional.md).
// PDF/UA-1 wants every image either described or marked decorative: `alt: none` (default) marks the photo a
// layout artifact; pass `alt: [the description]` to have it read out.
#let photo(path, w: 2.6cm, radius: 0pt, alt: none) = box(clip: true, radius: radius,
  if alt == none { pdf.artifact(kind: "layout", image(path, width: w)) } else { image(path, width: w, alt: alt) })

// nb — an unbreakable mark+value pair. The `~` is the non-breaking space: the
// mark can never be orphaned at a line end, and the box keeps the pair from
// being split. Every icon/logo beside a contact value goes through this.
// A mark of `none` (its data could not be fetched; `marks` then drops ALL of them) drops the mark AND the
// nbsp, leaving the value alone — no stray leading space.
// `ghost`: see gate-icons below (a drawn icon switched off, height kept).
#let ghost = "ghost"
// `nb` is the general mark+value primitive (Languages, skills, any inline pair). It is NOT tagged.
// `contact` is `nb` for a header contact item: it also tags <vitae-contact> (page, x, y of its start;
// pure metadata, no layout effect) so verify.py can count the rows the contact block really occupies.
// A family that designs more than one row (a column, a two-line block) says so with `contact-rows(n)`;
// without it the block is declared to be ONE row, and an item that wraps onto another line is a FAIL.
// Every contact item (city and phone included) goes through `contact`; nothing else does.
// The mark sits in a zero-size box on the item's BASELINE (a box's bottom edge rests on it), so its y is
// the baseline whatever the height of the icon or glyph beside it.
#let contact-mark = box(width: 0pt, height: 0pt, context [#metadata((kind: "contact", text: "", page: here().position().page,
  x: here().position().x.pt(), y: here().position().y.pt())) <vitae-contact>])
#let contact-rows(n) = [#metadata((kind: "contact-rows", rows: n)) <vitae-contact-rows>]
#let nb-item(tag, mark, value) = {
  if mark == none { box[#tag#value] }
  else if mark == ghost { box[#tag#box(width: 0pt, height: 7.4pt, baseline: 1.4pt)#value] }
  else { box[#tag#mark~#value] }
}
#let nb(mark, value) = nb-item([], mark, value)
#let contact(mark, value) = nb-item(contact-mark, mark, value)

// ------------------------------------------------------------ workday mode
// `typst compile --input workday=1 resume.typ` builds the PARSE-ONLY copy for
// Workday's "Autofill with résumé" button (references/workday.md): every
// `entry` stacked one field per line, the Profile/Summary section omitted, no
// city in education descriptors. The default build (flag absent) is
// byte-for-byte the normal CV. Upload this copy to autofill, fix the remaining
// fields by hand, then replace the attachment with the real CV before submitting.
#let workday = sys.inputs.at("workday", default: "0") == "1"
// Name of the section being laid out (kept only in workday mode) so `entry`
// can tell experience from education and volunteering.
#let wd-section-name = state("wd-section-name", "")
// Section titles are matched after normalisation (lowercase, accents stripped,
// "&"/"et"/"und"/... kept as listed words, spaces collapsed) against the lists
// below: EN, FR, DE, ES, IT, PT. A title not in a list is handled with a
// template-level override, comma lists on the command line:
//     --input workday-omit="my profile title"   (sections dropped)
//     --input workday-edu="my education title"  (education: city stripped)
//     --input workday-keep="my projects title"  (volunteer/projects: plain entry)
// Override values are normalised the same way and ADD to the built-in lists.
#let wd-plain(c) = if type(c) == str { c } else if type(c) == content {
  if c.has("text") { c.text } else if c.has("children") {
    c.children.map(wd-plain).join()
  } else if c.has("body") { wd-plain(c.body) } else if c.has("child") { wd-plain(c.child)   // styled: text(..)[..], a set/show rule
  } else if c == [ ] { " " } else { "" }
} else { "" }
#let wd-norm(t) = {
  let s = lower(wd-plain(t))
  for (a, b) in (("àáâãä", "a"), ("èéêë", "e"), ("ìíîï", "i"), ("òóôõö", "o"),
                 ("ùúûü", "u"), ("ç", "c"), ("ñ", "n"), ("ß", "ss"), ("œ", "oe")) {
    for ch in a.clusters() { s = s.replace(ch, b) }
  }
  s = s.replace(regex("\\s+"), " ").trim()
  // A section number the source prints before the title ("1 Profil", "2.1. Summary", "01 — Profile", "II. Profil")
  // is not part of the name: the lists below hold bare titles.
  s.replace(regex("^(\\d{1,2}(\\.\\d{1,2})*[.):]?|[ivx]{1,4}[.)])(\\s*\\p{Pd})?\\s+"), "").trim()
}
#let wd-over(key) = sys.inputs.at(key, default: "").split(",").map(wd-norm).filter(x => x != "")
#let wd-omit = ("profile", "summary", "professional summary", "career summary",
  "about", "about me", "profil", "profil professionnel", "sommaire", "resume",
  "resume de carriere", "a propos", "kurzprofil", "profil", "berufsprofil",
  "zusammenfassung", "ueber mich", "perfil", "perfil profesional", "resumen",
  "sobre mi", "profilo", "profilo professionale", "riepilogo", "chi sono",
  "resumo", "perfil profissional", "sobre mim",
  "objective", "career objective", "professional objective", "personal statement",
  "executive summary", "professional profile", "personal profile", "career profile",
  "objectif", "objectif de carriere", "objectif professionnel", "profil de carriere",
  "berufsziel", "karriereziel", "objetivo", "objetivo profesional", "objetivo de carrera",
  "obiettivo", "obiettivo professionale", "obiettivo di carriera",
  "objetivo de carreira", "objetivo profissional") + wd-over("workday-omit")
#let wd-edu-names = ("education", "education & training", "education and training",
  "academic background", "formation", "formation et etudes", "etudes", "education",
  "scolarite", "formation academique", "ausbildung", "studium", "bildung",
  "akademische ausbildung", "formacion", "formacion academica", "educacion",
  "estudios", "formazione", "istruzione", "istruzione e formazione", "studi",
  "formacao", "formacao academica", "educacao", "ensino") + wd-over("workday-edu")
// Compound titles ("Education & Certifications", "Education et formation",
// "Formation et certifications") are matched too: the normalised title CONTAINS
// one of these stems as a whole word (word-boundary regex), so "Educational
// outreach" or "Reformation" do not match.
#let wd-edu-stems = ("education", "formation", "etudes", "scolarite", "ausbildung",
  "studium", "bildung", "formacion", "educacion", "formacao", "educacao", "formazione",
  "istruzione", "academic background")
#let wd-keep-names = ("volunteer", "volunteering", "volunteer experience",
  "involvement", "community involvement", "community", "benevolat", "implications",
  "implication", "engagement", "engagements", "implication communautaire",
  "ehrenamt", "ehrenamtliches engagement", "voluntariado", "volontariato",
  "volunteer work", "volunteering experience", "leadership", "leadership & involvement",
  "leadership and involvement", "benevole", "engagement benevole",
  "engagement communautaire", "benevolat et implication") + wd-over("workday-keep")
// Projects have no Workday field: the section is DROPPED from the parse copy
// (measured: otherwise swallowed into the last job's description). A title
// given to `workday-keep` is exempt from the drop and laid out as plain entries.
#let wd-projects = ("projects", "selected projects", "projets", "projets personnels",
  "projekte", "proyectos", "progetti", "projetos", "personal projects")
#let wd-keeps(sec) = wd-norm(sec) in wd-keep-names
#let wd-is-edu(sec) = {
  let n = wd-norm(sec)
  n in wd-edu-names or wd-edu-stems.any(k => n.contains(regex("(^|[^a-z])" + k + "($|[^a-z])")))
}
// A placeholder education descriptor starts with a city ("City · ..."): drop
// that first segment (Workday reads a city-only descriptor as a phantom school)
// ONLY when it has a place shape: letters/spaces/.'-, optionally ", Region" or
// " (Region)", at most 40 chars, no digits. "GPA 3.8 · Dean's list" is kept.
// Limit: a one-word non-place first segment ("Honours · 2019") is
// indistinguishable from a city and is dropped.
#let wd-place = regex("^[\\p{L} .'-]+(, [\\p{L} .'-]+| \\([^)]+\\))$")
#let wd-nocity(note) = if type(note) == str and note.contains(" · ") {
  let parts = note.split(" · ")
  let first = parts.first()
  if first.len() <= 40 and first.contains(wd-place) { parts.slice(1).join(" · ") } else { note }
} else { note }
// Page pinning for the parse copy (measured on a real tenant, references/workday.md):
//  - Workday copies each job description as the PHYSICAL PDF lines, so the page is
//    40cm wide and sections are laid out across all of it: every bullet is one line.
//  - The header must stay at Letter content width, or its right-hand contact column
//    moves AFTER the experience in the reading order. So the page gets an extra
//    right margin of (40cm - Letter width) and `wd-section` lets each section
//    overflow it (width: 100% + wd-extra).
//  - Workday DROPS THE LAST LINE OF EACH PAGE: one page of free height (height: auto).
// Families apply it with ONE line right after their `#set page(...)`:
//     #set page(..wd-page) if workday
// (`set` inside `if {}` is block-scoped in Typst, so it must be the `if` suffix form.)
// Assumes a US-Letter family (21.59cm). The right margin is the family's own side
// margin x plus the extra width: a family whose x is not 1.5cm uses
//     #set page(..wd-page-x(2.0cm)) if workday
// (same x as its own page margin; avant-poster passes its `mx`).
#let wd-extra = 40cm - 21.59cm
#let wd-page-x(x) = (width: 40cm, height: auto, margin: (right: wd-extra + x))
#let wd-page = wd-page-x(1.5cm)
// Opt-in accent band: a solid, text-free vertical strip down the LEFT page edge,
// full page height. Use it as `#set page(background: accent-band(accent)) if band`.
// It lives in the page background, outside the text flow, and carries no text, so
// extraction (default and -layout) is identical with and without it. Not checked at
// compile time: `width` (8mm) + 4mm clearance = 12mm of left margin is required; the
// eligible families all have >= 15mm, and pick_design.py --band gates the family list.
#let accent-band(c, width: 8mm) = place(left + top,
  rect(width: width, height: 100%, fill: c, stroke: none))
// Verification markers — PURE METADATA, no layout effect. `head-mark` tags an
// entry head / skill label and `sec-mark` a section title with their page and
// position; scripts/verify.py reads them with `typst query` (<vitae-head>,
// <vitae-sec>) to measure grouping (head -> sub-lines vs sub-lines -> next
// block), date adjacency and duplicate names. They never move a line.
// `part-mark` tags the two other cells of an `entry` (<vitae-part>): the date
// cell ("date") and the line under the head ("org": org and/or descriptor),
// each with its page, the x/y where its first glyph starts and the measured
// size of the cell content. verify.py finds the date's words in the PDF BY
// POSITION from it (never by guessing what a date looks like) and checks the
// order pdftotext reads them in. An entry head carries `dated`: false when
// the entry was given no date, so "no date marker" is told apart from "a lib
// without part markers".
#let head-plain(c) = if type(c) == str { c } else if c == [ ] { " " } else if c.has("text") { c.text } else if c.has("body") { head-plain(c.body) } else if c.has("child") { head-plain(c.child) } else if c.has("children") { c.children.map(head-plain).join("") } else { "" }
// `expected: true` or `expected: "YYYY-MM"` (entry only) declares a date that is an expected / planned one (a degree
// not yet earned): the mark then carries `expected` (as given) and the date text as `dates`; verify.py compares them
// with today (the year for `true`, the month for "YYYY-MM").
#let head-mark(kind, label, org: none, dated: none, expected: false, dates: none) = context [#metadata((
  kind: kind, text: head-plain(label), org: if org == none { "" } else { head-plain(org) },
  page: here().position().page, x: here().position().x.pt(), y: here().position().y.pt())
  + if dated == none { (:) } else { (dated: dated, anchor: true) }
  + if expected != false and expected != none { (expected: expected, dates: if dates == none { "" } else { head-plain(dates) }) } else { (:) }) <vitae-head>]
#let part-mark(kind, c, extra: (:)) = context {
  let p = here().position()
  let m = measure(c)
  [#metadata((kind: kind, text: head-plain(c), page: p.page, x: p.x.pt(), y: p.y.pt(),
    w: m.width.pt(), h: m.height.pt()) + extra) <vitae-part>]
}
// The separator content as given, minus its outer spaces (sequence ends or
// plain-text padding); styling and non-text content (a box, a glyph) are kept.
#let trim-sep(c) = {
  if c == none { return none }
  if type(c) == str { return c.trim() }
  let blank(k) = k == [ ] or (k.has("text") and type(k.text) == str and k.text.trim() == "")
  let kids = if c.has("children") { c.children } else { (c,) }
  while kids.len() > 0 and blank(kids.first()) { kids = kids.slice(1) }
  while kids.len() > 0 and blank(kids.last()) { kids = kids.slice(0, -1) }
  if kids.len() == 0 { none } else { kids.join() }
}
#let has-text(c) = { let t = if c == none { none } else { head-plain(c) }; type(t) == str and t.trim() != "" }
// `bullet-marked` tags a list marker (<vitae-bullet>): the page and the x/y where the
// bullet starts. verify.py finds each bullet's lines by position from it, to FAIL a
// wrapped bullet whose last line is a few characters alone. `list-marker` carries it (only for
// `#set list(marker: ..)`); a family drawing its own list marker wraps it: `marker: bullet-marked(box(..))`.
// `drawn-marker` itself is untagged: it is also the inline separator dot of contact and Languages lines.
#let bullet-marked(c) = [#context [#metadata((text: "", kind: "bullet",
  page: here().position().page, x: here().position().x.pt(), y: here().position().y.pt())) <vitae-bullet>]#c]
// `summary: true` (a `section` argument, see wd-section) declares the section as the summary / profile: the mark
// then carries `summary`, and verify.py WARNs a figure of it repeated in a bullet.
#let sec-mark(t, summary: false) = context [#metadata((
  text: head-plain(t), page: here().position().page, y: here().position().y.pt())
  + if summary { (summary: true) } else { (:) }) <vitae-sec>]

// Wrap a family's own `section` so workday mode drops the Profile/Summary and
// records the section name. Call once, right after the family defines `section`:
//     #let section = wd-section(section)
// Identity when the flag is absent.
// `summary: true` is read here, so no family's `section` needs to know it.
#let wd-section(f) = if not workday {
  (t, body, summary: false, ..args) => { sec-mark(t, summary: summary); f(t, body, ..args) }
} else {
  (t, body, summary: false, ..args) => if wd-norm(t) in wd-omit or (wd-norm(t) in wd-projects and wd-norm(t) not in wd-keep-names) { none } else {
    wd-section-name.update(t)
    block(width: 100% + wd-extra, f(t, body, ..args))
  }
}

// section — the section block: heading, optional rule, then the body, all in ONE unbreakable block (the section is never
// split across pages, and the heading is never left alone at a page bottom). A family either defines its own `section`
// or builds on this one: `#let section = wd-section(section.with(...))`. It never chooses a colour, size or face:
// `title-st` styles the heading, `stroke` is the rule's stroke (e.g. `0.6pt + soft`), `mark` is an optional leading
// glyph already styled by the caller (e.g. `box(width: 7pt, height: 7pt, fill: accent, baseline: 0pt)`).
//   rule: "above"  a full-width rule ABOVE the heading (the boundary device of most families); `above-gap` sits between
//                  rule and heading. The default.
//         "inline" NO rule above: heading, then a thin rule filling the REST of the heading's own line, centred on the
//                  text's x-height middle (`lift`, in em above the baseline). Saves the rule line's height; verify counts
//                  a rule that starts on the heading line to the right of the text as the boundary device.
//         none     no rule (whitespace only; verify FAILs a page with no device at all).
#let section(t, body, rule: "above", stroke: 0.6pt + luma(190), title-st: it => text(weight: "bold", it),
             mark: none, mark-gap: 7pt, lift: 0.30em, inline-gap: 8pt, above: 16.5pt, above-gap: 4pt, below: 8pt,
             rhythm: 1.0, airy: false) = {
  assert(rule in ("above", "inline", none), message: "section: rule is \"above\", \"inline\" or none")
  block(breakable: false, above: above * rhythm * if airy { 1.25 } else { 1 }, below: 0pt)[
    #if rule == "above" { line(length: 100%, stroke: stroke); v(above-gap * rhythm) }
    #if mark != none { mark; h(mark-gap) }#title-st(t)#if rule == "inline" {
      h(inline-gap); box(width: 1fr, height: 0pt, baseline: -lift, line(length: 100%, stroke: stroke))
    }
    #v(below * rhythm)
    #block(above: 0pt, below: 0pt, width: 100%, body)
  ]
}

// Workday recognises an in-progress job ONLY when its end is the English word
// "Present" (references/workday.md rule 6): any localised word ("présent",
// "aujourd'hui", "actualidad"...) leaves Location empty, never ticks "I
// currently work here" and invents an end date. A trailing present-type word
// in a STRING date run is rewritten to "Present"; content is left untouched.
#let wd-present-re = regex("(?i)\\b(?:present|current|now|présent|aujourd['’]hui|à ce jour|en cours|actualidad|presente|atual|atualidade|oggi|heute|derzeit)$")
// French « févr. » is not recognised (Workday falls back to January); the full
// « février » is (references/workday.md rule 9).
#let wd-present(d) = if type(d) == str { d.trim().replace(wd-present-re, "Present").replace(regex("(?i)\bfévr\."), "février") } else { d }

// entry-clr / entry-above — the two measured quantities `entry` and `employer-role` share (both need a
// `context`): `entry-clr` is the smallest role-baseline -> org-line-top distance at which the role row's
// descender box and the org line's ascender box do not touch; `entry-above` is the gap ABOVE an entry
// (`above` as given, else the formula below, never scaled by `rhythm` here: the caller scales an explicit one).
#let entry-clr(role-st, date-st, org-st, meta-size) = {
  let ht(c) = measure(c).height
  let dsc(st) = ht(st(text(top-edge: "baseline", bottom-edge: "descender")[gy]))
  let o(t) = ht(text(size: meta-size, org-st(text(top-edge: t, bottom-edge: "baseline")[Hd])))
  calc.max(dsc(role-st), dsc(date-st)) + o("ascender") - o("cap-height")
}
#let entry-above(above, clr, gap, lift, grp: 0pt) = {
  // The list-item gap (`#set list(spacing:)`, the leading when unset): the entry gap is at least 1.25x it
  // (+0.1em), so line leading < item gap < entry gap holds (the gate wants the entry gap >= 1.2x the
  // largest gap inside an entry). `grp`: the extra gap a `grp-gap` adds inside a role (the largest gap inside
  // it is then the list gap + `grp`), so a role boundary still clears 1.2x it.
  let li-gap = (if list.spacing == auto { par.leading.to-absolute() } else { list.spacing.to-absolute() }) + grp
  if above != auto { above } else {
    calc.max(1.4 * par.leading.to-absolute(), clr + gap.to-absolute() + lift.to-absolute(),
             1.25 * li-gap + 0.1em.to-absolute())
  }
}

// ---------------------------------------------------------------- entries
// entry — the ONE experience/education entry mechanic, and the only place the
// emission order is decided:
//
//     role (left)  →  date (right, same grid ROW)  →  org + descriptor line
//
// Both verified conditions of the orphaned-date trap live in that order
// (references/ats.md): (a) a line of text comes AFTER the date in the emission
// order — the org/descriptor line below; (b) the caller passes a date run as
// WIDE as the others on the page ("2015 – 2019", never a bare "2019"). Never
// reorder the three, and never un-align a date to fix an extraction problem:
// one date convention per document.
//
// EDUCATION USES THIS SAME HELPER. A separate education shape is what put one
// date mid-line while every other date was flush right; that workaround is
// retired.
//
// Styling is injected as `it => …` functions so the family owns every visual
// decision (which element carries the accent, the sizes, the faces) while the
// order and the grid stay here. Defaults reproduce the neutral entry.
#let entry(role, org, dates, note,
           role-st: it => text(size: 11pt, weight: "bold", it),
           date-st: it => text(size: 9pt, weight: "bold", it),
           org-st: it => text(weight: "semibold", it),
           note-st: it => it,
           sep: [ — ], meta-size: 9pt, gap: 1.5pt,
           above: auto, lift: 0.1em, below: 5.5pt, rhythm: 1.0, expected: false,
           // date-inline: true forces the inline date (one consistent date style per document; inline is the extractor-safe form)
           date-inline: false) = context {
  // `rhythm` (the family's `#let rhythm`) stretches the inter-block gaps of the entry (`above`,
  // `below`); `gap` and `lift` are font clearances inside it and stay as given.
  let below = below * rhythm
  let above = if above == auto { auto } else { above * rhythm }
  // In-head spacing, measured from the faces in use (no ambient block spacing:
  // the head row is wrapped so `par.spacing` never lands between role and org).
  // `clr` is the smallest role-baseline -> org-line-top distance at which the
  // role row's descender box and the org line's ascender box (what pdftotext
  // boxes) do not touch; `gap` is the clearance kept on top of it. Both
  // reading-order conditions depend on that box gap staying > 0.
  let clr = entry-clr(role-st, date-st, org-st, meta-size)
  // Gap ABOVE the entry (to the previous entry's last line): at least 1.4x the
  // body leading (the gap between two wrapped lines inside the entry; a clearly
  // larger step than the bullet pitch, still below the section gap), at
  // least the role -> org distance plus `lift` (the previous entry's last line
  // usually has descenders, the role line usually none), so the head never
  // sits closer to the previous entry than to its own org line.
  // The list-item gap (`#set list(spacing:)`, the leading when unset): the entry gap is at least 1.25x it
  // (+0.1em), so line leading < item gap < entry gap holds, with the entry still reading as one unit
  // (the gate wants the entry gap >= 1.2x the largest gap inside an entry) when a family opens its
  // item gap above its leading.
  let ab = entry-above(above, clr, gap, lift)
  let dated = has-text(dates)
  let line = [#org-st(org)#if note != none [#note-st([#sep#note])]]
  let has-line = has-text(org) or has-text(note)
  // DATE ANCHOR. pdftotext — and the ATS extractors that cluster lines the
  // same way — reads a right-flushed date in place only when a text line set
  // under it overlaps its x-range; otherwise the date is a column of its own,
  // emitted after the org line, the next entry, or at the very end of the
  // page (references/ats.md, Entry-with-no-bullets trap). The one line that
  // reliably anchors it is the entry's own org/descriptor line running under
  // the date (measured: bullets that reach under it still let a short org
  // line be read first). So the decision is LOCAL to the entry: unless that
  // line is one line that runs under the date (see the test below), the date is set INLINE after
  // the role, on the role line — one line, which every extractor reads in
  // order; the separator stays on the role line and the date is one box, so a
  // wrap never opens a line with the separator. Inputs are natural widths
  // (`measure`) and the column width (`layout`), never a position: the answer
  // does not depend on the page, the layout converges, each entry is O(1).
  let anchored = dated
  let sc = trim-sep(sep)
  let date-mark(inline) = part-mark("date", date-st(dates), extra: if inline { (inline: true) } else { (:) })
  // the inline separator and date never make the role line taller than the
  // role alone: their line box is cut to the role's own height above baseline
  let ascent = measure(role-st(text(bottom-edge: "baseline")[H])).height
  let head(inline) = grid(columns: (1fr, auto), align: (left + bottom, right + bottom),
    if inline [#head-mark("entry", role, org: org, dated: dated, expected: expected, dates: dates)#role-st(role)#text(top-edge: ascent,
      bottom-edge: "baseline")[#if sc != none [~#sc] #box[#date-mark(true)#date-st(dates)]]]
    else [#head-mark("entry", role, org: org, dated: dated, expected: expected, dates: dates)#role-st(role)],
    if inline { [] } else if dated [#date-mark(false)#date-st(dates)] else { date-st(dates) })
  let plain = block(above: ab, below: below, sticky: true)[
    #block(spacing: 0pt, if not anchored { head(false) } else { layout(size => context {
      // right-flushed only when, measured: the role fits its cell on ONE line
      // (a wrapped role sets the date beside its LAST line), and the org line
      // is ONE line (no wrap: its first line is all of it) that runs under the
      // date. Anything else — no line, a short line, a line that wraps (its
      // first line may stop short of the date), a wrapping role — goes inline.
      let dw = measure(date-st(dates)).width
      let lw = if has-line { measure(text(size: meta-size, line)).width } else { 0pt }
      let right = not date-inline and (measure(role-st(role)).width <= size.width - dw
        and lw >= size.width - dw + 0.5pt and lw <= size.width)
      head(not right)
    }) })
    #v(clr + gap)
    #text(size: meta-size)[#if has-line { part-mark("org", line) }#line]
  ]
  if not workday { plain } else {
    // Workday parse-only copy: one field per line, Employer / Title / Dates
    // (education: School / Degree / Dates), then the descriptor line.
    // Volunteer/involvement/projects sections keep the plain entry.
    let sec = wd-section-name.get()
    if wd-keeps(sec) { plain } else {
      let note = if note != none and wd-is-edu(sec) { wd-nocity(note) } else { note }
      block(above: ab, below: below, sticky: true)[
        #par[#org-st(org)#linebreak()#role-st(role)#linebreak()#date-st(wd-present(dates))]
        #if note != none [
          #v(gap)
          #text(size: meta-size)[#note-st(note)]
        ]
      ]
    }
  }
}

// employer — a multi-role employer: ONE employer line (name, place), then the roles
// stacked under it, indented. Use it when the same employer had 2+ roles or terms
// (promotion, co-op then full-time); a single role stays a plain `entry`.
//
//     #employer("Acme Corp", "Springfield, ST", rhythm: rhythm)[
//       #employer-role("Developer", "Full-time", "2022 – 2024", none, rhythm: rhythm)[
//         - Built the thing
//       ]
//       #employer-role("Developer Intern", "Co-op", "2021", none, rhythm: rhythm)[
//         - Built a smaller thing
//       ]
//     ]
//
// The employer line is `sticky` (never left alone at a page bottom) and is a plain
// line of text before the first role's date, so the reading order stays
// employer -> role -> date. Styling is injected like `entry`'s: `name-st` / `place-st`
// are `it => …` functions; the defaults are neutral: the name is 12pt bold, one step above the
// roles' 11pt bold, so the employer reads as the level above them.
#let employer(name, place, body, name-st: it => text(size: 12pt, weight: "bold", it),
              place-st: it => it, sep: [ — ], above: auto, below: 5pt, indent: 8pt, rhythm: 1.0) = context {
  // `above`: the gap over the employer line when it follows earlier content (an employer boundary reads
  // stronger than a role boundary, which reads stronger than a bullet gap): by default one step (1.35x)
  // over the role gap `employer-role` computes (grp-gap headroom included), scaled by `rhythm`; an explicit
  // one is scaled too. `below` stays tight: the line is glued to its first role.
  let ab = if above == auto { 1.35 * entry-above(auto, entry-clr(it => text(size: 11pt, weight: "bold", it),
    it => text(size: 9pt, weight: "bold", it), it => text(weight: "semibold", it), 9pt), 1.5pt, 0.1em,
    grp: 0.3em.to-absolute()) * rhythm } else { above * rhythm }
  block(above: ab, below: below * rhythm, sticky: true)[#head-mark("employer", name)#name-st(name)#if has-text(place) [#place-st([#sep#place])]]
  // the roles sit in one block: the first role's `above` is dropped at its start (it keeps the tight `below`
  // gap under the employer line), every later role's `above` is the regular entry gap
  block(above: 0pt, below: 0pt, width: 100%, pad(left: indent, body))
}

// employer-role — one role under an `employer`: an `entry` (title, employment type in the org
// slot, dates, optional descriptor) followed by its bullets, UNBREAKABLE as a unit
// like every entry (the section holds it whole; the gate counts a split as a FAIL).
// `kind` is the employment type ("Co-op", "Full-time", "Part-time"). Styling and the
// remaining parameters pass straight to `entry` (`role-st`, `date-st`, `org-st`,
// `note-st`, `rhythm`…). The gap above the role is the block's own `above` (the same value `entry`
// computes: Typst drops the `above` of a block's first child, so it cannot live inside the unbreakable
// block); `above:` overrides it, scaled by `rhythm` like `entry`'s. The first role under an `employer`
// loses it (start of the employer's block) and keeps the employer's tight `below`.
#let employer-role(title, kind, dates, note, body, above: auto, rhythm: 1.0, ..args) = context {
  let named = args.named()
  let g(k, d) = named.at(k, default: d)
  let clr = entry-clr(g("role-st", it => text(size: 11pt, weight: "bold", it)),
                      g("date-st", it => text(size: 9pt, weight: "bold", it)),
                      g("org-st", it => text(weight: "semibold", it)), g("meta-size", 9pt))
  let ab = entry-above(if above == auto { auto } else { above * rhythm }, clr, g("gap", 1.5pt), g("lift", 0.1em),
                       grp: 0.3em.to-absolute())
  block(breakable: false, above: ab, below: 0pt, width: 100%)[
    #entry(title, kind, dates, note, above: 0pt, rhythm: rhythm, ..args)
    #body
  ]
}

// grp / grp-gap — a run-in label for a group of bullets under one role, for a long
// role (about 6+ bullets over distinct areas) that should read as groups. The label
// opens the group's FIRST bullet; `grp-gap()` goes between groups, as a `v(..)` between
// list runs (it never splits a list, so the markers and spacing stay the list's own):
//
//     - #grp[Notifications] Restarted a stalled project
//     - Implemented alerts for orders
//     #grp-gap(rhythm: rhythm)
//     - #grp[Tools] Built an internal tool
//
// `sep` closes the label ("·", ":"); `st` styles it (default bold); `grp-gap`'s `gap` is scaled by `rhythm`
// (pass the family's `rhythm`).
#let grp(label, sep: none, st: it => text(weight: "bold", it)) = st([#label#if sep != none [~#sep]])
#let grp-gap(gap: 0.2em, rhythm: 1.0) = v(gap * rhythm)

// srow — the extraction-safe skills row: ONE paragraph per category, the label
// immediately followed by its items in the emission order. Verified failure
// modes this exists to avoid (references/ats.md): a multi-row grid extracts
// column-by-column and orphans every label; a fixed-width `#box` label column
// fuses label with values when the label fills it and wraps-then-interleaves
// when it doesn't; one `box(fill: …)` per item (the "chip" look) makes every
// box its own text cluster and the items interleave across rows.
//
// `label` is ALREADY-STYLED content — the shape of the row is the family's
// second clone marker and is never decided here. The three mechanical variants:
//   default        run-in: label and items on one flowing paragraph
//   brk: true      two-line: label alone on its line, items under it
//   hang: <len>    wrapped lines align under the label (bulleted rows)
// `above`/`below` given => the row becomes a block (needed for the two-line
// shape); left at `none` it stays a bare row: block spacing, with the gap ABOVE it
// max(par.spacing, 1.4 x leading) so wrapped rows stay visibly apart (verify: PROX_HIER).
#let srow(label, items, hang: 0pt, brk: false, brk-gap: none, above: none, lift: 0pt,
          below: none) = {
  let row = if brk and brk-gap != none {
    // two-line row set as two lines of one block: the label line sits
    // `brk-gap` over its items (tighter than the leading), so the label reads
    // as the head of ITS items, not as the tail of the row above. Same
    // emission order as the one-paragraph form: label, then items.
    block[#set par(spacing: 0pt); #par[#head-mark("skill", label)#label]#v(brk-gap)#par(hanging-indent: hang, items)]
  } else {
    let body = if brk { [#head-mark("skill", label)#label \ #items] } else { [#head-mark("skill", label)#label #items] }
    par(hanging-indent: hang, body)
  }
  if above == none and below == none {
    // bare row: the gap to the row above is the paragraph spacing, but never under 1.4x the
    // leading, so a category whose items wrap keeps its rows visibly apart (verify: PROX_HIER)
    context block(above: calc.max(par.spacing.to-absolute(), 1.4 * par.leading.to-absolute()),
      below: par.spacing.to-absolute(), row)
  } else if above == auto {
    // `auto`: the gap to the row above is the body leading (+ `lift`), so a
    // row's own wrapped lines never sit farther apart than two rows do.
    context block(above: par.leading.to-absolute() + lift,
      below: if below == none { auto } else { below }, row)
  } else {
    block(above: if above == none { auto } else { above },
          below: if below == none { auto } else { below }, row)
  }
}

// specline — the SPECIALITIES LINE: the mastered skills the facts support, set under the
// name/title in the header, before the profile. Two independent real CVs
// converged on this device; what it buys is that the 30-second scan gets the
// skills before it gets the prose, and retailoring per application becomes one
// line to edit.
//
// It is a FAMILY TRAIT, never universal — a device on all thirteen families is
// a new fingerprint for the tool, which is the opposite of the point. Only the
// families whose recipe declares it carry one, and each styles it its own way
// (case, separator, colour).
//
// It is CONTENT, not decoration: SKILL.md rule 2 applies to every item on it —
// a skill on the specialities line with no experience bullet behind it is
// keyword stuffing in the most prominent position on the page.
//
// The mechanics: emitted linearly, NO `tracking` (letterspacing extracts as
// "N E X T" and breaks the line for a keyword filter), and each item boxed so
// it can never be split across a line end. A separator run that WRAPS can
// scatter in extraction (references/ats.md) — keep it to one line: a handful of short
// items, verified in the extraction at the gate.
#let specline(items, sep: [ · ], st: it => it) = st(items
  .map(i => box[#i])
  .join(sep))

// chip — a PAINTED chip: a tint drawn BEHIND a run of text that stays inside
// the paragraph's own text flow. This is the extraction-safe way to get the
// tinted-pill look, and the difference from the banned version is the whole
// point:
//
//   box(fill: …) per item  →  every box becomes its own text cluster.
//     Reproduced on a dense real page (mono-technical's skills block):
//       LANGUAGES = Python / TypeScript SQL JavaScript Bash /
//       BACKEND & DATA = Django / FRONTEND = React / PostgreSQL REST APIs …
//     — labels torn from their values, items interleaved across rows. BANNED.
//
//   highlight(fill: …) per item  →  the tint is painted behind the SAME run,
//     no new box, one cluster. Same page, same density, same chips:
//       LANGUAGES = Python, TypeScript, SQL, JavaScript, Bash
//       BACKEND & DATA = Django, PostgreSQL, REST APIs, message queues
//     — byte-identical to the plain linear row. VERIFIED SAFE.
//
// Two conditions come with the proof:
//  (a) keep the SEPARATORS OUTSIDE the tint (`.map(chip).join([, ])`). Without
//      them the words still extract, but the item boundaries are gone and a
//      keyword filter reads one long run.
//  (b) a chipped multi-word token that WRAPS still splits ("… CI/CD: GitHub" /
//      "Actions)") — the ordinary wrap rule, so wrap fragile tokens in
//      `#box[…]` exactly as anywhere else.
//
// It is a CREATIVE-register device, not a default: a chipped skills block is
// loud, and a family that already has a strong heading device does not need it.
// `radius` is a passthrough, not a design decision: a family that paints a RUN
// of segments needs one corner value for all of them at once (gutter-rail's
// square/pill variant is exactly that value), and the alternative — hand-rolling
// `highlight` inside the family — is how the banned `box(fill:)` gets
// reintroduced later by whoever next widens that gap.
#let chip(body, fill: none, extent: 2.5pt, radius: 0pt) = highlight(
  fill: fill, extent: extent, radius: radius, body)

// earlyline — the condensed "Early career" line: one role per line, no
// bullets, for the roles past the detailed decade of a long career. Harvested
// as a real convention (it protects the reader's attention budget rather than
// decorating). The mechanic that matters: the ROLE comes first and the years
// come last IN THE SAME PARAGRAPH, so there is always text before the date and
// the orphaned-date trap cannot fire — unlike a bullet-less grid entry.
// Workday mode: stacked School / Degree / Dates, then the descriptor without its
// city; `org` is read as "School — City · descriptor" (the placeholder shape).
#let earlyline(role, org, years, sep: [ · ], year-st: it => it) = if workday and type(org) == str {
  let parts = org.split(" — ")
  let rest = wd-nocity(parts.slice(1).join(" — "))
  par[#parts.at(0)#linebreak()#text(weight: "semibold")[#role]#linebreak()#year-st(wd-present(years))#if rest != "" [#linebreak()#rest]]
} else { par[
  #text(weight: "semibold")[#role]#sep#org#sep#year-st(years)] }

// runhead — the running head for page 2+: the candidate's name and the page
// number, repeated at the top of the page. Harvested from academic-CV
// convention. It goes in the FLOW, immediately after the `#pagebreak()`, and
// NEVER in a page `header:` field — many parsers skip the header/footer
// regions entirely, so anything load-bearing put there is a bug, not a device.
#let runhead(name, n, total, st: it => text(size: 8.5pt, it), rhythm: 1.0) = block(
  above: 0pt, below: 10pt * rhythm,
  st[#name #h(1fr) #n / #total])

// ------------------------------------------------------- generic icons
// Contact icons drawn from Typst primitives — no external files, and they emit
// NO text (verified in every family's extraction). Two styles, each belonging
// to a family's register; a family may also carry NONE, which is itself the
// style choice (references/design/core.md § Contact icons). Both take the colour as
// a parameter: the icon colour is part of the family's accent budget.
//
// `icons-line(c)` — 0.9pt stroke, rounded. Returns (pin, tel, mail, web).
#let icons-line(c) = {
  let s = 0.9pt + c
  (
    pin: box(baseline: 1.4pt, width: 6pt, height: 7.4pt)[
      #place(top + center, circle(radius: 2.5pt, stroke: s))
      #place(bottom + center, polygon(fill: c, (0pt, 0pt), (3.6pt, 0pt), (1.8pt, 3pt)))],
    tel: box(baseline: 1.4pt, width: 6pt, height: 7.4pt)[
      #place(horizon + center, rect(width: 4.4pt, height: 7.4pt, radius: 1.2pt, stroke: s))
      #place(bottom + center, dy: -0.9pt, line(length: 2pt, stroke: 0.8pt + c))],
    mail: box(baseline: 1.4pt, width: 8pt, height: 7.4pt)[
      #place(horizon + center, rect(width: 8pt, height: 5.8pt, radius: 0.6pt, stroke: s))
      #place(horizon + center, dy: -1.1pt, polygon(stroke: s, (0pt, 0pt), (4pt, 2.6pt), (8pt, 0pt)))],
    web: box(baseline: 1.4pt, width: 7.4pt, height: 7.4pt)[
      #place(horizon + center, circle(radius: 3.6pt, stroke: s))
      #place(horizon + center, line(length: 7.2pt, stroke: 0.8pt + c))
      #place(horizon + center, ellipse(width: 3.4pt, height: 7.2pt, stroke: 0.8pt + c))],
  )
}

// `icons-solid(c, bg: …)` — filled, angular. `bg` is the knockout colour the
// inner detail is cut in: `white` on a white page, the band colour when the
// icons sit reversed out inside a filled band.
#let icons-solid(c, bg: white) = (
  pin: box(baseline: 1.4pt, width: 6pt, height: 7.4pt)[
    #place(top + center, circle(radius: 2.6pt, fill: c))
    #place(bottom + center, polygon(fill: c, (0pt, 0pt), (4pt, 0pt), (2pt, 3.4pt)))],
  tel: box(baseline: 1.4pt, width: 6pt, height: 7.4pt)[
    #place(horizon + center, rect(width: 4.6pt, height: 7.6pt, fill: c))
    #place(bottom + center, dy: -1pt, rect(width: 2.4pt, height: 0.9pt, fill: bg))],
  mail: box(baseline: 1.4pt, width: 8pt, height: 7.4pt)[
    #place(horizon + center, rect(width: 8pt, height: 6pt, fill: c))
    #place(horizon + center, dy: -1.2pt, polygon(stroke: 1pt + bg, (0pt, 0pt), (4pt, 2.8pt), (8pt, 0pt)))],
  web: box(baseline: 1.4pt, width: 7.6pt, height: 7.4pt)[
    #place(horizon + center, circle(radius: 3.7pt, fill: c))
    #place(horizon + center, line(length: 7.4pt, stroke: 0.9pt + bg))
    #place(horizon + center, ellipse(width: 3.6pt, height: 7.4pt, stroke: 0.9pt + bg))],
)

// ------------------------------------------------------- platform marks
// Real brand/platform marks. THE PATH DATA IS NOT IN THIS REPO: it is
// third-party artwork, so the skill ships the address, not the drawing.
// `scripts/harvest_icons.py <folder>` fetches it from the Iconify API into a
// generated `icons.typ` beside this file, at the moment a CV is built — run it
// before `typst compile`. A Typst import resolves against the importing file,
// so `icons.typ` must sit next to THIS file wherever it was copied; nothing
// else has to know where the CV folder lives, and moving that folder is safe.
//
// The generator always writes the file, even when the network fails — then
// with empty strings. Empty body => `pmark` draws nothing => the contact line
// keeps the URL it already carries in plain text (the profile or portfolio
// address from the facts), and the CV stays valid and ATS-readable. Typst has no
// "if this file exists", which is exactly why the file is unconditional.
//
// The marks are vector and emit NO text (verified at the gate in every family)
// and the colour stays a PARAMETER rather than baked into a file. A platform
// logo is a functional identifier of a contact channel, not ornament, so EVERY
// family carries these — including the three that carry no generic pin/phone
// icon by principle.
//
// Never an icon FONT: an icon typeface leaks private-use codepoints into the
// extraction. Never emoji, never clipart.
//
// `pmark` scales by `height` only, so every mark renders at the same height
// regardless of its own viewBox — no per-family rescaling when swapping kits.
//
// A mark at h: 7pt inside a 9pt line adds ~1pt of line height. On a page
// already at 96% fill that is enough to push the last unbreakable section over
// (measured) — re-run the fill loop after adding or resizing them.
#import "icons.typ": *

// pmark — wraps a harvested INNER SVG body (may hold several elements) in an
// SVG of its viewBox and colours it by substituting currentColor.
#let pmark(body, vb, c, h: 7pt) = if body == "" { none } else {
  box(baseline: 0.5pt, pdf.artifact(kind: "layout", image(   // decorative: PDF/UA-1 wants it an artifact or described
    bytes("<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"" + vb
      + "\">" + body.replace("currentColor", c.to-hex()) + "</svg>"),
    format: "svg", height: h)))
}

// One call per family: `#let mk = marks(ic-col)` then `nb(mk.web, [..])`.
// The email/phone/pin/website glyphs come in three kits so the small marks
// stop being a shared fingerprint of the tool; pick_design.py draws one per
// candidate. LinkedIn/GitHub stay the same in every kit — a brand logo is a
// functional identifier, not a style.
//
// ALL-OR-NOTHING: the contact line shows either every generic mark of the kit
// or none. A partial harvest (one Iconify set unreachable, a sandbox with no
// network that still has some data) would otherwise leave icons on some items
// and not others, which reads as broken. If ANY of the four generic marks
// (mail, web, phone, pin) has empty data, `marks` returns `none` for those four
// and the line is plain text. When the four generic marks are complete, a
// brand mark (li/gh) whose harvest is empty falls back to the web mark (globe):
// it is never `none`, so a failed LinkedIn/GitHub harvest erases nothing and
// never mixes iconified and bare items. harvest_icons.py prints the matching WARN.
#let marks(c, h: 7pt, kit: "tabler") = {
  let sets = if kit == "phosphor" {
    (mail: (ph-envelope_simple_fill-body, ph-envelope_simple_fill-vb),
     web: (ph-globe_fill-body, ph-globe_fill-vb),
     phone: (ph-phone_fill-body, ph-phone_fill-vb),
     pin: (ph-map_pin_fill-body, ph-map_pin_fill-vb))
  } else if kit == "bootstrap" {
    (mail: (bi-envelope_fill-body, bi-envelope_fill-vb),
     web: (bi-globe-body, bi-globe-vb),
     phone: (bi-telephone_fill-body, bi-telephone_fill-vb),
     pin: (bi-geo_alt_fill-body, bi-geo_alt_fill-vb))
  } else {
    (mail: (mail-body, mail-vb), web: (web-body, web-vb),
     phone: (phone-body, phone-vb), pin: (pin-body, pin-vb))
  }
  let complete = sets.values().all(d => d.at(0) != "")
  let web = sets.web
  sets.insert("li", if li-body != "" { (li-body, li-vb) } else { web })
  sets.insert("gh", if gh-body != "" { (gh-body, gh-vb) } else { web })
  let out = (:)
  for (k, d) in sets {
    out.insert(k, if complete { pmark(d.at(0), d.at(1), c, h: h) } else { none })
  }
  out
}

// The drawn generic icons (`icons-line` / `icons-solid`: pin, tel, mail, web)
// follow the SAME all-or-nothing rule as `marks`: a contact row with a drawn pin
// and phone but no mail mark (harvest blocked) is a mixed row.
// `#let ic = gate-icons(ic, mk)` right after `mk` turns every drawn icon into
// `ghost` when the marks were not all harvested; `nb(ghost, v)` is then plain
// text carrying an invisible zero-width strut as tall as the drawn icon, so the
// line heights (and the family's calibrated page fill) are the same in both states.
#let gate-icons(ic, mk) = if mk.mail == none {
  ic.keys().map(k => (k, ghost)).to-dict()
} else { ic }

// ------------------------------------------------------- palette derivation
// The harmonised mini-palette: an accent never travels alone. A pure neutral
// gray beside a warm accent reads as a mismatch, so the grays are biased
// toward the accent hue — 15% is enough to harmonise and invisible as "a
// colour". Contrast of every derived role was validated across the curated
// gamuts (ink 6.5-7.1:1 on white, dark 16.7-17.2:1).
// `soft` is DECORATIVE ONLY: never set text in it.
// scripts/gen_palette.py generates and validates palettes beyond the gamuts.
#let derive(accent) = (
  soft: color.mix((accent, 40%), (white, 60%)),
  ink: color.mix((luma(95), 85%), (accent, 15%)),
  dark: color.mix((luma(25), 92%), (accent, 8%)),
)

// ----------------------------------------------------------- list markers
// A list marker is DRAWN (vector shape), never a character. A character
// marker (–, —, •, ▪, ·) lands in the ATS's extracted text: measured on the
// Banque Nationale portal it came out alone on its own line above the bullet's
// text, and Eightfold printed it literally. An icon font is no escape (its
// glyphs are private-use characters). The width is measured from the glyph the
// shape replaces, so indent, body-indent and line breaks are unchanged.
// fill: a colour, or `auto` for the surrounding text colour. Inline separators
// (Languages / contact lines) use kind "dot" too: a separator character wrapping
// to the start of a line is what the verify.py WARN reads as a bullet.
// kind: "dash" (–) · "emdash" (—) · "dot" (•) · "square" (▪) · "mid" (·).
//
// Calibration: the shape is fitted to the INK of the glyph it replaces, not to
// its advance box. Every one of these glyphs is horizontally centred in its
// advance, and its ink TOP is measured here ("bounds" text edge); Typst cannot
// measure the ink bottom or horizontal ink, so the ink size (width, height, in
// em) comes from `marker-ink` (family names lowercased, as Typst
// reports them), measured per family from the rendered glyph at 1200 dpi. A family not listed falls back to proportions typical of the kind.
#let marker-ink = (
  "adwaita sans|b|square": (0.291em, 0.291em), "nimbus sans|b|square": (0.257em, 0.263em),
  "liberation sans|b|square": (0.251em, 0.251em),
  "noto sans|b|dot": (0.286em, 0.314em), "red hat text|b|dot": (0.240em, 0.246em),
  "adwaita sans|r|dot": (0.314em, 0.314em), "noto sans|r|dot": (0.229em, 0.251em),
  "red hat text|r|dot": (0.206em, 0.206em), "open sans|r|dot": (0.217em, 0.246em),
  "cantarell|r|dot": (0.263em, 0.263em), "liberation sans|r|dot": (0.274em, 0.274em),
  "libertinus serif|r|dot": (0.235em, 0.229em), "stix two text|r|dot": (0.240em, 0.251em),
  "nimbus sans|r|dot": (0.251em, 0.251em), "carlito|r|dot": (0.354em, 0.354em),
  "public sans|r|mid": (0.114em, 0.114em), "pt sans|r|mid": (0.120em, 0.120em),
  "c059|r|mid": (0.131em, 0.126em), "p052|r|mid": (0.120em, 0.120em),
  "cantarell|r|mid": (0.131em, 0.131em),
  "noto sans|r|mid": (0.126em, 0.137em), "adwaita sans|r|mid": (0.131em, 0.131em),
  "public sans|b|dash": (0.480em, 0.109em), "pt sans|b|dash": (0.446em, 0.120em),
  "noto sans|b|dash": (0.429em, 0.120em), "cantarell|b|dash": (0.526em, 0.109em),
  "carlito|b|dash": (0.354em, 0.091em), "open sans|r|dash": (0.423em, 0.080em),
  "noto sans|r|dash": (0.423em, 0.080em), "c059|r|dash": (0.560em, 0.063em),
  "p052|r|dash": (0.503em, 0.063em), "liberation sans|r|dash": (0.560em, 0.074em),
  "libertinus serif|r|emdash": (0.671em, 0.055em), "stix two text|r|emdash": (0.949em, 0.060em),
)
#let drawn-marker(kind, fill, bold: false, tag: false) = context {
  let sample = (dash: "–", emdash: "—", dot: "•", square: "▪", mid: "·").at(kind)
  let wt = if bold { "bold" } else { "regular" }
  let w = measure(text(weight: wt, sample)).width
  let asc = measure(text(weight: wt, top-edge: "bounds", bottom-edge: "baseline", sample)).height
  let fam = text.font.first()
  if type(fam) == dictionary { fam = fam.name }
  let key = lower(fam) + "|" + if bold { "b" } else { "r" } + "|" + kind
  let fallback = (
    dash: (w * 0.9, 0.09em), emdash: (w * 0.9, 0.09em),
    dot: (asc * 0.55, asc * 0.57), square: (asc * 0.64, asc * 0.64), mid: (asc * 0.3, asc * 0.32),
  ).at(kind)
  let (iw, ih) = marker-ink.at(key, default: fallback)
  let (iw, ih) = (iw.to-absolute(), ih.to-absolute())
  let fill = if fill == auto { text.fill } else { fill }
  let m = box(width: w, height: 0pt, place(top + left, dx: (w - iw) / 2, dy: -asc,
    if kind == "dot" or kind == "mid" { ellipse(width: iw, height: ih, fill: fill, stroke: none) }
    else { rect(width: iw, height: ih, fill: fill, stroke: none) }))
  if tag { bullet-marked(m) } else { m }
}
// The list marker: a drawn marker tagged <vitae-bullet>. Only `#set list(marker: list-marker(..))` uses it.
#let list-marker(kind, fill, bold: false) = drawn-marker(kind, fill, bold: bold, tag: true)

// masthead — full-bleed header band that GROWS with its content. A fixed-height
// `place(rect(height: ..))` behind a flow block clips the last contact line as
// soon as the header gets taller (a longer contact row, a tuned leading, a font
// swap). Here the fill belongs to the block itself, so band and text can never
// disagree. The page's own margins are resolved from the page (auto -> Typst's
// 2.5/21 x shorter side; ratios against the page size; inside/outside by page
// parity) and bled over by `outset`, so the band reaches to the paper
// edge whatever `#set page(margin: ..)` the family declares. `bottom` is the
// padding under the last line's baseline INSIDE the band (`8pt` clears descenders
// even when the last contact line wraps and carries no `baseline: 1.4pt` icon
// strut); `gap` is the space between the band and what follows (the larger of it
// and the next block's own `above`). Both are explicit, so ambient
// `set block(spacing: ..)` does not change them.
#let masthead(fill, body, bottom: 8pt, gap: 8pt, rhythm: 1.0) = context {
  let pw = page.width
  let ph = if page.height == auto { pw } else { page.height }   // workday: continuous page
  let dflt = 2.5 / 21 * calc.min(pw, ph)
  let res(v, full) = if v == auto { dflt }
    else if type(v) == ratio { v * full }
    else if type(v) == relative { v.length.to-absolute() + v.ratio * full }
    else { v.to-absolute() }
  let odd = calc.odd(here().page())
  let side(k) = {
    let m = page.margin
    if type(m) != dictionary { return res(m, if k in ("top", "bottom") { ph } else { pw }) }
    let full = if k in ("top", "bottom") { ph } else { pw }
    let alt = if k == "left" { if odd { "inside" } else { "outside" } }
      else if k == "right" { if odd { "outside" } else { "inside" } } else { none }
    let ax = if k in ("left", "right") { "x" } else { "y" }
    for key in (k, alt, ax, "rest") {
      if key != none and key in m { return res(m.at(key), full) }
    }
    dflt
  }
  let ml = side("left")
  let mr = side("right")
  let mt = side("top")
  // `outset` paints the fill into the margins WITHOUT touching the layout, so the
  // band's flow height is exactly text + bottom + gap (no negative-pad arithmetic).
  block(width: 100%, above: 0pt, below: gap * rhythm, fill: fill,
    outset: (left: ml, right: mr, top: mt), inset: (bottom: bottom), body)
}
