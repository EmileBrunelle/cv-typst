# Typst traps this skill actually hit

The language reference is online only (Typst docs); `man typst` and `--help` cover the CLI. Every item below was observed in a real cold run. A string renders markup literally; content `[...]` does not.

## Escaping in prose (markup mode)

Escape `\#  \$  \[  \]  \~  \@` in generated text. A literal tilde (`~25 users`, `~3 yrs`) is the easy one to miss: write `\~25`; the gate FAILs on an unescaped `~` that starts a word. Unescaped: `#` starts code (`C#` → *error: expected expression*), `~` silently becomes a non-breaking space (used on purpose in `#cat~:` for French); a multi-word product, tool or organization name is joined with `~` between its words so it never splits at a line end (rule only: no gate), `@` starts a reference, `$` starts math.

## Mistakes agents actually make (each observed in a cold run)

- `C#` unescaped → *expected expression*. Write `C\#`.
- Adding extra brackets inside a bullet — `- [*text*]` → *unclosed delimiter*. A bullet body is ALREADY markup: write `- *text*` directly.
- Giving up on `#box` for fragile tokens when unsure of the syntax. Don't: `#box[*C\#/.NET*]` in markup/content context is all it takes, and keeping fragile tokens unbroken is a design rule (core.md).
- Guessing instead of testing: `typst eval '<snippet>'` (or compiling a 3-line scratch file) verifies any doubtful construct in milliseconds.

## More traps, each actually hit

- **`block(breakable: false)` shrinks to its content width.** `align(center, …)` inside it therefore centres on the BLOCK, not on the page measure — section titles drifted by up to 150px between sections, each one centred on its own section's widest line. Fix: `block(width: 100%, breakable: false, …)`. Only matters for a centred family, which is why it went unseen while every family was flush-left. **It bites the HEADER block too, and there it is worse**: `engraved-card`'s centred lockup had no `width: 100%`, so it centred on the contact line — its own widest line — and sat 42pt left of the centred section titles. A reader saw it immediately as "the rule under the name is not centred while the title is". Any block you centre needs the width, not just the ones you remembered.
- **`/` at the start of a markup item is term-list syntax.** `sep: [ / ]` fails with `error: expected colon`. Escape it: `[ \/ ]`.
- **`context measure(content)`** is how you size a drawn shape to a piece of text. Prefer `box(fill: …)` when the shape is simply a field *behind* the text: it shrinks to its content and needs no `measure()` at all (that is what `hard-edge`'s knockout slab uses). `measure()` is for a shape that must be drawn separately and still fit the title. Same trap as above from the other side: `rect(width: 100%)` / `line(length: 100%)` inside a box resolves to the AVAILABLE width and silently produces a full-width bar.
- **A `counter` read with `display()` shows the value BEFORE a `step()` queued in the same context**, so a counter stepped once per row and displayed in the same expression is 0-based; initialise it to 1 (or step after displaying) to get 1-based numbering. Measured on a sub-clause index that came out `2.0, 2.1, …`.
- **`#let f(l, v) = …` shadowing a builtin**: a parameter named `v` shadows the `v()` spacing function inside the body, giving `error: expected function, found content`. Rename the parameter.
