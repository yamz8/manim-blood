# API map

WP-02 freeze. Paths are what `blood map` printed after `blood check`. "frozen" means a later package must not change the signature. Adding a variant or a method is a supervisor change when the row says so. Dropped Python names that this package does not implement are omitted on purpose.

`.animate` is specified by decision 001 and is not frozen here. Add it. Do not reshape `duplicate`, `Result` updaters, or `Option<MobId>` to make room for it.

| Python or new | Blood path | State | Note |
|---|---|---|---|
| new | `manim.Error` | frozen | One package error. New variants are a supervisor change. |
| new | `manim.Error.Stale` | frozen | Generation mismatch or a free slot. The slot is not read. |
| new | `manim.Error.FamilyShape` | frozen | Shapes differ. Not an excuse to ship `become` without `align_family`. |
| new | `manim.Error.OutOfRange` | frozen | Child, family, or record index. |
| new | `manim.Error.Cycle` | frozen | A mob added into its own family, including a longer cycle. |
| new | `manim.Error.Todo` | frozen | Signature is real. Body is not ported. |
| new | `manim.scene` | frozen | `fn(mut Scene) -> Result<(), manim.Error>`. A stored function cannot `fail`. |
| new | `manim.run` | frozen | Takes the registered list and argv. Parses `Options`, then fails `Todo`. Also fails `cli.Usage`. |
| new | `manim.world.MobId` | frozen | `index: u32`, `generation: u32`. Slot 0 is live. |
| new | `manim.world.MobId.index` | frozen | `u32.MAX` means `none`. Zero does not. |
| new | `manim.world.MobId.generation` | frozen | Generation at issue. `none` uses 0. |
| new | `manim.world.MobId.none` | frozen | `index: u32.MAX`. Not a zero id. |
| new | `manim.world.Kind` | frozen | Selects layout later. Names only, here. |
| `Group` | `manim.world.Kind.Group` | frozen | No point records. |
| `VMobject` | `manim.world.Kind.Path` | frozen | Quadratic path. Layout is WP-03. |
| `Surface` | `manim.world.Kind.Surface` | frozen | Triangle grid. |
| `TexturedSurface` | `manim.world.Kind.TexturedSurface` | frozen | Surface plus texture coordinates. |
| `DotCloud` | `manim.world.Kind.Dots` | frozen | Disc cloud. |
| `ImageMobject` | `manim.world.Kind.Image` | frozen | Textured quad. |
| `VideoMobject` | `manim.world.Kind.Video` | frozen | Quad fed by decoded frames. |
| `PlaneFractal` | `manim.world.Kind.Fractal` | frozen | Shader-drawn quad. |
| `CameraFrame` | `manim.world.Kind.CameraFrame` | frozen | Not drawn. |
| `ValueTracker` | `manim.world.Kind.Value` | frozen | Scalar outside the record array. |
| new | `manim.world.Rgba` | frozen | Local `{ r, g, b, a: f32 }`. Not the `color` package. WP-12 may replace it through the supervisor. |
| new | `manim.world.Style` | frozen | `fill`, `stroke`, `stroke_width`. Embedded by constructors. Not a `Mob` field. |
| new | `manim.world.Extra` | frozen | At least `Empty`. WP-13 adds variants through the supervisor. |
| new | `manim.world.Extra.Empty` | frozen | No extra state. |
| new | `manim.world.Args` | frozen | One `Option<MobId>` field, `mob`. Not a four-field struct. Not a zero id. |
| new | `manim.world.NextToArgs` | frozen | Built-in's own args. `target: Option<MobId>`, `direction: math.DVec3`. |
| `add_updater` | `manim.world.Updater` | frozen | Built-ins plus `Custom`. Adding a variant is a supervisor change. |
| new | `manim.world.Updater.NextTo` | frozen | `{ args: NextToArgs }`. |
| new | `manim.world.Updater.Rotate` | frozen | `{ rate: f64 }`. |
| updater closure | `manim.world.Updater.Custom` | frozen | `fn(mut World, MobId, Args, f64) -> Result<(), manim.Error>`. Cannot `fail` or capture. |
| `Mobject` | `manim.world.Mob` | frozen | Public type, private fields. Construct only in `namespace manim.world`. |
| new | `manim.world.World` | frozen | Owns `Vec<Mob>` and a free list. No arena behavior in this package. |
| new | `manim.world.World.new` | frozen | Empty world. Does not allocate a sentinel slot. |
| `Mobject.copy` | `manim.world.World.duplicate` | frozen | Not `copy`. Not added to the original's parents. Remaps family ids in args and `extra`. |
| `Mobject.become` | `manim.world.World.become` | frozen | Do not ship without `align_family` (WP-14). |
| `Mobject.shift` | `manim.world.World.shift` | frozen | `by` is `math.DVec3`. Records stay `Vec<f32>`. |
| `Mobject.add` | `manim.world.World.add` | frozen | One child edge. A cycle fails `Cycle`. |
| `Group`, `+` | `manim.world.World.group` | frozen | `children: [MobId]`, returns the new id. |
| `__getitem__` | `manim.world.World.child` | frozen | `(id, index: u64) -> MobId`. Read, not `mut`. |
| `get_family` | `manim.world.World.family` | frozen | `mut`, because the real body fills the cache. Returns `Vec<MobId>`. |
| `Mobject.update` | `manim.world.World.update` | frozen | `(id, dt)`. Fails if any updater returns `Err`. Do not swallow it. |
| `add_updater` | `manim.world.World.add_updater` | frozen | Appends an `Updater`. |
| new | `manim.world.World.free` | frozen | Returns the slot and bumps generation. |
| `next_to` | `manim.world.World.next_to` | frozen | `(id, other, direction: math.DVec3)`. Not a `.Right` enum. Buff is not frozen. |
| `set_color` | `manim.world.World.set_color` | frozen | Color is `Rgba`. Opacity and a color list are not frozen. |
| new | `manim.anim.Span` | frozen | `start`, `end`, seconds. |
| `Animation` header | `manim.anim.Header` | frozen | `run_time`, `rate`, `lag_ratio`, `remover`, `time_span`. Not `Copy`. |
| `rate_func` | `manim.anim.Rate` | frozen | `Linear`, `Smooth`, `Custom { f: fn(f64) -> f64 }`. Curves are not ported. |
| `path_func` | `manim.anim.PathFn` | frozen | `Straight`, `Custom { f: fn(f64) -> math.DVec3 }`. Paths are not ported. |
| `Animation` | `manim.anim.Anim` | frozen | `Custom` plus placeholder `Hold`. WP-30 adds variants through the supervisor. |
| `UpdateFromAlphaFunc` | `manim.anim.Anim.Custom` | frozen | `header` plus `fn(mut World, MobId, f64) -> Result`. No stored `Args`. Do not change this variant. |
| new | `manim.anim.Anim.Hold` | frozen | Placeholder. Not a Python class. |
| `Animation.begin` | `manim.anim.begin` | frozen | `(mut world, mut anim, id)`. Body fails `Todo`. |
| `Animation.interpolate` | `manim.anim.interpolate` | frozen | Adds `alpha: f64`. Body fails `Todo`. |
| `Animation.finish` | `manim.anim.finish` | frozen | Body fails `Todo`. `clean_up` is not frozen. |
| new | `manim.render.Frame` | frozen | `width`, `height`, `fps`, all `u32`. |
| new | `manim.render.Target` | frozen | `Offscreen { width, height }` only. No window variant. |
| new | `manim.render.Target.Offscreen` | frozen | A size, not a surface handle. |
| new | `manim.render.Call` | frozen | The tape's enum. Not a renderer. |
| new | `manim.render.Call.BeginFrame` | frozen | Recorded `begin_frame`. |
| new | `manim.render.Call.DrawRecords` | frozen | Records, uniform bytes, vertex count. |
| new | `manim.render.Call.EndFrame` | frozen | Recorded `end_frame`. |
| new | `manim.render.Draw` | frozen | Service. No default layer. No GPU types. |
| new | `manim.render.Draw.begin_frame` | frozen | `(frame, target)` fails `manim.Error`. Tape records it. |
| new | `manim.render.Draw.draw_records` | frozen | `(Vec<f32>, Vec<u8>, vertices: u64)` fails `manim.Error`. `vertices` is a count. |
| new | `manim.render.Draw.end_frame` | frozen | Fails `manim.Error`. Tape records it. |
| new | `manim.render.Draw.Tape` | frozen | Layer over `Draw` and `Tape`. The one piece of real behavior. |
| new | `manim.render.Tape` | frozen | Readback service. A live device layer does not provide it. |
| new | `manim.render.Tape.calls` | frozen | `Vec<Call>` in order. Do not hide `Draw` behind a struct to get this. |
| `Scene` | `manim.scene.Scene` | frozen | Holds a `World` and a time `f64`. |
| new | `manim.scene.Scene.new` | frozen | Empty scene at time 0. |
| `Scene.play` | `manim.scene.Scene.play` | frozen | One `Anim`. A list is a composition variant, not a second `play`. |
| `Scene.wait` | `manim.scene.Scene.wait` | frozen | `duration: f64`. No parameter default. |
| `Scene.add` | `manim.scene.Scene.add` | frozen | One `MobId`. |
| CLI flags | `manim.scene.Options` | frozen | `@derive(cli.Command)`. One parser. Python spellings. |
| `-w` | `manim.scene.Options.write_file` | frozen | `--write_file`. Default false. |
| `-s` | `manim.scene.Options.skip_animations` | frozen | Save the last frame. `--skip_animations`. |
| `-l` | `manim.scene.Options.low_quality` | frozen | 480p. |
| `-m` | `manim.scene.Options.medium_quality` | frozen | 720p. |
| `--hd` | `manim.scene.Options.hd` | frozen | 1080p. |
| `--uhd` | `manim.scene.Options.uhd` | frozen | 4k. |
| `-t` | `manim.scene.Options.transparent` | frozen | Alpha channel. Not preview. |
| preview | `manim.scene.Options.preview` | frozen | Method, not a flag. True when `-w` is absent. |
| `-n` | `manim.scene.Options.start_at_animation_number` | frozen | `Option<str>`, including `3,6`. Not split here. |
| `-r` | `manim.scene.Options.resolution` | frozen | Default `1920x1080`. Not split into numbers here. |
| `--fps` | `manim.scene.Options.fps` | frozen | Default 30. |
| `-c` | `manim.scene.Options.color` | frozen | Default `#333333`. |
| `--video_dir` | `manim.scene.Options.video_dir` | frozen | Output directory. `Option<str>`. |
| `--file_name` | `manim.scene.Options.file_name` | frozen | `Option<str>`. |
| `--subdivide` | `manim.scene.Options.subdivide` | frozen | One file per animation. |
| `-i` / `--gif` | `manim.scene.Options.gif` | frozen | GIF output. |
| `--vcodec` | `manim.scene.Options.vcodec` | frozen | Default `libx264`. |
| `--pix_fmt` | `manim.scene.Options.pix_fmt` | frozen | Default `yuv420p`. |
| `-o` | `manim.scene.Options.open` | frozen | Open the file when done. Not an output path. |
| new | `manim.scene.Registered` | frozen | `name` plus the stored `Result` function. |

