# Porting manimgl to Blood: plan for delegated execution

Status: draft, amended 2026-12-31 after SP-2. Sections 2.2 to 2.4 have a binding amendment in `docs/decisions/001-arena-after-sp2.md`. Quote that decision, not the sketches it replaces.
Source: this repo at `fafa083a` (manimgl v1.7.2; 25,833 lines of Python, 1,415 lines of WGSL in 22 files).
Target: Blood 0.0.28 (pre-alpha, no back-compat before 1.0).

This document is written to be handed to agents. Sections 1 to 4 are context every agent needs.
Section 5 is the list of work packages. Section 6 is how the supervisor runs them.
Section 7 lists decisions that are still the owner's to make.

---

## 1. What we are porting, and what we are not

### 1.1 Facts about the source that shape the plan

- The renderer is **WebGPU (wgpu-py) with WGSL shaders**. No OpenGL, no GLSL, no triangulation.
  Fill is a stencil winding count followed by a cover pass. Stroke is 186 vertices per quadratic
  curve generated in the vertex shader. There are no vertex buffers: shaders index a read-only
  storage buffer of `f32` records by `vertex_index`.
- Mobject data is a flat array of float32 records plus one std140-style uniform block per mobject.
  Record layouts are listed in section 3.3.
- The window is glfw. Video goes out as raw RGBA piped to an `ffmpeg` subprocess.
- TeX is `latex` + `dvisvgm` subprocesses. Text is Pango (manimpango). Both produce SVG that
  `SVGMobject` turns into paths.
- The interactive workflow (IPython embed, `checkpoint_paste`, module reload) depends on a live
  interpreter.
- No golden images are committed. `tests/render_compare.py` renders references with the Python
  build and compares against them. `tests/scenes.py` holds 24 scenes that form a ready-made
  acceptance ladder.

### 1.2 Scope

| Tier | Contents | In the first release |
|---|---|---|
| 1 | Math utils, mobject core, VMobject, geometry, animation core, scene loop, WebGPU renderer (fill, stroke), PNG and video output | yes |
| 2 | Text, Tex, SVG import, numbers, number line, axes and graphs, matrix, brace, matching transforms, indication animations | yes |
| 3 | Surfaces and 3D, dot clouds, images, video mobjects, camera motion, lighting, clip planes | yes |
| 4 | Preview window, input events, hot reload | yes, after tier 1 |
| 5 | Boolean ops, fractals, vector fields, probability, drawings (icons, bubbles, clock), control widgets | later |
| out | IPython embed, `checkpoint_paste`, `InteractiveScene` editing, pickle serialization, `old_tex_mobject`, URL asset download | not ported; section 2.8 gives the replacement workflow |

### 1.3 What "done" means

1. The tier 1 to 3 scenes of `tests/scenes.py` and 9 of the 12 scenes in `example_scenes.py`
   (all but `InteractiveDevelopment`, `ControlsExample`, and `SurfaceExample`'s web textures,
   which use local textures instead) are rewritten in Blood and render.
2. Scenes without text match the Python reference frames within the tolerance set in WP-01.
3. Scenes with text or TeX match in layout (bounding boxes within 2% of frame height) but not in
   pixels, because the typesetter differs.
4. `blood check`, `blood lint` and `blood test` pass for every package.

---

## 2. Design decisions

These are fixed for all agents. An agent that thinks one is wrong stops and reports; it does not
route around it. Each is recorded in `blood/docs/decisions/NNN-title.md` when work starts.

### 2.1 Rendering: bind wgpu-native directly and reuse the WGSL

Blood's `gpu` package defines a `Gpu` service but ships only a simulator, and its pipeline
descriptor has no stencil state, so it cannot express manim's fill. Blood's `ui` package already
links wgpu-native v29 on Linux through C. We do the same in our own FFI package:

- Package `manim.wgpu`: an `extern service` over `webgpu.h` plus a small C shim for callbacks
  (`map_async`, device errors). It is the only package with `ffi`.
- The 22 WGSL files are copied unchanged. The `#INSERT` preprocessor and the code generation for
  `// DATA_LAYOUT`, `// MOBJECT_UNIFORMS` and `// TEXTURES` are ported from
  `renderer/shader_source.py`.
- Everything above the FFI line talks to a `Draw` service, so the core library and its tests run
  without a GPU. A recording layer (`Draw.Tape`) stands in for the device in tests.

Rejected: a CPU rasterizer in pure Blood. It would need every shader rewritten, would not match
reference pixels, and 3D with lighting and depth would be slow at 1080p and above.

