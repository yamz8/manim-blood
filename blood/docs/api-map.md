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
| new | `manim.math.Error` | ported | Local to this layer. Not a `manim.Error` variant. |
| new | `manim.math.Error.NoIntersection` | ported | `line_intersection` denominator is exactly zero. Python raises. |
| new | `manim.math.Error.ZeroQuat` | ported | SciPy rejects a zero quaternion. `DQuat.to_mat3` would return identity. |
| new | `manim.math.Error.Length` | ported | Batch slices differ. |
| new | `manim.math.Error.Axis` | ported | `normalize_along_axis` asked for an axis other than the last. |
| `cross` | `manim.math.cross` | ported | One pair of `DVec3`. Batches are `cross_many`. No NumPy broadcast. |
| `cross` batch | `manim.math.cross_many` | ported | Equal lengths. Fails `Length`. Empty is empty. |
| `cross2d` | `manim.math.cross2d` | ported | `a.x * b.y - a.y * b.x`. |
| `cross2d` batch | `manim.math.cross2d_many` | ported | Equal lengths. Fails `Length`. |
| `get_norm` | `manim.math.get_norm` | ported | `DVec3.length`. A component list is `norm_of`. |
| `get_norm` | `manim.math.norm_of` | ported | Sum of squares, including 2d and 4d. Matches Python overflow. |
| `get_dist` | `manim.math.get_dist` | ported | Two `DVec3`. |
| `normalize` | `manim.math.normalize` | ported | `fall_back` optional. Absent means zero. `norm > 0`, so NaN uses the fallback. |
| `normalize` | `manim.math.normalize_components` | ported | n-d, no fallback. Zeros when the length is not positive. |
| `poly_line_length` | `manim.math.poly_line_length` | ported | Fewer than two points is `0`. |
| `quaternion_mult` | `manim.math.quaternion_mult` | ported | Slice, not varargs. Empty is `(0, 0, 0, 1)`. Scalar last. |
| `quaternion_from_angle_axis` | `manim.math.quaternion_from_angle_axis` | ported | `DQuat.from_axis_angle`. A zero axis is the identity. |
| `angle_axis_from_quaternion` | `manim.math.angle_axis_from_quaternion` | ported | `(angle, axis)`. Identity axis is NaN, matching the Python divide. Zero quat fails `ZeroQuat`. |
| `quaternion_conjugate` | `manim.math.quaternion_conjugate` | ported | Negates xyz. Does not normalize. |
| `rotate_vector` | `manim.math.rotate_vector` | ported | One `DVec3`. `axis` defaults to `+Z` (`OUT`). `R @ v`. |
| `rotate_vector` batch | `manim.math.rotate_vectors` | ported | `(n, 3)`. |
| `rotate_vector` 2d | `manim.math.rotate_vector_2d` | ported | Also Python `rotate_vector_2d`. Counter-clockwise. |
| `rotate_vector` 2d batch | `manim.math.rotate_vectors_2d` | ported | `(n, 2)`. |
| `rotation_matrix_transpose_from_quaternion` | `manim.math.rotation_matrix_transpose_from_quaternion` | ported | SciPy `as_matrix()`, despite the name. Fails `ZeroQuat`. |
| `rotation_matrix_from_quaternion` | `manim.math.rotation_matrix_from_quaternion` | ported | Transpose of `as_matrix()`. Fails `ZeroQuat`. |
| `rotation_matrix` | `manim.math.rotation_matrix` | ported | `DMat3.from_axis_angle`. `x_axis` is the first NumPy column. Zero axis is identity. |
| `rotation_matrix_transpose` | `manim.math.rotation_matrix_transpose` | ported | Right-multiply a row of points by this. Same rotation as `rotation_matrix(...).mul_vec3`. |
| `rotation_about_z` | `manim.math.rotation_about_z` | ported | `DMat3.from_rotation_z`. Finite angles match. A non-finite angle is identity; Python fills the xy entries with NaN. |
| `rotation_between_vectors` | `manim.math.rotation_between_vectors` | ported | Absolute tolerance `1e-8`. Antiparallel axis is `v1 × RIGHT`, then `v1 × UP`. |
| `z_to_vector` | `manim.math.z_to_vector` | ported | `rotation_between_vectors(+Z, vector)`. |
| `angle_of_vector` | `manim.math.angle_of_vector` | ported | `atan2(y, x)`. `atan2(0, 0)` is `0`. |
| `angle_between_vectors` | `manim.math.angle_between_vectors` | ported | `[0, pi]`. A zero vector yields `0`. Cosine clipped to `[-1, 1]`. |
| `project_along_vector` | `manim.math.project_along_vector` | ported | Does not normalize. `point - (point · v) v`. |
| `normalize_along_axis` | `manim.math.normalize_along_axis` | ported | Last axis only (`1` or `-1`), which is the call site. A zero row stays zero. Other axes fail `Axis`. |
| `get_unit_normal` | `manim.math.get_unit_normal` | ported | `tol` defaults to `1e-6`. Aligned fallback is `-Y` (`DOWN`). |
| `thick_diagonal` | `manim.math.thick_diagonal` | ported | `thickness` defaults to `2`. Non-positive is all zeros. `dim` is `u64`. |
| `compass_directions` | `manim.math.compass_directions` | ported | `n` defaults to `4`, `start` to `+X` (`RIGHT`). Rotated about `+Z`. |
| `complex_to_R3` | `manim.math.complex_to_r3` | ported | Complex value is `DVec2` `(real, imag)`. |
| `R3_to_complex` | `manim.math.r3_to_complex` | ported | Drops `z`. |
| `complex_func_to_R3_func` | `manim.math.apply_complex_func` | ported | Applied here. A returned closure cannot capture. Drops `z`. `apply_complex_function` on a mobject keeps `z` and does not call this. |
| `center_of_mass` | `manim.math.center_of_mass` | ported | Empty slice is a NaN vector. Python's empty list is a scalar NaN. |
| `midpoint` | `manim.math.midpoint` | ported | Mean of two points. |
| `line_intersection` | `manim.math.line_intersection` | ported | Four vectors, not two pairs. Fails `NoIntersection` on an exact zero denominator. Result `z` is `0`. |
| `find_intersection` | `manim.math.find_intersection` | ported | Scalar. `threshold` defaults to `1e-5`. Any nonzero `z` selects the 3d formula. Parallel returns `p0`. |
| `find_intersection` batch | `manim.math.find_intersections` | ported | One nonzero `z` in the batch selects the 3d formula for every row. |
| `line_intersects_path` | `manim.math.line_intersects_path` | ported | Strict crossing of the xy projection. Endpoints and collinear overlaps are not hits. |
| `get_closest_point_on_line` | `manim.math.get_closest_point_on_line` | ported | Clamped to the segment. `a == b` is NaN. |
| `boxes_are_disjoint` | `manim.math.boxes_are_disjoint` | ported | Face contact counts as apart. Flat boxes are inflated. Fails `Length` when the slices differ and there are two or more mins. |
| `get_winding_number` | `manim.math.get_winding_number` | ported | Closes the loop. Step wrapped with `rem_euclid`, matching Python `%`. |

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

