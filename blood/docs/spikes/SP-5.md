# SP-5: the Python reference runs here

The Python reference runs on this machine. Python 3.14 needed no pin. Every no-text scene in `tests/scenes.py` captured at `--quality l`, including the two no-text videos and the four scenes that build their own image or video assets. Nothing failed among the scenes that were in scope.

## Install

Python 3.14.10, the system interpreter. uv 0.14.0. Venv at `$HOME/.cache/manim-blood/py`, not in the repo.

```
uv venv --python 3.14 $HOME/.cache/manim-blood/py
uv pip install --python $HOME/.cache/manim-blood/py/bin/python -e .
uv pip install --python $HOME/.cache/manim-blood/py/bin/python av
```

`uv pip install -e .` follows `setup.cfg` and does not install `av`. `av` is in `requirements.txt`, and `manimlib/__init__.py` imports `video_mobject`, which imports `av` at startup, so the package does not import without it. `av==19.1.0` is a wheel. No compile, no missing system library.

Everything else in `setup.cfg` installed as a 3.14 wheel, including `manimpango==0.7.1`, `skia-pathops==0.9.2`, `glfw==2.11.1`, `wgpu==0.33.0`, `numpy==2.6.0`, `scipy==1.18.1`, `Pillow==13.0.0`, and `ipython==9.19.1`. IPython is not optional for the harness: `manimgl` is `manimlib.__main__:main`, which imports `KillEmbedded` at import time. Pango and cairo were already on the machine; the manimpango wheel loaded against them. No system package was installed.

`pydub==0.25.1` prints `SyntaxWarning`s for invalid escape sequences under 3.14. The import succeeds. It does not affect capture.

## wgpu

wgpu-py 0.33.0 loads its own bundled `libwgpu_native-release.so`. `wgpuGetVersion` is `(29, 0, 1, 1)`. That is the same version string as `$HOME/.local/wgpu-native`, and a different file. The Python build was not pointed at that tree.

`wgpu.gpu.request_adapter_sync(power_preference="high-performance")` returns Intel HD Graphics 520 (SKL GT2), integrated, via Vulkan, Mesa 26.3.3. An OpenGL adapter for the same GPU is also enumerated and was not selected. No software Vulkan ICD was needed.

## Display

A display is not required for file output. `-w` sets `show_in_window` false, so no glfw window is created. `DISPLAY` was unset for the captures. Repeating `Fills` and `AnimShapes` with both `DISPLAY` and `WAYLAND_DISPLAY` unset produced files byte-identical to the harness captures. Later renders can stay headless on this Vulkan ICD.

Do not run `python -c 'import manimlib'` from another checkout of this repo. `python -c` puts the cwd on `sys.path`, and that tree wins over the editable install. The harness is safe if `manimgl` comes from the venv: the subprocess is a script, so its `sys.path[0]` is the venv `bin` directory, not the cwd.

## Capture

Refs are in `$HOME/.cache/manim-blood/refs`. Not committed. Quality `l` is 854x480. Stills are RGBA PNG. Videos are the harness lossless config (`libx264rgb`, `rgb24`, `crf 0`); ffprobe reports `h264` / `gbrp`.

```
PATH="$HOME/.cache/manim-blood/py/bin:$PATH" \
  python tests/render_compare.py capture \
  --refs $HOME/.cache/manim-blood/refs --quality l \
  --only Fills Strokes ClippedInThree Surfaces TransparentSurfaces \
         DotsAndVectors ByCode DrawnTogether
```

The same command with `--only AnimShapes AnimSorted`, then `--only TexturedAndImages Videos Filtering VideoPlayback`. The asset scenes write a checker PNG and a qtrle `.mov` under `tests/assets/` (gitignored). Nothing was downloaded except the Python packages.

Captured, 14 of 14 attempted:

| Scene | Kind | Notes |
|---|---|---|
| Fills, Strokes, ClippedInThree, Surfaces, TransparentSurfaces, DotsAndVectors, ByCode, DrawnTogether | still | no text, no assets |
| AnimShapes | video | 15 frames, 0.500 s |
| AnimSorted | video | 9 frames, 0.300 s |
| TexturedAndImages, Videos, Filtering | still | generated checker image or video |
| VideoPlayback | video | 30 frames, 1.000 s |

Not captured, because they construct `Text` or `Tex`. `NumberPlane` in `DotsAndVectors` does not: `include_numbers` defaults to false.

`PartialDraws`, `TextAndTex`, `ClipPlanes`, `FixedInFrame`, `Zoomed`, `AnimWrite`, `AnimTransform`, `AnimTextTransform` need TeX. `AnimCamera` and `AnimUpdaters` (`DecimalNumber`) need `Text` only. Example scenes were not run. One probe, not a capture:

```
$ manimgl tests/scenes.py TextAndTex -w -s -l ...
FileNotFoundError: [Errno 2] No such file or directory: 'latex'
```

It dies in `latex_to_svg` before a frame. `Text("fixed")` does construct: manimpango writes an SVG, and a missing Consolas does not by itself stop that call. That is not a rendered frame, and text scenes were not captured.

Harness output, trimmed:

```
  Fills                        captured
  Strokes                      captured
  ClippedInThree               captured
  Surfaces                     captured
  TransparentSurfaces          captured
  DotsAndVectors               captured
  ByCode                       captured
  DrawnTogether                captured
  AnimShapes                   captured  stable
  AnimSorted                   captured  stable
  TexturedAndImages            captured
  Videos                       captured
  VideoPlayback                captured
  Filtering                    captured
```

## Run-to-run difference

Measured, not chosen. On this GPU, this wgpu-native, and this process, the difference is 0.

`--twice` (decoded RGB, per-channel max) reported `stable` for Fills, Surfaces, TransparentSurfaces, DrawnTogether, AnimShapes, and AnimSorted. The harness treats `max == 0` as stable.

Independent of the harness, with `DISPLAY` and `WAYLAND_DISPLAY` unset:

- Two `Fills.png` files and the harness file share one sha256. RGBA max difference 0, on 0 pixels. Alpha is 255 everywhere on that still.
- Two `AnimShapes.mp4` files and the harness file share one sha256 (47040 bytes). 15 frames, pixel max 0, on 0 pixels.

That 0 is the same-renderer noise floor here. It is not a cross-driver tolerance. WP-01 still has to measure driver-to-driver noise; this spike did not.

## What WP-01 and WP-23 should know

- File output does not need a window, a `DISPLAY`, or a Wayland socket. The adapter call in `Gpu.__init__` is enough, and it selects Vulkan over the OpenGL adapter on this Intel ICD.
- The wheel's wgpu-native is already v29.0.1.1. Do not repoint it at `$HOME/.local/wgpu-native` unless the bytes are checked.
- `av` must be installed even for scenes that never show a video.
- HD Graphics 520 rendered the stencil fills, 3D surfaces, transparent sort, and video textures in these scenes. No feature fallback showed up.
- The harness compares frames after `Image.convert("RGB")`, which drops alpha. The file-byte check above is stronger, and it held for the one still and the one video that were hashed.