### 2.2 The mobject graph: an arena with handles

Python mobjects are shared mutable objects with parent back-pointers and multiple parents. Blood
has no implicit sharing and no inheritance. So:

- `World` owns every mobject in a `Vec<Mob>` with a free list. `MobId` is a `Copy` handle
  (index + generation). Using a stale handle fails with `Stale`, never reads another mobject.
- `Mob` holds: `kind: Kind`, `records: Vec<f32>` (flat, layout chosen by `kind`), `uniforms`,
  `children: Vec<MobId>`, `parents: Vec<MobId>`, updaters, `z_index`, `depth_test`, a `version`
  counter for upload skipping, and cached bounding box and family list invalidated upward.
- `Kind` is an enum: `Group, Path, Surface, TexturedSurface, Dots, Image, Video, Fractal,
  CameraFrame, Value`. It selects record layout, shader and interpolation rules. It replaces the
  bottom of the class tree.
- All of `mobject.py`'s 257 methods become `World` methods taking a `MobId`:
  `w.shift(id, v)`, `w.next_to(id, other, .Right)`, `w.set_color(id, BLUE)`.
  Every method that takes a `MobId` fails `{ Error }`. The copy operation is `w.duplicate(id)`,
  not `copy`: Blood reserves `copy` and `clone` as method names (`reserved_copy`, SP-2).

### 2.3 Classes become constructor functions and typed handles

- A Python class with no extra state is a function returning `MobId`:
  `geom.circle(mut w, radius: 2.0, color: BLUE)`. Blood lets trailing labels fill one options
  struct with field defaults, which is how `**kwargs` is replaced. Each constructor has its own
  options struct; shared style lives in an embedded `Style` struct.
- A class with named parts or extra state is a `Copy` struct of handles and numbers:
  `Axes { id, x_axis: NumberLine, y_axis: NumberLine, ... }`, with methods such as
  `axes.c2p(w, x, y)`. State that must survive `duplicate` or `become` is stored on the `Mob` in a
  small typed `extra` enum, not in the handle struct. `duplicate` remaps ids inside that `extra`
  with the same family-index walk it uses for updater args. A handle struct the caller kept is
  stale across `duplicate` unless the caller remaps it.
- Template-method constructors (`init_points`, `init_colors`) become plain helper calls inside
  the constructor function, in the order the Python runs them.
- Operators: `+` and `*` on mobjects become `w.group([a, b])` and `w.replicate(id, n)`.
  Indexing is `w.child(id, i)`. String and regex indexing on text is `tex.part(w, "x^2")`.

### 2.4 Closures: what replaces updaters, `.animate`, `ApplyMethod`

Blood closures passed straight into a call may capture; **stored** closures may not. Updaters
are stored, so:

