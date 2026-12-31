# Reference fixtures

JSON fixtures from the Python reference, and the no-text frames captured in SP-5.
Blood code that reads them is not in this package.

## Regenerate

From the repo root, with no `custom_config.yml` in that directory:

```
$HOME/.cache/manim-blood/py/bin/python blood/tools/ref/dump.py
```

The script takes no arguments. Run it as a file, not `python -c`: a `python -c`
import from a checkout puts that checkout on `sys.path` ahead of the editable
install. The script clears `sys.argv` before importing manimlib, because manim
parses the command line on import. It refuses to run if `custom_config.yml` is
in the working directory, because manim would merge that file into the defaults.

The command rewrites `blood/fixtures/math/*.json`, `blood/fixtures/geometry/*.json`
and `blood/fixtures/schema.json`. It copies the 14 captured frames from
`$HOME/.cache/manim-blood/refs` into `blood/fixtures/refs/` and rewrites
`MANIFEST.txt`. It does not re-render. Do not recapture the set unless a file
in that cache is missing. `render/lossless.yml` in the cache is harness config,
not a frame, and is not copied.

Interpreter: `$HOME/.cache/manim-blood/py/bin/python`. Do not point wgpu-py at
`$HOME/.local/wgpu-native`.

## Sample grid

Fixed, not randomized. Documented again in `blood/fixtures/schema.json`.

- Vectors, including zero and a unit vector: `(0,0,0)`, `(1,0,0)`, `(0,1,0)`,
  `(0,0,1)`, `(1,2,3)`, `(-1, 0.5, -2)`, `(3,4,0)`, plus 2d `(0,0)`, `(1,0)`,
  `(0,1)`, `(1,2)`, `(-0.5, 0.75)`.
- Angles: `0`, `pi/2`, `pi`. Extra fixed angles, only where a case label names
  them: `pi/4`, `-pi/2`, `tau`.
- Alphas: `0`, `0.25`, `0.5`, `0.75`, `1`. `integer_interpolate` also has the
  docstring sample `0.46` and the out-of-range edges `1.5` and `-0.1`.

Vector inputs are passed as float64 ndarrays. Math results keep the dtype the
function returned. Geometry points are `float()` of the float32 array stored on
the mobject, not a higher-precision recomputation.

## Tolerance

Same-renderer, same-GPU noise measured in SP-5 is 0 (Fills recaptured
byte-identical, sha256 `bb90b4664cb588baed71c8a9e465dfd59f8c13147161deb7cb1fb9588ae62a14`).
That is not a cross-driver tolerance.

Blood tests compare data fixtures within `1e-5` (f32) and `1e-9` (f64), from
PLAN.md section 4.

Pixel tolerance for a Blood render against these frames is unset until a second
driver is measured. Do not invent a number.

Text and TeX scenes were not captured. `latex` is not installed. Do not install it.

## Reference frames

Quality `l` is 854x480. Stills are RGBA PNG. Videos are the SP-5 lossless config
(`libx264rgb`, `rgb24`, `crf 0`).

Copied, the 14 no-text scenes SP-5 captured:

| Scene | Kind |
|---|---|
| Fills, Strokes, ClippedInThree, Surfaces, TransparentSurfaces, DotsAndVectors, ByCode, DrawnTogether | still |
| AnimShapes | video, 15 frames, 0.500 s |
| AnimSorted | video, 9 frames, 0.300 s |
| TexturedAndImages, Videos, Filtering | still, generated checker image or video |
| VideoPlayback | video, 30 frames, 1.000 s |

Not captured. `PartialDraws`, `TextAndTex`, `ClipPlanes`, `FixedInFrame`,
`Zoomed`, `AnimWrite`, `AnimTransform`, `AnimTextTransform` need TeX.
`AnimCamera` and `AnimUpdaters` (`DecimalNumber`) need `Text` only. Example
scenes were not run. `NumberPlane` in `DotsAndVectors` does not construct text:
`include_numbers` defaults to false.

The capture command, if a cached file is missing, is the one in
`blood/docs/spikes/SP-5.md`. It is not part of regeneration:

```
PATH="$HOME/.cache/manim-blood/py/bin:$PATH" \
  python tests/render_compare.py capture \
  --refs $HOME/.cache/manim-blood/refs --quality l \
  --only Fills Strokes ClippedInThree Surfaces TransparentSurfaces \
         DotsAndVectors ByCode DrawnTogether
```

Then the same command with `--only AnimShapes AnimSorted`, then
`--only TexturedAndImages Videos Filtering VideoPlayback`.

## What the JSON is

`blood/fixtures/schema.json` is the field list. Math is one file per module
(`space_ops`, `bezier`, `rate_functions`, `color`). Geometry is one file per
concrete class in `manimlib/mobject/geometry.py`. A constructor that cannot be
called with no arguments has an error case and a working case. Nothing that
calls `Tex` or `Text` is constructed. `random_color` and `random_bright_color`
are skipped because they are not deterministic.

`parts` on a geometry case are the direct submobjects. A `DashedLine` root has
no points; the dashes are the parts. Curved-arrow tips are parts too.

Animation-alpha dumps are not produced here. When WP-30 adds them, use this
same encoding: kind `animation`, one geometry snapshot per alpha in
`0, 0.25, 0.5, 0.75, 1`. Do not invent a second numeric encoding.
