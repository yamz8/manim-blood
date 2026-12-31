# CPU to WGSL contract

The bytes a draw uploads, the groups it binds, and the pipeline state it sets. Taken from
`manimlib/renderer/` and the mobject dtypes, then checked against the SP-1 spike that drew a
circle. A later package should be able to issue a draw from this file alone and match both.

Rules when the sources disagree:

- The dtype is the contract. PLAN.md section 3.3 is a summary. Where they differ, this file
  follows the dtype and says so.
- The Python is the contract. Where the spike differs, this file follows the Python and names
  the spike's difference. Neither tree is "fixed" here.
- Offsets below are the field offsets of the dtypes `uniform_block_dtype` and `np.dtype`
  actually build. They are not a second layout. Padding fields are part of that dtype, so they
  are in the tables. Generated WGSL omits a name that starts with `_` (`uniform_block.py:88-90`).

Every uploaded float is IEEE-754 binary32, little-endian. That is what a numpy `float32` array
views as (`structured_array.py:91-92`) and what WGSL reads. There are no vertex attributes.
Shaders index a read-only storage buffer of `f32` by `vertex_index`
(`shaders/inserts/read_data.wgsl:13-20`).

Markers the preprocessor replaces, from `shader_source.py:51-55`:

- `// DATA_LAYOUT` becomes `data_layout_code`: `DATA_STRIDE` and one `DATA_OFFSET_<name>` per
  field, both in floats (`shader_source.py:65-71`).
- `// MOBJECT_UNIFORMS` becomes the struct members of section 3, padding names omitted.
- `// TEXTURES` becomes the sampler and texture declarations of section 1, or empty when the
  kind names no image.

`///// INSERT COLOR FUNCTION HERE /////` (`mobject.py:1964`, `finalize_color.wgsl:40`) is a
separate replacement, not a layout.

---

## 1. Bind groups

Three groups, numbered in `shader_source.py:23-30` and declared by the inserts. A pipeline
layout is those three, in that order (`gpu.py:269-271`). No vertex buffers
(`pipeline.py:110`).

| Group | Constant | What it is | Dynamic offset |
|---|---|---|---|
| 0 | `FRAME_GROUP` | Frame uniform block, binding 0. One buffer for the whole frame, bound once when the pass opens (`gpu.py:73`, `frame_uniforms.wgsl:16`). | No |
| 1 | `MOBJECT_GROUP` | This mobject's uniform block, binding 0 (`mobject_uniforms.wgsl:11`). | Yes |
| 2 | `RESOURCE_GROUP` | Records, and images if the kind has any. | Yes, on binding 0 only |

Bindings inside group 2 (`shader_source.py:28-30`, `gpu.py:244-266`):

| Binding | Constant | Resource | Visibility |
|---|---|---|---|
| 0 | `DATA_BINDING` | Read-only storage buffer, `array<f32>` (`read_data.wgsl:13`). | Vertex and fragment |
| 1 | `SAMPLER_BINDING` | One filtering sampler, WGSL name `image_sampler`. Present only when the kind names at least one texture. | Fragment |
| 2, 3, ... | `FIRST_TEXTURE_BINDING + i` | One texture per name, in `mobject.textures` insertion order. | Fragment |

Sample type is `float`. The view dimension is the kind string, not a guess
(`shader_source.py:76-79`, `texture.py:40-42`):

| Kind | WGSL type | View dimension | Who |
|---|---|---|---|
| `"2d"` | `texture_2d<f32>` | `2d` | `ImageFile`, the default |
| `"2d-array"` | `texture_2d_array<f32>` | `2d-array` | `LayeredPixels`, so every video |

Names the shaders sample, which are the names that must be bound:

| Kind | `textures` keys, in order | Kind string |
|---|---|---|
| Path, Surface, Dots, Fractal, CameraFrame | none | storage binding only |
| Image | `Texture` | `2d` (`image_mobject.py:40`) |
| Video, Sprite | `Texture` | `2d-array` (`video_mobject.py:204`, `texture.py:90-91`) |
| TexturedSurface | `LightTexture`, `DarkTexture` | both `2d`, even when `num_textures` is 1. The dark file is a copy of the light file in that case (`surface.py:410-419`). The shader samples `DarkTexture` only if `num_textures == 2.0` (`textured_surface.wgsl:48-50`). |
| TexturedGeometry | `LightTexture` only | `2d` (`surface.py:519-521`) |

Sprite does not change the binding. It only asks for the `"nearest"` sampler
(`video_mobject.py:398-403`). Every other mobject defaults to `"linear"` (`mobject.py:86`).
The only two filter names are `"linear"` and `"nearest"` (`texture.py:14-17`). The sampler
descriptor sets `mag_filter` and `min_filter` to that mode and nothing else (`gpu.py:228-230`).

A mobject with no images reads the shared resource group of its record buffer. One with images
gets a group of its own, same storage binding, plus the sampler and views
(`material.py:70-87`, `drawing.py:263-277`).

### Dynamic offset

Both the mobject uniform and the storage buffer are bound with `has_dynamic_offset`
(`gpu.py:137-144`, `gpu.py:248-251`). The offset is the byte offset `SharedBuffer.claim`
returned (`drawing.py:225-230`). It is a multiple of a **device limit**, not of a constant in
the Python:

- uniforms: `device.limits["min-uniform-buffer-offset-alignment"]` (`gpu.py:293`)
- storage: `device.limits["min-storage-buffer-offset-alignment"]` (`gpu.py:302`)

`claim` rounds the stretch up to that alignment, `nbytes + (-nbytes % alignment)`, and the
bind-group entry's size is the widest such stretch so far (the window), not the struct's
`itemsize` (`shared_buffer.py:63-77`, `shared_buffer.py:101-107`). The buffer must extend at
least one window past the last stretch, so the binding does not run off the end.

SP-1 measured both limits as **256** on the Intel device that drew the circle, and bound
offset **0**, which is a multiple of 256 (`blood/docs/spikes/SP-1.md:20`). 256 is that
device's answer. Do not hardcode it. The spike also bound the exact byte counts (uniform 192,
records 680) rather than an alignment-rounded window (`wgpu.blood` `groups`, sizes passed from
`pack.blood`). That is legal for one buffer that is exactly the binding and an offset of 0. A
shared buffer follows `SharedBuffer`, not the spike.

Group 0 has no dynamic offset. Its binding size is the frame block, 112 bytes (section 5).

---

## 2. Record layouts

