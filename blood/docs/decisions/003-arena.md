# 003. Arena API: pointer to decision 001

Date: 2026-12-31. Status: binding, by decision 001. PLAN.md sections 2.2 to 2.4.

## Binding

Decision 001 is binding. It supersedes the sketches in PLAN.md sections 2.2 to 2.4 where they disagree. Quote that file. Do not re-invent the arena.

From decision 001:

> 1. Copying a mobject is `w.duplicate(id)`. It is not added to the original's parents. Copied children have the copy as their only parent. Updater arg ids, and ids inside `Mob.extra`, that sit in the copied family are remapped by family index. Ids outside that family stay. A handle struct the caller kept is stale unless the caller remaps it.
> 2. Every `World` method that takes a `MobId` fails `{ Error }`. `Stale` never reads another mobject. Slot 0 is a live slot. An absent id is `Option<MobId>` or `MobId.none` (`index: u32.MAX`), never a zero handle.
> 3. `Updater.Custom` is `f: fn(mut World, MobId, Args, f64) -> Result<(), Error>` plus plain args. `World.update` fails if any updater returns `Err`. Built-ins carry their own arg structs. Do not freeze one four-field `Args`.
> 4. `.animate` and `ApplyMethod` are an inline closure, not a stored one and not a builder with methods.
> 5. Adding a mob into its own family, including through a longer cycle, fails `Cycle`. Python only rejects a direct self-add and can loop. Keep the stricter check.
> 6. `become` in the spike required equal family shape and failed `FamilyShape` otherwise. That shortcut is not the frozen behavior. WP-14 ports `align_family`. Do not ship `become` without it.
> 7. A scene function stored for `manim.run` is the same constraint as an updater. `fn fills(mut s: Scene) fails { Error }` cannot be stored. The frozen signature is `fn(mut Scene) -> Result<(), Error>`.

This package freezes the method list in the WP-02 brief, with those rules. Bodies fail `Todo`, except `World.new`. It does not implement the arena.

## Rejected

`World.copy` and `World.clone` (`reserved_copy`). A zero id as empty. One four-field `Args` with sentinel ids. A stored updater that `fail`s. Swallowing `Err` from an updater. A builder with a `mut` field for `.animate`. Shipping `become` as the spike's equal-shape shortcut.

## Open

`.animate` is specified by decision 001 and is not in the WP-02 method list, so it is not frozen here. Add it later. Do not change `duplicate`, the `Result` updater, or `Option<MobId>` to make room for it.

`align_family` is WP-14. The arena body is WP-13. Adding a `World` method later is allowed. Changing one of the frozen signatures is not.