## WP-12

Paths are what `blood map` printed. "ported" is not a frozen interface. A stored rate is still `manim.anim.Rate.Custom`'s `fn(f64) -> f64`; these functions are ordinary fns tests call directly. `manim.math` lives in `pkg/manim/math/` and names `manim.world.Rgba`. It does not define a second `Rgba`.

| Python or new | Blood path | State | Note |
|---|---|---|---|
| `linear` | `manim.math.linear` | ported | `fn(f64) -> f64`. |
| `smooth` | `manim.math.smooth` | ported | Closed form, not the `motion` package. |
| `rush_into` | `manim.math.rush_into` | ported | |
| `rush_from` | `manim.math.rush_from` | ported | |
| `slow_into` | `manim.math.slow_into` | ported | |
| `double_smooth` | `manim.math.double_smooth` | ported | |
| `there_and_back` | `manim.math.there_and_back` | ported | |
| `there_and_back_with_pause` | `manim.math.there_and_back_with_pause` | ported | Default pause `1/3`. Stored `fn(f64) -> f64`. |
| `there_and_back_with_pause` ratio | `manim.math.there_and_back_with_pause_ratio` | ported | Explicit pause. Not a stored rate. |
| `running_start` | `manim.math.running_start` | ported | Pull `-0.5`. |
| `running_start` pull | `manim.math.running_start_pull` | ported | |
| `overshoot` | `manim.math.overshoot` | ported | Pull `1.5`. |
| `overshoot` pull | `manim.math.overshoot_pull` | ported | |
| `not_quite_there` | `manim.math.not_quite_there` | ported | `0.7 * smooth`. |
| `not_quite_there` other func | `manim.math.not_quite_there_with` | ported | Takes `t`. A stored fn cannot capture. |
| `wiggle` | `manim.math.wiggle` | ported | Two wiggles. |
| `wiggle` count | `manim.math.wiggle_n` | ported | |
| `squish_rate_func` | `manim.math.squish_rate_func` | ported | Takes `t` instead of returning a closure. |
| `lingering` | `manim.math.lingering` | ported | |
| `exponential_decay` | `manim.math.exponential_decay` | ported | Half-life `0.1`. |
| `exponential_decay` half-life | `manim.math.exponential_decay_half_life` | ported | |
| `ORIGIN` | `manim.math.ORIGIN` | ported | `math.DVec3.ZERO`. |
| `UP` | `manim.math.UP` | ported | Alias of `math.DVec3.Y`. |
| `DOWN` | `manim.math.DOWN` | ported | |
| `RIGHT` | `manim.math.RIGHT` | ported | |
| `LEFT` | `manim.math.LEFT` | ported | |
| `OUT` | `manim.math.OUT` | ported | `+Z`. |
| `IN` | `manim.math.IN` | ported | `-Z`. |
| `X_AXIS` | `manim.math.X_AXIS` | ported | Same vector as `RIGHT`. |
| `Y_AXIS` | `manim.math.Y_AXIS` | ported | Same vector as `UP`. |
| `Z_AXIS` | `manim.math.Z_AXIS` | ported | Same vector as `OUT`. |
| `UL` | `manim.math.UL` | ported | |
| `UR` | `manim.math.UR` | ported | |
| `DL` | `manim.math.DL` | ported | |
| `DR` | `manim.math.DR` | ported | |
| `PI` | `manim.math.PI` | ported | `std.f64.PI`. |
| `TAU` | `manim.math.TAU` | ported | |
| `DEG` | `manim.math.DEG` | ported | `TAU / 360`. |
| `DEGREES` | `manim.math.DEGREES` | ported | Same value as `DEG`. |
| `RADIANS` | `manim.math.RADIANS` | ported | `1`. |
| `straight_path` | `manim.math.straight_path` | ported | One `DVec3`. `(1-a)*start + a*end`. |
| `straight_path` array | `manim.math.straight_path_points` | ported | Paired points. |
| `path_along_arc` | `manim.math.path_along_arc` | ported | Angle is an argument, about `OUT`. Not a returned closure. |
| `path_along_arc` axis | `manim.math.path_along_arc_axis` | ported | Zero axis becomes `OUT`. |
| `path_along_arc` angles | `manim.math.path_along_arc_points` | ported | Matching lengths, or linspace of the ends. Tiny angles become `+0.01`. |
| `clockwise_path` | `manim.math.clockwise_path` | ported | Angle `-pi`. |
| `counterclockwise_path` | `manim.math.counterclockwise_path` | ported | Angle `pi`. |
| `STRAIGHT_PATH_THRESHOLD` | `manim.math.STRAIGHT_PATH_THRESHOLD` | ported | `0.01`. |
| new | `manim.math.Rgb` | ported | f64 channels, `byte/255`. Not `manim.world.Rgba`. |
| `Rgb.r` | `manim.math.Rgb.r` | ported | |
| `Rgb.g` | `manim.math.Rgb.g` | ported | |
| `Rgb.b` | `manim.math.Rgb.b` | ported | |
| `color_to_rgb` | `manim.math.hex_to_rgb` | ported | Strings. An `Rgb` is already that space. |
| `color_to_rgba` | `manim.math.to_rgba` | ported | After `hex_to_rgb` or `rgb_from_bytes`. |
| `rgb_to_color` | `manim.math.interpolate_color` | ported | The HSL round trip is inside the blend helpers. Out of range becomes white. No separate export. |
| `hex_to_rgb` | `manim.math.hex_to_rgb` | ported | `#RGB` or `#RRGGBB`. `.None` where Python raises. |
| `rgb_to_hex` | `manim.math.rgb_to_hex` | ported | `colour.rgb2hex` rounding, uppercase, six digits. |
| `color_to_hex` | `manim.math.color_to_hex` | ported | After the HSL round trip. |
| `hex_to_int` | `manim.math.hex_to_int` | ported | Drops the first character. |
| `int_to_hex` | `manim.math.int_to_hex` | ported | At least six uppercase digits. |
| `color_to_int_rgb` | `manim.math.color_to_int_channel` | ported | One channel. Truncates `255 * c`. |
| `color_to_int_rgba` alpha | `manim.math.opacity_to_int` | ported | `int(255 * opacity)`. |
| new | `manim.math.rgb_from_bytes` | ported | `byte / 255` as f64. |
| new | `manim.math.to_rgba` | ported | Narrows to `manim.world.Rgba`. |
| new | `manim.math.from_rgba` | ported | Widens f32. Does not undo rounding. |
| `invert_color` | `manim.math.invert_color` | ported | `color_to_rgb` of the Python result. |
| `interpolate_color` | `manim.math.interpolate_color` | ported | Sqrt blend, then HSL round trip. `by_hsl` defaults false. |
| `interpolate_color_by_hsl` | `manim.math.interpolate_color_by_hsl` | ported | |
| `average_color` | `manim.math.average_color` | ported | Empty is white. Python raises. |
| `color_gradient` | `manim.math.color_gradient` | ported | One reference color is repeated. Python raises. Length 1 is the last color. |
| `get_colormap_from_colors` | `manim.math.colormap_from_colors` | ported | Linear blend, clipped to 0..1. One value. |
| `get_colormap_from_colors` sequence | `manim.math.colormap_from_colors_many` | ported | |
| `get_color_map` | `manim.math.colormap_sample` | ported | Discrete matplotlib lookup, or the 3b1b blend. `.None` if unknown. |
| `get_color_map` rgba | `manim.math.colormap_rgba` | ported | Opaque f32. |
| `get_colormap_list` | `manim.math.colormap_list` | ported | `resize_with_interpolation`. `n` defaults to 9. |
| `COLORMAP_3B1B` | `manim.math.colormap_3b1b` | ported | f64, not the f32 consts. |
| `MANIM_COLORS` | `manim.math.manim_colors` | ported | Config order. f32. |
| `BLUE_E` | `manim.math.BLUE_E` | ported | `#1C758A`. |
| `BLUE_D` | `manim.math.BLUE_D` | ported | `#29ABCA`. |
| `BLUE_C` | `manim.math.BLUE_C` | ported | `#58C4DD`. |
| `BLUE_B` | `manim.math.BLUE_B` | ported | `#9CDCEB`. |
| `BLUE_A` | `manim.math.BLUE_A` | ported | `#C7E9F1`. |
| `BLUE` | `manim.math.BLUE` | ported | `BLUE_C`. |
| `TEAL_E` | `manim.math.TEAL_E` | ported | `#49A88F`. |
| `TEAL_D` | `manim.math.TEAL_D` | ported | `#55C1A7`. |
| `TEAL_C` | `manim.math.TEAL_C` | ported | `#5CD0B3`. |
| `TEAL_B` | `manim.math.TEAL_B` | ported | `#76DDC0`. |
| `TEAL_A` | `manim.math.TEAL_A` | ported | `#ACEAD7`. |
| `TEAL` | `manim.math.TEAL` | ported | `TEAL_C`. |
| `GREEN_E` | `manim.math.GREEN_E` | ported | `#699C52`. |
| `GREEN_D` | `manim.math.GREEN_D` | ported | `#77B05D`. |
| `GREEN_C` | `manim.math.GREEN_C` | ported | `#83C167`. |
| `GREEN_B` | `manim.math.GREEN_B` | ported | `#A6CF8C`. |
| `GREEN_A` | `manim.math.GREEN_A` | ported | `#C9E2AE`. |
| `GREEN` | `manim.math.GREEN` | ported | `GREEN_C`. |
| `YELLOW_E` | `manim.math.YELLOW_E` | ported | `#E8C11C`. |
| `YELLOW_D` | `manim.math.YELLOW_D` | ported | `#F4D345`. |
| `YELLOW_C` | `manim.math.YELLOW_C` | ported | `#FFFF00`. |
| `YELLOW_B` | `manim.math.YELLOW_B` | ported | `#FFEA94`. |
| `YELLOW_A` | `manim.math.YELLOW_A` | ported | `#FFF1B6`. |
| `YELLOW` | `manim.math.YELLOW` | ported | `YELLOW_C`. |
| `GOLD_E` | `manim.math.GOLD_E` | ported | `#C78D46`. |
| `GOLD_D` | `manim.math.GOLD_D` | ported | `#E1A158`. |
| `GOLD_C` | `manim.math.GOLD_C` | ported | `#F0AC5F`. |
| `GOLD_B` | `manim.math.GOLD_B` | ported | `#F9B775`. |
| `GOLD_A` | `manim.math.GOLD_A` | ported | `#F7C797`. |
| `GOLD` | `manim.math.GOLD` | ported | `GOLD_C`. |
| `RED_E` | `manim.math.RED_E` | ported | `#CF5044`. |
| `RED_D` | `manim.math.RED_D` | ported | `#E65A4C`. |
| `RED_C` | `manim.math.RED_C` | ported | `#FC6255`. |
| `RED_B` | `manim.math.RED_B` | ported | `#FF8080`. |
| `RED_A` | `manim.math.RED_A` | ported | `#F7A1A3`. |
| `RED` | `manim.math.RED` | ported | `RED_C`. |
| `MAROON_E` | `manim.math.MAROON_E` | ported | `#94424F`. |
| `MAROON_D` | `manim.math.MAROON_D` | ported | `#A24D61`. |
| `MAROON_C` | `manim.math.MAROON_C` | ported | `#C55F73`. |
| `MAROON_B` | `manim.math.MAROON_B` | ported | `#EC92AB`. |
| `MAROON_A` | `manim.math.MAROON_A` | ported | `#ECABC1`. |
| `MAROON` | `manim.math.MAROON` | ported | `MAROON_C`. |
| `PURPLE_E` | `manim.math.PURPLE_E` | ported | `#644172`. |
| `PURPLE_D` | `manim.math.PURPLE_D` | ported | `#715582`. |
| `PURPLE_C` | `manim.math.PURPLE_C` | ported | `#9A72AC`. |
| `PURPLE_B` | `manim.math.PURPLE_B` | ported | `#B189C6`. |
| `PURPLE_A` | `manim.math.PURPLE_A` | ported | `#CAA3E8`. |
| `PURPLE` | `manim.math.PURPLE` | ported | `PURPLE_C`. |
| `GREY_E` | `manim.math.GREY_E` | ported | `#222222`. |
| `GREY_D` | `manim.math.GREY_D` | ported | `#444444`. |
| `GREY_C` | `manim.math.GREY_C` | ported | `#888888`. |
| `GREY_B` | `manim.math.GREY_B` | ported | `#BBBBBB`. |
| `GREY_A` | `manim.math.GREY_A` | ported | `#DDDDDD`. |
| `GREY` | `manim.math.GREY` | ported | `GREY_C`. Spelled grey. |
| `WHITE` | `manim.math.WHITE` | ported | `#FFFFFF`. |
| `BLACK` | `manim.math.BLACK` | ported | `#000000`. |
| `GREY_BROWN` | `manim.math.GREY_BROWN` | ported | `#736357`. |
| `DARK_BROWN` | `manim.math.DARK_BROWN` | ported | `#8B4513`. |
| `LIGHT_BROWN` | `manim.math.LIGHT_BROWN` | ported | `#CD853F`. |
| `PINK` | `manim.math.PINK` | ported | `#D147BD`. |
| `LIGHT_PINK` | `manim.math.LIGHT_PINK` | ported | `#DC75CD`. |
| `GREEN_SCREEN` | `manim.math.GREEN_SCREEN` | ported | `#00FF00`. |
| `ORANGE` | `manim.math.ORANGE` | ported | `#FF862F`. |
| `PURE_RED` | `manim.math.PURE_RED` | ported | `#FF0000`. |
| `PURE_GREEN` | `manim.math.PURE_GREEN` | ported | `#00FF00`. |
| `PURE_BLUE` | `manim.math.PURE_BLUE` | ported | `#0000FF`. |
| `DEFAULT_MOBJECT_COLOR` | `manim.math.DEFAULT_MOBJECT_COLOR` | ported | Default config white. |
| `DEFAULT_LIGHT_COLOR` | `manim.math.DEFAULT_LIGHT_COLOR` | ported | `GREY_B`. |
| `DEFAULT_VMOBJECT_STROKE_COLOR` | `manim.math.DEFAULT_VMOBJECT_STROKE_COLOR` | ported | `GREY_A`. |
| `DEFAULT_VMOBJECT_FILL_COLOR` | `manim.math.DEFAULT_VMOBJECT_FILL_COLOR` | ported | `GREY_C`. |
| `remove_list_redundancies` | `manim.math.remove_list_redundancies` | ported | Keeps the last copy. `Eq`, not `Hash`. |
| `list_update` | `manim.math.list_update` | ported | |
| `list_difference_update` | `manim.math.list_difference_update` | ported | |
| `adjacent_n_tuples` | `manim.math.adjacent_n_tuples` | ported | Wraps. |
| `adjacent_pairs` | `manim.math.adjacent_pairs` | ported | |
| `batch_by_property` | `manim.math.batch_by_property` | ported | Closure may capture. |
| new | `manim.math.PropertyBatch` | ported | `items`, `prop`. |
| new | `manim.math.PropertyBatch.items` | ported | |
| new | `manim.math.PropertyBatch.prop` | ported | |
| `batch_by_comparison` | `manim.math.batch_by_comparison` | ported | Neighbors only. |
| `resize_array` | `manim.math.resize_array` | ported | Generic tile. Empty stays empty. |
| `resize_array` floats | `manim.math.resize_f64` | ported | Empty becomes zeros. |
| `resize_array` points | `manim.math.resize_points` | ported | Tiles points. Empty becomes zeros. |
| `resize_preserving_order` | `manim.math.resize_preserving_order` | ported | Generic. Empty stays empty. |
| `resize_preserving_order` floats | `manim.math.resize_preserving_order_f64` | ported | Empty becomes zeros. |
| `resize_preserving_order` points | `manim.math.resize_preserving_order_points` | ported | Keeps points. Numpy's empty path drops the trailing dimension. |
| `resize_with_interpolation` | `manim.math.resize_with_interpolation` | ported | Caller supplies the blend. Empty input is empty. Python raises. |
| `resize_with_interpolation` floats | `manim.math.resize_with_interpolation_f64` | ported | |
| `resize_with_interpolation` points | `manim.math.resize_with_interpolation_points` | ported | |
| `make_even` | `manim.math.make_even` | ported | One empty side returns two empty vecs. Python raises. |
| `arrays_match` | `manim.math.arrays_match` | ported | Length and equality. No shape tuple. |
| `array_is_constant` | `manim.math.array_is_constant` | ported | |
| `index_within_group` | `manim.math.index_within_group` | ported | |
| `keep_larger` | `manim.math.keep_larger` | ported | Ignores alpha. |
| `keep_larger` points | `manim.math.keep_larger_point` | ported | Component-wise. |
| `sigmoid` | `manim.math.sigmoid` | ported | Scalar. |
| `choose` | `manim.math.choose` | ported | `u64`. Overflow traps. |
| `gen_choose` | `manim.math.gen_choose` | ported | f64 product, then trunc. |
| `clip` | `manim.math.clip` | ported | Low bound checked first. |
| `fdiv` | `manim.math.fdiv` | ported | Scalar. `0/0` is NaN unless a stand-in is passed. |
| `binary_search` | `manim.math.binary_search` | ported | `.None` where Python returns `None`. Tolerance `1e-4`. |
| `hash_string` | `manim.math.hash_string` | ported | SHA-256 hex prefix. `n_bytes` is hex characters, default 16. |
| `get_num_args` | dropped | dropped | `inspect`. No runtime signature. |
| `get_parameters` | dropped | dropped | `inspect`. |
| `arr_clip` | dropped | dropped | Unused. `clip` is the scalar. |
| `listify` | dropped | dropped | Untyped. Callers know the type. |
| `shuffled` | dropped | dropped | Unseeded `random`. |
| `hash_obj` | dropped | dropped | Python `hash` is not stable. |
| `cartesian_product` | dropped | dropped | Vector-field grid. Not geometry. Tier 5. |
| `random_color` | dropped | dropped | Unseeded. |
| `random_bright_color` | dropped | dropped | Unseeded. |
| `FRAME_*`, buffs | dropped | dropped | Config. WP-15. |
| `NULL_POINTS` | dropped | dropped | One origin row. `ORIGIN` is the vector. |
| `NORMAL`, `ITALIC`, `OBLIQUE`, `BOLD` | dropped | dropped | Text style strings. Not this package. |

