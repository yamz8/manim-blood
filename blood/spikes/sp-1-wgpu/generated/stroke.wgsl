/*
A stroke along a path, drawn as a strip of quads following each bezier, with a fan of
triangles rounding off the joint at each end.

The border around a fill is a stroke like any other, except that it takes its color and
width from the fill's fields rather than the stroke's, and that a width of zero still draws
a band just wide enough to anti-alias the fill's edge. That is settled when the shader is
compiled rather than asked per draw, so the two are two modules from this one source, see
VShaderWrapper.init_program.
*/
const IS_FILL_BORDER: bool = false;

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

// Beyond this much alignment between the tangent and the view direction, the step to the
// side of the curve gets adjusted to avoid glitches
const ALIGNMENT_THRESHOLD: f32 = 0.99;
// Used to determine how many lines to break the curve into
const POLYLINE_FACTOR: f32 = 100.0;
const MAX_STEPS: i32 = 32;
// Stands in for a record index where there is no neighboring curve to read
const NONE: i32 = -1;
// Over this range of turn cosines, a joint eases from a sharp miter to a round end
const ROUND_COS_SHARP: f32 = -0.5;
const ROUND_COS_ROUND: f32 = -0.95;
// Number of units spanned by a stroke_width of 1 in a default scale frame, so for instance
// a stroke_width of 100 comes out one unit thick
const STROKE_WIDTH_CONVERSION: f32 = 0.01;

/*
A bezier is three consecutive records of the buffer, sharing its last with the next curve's
first, so curve n begins at record 2n. It's drawn as one quad for each of the polyline
segments it gets broken into, and that count per curve has to match what VShaderWrapper
draws.

The last few of those segments go instead to a fan of triangles rounding off the joint at
the curve's end. A curve rarely needs anywhere near its full allowance of polyline steps, so
this costs nothing that was being used.
*/
const RECORD_STEP: u32 = 2u;
const VERTS_PER_CURVE: u32 = u32(6 * (MAX_STEPS - 1));
const JOINT_SEGMENTS: i32 = 3;
const POLYLINE_SEGMENTS: i32 = MAX_STEPS - 1 - JOINT_SEGMENTS;
const FAN_TRIANGLES: i32 = 2 * JOINT_SEGMENTS;

// The two triangles of one segment's quad, as (which end of it, which side)
const CORNERS = array<vec2f, 6>(
    vec2f(0.0, -1.0), vec2f(0.0, 1.0), vec2f(1.0, -1.0),
    vec2f(1.0, -1.0), vec2f(0.0, 1.0), vec2f(1.0, 1.0),
);

struct VertexOutput {
    @builtin(position) position: vec4f,
    @location(0) clip_distances: vec4f,
    @location(1) color: vec4f,
    // Distance to the curve, and half the curve's width, both as a ratio of the
    // antialias width
    @location(2) dist_to_aaw: f32,
    @location(3) half_width_to_aaw: f32,
}

fn point_on_quadratic(t: f32, c0: vec3f, c1: vec3f, c2: vec3f) -> vec3f {
    return c0 + c1 * t + c2 * t * t;
}

fn tangent_on_quadratic(t: f32, c1: vec3f, c2: vec3f) -> vec3f {
    return c1 + 2.0 * c2 * t;
}

// The vector as it appears in the plane perpendicular to a given unit normal
fn project(vect: vec3f, normal: vec3f) -> vec3f {
    return vect - dot(vect, normal) * normal;
}

fn rotate_vector(vect: vec3f, normal: vec3f, turn: vec2f) -> vec3f {
    return turn.x * vect + turn.y * cross(normal, vect);
}

