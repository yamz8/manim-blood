# 001. Arena API after SP-2

Date: 2026-12-31. Status: binding. Supersedes the sketches in PLAN.md sections 2.2 to 2.4 where they disagree with this file. Those sections have been amended to match.

SP-2 (`blood/spikes/sp-2-arena`, finding `blood/docs/spikes/SP-2.md`) implemented `World` with generational handles, multi-parent groups, a family cache, `duplicate`, `become`, and one `Custom` updater. The supervisor reran `blood test` (10 passed, cache-valid), `blood check`, and `blood lint` (0 findings). The arena holds. Three sketches in the original plan do not typecheck, and one sentinel is wrong. Confirmed on Blood 0.0.28, not taken from the worker's report alone:

- `World.copy` is rejected: `reserved_copy`, the language reserves `copy` and `clone` as method names. The compiler's other suggestion, `to_copy`, is worse. The operation is `duplicate`.
- A stored `fn(T) -> R` cannot `fail`, capture, or `need` (`second_class_closure`). An updater that calls `w.shift` must return `Result<(), Error>`. Swallowing `Err` hides `Stale`.
- A struct field cannot be marked `mut`. `w.animate(id) { mut t => t.shift(UP) }` cannot reach `World`. An inline closure parameter `(mut World, MobId) -> () fails E` can capture, can fail, and typechecks.

## Binding

1. Copying a mobject is `w.duplicate(id)`. It is not added to the original's parents. Copied children have the copy as their only parent. Updater arg ids, and ids inside `Mob.extra`, that sit in the copied family are remapped by family index. Ids outside that family stay. A handle struct the caller kept is stale unless the caller remaps it.
2. Every `World` method that takes a `MobId` fails `{ Error }`. `Stale` never reads another mobject. Slot 0 is a live slot. An absent id is `Option<MobId>` or `MobId.none` (`index: u32.MAX`), never a zero handle.
3. `Updater.Custom` is `f: fn(mut World, MobId, Args, f64) -> Result<(), Error>` plus plain args. `World.update` fails if any updater returns `Err`. Built-ins carry their own arg structs. Do not freeze one four-field `Args`.
4. `.animate` and `ApplyMethod` are an inline closure, not a stored one and not a builder with methods:

   `w.animate(id) { mut w, id => w.shift(id, UP)?; w.set_color(id, RED)? }`

   It duplicates the mobject, runs the closure on the copy, and returns a `Transform`. Scene code may also use that shape as sugar. `w.shift(id, v)` remains the primitive. No chaining, no `t.shift`.
5. Adding a mob into its own family, including through a longer cycle, fails `Cycle`. Python only rejects a direct self-add and can loop. Keep the stricter check.
6. `become` in the spike required equal family shape and failed `FamilyShape` otherwise. That shortcut is not the frozen behavior. WP-14 ports `align_family`. Do not ship `become` without it.
7. A scene function stored for `manim.run` is the same constraint as an updater. `fn fills(mut s: Scene) fails { Error }` cannot be stored. The frozen signature is `fn(mut Scene) -> Result<(), Error>`. `manim.scene("Fills", fills)` holds that function pointer. The user's `main` may still use an inline closure where it is not stored.

## Not changed

No reference counting, no inheritance, no stored capturing closure. `Kind` stays an enum. Methods stay on `World`. `w.group([a, b])` and `w.child(id, i)` stood up in the spike and stay.
