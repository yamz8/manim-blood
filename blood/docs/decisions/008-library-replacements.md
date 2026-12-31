# 008. Library replacements

Date: 2026-12-31. Status: binding as the replacement table. PLAN.md section 2.9. This package uses only `math` and `cli`.

## Binding

PLAN.md section 2.9 stands. This package depends on `math` for `math.DVec3` and `math.Vec3`. `cli` is the standard library, used only as `@derive(cli.Command)`. No other dependency. No FFI.

| Python | Replacement |
|---|---|
| numpy | flat `Vec<f32>` records and hand-written loops; no general array library |
| scipy `Rotation` | `math.Quat`, "zxz" checked against fixtures later |
| scipy `solve_banded`, `solve`, `solve_ivp` | solvers written here, later |
| scipy `linear_sum_assignment`, `cdist` | not needed (section 2.7) |
| fontTools cu2qu | port of the fallback in `utils/bezier.py` |
| svgelements | `svg` + `xml` and our walker |
| manimpango, pygments | `text.font` and our layout; `syntax` for `Code` |
| Pillow | `image` |
| PyAV, pydub | an `ffmpeg` subprocess |
| colour, matplotlib colormaps | `color`, a named-color table, embedded colormap tables |
| isosurfaces, trimesh, pywavefront | tier 5 |
| skia-pathops | not available; boolean ops stay in tier 5 pending a decision |
| pyyaml, addict, diskcache, appdirs | `config`, a file cache keyed by content hash |
| tqdm, rich | a progress line on stderr through `std.sys.Stdio` |
| IPython, pyperclip | not ported |

`Rgba` in this package is local, not `color`. See decision 005.

## Rejected

Adding those packages in WP-02. A general array library in place of the flat records. NumPy as a dependency.

## Open

Boolean ops stay blocked on a path-ops decision. The solvers, the font stack, and config are later packages. WP-15 owns config.
