# 009. Naming

Date: 2026-12-31. Status: binding. PLAN.md section 2.10.

## Binding

PLAN.md section 2.10:

> Blood style: no stutter, `Options` and `Error` names, `as_`/`to_`/`into_`/`from_` prefixes (`blood guide naming`). Python names are kept where they are the user's vocabulary (`next_to`, `set_color`, `c2p`, `FadeIn` as `anim.fade_in`). A table mapping every Python public name to its Blood name, or to "dropped" with a reason, is maintained in `docs/api-map.md` and is part of every work package's deliverable.

Public paths, confirmed with `blood map` after `blood check`:

- `manim.Error`
- `manim.scene` and `manim.run`
- `manim.world.World`
- `manim.anim.Anim`
- `manim.render.Draw`
- `manim.scene.Scene`
- `manim.scene.Options`

The error is one package enum, `manim.Error`, not a per-module error. Options is `manim.scene.Options`. Copying is `duplicate`, because Blood reserves `copy` and `clone` as method names.

## Rejected

A second naming scheme. Nested namespaces produced the paths above, so none was invented. Stutter such as `manim.world.WorldError`. A per-module error enum. Method names `copy` and `clone`.

## Open

`api-map.md` lists what this package freezes. Dropped Python names that are not implemented yet are not required here. Later packages add their rows. They do not rename a frozen path.
