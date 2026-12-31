# What we know about Blood for this port

Findings from reading Blood 0.0.28 and its first-party packages on 2026-12-31. Blood is
pre-alpha and changes between versions, so check anything here with `blood show --docs NAME` or
`blood map --sig 'pkg.*'` before relying on it.

## Language limits that drove the design

- No inheritance, no `dyn`, no associated types, no generic trait methods. Use an `enum`,
  `<T: Trait>`, or a `service` with a `layer` per case.
- A closure passed straight into a call may capture. A **stored** closure (`fn(T) -> R`) cannot
  capture anything. This is why updaters and custom animations are a function pointer plus a
  plain `Args` struct.
- No arithmetic operator overloading (only `==` via `Eq` and ordering via `Ord`). No `as`: write
  `x.to_f32()`.
- No implicit sharing: `Box<T>` owns one value. Shared, mutable, multi-parent graphs need an
  arena with handles.
- No imports: write full paths (`math.Vec3`, `std.sys.Fs.read`). No mutable globals.
- Trailing labels in a call fill one options struct with field defaults:
  `list("ab", offset: 5)` is `list("ab", .{ offset: 5 })`. This is the `**kwargs` replacement.
- Float `a * b + c` is never fused. Use `std.f64.fma` where the Python result depends on it.
- Integer arithmetic traps on overflow; float to int saturates.

Read `blood guide language`, `ownership`, `effects`, `traps`, `testing`, `ffi`, `style` and
`naming` before writing code. The `blood` skill has the everyday summary.

## Packages we plan to use

| Package | What it gives | Limits found |
|---|---|---|
| `math` | `Vec2/3/4`, `Mat3/4`, `Quat`, `Transform`, f64 `D*` variants, `EulerRot` | check the "zxz" Euler convention against fixtures |
| `math.tex` | `typeset(src, options) -> MathBox` with `PlacedItem`s: `Glyph { x, y, size, codepoint, glyph_id }`, `Rule`, `Line`, `Text`; `parse_font` for an OpenType MATH font; `expand_macros` | whether items carry source spans is not confirmed (spike SP-3); no font is bundled |
| `text.font` | TrueType/OpenType parsing, `Face.outline_into` an `OutlineSink`, metrics, variable-font coordinates | marked early; no shaping |
| `svg`, `xml` | XML events, `parse_path_d` into `PathBuf` (move, line, quad, cubic, close), `build_rect_path`, `build_ellipse_path`, `build_points_path`, `parse_transform`, colors, gradients, and a CPU rasterizer | it renders SVG to pixels; it has no "give me the document's paths" call, so we write the walker |
| `image` | PNG, JPEG, GIF decode and encode, resize, and an image diff (`DiffOptions`, `DiffReport`) | |
| `color` | color spaces and conversions | |
| `motion` | easing curves and springs | manim's rate functions are ported directly instead, to match numerically |
| `timeline` | frame and shutter timing | optional |
| `ffv1`, `flac`, `audio` | lossless video frames, audio | no mp4 or h264 anywhere; video goes through an `ffmpeg` subprocess |
| `config`, `cli`, `syntax`, `watch` | TOML config, `@derive(cli.Command)`, highlighting for `Code`, file watching | not yet inspected in detail |

## Packages that do not do what their name suggests

- **`gpu`** defines a `Gpu` service (buffers, textures, pipelines, passes, fences) but ships only
  the `Gpu.Sim` test layer, which does not rasterize. `RenderPipelineDesc` has no stencil state
  and no storage-buffer or dynamic-offset bind options, so it cannot express manim's fill even
  with a real backend. We bind wgpu-native ourselves.
- **`ui`** draws native windows on the GPU, but its device is private. `v.canvas` is limited to
  256 strokes and 128 triangles. It is not a way to show our frames at speed. On Linux it links
  wgpu-native v29 through C sources in the package (`linux/wgpu_linux.c`), which is the working
  example to read for SP-1.
- **`shader`** runs WGSL fragment shaders on the CPU. It is for shader toys, not for our vertex
  and stencil pipeline.

## Linking wgpu-native on Linux

From the `ui` package README:

- Needs Clang 19+, a Vulkan driver, wgpu-native v29 and its headers.
- Blood clears `CPATH` and `C_INCLUDE_PATH` when compiling native code. To use an unpacked
  wgpu-native release outside system paths, point `BLOOD_CC` at a wrapper script named without
  a `.sh` suffix:

  ```sh
  #!/bin/sh
  prefix="$HOME/.local/wgpu-native"
  exec clang -I"$prefix/include" -L"$prefix/lib" -Wl,-rpath,"$prefix/lib" "$@"
  ```

- FFI rules: a package with `extern service` needs `ffi: Ffi { symbols: [...] }` in its
  manifest; dependents need `Dep { allow_ffi: true }`; C callbacks must be listed in
  `allow_callbacks`. C sources are listed under `Ffi.linux: Link { c_sources, libs, ... }`.
- The package cache is at `~/.cache/blood/v1/pkgs/<hash>/`; package sources there are readable
  and are the best documentation for FFI patterns.

## State of the development machine (2026-12-31)

| Tool | State |
|---|---|
| Blood 0.0.28 | installed through mise |
| ffmpeg, typst, Python 3.14 | installed |
| wgpu-native | **not installed** (needed for SP-1 and everything that renders) |
| manimgl Python build | **not installed** (needed for fixtures and reference frames, SP-5) |
| latex, dvisvgm | **not installed** (only needed if Tex reference frames are wanted) |
| a math font (Latin Modern Math, STIX Two Math) | **not found** by `fc-list` (needed for SP-3) |
| Consolas, the Python default text font | not installed; pick another default |

Installing system packages is the owner's call. Ask before running a package manager.