One record is one row of `data_dtype`. The stride is `dtype.itemsize`. For these all-`float32`
fields that is the sum of the field widths: numpy's default packing inserts nothing between
them. `DATA_STRIDE` is the stride in floats. `DATA_OFFSET_<name>` is the float offset in the
table (`shader_source.py:66-68`).

A draw of a kind that is not a fill or a stroke asks for `verts_per_record * record_count`
vertices (`drawing.py:279-283`), unless a surface is being drawn through an index buffer
(section 4).

### Path

`VMobject.data_dtype` (`vectorized_mobject.py:67-75`). Shader files are not `shader_file`
(that stays `""`). `VDrawing` always draws, from `fill.wgsl` and `stroke.wgsl`
(`drawing.py:391-405`).

| Field | f32 | Float offset | Byte offset |
|---|---|---|---|
| `point` | 3 | 0 | 0 |
| `stroke_rgba` | 4 | 3 | 12 |
| `stroke_width` | 1 | 7 | 28 |
| `subpath_range` | 2 | 8 | 32 |

Stride **10 floats, 40 bytes**. This matches the plan table.

```
const DATA_STRIDE: u32 = 10u;
const DATA_OFFSET_point: u32 = 0u;
const DATA_OFFSET_stroke_rgba: u32 = 3u;
const DATA_OFFSET_stroke_width: u32 = 7u;
const DATA_OFFSET_subpath_range: u32 = 8u;
```

Vertices are per curve, not per record. A curve is three records and shares its last anchor
with the next curve, so curve `i` starts at record `2i` (`fill.wgsl:18-20`, `stroke.wgsl:46`).
`n` records make `n // 2` curves (`drawing.py:486-488`).

| Pass | Vertices | Formula |
|---|---|---|
| Fill (winding and cover) | 6 per curve | `fill_verts_per_curve = 6` (`drawing.py:395`) |
| Stroke | 186 per curve | `stroke_verts_per_curve = 6 * (32 - 1)` (`drawing.py:398`), `MAX_STEPS = 32` (`stroke.wgsl:26`) |
| Fill border | 186 per curve, plus one extra curve | `stroke_vertices(extra_curves=1)` (`drawing.py:528-529`) |

The plan's "6 (fill), 186 (stroke) per curve" matches. The border's extra curve is not in the
plan table; it is part of the draw. Section 4 says why the extra read is safe.

**Point order.** Quadratic Béziers with shared anchors, always an odd count
(`vectorized_mobject.py:1325-1327` asserts `len % 2 == 1` unless empty):

```
[a0, h0, a1, h1, a2, ..., an]
```

Anchors sit on even indices, handles on odd indices. Curve `i` is
`(points[2i], points[2i+1], points[2i+2])`. `set_anchors_and_handles` requires one more anchor
than handles (`vectorized_mobject.py:630-633`).

**Null-curve separator.** A subpath ends at an anchor whose following handle sits exactly on
it, and whose following anchor is not within `1e-4` on every component
(`vectorized_mobject.py:939-949`). `start_new_path` inserts that separator by appending
`[last_point, new_start]` (`vectorized_mobject.py:637-641`), which is the curve
`(last, last, new_start)`. The shader drops a curve whose first control equals its handle,
exactly (`fill.wgsl:55`, `stroke.wgsl:244`). Write the separator as an exact copy. The `1e-4`
is only the CPU's test that the next anchor is a new subpath, not a run of null curves.

**`subpath_range`.** Two floats, `(back, forward)`: how many records back to the subpath's
first point, and how many forward to its last anchor. Not an absolute index, so a record means
the same thing wherever it is copied (`vectorized_mobject.py:951-974`).

For a point `i` whose subpath starts at `S` and whose last anchor is `E`:

```
subpath_range[i] = (i - S, E - i)
```

`E` comes from `get_subpath_end_indices_from_points`: each null curve contributes the index of
its first anchor (`2 * n`), and the last point index is always appended. The next subpath
starts at `E + 2`, skipping the null handle at `E + 1`. The write also covers that null
handle, so its forward distance is `-1`. Shaders do not draw that handle. Do not "correct" it.

Worked example. Points `[a0, h0, a1, h_null=a1, b0, hb, b1]`, ends `[2, 6]`, starts `[0, 4]`:

| Index | Point | `subpath_range` |
|---|---|---|
| 0 | a0 | (0, 2) |
| 1 | h0 | (1, 1) |
| 2 | a1 | (2, 0) |
| 3 | h_null | (3, -1) |
| 4 | b0 | (0, 2) |
| 5 | hb | (1, 1) |
| 6 | b1 | (2, 0) |

The stroke shader recovers the ends as `first = record - back`, `last = record + forward`
(`stroke.wgsl:93-96`). The fill shader reads the subpath base as
`record - back` (`fill.wgsl:66-67`).

**Merged runs.** `VDrawing.records_between = 1` (`drawing.py:390`). Between two paths drawn as
one, the first path's last record is repeated once (`drawing.py:140-146`, `shared_buffer.py:131-135`).
An odd count plus one repeat puts the next path on an even index, and the spanning curve
`(last, last, next_first)` is a null curve. The shaders are not told about the merge.

`stroke_rgba` and `stroke_width` are per point. Default stroke opacity is 1, default width is
`default_stroke_width` 4.0 (`default_config.yml:89`, `vectorized_mobject.py:100-101`). The
shader multiplies width by `0.01` before using it as a scene length (`stroke.wgsl:32-34`).
Fill color is not in the record. It is the uniform in section 3.

### Surface

`Surface.data_dtype` (`surface.py:49-52`). Shader `surface.wgsl`. `verts_per_record = 6`
(`surface.py:48`).

| Field | f32 | Float offset | Byte offset |
|---|---|---|---|
| `point` | 3 | 0 | 0 |
| `rgba` | 4 | 3 | 12 |

Stride **7 floats, 28 bytes**. Matches the plan table. No normals in the record. The shader
builds them from grid neighbors (`surface_mesh.wgsl`).

Points are a grid of `resolution.x` rows by `resolution.y` columns, row-major,
`index = row * resolution.y + column` (`surface_mesh.wgsl:30-33`). Default resolution is
`(101, 101)` (`surface.py:70`). Six vertices are drawn per grid point; vertices past the last
square collapse (`surface_mesh.wgsl:92-97`).

`TexturedGeometry` is not in the plan table. It uses the TexturedSurface record, not this one.
See below.

