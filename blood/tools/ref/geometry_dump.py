"""Dump one default and one non-default instance of each concrete geometry constructor.

Points, stroke fields and fill uniforms are ``float()`` of the float32 values the
constructor stored. That is the array the renderer uploads, after every
rotate/scale/shift the constructor applied, including identity ones. Submobjects
are ``parts``, because DashedLine and the curved arrows keep their visible points
there rather than on the root.
"""

from __future__ import annotations

import inspect
import os
import re

os.environ.setdefault("MPLBACKEND", "Agg")

import numpy as np

from encode import f32_field, module_path, sanitize, source_of
from grid import NAMED_COLORS, PI, TAU


POINT_KEYS = {
    "a0",
    "a1",
    "arc_center",
    "center",
    "direction",
    "end",
    "end_point",
    "h0",
    "h1",
    "point",
    "start",
    "start_point",
}


def snake(name: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()


def as_point(value):
    if isinstance(value, list) and value and isinstance(value[0], (list, tuple)):
        return [np.array(item, dtype=np.float64) for item in value]
    if isinstance(value, (list, tuple)) and value and isinstance(value[0], (int, float)):
        return np.array(value, dtype=np.float64)
    return value


def snapshot(mob) -> dict:
    points = np.array(mob.data["point"], copy=True)
    stroke_rgba = np.array(mob.data["stroke_rgba"], copy=True)
    stroke_width = np.array(mob.data["stroke_width"], copy=True).reshape(-1)
    subpath = np.array(mob.data["subpath_range"], copy=True)
    fill = np.array(mob.uniforms["fill_rgba"], copy=True)
    fill_end = np.array(mob.uniforms["fill_rgba_end"], copy=True)
    return {
        "class": type(mob).__name__,
        "fill_rgba": f32_field(fill),
        "fill_rgba_end": f32_field(fill_end),
        "parts": [snapshot(child) for child in mob.submobjects],
        "point_count": int(len(points)),
        "points": f32_field(points),
        "stroke_rgba": f32_field(stroke_rgba),
        "stroke_width": f32_field(stroke_width),
        "subpath_range": f32_field(subpath),
    }


def attempt(label, builder, options, note=None):
    try:
        mob = builder()
    except Exception as exc:
        case = {
            "error": type(exc).__name__,
            "label": label,
            "message": sanitize(str(exc)),
            "options": options,
        }
    else:
        case = snapshot(mob)
        case["label"] = label
        case["options"] = options
    if note:
        case["note"] = note
    return case


def construct(cls, positional=(), **kwargs):
    args = [as_point(value) for value in positional]
    call_kwargs = {
        key: as_point(value) if key in POINT_KEYS else value
        for key, value in kwargs.items()
    }
    return cls(*args, **call_kwargs)


def build_geometry() -> dict[str, dict]:
    from manimlib.mobject import geometry as g

    blue = NAMED_COLORS["BLUE"]
    red = NAMED_COLORS["RED"]
    green = NAMED_COLORS["GREEN"]
    yellow = NAMED_COLORS["YELLOW"]

    def default(cls, note=None):
        return attempt("default", lambda: cls(), {}, note)

    def kw(cls, label, note=None, positional=(), **kwargs):
        options = {}
        if positional:
            options["positional"] = [list(item) if isinstance(item, (list, tuple)) else item for item in positional]
        options.update(kwargs)
        return attempt(label, lambda: construct(cls, positional, **kwargs), options, note)

    specs = {
        "TipableVMobject": [
            default(g.TipableVMobject),
            kw(g.TipableVMobject, "styled", color=blue, fill_opacity=0.5),
        ],
        "Arc": [
            default(g.Arc),
            kw(
                g.Arc,
                "wide",
                start_angle=PI / 2.0,
                angle=PI,
                radius=2.0,
                n_components=3,
                arc_center=[1.0, -0.5, 0.0],
                color=blue,
            ),
        ],
        "ArcBetweenPoints": [
            attempt("default", lambda: g.ArcBetweenPoints(), {}, "start and end are required"),
            kw(g.ArcBetweenPoints, "required_only", positional=([-1.0, 0.0, 0.0], [1.0, 1.0, 0.0])),
            kw(
                g.ArcBetweenPoints,
                "negative_angle",
                positional=([0.0, 0.0, 0.0], [2.0, 0.0, 0.0]),
                angle=-PI / 2.0,
                color=blue,
            ),
        ],
        "CurvedArrow": [
            attempt("default", lambda: g.CurvedArrow(), {}, "start_point and end_point are required"),
            kw(g.CurvedArrow, "required_only", positional=([-1.0, 0.0, 0.0], [1.0, 0.0, 0.0])),
            kw(
                g.CurvedArrow,
                "negative_angle",
                positional=([-2.0, 0.0, 0.0], [2.0, 1.0, 0.0]),
                angle=-PI / 3.0,
                color=red,
            ),
        ],
        "CurvedDoubleArrow": [
            attempt("default", lambda: g.CurvedDoubleArrow(), {}, "start_point and end_point are required"),
            kw(g.CurvedDoubleArrow, "required_only", positional=([-1.0, 0.0, 0.0], [1.0, 0.0, 0.0])),
            kw(
                g.CurvedDoubleArrow,
                "negative_angle",
                positional=([-2.0, 0.0, 0.0], [2.0, 1.0, 0.0]),
                angle=-PI / 3.0,
                color=red,
            ),
        ],
        "Circle": [
            default(g.Circle),
            kw(
                g.Circle,
                "shifted",
                radius=2.5,
                arc_center=[1.0, 2.0, 0.0],
                stroke_color=red,
                fill_opacity=0.5,
            ),
        ],
        "Dot": [
            default(g.Dot),
            kw(g.Dot, "shifted", point=[1.0, 2.0, 0.0], radius=0.2, color=red),
        ],
        "SmallDot": [
            default(g.SmallDot),
            kw(g.SmallDot, "shifted", point=[-1.0, 0.5, 0.0], color=blue),
        ],
        "Ellipse": [
            default(g.Ellipse),
            kw(g.Ellipse, "shifted", width=3.0, height=1.5, arc_center=[0.5, -1.0, 0.0], color=green),
        ],
        "AnnularSector": [
            default(g.AnnularSector),
            kw(
                g.AnnularSector,
                "shifted",
                inner_radius=0.5,
                outer_radius=1.5,
                start_angle=PI / 2.0,
                angle=PI,
                arc_center=[1.0, 0.0, 0.0],
                fill_color=red,
            ),
        ],
        "Sector": [
            default(g.Sector),
            kw(g.Sector, "shifted", radius=1.5, start_angle=PI / 6.0, angle=PI / 2.0, arc_center=[0.0, 1.0, 0.0]),
        ],
        "Annulus": [
            default(g.Annulus),
            kw(
                g.Annulus,
                "shifted",
                inner_radius=0.4,
                outer_radius=1.2,
                center=[1.0, -1.0, 0.0],
                fill_color=blue,
                stroke_width=2.0,
            ),
        ],
        "Line": [
            default(g.Line),
            kw(
                g.Line,
                "arc",
                positional=([0.0, 0.0, 0.0], [2.0, 1.0, 0.5]),
                buff=0.1,
                path_arc=PI / 4.0,
                color=blue,
            ),
            kw(g.Line, "end_2d", positional=([-1.0, 0.0, 0.0], [2.0, 1.0])),
        ],
        "DashedLine": [
            default(g.DashedLine),
            kw(
                g.DashedLine,
                "longer",
                positional=([-2.0, -1.0, 0.0], [2.0, 1.0, 0.0]),
                dash_length=0.2,
                positive_space_ratio=0.75,
                color=red,
            ),
        ],
        "TangentLine": [
            attempt("default", lambda: g.TangentLine(), {}, "vmob and alpha are required"),
            attempt(
                "on_circle",
                lambda: g.TangentLine(
                    g.Circle(radius=2.0),
                    alpha=0.25,
                    length=3.0,
                    color=blue,
                ),
                {
                    "alpha": 0.25,
                    "color": blue,
                    "length": 3.0,
                    "vmob": "Circle",
                    "vmob_radius": 2.0,
                },
            ),
        ],
        "Elbow": [
            default(g.Elbow),
            kw(g.Elbow, "rotated", width=0.5, angle=PI / 6.0, color=yellow),
        ],
        "StrokeArrow": [
            attempt("default", lambda: g.StrokeArrow(), {}, "start and end are required"),
            kw(g.StrokeArrow, "required_only", positional=([-1.0, 0.0, 0.0], [2.0, 1.0, 0.0])),
            kw(
                g.StrokeArrow,
                "arced",
                positional=([-2.0, 0.0, 0.0], [2.0, 0.0, 0.0]),
                path_arc=PI / 6.0,
                stroke_width=8.0,
            ),
        ],
        "Arrow": [
            default(
                g.Arrow,
                "Arrow's default end is LEFT, the same as start. Length is floored at 1e-8.",
            ),
            kw(g.Arrow, "left_to_right", positional=([-1.0, 0.0, 0.0], [1.0, 0.0, 0.0])),
            kw(
                g.Arrow,
                "curved",
                positional=([-2.0, 0.0, 0.0], [2.0, 0.0, 0.0]),
                path_arc=PI / 4.0,
                thickness=5.0,
                buff=0.1,
            ),
        ],
        "Vector": [
            default(g.Vector),
            kw(g.Vector, "direction_2d", direction=[1.0, 2.0], thickness=4.0),
        ],
        "CubicBezier": [
            attempt("default", lambda: g.CubicBezier(), {}, "four control points are required"),
            kw(
                g.CubicBezier,
                "required_only",
                positional=([0.0, 0.0, 0.0], [1.0, 0.1, 0.0], [2.0, 0.1, 0.0], [3.0, 0.0, 0.0]),
                note="Stored points are the quadratic approximation, not the four cubic controls.",
            ),
            kw(
                g.CubicBezier,
                "simple_approx",
                positional=([0.0, 0.0, 0.0], [1.0, 0.1, 0.0], [2.0, 0.1, 0.0], [3.0, 0.0, 0.0]),
                use_simple_quadratic_approx=True,
                note="Same controls as required_only. The angle is under 45 degrees, so this flag takes the intersection shortcut.",
            ),
        ],
        "Polygon": [
            attempt("default", lambda: g.Polygon(), {}, "at least one vertex is required"),
            kw(g.Polygon, "triangle", positional=([-1.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.5, 0.0])),
            kw(
                g.Polygon,
                "quad",
                positional=([-1.0, -0.5, 0.0], [1.0, -0.5, 0.0], [1.2, 0.8, 0.0], [-0.8, 1.0, 0.0]),
                color=green,
            ),
        ],
        "Polyline": [
            attempt("default", lambda: g.Polyline(), {}, "at least one vertex is required"),
            kw(g.Polyline, "open", positional=([-1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [1.0, 0.0, 0.0])),
            kw(
                g.Polyline,
                "colored",
                positional=([0.0, 0.0, 0.0], [1.0, 0.5, 0.0], [1.5, -0.5, 0.25], [2.0, 0.0, 0.0]),
                color=blue,
            ),
        ],
        "RegularPolygon": [
            default(g.RegularPolygon),
            kw(g.RegularPolygon, "pentagon", n=5, radius=1.5, start_angle=30.0 * TAU / 360.0),
        ],
        "Triangle": [
            default(g.Triangle),
            kw(g.Triangle, "rotated", radius=2.0, start_angle=PI / 2.0, color=blue),
        ],
        "ArrowTip": [
            default(g.ArrowTip),
            kw(g.ArrowTip, "inner_smooth", tip_style=1, length=0.5, width=0.4, angle=PI / 2.0),
            kw(g.ArrowTip, "dot_style", tip_style=2, length=0.5, width=0.4),
        ],
        "Rectangle": [
            default(g.Rectangle),
            kw(g.Rectangle, "colored", width=3.0, height=1.0, color=red),
        ],
        "Square": [
            default(g.Square),
            kw(g.Square, "small", side_length=1.25, color=green),
        ],
        "RoundedRectangle": [
            default(g.RoundedRectangle),
            kw(g.RoundedRectangle, "tight_corners", width=3.0, height=1.5, corner_radius=0.2, color=blue),
        ],
    }

    found = [
        name
        for name, obj in inspect.getmembers(g, inspect.isclass)
        if obj.__module__ == g.__name__
    ]
    missing = sorted(set(found) - set(specs))
    extra = sorted(set(specs) - set(found))
    if missing or extra:
        raise RuntimeError(f"geometry coverage missing={missing} extra={extra}")

    documents = {}
    for name in found:
        cls = getattr(g, name)
        cases = specs[name]
        if not any("error" not in case for case in cases):
            raise RuntimeError(f"{name} produced no successful instance")
        documents[snake(name)] = {
            "cases": cases,
            "kind": "geometry",
            "name": name,
            "notes": [
                "points, stroke_rgba, stroke_width, subpath_range, fill_rgba and fill_rgba_end are float() of the float32 values stored on the mobject.",
                "stroke_width is one float per point, in point order. It is not always constant.",
                "parts are direct submobjects, in order, with the same fields. A DashedLine root has no points; the dashes are the parts.",
                "subpath_range is uploaded with the point records. A null curve is a handle sitting on the previous anchor.",
            ],
            "number_dtype": "float32",
            "source": source_of(cls),
        }
    return documents
