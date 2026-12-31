"""Dump pure math helpers from the Python reference.

Vector inputs are recorded as lists and passed as float64 ndarrays. Results keep
the dtype the function returned (almost always float64). No RNG.
"""

from __future__ import annotations

import inspect
import os

os.environ.setdefault("MPLBACKEND", "Agg")

import numpy as np

from encode import call, defaults_of, execute, maybe_array, module_path, source_of
from grid import (
    ALPHAS,
    NAMED_COLORS,
    NEG_X,
    NEG_Z,
    PI,
    TAU,
    UNIT_X,
    UNIT_X2,
    UNIT_Y,
    UNIT_Y2,
    UNIT_Z,
    V12,
    V123,
    VNEG,
    VNEG2,
    VXY,
    VECTORS2,
    VECTORS3,
    ZERO2,
    ZERO3,
    grid_document,
)


def _coverage(module, dumped: set[str], skipped: list[dict]) -> None:
    found = {
        name
        for name, obj in inspect.getmembers(module, inspect.isfunction)
        if obj.__module__ == module.__name__ and not name.startswith("_")
    }
    skipped_names = {item["name"] for item in skipped}
    missing = found - dumped - skipped_names
    extra = dumped - found
    if missing or extra or (skipped_names - found):
        raise RuntimeError(
            f"{module.__name__} coverage missing={sorted(missing)} "
            f"extra={sorted(extra)} unknown_skipped={sorted(skipped_names - found)}"
        )


def _pack(module, cases_by_name: dict, skipped: list[dict], notes: list[str]) -> dict:
    _coverage(module, set(cases_by_name), skipped)
    functions = []
    for name, cases in cases_by_name.items():
        func = getattr(module, name)
        functions.append({
            "cases": cases,
            "defaults": defaults_of(func),
            "kind": "math",
            "name": name,
            "source": source_of(func),
        })
    functions.sort(key=lambda item: int(item["source"].rsplit(":", 1)[1]))
    return {
        "functions": functions,
        "kind": "math",
        "module": module.__name__,
        "notes": notes,
        "number_dtype": "float64",
        "sample_grid": grid_document(),
        "skipped": skipped,
        "source": module_path(module),
    }


def _bucket():
    cases: dict[str, list] = {}

    def add(func, label, **kwargs):
        cases.setdefault(func.__name__, []).append(call(func, label, **kwargs))

    def add_call(name, label, recorded, func, call_kwargs=None, call_args=()):
        cases.setdefault(name, []).append(
            execute(func, recorded, call_args=call_args, call_kwargs=call_kwargs, label=label)
        )

    return cases, add, add_call


