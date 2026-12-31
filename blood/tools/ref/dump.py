"""Dump reference fixtures from the Python build.

Run from the repo root, as a file, with the venv interpreter. See README.md.
The script takes no arguments. manim parses sys.argv on import, so this clears
it before that import.
"""

from __future__ import annotations

import hashlib
import os
import sys
import warnings
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = ROOT / "blood" / "fixtures"
FRAMES = (
    "AnimShapes.mp4",
    "AnimSorted.mp4",
    "ByCode.png",
    "ClippedInThree.png",
    "DotsAndVectors.png",
    "DrawnTogether.png",
    "Fills.png",
    "Filtering.png",
    "Strokes.png",
    "Surfaces.png",
    "TexturedAndImages.png",
    "TransparentSurfaces.png",
    "VideoPlayback.mp4",
    "Videos.png",
)
FILLS_SHA256 = "bb90b4664cb588baed71c8a9e465dfd59f8c13147161deb7cb1fb9588ae62a14"

COPIED = (
    "Fills",
    "Strokes",
    "ClippedInThree",
    "Surfaces",
    "TransparentSurfaces",
    "DotsAndVectors",
    "ByCode",
    "DrawnTogether",
    "AnimShapes",
    "AnimSorted",
    "TexturedAndImages",
    "Videos",
    "Filtering",
    "VideoPlayback",
)
SKIPPED_TEX = (
    "PartialDraws",
    "TextAndTex",
    "ClipPlanes",
    "FixedInFrame",
    "Zoomed",
    "AnimWrite",
    "AnimTransform",
    "AnimTextTransform",
)
SKIPPED_TEXT = ("AnimCamera", "AnimUpdaters")


def schema_document():
    from grid import grid_document

    return {
        "comparison": {
            "data_fixture_abs_tol": {"f32": 1e-5, "f64": 1e-9},
            "pixel_tolerance": None,
            "pixel_tolerance_note": (
                "Unset until a second driver is measured. Do not invent a number. "
                "See blood/tools/ref/README.md."
            ),
            "same_renderer_same_gpu_noise": {
                "fills_sha256": FILLS_SHA256,
                "note": (
                    "SP-5. Fills recaptured byte-identical on this GPU. "
                    "Not a cross-driver tolerance."
                ),
                "value": 0,
            },
        },
        "encoding": {
            "bool": "JSON true or false",
            "color_result": {"hex": "#RRGGBB", "rgb": "three JSON numbers"},
            "complex": {"im": "JSON number", "re": "JSON number"},
            "float": "JSON number, never a string",
            "geometry_points": (
                "list of [x, y, z] from data['point']. Each component is float() "
                "of the stored float32, not a higher-precision recomputation."
            ),
            "int": "JSON integer, including uint8 channels",
            "vector_input": "list of numbers, passed into Python as a float64 ndarray",
        },
        "geometry": {
            "case": {
                "error": "exception name, if the constructor failed",
                "fill_rgba": "four floats from the uniform block",
                "fill_rgba_end": "four floats from the uniform block",
                "options": "arguments passed in. positional holds required positionals.",
                "parts": "direct submobjects, same fields, recursive",
                "point_count": "len(points)",
                "points": "float32 point column",
                "stroke_rgba": "one [r, g, b, a] per point",
                "stroke_width": "one float per point, not always constant",
                "subpath_range": "one [back, on] per point. Uploaded with the records.",
            },
            "file": "blood/fixtures/geometry/<snake_case_class>.json",
            "kind": "geometry",
        },
        "math": {
            "case": {
                "args": "object of inputs",
                "error": "exception name, or non_finite",
                "label": "stable name of the sample",
                "result": "output, omitted when error is set",
            },
            "file": "blood/fixtures/math/<module>.json",
            "kind": "math",
        },
        "reference_frames": {
            "copied": list(COPIED),
            "fills_sha256": FILLS_SHA256,
            "manifest": "blood/fixtures/refs/MANIFEST.txt",
            "quality": "l",
            "resolution": [854, 480],
            "skipped_text": list(SKIPPED_TEXT),
            "skipped_tex": list(SKIPPED_TEX),
            "stills": "RGBA PNG",
            "videos": {"codec": "libx264rgb", "crf": 0, "pixel_format": "rgb24"},
        },
        "sample_grid": grid_document(),
    }


def copy_frames() -> None:
    cache = Path.home() / ".cache" / "manim-blood" / "refs"
    dest = FIXTURES / "refs"
    dest.mkdir(parents=True, exist_ok=True)
    lines = []
    for name in FRAMES:
        source = cache / name
        if not source.is_file():
            raise SystemExit(f"missing reference frame in the SP-5 cache: {name}")
        data = source.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        if name == "Fills.png" and digest != FILLS_SHA256:
            raise SystemExit(f"Fills.png sha256 {digest} != {FILLS_SHA256}")
        (dest / name).write_bytes(data)
        lines.append(f"{digest}  {len(data)}  {name}")
    text = "\n".join(lines) + "\n"
    if "/home/" in text:
        raise SystemExit("manifest would contain an absolute path")
    (dest / "MANIFEST.txt").write_text(text)
    print(f"copied {len(FRAMES)} reference frames")
    print(f"Fills.png sha256 {FILLS_SHA256} matches SP-5")