/*
The tangent of the curve neighbouring this one at the given end, pointing the same way along
the path. Where the subpath ends, and so has no neighbour to make a joint with, this comes
back as zero.

A border's closing chord is a neighbour like any other curve: it runs straight, so either of its
endpoints stands in for the handle a curve would have had at the other.
*/
fn neighbor_tangent(record: i32, subpath: vec2f, at_start: bool, anchor: vec3f) -> vec3f {
    // How far the subpath reaches either side of the record, see VMobject.set_subpath_range
    let first = record - i32(subpath.x);
    let last = record + i32(subpath.y);
    let closed = all(
        read_vec3(u32(first), DATA_OFFSET_point) == read_vec3(u32(last), DATA_OFFSET_point)
    );
    if (at_start) {
        var previous = NONE;
        if (record > first) {
            previous = record - 1;
        } else if (closed) {
            previous = last - 1;
        } else if (IS_FILL_BORDER) {
            previous = last;
        }
        if (previous == NONE) { return vec3f(0.0); }
        return anchor - read_vec3(u32(previous), DATA_OFFSET_point);
    }
    var next = NONE;
    if (record + 2 < last) {
        next = record + 3;
    } else if (closed || record == last) {
        next = first + 1;
    } else if (IS_FILL_BORDER) {
        next = first;
    }
    if (next == NONE) { return vec3f(0.0); }
    return read_vec3(u32(next), DATA_OFFSET_point) - anchor;
}

/*
The tangent as it appears in the plane the stroke is drawn in, or zero for anything
degenerate, such as the tangent at a repeated point, which leaves no direction to work with
and so no joint to make.
*/
fn flat_tangent(tangent: vec3f, facing_normal: vec3f) -> vec3f {
    let flattened = project(tangent, facing_normal);
    if (all(flattened == vec3f(0.0))) { return vec3f(0.0); }
    return normalize(flattened);
}

/*
How far along its tangent the incoming strip must run to reach where the outgoing strip's
edge meets it, the exact miter. That is the one place the two meet with no gap, but it runs
off arbitrarily far as the turn approaches a full reversal. So a sharpening turn keeps less
and less of that reach, and the roundness setting scales back whatever is left. Either way
the joint fan rounds off what gets given up.
*/
fn joint_shift(tan_in: vec3f, tan_out: vec3f, facing_normal: vec3f) -> f32 {
    let a = flat_tangent(tan_in, facing_normal);
    let b = flat_tangent(tan_out, facing_normal);
    if (all(a == vec3f(0.0)) || all(b == vec3f(0.0))) { return 0.0; }
    let sin_angle = dot(cross(a, b), facing_normal);
    // Both a straight joint and a full reversal want no shift, and both have a vanishing
    // sine, which would otherwise divide out to something unbounded
    if (abs(sin_angle) < 1e-6) { return 0.0; }
    let cos_angle = dot(a, b);
    let keep = smoothstep(ROUND_COS_ROUND, ROUND_COS_SHARP, cos_angle)
        * (1.0 - mob.joint_roundness);
    return keep * (cos_angle - 1.0) / sin_angle;
}

/*
Step perpendicular to the curve, out to the edge of the stroke, then along the curve by
however far the joint at this end reaches.
*/
fn step_to_corner(tangent: vec3f, facing_normal: vec3f, shift: f32, draw_flat: bool) -> vec3f {
    var unflattened = tangent;
    if (!draw_flat) {
        unflattened = project(tangent, facing_normal);
    }
    let unit_tan = normalize(unflattened);
    var step = normalize(cross(facing_normal, unit_tan));

    /*
    For non-flat stroke, there can be glitches when the tangent direction lines up very
    closely with the direction to the camera, treated here as the unit normal. To avoid
    those, this smoothly transitions to a step direction perpendicular to the true curve
    normal.
    */
    let alignment = abs(dot(normalize(tangent), facing_normal));
    if (alignment > ALIGNMENT_THRESHOLD) {
        let perp = normalize(cross(mob.unit_normal, tangent));
        step = mix(
            step, project(step, perp), smoothstep(ALIGNMENT_THRESHOLD, 1.0, alignment),
        );
    }
    return step + shift * unit_tan;
}