## WP-15 config

| `load_yaml` | `manim.config.Config.parse` | added | One TOML document. No filesystem. Fails `config.Error`. |
| `initialize_manim_config` | `manim.config.Config.load` | added | Defaults text, then an optional user TOML file. A missing file is an empty overlay. CLI flags are not applied. |
| new | `manim.config.Config` | added | Flattened keys (`camera.fps`). No process-global `manim_config`. |
| new | `manim.config.Config.get` | added | Raw string, or `None`. Numbers are the `config` package's canonical decimals. |
| new | `manim.config.Config.len` | added | Flattened key count. The default file has 127. |
| `get_directories` | `manim.config.Config.directories` | added | Joins `base` with each subdir. Does not create directories. |
| new | `manim.config.Dirs` | added | Computed paths. Fields below. `cache` and `temporary_storage` are not subdirs. |
| `directories.mirror_module_path` | `manim.config.Dirs.mirror_module_path` | added | Stored. Not applied: the scene file path is not on `Options`. |
| `directories.base` | `manim.config.Dirs.base` | added | Empty joins to the subdir name only. |
| `directories.output` | `manim.config.Dirs.output` | added | Joined path. Creating it is `output_dir`. |
| `directories.raster_images` | `manim.config.Dirs.raster_images` | added | Joined path. |
| `directories.vector_images` | `manim.config.Dirs.vector_images` | added | Joined path. |
| `directories.three_d_models` | `manim.config.Dirs.three_d_models` | added | Joined path. |
| `directories.sounds` | `manim.config.Dirs.sounds` | added | Joined path. |
| `directories.data` | `manim.config.Dirs.data` | added | Joined path. Python has no named getter. |
| `directories.downloads` | `manim.config.Dirs.downloads` | added | Joined path. Empty means the caller supplies one. |
| `directories.latex_cache` | `manim.config.Dirs.latex_cache` | added | Joined path. Python has no named getter. |
| `directories.cache` | `manim.config.Dirs.cache` | added | As written. Empty means the caller supplies one. Not joined with `base`. |
| `directories.temporary_storage` | `manim.config.Dirs.temporary_storage` | added | Empty when the key is absent. Not a default key. |
| `get_output_dir` | `manim.config.Config.output_dir` | added | Joined path, then `make_dir_all`. Not `Path.absolute()`. Also fails `std.sys.IoError`. |
| `get_cache_dir` | `manim.config.Config.cache_dir` | added | `None` when empty. No `appdirs`. |
| `get_temp_dir` | `manim.config.Config.temp_dir` | added | `None` when missing or empty. No `tempfile.gettempdir()`. |
| `get_downloads_dir` | `manim.config.Config.downloads_dir` | added | `None` when the joined path is empty. No `appdirs`. Default is `downloads`. |
| `get_raster_image_dir` | `manim.config.Config.raster_image_dir` | added | Does not create the directory. |
| `get_vector_image_dir` | `manim.config.Config.vector_image_dir` | added | Does not create the directory. |
| `get_three_d_model_dir` | `manim.config.Config.three_d_model_dir` | added | Does not create the directory. |
| `get_sound_dir` | `manim.config.Config.sound_dir` | added | Does not create the directory. |
| new | `manim.config.Config.data_dir` | added | Same join as the other subdirs. No Python getter. |
| new | `manim.config.Config.latex_cache_dir` | added | Same join as the other subdirs. No Python getter. |
| `get_shader_dir` | `manim.config.shader_dir` | added | Joins a caller-supplied root with `shaders`. No install-directory lookup. |
| `CACHE_SIZE` | `manim.config.CACHE_SIZE_LIMIT` | added | 1 GiB note. Python's constant is `1e9`. Not enforced. |
| new | `manim.config.content_hash` | added | Cache filename. BLAKE3 as 64 lowercase hex digits. Python's cache uses `hash_string` (SHA-256, 16 bytes); that helper is not ported here. |
| new | `manim.config.FileCache` | added | Bytes under `content_hash(key)` in a caller-supplied directory. Not diskcache's format. |
| new | `manim.config.FileCache.open` | added | `make_dir_all` on the supplied directory. |
| diskcache `get` | `manim.config.FileCache.get` | added | `None` when the file is absent. Fails `std.sys.IoError` otherwise. |
| diskcache `set` | `manim.config.FileCache.set` | added | Replaces the previous bytes. |
| `clear_cache` | `manim.config.FileCache.clear` | added | Deletes every regular file in the cache directory. Keeps the directory. |
| `cache_on_disk` | dropped | dropped | Decorator not ported. Callers use `FileCache.get` and `FileCache.set`. |
| `manim_config` | dropped | dropped | No mutable global. Callers hold `Config`. |
| `get_manim_dir` | dropped | dropped | Install-path lookup would be a machine path. |
| `update_window_config` | dropped | dropped | Window loop is out of scope. `position` and `size` stay strings if a user file sets them. No `literal_eval`. |
| `update_camera_config` | dropped | dropped | CLI overlay is not applied. `Options` is not changed. |
| `update_file_writer_config` | dropped | dropped | CLI overlay is not applied. |
| `update_scene_config` | dropped | dropped | CLI overlay is not applied. Parsing `-n` is later code. |
| `update_run_config` | dropped | dropped | Scene loop is out of scope. Preview is already `Options.preview`. |
| `update_embed_config` | dropped | dropped | Embed is not ported. |
| `get_resolution_from_args` | dropped | dropped | Parsing `WxH` is later code, not a second CLI parser. |
| `get_file_ext` | dropped | dropped | Scene file writer is WP-24. |
| `get_animations_numbers` | dropped | dropped | Parsing `-n` is later code. |
| `get_output_directory` | dropped | dropped | Mirror-module output needs the scene file path, which is not on `Options`. `output_dir` is the joined directory only. |
| `parse_cli` | `manim.run` | frozen | Already frozen on `manim.scene.Options`. Not reimplemented here. |
