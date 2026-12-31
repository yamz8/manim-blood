# 005. Numbers

Date: 2026-12-31. Status: binding. PLAN.md section 2.6.

## Binding

PLAN.md section 2.6:

> Records are `f32`, as in the source. Geometry helpers compute in `f64` and narrow on write, as in the source. `ValueTracker` values are `f64`. Vectors use the `math` package (`Vec3`, `DVec3`, `Mat4`, `Quat`); scipy's `Rotation` is replaced by `math.Quat` with the "zxz" Euler convention checked against fixtures.

Frozen signatures use `math.DVec3`, not a local vector. `Mob.records` is `Vec<f32>`. `Draw.draw_records` takes `Vec<f32>` records and `Vec<u8>` uniform bytes. The mob's own uniform block stays `Vec<f32>` until WP-03 names the layout.

`Rgba` is a local `{ r, g, b, a: f32 }`, not the `color` package. WP-12 may replace it through the supervisor.

## Rejected

A local `Vec3` or `DVec3`. The `color` package in this scaffold. Hand-rolled quaternion math.

## Open

The "zxz" Euler convention is checked against fixtures later, not here. Named colors, gradients, and colormaps are WP-12. Replacing `Rgba` in `set_color` is a supervisor change, not a silent edit.
