# 006. Text and TeX

Date: 2026-12-31. Status: recommendation. PLAN.md section 2.7. Not implemented in this package.

## Binding

PLAN.md section 2.7:

> No LaTeX, no Pango. Both are replaced by pure Blood, which also removes the subprocess cost.
>
> - **Tex**: the `math.tex` package parses and lays out LaTeX math into positioned glyphs, rules and lines. Glyph outlines come from `text.font`. A math font (Latin Modern Math, GUST licence) is fetched by a setup step and cached, not committed until its licence file is alongside it.
> - **Text**: `text.font` outlines with our own line layout: cmap lookup, advances, kerning, line breaks, alignment. No complex shaping (no ligature or bidi support) in the first release.
> - **Substring to glyph mapping**: both layout paths are ours, so each glyph keeps its source byte span. The Python's trick of encoding labels as colors and matching glyphs by Hungarian assignment is not ported.

## Rejected

LaTeX and `dvisvgm` in the first release. Pango. Hungarian glyph matching. Committing a math font before its licence file is alongside it. Binding HarfBuzz in this package.

## Open

SP-3's finding is not in this worktree yet. Whether `math.tex` items carry source spans is still that spike's question. An optional later package may call `latex` and `dvisvgm` for full documents. This package does not depend on `math.tex` or `text.font`.
