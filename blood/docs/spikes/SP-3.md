# SP-3: math.tex outlines and source spans

Layout of `\int_0^1 x^2\,dx = \frac{1}{3}` is usable; glyph outlines are not, and no placed glyph carries a source byte span.

Latin Modern Math 1.959 is an `OTTO` face with a `CFF ` table and no `glyf`. `text.font.Face.from_bytes` loads it (`OutlineFormat.Cff`, 4802 glyphs, 1000 units per em, full name `LatinModernMath-Regular`). `math.tex.parse_font` loads the same `MATH` metrics. `Face.outline_into` then fails on every glyph before any sink callback: `Kind.UnsupportedOutline at 0: unsupported outline format or feature`. `text.font` documents this: only TrueType `glyf` outlines are emitted. The SVG is therefore a layout diagram, not ink. Red marks are pen origins and advances. The only filled geometry is the fraction rule. Gray lines are annotations (baseline and math axis), not `PlacedItem`s. Rasterized with `resvg` (labels need Liberation Sans or Noto Sans; `sans-serif` alone did not resolve).

## The formula

`typeset_font` at `LayoutOptions.display(48)` produced 10 glyphs, 1 rule, 0 lines, 0 text items. Box: width 311.851, height 75.528, depth 50.952, axis 12.000. Y was flipped so the formula is upright.

| item | pen (pt, y-up) | size | codepoint | glyph | cmap | note |
|---|---|---|---|---|---|---|
| integral | (0, ~0) | 48 | U+222B | 3063 | 3049 | display variant, not the cmap glyph |
| superscript 1 | (76.32, 53.35) | 33.6 | U+0031 | 18 | 18 | side script (`NoLimits`) |
| subscript 0 | (47.95, -50.95) | 33.6 | U+0030 | 17 | 17 | side script, lower right |
| x | (103.81, 0) | 48 | U+1D465 | 1319 | 1319 | math italic |
| superscript 2 | (131.26, 17.42) | 33.6 | U+0032 | 19 | 19 | |
| d, x | (158.75, 0), (184.86, 0) | 48 | U+1D451, U+1D465 | | | after `\,` |
| equals | (225.65, 0) | 48 | U+003D | 30 | 30 | |
| num 1 / den 3 | (282.09, 32.50) / (282.09, -32.93) | 48 | U+0031 / U+0033 | | | |
| fraction bar | rule (280.17, 11.04) 27.84 by 1.92 | | | | | sits on the axis |

Advances do not overlap. The detached-looking 0 and 1 are the side limits of a display-size integral whose ink was never drawn; their pens match TeX `nolimits` placement. A codepoint renderer would draw cmap glyph 3049, not 3063. `math.tex`'s own README says a `MathFont` renderer must draw `glyph_id`.

`MathFont` keeps no outline tables and reports no exact glyph extents for this face (`has_exact_extents` is false on the CFF path; vertical boxes are fallback proportions). Advances and italic corrections come from `hmtx` and `MATH`.

## Source spans

Inspected `PlacedItem`, `Node`, `MathDoc`, `MathBox`, `TextSpan`.

- `PlacedItem.Glyph` is `{ x, y, size, codepoint, glyph_id }`. `Show` has no span. Same for `Rule` and `Line`.
- `Node.Glyph` is `{ codepoint, kind, is_big_op, limits }`. No `TextSpan`.
- `Node.TextRun` has `span: TextSpan`, and `PlacedItem.Text` has `byte_off` / `byte_len`, but both index `MathDoc.text` / `MathBox.text`, a side buffer of text-group contents, not the caller source.
- Probe `\text{dx}`: source offset of `dx` is 6; `TextRun.start` is 0 and `MathBox.text` is `dx`. `text_at(0, 2)` returns `dx`.
- `push_node` takes the token offset and uses it only to report `TooManyNodes`. It is not stored.

A caller cannot map an outlined glyph back to a source byte span. The formula has no `Text` item at all (`MathBox.text` is empty). Section 2.7's assumption does not hold.

## Command coverage

184 names from `manimlib/utils/tex_to_symbol_count.py`, each parsed and, if it parsed, typeset with the font at 16pt display. Full rows: `blood/spikes/sp-3-tex/out/coverage.txt`.

| verdict | count |
|---|---|
| supported | 85 |
| parsed-but-not-the-command | 0 |
| rejected | 99 |