def _walk_geometry(case, check):
    if "error" in case:
        return
    check(case["points"], case["point_count"])
    if len(case["points"]) != case["point_count"]:
        raise RuntimeError("point_count does not match points")
    for point in case["points"]:
        if len(point) != 3:
            raise RuntimeError("point is not a triple")
    if len(case["stroke_width"]) != case["point_count"]:
        raise RuntimeError("stroke_width length does not match points")
    if len(case["stroke_rgba"]) != case["point_count"]:
        raise RuntimeError("stroke_rgba length does not match points")
    for part in case["parts"]:
        _walk_geometry(part, check)


def verify(paths: list[Path], originals: dict) -> None:
    from encode import load_json
    import numpy as np

    for path in paths:
        loaded = load_json(path)
        text = path.read_text()
        if "/home/" in text or str(Path.home()) in text:
            raise RuntimeError(f"{path.name} contains an absolute path")
        kind = loaded.get("kind")
        if kind not in ("math", "geometry"):
            continue
        if kind == "geometry":
            original = originals[path.name]
            for case, source in zip(loaded["cases"], original["cases"]):
                _walk_geometry(case, lambda points, count: None)
                if "error" in case:
                    continue
                back = np.array(case["points"], dtype=np.float32)
                again = np.array(source["points"], dtype=np.float32)
                if not np.array_equal(back, again):
                    raise RuntimeError(f"{path.name} float32 points did not survive JSON")
    print(f"json reload ok ({len(paths)} files)")


def observe(math_docs, geom_docs) -> None:
    import numpy as np
    from manimlib.mobject.geometry import Circle
    from manimlib.utils.bezier import quadratic_bezier_points_for_arc
    from manimlib.utils.space_ops import rotation_about_z, rotation_matrix

    circle = Circle()
    stored = np.array(circle.data["point"], dtype=np.float64)
    raw = quadratic_bezier_points_for_arc(2.0 * np.pi, 16)
    narrowing = float(np.max(np.abs(stored - raw)))
    about_z = rotation_about_z(np.pi / 2.0)
    via_scipy = rotation_matrix(np.pi / 2.0, np.array([0.0, 0.0, 1.0]))
    matrix_gap = float(np.max(np.abs(about_z - via_scipy)))
    arrow = next(case for case in geom_docs["arrow"]["cases"] if case["label"] == "default")
    stroke = next(case for case in geom_docs["stroke_arrow"]["cases"] if case["label"] == "required_only")
    dashed = next(case for case in geom_docs["dashed_line"]["cases"] if case["label"] == "default")
    widths = sorted(set(stroke["stroke_width"]))
    print(f"circle vs raw arc helper max abs diff {narrowing:.3e}")
    print(f"rotation_about_z vs rotation_matrix about z, pi/2, max abs diff {matrix_gap:.3e}")
    print(f"arrow default point_count {arrow['point_count']} note: {arrow.get('note', '')}")
    print(f"stroke_arrow widths {widths}")
    print(f"dashed_line default root points {dashed['point_count']} parts {len(dashed['parts'])}")


def main() -> None:
    warnings.filterwarnings("ignore", category=SyntaxWarning)
    warnings.filterwarnings("ignore", category=ResourceWarning)
    if (Path.cwd() / "custom_config.yml").exists():
        raise SystemExit("refusing to dump: custom_config.yml in the working directory would change defaults")
    sys.argv = [sys.argv[0]]

    from encode import write_json
    from geometry_dump import build_geometry
    from math_dump import build_math

    math_docs = build_math()
    geom_docs = build_geometry()
    written = []
    for name, document in math_docs.items():
        path = FIXTURES / "math" / f"{name}.json"
        write_json(path, document)
        written.append(path)
        n_cases = sum(len(item["cases"]) for item in document["functions"])
        print(f"wrote {path.relative_to(ROOT)} ({len(document['functions'])} functions, {n_cases} cases)")
    for name, document in geom_docs.items():
        path = FIXTURES / "geometry" / f"{name}.json"
        write_json(path, document)
        written.append(path)
        print(f"wrote {path.relative_to(ROOT)} ({len(document['cases'])} cases)")
    schema_path = FIXTURES / "schema.json"
    write_json(schema_path, schema_document())
    written.append(schema_path)
    print(f"wrote {schema_path.relative_to(ROOT)}")
    verify(written, {f"{name}.json": document for name, document in geom_docs.items()})
    copy_frames()
    observe(math_docs, geom_docs)
    math_functions = sum(len(document["functions"]) for document in math_docs.values())
    print(f"math functions {math_functions}")
    print(f"geometry constructors {len(geom_docs)}")
    print(f"reference frames {len(FRAMES)}")


if __name__ == "__main__":
    main()