### TexturedSurface

`TexturedSurface.data_dtype` (`surface.py:389-393`). Shader `textured_surface.wgsl`.
`verts_per_record = 6`, inherited.

| Field | f32 | Float offset | Byte offset |
|---|---|---|---|
| `point` | 3 | 0 | 0 |
| `im_coords` | 2 | 3 | 12 |
| `opacity` | 1 | 5 | 20 |

Stride **6 floats, 24 bytes**. Matches the plan table. `im_coords` is `(u, v)` with `v`
running from 1 down to 0 (`surface.py:439-443`).

**TexturedGeometry** (`surface.py:504-518`), omitted from the plan table, same dtype and the
same shader, with two differences a draw must honor:

- `verts_per_record = 1`. Records are the corners of each triangle in order, three per face.
- `resolution` is `(0, 0)`. The shader treats `resolution.x == 0` as a triangle list and reads
  one record per vertex (`surface_mesh.wgsl:77-88`). A nonzero resolution is the grid path.

### Dots

`DotCloud.data_dtype` (`dot_cloud.py:31-35`). It is written as a list, not an `np.dtype`.
`StructuredArray` passes that list to `np.zeros`, which builds the same dtype. Shader
`true_dot.wgsl`. `verts_per_record = 6`.

| Field | f32 | Float offset | Byte offset |
|---|---|---|---|
| `point` | 3 | 0 | 0 |
| `radius` | 1 | 3 | 12 |
| `rgba` | 4 | 4 | 16 |

Stride **8 floats, 32 bytes**. Matches the plan table. One record is one dot. The vertex
shader expands it to a camera-facing quad (`true_dot.wgsl:31-43`). Default radius is 0.05
(`dot_cloud.py:21`). GlowDots uses the same record; only the uniform `glow_factor` changes.

### Image and Video

`ImageMobject.data_dtype` (`image_mobject.py:24-28`). Video does not override it
(`video_mobject.py:258-268`). Shaders `image.wgsl` and `video.wgsl`. `verts_per_record = 6`.

| Field | f32 | Float offset | Byte offset |
|---|---|---|---|
| `point` | 3 | 0 | 0 |
| `im_coords` | 2 | 3 | 12 |
| `opacity` | 1 | 5 | 20 |

Stride **6 floats, 24 bytes**. Matches the plan table, including the "4 records".

Always four records, in this order (`image_mobject.py:52-56`, and the same corners in
`fractals.py:85-87`):

| Record | Corner | `im_coords` |
|---|---|---|
| 0 | upper left | (0, 0) |
| 1 | lower left | (0, 1) |
| 2 | upper right | (1, 0) |
| 3 | lower right | (1, 1) |

The draw is `6 * 4 = 24` vertices, not 6. The shader uses the first 6 and collapses the rest
(`quad_corners.wgsl:6-11`, `image_quad.wgsl:16-18`):

```
vertex 0..5 -> records 0, 1, 2, 2, 1, 3
```

That is triangles `(UL, DL, UR)` and `(UR, DL, DR)`. Image `v` increases downward.

Video reads the same records. Which frame is showing is the uniform `frame` (section 3), not a
record field. The texture is a `2d-array`; a clip that is not preloaded still has one layer
(`video.wgsl:20-30`).

### Fractal

`PlaneFractal.data_dtype` (`fractals.py:73-75`). `verts_per_record = 6`. Four records, the
same corner order as an image, point only.

| Field | f32 | Float offset | Byte offset |
|---|---|---|---|
| `point` | 3 | 0 | 0 |

Stride **3 floats, 12 bytes**. The plan's "point 3 (4 records)" matches. Same 24-vertex draw
as an image, same six live corners (`mandelbrot_fractal.wgsl:36-40`).

| Class | Shader | Record |
|---|---|---|
| `MandelbrotFractal`, `JuliaFractal` | `mandelbrot_fractal.wgsl` | this one |
| `NewtonFractal`, `MetaNewtonFractal` | `newton_fractal.wgsl` | this one |

Julia is not a third layout. It is the Mandelbrot shader with the `mandelbrot` uniform set to
0 (`fractals.py:164-179`). MetaNewton is the Newton shader with `is_parameter_space` set
(`fractals.py:284-305`). The plan's "mandelbrot, newton" names the two shaders, not four
dtypes.

Where a pixel sits on the plane is `scale_factor` and `offset`, not the corner positions after
a move (`fractals.py:69-71`, `mandelbrot_fractal.wgsl:46`).

### CameraFrame

Not drawn. `shader_file` stays `""`, and `drawing_class` stays `Drawing`, whose `draws` is
false without a shader (`mobject.py:75-78`, `drawing.py:42-44`). The view matrix those five
points imply is uploaded in the frame block (section 5), not as this mobject's uniforms.

The plan table says "5 points". The dtype does not agree. `CameraFrame` does not override
`data_dtype`, so each of the five records is `Mobject`'s (`mobject.py:81-84`):

| Field | f32 | Float offset | Byte offset |
|---|---|---|---|
| `point` | 3 | 0 | 0 |
| `rgba` | 4 | 3 | 12 |

Stride **7 floats, 28 bytes**. Five records, 140 bytes. `set_points` writes the point field
only (`camera_frame.py:56`):

| Record | Role | How it is read |
|---|---|---|
| 0 | center | `get_center` (`camera_frame.py:237-239`) |
| 1 | left | `get_width = points[2, 0] - points[1, 0]` |
| 2 | right | |
| 3 | down | `get_height = points[4, 1] - points[3, 1]` |
| 4 | up | |

`rgba` is never read by a shader. It is still in the dtype, so a record is 28 bytes, not 12.
Undrawn `Group`, `Point`, and `ValueTracker` mobjects use this same dtype. They are not in the
plan table and they are not drawn.

---

## 3. Uniform blocks

One block per mobject, one value for the whole of it. `uniform_block_dtype`
(`uniform_block.py:37-77`) places members the way std140 does for the types it allows, and
names the gaps so numpy copies them instead of leaving them uninitialized.

Padding rules, from that function:

