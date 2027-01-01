# Status

The supervisor updates this file whenever a work package changes state. It is the only record
of progress; do not rely on conversation history.

States: `todo`, `running` (with branch name), `review`, `merged`, `blocked` (with reason).

Last updated: 2027-01-01. Phase: 1. WP-10, WP-11, WP-12, WP-15 merged. WP-13a and WP-24 were launched and produced no code. Private helpers in `manim.math` must not share names across files.

## Owner decisions (PLAN.md section 7)

| # | Decision | State |
|---|---|---|
| 1 | Repo `yamz8/manim-blood`, not a GitHub fork | decided |
| 1 | Blood package name `manim` | recommended, not confirmed |
| 2 | Renderer: wgpu-native through FFI, WGSL reused | go, after SP-1 |
| 3 | TeX through `math.tex`, no LaTeX | partial: layout yes; outlines and spans blocked (`sp3-tex-outlines.md`) |
| 4 | Scene API: explicit `World` and `MobId` | proceeding, amended by decision 001 after SP-2 |
| 5 | Drop embed and InteractiveScene; watch and re-render | recommended, not confirmed |
| 6 | Install the Python build in a uv venv for references | done: Python 3.14 venv, no system packages |
| 7 | Tier 5 order | recommended, not confirmed |

Work proceeds on recommendations. Anything that installs software on the owner's machine waits
for the owner.

## Phase 0

| ID | State | Notes |
|---|---|---|
| SP-1 wgpu-native offscreen with unchanged fill and stroke shaders | merged | supervisor reran `blood test` (4 passed) with `BLOOD_CC`. PNG is a blue disc with an amber stroke. Shaders byte-identical. Section 2.1 is a go. No software Vulkan ICD |
| SP-2 arena prototype | merged | supervisor reran gates (10 passed). Arena holds. Decision 001: `duplicate` not `copy`, updater returns `Result`, `.animate` takes `(mut World, MobId)` |
| SP-3 math.tex + text.font outlines | merged | supervisor reran gates (1 passed, lint exit 0). Layout is usable. `text.font` refuses CFF outlines. No glyph source spans. WP-42 path builder and `tex.part` do not start |
| SP-4 ffmpeg pipe both ways | merged | supervisor reran `blood test` (4 passed), `blood check`, and `blood lint`. 1080p30 RGBA round trip: 90 frames, 746,496,000 decoded bytes, write 1879 ms. `write_all` drains captured pipes; `write_some` with an unread stdout stalls |
| SP-5 Python reference runs here | merged | supervisor recaptured Fills headless; byte-identical to the cached frame (`bb90b466…`). 14 no-text scenes captured. Text and TeX scenes need `latex` or were not no-text. Run-to-run difference on this GPU is 0 |
| SP-6 hot reload | merged (`e39438c3`) | usable in-process: body edit keeps the hot-box index, layout change rejects it; WP-55 should hot-reload, not restart |
| WP-01 fixtures and reference capture | merged | supervisor reran `dump.py`; tree stayed clean. 89 math functions, 28 geometry constructors, 14 frames. Fills sha256 matches the recapture. Pixel tolerance unset |
| WP-02 scaffold and frozen interfaces | merged | supervisor reran gates: 5 passed, check ok, lint 0. `duplicate`, `Result` updaters, `Draw` service, toolchain `0.0.28` |
| WP-03 contracts.md | merged | supervisor checked dtype offsets against the Python venv: frame 112, path uniform 192, path record 40, common 96, mandelbrot 304, newton 416. Python wins where the spike differed |

## Phases 1 to 6

| ID | State | Notes |
|---|---|---|
| WP-10 space_ops | merged | supervisor reran gates: 20 passed, lint 0. `zxz` is not a `math.EulerRot` variant; SciPy matches `Rz(c) * Rx(b) * Rz(a)`. Identity quaternion axis is NaN, matching Python |
| WP-11 bezier | merged | supervisor reran gates: 21 passed, lint 0. Always uses the cubic-to-quadratic fallback, as section 2.9 requires. Worst solver error against scipy on the reported grid was 8.9e-16 |
| WP-12 rate, paths, color | merged | supervisor reran gates: 29 passed, lint 0. RGB interpolation is the square-root blend, not linear-light `color` package. Named colors are `manim.world.Rgba` |
| WP-15 config and CLI | merged | supervisor reran gates on the branch (11 passed) and after the merge (66 passed, lint 0). `Options` was not rewritten. Cache key is BLAKE3, not Python's hash |
| WP-13a world structure | todo | split agreed: arena, family, records, bbox first. A worker was launched and wrote nothing. Transforms are WP-13b |
| WP-24 output writers | todo | A worker was launched and wrote nothing. PNG, ffmpeg, gif, transparent mov. Use `write_all`, not an unread `write_some` |

## Log

- 2026-12-31: plan, source map and Blood notes written. Repo created. No code.
- 2026-12-31: phase 0 started. SP-1, SP-2, SP-4 and SP-6 running in worktrees. wgpu-native v29.0.1.1 and Latin Modern Math cached locally, not committed. No system packages installed.
- 2026-12-31: SP-6 merged (`e39438c3`). Hot reload works in-process for a body edit; a layout change rejects the old handle. SP-3 and SP-5 started.
- 2026-12-31: SP-4 merged (`92b9c435`). Supervisor reran the gates: 4 tests passed, 1080p30 round trip in 1879 ms write / 2790 ms finish.
- 2026-12-31: SP-2 merged. Decision 001 amends sections 2.2 to 2.4 before WP-13. `duplicate`, `Result` updaters, inline `.animate`.
- 2026-12-31: SP-1 merged (`00ef4b21`). Section 2.1 is a go. Supervisor reran the GPU test (4 passed) and viewed the PNG. WP-02 and WP-03 started.
- 2026-12-31: SP-5 merged (`fc34926c`). Python 3.14 venv captures no-text scenes headless. Supervisor recaptured Fills; byte-identical. WP-01 started.
- 2026-12-31: SP-3 merged (`cc6686ea`). math.tex lays the formula out. text.font cannot outline Latin Modern Math (CFF). Glyphs have no source span. WP-42 path builder and `tex.part` wait.
- 2026-12-31: WP-03 merged (`3a3a2911`). Contracts checked against live dtypes. Frame block is 112 bytes, not the comment's "last three floats". View upload is the transpose.
- 2026-12-31: WP-02 merged (`cfb6d991`). Interfaces frozen. Gates rerun: 5 passed, lint 0. Phase 1 math packages started.
- 2026-12-31: WP-01 merged (`64afe730`). Supervisor reran the dumper; the tree stayed clean. 89 math functions, 28 constructors, 14 frames.
- 2026-12-31: WP-10 merged (`937501e2`). 20 tests passed. WP-13 split agreed: structure first (`wp-13-structure`), transforms later.
- 2026-12-31: WP-11 merged (`080b0a09`). 21 tests passed. Cubic-to-quadratic is the home-made fallback, not fontTools. WP-24 started.
- 2026-12-31: WP-12 merged (`32a9c174`). 29 tests passed on the branch. After the merge, private names in `manim.math` collided across files. Renamed them. Combined `blood test`: 60 passed.
- 2026-12-31: WP-15 merged (`30a1df9f`). After the merge, `blood test` was 66 passed. WP-13a and WP-24 workers stopped before writing any code.