def dump_space_ops() -> dict:
    from manimlib.utils import space_ops as m

    cases, add, add_call = _bucket()

    for name, vector in VECTORS3:
        add(m.get_norm, name, vect=vector)
        add(m.normalize, name, vect=vector)
        add(m.angle_of_vector, name, vector=vector)
        add(m.z_to_vector, name, vector=vector)
    for name, vector in VECTORS2:
        add(m.get_norm, f"v2_{name}", vect=vector)
        add(m.normalize, f"v2_{name}", vect=vector)
        add(m.angle_of_vector, f"v2_{name}", vector=vector)
    add(m.normalize, "zero_fallback_unit_y", vect=ZERO3, fall_back=UNIT_Y)

    pairs = (
        ("zero_unit_x", ZERO3, UNIT_X),
        ("unit_x_unit_y", UNIT_X, UNIT_Y),
        ("unit_x_unit_x", UNIT_X, UNIT_X),
        ("unit_x_neg_x", UNIT_X, NEG_X),
        ("unit_z_neg_z", UNIT_Z, NEG_Z),
        ("v123_vneg", V123, VNEG),
        ("zero_zero", ZERO3, ZERO3),
    )
    for label, left, right in pairs:
        add(m.cross, label, v1=left, v2=right)
        add(m.get_dist, label, vect1=left, vect2=right)
        add(m.angle_between_vectors, label, v1=left, v2=right)
        add(m.midpoint, label, point1=left, point2=right)
        add(m.rotation_between_vectors, label, v1=left, v2=right)
        add(m.get_unit_normal, label, v1=left, v2=right)
    add(m.cross, "batch", v1=[UNIT_X, UNIT_Y], v2=[UNIT_Y, UNIT_Z])
    add(m.get_unit_normal, "both_zero", v1=ZERO3, v2=ZERO3)

    add(m.poly_line_length, "unit_square", points=[ZERO3, UNIT_X, (1.0, 1.0, 0.0), UNIT_Y, ZERO3])
    add(m.poly_line_length, "one_point", points=[UNIT_X])
    add(m.poly_line_length, "repeated", points=[UNIT_X, UNIT_X])
    add_call(
        "poly_line_length",
        "empty",
        {"points": []},
        lambda points: m.poly_line_length(np.zeros((0, 3))),
        call_kwargs={"points": []},
    )

    identity = [0.0, 0.0, 0.0, 1.0]
    q_z90 = m.quaternion_from_angle_axis(PI / 2.0, np.array(UNIT_Z, dtype=np.float64)).tolist()
    q_x90 = m.quaternion_from_angle_axis(PI / 2.0, np.array(UNIT_X, dtype=np.float64)).tolist()
    q_unnormalized = [1.0, 0.0, 0.0, 1.0]

    def qmult(quats):
        return m.quaternion_mult(*[np.array(quat, dtype=np.float64) for quat in quats])

    add_call("quaternion_mult", "empty", {"quats": []}, qmult, call_kwargs={"quats": []})
    add_call("quaternion_mult", "identity", {"quats": [identity]}, qmult, call_kwargs={"quats": [identity]})
    add_call(
        "quaternion_mult",
        "z90_x90",
        {"quats": [q_z90, q_x90]},
        qmult,
        call_kwargs={"quats": [q_z90, q_x90]},
    )
    add_call(
        "quaternion_mult",
        "three",
        {"quats": [q_z90, identity, q_x90]},
        qmult,
        call_kwargs={"quats": [q_z90, identity, q_x90]},
    )

    for angle_label, angle in (("0", 0.0), ("pi/2", PI / 2.0), ("pi", PI), ("pi/4", PI / 4.0), ("-pi/2", -PI / 2.0)):
        for axis_label, axis in (("z", UNIT_Z), ("x", UNIT_X), ("v123", V123)):
            add(m.quaternion_from_angle_axis, f"{angle_label}_{axis_label}", angle=angle, axis=axis)
            add(m.rotation_matrix, f"{angle_label}_{axis_label}", angle=angle, axis=axis)
            add(m.rotation_matrix_transpose, f"{angle_label}_{axis_label}", angle=angle, axis=axis)
        add(m.rotation_about_z, angle_label, angle=angle)
    add(m.quaternion_from_angle_axis, "zero_axis", angle=0.0, axis=ZERO3)

    for label, quat in (("identity", identity), ("z90", q_z90), ("x90", q_x90), ("unnormalized", q_unnormalized)):
        add(m.angle_axis_from_quaternion, label, quat=quat)
        add(m.quaternion_conjugate, label, quaternion=quat)
        add(m.rotation_matrix_from_quaternion, label, quat=quat)
        add(m.rotation_matrix_transpose_from_quaternion, label, quat=quat)

    for angle_label, angle in (("0", 0.0), ("pi/2", PI / 2.0), ("pi", PI), ("-pi/2", -PI / 2.0)):
        for name, vector in (("unit_x", UNIT_X), ("v123", V123), ("zero", ZERO3)):
            add(m.rotate_vector, f"{name}_{angle_label}_z", vector=vector, angle=angle, axis=UNIT_Z)
            add(m.rotate_vector, f"{name}_{angle_label}_x", vector=vector, angle=angle, axis=UNIT_X)
        add(m.rotate_vector_2d, f"unit_x_{angle_label}", vector=UNIT_X2, angle=angle)
        add(m.rotate_vector_2d, f"v12_{angle_label}", vector=V12, angle=angle)
        add(m.rotate_vector_2d, f"zero_{angle_label}", vector=ZERO2, angle=angle)
    add_call(
        "rotate_vector",
        "unit_x_pi/2_default_axis",
        {"vector": list(UNIT_X), "angle": PI / 2.0},
        m.rotate_vector,
        call_kwargs={"vector": maybe_array(UNIT_X), "angle": PI / 2.0},
    )
    add(m.rotate_vector, "batch3", vector=[UNIT_X, UNIT_Y, V123], angle=PI / 2.0, axis=UNIT_Z)
    add(m.rotate_vector, "batch2", vector=[UNIT_X2, V12], angle=PI / 2.0)

    add(m.project_along_vector, "unit_axis", point=V123, vector=UNIT_X)
    add(m.project_along_vector, "non_unit_axis", point=V123, vector=(2.0, 0.0, 0.0))
    add(m.project_along_vector, "zero_axis", point=V123, vector=ZERO3)
    add(
        m.normalize_along_axis,
        "rows",
        array=[VXY, ZERO3, (0.0, 0.0, 2.0)],
        axis=1,
    )
    add(
        m.normalize_along_axis,
        "axis0_not_columns",
        array=[[3.0, 4.0], [0.0, 0.0]],
        axis=0,
    )

    add(m.thick_diagonal, "dim4_default", dim=4)
    add(m.thick_diagonal, "dim4_thickness1", dim=4, thickness=1)
    add(m.thick_diagonal, "dim3_thickness3", dim=3, thickness=3)

    add_call("compass_directions", "defaults", {}, m.compass_directions)
    add(m.compass_directions, "n3", n=3)
    add(m.compass_directions, "n1", n=1)
    add(m.compass_directions, "n8_from_up", n=8, start_vect=UNIT_Y)

    def c_to_r3(re, im):
        return m.complex_to_R3(complex(re, im))

    for label, re, im in (("zero", 0.0, 0.0), ("one", 1.0, 0.0), ("i", 0.0, 1.0), ("one_plus_2i", 1.0, 2.0)):
        add_call("complex_to_R3", label, {"re": re, "im": im}, c_to_r3, call_kwargs={"re": re, "im": im})
    for name, vector in VECTORS3:
        add(m.R3_to_complex, name, point=vector)

    def apply_square(point):
        func = m.complex_func_to_R3_func(lambda z: z * z)
        return func(np.array(point, dtype=np.float64))

    for name, vector in (("one_plus_2i", (1.0, 2.0, 5.0)), ("zero", ZERO3), ("unit_y", UNIT_Y)):
        add_call(
            "complex_func_to_R3_func",
            f"z**2_{name}",
            {"func": "z**2", "point": list(vector)},
            apply_square,
            call_kwargs={"point": vector},
        )

    add(m.center_of_mass, "three", points=[UNIT_X, UNIT_Y, UNIT_Z])
    add(m.center_of_mass, "one", points=[V123])
    add(m.center_of_mass, "empty", points=[])

    def line_isect(line1, line2):
        def conv(line):
            return tuple(np.array(point, dtype=np.float64) for point in line)
        return m.line_intersection(conv(line1), conv(line2))

    crossing = ([[0.0, 0.0, 0.0], [2.0, 0.0, 0.0]], [[1.0, -1.0, 0.0], [1.0, 1.0, 0.0]])
    parallel = ([[0.0, 0.0, 0.0], [2.0, 0.0, 0.0]], [[0.0, 1.0, 0.0], [2.0, 1.0, 0.0]])
    coincident = ([[0.0, 0.0, 0.0], [2.0, 0.0, 0.0]], [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0]])
    for label, line1, line2 in (("crossing", *crossing), ("parallel", *parallel), ("coincident", *coincident)):
        add_call(
            "line_intersection",
            label,
            {"line1": line1, "line2": line2},
            line_isect,
            call_kwargs={"line1": line1, "line2": line2},
        )

    add(m.find_intersection, "crossing_2d", p0=ZERO3, v0=UNIT_X, p1=UNIT_Y, v1=(0.0, -1.0, 0.0))
    add(m.find_intersection, "parallel", p0=ZERO3, v0=UNIT_X, p1=UNIT_Y, v1=UNIT_X)
    add(m.find_intersection, "skew_3d", p0=ZERO3, v0=UNIT_X, p1=(1.0, 1.0, 1.0), v1=UNIT_Y)
    add(m.find_intersection, "zero_directions", p0=ZERO3, v0=ZERO3, p1=UNIT_X, v1=ZERO3)
    add(
        m.find_intersection,
        "batch",
        p0=[ZERO3, UNIT_X],
        v0=[UNIT_X, UNIT_Y],
        p1=[UNIT_Y, UNIT_Y],
        v1=[(0.0, -1.0, 0.0), UNIT_X],
    )

    square = [UNIT_X, UNIT_Y, NEG_X, (0.0, -1.0, 0.0), UNIT_X]
    add(m.line_intersects_path, "hits_square", start=(-2.0, 0.0, 0.0), end=(2.0, 0.0, 0.0), path=square)
    add(m.line_intersects_path, "misses_square", start=(-2.0, 2.0, 0.0), end=(2.0, 2.0, 0.0), path=square)
    add(m.line_intersects_path, "hits_in_xy_of_3d", start=(0.0, 0.0, 5.0), end=(0.0, 2.0, 5.0), path=square)

    add(m.get_closest_point_on_line, "interior", a=ZERO3, b=(2.0, 0.0, 0.0), p=(1.0, 1.0, 0.0))
    add(m.get_closest_point_on_line, "before_a", a=ZERO3, b=(2.0, 0.0, 0.0), p=(-1.0, 0.5, 0.0))
    add(m.get_closest_point_on_line, "after_b", a=ZERO3, b=(2.0, 0.0, 0.0), p=(3.0, 1.0, 0.0))
    add(m.get_closest_point_on_line, "zero_length", a=UNIT_X, b=UNIT_X, p=UNIT_Y)

    def boxes(mins, maxs):
        return m.boxes_are_disjoint(
            np.array(mins, dtype=np.float64).reshape(-1, 3),
            np.array(maxs, dtype=np.float64).reshape(-1, 3),
        )

    box_cases = {
        "empty": ([], []),
        "one": ([[0.0, 0.0, 0.0]], [[1.0, 1.0, 1.0]]),
        "apart": ([[0.0, 0.0, 0.0], [2.0, 0.0, 0.0]], [[1.0, 1.0, 1.0], [3.0, 1.0, 1.0]]),
        "overlap": ([[0.0, 0.0, 0.0], [0.5, 0.0, 0.0]], [[1.0, 1.0, 1.0], [1.5, 1.0, 1.0]]),
        "face": ([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0]], [[1.0, 1.0, 1.0], [2.0, 1.0, 1.0]]),
        "flat": ([[0.0, 0.0, 0.0], [2.0, 0.0, 0.0]], [[1.0, 1.0, 0.0], [3.0, 1.0, 0.0]]),
    }
    for label, (mins, maxs) in box_cases.items():
        add_call(
            "boxes_are_disjoint",
            label,
            {"mins": mins, "maxs": maxs},
            boxes,
            call_kwargs={"mins": mins, "maxs": maxs},
        )

    # y up: (1,1) -> (1,-1) -> (-1,-1) -> (-1,1) is clockwise and sums to -1.
    clockwise = [(1.0, 1.0, 0.0), (1.0, -1.0, 0.0), (-1.0, -1.0, 0.0), (-1.0, 1.0, 0.0), (1.0, 1.0, 0.0)]
    counter = [(1.0, 1.0, 0.0), (-1.0, 1.0, 0.0), (-1.0, -1.0, 0.0), (1.0, -1.0, 0.0), (1.0, 1.0, 0.0)]
    outside = [(2.0, 2.0, 0.0), (3.0, 2.0, 0.0), (3.0, 3.0, 0.0), (2.0, 3.0, 0.0), (2.0, 2.0, 0.0)]
    add(m.get_winding_number, "clockwise_square", points=clockwise)
    add(m.get_winding_number, "counterclockwise_square", points=counter)
    add(m.get_winding_number, "outside_square", points=outside)
    add(m.get_winding_number, "open_segment", points=[ZERO3, UNIT_X])

    add(m.cross2d, "unit", a=UNIT_X2, b=UNIT_Y2)
    add(m.cross2d, "v12_vneg", a=V12, b=VNEG2)
    add(m.cross2d, "batch", a=[UNIT_X2, V12], b=[UNIT_Y2, VNEG2])

    notes = [
        "Quaternion real part is the last component (scipy xyzw), not the first.",
        "get_norm is a Python sum of squares to the power 0.5, not np.linalg.norm.",
        "project_along_vector does not normalize its vector. A non-unit vector is not an orthogonal projection.",
        "angle_axis_from_quaternion divides by the rotvec norm. The identity quaternion is non-finite.",
        "line_intersection raises when the 2d denominator is 0. find_intersection sets a denominator under 1e-5 to inf and returns p0.",
        "normalize_along_axis divides by norms[:, newaxis]. axis 1 normalizes rows. axis 0 is not column normalization; axis0_not_columns shows the broadcast.",
        "rotation_between_vectors of an opposite pair aligned with RIGHT falls through to the UP axis. The unit_x_neg_x case is that branch.",
        "get_unit_normal of a pair aligned with z returns DOWN. both_zero and unit_z_neg_z cover that.",
    ]
    return _pack(m, cases, [], notes)