A member of `size` floats is aligned to `size` if `size` is 1 or 2, and to 4 floats otherwise
(`uniform_block.py:68`: `skipped = -size_so_far % (size if size <= 2 else 4)`). So `f32`
aligns to 4 bytes, `vec2f` to 8, and `vec3f`, `vec4f`, and `mat4x4f` to 16. The skipped floats
are a field `_padN`. An array is `(name, 4, count)` only: every element is 4 floats, stride
16 bytes, and a narrower element is rejected (`uniform_block.py:33-34`, `:61-65`). The block
is then rounded up to a multiple of 4 floats (`uniform_block.py:73-74`). WGSL is given the
members without the `_pad` names (`uniform_block.py:80-98`) and arrives at the same offsets,
because every block below contains a `vec3` or a `vec4`, so the struct alignment is 16 bytes.
Upload `itemsize` bytes, padding included. A hole left out shifts every later field.

WGSL types (`uniform_block.py:31`): 1 `f32`, 2 `vec2f`, 3 `vec3f`, 4 `vec4f`, 16 `mat4x4f`.
An array of `count` elements of size 4 is `array<vec4f, count>`.

Anything `init_uniforms` does not mention starts at zero (`mobject.py:159-162`). Bool-like
fields are `0.0` or `1.0`, and the shaders test `!= 0.0` or use the value as a mix weight.
`is_fixed_in_frame` is that weight (`project_point.wgsl:23`). `fix_in_frame` writes `1.0`
(`mobject.py:1894-1895`).

`shading` is `(reflectiveness, gloss, shadow)` (`finalize_color.wgsl:11-13`). A clip plane is
`(nx, ny, nz, threshold)`. All zeros means unused: the distance comes back as 1 and nothing is
cut (`project_point.wgsl:13-17`). `set_clip_plane` writes `(vect, threshold)` into
`clip_plane0` (`mobject.py:1915-1917`).

### Common block

Every kind starts with `COMMON_UNIFORMS` (`uniform_block.py:21-28`). Bytes 0 through 95 are
this block in every table below.

| Field | WGSL | Byte | Floats |
|---|---|---|---|
| `is_fixed_in_frame` | `f32` | 0 | 1 |
| `_pad` | | 4 | 3 |
| `shading` | `vec3f` | 16 | 3 |
| `_pad` | | 28 | 1 |
| `clip_plane0` | `vec4f` | 32 | 4 |
| `clip_plane1` | `vec4f` | 48 | 4 |
| `clip_plane2` | `vec4f` | 64 | 4 |
| `clip_plane3` | `vec4f` | 80 | 4 |

Size **96 bytes**. Default `shading` is `(0, 0, 0)` except `Surface`, which passes
`(0.3, 0.2, 0.4)` (`surface.py:63`). Default `depth_test` is false (`mobject.py:107`); that
flag is not a uniform. It selects the depth compare in section 4.

### Path (`VMobject.uniform_dtype`, `vectorized_mobject.py:76-88`)

Total **192 bytes**. Bytes 0-95 are the common block.

| Field | WGSL | Byte | Floats |
|---|---|---|---|
| `anti_alias_width` | `f32` | 96 | 1 |
| `joint_roundness` | `f32` | 100 | 1 |
| `flat_stroke` | `f32` | 104 | 1 |
| `stroke_width_in_scene_units` | `f32` | 108 | 1 |
| `unit_normal` | `vec3f` | 112 | 3 |
| `_pad` | | 124 | 1 |
| `fill_rgba` | `vec4f` | 128 | 4 |
| `fill_rgba_end` | `vec4f` | 144 | 4 |
| `gradient_start` | `vec3f` | 160 | 3 |
| `_pad` | | 172 | 1 |
| `gradient_end` | `vec3f` | 176 | 3 |
| `fill_border_width` | `f32` | 188 | 1 |

Defaults from `vectorized_mobject.py:115-116` and `init_uniforms` (`vectorized_mobject.py:221-241`):

| Field | Default | Note |
|---|---|---|
| `anti_alias_width` | 1.5 | Pixels. The stroke shader multiplies by the pixel size (`stroke.wgsl:301`). |
| `joint_roundness` | 0.0 | 0 leaves corners as sharp as they can be without jutting; 1 rounds them (`vectorized_mobject.py:105-107`, read at `stroke.wgsl:152`). |
| `flat_stroke` | 0.0 | Nonzero, or `is_fixed_in_frame` nonzero, lays the stroke on `unit_normal` instead of toward the camera (`stroke.wgsl:285-288`). |
| `stroke_width_in_scene_units` | 0.0 | 0 measures width against the frame; 1 measures it in scene units (`stroke.wgsl:281-283`). |
| `unit_normal` | `(0, 0, 1)` | `OUT` (`constants.py:43`). Written at init. Refreshed only when something calls `get_unit_normal` after a point edit (`vectorized_mobject.py:1121-1138`), not on every draw. |
| `fill_rgba`, `fill_rgba_end` | `(0, 0, 0, 0)` until `set_fill` | Default `fill_opacity` is 0 (`vectorized_mobject.py:98`). |
| `gradient_start`, `gradient_end` | `(0, 0, 0)` until a gradient is set | `fill_color.wgsl:7-9` reads them. Equal colors make the mix a no-op. |
| `fill_border_width` | 0.0 | The border shader uses this instead of `stroke_width` (`stroke.wgsl:277-279`). Zero still anti-aliases, because the half-width adds `anti_alias_width` (`stroke.wgsl:301-302`). Text sets it to 0.5 elsewhere; that is not the `VMobject` default. |

The fill passes run only when `fill_rgba[3]` or `fill_rgba_end[3]` is nonzero
(`drawing.py:460-462`). A default `VMobject` skips them.

`has_fill` is not a uniform. It is that alpha test, cached on the drawing.

### Surface (`surface.py:53-56`)

Total **112 bytes**. Bytes 0-95 are the common block.

| Field | WGSL | Byte | Floats |
|---|---|---|---|
| `resolution` | `vec2f` | 96 | 2 |
| `_pad` | | 104 | 2 |

`(nu, nv)` as floats. The shader truncates to `vec2i` (`surface_mesh.wgsl:31`). Default
`(101, 101)`.

### TexturedSurface (`surface.py:394-398`)

Total **112 bytes**. Bytes 0-95 are the common block. Same record family as the plan's
TexturedSurface, plus `TexturedGeometry`, which uses this block with `resolution = (0, 0)`
and `num_textures = 1`.

| Field | WGSL | Byte | Floats |
|---|---|---|---|
| `resolution` | `vec2f` | 96 | 2 |
| `num_textures` | `f32` | 104 | 1 |
| `_pad` | | 108 | 1 |

`num_textures` is `1.0` or `2.0` (`surface.py:412-414`). The shader compares it to `2.0`, not
to a bool (`textured_surface.wgsl:49`). Both textures are bound either way (section 1).

