# 004. Animations

Date: 2026-12-31. Status: binding for the header and the escape hatch. PLAN.md section 2.5.

## Binding

PLAN.md section 2.5:

> `Anim` is one enum with a shared header struct (`run_time`, `rate`, `lag_ratio`, `remover`, `time_span`). The 79 Python classes map to about 30 variants plus constructor functions that build compositions of them.
>
> `begin`, `interpolate`, `finish` and `clean_up` are `match` functions over the enum, one file per family of variants.
>
> `Anim.Custom { f: fn(mut World, MobId, Args, f64), args }` is the escape hatch.

WP-02 freezes `Header`, `Rate`, `PathFn`, and a two-variant `Anim`. `begin`, `interpolate`, and `finish` fail `Todo`. Rate functions and paths are not ported.

The frozen escape hatch is not that sketch. A stored `fn` cannot `fail`, so `Custom` is:

`Custom { header: Header, f: fn(mut World, MobId, f64) -> Result<(), manim.Error> }`

`Hold` is a placeholder so the enum is not a single variant. It is not a Python class. `PathFn` is frozen beside the enum for later transform variants. It is not a field of `Custom`.

## Rejected

Porting the 79 classes, the rate functions, or the path functions in this package. A stored anim function that `fail`s. Changing `Custom` in a later package without the supervisor.

## Open

WP-30 adds variants through the supervisor and must not change `Custom`. `clean_up` is named in the plan and is not frozen here. Adding it is allowed. Changing `begin`, `interpolate`, or `finish` is not.
