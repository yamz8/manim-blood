/*
Each bezier of a path contributes two triangles: one reaching back to the mobject's base
point, which together with those of the other beziers covers the interior of the path, and
one hugging the curve itself, whose fragments falling outside it are cut away.

Nothing here decides what is inside the path. The winding number around each pixel does,
counted in the stencil buffer from which way each of these triangles happens to face once
projected, see VShaderWrapper.render_fill.
*/
/*
What the mobject being drawn holds for the whole of itself. The members are generated from
its uniform_dtype, so that a shader and the array feeding it cannot drift apart, and every
kind of mobject gets the members its own kind declares, starting with the ones every kind
has, see Mobject.uniform_dtype and shaders.uniform_block_code.
*/
struct MobjectUniforms {
    is_fixed_in_frame: f32,
    shading: vec3f,
    clip_plane0: vec4f,
    clip_plane1: vec4f,
    clip_plane2: vec4f,
    clip_plane3: vec4f,
    anti_alias_width: f32,
    joint_roundness: f32,
    flat_stroke: f32,
    stroke_width_in_scene_units: f32,
    unit_normal: vec3f,
    fill_rgba: vec4f,
    fill_rgba_end: vec4f,
    gradient_start: vec3f,
    gradient_end: vec3f,
    fill_border_width: f32,
}

@group(1) @binding(0) var<uniform> mob: MobjectUniforms;
/*
What holds for every mobject of a frame: where the camera is looking from and along, how
much of the scene the frame covers, and where the light is. One block, written once a frame
by the camera rather than bound for each mobject, see Camera.refresh_uniforms and
shaders.FRAME_UNIFORMS, which this mirrors.
*/
struct FrameUniforms {
    view: mat4x4f,
    frame_rescale_factors: vec3f,
    frame_scale: f32,
    camera_position: vec3f,
    pixel_size: f32,
    light_position: vec3f,
}

@group(0) @binding(0) var<uniform> frame: FrameUniforms;
/*
Shaders are handed no vertex attributes. Each expands every record of its buffer into
several vertices, and reads the fields it wants out of that buffer itself, using the index
of the vertex being drawn to work out which record it belongs to.

The line below is replaced by constants generated from the mobject's data dtype, giving
DATA_STRIDE along with a DATA_OFFSET_<name> for each field, both counted in floats.
*/
const DATA_STRIDE: u32 = 10u;
const DATA_OFFSET_point: u32 = 0u;
const DATA_OFFSET_stroke_rgba: u32 = 3u;
const DATA_OFFSET_stroke_width: u32 = 7u;
const DATA_OFFSET_subpath_range: u32 = 8u;

// This binding, and those in frame_uniforms.wgsl and mobject_uniforms.wgsl, are what
// shaders.RESOURCE_GROUP and its bindings say they are
@group(2) @binding(0) var<storage, read> data: array<f32>;

/*
What is bound is this mobject's own stretch of an arena its kind shares rather than the whole
of it, so a record is counted from the front of what was given, see DataArena.
*/
fn read_float(record: u32, offset: u32) -> f32 {
    return data[DATA_STRIDE * record + offset];
}

fn read_vec2(record: u32, offset: u32) -> vec2f {
    return vec2f(read_float(record, offset), read_float(record, offset + 1u));
}

fn read_vec3(record: u32, offset: u32) -> vec3f {
    return vec3f(read_vec2(record, offset), read_float(record, offset + 2u));
}

fn read_vec4(record: u32, offset: u32) -> vec4f {
    return vec4f(read_vec3(record, offset), read_float(record, offset + 3u));
}
/*
Points fixed in frame skip the view matrix (see project_point), so they are drawn in the
coordinates of a default scale frame, whereas everything else is drawn in scene coordinates.
The functions below give the size, in whichever of those two spaces is being drawn, of the
units a screen relative length might be measured in, so that such lengths can be converted
without any dependence on the camera's zoom level.
*/

fn get_frame_unit_size() -> f32 {
    // Size of one unit of a default scale frame
    return mix(frame.frame_scale, 1.0, mob.is_fixed_in_frame);
}

fn get_pixel_unit_size() -> f32 {
    // Size of one pixel. Note that pixel_size is measured in scene coordinates, so it must
    // be scaled back down for points fixed in frame.
    return frame.pixel_size * get_frame_unit_size() / frame.frame_scale;
}