### Dots (`dot_cloud.py:36-40`)

Total **112 bytes**. Bytes 0-95 are the common block.

| Field | WGSL | Byte | Floats |
|---|---|---|---|
| `anti_alias_width` | `f32` | 96 | 1 |
| `glow_factor` | `f32` | 100 | 1 |
| `_pad` | | 104 | 2 |

Default `anti_alias_width` is 2.0, `glow_factor` is 0 (`dot_cloud.py:47-49`). GlowDots sets
`glow_factor` to 2. The shader applies `pow(1 - r, glow_factor)` only when it is greater than
0 (`true_dot.wgsl:67-68`).

### Image

`ImageMobject` does not override `uniform_dtype`. The block is the common block alone,
**96 bytes**. Opacity is per record, not a uniform.

### Video (`video_mobject.py:268`)

Total **112 bytes**. Bytes 0-95 are the common block.

| Field | WGSL | Byte | Floats |
|---|---|---|---|
| `frame` | `f32` | 96 | 1 |
| `_pad` | | 100 | 3 |

The shader rounds it and wraps into the layer count (`video.wgsl:24-29`). A non-preloaded clip
has one layer, so the value does not select a layer; the CPU has already uploaded that frame.
Sprite uses this same block.

### Mandelbrot and Julia (`fractals.py:122-131`)

Total **304 bytes**. Bytes 0-95 are the common block. Julia uses this block with `mandelbrot`
set to 0.

| Field | WGSL | Byte | Floats |
|---|---|---|---|
| `scale_factor` | `f32` | 96 | 1 |
| `_pad` | | 100 | 3 |
| `offset` | `vec3f` | 112 | 3 |
| `_pad` | | 124 | 1 |
| `parameter` | `vec2f` | 128 | 2 |
| `opacity` | `f32` | 136 | 1 |
| `n_steps` | `f32` | 140 | 1 |
| `mandelbrot` | `f32` | 144 | 1 |
| `_pad` | | 148 | 3 |
| `colors` | `array<vec4f, 9>` | 160 | 36 |

`colors` stride is 16 bytes. Element `i` is at byte `160 + 16i`. The shader reads `.rgb` and
ignores the fourth float (`mandelbrot_fractal.wgsl:54-59`). `parameter` is `(real, imag)`
(`fractals.py:156`). Constructor defaults (`fractals.py:133-148`): `n_steps` 300 for
Mandelbrot and 100 for Julia, `opacity` 1, `parameter` 0, `mandelbrot` 1 or 0. `colors` is
nine rows from `MANDELBROT_COLORS` (`fractals.py:21-25`), last color repeated if fewer are
passed (`fractals.py:56-61`).

### Newton and MetaNewton (`fractals.py:195-209`)

Total **416 bytes**. Bytes 0-95 are the common block. `n_roots` sits in the padding slot after
`offset`. Putting it at byte 128 would shift every field after it.

| Field | WGSL | Byte | Floats |
|---|---|---|---|
| `scale_factor` | `f32` | 96 | 1 |
| `_pad` | | 100 | 3 |
| `offset` | `vec3f` | 112 | 3 |
| `n_roots` | `f32` | 124 | 1 |
| `n_steps` | `f32` | 128 | 1 |
| `julia_highlight` | `f32` | 132 | 1 |
| `saturation_factor` | `f32` | 136 | 1 |
| `black_for_cycles` | `f32` | 140 | 1 |
| `is_parameter_space` | `f32` | 144 | 1 |
| `_pad` | | 148 | 3 |
| `coefs` | `array<vec4f, 6>` | 160 | 24 |
| `roots` | `array<vec4f, 5>` | 256 | 20 |
| `colors` | `array<vec4f, 5>` | 336 | 20 |

Array stride 16. A complex is `(real, imag, 0, 0)` (`fractals.py:44-53`). A color is
`(r, g, b, a)`. The shader reads coefs and roots as `.xy` (`newton_fractal.wgsl:34-49`) and
keeps the arrays at `N_COEFS = 6`, `N_ROOTS = 5`. Unused rows stay zero. `n_roots` says how
many roots are live. Constructor defaults (`fractals.py:214-222`): `n_steps` 30, the flag
floats 0, `opacity` 1. MetaNewton sets `is_parameter_space` to 1 and `n_roots` to 3
(`fractals.py:299-311`).

### CameraFrame (`camera_frame.py:29-33`)

Total **128 bytes**. Bytes 0-95 are the common block. No shader reads this block. The camera
reads `orientation` and `fovy` on the CPU and uploads the view matrix in section 5.

| Field | WGSL, if it were declared | Byte | Floats |
|---|---|---|---|
| `orientation` | `vec4f` | 96 | 4 |
| `fovy` | `f32` | 112 | 1 |
| `_pad` | | 116 | 3 |

`orientation` is `Rotation.as_quat()` (`camera_frame.py:48`), scalar last: `(x, y, z, w)`.
Identity is `(0, 0, 0, 1)`, which `get_euler_angles` special-cases (`camera_frame.py:80`).
Default `fovy` is `45 * DEG` (`camera_frame.py:40`, `constants.py:64`).

---

## 4. Pipeline states

One render pass per frame. Color target `rgba8unorm` (`COLOR_FORMAT`, `pipeline.py:17`).
Depth-stencil target `depth24plus-stencil8` (`DEPTH_STENCIL_FORMAT`, `pipeline.py:16`). The
pass clears color to the background, depth to `1.0`, and stencil to `0`
(`camera.py:243-259`). Default background is `#333333` (`default_config.yml:61`).

Sample count is `max(1, camera.samples)` (`camera.py:200`). `Camera` defaults to 0, so the
pipeline gets 1. `ThreeDCamera` passes 4 (`camera.py:356-358`). The depth texture is created
with that same count (`camera.py:219-224`).

Primitive topology is `triangle_list` and nothing else (`pipeline.py:120`). The Python
descriptor does not set cull mode or front face. The spike sets front face CCW and cull none.
Do not cull. The winding count needs both faces: front increments, back decrements.

Blend, quoted (`pipeline.py:24-35`). Applied on every pipeline, including the winding pass,
whose write mask is 0 so the blend does not show:

```python
BLEND = {
    "color": {
        "src_factor": wgpu.BlendFactor.src_alpha,
        "dst_factor": wgpu.BlendFactor.one_minus_src_alpha,
        "operation": wgpu.BlendOperation.add,
    },
    "alpha": {
        "src_factor": wgpu.BlendFactor.one,
        "dst_factor": wgpu.BlendFactor.one_minus_src_alpha,
        "operation": wgpu.BlendOperation.add,
    },
}
```

Color write mask is `0xF` if `color_write` else `0` (`pipeline.py:91-93`).

Depth and stencil descriptor (`pipeline.py:81-89`). `depth_compare` is `"less"` if
`depth_test` else `"always"`. Stencil read and write masks are `0xFF`. The tuple is
`(fail, depth_fail, pass)`, mapped to `fail_op`, `depth_fail_op`, `pass_op`, once for front
and once for back. Do not reorder it.

```python
KEEP = ("keep", "keep", "keep")
```

`PipelineState` defaults (`pipeline.py:49-56`): `depth_test` is `None` (settle it from the
mobject), `depth_write` true, `color_write` true, `stencil_compare` `"always"`,
`stencil_ops` `(KEEP, KEEP)`. `resolved` writes the mobject's `depth_test` in when the state
left it as `None` (`pipeline.py:59-67`). Default `depth_test` is false, so compare is
`"always"` and a later pass is not hidden by an earlier depth write. `Surface` defaults
`depth_test` to true (`surface.py:64`), so its compare is `"less"`.

Python never sets a stencil reference. The tests below mean zero and nonzero
(`drawing.py:502-504`, `:522-523`). The spike sets the reference to 0 (`wgpu.blood`
`prepare_pass`). The contract is reference 0. A nonzero reference makes `"equal"` mean
something other than "outside the fill".

### The three fill passes, then the stroke

Quoted (`drawing.py:366-379`):

```python
WINDING_COUNT = PipelineState(
    depth_test=False,
    depth_write=False,
    color_write=False,
    stencil_ops=(
        ("keep", "increment-wrap", "increment-wrap"),
        ("keep", "decrement-wrap", "decrement-wrap"),
    ),
)
FILL_BORDER = PipelineState(stencil_compare="equal", stencil_ops=(KEEP, KEEP))
WINDING_COVER = PipelineState(
    stencil_compare="not-equal",
    stencil_ops=2 * (("keep", "zero", "zero"),),
)
```

`stencil_compare` on `WINDING_COUNT` stays the default `"always"`. Front is the first tuple,
back the second.

| Pass | Module | State | What the descriptor is |
|---|---|---|---|
| Winding count | `fill` | `WINDING_COUNT` | Depth test off, so compare `"always"`. Depth write off. Color write off. Stencil compare `"always"`. Front ops `("keep", "increment-wrap", "increment-wrap")`. Back ops `("keep", "decrement-wrap", "decrement-wrap")`. |
| Fill border | `border` | `FILL_BORDER` | Stencil compare `"equal"` (reference 0: outside the shape). Both faces `("keep", "keep", "keep")`. Depth write on. Color write on. Depth compare from the mobject, so `"always"` unless `depth_test`. |
| Cover | `fill` | `WINDING_COVER` | Stencil compare `"not-equal"` (inside). Both faces `("keep", "zero", "zero")`, so a drawn fragment clears the stencil. Depth write on. Color write on. Depth compare from the mobject. |
| Stroke | `stroke` | `DEFAULT` | Stencil compare `"always"`, both faces `KEEP`. Depth write on. Color write on. Depth compare from the mobject. |

Order (`drawing.py:535-541`): fill (the three passes) then stroke, unless `stroke_behind`,
which swaps those two. `stroke_behind` is a Python flag, not a uniform (`vectorized_mobject.py:102`).
If `has_fill` is false the three fill passes are skipped (`drawing.py:511-512`).

Vertex counts for one path with `records` points (`drawing.py:486-533`):

```
curves = records // 2
fill vertices   = 6 * curves
stroke vertices = 6 * (32 - 1) * curves
border vertices = 6 * (32 - 1) * (curves + 1)
```

`IS_FILL_BORDER` is this line of `stroke.wgsl:11`, and no other:

```
const IS_FILL_BORDER: bool = false;
```

The border module is the stroke shader with that one declaration replaced by
`const IS_FILL_BORDER: bool = true;` (`drawing.py:399-400`, `:417-424`). It is not a third
file. With the constant set, width comes from `fill_border_width`, color comes from
`fill_color_at`, and a subpath end (`subpath.y == 0`) is drawn as the closing chord back to
the subpath start (`stroke.wgsl:207-215`, `:277-295`).

The extra border curve is that chord for the last subpath, which has no null curve after it
to sit in (`drawing.py:518-529`). Its record index is the last point (`2 * curves = records - 1`
for an odd count). The shader then reads `record + 1` and `record + 2`, past the array, and
replaces those two controls because `subpath.y` of the last point is 0. Section 7 says why
that read is safe.

### Other kinds

One pass, module `"main"`, state `DEFAULT` resolved with the mobject's `depth_test`, vertex
count `verts_per_record * records` (`drawing.py:279-283`).

A surface that is not opaque, or that has `sort_to_camera`, does not use that count. It draws
indexed, `IndexFormat.uint32`, furthest triangle first (`drawing.py:325-358`, `gpu.py:91-92`).
Index `i` is a vertex index into the expanded draw, not a record index. `get_triangles`
returns the first vertex of each triangle; the draw adds `0, 1, 2` (`drawing.py:336`). For a
grid those first vertices are `6 * square` and `6 * square + 3` (`surface.py:257-265`). For a
mesh that is not a grid (`has_grid` is false, which `(0, 0)` is), the first vertices are
`3k` (`surface.py:252-255`), so the buffer is `3k, 3k+1, 3k+2`. The shader takes the same
mesh when `resolution.x == 0` (`surface_mesh.wgsl:80`). Opaque means minimum alpha at least 1
(`surface.py:223-236`). An opaque surface with `sort_to_camera` false takes the ordinary
non-indexed pass and lets the depth test decide.

---

## 5. Frame uniforms

`FRAME_UNIFORMS` (`gpu.py:37-45`), mirrored by `frame_uniforms.wgsl:7-14`. One block, group 0
binding 0, written once a frame (`camera.py:341-351`).

The comment at `gpu.py:35-36` says the trailing pad is "the last three floats". The dtype does
not say that. `light_position` is three floats at bytes 96-107, and one pad float sits at byte
108. The block is **112 bytes**, which is also `FRAME_BYTES` in the spike. Follow the dtype.