def dump_bezier() -> dict:
    from manimlib.utils import bezier as m

    cases, add, add_call = _bucket()

    quadratic = [ZERO3, (1.0, 1.0, 0.0), (2.0, 0.0, 0.0)]
    cubic = [ZERO3, (1.0, 2.0, 0.0), (2.0, 2.0, 0.0), (3.0, 0.0, 0.0)]
    linear = [ZERO3, UNIT_X]
    scalar = [0.0, 0.0, 1.0, 1.0]
    one = [V123]

    def bezier_at(points, t):
        return m.bezier(np.asarray(points, dtype=np.float64))(t)

    for label, points in (("quadratic", quadratic), ("cubic", cubic), ("linear", linear), ("scalar", scalar), ("one_point", one)):
        for alpha in ALPHAS:
            add_call(
                "bezier",
                f"{label}_t{alpha}",
                {"points": points, "t": alpha},
                bezier_at,
                call_kwargs={"points": points, "t": alpha},
            )
    add_call("bezier", "empty", {"points": []}, bezier_at, call_kwargs={"points": [], "t": 0.0})

    spans = (("full", 0.0, 1.0), ("mid", 0.25, 0.75), ("first_half", 0.0, 0.5), ("a_is_1", 1.0, 1.0))
    for label, points in (("quadratic", quadratic), ("cubic", cubic)):
        for span, a, b in spans:
            add(m.partial_bezier_points, f"{label}_{span}", points=points, a=a, b=b)
            if len(points) == 3:
                add(m.partial_quadratic_bezier_points, f"{label}_{span}", points=points, a=a, b=b)

    for alpha in ALPHAS:
        add(m.interpolate, f"scalar_{alpha}", start=2.0, end=10.0, alpha=alpha)
        add(m.interpolate, f"vector_{alpha}", start=ZERO3, end=V123, alpha=alpha)
        add(m.mid, f"scalar_{alpha}", start=2.0, end=10.0)
        add(m.inverse_interpolate, f"scalar_{alpha}", start=2.0, end=10.0, value=2.0 + alpha * 8.0)
        add(
            m.match_interpolate,
            f"scalar_{alpha}",
            new_start=0.0,
            new_end=1.0,
            old_start=2.0,
            old_end=10.0,
            old_value=2.0 + alpha * 8.0,
        )
    add(m.interpolate, "scalar_array_alpha", start=0.0, end=10.0, alpha=list(ALPHAS))
    add(m.interpolate, "vector_alpha_does_not_broadcast", start=ZERO3, end=UNIT_X, alpha=list(ALPHAS))
    add(m.inverse_interpolate, "zero_span", start=1.0, end=1.0, value=1.0)
    add(m.mid, "vectors", start=UNIT_X, end=UNIT_Y)
    add(m.outer_interpolate, "vector_alphas", start=ZERO3, end=V123, alpha=list(ALPHAS))

    for alpha in (*ALPHAS, 0.46, 1.5, -0.1):
        add(m.integer_interpolate, f"0_to_10_{alpha}", start=0, end=10, alpha=alpha)
    add(
        m.set_array_by_interpolation,
        "half",
        arr=[0.0, 0.0, 0.0],
        arr1=[0.0, 1.0, 2.0],
        arr2=[2.0, 3.0, 4.0],
        alpha=0.5,
    )

    # n_components matches a constructor, not only the helper default of 8.
    arc_calls = (
        ("angle0_default_n", 0.0, None),
        ("pi/2_default_n", PI / 2.0, None),
        ("pi/2_arc_formula_n4", PI / 2.0, 4),
        ("pi_arc_formula_n8", PI, 8),
        ("tau_annulus_default_n8", TAU, 8),
        ("tau_circle_n16", TAU, 16),
        ("neg_tau_annulus_inner", -TAU, 8),
        ("angle0_n1", 0.0, 1),
    )
    for label, angle, n_components in arc_calls:
        if n_components is None:
            add(m.quadratic_bezier_points_for_arc, label, angle=angle)
        else:
            add(m.quadratic_bezier_points_for_arc, label, angle=angle, n_components=n_components)

    open4 = [ZERO3, UNIT_X, (1.0, 1.0, 0.0), UNIT_Y]
    closed4 = [ZERO3, UNIT_X, (1.0, 1.0, 0.0), UNIT_Y, ZERO3]
    nonflat = [ZERO3, (1.0, 0.0, 0.5), (1.0, 1.0, 1.0), (0.0, 1.0, 0.25)]
    for label, points in (
        ("one", [V123]),
        ("two", [ZERO3, UNIT_X]),
        ("three", [ZERO3, UNIT_X, UNIT_Y]),
        ("open4", open4),
        ("closed", closed4),
    ):
        add(m.approx_smooth_quadratic_bezier_handles, label, points=points)
        add(m.smooth_quadratic_path, label, anchors=points)
        add(m.get_smooth_cubic_bezier_handle_points, label, points=points)
        add(m.is_closed, label, points=points)
        add(m.get_smooth_quadratic_bezier_path_through, label, points=points)
    add(m.smooth_quadratic_path, "nonflat", anchors=nonflat)
    add(m.is_closed, "near_1e-6", points=[ZERO3, UNIT_X, (0.0, 1.0e-6, 0.0)])
    add(m.is_closed, "near_1e-4", points=[ZERO3, UNIT_X, (0.0, 1.0e-4, 0.0)])

    band = [[0.0, 1.0, 2.0, 3.0], [4.0, 5.0, 6.0, 7.0], [8.0, 9.0, 10.0, 11.0]]
    add_call(
        "diag_to_matrix",
        "l1_u1",
        {"l_and_u": [1, 1], "diag": band},
        m.diag_to_matrix,
        call_args=((1, 1), np.array(band, dtype=np.float64)),
    )

    simple = (ZERO3, (1.0, 1.0, 0.0), (2.0, 1.0, 0.0), (3.0, 0.0, 0.0))
    inflection = (ZERO3, (0.0, 1.0, 0.0), (1.0, -1.0, 0.0), (1.0, 0.0, 0.0))
    spatial = (ZERO3, (1.0, 0.0, 1.0), (1.0, 1.0, 1.0), (0.0, 1.0, 0.0))
    for label, controls in (("simple", simple), ("inflection", inflection), ("spatial", spatial)):
        add(
            m.get_quadratic_approximation_of_cubic,
            label,
            a0=controls[0],
            h0=controls[1],
            h1=controls[2],
            a1=controls[3],
        )
    add(
        m.get_quadratic_approximation_of_cubic,
        "batch2",
        a0=[simple[0], inflection[0]],
        h0=[simple[1], inflection[1]],
        h1=[simple[2], inflection[2]],
        a1=[simple[3], inflection[3]],
    )

    notes = [
        "smooth_quadratic_path calls fontTools.cu2qu.curve_to_quadratic and uses get_quadratic_approximation_of_cubic only when that returns None or an even count. These results include fontTools when it succeeds. On the open4 anchors the fontTools path has 7 points; the fallback through the cubic handles has 15. WP-11 ports the fallback, whose oracle is get_quadratic_approximation_of_cubic, not the fontTools length.",
        "is_closed uses np.allclose (default rtol 1e-5, atol 1e-8). CLOSED_THRESHOLD in bezier.py is unused.",
        "approx_smooth_quadratic_bezier_handles returns one point for 1 or 2 anchors, and an array of handles otherwise.",
        "integer_interpolate at alpha >= 1 returns (end - 1, 1.0), not end. The 0_to_10_1.0 and 0_to_10_1.5 cases are that branch. 0.46 is the example in the function's docstring; the residue is the computed float, not the docstring's rounded 0.6.",
        "interpolate does not outer-broadcast. scalar_array_alpha works. vector_alpha_does_not_broadcast raises ValueError. outer_interpolate is the broadcasting variant.",
        "quadratic_bezier_points_for_arc defaults to 8 components. Arc does not: it uses int(15 * abs(angle) / TAU) + 1. pi/2_arc_formula_n4, tau_circle_n16 and tau_annulus_default_n8 are the counts those constructors use.",
        "partial_bezier_points with a == 1 ignores b and repeats the last control. a_is_1 is that branch.",
    ]
    return _pack(m, cases, [], notes)


