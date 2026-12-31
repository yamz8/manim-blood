"""Fixed sample grid for the reference dumper.

Not randomized. The angles ``0``, ``pi/2``, ``pi`` and the alphas
``0, 0.25, 0.5, 0.75, 1`` are the grid named in WP-01. Extra angles
are fixed constants, used only by cases whose labels name them.
"""

from __future__ import annotations

import math


PI = math.pi
TAU = 2.0 * math.pi
DEG = TAU / 360.0

ALPHAS = (0.0, 0.25, 0.5, 0.75, 1.0)
ANGLES = (0.0, PI / 2.0, PI)
# Fixed extras. Not a random sample.
EXTRA_ANGLES = (PI / 4.0, -PI / 2.0)

ZERO3 = (0.0, 0.0, 0.0)
UNIT_X = (1.0, 0.0, 0.0)
UNIT_Y = (0.0, 1.0, 0.0)
UNIT_Z = (0.0, 0.0, 1.0)
NEG_X = (-1.0, 0.0, 0.0)
NEG_Z = (0.0, 0.0, -1.0)
V123 = (1.0, 2.0, 3.0)
VNEG = (-1.0, 0.5, -2.0)
VXY = (3.0, 4.0, 0.0)  # 3-4-5 in the xy plane

VECTORS3 = (
    ("zero", ZERO3),
    ("unit_x", UNIT_X),
    ("unit_y", UNIT_Y),
    ("unit_z", UNIT_Z),
    ("v123", V123),
    ("vneg", VNEG),
    ("vxy_345", VXY),
)

ZERO2 = (0.0, 0.0)
UNIT_X2 = (1.0, 0.0)
UNIT_Y2 = (0.0, 1.0)
V12 = (1.0, 2.0)
VNEG2 = (-0.5, 0.75)

VECTORS2 = (
    ("zero", ZERO2),
    ("unit_x", UNIT_X2),
    ("unit_y", UNIT_Y2),
    ("v12", V12),
    ("vneg", VNEG2),
)

# Hex strings from manimlib/default_config.yml. Passed through as strings so a
# custom_config.yml cannot rename them out from under the fixture.
NAMED_COLORS = {
    "BLACK": "#000000",
    "BLUE": "#58C4DD",
    "BLUE_E": "#1C758A",
    "GREEN": "#83C167",
    "GREY_A": "#DDDDDD",
    "GREY_B": "#BBBBBB",
    "GREY_C": "#888888",
    "RED": "#FC6255",
    "WHITE": "#FFFFFF",
    "YELLOW": "#FFFF00",
}


def named_angles():
    pairs = [("0", 0.0), ("pi/2", PI / 2.0), ("pi", PI)]
    pairs.append(("pi/4", PI / 4.0))
    pairs.append(("-pi/2", -PI / 2.0))
    return pairs


def grid_document():
    return {
        "alphas": list(ALPHAS),
        "angles": {"0": 0.0, "pi/2": PI / 2.0, "pi": PI},
        "extra_angles": {
            "-pi/2": -PI / 2.0,
            "pi/4": PI / 4.0,
            "tau": TAU,
        },
        "deg": DEG,
        "named_colors": dict(NAMED_COLORS),
        "note": (
            "Fixed inputs, not a random sample. Extra angles appear only in "
            "cases whose labels name them. Vectors are passed to Python as "
            "float64 ndarrays."
        ),
        "vectors2": {name: list(vec) for name, vec in VECTORS2},
        "vectors3": {name: list(vec) for name, vec in VECTORS3},
    }