| Field | WGSL | Byte | Floats |
|---|---|---|---|
| `view` | `mat4x4f` | 0 | 16 |
| `frame_rescale_factors` | `vec3f` | 64 | 3 |
| `frame_scale` | `f32` | 76 | 1 |
| `camera_position` | `vec3f` | 80 | 3 |
| `pixel_size` | `f32` | 92 | 1 |
| `light_position` | `vec3f` | 96 | 3 |
| `_pad` | | 108 | 1 |

### `view` is column-major

WGSL `mat4x4f` is column-major. Numpy is row-major. The camera does not upload
`get_view_matrix().flatten()`. It uploads (`camera.py:342`):

```python
view=frame.get_view_matrix().T.flatten()
```

The 16 floats at byte 0 are the columns of the view matrix, column 0 in floats 0-3 (bytes
0-15), column 1 in floats 4-7 (bytes 16-31), column 2 in floats 8-11 (bytes 32-47), column 3
in floats 12-15 (bytes 48-63). Equivalently, they are the C-order flatten of the transpose.

Identity is the same either way. The spike wrote the identity diagonal at bytes 0, 20, 40, 60
and said so (`pack.blood` `frame`). That does not test the transpose. Shipping
`flatten()` without `.T` matches the spike and is wrong for every other camera.

`get_view_matrix` (`camera_frame.py:110-127`), which is what gets transposed:

```
shift = I,  shift[:3, 3] = -center
rotation = I,  rotation[:3, :3] = orientation.as_matrix().T
view = rotation @ shift
if scale > 0:  view[:3, :4] /= scale
```

`scale` is `height / FRAME_SHAPE[1]` (`camera_frame.py:104-105`), and `FRAME_SHAPE[1]` is the
configured frame height, default 8.0 (`default_config.yml:119`), not the pixel height. For a
centered, unrotated, unzoomed frame the matrix is `I`, and the transpose still matters as soon
as any of those stops being true.

### The other fields

From `camera.py:341-351`. These are formulas, not the spike's constants.

| Field | Value |
|---|---|
| `frame_rescale_factors.x` | `2.0 / FRAME_WIDTH` |
| `frame_rescale_factors.y` | `2.0 / FRAME_HEIGHT` |
| `frame_rescale_factors.z` | `frame.get_scale() / frame.get_focal_distance()` |
| `frame_scale` | `frame.get_scale()` |
| `pixel_size` | `frame.get_width() / pixel_width` (`camera.py:278-279`) |
| `camera_position` | `frame.get_implied_camera_location()` |
| `light_position` | the light's location, default `(-10, 10, 10)` (`camera.py:118`) |

`FRAME_WIDTH` and `FRAME_HEIGHT` are the config constants (`constants.py:19-20`), not the live
frame size. Default resolution is `(1920, 1080)` (`default_config.yml:60`), so
`FRAME_WIDTH = 8 * 1920/1080 = 128/9` and the default rescale xy is `(0.140625, 0.25)`.
The comment at `camera.py:113` says the frame will be resized to the pixel aspect.
`resize_frame_shape` (`camera.py:309-324`) is that function, and nothing in this tree calls
it. A draw uses the frame `CameraFrame` was built with, default `FRAME_SHAPE`, unless a scene
changes it. Calling the resizer changes the rectangle, the scale, and the view matrix. It
still does not change the first two rescale factors. They stay the constants.

`get_focal_distance` is `0.5 * height / tan(0.5 * fovy)` (`camera_frame.py:249-250`). Default
fovy is 45 degrees. For height 8 that distance is `9.65685424949238`, and the third rescale
factor at scale 1 is `0.10355339059327377`.

`get_implied_camera_location` is `center + focal_distance * R.T[2]`
(`camera_frame.py:255-258`), where `R` is `orientation.as_matrix()`. Identity orientation and a
center at the origin put the camera at `(0, 0, focal_distance)`.

The shader applies them as (`project_point.wgsl:20-36`):

```
p = mix(view * vec4(point, 1), vec4(point, 1), is_fixed_in_frame)
scaled = p.xyz * frame_rescale_factors
clip = vec4(scaled.xy, 0.5 * (1 - 1.1 * scaled.z), 1 - scaled.z)
```

`frame_scale` and `pixel_size` are not in that projection. Stroke and dot shaders use them to
turn a frame-relative width into the space being drawn (`frame_units.wgsl:9-17`).

---

## 6. Spike cross-check

The spike is `blood/spikes/sp-1-wgpu/`. Packing is `pack.blood`. The draw is `draw.blood`.
Shaders were copied unchanged; `shader.blood` only fills the three markers and flips
`IS_FILL_BORDER`.

What it packed for one circle, and how that sits against the Python:

| Item | Spike | Python |
|---|---|---|
| Points | 17, one closed subpath, 8 curves (`pack.blood`) | Odd count, one subpath. Layout matches. |
| Record stride | 10 floats, 40 bytes, 680 bytes total | `VMobject` dtype, 40 bytes. Matches. |
| `subpath_range` | `(i, 16 - i)` on point `i` | `set_subpath_range` for a single subpath from 0 to 16. Matches. No null-curve separator was packed. The separator in section 2 is from the Python, not from the spike. |
| `stroke_width` | 40 at byte 28 | The field offset matches. The value does not. Python's default is 4.0 (`default_config.yml:89`). The spike widened it so the ring would show at 256 pixels. |
| Uniform block | 192 bytes | `VMobject` block, 192 bytes. Field offsets the spike wrote match section 3. |
| Frame block | 112 bytes | `FRAME_DTYPE`, 112 bytes. Matches. |
| Passes | winding, border, cover, stroke (`draw.blood:168-171`) | `draw_passes` with `stroke_behind` false (`drawing.py:535-541`). Matches. |
| Vertices | fill 48, border 1674, cover 48, stroke 1488 | `6*8`, `186*9`, `6*8`, `186*8`. Matches. |
| Alignments | both 256, offset 0 | Device limits, not constants. Offset 0 is a legal multiple. The spike bound exact sizes 192 and 680; Python binds the rounded window (section 1). |
| Depth format | `depth24plus-stencil8` | `pipeline.py:16`. Matches. |
| Depth compare | `"always"` on all four passes | Matches the default `depth_test` of false. A `Surface` would compare `"less"`. The spike did not draw one. |
| Readback | 256x256 `rgba8unorm`, blue disc `(32, 110, 214)`, amber stroke `(232, 164, 36)`, background `(51, 51, 51)` | Background `#333333` is the config default. The fill and stroke colors are the spike's choice, not a dtype. |