def dump_rate_functions() -> dict:
    from manimlib.utils import rate_functions as m

    cases, add, add_call = _bucket()
    scalar = (
        m.linear,
        m.smooth,
        m.rush_into,
        m.rush_from,
        m.slow_into,
        m.double_smooth,
        m.there_and_back,
        m.lingering,
    )
    for func in scalar:
        for alpha in ALPHAS:
            add(func, f"t{alpha}", t=alpha)

    for alpha in ALPHAS:
        add(m.there_and_back_with_pause, f"default_t{alpha}", t=alpha)
        add(m.there_and_back_with_pause, f"pause_0.5_t{alpha}", t=alpha, pause_ratio=0.5)
        add(m.running_start, f"default_t{alpha}", t=alpha)
        add(m.running_start, f"pull_0.5_t{alpha}", t=alpha, pull_factor=0.5)
        add(m.overshoot, f"default_t{alpha}", t=alpha)
        add(m.overshoot, f"pull_2_t{alpha}", t=alpha, pull_factor=2.0)
        add(m.wiggle, f"default_t{alpha}", t=alpha)
        add(m.wiggle, f"wiggles_3_t{alpha}", t=alpha, wiggles=3.0)
        add(m.exponential_decay, f"default_t{alpha}", t=alpha)
        add(m.exponential_decay, f"half_life_0.5_t{alpha}", t=alpha, half_life=0.5)

    def apply_not_quite(t, proportion):
        return m.not_quite_there(m.smooth, proportion)(t)

    def apply_not_quite_linear(t):
        return m.not_quite_there(m.linear, 0.5)(t)

    def apply_squish(t, a, b):
        return m.squish_rate_func(m.smooth, a, b)(t)

    def apply_squish_equal(t):
        return m.squish_rate_func(m.linear, 0.3, 0.3)(t)

    for alpha in ALPHAS:
        add_call(
            "not_quite_there",
            f"smooth_0.7_t{alpha}",
            {"func": "smooth", "proportion": 0.7, "t": alpha},
            apply_not_quite,
            call_kwargs={"t": alpha, "proportion": 0.7},
        )
        add_call(
            "not_quite_there",
            f"linear_0.5_t{alpha}",
            {"func": "linear", "proportion": 0.5, "t": alpha},
            apply_not_quite_linear,
            call_kwargs={"t": alpha},
        )
        add_call(
            "squish_rate_func",
            f"smooth_0.4_0.6_t{alpha}",
            {"func": "smooth", "a": 0.4, "b": 0.6, "t": alpha},
            apply_squish,
            call_kwargs={"t": alpha, "a": 0.4, "b": 0.6},
        )
        add_call(
            "squish_rate_func",
            f"linear_a_equals_b_t{alpha}",
            {"func": "linear", "a": 0.3, "b": 0.3, "t": alpha},
            apply_squish_equal,
            call_kwargs={"t": alpha},
        )

    notes = [
        "Evaluated on the alpha grid. Parameter variants use the named default and one other fixed value.",
        "not_quite_there and squish_rate_func return callables. The cases are those callables applied to t. func names which rate function was wrapped.",
        "exponential_decay is not clamped to 1. At t=1 and the default half-life it is 1 - exp(-10).",
        "there_and_back_with_pause's default pause window contains t=0.5, so that sample is the constant 1.",
    ]
    return _pack(m, cases, [], notes)


