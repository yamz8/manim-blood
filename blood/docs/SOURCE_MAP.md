# Map of the Python source (manimgl v1.7.2 at `fafa083a`)

This is a static read of the reference source, made before the port started. Nothing was run.
Paths are relative to `manimlib/` unless they start with `tests/`, `docs/` or `example_scenes.py`.
Line numbers are for commit `fafa083a`; check them again if `master` has moved.

## Corrections to common assumptions about manimgl

- The renderer is **WebGPU (wgpu-py) + WGSL**. No moderngl, OpenGL, GLSL, geometry shaders or
  vertex attributes.
- The window is **rendercanvas.glfw + glfw**, not pyglet.
- Fill is **stencil winding count, then cover**. No triangulation, no earcut.
- `lock_data`, `affects_data`, `affects_shader_info`, `CONFIG` and `digest_config` no longer
  exist. See section 5 for what replaced them.
- `sympy` is in requirements but never imported.

## 1. Module inventory

25,833 lines of Python, 1,415 lines of WGSL in 22 files. Entry points `manimgl` and
`manim-render` map to `manimlib.__main__:main`.

**Top level**

| File | Lines | Purpose |
|---|---|---|
| `__init__.py` | 92 | star-exports the public API |
| `__main__.py` | 65 | CLI entry, scene run and reload loop |
| `config.py` | 399 | argparse + YAML merge into global `manim_config` (at import, :399) |
| `constants.py` | 159 | frame sizes, vectors, angles, colors, all read from config |
| `event_keys.py` | 51 | key and modifier codes |
| `extract_scene.py` | 194 | find and instantiate scenes in a user file |
| `logger.py` | 13 | rich logger |
| `module_loader.py` | 176 | import user file, deep reload |
| `typing.py` | 47 | aliases |
| `window.py` | 399 | preview window, presents frame, translates events |