Fields the stroke and fill shaders read, and what the spike left at zero (`pack.blood`
`uniforms`):

| Field | Byte | Spike | Shader reads it | Python default |
|---|---|---|---|---|
| `is_fixed_in_frame` | 0 | 0 | `project_point.wgsl:23` | 0 |
| `shading` | 16 | 0 | `finalize_color.wgsl:9` | `(0, 0, 0)` for a `VMobject` |
| `clip_plane0`..`3` | 32, 48, 64, 80 | 0 | `project_point.wgsl:37-41` | 0, which means unused |
| `joint_roundness` | 100 | 0 | `stroke.wgsl:152` | 0 |
| `flat_stroke` | 104 | 0 | `stroke.wgsl:285` | 0 |
| `stroke_width_in_scene_units` | 108 | 0 | `stroke.wgsl:282` | 0 |
| `gradient_start` | 160 | 0 | `fill_color.wgsl:7` | 0 until a gradient is set |
| `gradient_end` | 176 | 0 | `fill_color.wgsl:7` | 0 until a gradient is set |
| `fill_border_width` | 188 | 0 | `stroke.wgsl:279` | 0.0 on `VMobject` |

Zero is the Python default for each of those on a plain `VMobject` with a solid fill. It is
not "the field is unused". `fill_border_width` in particular is what the border pass draws
with; zero still leaves the anti-alias band, which is why the spike's disc has a clean edge.
A packer that drops the field shifts `fill_rgba`. The spike filled `anti_alias_width` with
1.5 at byte 96 (the Python default), `unit_normal` with `(0, 0, 1)` at byte 112 (the init
value `OUT`, and the normal of this circle), and `fill_rgba` / `fill_rgba_end` with the same
opaque blue at bytes 128 and 144. Equal colors are why the zero gradient points did not show.

Frame values the spike filled (`pack.blood` `frame`):

- View: identity, written on the diagonal. Hides the transpose. Follow section 5.
- `frame_rescale_factors`: `(0.25, 0.25, 0.10355339059327377)`, `frame_scale` 1 at byte 76.
  `0.25` is `2/8`. The Python's x factor is `2/FRAME_WIDTH`, and the default `FRAME_WIDTH` is
  `128/9`, so the default x factor is `0.140625`, not `0.25`. The spike drew a square frame of
  width 8 and height 8. Follow the formulas in section 5, not these two constants.
- The third rescale factor and `camera_position.z = 9.65685424949238` match the default 45
  degree focal distance for height 8. That part is the Python formula, evaluated at the
  spike's square frame.
- `pixel_size` 0.03125 is `8/256`, the formula at the spike's width. Not the 1920-wide default.
- `light_position` `(-10, 10, 10)` matches `camera.py:118`.

The spike did not bind a sampler or a texture. That is correct for this path, and wrong for
Image, Video, and TexturedSurface (section 1). It did not draw a surface, a dot, an image, or
a fractal. Those layouts are from the Python only.

---

## 7. Native facts the draw needs

From the spike finding (`blood/docs/spikes/SP-1.md:36`), only the ones that change a draw.
Install notes are not repeated here.

- `WGPUStatus` success is **1**, not 0 (`STATUS_SUCCESS` in `blood/spikes/sp-1-wgpu/wgpu.blood`).
  The spike's `map_copy` shim returns 0 for its own success. That is a different convention.
  Do not treat a 0 from `WGPUStatus` as success.
- A 2D color attachment needs `depthSlice` of `u32` max, not 0. The spike sets
  `depth_slice: std.u32.MAX` (`wgpu.blood` `begin`). The Python goes through wgpu-py and does
  not spell this field. The native call still has to.
- A texture-to-buffer copy's `bytes_per_row` must be a multiple of 256. The Python already
  pads: `padded_row = row + (-row % 256)` with `row = 4 * width` (`camera.py:53-56`). The
  spike's 256-wide frame has a row of 1024, which is already a multiple, so the picture does
  not show the pad. A width that is not a multiple of 64 needs it. Drop the pad bytes before
  treating the buffer as tightly packed RGBA (`camera.py:100-102`).
- An out-of-bounds read of a storage buffer returns 0. That is why the extra border curve is
  safe. It reads one and two records past the last point (`drawing.py:518-529`,
  `stroke.wgsl:200-215`). That point's `subpath_range.y` is 0, so the border replaces those
  two controls with the closing chord before it uses them, and it takes width and color from
  uniforms, not from the stroke fields of the missing records. The read still has to be
  defined. The spike bound the storage buffer at exactly the record bytes, so the read was
  out of bounds and came back 0 rather than faulting. A shared-buffer window must not make
  `record + 1` the next mobject's first point: `SharedBuffer` zero-fills on growth
  (`shared_buffer.py:91`) and does not clear a stretch's alignment padding on later frames.
  Keep that tail zero, or end the binding on the records and rely on the out-of-bounds read.

---

## 8. Disagreements, in one place

Plan table against the dtypes:

- CameraFrame is not "5 points". It is five records of `point` plus `rgba`, 28 bytes each,
  and it is not drawn. Section 2.
- `camera.py:113` says the frame is resized to the pixel aspect. Nothing in this tree calls
  `resize_frame_shape`. Section 5 follows the call graph, not that comment.
- TexturedGeometry is not in the plan table. Same records as TexturedSurface, one vertex per
  record, `resolution (0, 0)`. Section 2.
- Julia and MetaNewton are not extra record layouts. They reuse the Mandelbrot and Newton
  blocks. Section 2.

Spike against the Python, Python wins:

- View upload is `get_view_matrix().T.flatten()`, not a raw flatten. Identity hid it.
- Default `frame_rescale_factors.x` is `2/FRAME_WIDTH` (`0.140625` at the default aspect),
  not the spike's `0.25`.
- Binding size is the alignment-rounded window. The spike bound 192 and 680 at offset 0.
- Alignment 256 is a device limit the spike measured, not a constant.
- Default stroke width is 4, not the spike's 40. Default fill opacity is 0, so a default
  `VMobject` skips the fill passes the spike ran.
- Fields in section 6 that the spike left at zero are real fields. `fill_border_width` is one
  of them.
- The Python primitive descriptor does not set cull mode. Do not add culling.
- Stencil reference is 0. The Python never sets it; the tests mean zero and nonzero.