`Mob` fields are private, so they are not separate public items. The frozen set is `kind`, `records: Vec<f32>`, `uniforms: Vec<f32>`, `children`, `parents`, `updaters`, `z_index: i32`, `depth_test`, `version: u64`, a cached box, a cached family, and `extra`. Do not change `uniforms` to `Vec<u8>` without the supervisor. WP-03 names the byte layout.

## WP-11 bezier

Points are `math.DVec3`. Blood has no overloads, so a Python function that accepted a scalar or a point is two functions. `n_components` has no default; Python's is 8.

| Python or new | Blood path | State | Note |
|---|---|---|---|
| `CLOSED_THRESHOLD` | `manim.math.CLOSED_THRESHOLD` | new | `0.001`. Python defines it and never reads it. `is_closed` does not use it. |
| `bezier` (points) | `manim.math.bezier` | new | Empty fails `OutOfRange`. One point returns that point. |
| `bezier` (scalars) | `manim.math.bezier_f64` | new | Same basis. Rate functions use this form. |
| `partial_bezier_points` | `manim.math.partial_bezier_points` | new | `a == 1` copies the last point. |
| `partial_quadratic_bezier_points` | `manim.math.partial_quadratic_bezier_points` | new | Shortened quadratic. Points past the third are ignored. |
| `interpolate` | `manim.math.interpolate` | new | `f64`. |
| `interpolate` (point) | `manim.math.interpolate_point` | new | One alpha for the whole point. |
| `outer_interpolate` | `manim.math.outer_interpolate` | new | One start, one end, a flat alpha list. A scalar alpha is `interpolate_point`. |
| `set_array_by_interpolation` | `manim.math.set_array_by_interpolation` | new | Default lerp only. No custom `interp_func`. |
| `integer_interpolate` | `manim.math.integer_interpolate` | new | Truncates toward zero. Residue uses a positive remainder. |
| `mid` | `manim.math.mid` | new | `f64`. |
| `mid` (point) | `manim.math.mid_point` | new | |
| `inverse_interpolate` | `manim.math.inverse_interpolate` | new | `f64`. `0 / 0` is NaN. |
| `inverse_interpolate` (point) | `manim.math.inverse_interpolate_point` | new | Component-wise. |
| `match_interpolate` | `manim.math.match_interpolate` | new | `f64`. |
| `match_interpolate` (point) | `manim.math.match_interpolate_point` | new | Component-wise. |
| `quadratic_bezier_points_for_arc` | `manim.math.quadratic_bezier_points_for_arc` | new | `n_components` is required. Zero fails `OutOfRange`. |
| `approx_smooth_quadratic_bezier_handles` | `manim.math.approx_smooth_quadratic_bezier_handles` | new | One point returns that point. Two return the midpoint. |
| `smooth_quadratic_path` | `manim.math.smooth_quadratic_path` | new | fontTools is not called. Every cubic uses the fallback. |
| `get_smooth_cubic_bezier_handle_points` | `manim.math.get_smooth_cubic_bezier_handle_points` | new | Closed curves use the wrapped rows. A zero pivot fails `OutOfRange`. |
| `diag_to_matrix` | `manim.math.diag_to_matrix` | new | Scipy band storage to a dense row-major matrix. |
| `is_closed` | `manim.math.is_closed` | new | `allclose` defaults, not `CLOSED_THRESHOLD`. Empty is false. |
| `get_quadratic_approximation_of_cubic` | `manim.math.get_quadratic_approximation_of_cubic` | new | Lists of equal length. One curve is a one-element list. Five points per curve. Does not refuse. |
| `get_smooth_quadratic_bezier_path_through` | `manim.math.get_smooth_quadratic_bezier_path_through` | new | Fallback only. Fewer than two points fails `OutOfRange`. |
| `find_intersection` | not re-exported | dropped here | Python re-exports it from `space_ops`. A private copy serves the approximator. WP-10 owns the public function. |
| new | `manim.math.solve_dense` | new | Partial pivoting. Replaces `scipy.linalg.solve`. `None` if a pivot is 0. |
| new | `manim.math.solve_banded` | new | Replaces `scipy.linalg.solve_banded`. Expands the band and calls `solve_dense`. The spline band is lower 2, upper 1, not tridiagonal. |