- `Updater` is an enum of declarative built-ins (`NextTo`, `MoveTo`, `MatchX`, `FollowPath`,
  `SetValueFrom`, `Rotate { rate }`, ...) plus
  `Custom { f: fn(mut World, MobId, Args, f64) -> Result<(), Error>, args: Args }`.
  A stored `fn` cannot `fail` or capture (`second_class_closure`). Returning `Result` is how a
  stale id surfaces; `World.update` fails if any updater returns `Err`. Do not swallow `Err`.
  Each built-in carries its own plain arg struct. Do not freeze one four-field `Args`: slot 0 is
  a live mob, so unused ids are `Option<MobId>`, never a zero handle. This covers `add_updater`,
  `.always`, `.f_always` and `always_redraw` (a `Custom` that rebuilds the mobject's records).
- `.animate` is a call with an inline closure, which may capture and may fail, because it is not
  stored. A field cannot be `mut`, so the closure takes `World`, it does not live on a builder:

  `w.animate(id) { mut w, id => w.shift(id, UP)?; w.set_color(id, RED)? }`.

  It duplicates the mobject, runs the closure on the copy, and returns a `Transform` to it.
  `ApplyMethod` is the same thing. There is no `t.shift(UP)`.
- Rate functions, path functions and homotopies are enums with a `Custom(fn(f64) -> f64)` case.

### 2.5 Animations

- `Anim` is one enum with a shared header struct (`run_time`, `rate`, `lag_ratio`, `remover`,
  `time_span`). The 79 Python classes map to about 30 variants plus constructor functions that
  build compositions of them.
- `begin`, `interpolate`, `finish` and `clean_up` are `match` functions over the enum, one file
  per family of variants.
- `Anim.Custom { f: fn(mut World, MobId, Args, f64), args }` is the escape hatch.
- Alignment and interpolation (`align_data`, `align_family`, `interpolate`,
  `prepare_interpolation`) are ported as is, working on the flat record arrays, because their
  results are visible in every transform.

### 2.6 Numbers

Records are `f32`, as in the source. Geometry helpers compute in `f64` and narrow on write, as
in the source. `ValueTracker` values are `f64`. Vectors use the `math` package (`Vec3`, `DVec3`,
`Mat4`, `Quat`); scipy's `Rotation` is replaced by `math.Quat` with the "zxz" Euler convention
checked against fixtures.

### 2.7 Text and TeX

No LaTeX, no Pango. Both are replaced by pure Blood, which also removes the subprocess cost.

- **Tex**: the `math.tex` package parses and lays out LaTeX math into positioned glyphs, rules
  and lines. Glyph outlines were going to come from `text.font`. SP-3 (decision
  `docs/decisions/sp3-tex-outlines.md`) found that Latin Modern Math is a CFF face and
  `text.font` 0.1.0 only outlines TrueType `glyf`. Layout of the scene commands is usable.
  Outlines and source spans are not. Do not start WP-42's path builder or `tex.part` until
  that decision's blocker is cleared. A math font is fetched by a setup step and cached, not
  committed until its licence file is alongside it.
- **Text**: `text.font` outlines with our own line layout: cmap lookup, advances, kerning, line
  breaks, alignment. No complex shaping (no ligature or bidi support) in the first release.
  `t2c`, `t2f`, `t2s`, `t2w` and a subset of markup tags are supported.
- **Substring to glyph mapping**: the plan assumed each glyph would keep its source byte span.
  SP-3 found that `PlacedItem.Glyph` has no span, and `PlacedItem.Text.byte_off` indexes
  `MathBox.text`, not the caller source. The color-label matcher is still not ported. `tex.part`
  waits on `math.tex` storing the token offset it already computes. Do not invent a matcher.
- **Brace**: built from the math font's stretchy brace, not from `\underbrace`.
- **TexText**: text layout with inline math segments laid out by `math.tex`.
- **SVG**: the `svg` and `xml` packages provide XML events, `parse_path_d`, shape builders and
  `parse_transform`. We write the document walker that turns them into `Path` mobjects. Cubics
  are converted to quadratics by a port of `utils/bezier.py`'s fallback approximator.
- An optional later package may call `latex` and `dvisvgm` for full LaTeX documents.

### 2.8 User scenes, CLI and the interactive loop

- A user's project is a Blood package depending on `manim`. Its `main` registers scenes:
  `manim.run([manim.scene("Fills", fills), ...])`, where each scene is
  `fn fills(mut s: manim.Scene) fails { manim.Error }`.
- `manim.run` parses the flags that still make sense (`-w -s -l -m --hd --uhd -t -n -r --fps -c
  -o --file_name --subdivide --gif --vcodec --pix_fmt`) with `cli.Command`.
- Config is TOML read with the `config` package, with the same keys as `default_config.yml`.
- The replacement for embed and reload is **watch and re-render**: on save, rebuild, replay to
  the animation index given by `-n`, show the frame in the preview window. Blood's hot-reload
  build (`--dev --emit dylib --state-type`) is evaluated in a spike before this is designed.

### 2.9 Library replacements

| Python dependency | Replacement |
|---|---|
| numpy | flat `Vec<f32>` records and hand-written loops; no general array library |
| scipy `solve_banded`, `solve` | tridiagonal and small dense solvers, written here |
| scipy `solve_ivp` | RK45, written here (tier 5) |
| scipy `linear_sum_assignment`, `cdist` | not needed (section 2.7) |
| fontTools cu2qu | port of the fallback in `utils/bezier.py:343` |
| svgelements | `svg` + `xml` packages and our walker |
| manimpango, pygments | `text.font` and our layout; `syntax` package for `Code` |
| Pillow | `image` package |
| PyAV | `ffmpeg` subprocess decoding to raw frames |
| pydub | `ffmpeg` filter graph for mixing |
| colour, matplotlib colormaps | `color` package, a named-color table, embedded colormap tables |
| isosurfaces | port of marching squares with the same subdivision (tier 5) |
| skia-pathops | not available; boolean ops stay in tier 5 pending a decision |
| trimesh, pywavefront | small OBJ and MTL reader (tier 5) |
| pyyaml, addict, diskcache, appdirs | `config`, a file cache keyed by content hash |
| tqdm, rich | progress line on stderr through `std.sys.Stdio` |
| IPython, pyperclip | not ported |

### 2.10 Naming

Blood style: no stutter, `Options` and `Error` names, `as_`/`to_`/`into_`/`from_` prefixes
(`blood guide naming`). Python names are kept where they are the user's vocabulary
(`next_to`, `set_color`, `c2p`, `FadeIn` as `anim.fade_in`). A table mapping every Python public
name to its Blood name, or to "dropped" with a reason, is maintained in `docs/api-map.md` and is
part of every work package's deliverable.

---

## 3. Target layout and contracts

### 3.1 Repository

The repository is `yamz8/manim-blood`: upstream manimgl history with the port on the `blood`
branch. `master` mirrors `3b1b/manim`. All Blood code and its docs live under `blood/`; the
Python source (`manimlib/`, `tests/`, `example_scenes.py`) stays unchanged as the reference.
Nothing goes under the top-level `docs/`, which belongs to upstream's Sphinx build.

```
blood/
  workspace.blood
  docs/            decisions/, api-map.md, contracts.md
  pkg/manim/       pure Blood, no FFI
    math/          space_ops, bezier, rate, paths, color, iterables
    world/         arena, records, family, transform, align, interpolate, updaters, bbox
    path/          VMobject behavior (kind Path)
    geom/          arcs, lines, arrows, polygons, shape matchers
    anim/          one file per animation family
    scene/         scene loop, time, sections of play/wait, state checkpoints
    render/        Draw service, resolve/group/merge, shader preprocessor, uniform packing
    shaders/       the 22 WGSL files, unchanged
    text/          layout, tex, svg import, string parts
    plot/          number line, axes, graphs, matrix, numbers, brace
    solid/         surfaces, dots, images, video, camera frame, 3D shapes
    out/           PNG, ffmpeg writer, audio mux
  pkg/manim.wgpu/  FFI: webgpu.h bindings, C shim, Draw.Live layer
  pkg/manim.window/ FFI: glfw window, surface, input events
  examples/        ports of example_scenes.py and tests/scenes.py
  fixtures/        JSON and PNG produced from the Python reference
  tools/ref/       Python scripts that produce fixtures (run in a uv venv)
```

### 3.2 Layering

Each package or folder depends only on those above it in this list:

1. `math`
2. `world` (uses `math`)
3. `render` (uses `world`; defines `Draw`)
4. `path`, then `geom`
5. `anim` (uses `world`, `path`)
6. `out`, then `scene`
7. `text`, then `plot`
8. `solid`
9. `manim.wgpu`, `manim.window` (implement `Draw` and the window; nothing in 1 to 8 names them)

The Python has upward edges (mobject modules importing animations, `mobject.py` importing the
renderer). These are cut: `brace`, `drawings` and `vector_field` helpers that return animations
live in `anim`; `world` knows record layouts but never the renderer.

### 3.3 Record layouts (the CPU to WGSL contract)

Field order and widths must match the source exactly, because the WGSL is generated from them.

| Kind | Per-record fields (f32 counts) | Shader | Vertices per record |
|---|---|---|---|
| Path | point 3, stroke_rgba 4, stroke_width 1, subpath_range 2 | fill, stroke | 6 (fill), 186 (stroke) per curve |
| Surface | point 3, rgba 4 | surface | 6 |
| TexturedSurface | point 3, im_coords 2, opacity 1 | textured_surface | 6 |
| Dots | point 3, radius 1, rgba 4 | true_dot | 6 |
| Image, Video | point 3, im_coords 2, opacity 1 (4 records) | image, video | 6 |
| Fractal | point 3 (4 records) | mandelbrot, newton | 6 |
| CameraFrame | 5 points | not drawn | |

Path points are quadratic Béziers with shared anchors `[a0, h0, a1, h1, ..., an]`, always an odd
count; a null curve separates subpaths. Fill color is a per-mobject uniform (at most a two-color
gradient). Uniform blocks follow `renderer/uniform_block.py`; WP-03 writes them down in
`docs/contracts.md` with byte offsets.

### 3.4 Interfaces frozen before parallel work starts

WP-02 produces these as compiling Blood with `todo`-style failing bodies, so later packages build
against real signatures:

- `world`: `World`, `MobId`, `Mob`, `Kind`, `Style`, `Updater`, `Args`, `Error`
- `anim`: `Anim`, `Header`, `Rate`, `PathFn`
- `render`: `service Draw`, `Frame`, `Target`
- `scene`: `Scene`, `Options`, and `manim.run`

WP-02 freezes `duplicate`, not `copy`, and the `Result`-returning updater from decision 001.
Adding an `Anim` or `Updater` variant later is a supervisor change, not a silent edit.

Changes to a frozen interface go through the supervisor and are announced to every running agent.

---

## 4. How correctness is checked

There are three oracles, in order of how much they are relied on.

1. **Data fixtures.** `tools/ref/` runs the Python build and dumps, as JSON, the point and color
   arrays of every geometry constructor, the outputs of every math helper over a sample grid, and
   the state of mobjects at fixed alphas of each animation. Blood tests load a fixture and compare
   within `1e-5` (f32) or `1e-9` (f64). This checks ports without a GPU and is the main gate for
   tiers 1 and 2.
2. **Draw tapes.** With `Draw.Tape`, a scene's frame becomes a list of draw calls (pipeline key,
   record count, uniform bytes). Tests assert on these snapshots (`blood test --update` to accept).