**animation/**

| File | Lines | Purpose |
|---|---|---|
| animation | 244 | base `Animation`, lag and alpha logic |
| composition | 187 | AnimationGroup, Succession, LaggedStart, LaggedStartMap |
| creation | 251 | ShowCreation, Write, DrawBorderThenFill, text reveals |
| fading | 221 | FadeIn/Out, FadeTransform, VFade* |
| growing | 54 | GrowFromPoint family |
| indication | 422 | Indicate, Flash, FlashAround, passing flashes, waves |
| movement | 118 | Homotopy, PhaseFlow, MoveAlongPath |
| numbers | 64 | ChangingDecimal family |
| rotation | 75 | Rotating, Rotate |
| specialized | 55 | Broadcast |
| transform | 326 | Transform, ApplyMethod, _MethodAnimation, Restore, Swap |
| transform_matching_parts | 191 | matching by shape, string or tex |
| update | 67 | UpdateFromFunc, UpdateFromAlphaFunc |

**camera/**: camera 358 (render target, FrameStream readback, frame uniforms); camera_frame 268
(view as a Mobject, quaternion orientation).

**event_handler/**: event_dispatcher 95, event_listner 31, event_type 11 (global
`EVENT_DISPATCHER`).

**mobject/**

| File | Lines | Purpose |
|---|---|---|
| mobject | 2313 | base class, Group, Point, updaters, `.animate` builder |
| geometry | 1527 | arcs, lines, arrows, polygons |
| coordinate_systems | 787 | Axes, ThreeDAxes, NumberPlane, ComplexPlane, graphing |
| interactive | 569 | buttons, sliders, textbox, control panel |
| vector_field | 477 | VectorField, StreamLines |
| three_dimensions | 405 | Sphere, Torus, Cylinder, Cube, SurfaceMesh, VCube |
| fractals | 312 | shader-drawn Mandelbrot, Julia, Newton |
| probability | 308 | SampleSpace, BarChart |
| number_line | 307 | NumberLine, UnitInterval, Slider |
| matrix | 296 | Matrix variants |
| numbers | 242 | DecimalNumber, Integer |
| changing | 176 | AnimatedBoundary, TracedPath, TracingTail |
| shape_matchers | 131 | SurroundingRectangle, Cross, Underline |
| mobject_update_utils | 123 | always, f_always, always_redraw |
| boolean_ops | 121 | Union, Difference, Intersection, Exclusion |
| functions | 120 | ParametricCurve, FunctionGraph, ImplicitFunction |
| value_tracker | 86 | ValueTracker family |
| frame | 56 | ScreenRectangle family |

**mobject/svg/**: brace 185, drawings 775, old_tex_mobject 330 (not exported), special_tex 84,
string_mobject 589, svg_mobject 450, tex_mobject 277, text_mobject 509.

**mobject/types/**: vectorized_mobject 1490, surface 585, video_mobject 403, dot_cloud 190,
point_cloud_mobject 106, image_mobject 92.

**renderer/**: drawing 541, gpu 360, renderer 222, shared_buffer 166, texture 150,
shader_source 134, pipeline 123, uniform_block 118, material 87.

**scene/**: scene 947, interactive_scene 651, scene_file_writer 399, scene_embed 248.

**utils/**: space_ops 426, bezier 422, structured_array 244, iterables 213, color 197,
tex_to_symbol_count 185, tex_file_writing 164, rate_functions 109, svg_export 102,
simple_functions 101, paths 83, file_ops 59, images 52, directories 50, family_ops 47, tex 41,
sounds 40, cache 34, debug 32, dict_ops 22.

**Assets in manimlib**

- `default_config.yml` (205 lines), `tex_templates.yml` (736 lines, 58 templates).
- 10 top-level shaders, each holding `vs_main` and `fs_main` (lines): stroke 389,
  newton_fractal 200, fill 107, mandelbrot_fractal 100, true_dot 78, textured_surface 59,
  surface 40, video 33, present 31, image 22.
- 12 inserts in `shaders/inserts/` (lines): surface_mesh 106, project_point 44,
  finalize_color 44, read_data 33, image_quad 28, complex_functions 20, frame_units 18,
  frame_uniforms 16, clip_test 14, quad_corners 12, mobject_uniforms 11, fill_color 10.

**Referenced but not shipped**: `mobject/svg/drawings.py` names `lightbulb` (:91), `video_icon`
(:267), `Bubbles_speech.svg` (:355, :553), `Bubbles_double_speech.svg` (:557),
`Bubbles_thought.svg` (:561), `earth` (:574). `types/surface.py:543` names `White.png`. They
resolve through the configured image directories.

## 2. External dependencies

| Library | Where | What is used |
|---|---|---|
| numpy | everywhere | structured dtypes, broadcasting, views; also linspace, arange, repeat, argsort, isclose, resize, gradient, einsum, roots, unique, bincount, linalg.norm/inv, nan_to_num |
| wgpu | camera/camera.py, window.py, renderer/* | device, buffers, bind groups, pipelines, render bundles, map_async |
| rendercanvas, glfw | window.py:3-6 | canvas, events, monitor placement |
| scipy Rotation | utils/space_ops.py:6, camera/camera_frame.py:7 | rotvec, quat, matrix, euler |
| scipy.linalg | utils/bezier.py:4 | `solve_banded` (:291), `solve` (:306) for smooth curves |
| scipy solve_ivp | mobject/vector_field.py:6 | stream lines (:68) |
| scipy optimize, distance | mobject/svg/string_mobject.py:6-7 | `linear_sum_assignment` + `cdist` for glyph matching (:164-168) |
| scipy.ndimage | tests/render_compare.py only | edge mask |
| fontTools cu2qu | utils/bezier.py:5 | `curve_to_quadratic` (:241), home-made fallback at :343 |
| skia-pathops | mobject/boolean_ops.py:4 | union, difference, intersection, xor |
| isosurfaces | mobject/functions.py:3 | `plot_isoline` (:104) |
| svgelements | mobject/svg/svg_mobject.py:6 | SVG parse, transforms, arcs |
| manimpango | mobject/svg/text_mobject.py:10 | MarkupUtils.validate (:62), text2svg (:79), font registration (:506-509) |
| pygments | text_mobject.py:452-456 | `Code` highlighting |
| Pillow | camera, renderer/gpu.py:172, image and video mobjects | load images, save frames |
| av (PyAV) | types/video_mobject.py:6 | decode video |
| pydub | scene/scene_file_writer.py:10 | mix audio |
| trimesh, pywavefront | types/surface.py:4-5 | OBJ/MTL for ThreeDModel |
| matplotlib | utils/color.py:8, :191 | colormaps by name |
| colour | config.py:4, utils/color.py, utils/iterables.py | Color class, named colors |
| IPython | scene/scene_embed.py:9-10, interactive_scene.py:6, `__main__.py`:12 | embedded shell |
| pyperclip | scene_embed.py:4, interactive_scene.py:5 | clipboard |
| pyyaml, addict | config.py, tex_file_writing.py, extract_scene.py | config, attribute dict |
| diskcache, appdirs | utils/cache.py, utils/directories.py:5 | disk cache, cache path |
| validators, urllib | utils/file_ops.py:8 | download assets given as URLs |
| tqdm, rich | scene.py:12, scene_file_writer.py:11, logger.py | progress, logging |

Stdlib with real behavior behind it: `difflib.SequenceMatcher` (transform_matching_parts), `re`
with verbose patterns and backreferences (string and tex mobjects), `xml.etree`, `pickle`
(mobject.py:634), `inspect`, `importlib`, `argparse`.

External binaries: `ffmpeg` (scene_file_writer.py:241 stdin pipe, :344 audio mux); `latex` or
`xelatex` (tex_file_writing.py:113); `dvisvgm` (:138); file openers (scene_file_writer.py
:380-394); `aplay`/`afplay`/powershell (utils/sounds.py:26-39).

## 3. Rendering pipeline

### 3.1 Data model

Each mobject has `data`, a 1-D array of float32 records, and `uniforms`, a length-1 record laid
out to std140-style rules. Both are `StructuredArray` (utils/structured_array.py:18).

| Class | Per-record fields | Extra uniforms | Shader, verts per record |
|---|---|---|---|
| Mobject (mobject.py:81-88) | point3, rgba4 | COMMON_UNIFORMS (uniform_block.py:21): is_fixed_in_frame, shading3 (reflectiveness, gloss, shadow), clip_plane0..3 (vec4 each) | none |
| VMobject (vectorized_mobject.py:64-88) | point3, stroke_rgba4, stroke_width1, subpath_range2 | anti_alias_width, joint_roundness, flat_stroke, stroke_width_in_scene_units, unit_normal3, fill_rgba4, fill_rgba_end4, gradient_start3, gradient_end3, fill_border_width | fill.wgsl + stroke.wgsl |
| Surface (surface.py:42-56) | point3, rgba4 | resolution2 | surface.wgsl, 6 |
| TexturedSurface (surface.py:387-398) | point3, im_coords2, opacity1 | resolution2, num_textures | textured_surface.wgsl, 6 |
| TexturedGeometry (surface.py:504) | same, triangle list | resolution (0,0) | textured_surface.wgsl, 1 |
| DotCloud (dot_cloud.py:27-40) | point3, radius1, rgba4 | anti_alias_width, glow_factor | true_dot.wgsl, 6 |
| ImageMobject (image_mobject.py:22-31) | point3, im_coords2, opacity1 (4 records) | none | image.wgsl, 6 |
| VideoMobject (video_mobject.py:258-268) | as image | frame | video.wgsl, 6 |
| PlaneFractal (fractals.py:64) | point3 (4 corners) | Mandelbrot: scale_factor, offset, parameter, opacity, n_steps, colors[9]. Newton: coefs[6], roots[5], colors[5], flags | mandelbrot, newton |
| CameraFrame (camera_frame.py:25-33) | 5 points: center, L, R, D, U | orientation quaternion, fovy | not drawn |

- Fill color is a per-mobject uniform, at most a two-color linear gradient. Stroke color and
  width are per point.
- VMobject points are quadratic Béziers with shared anchors `[a0, h0, a1, h1, ..., an]`, always
  an odd count. A null curve (handle equal to its anchor) separates subpaths. `subpath_range`
  stores the distance back and forward to the subpath's ends (:951).
- Surfaces store no normals; the shader derives them from grid neighbors (surface_mesh.wgsl).
- CameraFrame: view = rot^T * translate / scale (:110-127), Euler axes "zxz", default fovy 45°.
- Frame-wide uniforms (gpu.py:37): view mat4, frame_rescale_factors3, frame_scale,
  camera_position3, pixel_size, light_position3.

### 3.2 Per frame on the CPU

`Scene.draw_frame` (scene.py:241) calls `Camera.capture` (camera.py:327), which resizes the
target, sends frame uniforms, then calls `Renderer.draw` (renderer.py:93):

1. `resolve` (:181) flattens families, skips empty or shaderless mobjects, stable-sorts by
   z_index, and keeps one `Drawing` per mobject, cached by identity across frames.
2. Each drawing writes uniforms and realizes textures.
3. `group` (:135) merges consecutive drawings into one draw if they share a Material, have
   byte-equal uniforms, the same depth test and the same stroke_behind. Filled ones merge only
   if they share a `fill_group` (disjoint bounding boxes).
4. Run leaders write records, then dirty ranges upload.
5. `Bundling` (:23) records a render bundle once draws are unchanged for 2 frames, then replays.
6. Everything goes in a single render pass.

Responsibilities in `renderer/`: `Gpu` (gpu.py:99) is the device plus caches for modules,
textures, samplers, layouts, pipelines and shared buffers. `Material` (material.py:23) is
compiled modules and layouts per `Drawing.key` (drawing.py:47). `Drawing` (:23),
`SurfaceDrawing` (:297), `VDrawing` (:382) say how each kind draws. `SharedBuffer`
(shared_buffer.py:13) is a CPU mirror, bump-allocated per frame, doubling growth, starting at
256 uniform blocks or 4,096 records. `PipelineState` (pipeline.py:39) is depth, stencil and
color-write state.

Bind groups (shader_source.py:23-30): group 0 is frame uniforms; group 1 is mobject uniforms
with dynamic offset; group 2 has binding 0 = records as a read-only storage buffer with dynamic
offset, 1 = sampler, 2+ = textures. There are no vertex buffers.

Shader assembly (shader_source.py): recursive textual `#INSERT x.wgsl`; generated code replaces
`// DATA_LAYOUT`, `// MOBJECT_UNIFORMS` and `// TEXTURES` from the dtypes; regex replacement
for user color code at `///// INSERT COLOR FUNCTION HERE /////` (mobject.py:1956, :1969).

### 3.3 Techniques

- **Fill** (drawing.py:493-530, fill.wgsl). Six vertices per curve: a fan triangle to the
  subpath base point plus a curve triangle with a Loop-Blinn `y = x^2` discard. Three passes:
  winding count into stencil (increment-wrap front, decrement-wrap back, no color or depth);
  anti-aliased border using the stroke shader with `IS_FILL_BORDER=true` where stencil is 0;
  cover where stencil is nonzero, resetting it to 0.
- **Stroke** (stroke.wgsl). 186 vertices per curve: 31 quads, 28 for polyline segments and 3
  for the joint fan. Step count adapts to curve area. Joints blend miter to round by angle and
  `joint_roundness`. One stroke_width unit is 0.01 scene units. Strokes face the camera, or lie
  flat to `unit_normal` when flat_stroke is set.
- **stroke_behind** swaps fill and stroke order.
- **Surfaces**. If translucent or `sort_to_camera`, triangles are argsorted on the CPU back to
  front and sent as an index buffer each frame (drawing.py:325-340).
- **Dots**. Camera-facing quads, disc discard, glow `pow(1-r, glow_factor)`, optional sphere
  shading.
- **Projection** (project_point.wgsl). `mix(view*p, p, is_fixed_in_frame)` with a hand-built
  perspective divide: z = 0.5*(1 - 1.1*z), w = 1 - z.
- **Depth**. Format depth24plus_stencil8; compare is "less" or "always" by the mobject's
  depth_test.
- **Blend**. src_alpha / one_minus_src_alpha; alpha uses one / one_minus_src_alpha
  (pipeline.py:24-35). Target is rgba8unorm.
- **Anti-aliasing**. Analytic in fragment shaders; MSAA off by default, 4x for ThreeDCamera
  (camera.py:191-233, :356).
- **Clip planes**. Up to 4, by fragment discard.
- **Lighting** (finalize_color.wgsl). One point light, default (-10, 10, 10).
- **Readback**. `FrameStream` (camera.py:30) maps a buffer one frame behind and handles
  256-byte row padding. A synchronous path is at :262.
- **Window present**. Fullscreen triangle via present.wgsl (window.py:213), deliberately to a
  non-sRGB format (:160-166).

## 4. Scene and animation runtime

- **Lifecycle** (scene.py:150-185): file_writer.begin, setup, construct, interact, tear_down.
- **play** (:575-592): prepare_animation, update_rate_info, pre_play, begin_animations (:527),
  progress_through_animations (:547), finish_animations (:565), post_play.
- **Per frame**: advance time, `animation.update_reference_mobjects`,
  `animation.interpolate(t/run_time)`, update_mobjects (updaters), draw, emit frame.
- **Time**: `np.arange(0, run_time, 1/fps) + 1/fps` (:462). Skipping yields only `[run_time]`.
  With a window, fps is forced to 30 (:106) and paced by sleep (:256-259). Random seeds are set
  to 0 (:141).
- **wait** :594, **hold_loop** :621, **wait_until** :626.
- **Animation base** (animation/animation.py). `begin` copies the starting mobject, zips
  families and settles interpolation. Then interpolate, interpolate_mobject,
  interpolate_submobject, with lag from `get_sub_alpha` (:196). `finish` and
  `clean_up_from_scene` close it.
- **Composition**. AnimationGroup begins all children up front. Succession begins each lazily
  (composition.py:123-154).
- **Scene list**. `scene.mobjects[0]` is the camera frame. `add` removes then appends. `remove`
  can break up groups and keep the remaining members (utils/family_ops.py). Undo, redo and
  checkpoints use `SceneState` (:881), which copies mobjects and restores through `become`.
- **Writing** (scene_file_writer.py). Raw RGBA to ffmpeg stdin (:216-241); default
  libx264/yuv420p; transparent uses prores_ks .mov; GIF supported; output goes to a temp file,
  then moves. `--subdivide` writes one file per animation (:126, :187). `begin_insert` (:265)
  writes extra clips. There is no "sections" concept. Audio: pydub overlay, export wav, ffmpeg
  mux as AAC 320k (:137-180, :317-346).
- **Window vs. file**. A window owns its own Gpu and scenes shown in it draw with that device.
  File-only scenes create their own (window.py:151-168).
- **Embed** (scene_embed.py:25). IPython shell over the caller's frame locals (:47-59), scene
  shortcuts (:61), GUI redraw hook (:84), autoreload, reload by raising KillEmbedded.
  `checkpoint_paste` (:204-248) runs clipboard code; a leading comment keys saved state.
- **Config** (config.py). Merges default_config.yml, `./custom_config.yml`, `--config_file` and
  CLI flags. Flags: `-w -s -l -m --hd --uhd -f -p -i/--gif -t --vcodec --pix_fmt -q -a -o
  --finder --subdivide --file_name -n -e -r --fps -c --leave_progress_bars
  --show_animation_progress --prerun --video_dir --config_file -v --log-level --clear-cache
  --autoreload`. Defaults: 1920x1080, 30 fps, background #333333, frame_height 8.0.
- **Events**. window.py:290-399 translates canvas events to `Scene.on_*` (scene.py:733-865),
  then `EVENT_DISPATCHER.dispatch` (event_dispatcher.py:37) routes to mobject listeners by hit
  test. A callback returning `False` stops propagation.
- **InteractiveScene** (651 lines). Select, grab, resize, recolor, copy/paste, group, nudge,
  undo. Key table at :481-551. Its own comment (:57) calls it buggy and a work in progress.

## 5. Dynamic features

### 5.1 Class hierarchy

Deepest chain is 8: Mobject, VMobject, SVGMobject, StringMobject, Tex, TexText,
TexTextFromPresetString, Checkmark.

```
Mobject
  Group -> Cube -> Prism; ThreeDModel; ColorSliders; ControlPanel
  Point, CameraFrame, MotionMobject, Button
  ValueTracker -> Exponential, Complex, ControlMobject -> EnableDisableButton, Checkbox, LinearNumberSlider, Textbox
  PlaneFractal -> Mandelbrot -> Julia; Newton -> MetaNewton
  PMobject -> DotCloud -> TrueDot, GlowDots -> GlowDot; PGroup
  ImageMobject -> VideoMobject -> Sprite
  Surface -> ParametricSurface, Sphere, Torus, Cylinder -> Cone, Line3D; Disk3D, Square3D, TexturedSurface -> TexturedGeometry
  VMobject
    TipableVMobject -> Arc -> ArcBetweenPoints -> CurvedArrow -> CurvedDoubleArrow
                       Arc -> Circle -> Dot -> SmallDot; Circle -> Ellipse
                       Line -> DashedLine, TangentLine, StrokeArrow, Underline, Arrow -> Vector, NumberLine -> UnitInterval
    Polygon -> RegularPolygon -> Triangle -> ArrowTip
    Polygon -> Rectangle -> Square, RoundedRectangle, SampleSpace, ScreenRectangle -> FullScreen*, SurroundingRectangle -> BackgroundRectangle
    AnnularSector -> Sector; Annulus, Elbow, CubicBezier, Polyline, DashedVMobject
    Union, Difference, Intersection, Exclusion
    ParametricCurve -> FunctionGraph; ImplicitFunction; TracedPath -> TracingTail
    Matrix -> DecimalMatrix -> IntegerMatrix; TexMatrix; MobjectMatrix
    DecimalNumber -> Integer; VectorField -> TimeVaryingVectorField; BraceLabel -> BraceText; Speedometer
    SVGMobject -> StringMobject(ABC) -> Tex -> TexText, Brace -> LineBrace
                  StringMobject -> MarkupText -> Text, Code
                  SVGMobject -> SingleStringTex -> OldTex -> OldTexText; Lightbulb, VideoIcon, VectorizedEarth
    VGroup (Group + VMobject) -> Axes (+ CoordinateSystem ABC) -> ThreeDAxes, NumberPlane -> ComplexPlane
                              -> VGroup3D -> VCube -> VPrism; Dodecahedron, Prismify
                              -> SurfaceMesh, StreamLines, AnimatedStreamLines, BarChart, Slider, Bubble, Clock, Piano, ...
Animation
  Transform -> ReplacementTransform, TransformFromCopy, MoveToTarget -> _MethodAnimation, ApplyMethod, ApplyFunction, Restore,
               CyclicReplace -> Swap, Fade -> FadeIn/FadeOut, FadeTransform, GrowFromPoint, Indicate, TurnInsideOut, ...
  AnimationGroup -> Succession, LaggedStart -> LaggedStartMap, TransformMatchingParts -> Shapes, Strings -> Tex, Flash, ...
  ShowPartial -> ShowCreation -> Uncreate; ShowPassingFlash;  DrawBorderThenFill -> Write;  Homotopy;  Rotating -> Rotate
Scene -> InteractiveScene -> BlankScene; ThreeDScene.   Camera -> ThreeDCamera.
```

Multiple inheritance in three places: `VGroup(Group, VMobject)`, `VectorizedPoint(Point,
VMobject)`, `Axes(VGroup, CoordinateSystem)` (coordinate_systems.py:441).

### 5.2 Features that need a design answer (line numbers are mobject/mobject.py unless noted)

| Feature | Where | What it relies on |
|---|---|---|
| Template-method constructor | :98 | base init calls overridable init_data, init_uniforms, init_points, init_colors; subclasses set fields before `super().__init__` (e.g. functions.py:28-33) |
| `**kwargs` forwarding | almost all constructors | style options pass through many levels; dict configs merged recursively (coordinate_systems.py:462-470) |
| Family graph | :120-122 | submobjects and parents back-pointers; several parents allowed. Cached `family` (:398) and bounding box (:320-354), invalidated upward |
| `.animate` | :2158-2239 | `__getattr__` forwards any method to a generated target; chaining; `override_animate` |
| `.always`, `.f_always` | :2284, :2297 | same proxy, creating updaters |
| Updaters | :2247-2280 | closures over arbitrary mobjects; `inspect.signature` decides whether dt is passed |
| `always_redraw`, `always`, `f_always` | mobject_update_utils.py:26-123 | bound methods as values |
| ApplyMethod | animation/transform.py:156-190 | bound method + args as data |
| copy | :645-681 | deep for data, uniforms, submobjects; updater list shares closures; attributes pointing at family members are remapped by index via `__dict__` |
| become | :699-725 | aligns families, copies data, remaps named attributes |
| generate_target, save_state, restore | :683-697 | optional mobject-valued fields |
| Serialization | :617-642 | pickle |
| Alignment and interpolation | :1739, :1775, :1808, :1857 | pad families and points to match; `path_func` for `pointlike_data_keys`; `keep_larger` for structural keys |
| Dynamic uniforms | :1889 | `set_uniform(**kwargs)`, keyed by string |
| Operators | :148-152, :383-393, :2119; vectorized :1402 | `+` groups, `*` replicates, index, slice, iterate, len. Group `+` mutates |
| Index by string, regex, span | string_mobject.py:553 | `tex["x^2"]`, `tex[re.compile(..)]` |
| `triggers_refresh` | vectorized_mobject.py:1315 | decorator adding a `refresh=` kwarg around point mutators |
| `affects_mobject_list` | scene/scene.py:307 | decorator, 8 uses |
| Ad-hoc attributes | coordinate_systems.py:207-208, vector_field.py:401, :461-467, probability.py:157-191 | fields added from outside, checked with hasattr |
| Classes as values | coordinate_systems.py:168, :355; indication; LaggedStartMap | constructor passed as argument |
| Identity hashing | creation.py ~:87, :140-143; indication.py; renderer drawing cache | mobjects as map keys |
| Frame introspection | :2100, scene_embed.py:47 | `sys._getframe`, caller locals |
| Runtime code execution | extract_scene.py:24, :178; module_loader.py | exec user source, deep reload |

What replaced `lock_data`: `StructuredArray.version` counts writes, so the renderer uploads only
changed data. `prepare_interpolation` works out which fields are identical in start and end
(skip) or can be blended in one pass. `being_written()` marks a block of writes through views.

Global mutable state: `manim_config`; `EVENT_DISPATCHER`; `SVG_HASH_TO_MOB_MAP` and
`PATH_TO_POINTS` (svg_mobject.py:34-35); disk `_cache`; `VideoSource._sources`.

Precision: mobject data is float32. ValueTracker keeps float64/complex128 outside uniforms
(value_tracker.py:16-86). Geometry helpers compute in float64.

Duplicate definition: `VMobject.rotate` is defined at vectorized_mobject.py:1146 and :1375. The
second is the one in effect.

## 6. Text, TeX and SVG

**TeX flow**: `Tex` (tex_mobject.py:35) wraps the string in `align*` and inserts color commands
as invisible labels. `latex_to_svg` (tex_file_writing.py:56) fills the template and writes
`working.tex`. `latex` runs with `-interaction=batchmode -halt-on-error`. `dvisvgm <dvi> -n -v 0
--stdout` yields an SVG of glyph outlines. `SVGMobject` parses it. Scale is calibrated by
rendering "0" (tex_mobject.py:26).

**Text flow**: `MarkupText`/`Text` builds Pango markup, manimpango `text2svg` writes a temp SVG
(text_mobject.py:53-100), then the same SVG path.

**Substring mapping** (string_mobject.py). `parse` (:214-375) resolves isolate/t2c/t2f spans.
Labels are encoded as fill colors and read back (:87). When the labelled render is not used
directly, both versions are rendered and glyphs paired by Hungarian assignment (:117-169).

**SVG import** (svg_mobject.py:57). Path, Line, Rect, Circle, Ellipse, Polygon, Polyline,
`<use>`, transforms, arcs. No SVG text. y is flipped. Cubics go through cu2qu.

**Matching animations**. TransformMatchingStrings/Tex use substring matching plus
`TEX_TO_SYMBOL_COUNT`.

**Caching**: `lru_cache` in memory; `@cache_on_disk` (utils/cache.py, diskcache, 1 GB, key =
hash of function name and args); per-process SVG hash map.

**Braces** are `Tex(\underbrace{\qquad})` stretched at specific submobjects (brace.py:32).
DecimalNumber uses Text for digits, and Tex for "i" or strings with a backslash
(numbers.py:25-31).

## 7. Tests in the Python repo

| File | Kind | Covers |
|---|---|---|
| tests/render_compare.py | CLI harness | captures reference renders, then compares |
| tests/scenes.py | 24 scenes | inputs for the harness |
| tests/readback.py | script | frame count and last-frame equality |
| tests/surface_order.py | script | translucent order independent of winding |
| tests/preview_window.py | script, needs display | window presents without error |
| tests/bounding_box.py | script | bounding box caching |
| tests/test_coordinate_systems.py, test_space_ops.py | unit tests | math |

The harness runs `manimgl <file> <Scene> -w -l` in a subprocess (`-s` for stills) with lossless
libx264rgb crf 0, and compares per-channel maximum absolute difference, default tolerance 0.
Edge pixels can be masked. No golden images are committed; references go to
`~/.cache/manimgl-render-refs`.

Scenes in `tests/scenes.py`:

- Stills: Fills, Strokes, PartialDraws, TextAndTex, ClipPlanes, ClippedInThree, Surfaces,
  TransparentSurfaces, TexturedAndImages, Videos, Filtering, DotsAndVectors, FixedInFrame,
  Zoomed, ByCode, DrawnTogether.
- Videos: VideoPlayback, AnimWrite, AnimTransform, AnimShapes, AnimUpdaters, AnimCamera,
  AnimTextTransform, AnimSorted.
- Needing neither TeX nor fonts, stills: Fills, Strokes, ClippedInThree, Surfaces,
  TransparentSurfaces, TexturedAndImages, Videos, Filtering, DotsAndVectors, ByCode,
  DrawnTogether. Videos: AnimShapes, AnimSorted, VideoPlayback.

## 8. Public API

`from manimlib import *` star-imports constants, window, all 13 animation modules,
camera.camera, the mobject modules, interactive_scene, scene, uniform_block and 16 utils
modules. No `__all__`, so names such as `np` leak through and user scenes rely on them.

Public classes: animation 79 (indication 18, transform 16, fading 10, creation 8, movement 5,
composition 4, growing 4, transform_matching_parts 4, numbers 3, update 3, rotation 2); mobject
162 (geometry 28, drawings 20, three_dimensions 15, interactive 9, and the rest under 7 each).
Largest method counts: mobject.py 257, vectorized_mobject 123, geometry 94, scene 85,
coordinate_systems 61.

`example_scenes.py`:

| Scene | Line | Exercises |
|---|---|---|
| OpeningManimExample | 12 | Text, NumberPlane, IntegerMatrix, apply_matrix, ComplexPlane |
| AnimatingMethods | 71 | `.animate`, get_grid, gradients, apply_function |
| TextExample | 115 | Text with t2c/t2f/t2s/t2w |
| TexTransformExample | 156 | TransformMatchingStrings, TransformMatchingShapes |
| TexIndexing | 228 | substring and regex indexing, FlashAround, isolate |
| UpdatersExample | 281 | always_redraw, `.always`, `.f_always`, dt updaters, Brace |
| CoordinateSystemExample | 346 | Axes, c2p, h/v lines, f_always |
| GraphExample | 425 | get_graph, discontinuities, graph labels, ValueTracker |
| TexAndNumbersExample | 503 | make_number_changeable, ImplicitFunction, ChangeDecimalToValue |
| SurfaceExample | 570 | textured surfaces, SurfaceMesh, camera motion, moving light |
| InteractiveDevelopment | 650 | `self.embed()` |
| ControlsExample | 696 | Textbox, Checkbox, ColorSliders, ControlPanel |

## 9. Import graph: cycles and upward edges

1. `utils.directories` <-> `utils.file_ops` (the only true top-level cycle).
2. Mobject modules importing animations: `mobject.svg.brace` (composition, fading, growing),
   `mobject.svg.drawings` (composition, rotation), `mobject.vector_field` (indication).
3. Function-level imports hiding cycles: `mobject.mobject` -> `mobject.shape_matchers` and
   `animation.transform`; `mobject.svg.tex_mobject` -> `mobject.numbers`.
4. `mobject.mobject` depends on `renderer` (drawing, texture, uniform_block, shader_source) and
   on `event_handler`.
5. `utils.debug` depends on mobjects.
6. `constants` depends on `config`, so nearly everything depends on parsed CLI and YAML.

`animation.creation`'s only text dependency is `string_mobject`.