Rejected sample, all `ParseErrorKind.UnknownCommand`: `\textbf{x}` at 0, `\bf{A}` at 0, `\emph{x}` at 0, `\aa{x}` at 0, `\lefteqn{x}` at 0, `a\-b` at 1, `a\/b` at 1, `\today{x}` at 0, `\fbox{x}` at 0, `\ghost{x}` at 0.

What manim scenes actually need:

| construct | result |
|---|---|
| `\int`, `x^2`, `x_0` | supported. Display `\int` is one glyph, a size variant |
| `\frac{1}{3}` | supported. Two glyphs and one rule |
| `\left(x\right)`, `\big(`, `\Big(` | supported (`Delimited` / `SizedDelimiter`) |
| `matrix`, `pmatrix`, `bmatrix`, `align*` | supported (`Matrix`), not in the symbol-count list |
| `\text{hi}` | supported as one `PlacedItem.Text`, not per-letter glyphs |
| `\color{red}x`, `\textcolor{blue}{x}` | supported (`SetColor` / `Color`) |
| `\textbf`, `\emph`, `\mbox` | rejected |
| `\mathcal{A}` | supported (mapped glyph). `\bf \it \rm \cal \tt` and the other NFSS switches are rejected |
| spacing `\! \, \: \; \> \quad \qquad \thinspace` | supported. `\-` and `\/` rejected |
| accents `\overbrace \underbrace \underline \hat \sqrt` | supported. `\sqrt{x}` is 2 glyphs and 1 rule |
| operators `\sin`, `\lim`, ... | supported as roman letter groups. Counts match the table except `\liminf` / `\limsup` (7 placed glyphs, manim says 6, because the operator text is `lim inf`) |
| symbols `\neq`, `\cdots`, `\mapsto`, ... | supported as one glyph. 28 of 29 disagree with `TEX_TO_SYMBOL_COUNT` (manim 2 to 5, math.tex 1). `\circ` is the match (1 and 1) |

The 99 rejections are old font switches, text-mode letters (`\aa`, `\oe`, `\ss`, ...), document and page commands, size commands (`\large`, `\tiny`, ...), boxes (`\fbox`, `\frame`, `\framebox`; `\boxed` works and is not in the list), and two spacing commands (`\-`, `\/`). None of the math constructs in the phase-4 scenes failed to parse. The coverage gap that blocks the port is outlines, not the command list. Plan risk 6.7 ("port fewer Tex features, or add the optional LaTeX subprocess") is the wrong response to this spike: the commands used by those scenes mostly work, and a LaTeX subprocess would be a way to get outlines, not a way to fill `\author`.

## What WP-42 should do

Do not invent a color-label matcher. `push_node` already has the token offset. Ask `math.tex` to keep it:

1. Store a `TextSpan` per `NodeId` (on the node, or a `Vec` parallel to `MathDoc.nodes`) covering that atom in the original source, command name plus arguments (`\frac{1}{3}`, `x^2`, `\int`).
2. Copy that span onto every `PlacedItem` the node emits, including rules, lines, and each part of a variant or assembly. Display `\int` parts must share the `\int` span even though `glyph_id` is not the cmap id.
3. Point `PlacedItem.Text` at that source span. Today's `byte_off` indexes `MathBox.text`, which is only the inside of `\text{...}`.

Until that exists, `tex.part(w, "x^2")` cannot be implemented from layout output. A structural reparse of the query is not what section 2.7 specifies. Block substring indexing on the span field.

Separately, WP-41 and WP-42 cannot build `Path` records from this font until `text.font` decodes `CFF ` into the existing `OutlineSink` (`cubic_to` is already in the trait and unused). Do not hand-roll a CFF parser in `manim`. Do not draw by codepoint as a stand-in: glyph 3063 versus cmap 3049 is the counterexample. `MathFont` will still not be the outline source; the caller keeps the font bytes and calls `Face.outline_into` with `glyph_id`.

## Gates

From `blood/spikes/sp-3-tex`, after the SVG rewrite:

```
blood test
ok listed=0 picked=1 executed=1 passed=1 failed=0 skipped=0 refused=0

blood check
ok: check

blood lint
exit 0
```

`blood lint` also prints 30 `needless_clone` advice lines. They are not errors.