3. **Reference frames.** PNGs from the Python build for the scenes in `tests/scenes.py`, compared
   with the `image` package's diff. Tolerance is set in WP-01 from measured run-to-run and
   driver-to-driver noise; it will not be zero.

This machine currently has none of: manimgl, LaTeX, dvisvgm, wgpu-native, a math font, the
default `Consolas` text font. It has `ffmpeg`, `typst`, Python 3.14 and Blood 0.0.28. WP-01 sets
up what is missing. Reference scenes that need LaTeX are rendered only if the owner installs it;
otherwise text scenes are checked by layout only (section 1.3, item 3).

---

## 5. Work packages

Size: S is under 500 lines of Blood, M is 500 to 1,500, L is 1,500 to 3,000, XL is more and must
be split by the agent's first report. "Source" paths are under `manimlib/`.

### Phase 0: spikes and contracts (sequential, supervisor-led)

Each spike answers one question with a small throwaway program and a one-page finding. No
library code is written in phase 0 except WP-02 and WP-03.

| ID | Question or deliverable | Acceptance |
|---|---|---|
| SP-1 | Can Blood drive wgpu-native v29 offscreen: storage buffer with dynamic offset, depth24plus-stencil8, two-pass stencil fill, buffer readback to PNG? | A PNG of one filled, stroked circle using the unchanged `fill.wgsl` and `stroke.wgsl`. Notes on install, link flags, callbacks, software Vulkan for headless runs |
| SP-2 | Does the arena design hold up? Implement `World` with copy, `become`, multi-parent groups, family cache, one `Custom` updater | 300-line prototype with tests; a list of ergonomic problems found |
| SP-3 | Does `math.tex` + `text.font` + Latin Modern Math give usable outlines and source spans per glyph? | Outlines for `\int_0^1 x^2\,dx = \frac{1}{3}` dumped as SVG, viewed, and judged; note what `math.tex` does not support out of `tex_to_symbol_count.py`'s command list |
| SP-4 | Can `std.sys.spawn_io` stream raw RGBA to ffmpeg at 1080p30 without stalling, and read frames back from a video? | A 3-second mp4 written and re-read |
| SP-5 | Can the Python reference run here (uv venv, wgpu-py, Python 3.14 or a pinned older one)? | `tests/render_compare.py` captures references for the no-text scenes |
| SP-6 | Is the hot-reload build usable for scene iteration? | Finding only; feeds WP-41 |
| WP-01 | `tools/ref/`: fixture dumper and reference-frame capture; measured pixel tolerance | Fixtures for math and geometry in `fixtures/`; documented regeneration command |
| WP-02 | Workspace scaffold and frozen interfaces (section 3.4) | `blood check` passes; `docs/decisions/` filled from section 2 |
| WP-03 | `docs/contracts.md`: record layouts, uniform block byte offsets, bind groups, pipeline states, taken from `renderer/` | Reviewed against SP-1's working code |