/*
Where a point of the scene lands on the screen, and how far it sits on the keeping side of
each of the mobject's four clip planes. Both come back together because every vertex shader
wants both, and a struct is how WGSL hands back more than one thing.
*/
struct Projection {
    position: vec4f,
    clip_distances: vec4f,
}

fn clip_distance(point: vec3f, plane: vec4f) -> f32 {
    // A distance is worked out for every plane whether or not it is in use, an unused one
    // being all zeros, which stands for keeping everything
    if (all(plane.xyz == vec3f(0.0))) { return 1.0; }
    return dot(vec4f(point, 1.0), plane);
}

fn project_point(point: vec3f) -> Projection {
    var result = vec4f(point, 1.0);
    // This allows for smooth transitions between objects fixed and unfixed from frame
    result = mix(frame.view * result, result, mob.is_fixed_in_frame);
    // Essentially a projection matrix
    let scaled = result.xyz * frame.frame_rescale_factors;
    /*
    What is left of z decides what hides what, between 0 and w. Everything nearer to the
    camera than the origin has a smaller value of it, and a point at the camera itself would
    divide by zero, which is where the frame's far end comes from.
    */
    var projection: Projection;
    projection.position = vec4f(
        scaled.xy,
        0.5 * (1.0 - 1.1 * scaled.z),
        1.0 - scaled.z,
    );
    projection.clip_distances = vec4f(
        clip_distance(point, mob.clip_plane0),
        clip_distance(point, mob.clip_plane1),
        clip_distance(point, mob.clip_plane2),
        clip_distance(point, mob.clip_plane3),
    );
    return projection;
}
fn fill_color_at(point: vec3f) -> vec4f {
    /*
    A fill runs between two colors, over the stretch from one of a pair of points to the
    other. Where the two colors are the same, which is the usual case, none of this makes
    any difference.
    */
    let axis = mob.gradient_end - mob.gradient_start;
    let t = dot(point - mob.gradient_start, axis) / max(dot(axis, axis), 1e-8);
    return mix(mob.fill_rgba, mob.fill_rgba_end, t);
}
fn float_to_color(value: f32, min_val: f32, max_val: f32, colormap_data: array<vec3f, 9>) -> vec3f {
    let alpha = clamp((value - min_val) / (max_val - min_val), 0.0, 1.0);
    let disc_alpha = min(i32(alpha * 8.0), 7);
    var map = colormap_data;
    return mix(map[disc_alpha], map[disc_alpha + 1], 8.0 * alpha - f32(disc_alpha));
}

fn add_light(color: vec4f, point: vec3f, normal: vec3f) -> vec4f {
    if (all(mob.shading == vec3f(0.0))) { return color; }

    let reflectiveness = mob.shading.x;
    let gloss = mob.shading.y;
    let shadow = mob.shading.z;

    var result = color;
    let to_camera = normalize(frame.camera_position - point);
    let to_light = normalize(frame.light_position - point);

    let light_to_normal = dot(to_light, normal);
    // When unit normal points towards light, brighten
    var bright_factor = max(light_to_normal, 0.0) * reflectiveness;
    // For glossy surface, add extra shine if light beam goes towards camera
    let light_reflection = reflect(-to_light, normal);
    let light_to_cam = dot(light_reflection, to_camera);
    bright_factor += gloss * exp(-3.0 * pow(1.0 - light_to_cam, 2.0));

    result = vec4f(mix(result.rgb, vec3f(1.0), bright_factor), result.a);
    if (light_to_normal < 0.0) {
        // Darken
        result = vec4f(
            mix(result.rgb, vec3f(0.0), max(-light_to_normal, 0.0) * shadow),
            result.a,
        );
    }
    return result;
}

fn finalize_color(color_in: vec4f, point: vec3f, normal: vec3f) -> vec4f {
    var color = color_in;
    ///// INSERT COLOR FUNCTION HERE /////
    // The line above may be replaced by arbitrary code snippets, as per the method
    // Mobject.set_color_by_code
    return add_light(color, point, normal);
}
/*
Cuts away whatever falls outside a mobject's clip planes. The vertex shader works out how
far each point sits on the keeping side of each of the four planes, see project_point.wgsl,
and every fragment shader drops a fragment which any of them puts outside.

Dropping a fragment rather than cutting the geometry is the only way wgpu offers, having no
clip distance on every backend it targets. It comes to the same picture, the boundary being
a hard edge either way since nothing anti-aliases a cut, and a dropped fragment writing
neither color nor depth nor stencil.
*/