@vertex
fn vs_main(@builtin(vertex_index) vertex_index: u32) -> VertexOutput {
    var out: VertexOutput;
    let blank = vec4f(0.0, 0.0, 0.0, 1.0);

    let curve = vertex_index / VERTS_PER_CURVE;
    let within = vertex_index % VERTS_PER_CURVE;
    let segment = i32(within / 6u);
    let tri_vert = i32(within % 6u);
    var corners = CORNERS;
    let corner = corners[tri_vert];
    let record = RECORD_STEP * curve;

    // Segments past the polyline's allowance go to the fan rounding off the joint
    let joint_fan = segment >= POLYLINE_SEGMENTS;

    let subpath = read_vec2(record, DATA_OFFSET_subpath_range);
    var controls = array<vec3f, 3>(
        read_vec3(record, DATA_OFFSET_point),
        read_vec3(record + 1u, DATA_OFFSET_point),
        read_vec3(record + 2u, DATA_OFFSET_point),
    );
    /*
    A fill counts its winding as though every subpath ran back to its own first point, see
    fill.wgsl, so the border traces that chord too, in the slot the curve marking the subpath's
    end sits in. A subpath which already comes round leaves the chord no length, so it draws
    nothing.
    */
    if (IS_FILL_BORDER && subpath.y == 0.0) {
        controls[2] = read_vec3(u32(i32(record) - i32(subpath.x)), DATA_OFFSET_point);
        controls[1] = 0.5 * (controls[0] + controls[2]);
    }
    let widths = array<f32, 3>(
        read_float(record, DATA_OFFSET_stroke_width),
        read_float(record + 1u, DATA_OFFSET_stroke_width),
        read_float(record + 2u, DATA_OFFSET_stroke_width),
    );
    let colors = array<vec4f, 3>(
        read_vec4(record, DATA_OFFSET_stroke_rgba),
        read_vec4(record + 1u, DATA_OFFSET_stroke_rgba),
        read_vec4(record + 2u, DATA_OFFSET_stroke_rgba),
    );

    // Coefficients such that the quadratic bezier is c0 + c1 * t + c2 * t^2
    let c0 = controls[0];
    let c1 = 2.0 * (controls[1] - controls[0]);
    let c2 = controls[0] - 2.0 * controls[1] + controls[2];

    // How many line segments the curve is divided into, from the area of the triangle its
    // control points make
    let area = 0.5 * length(cross(controls[1] - controls[0], controls[2] - controls[0]));
    let count = i32(round(POLYLINE_FACTOR * sqrt(area) / get_frame_unit_size()));
    let n_steps = min(2 + count, POLYLINE_SEGMENTS + 1);

    /*
    Nothing to draw for a curve marked as ended, by setting the handle after the first anchor
    equal to that anchor, nor for one with no width or no opacity, nor for polyline segments
    past however many this curve was divided into. Collapsing all six corners onto one point
    leaves no area to rasterize.
    */
    var nothing_to_draw = all(controls[0] == controls[1]);
    nothing_to_draw = nothing_to_draw || (!joint_fan && segment >= n_steps - 1);
    if (IS_FILL_BORDER) {
        // A fill's border takes its color from the fill rather than from the records
        nothing_to_draw = nothing_to_draw || max(mob.fill_rgba.a, mob.fill_rgba_end.a) == 0.0;
    } else {
        nothing_to_draw = nothing_to_draw
            || all(vec3f(widths[0], widths[1], widths[2]) == vec3f(0.0))
            || all(vec3f(colors[0].a, colors[1].a, colors[2].a) == vec3f(0.0));
    }
    if (nothing_to_draw) {
        out.position = blank;
        return out;
    }

    // The fan sits at the curve's end, where the polyline's last point also lands
    let index = segment + i32(corner.x);
    var t = 1.0;
    if (!joint_fan) {
        t = f32(index) / f32(n_steps - 1);
    }
    var point = controls[2];
    if (!joint_fan) {
        point = point_on_quadratic(t, c0, c1, c2);
    }
    let tangent = tangent_on_quadratic(t, c1, c2);

    /*
    By default stroke width is measured relative to the frame, so putting it in the units of
    the space being drawn means scaling by that space's frame size, which keeps a given
    stroke width looking the same at any zoom level. When it's measured relative to the scene
    instead, no such conversion is needed, and zooming in makes the stroke look thicker.
    */
    var own_width = mix(widths[0], widths[2], t);
    if (IS_FILL_BORDER) {
        own_width = mob.fill_border_width;
    }
    let width = STROKE_WIDTH_CONVERSION
        * mix(get_frame_unit_size(), 1.0, mob.stroke_width_in_scene_units)
        * own_width;

    let draw_flat = mob.flat_stroke != 0.0 || mob.is_fixed_in_frame != 0.0;
    var facing_normal = normalize(frame.camera_position - point);
    if (draw_flat) {
        facing_normal = mob.unit_normal;
    }

    // The fill's color varies linearly, so reading it off at this very point comes to the
    // same thing as interpolating between its ends, for a couple fewer operations
    var own_color = mix(colors[0], colors[2], t);
    if (IS_FILL_BORDER) {
        own_color = fill_color_at(point);
    }
    out.color = finalize_color(own_color, point, facing_normal);

    // anti_alias_width is measured in pixels. The frag shader receives a value from -1 to 1,
    // reflecting where in the stroke this corner is.
    let aaw = max(mob.anti_alias_width * get_pixel_unit_size(), 1e-8);
    let half_width = 0.5 * (width + aaw);

    // Each end of a curve makes a joint with whatever neighbours it there
    let at_start = !joint_fan && index == 0;
    let at_joint = joint_fan || at_start || index == n_steps - 1;
    var neighbor = vec3f(0.0);
    if (at_joint) {
        neighbor = neighbor_tangent(i32(record), subpath, at_start, point);
    }
    let has_joint = at_joint && !all(neighbor == vec3f(0.0));

    /*
    Measured from the incoming tangent to the outgoing one either way, so at a curve's start,
    where this curve is the outgoing one, the shift runs the other direction.
    */
    var shift = 0.0;
    if (has_joint) {
        if (at_start) {
            shift = -joint_shift(neighbor, tangent, facing_normal);
        } else {
            shift = joint_shift(tangent, neighbor, facing_normal);
        }
    }

    var step: vec3f;
    var dist_to_curve: f32;
    var edge_dist: f32;
    if (joint_fan) {
        /*
        Cutting the miter back leaves a wedge uncovered between the two strips, both of which
        end on a line running through this joint. The fan sweeps an arc from one of those
        lines to the other, at the radius the strips' own corners reach, so the cut comes out
        rounded. For an exact miter the two lines coincide and the sweep closes to nothing,
        leaving the corner sharp.
        */
        let tan_in = flat_tangent(tangent, facing_normal);
        let tan_out = flat_tangent(neighbor, facing_normal);
        if (!has_joint || all(tan_in == vec3f(0.0)) || all(tan_out == vec3f(0.0))) {
            out.position = blank;
            return out;
        }
        var outward = -1.0;
        if (dot(cross(tan_in, tan_out), facing_normal) < 0.0) {
            outward = 1.0;
        }
        let edge_in = outward * normalize(cross(facing_normal, tan_in) + shift * tan_in);
        let edge_out = outward * normalize(cross(facing_normal, tan_out) - shift * tan_out);
        let sweep = atan2(
            dot(cross(edge_in, edge_out), facing_normal), dot(edge_in, edge_out),
        );

        // Of each triangle's three vertices, one sits at the joint and two on the arc
        let fan_tri = 2 * (segment - POLYLINE_SEGMENTS) + tri_vert / 3;
        let fan_vert = tri_vert % 3;
        let along = f32(fan_tri + fan_vert - 1) / f32(FAN_TRIANGLES);

        step = rotate_vector(
            edge_in, facing_normal, vec2f(cos(along * sweep), sin(along * sweep)),
        );
        // The corners reach out by this much, being a step out plus a shift along
        edge_dist = sqrt(1.0 + shift * shift) * 0.5 * width;
        dist_to_curve = 0.0;
        if (fan_vert != 0) {
            dist_to_curve = edge_dist + 0.5 * aaw;
        }
    } else {
        step = step_to_corner(tangent, facing_normal, shift, draw_flat);
        edge_dist = 0.5 * width;
        dist_to_curve = corner.y * half_width;
    }

    out.half_width_to_aaw = edge_dist / aaw;
    out.dist_to_aaw = dist_to_curve / aaw;
    let projection = project_point(point + dist_to_curve * step);
    out.position = projection.position;
    out.clip_distances = projection.clip_distances;
    return out;
}

@fragment
fn fs_main(in: VertexOutput) -> @location(0) vec4f {
    clip_test(in.clip_distances);
    var color = in.color;
    // A signed distance to the region around the curve which is to be colored
    let signed_dist_to_region = abs(in.dist_to_aaw) - in.half_width_to_aaw;
    color.a *= 1.0 - smoothstep(-0.5, 0.5, signed_dist_to_region);
    return color;
}