Go/no-go after phase 0: if SP-1 fails, section 2.1 is revisited before anything else is started.

### Phase 1: foundations (parallel, up to 4 agents)

| ID | Deliverable | Source | Depends | Size | Acceptance |
|---|---|---|---|---|---|
| WP-10 | `math/space_ops`, quaternions, intersections | utils/space_ops.py | WP-02 | M | fixtures |
| WP-11 | `math/bezier`: evaluation, smoothing, cubic to quadratic, partial curves, solvers | utils/bezier.py | WP-02 | M | fixtures |
| WP-12 | `math/rate`, `paths`, `color` (named colors, gradients, colormaps), `iterables` | utils/rate_functions, paths, color, iterables, simple_functions; constants.py | WP-02 | M | fixtures |
| WP-13 | `world` core: arena, records, family graph, bbox cache, transforms (shift, scale, rotate, stretch, apply_*), positioning (next_to, align_to, arrange, arrange_in_grid, move_to, to_edge), color and opacity | mobject/mobject.py :1 to :1700 | SP-2, WP-10 | XL, split in two: structure, then transforms and positioning | fixtures; property tests on family invariants |
| WP-14 | `world` part 2: copy, become, generate_target, save and restore, align_data, align_family, interpolate, updaters, z_index, fixed in frame, clip planes | mobject/mobject.py :600 to :2300 | WP-13 | L | fixtures at fixed alphas |
| WP-15 | Config (TOML), directories, file cache, CLI flag struct | config.py, default_config.yml, utils/directories, cache | WP-02 | S | unit tests |