fn clip_test(clip_distances: vec4f) {
    if (any(clip_distances < vec4f(0.0))) { discard; }
}

const VERTS_PER_CURVE: u32 = 6u;
// Consecutive beziers share an anchor, so curve n begins at record 2n
const RECORD_STEP: u32 = 2u;

// A quadratic bezier curve with these points coincides with y = x^2
const SIMPLE_QUADRATIC = array<vec2f, 3>(
    vec2f(0.0, 0.0), vec2f(0.5, 0.0), vec2f(1.0, 1.0),
);

struct VertexOutput {
    @builtin(position) position: vec4f,
    @location(0) clip_distances: vec4f,
    @location(1) color: vec4f,
    // Whether this vertex belongs to the triangle covering the interior, which is kept
    // whole, rather than to the one hugging the curve, which gets cut
    @location(2) fill_all: f32,
    // uv space is where the curve coincides with y = x^2
    @location(3) uv_coords: vec2f,
}

@vertex
fn vs_main(@builtin(vertex_index) index: u32) -> VertexOutput {
    var out: VertexOutput;
    let curve = index / VERTS_PER_CURVE;
    let corner = index % VERTS_PER_CURVE;
    let record = RECORD_STEP * curve;

    let controls = array<vec3f, 3>(
        read_vec3(record, DATA_OFFSET_point),
        read_vec3(record + 1u, DATA_OFFSET_point),
        read_vec3(record + 2u, DATA_OFFSET_point),
    );
    /*
    Curves are marked as ended when the handle after the first anchor is set equal to that
    anchor. Nothing to draw for those, or for a clear fill, so collapse all six corners onto
    one point to leave no area to rasterize.
    */
    if (all(controls[0] == controls[1]) || max(mob.fill_rgba.a, mob.fill_rgba_end.a) == 0.0) {
        out.position = vec4f(0.0, 0.0, 0.0, 1.0);
        return out;
    }

    /*
    The fan reaching back to the first point of this curve's own subpath covers the interior.
    Where the subpath closes back on itself the anchor makes no difference, the winding coming
    out the same wherever the fan reaches from; where it is left open, the fan is what closes
    it, and its own start is where the border closes it too, see stroke.wgsl.
    */
    let subpath = read_vec2(record, DATA_OFFSET_subpath_range);
    let base_point = read_vec3(u32(i32(record) - i32(subpath.x)), DATA_OFFSET_point);

    /*
    The first triangle fills in towards the base point, the second hugs the curve. No
    orientation is computed for either, since the sign of their contribution to the winding
    number comes for free from whether they end up front or back facing once projected.
    */
    let corner_index = corner % 3u;
    var point: vec3f;
    var fan = array<vec3f, 3>(base_point, controls[0], controls[2]);
    var curve_points = controls;
    if (corner < 3u) {
        out.fill_all = 1.0;
        point = fan[corner_index];
    } else {
        out.fill_all = 0.0;
        point = curve_points[corner_index];
    }

    var uv = SIMPLE_QUADRATIC;
    out.uv_coords = uv[corner_index];
    out.color = finalize_color(fill_color_at(point), point, mob.unit_normal);
    let projection = project_point(point);
    out.position = projection.position;
    out.clip_distances = projection.clip_distances;
    return out;
}

@fragment
fn fs_main(in: VertexOutput) -> @location(0) vec4f {
    clip_test(in.clip_distances);
    if (in.color.a == 0.0) { discard; }
    /*
    For the triangles hugging a bezier curve, cut away the part of the triangle falling
    outside it. In uv space the curve coincides with y = x^2. Note that this same test runs
    during both the stencil and the cover pass, so the region counted is exactly the region
    colored in.
    */
    if (in.fill_all == 0.0 && in.uv_coords.y < in.uv_coords.x * in.uv_coords.x) { discard; }
    return in.color;
}