def dump_color() -> dict:
    from colour import Color

    from manimlib.utils import color as m

    cases, add, add_call = _bucket()
    hexes = list(NAMED_COLORS.items())
    samples = (
        ("zero", [0.0, 0.0, 0.0]),
        ("white", [1.0, 1.0, 1.0]),
        ("blue_hex_channels", [0.34509803921568627, 0.7686274509803922, 0.8666666666666667]),
        ("over", [1.2, 0.0, 0.0]),
        ("negative", [-0.1, 0.5, 0.5]),
    )

    for name, hex_code in hexes:
        add(m.color_to_rgb, name, color=hex_code)
        add(m.color_to_rgba, f"{name}_alpha1", color=hex_code)
        add(m.color_to_rgba, f"{name}_alpha0.5", color=hex_code, alpha=0.5)
        add(m.invert_color, name, color=hex_code)
        add(m.color_to_int_rgb, name, color=hex_code)
        add(m.color_to_int_rgba, f"{name}_opacity1", color=hex_code)
        add(m.color_to_int_rgba, f"{name}_opacity0.5", color=hex_code, opacity=0.5)
        add(m.color_to_hex, name, color=hex_code)
        add(m.hex_to_rgb, name, hex_code=hex_code)
        add(m.hex_to_rgb, f"{name}_lower", hex_code=hex_code.lower())
        add(m.hex_to_int, name, rgb_hex=hex_code)
    add_call(
        "color_to_rgb",
        "colour_Color_red",
        {"color": "Color('red')"},
        lambda: m.color_to_rgb(Color("red")),
    )
    add_call(
        "color_to_rgb",
        "colour_Color_BLUE_hex",
        {"color": "Color('#58C4DD')"},
        lambda: m.color_to_rgb(Color("#58C4DD")),
    )

    for label, rgb in samples:
        add(m.rgb_to_color, label, rgb=rgb)
        add(m.rgb_to_hex, label, rgb=rgb)
        add(m.rgba_to_color, label, rgba=[*rgb, 0.5])
    add(m.int_to_hex, "blue", rgb_int=0x58C4DD)
    add(m.int_to_hex, "zero", rgb_int=0)
    add(m.int_to_hex, "white", rgb_int=0xFFFFFF)

    palette = [NAMED_COLORS["BLUE"], NAMED_COLORS["WHITE"], NAMED_COLORS["RED"]]
    for length in (0, 1, 5):
        add(m.color_gradient, f"len_{length}", reference_colors=palette, length_of_output=length)
        add(
            m.color_gradient,
            f"len_{length}_hsl",
            reference_colors=palette,
            length_of_output=length,
            interp_by_hsl=True,
        )

    for alpha in ALPHAS:
        add(
            m.interpolate_color,
            f"rgb_{alpha}",
            color1=NAMED_COLORS["BLUE"],
            color2=NAMED_COLORS["RED"],
            alpha=alpha,
        )
        add(
            m.interpolate_color,
            f"hsl_{alpha}",
            color1=NAMED_COLORS["BLUE"],
            color2=NAMED_COLORS["RED"],
            alpha=alpha,
            interp_by_hsl=True,
        )
        add(
            m.interpolate_color_by_hsl,
            f"t{alpha}",
            color1=NAMED_COLORS["BLUE"],
            color2=NAMED_COLORS["YELLOW"],
            alpha=alpha,
        )
    def average(*colors):
        return m.average_color(*colors)

    add_call(
        "average_color",
        "blue_red",
        {"colors": [NAMED_COLORS["BLUE"], NAMED_COLORS["RED"]]},
        average,
        call_args=(NAMED_COLORS["BLUE"], NAMED_COLORS["RED"]),
    )
    add_call(
        "average_color",
        "blue_white_red",
        {"colors": [NAMED_COLORS["BLUE"], NAMED_COLORS["WHITE"], NAMED_COLORS["RED"]]},
        average,
        call_args=(NAMED_COLORS["BLUE"], NAMED_COLORS["WHITE"], NAMED_COLORS["RED"]),
    )

    cmap_colors = [
        NAMED_COLORS["BLUE_E"],
        NAMED_COLORS["GREEN"],
        NAMED_COLORS["YELLOW"],
        NAMED_COLORS["RED"],
    ]

    def sample_from_colors(values):
        return m.get_colormap_from_colors(cmap_colors)(np.array(values, dtype=np.float64))

    sample_values = [*ALPHAS, -0.5, 1.5]
    add_call(
        "get_colormap_from_colors",
        "3b1b_colors",
        {"colors": cmap_colors, "values": sample_values},
        sample_from_colors,
        call_kwargs={"values": sample_values},
    )

    def sample_map(map_name, values):
        cmap = m.get_color_map(map_name)
        return np.asarray(cmap(np.array(values, dtype=np.float64)))

    for map_name in ("3b1b_colormap", "viridis"):
        add_call(
            "get_color_map",
            map_name,
            {"map_name": map_name, "values": list(ALPHAS)},
            sample_map,
            call_kwargs={"map_name": map_name, "values": list(ALPHAS)},
        )
        add(m.get_colormap_list, f"{map_name}_n5" if map_name == "viridis" else map_name, map_name=map_name, n_colors=5 if map_name == "viridis" else 4)

    skipped = [
        {"name": "random_bright_color", "reason": "uses random.random; not deterministic"},
        {"name": "random_color", "reason": "uses the numpy global RNG; not deterministic"},
    ]
    notes = [
        "matplotlib imported. viridis samples are included. No network and no display.",
        "interpolate_color in RGB mode interpolates squares of channels and takes the square root. It is not linear RGB.",
        "color_to_int_rgba uses int(255 * opacity), which truncates. opacity 0.5 is 127, not 128.",
        "rgb_to_color of an out-of-range triple returns WHITE. over and negative are that branch.",
        "A hex string and colour.Color of the same hex are both dumped. They do not have to agree.",
        "Named hex values are the strings in manimlib/default_config.yml, not a custom config.",
    ]
    return _pack(m, cases, skipped, notes)


def build_math() -> dict[str, dict]:
    return {
        "bezier": dump_bezier(),
        "color": dump_color(),
        "rate_functions": dump_rate_functions(),
        "space_ops": dump_space_ops(),
    }