### Phase 2: first pixels (parallel, up to 4 agents)

| ID | Deliverable | Source | Depends | Size | Acceptance |
|---|---|---|---|---|---|
| WP-20 | `path`: points API, subpaths, stroke and fill style, gradients, pointwise ops, partial paths, joint and normal computation | mobject/types/vectorized_mobject.py | WP-11, WP-14 | XL, split: points and subpaths, then style and alignment | fixtures |
| WP-21 | `geom`: Arc family, Line family, arrows and tips, polygons, rectangles, annulus, sectors, dashed, shape matchers, frame rectangles | mobject/geometry.py, shape_matchers.py, frame.py | WP-20 | XL, split by family into 3 | fixtures for every constructor |
| WP-22 | `render` pure side: shader preprocessor and codegen, uniform packing, resolve, sort, merge and group, shared buffer bookkeeping, `Draw.Tape` | renderer/shader_source, uniform_block, material, pipeline, renderer, shared_buffer, drawing | WP-03, WP-14 | L | tape snapshots; generated WGSL byte-equal to the Python's for each kind |
| WP-23 | `manim.wgpu`: bindings, C shim, `Draw.Live`, textures, readback | renderer/gpu.py, texture.py, camera/camera.py | SP-1, WP-22 | L | `Fills` and `Strokes` stills within tolerance |
| WP-24 | `out`: PNG, ffmpeg video writer, subdivide, gif, transparent mov | scene/scene_file_writer.py | SP-4 | M | written files probe correctly with ffprobe |
| WP-25 | `scene`: lifecycle, add, remove, bring to front, play loop, time progression, wait, wait_until, skipping, state checkpoints; `manim.run` | scene/scene.py, extract_scene.py, __main__.py | WP-14, WP-22, WP-24, WP-30 | L | `AnimShapes` renders end to end |

Milestone M1: `Fills`, `Strokes`, `PartialDraws` (shapes only), `ByCode`, `DrawnTogether`,
`Filtering` stills match the reference.

### Phase 3: animation (parallel, up to 4 agents; starts with phase 2)

| ID | Deliverable | Source | Depends | Size |
|---|---|---|---|---|
| WP-30 | Animation core: header, begin, interpolate, finish, lag, compositions (group, succession, lagged start) | animation/animation.py, composition.py | WP-14 | M |
| WP-31 | Transform family, `animate` builder, move to target, restore, cyclic replace, apply function and matrix | animation/transform.py | WP-30 | M |
| WP-32 | Fading, growing, rotation, movement, update-from-func | animation/fading, growing, rotation, movement, update | WP-31 | M |
| WP-33 | Creation: show creation, uncreate, draw border then fill, write, letter-by-letter reveals | animation/creation.py | WP-31, WP-20 | M |
| WP-34 | Indication: indicate, flash, circle indicate, passing flashes, wiggle, waves, flash around | animation/indication.py, specialized.py | WP-32, WP-21 | M |

Acceptance for all: state fixtures at alphas 0, 0.25, 0.5, 0.75, 1 for each animation on two
sample mobjects. Milestone M2: `AnimShapes`, `AnimTransform`, `AnimUpdaters`, `AnimSorted`
videos match.

### Phase 4: text and plotting (parallel, up to 3 agents)

