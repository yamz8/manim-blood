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

`Mob` fields are private, so they are not separate public items. The frozen set is `kind`, `records: Vec<f32>`, `uniforms: Vec<f32>`, `children`, `parents`, `updaters`, `z_index: i32`, `depth_test`, `version: u64`, a cached box, a cached family, and `extra`. Do not change `uniforms` to `Vec<u8>` without the supervisor. WP-03 names the byte layout.
