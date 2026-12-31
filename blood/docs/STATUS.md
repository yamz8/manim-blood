# Status

The supervisor updates this file whenever a work package changes state. It is the only record
of progress; do not rely on conversation history.

States: `todo`, `running` (with branch name), `review`, `merged`, `blocked` (with reason).

Last updated: 2026-12-31. Phase: 0, not started.

## Owner decisions (PLAN.md section 7)

| # | Decision | State |
|---|---|---|
| 1 | Repo `yamz8/manim-blood`, not a GitHub fork | decided |
| 1 | Blood package name `manim` | recommended, not confirmed |
| 2 | Renderer: wgpu-native through FFI, WGSL reused | recommended, not confirmed |
| 3 | TeX through `math.tex`, no LaTeX | recommended, not confirmed |
| 4 | Scene API: explicit `World` and `MobId` | recommended, not confirmed |
| 5 | Drop embed and InteractiveScene; watch and re-render | recommended, not confirmed |
| 6 | Install the Python build in a uv venv for references | recommended, not confirmed |
| 7 | Tier 5 order | recommended, not confirmed |

Work proceeds on recommendations. Anything that installs software on the owner's machine waits
for the owner.

## Phase 0

| ID | State | Notes |
|---|---|---|
| SP-1 wgpu-native offscreen with unchanged fill and stroke shaders | todo | needs wgpu-native v29 installed; go/no-go for decision 2 |
| SP-2 arena prototype | todo | no prerequisites |
| SP-3 math.tex + text.font outlines | todo | needs a math font |
| SP-4 ffmpeg pipe both ways | todo | no prerequisites |
| SP-5 Python reference runs here | todo | needs a uv venv with manimgl |
| SP-6 hot reload | todo | no prerequisites |
| WP-01 fixtures and reference capture | todo | after SP-5 |
| WP-02 scaffold and frozen interfaces | todo | after SP-2 |
| WP-03 contracts.md | todo | after SP-1 |

## Phases 1 to 6

All `todo`. Add a row here when a package is started.

## Log

- 2026-12-31: plan, source map and Blood notes written. Repo created. No code.