| ID | Deliverable | Source | Depends | Size |
|---|---|---|---|---|
| WP-40 | SVG import to `Path` mobjects, with caching | mobject/svg/svg_mobject.py | WP-20 | M |
| WP-41 | Font loading and lookup, text layout, `Text`, markup subset, `Code` | mobject/svg/text_mobject.py | SP-3, WP-20 | L |
| WP-42 | `Tex`, `TexText`, parts by substring and pattern, isolate, color maps, number of glyphs per command | mobject/svg/tex_mobject.py, string_mobject.py, special_tex.py, utils/tex* | SP-3, WP-41 | L |
| WP-43 | DecimalNumber, Integer, number animations, ValueTracker family | mobject/numbers.py, value_tracker.py, animation/numbers.py | WP-41 | S |
| WP-44 | NumberLine, Axes, NumberPlane, ComplexPlane, graphs, function graphs, parametric curves, labels, Riemann rectangles | mobject/number_line.py, coordinate_systems.py, functions.py (not ImplicitFunction) | WP-21, WP-43 | L |
| WP-45 | Matrix family, Brace and BraceLabel, updater helpers (`always_redraw`), TracedPath | mobject/matrix.py, svg/brace.py, mobject_update_utils.py, changing.py | WP-42 | M |
| WP-46 | TransformMatchingShapes, Strings, Tex | animation/transform_matching_parts.py | WP-42, WP-31 | M |

Milestone M3: `TextAndTex`, `AnimWrite`, `AnimTextTransform` and the example scenes
`OpeningManimExample`, `AnimatingMethods`, `TextExample`, `TexTransformExample`, `TexIndexing`,
`UpdatersExample`, `CoordinateSystemExample`, `GraphExample`, `TexAndNumbersExample` render and
pass layout checks.

### Phase 5: 3D, images, window (parallel, up to 3 agents; can start after M1)

| ID | Deliverable | Source | Depends | Size |
|---|---|---|---|---|
| WP-50 | CameraFrame, 3D camera, MSAA, lighting uniforms, fixed in frame, clip planes end to end | camera/camera_frame.py, camera.py | WP-23 | M |
| WP-51 | Surface, parametric surfaces, sphere, torus, cylinder, cube, SurfaceMesh, VCube family, back-to-front sort | mobject/types/surface.py, three_dimensions.py | WP-50 | L |
| WP-52 | DotCloud, GlowDots, PMobject | mobject/types/dot_cloud.py, point_cloud_mobject.py | WP-23 | S |
| WP-53 | ImageMobject, TexturedSurface, VideoMobject and Sprite through ffmpeg decode, sound mux | mobject/types/image_mobject.py, video_mobject.py, utils/sounds | WP-23, SP-4 | M |
| WP-54 | `manim.window`: glfw window, surface present, key and mouse events to scene hooks, camera drag and zoom | window.py, event_handler/, scene.py :733 to :865 | WP-23, WP-25 | M |
| WP-55 | Watch and re-render loop, or hot reload if SP-6 says so | scene_embed.py as a description of intent only | WP-54, SP-6 | M |

Milestone M4: `Surfaces`, `TransparentSurfaces`, `ClipPlanes`, `ClippedInThree`,
`TexturedAndImages`, `Videos`, `DotsAndVectors`, `FixedInFrame`, `Zoomed`, `AnimCamera`,
`VideoPlayback` match; a scene previews in a window.

### Phase 6: examples, docs, long tail

| ID | Deliverable | Depends |
|---|---|---|
| WP-60 | `examples/`: Blood ports of `tests/scenes.py` and `example_scenes.py`, wired into a `render_compare` command | grows with each milestone |
| WP-61 | User guide: a Python-to-Blood translation guide built from `docs/api-map.md`, and a quickstart | M3 |
| WP-62 to 67 | Tier 5, one package each: vector fields and stream lines; probability and bar chart; drawings; fractals; control widgets; ImplicitFunction; boolean ops (blocked on a path-ops decision) | M3 or M4 |

### Critical path

SP-1, SP-2 → WP-02, WP-03 → WP-13 → WP-14 → WP-20 → WP-21, with WP-22 → WP-23 alongside →
WP-25 → M1. Everything in phases 3 to 5 fans out from WP-14 and WP-23.

---

## 6. How delegation is run

### 6.1 Roles

- **Supervisor** (the main session): owns this plan, the frozen interfaces, `docs/decisions/`
  and `docs/api-map.md`; writes each brief; reviews and merges every package; runs the
  milestone comparisons itself.
- **Worker agent**: one work package, in its own git worktree and branch (`wp-NN-name`). It
  never edits a file outside the paths its brief lists.
- **Reviewer agent**: used for L and XL packages. It gets the diff, the brief and the Python
  source, and is not told the worker's own assessment.

### 6.2 What every brief contains

1. The goal in one paragraph and where it sits in the layering.
2. Python source files and line ranges to port, as paths in this repo.
3. The exact Blood files to create, and the frozen signatures to implement.
4. Which decisions from section 2 apply, quoted, not summarized.
5. Fixtures to pass and how to run them.
6. What is out of scope, by name.
7. The rules in 6.3.
8. The report format in 6.4.

### 6.3 Rules for workers

