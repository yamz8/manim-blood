# SP-3. TeX outlines and source spans

Date: 2026-12-31. Status: binding for WP-41 and WP-42. Amends PLAN.md section 2.7 and the section 6.7 row that said a command-list gap should pull LaTeX forward.

The supervisor reran `blood test` (1 passed), `blood check`, and `blood lint` (exit 0, advice only) in `blood/spikes/sp-3-tex`. `text.font` `glyf.blood` documents the failure: a face with no `glyf` table fails `.UnsupportedOutline`. The committed SVG has an empty `outlines` group. The item dump shows `OutlineFormat.Cff`, 10 glyphs refused, display integral `glyph_id` 3063 against cmap glyph 3049.

## What holds

`math.tex.typeset_font` lays out `\int_0^1 x^2\,dx = \frac{1}{3}` at 48pt: 10 glyphs, one fraction rule, no overlapping advances, side-script limits, fraction bar on the axis. Of 184 names in `manimlib/utils/tex_to_symbol_count.py`, 85 typeset and 99 are `UnknownCommand`. The misses are font switches, text-mode letters, document commands, and a few boxes. `\int`, fractions, scripts, `\left`, matrices, `\text`, `\color`, accents, and operators parse. `TEX_TO_SYMBOL_COUNT` is not the glyph count `math.tex` emits (28 of 29 symbols are one glyph where manim counts 2 to 5). Do not use that table as a layout oracle.

## What does not

1. `text.font` 0.1.0 outlines TrueType `glyf` only. Latin Modern Math 1.959 is CFF. Do not hand-roll a CFF parser in this repo. Do not draw by codepoint: the display integral is not the cmap glyph.
2. No placed glyph carries a source span. `push_node` sees the token offset and drops it. `PlacedItem.Text.byte_off` indexes `MathBox.text`, the inside of `\text{...}`, not the caller source. `\text{dx}` reports span `(0, 2)` into `"dx"` while `dx` is at source byte 6.

## Binding

- WP-41 may load a `glyf` text face (`text.font`) for `Text`. It must not treat Latin Modern Math as an outline source.
- WP-42 does not start a path builder or `tex.part` until one of these is true, and the choice is recorded here:
  - `text.font` can outline this font, or another MATH font that this spike's outline call accepts, or
  - the owner installs LaTeX and the optional `latex` + `dvisvgm` package is pulled forward as an outline source, not as a command-coverage fix.
- Until `math.tex` stores a source `TextSpan` on each node and copies it onto every `PlacedItem` that node emits, `tex.part(w, "x^2")` is not implemented. No color-label matcher. No structural reparse dressed up as section 2.7.
- A renderer that does get outlines draws `glyph_id` from the font bytes via `Face.outline_into`. `MathFont` is metrics only.