- Load the `blood` skill first. Before writing any helper, run `blood pkg search` and
  `blood map --sig 'std.*<kw>*'`; do not hand-roll what exists.
- Port behavior, not syntax. Read the Python until the behavior is understood, including what
  the fixtures show at edge cases (empty mobjects, zero-length paths, single points).
- Keep the Python's numeric choices (constants, tolerances, iteration counts) unless a fixture
  shows they cannot be met; then report it.
- Every public item has a doc comment and an entry in `docs/api-map.md`.
- If a frozen interface is missing something or a decision does not fit, stop and report with a
  concrete proposal. Do not add a parallel API, do not weaken a test, do not skip a fixture.
- Finish gate: `blood test`, `blood check`, `blood lint` all pass for the package, and the
  report includes their output.
- No commits to the default branch, no pushes, no new dependencies without it being in the brief.

### 6.4 Report format

- What was built, as file paths.
- Fixture and test results, with counts and the command used.
- Python behavior that was not ported, each with a reason.
- Interface changes requested.
- Anything surprising in the Python source that later packages should know.

### 6.5 Review and merge

1. Supervisor reruns the gates in the worktree. A report is not evidence.
2. Supervisor reads the diff against the Python source for the three riskiest functions of the
   package, chosen by the supervisor, not the worker.
3. For L and XL, a reviewer agent does an independent pass.
4. Merge to the default branch only with gates green. Rebase conflicts in shared files
   (`api-map.md`, `package.blood`) are resolved by the supervisor.
5. After each milestone, the supervisor runs the reference comparison and files any mismatch as
   a new small package rather than reopening a merged one.

### 6.6 Parallelism and order of launch

- At most 4 workers at once. More than that and review becomes the bottleneck.
- Phase 0 is not parallel beyond running the six spikes side by side.
- First wave after phase 0: WP-10, WP-11, WP-12, WP-15. Second: WP-13. Third: WP-14, WP-22,
  WP-24. Then phases 2 and 3 as dependencies clear.
- A package marked XL is not started until its split has been agreed.

### 6.7 Known risks

| Risk | Sign | Response |
|---|---|---|
| Blood changes under us (pre-alpha) | a toolchain update breaks the build | pin the toolchain version in the workspace; upgrade only between milestones with `blood rewrite` |
| wgpu-native FFI harder than expected | SP-1 takes more than a day of agent time | fall back to reading frames through a thin C renderer shim with a narrow C API, still using the WGSL |
| The arena API is too heavy to write scenes in | SP-2 or the first example port reads badly | SP-2: the arena holds. Decision 001 adjusted 2.2 to 2.4 before WP-13. Revisit only if an example port still reads badly |
| `math.tex` coverage gaps | SP-3 command list | SP-3: scene math parses (85/184 symbol-count names; the misses are not scene math). The blocker is CFF outlines and missing source spans, recorded in `docs/decisions/sp3-tex-outlines.md`. Do not pull LaTeX forward for missing commands. LaTeX remains an owner install if outlines cannot come from `text.font` |
| No complex text shaping | non-Latin text renders wrongly | bind HarfBuzz through FFI as a later package |
| Pixel parity unreachable across drivers | WP-01 noise measurement is large | rely on data fixtures and draw tapes; use frames as a smoke check |
| Enum-based animations and updaters block user extension | example ports need many `Custom` cases | widen `Args`, or revisit when Blood gains trait objects |

---

## 7. Decisions for the owner

Each has a recommendation; work proceeds on the recommendation unless changed.

1. **Project and package name.** Decided: repo `yamz8/manim-blood`, not a GitHub fork. Package name `manim` is still a recommendation.
2. **Renderer.** Recommended: wgpu-native through FFI with the WGSL reused (section 2.1). The
   alternative is a pure-Blood CPU renderer with no native dependency and no pixel parity.
3. **TeX.** Recommended: `math.tex` only in the first release, so no LaTeX install is needed and
   output differs slightly from Computer Modern. The alternative keeps `latex` + `dvisvgm`.
4. **Scene API style.** Recommended: explicit `World` and `MobId` handles (sections 2.2 to 2.4).
   Scenes will be more verbose than Python; SP-2 shows how much.
5. **Interactive workflow.** Recommended: drop embed and `InteractiveScene`, replace with watch
   and re-render (section 2.8).
6. **Reference renders.** Recommended: install the Python build in a uv venv on this machine in
   SP-5. LaTeX is installed only if pixel comparison of Tex scenes is wanted.
7. **Tier 5.** Recommended: after M4, in the order vector fields, probability, drawings,
   fractals, widgets, boolean ops.
