# SP-2: does the arena design hold up?

Yes, with changes. Generational handles, multi-parent groups, the family cache, copy, and `become` all ran. Do not freeze sections 2.2 to 2.4 as written: `copy` is not a legal method name, a stored updater cannot fail, and the `.animate` sketch does not typecheck against `w.shift(id, v)`.

The prototype is `blood/spikes/sp-2-arena` (package `sp2`). Implementation is 532 lines (`world.blood` 473, `scene.blood` 59), over the 300 target and past the 500 stop. Blood is one statement per line, and every public item has a doc comment (47 of those lines). The rest is the plan's own `Mob` fields, the free list, family-cache invalidation, copy's Args remap, and the non-failing updater glue. Bounding-box math was cut rather than growing a library. Tests are 180 lines and are not in that count.

## Scene

`scene_like` is called from a test. It is the scene a user would write, not a port of a real one. `SceneHandles` exists only so the test can see the locals.

```blood
pub fn scene_like(mut w: World) -> SceneHandles fails { Error } {
    let a = w.point(ORIGIN)
    let b = w.point(RIGHT)
    let g = w.group([a, b])?
    let h = w.group([])?
    w.add(h, a)?
    w.add_updater(a, .Custom { f: move_by_rate, args: Args { rate: 2.0 } })?
    w.update(g, 0.5)?
    let copied = w.duplicate(g)?
    let c = w.point(Vec3 { x: 3.0, y: 4.0, z: 0.0 })
    let d = w.point(Vec3 { x: 5.0, y: 6.0, z: 0.0 })
    let other = w.group([c, d])?
    w.become(copied, other)?
    w.shift(b, UP)?
    SceneHandles { a, b, g, h, copied, other }
}
```

The updater it names cannot live in the scene. A stored function cannot capture, and it cannot fail:

```blood
pub fn move_by_rate(mut w: World, id: MobId, args: Args, dt: f64) {
    let by = Vec3 { x: args.rate * dt, y: 0.0, z: 0.0 }
    match try w.shift(id, by) {
        .Ok(_) => ()
        .Err(_) => ()
    }
}
```

After the test's `scene_like` call: `a` is in both groups and has moved to `RIGHT` (`rate 2.0 * dt 0.5`); `b` is at `(1, 1, 0)` after `shift`; the copy's children are new ids whose records match the become target; the copy's parents are still empty.

## Ergonomic problems

1. **`w.shift(id, v)` is tolerable once and bad as a sentence.** `w.shift(b, UP)?` is fine. A second call is another line. Methods return `()`, and the receiver is `World`, so Python's `dot.shift(UP).set_color(RED)` cannot be written. A throwaway probe (not kept) rejected `struct Pen { world: mut World }`: fields cannot be marked `mut`, so a handle cannot carry the world and `t.shift(UP)` cannot work. The form that did typecheck is an inline closure, which may capture and may fail:

```blood
w.edit(id) { mut w, id =>
    w.shift(id, UP)?
}?
```

Proposal: keep `w.shift(id, v)` for stored updaters (2.2). Add that edit block as scene sugar. It is not a stored closure and not a second data model. Change the 2.4 sketch to this shape before WP-13. Do not ship `t.shift`.

2. **A stored updater drops errors on the floor.** The compiler refuses to store a `fn` that `fails` (`second_class_closure`: handle the failure inside the closure). `move_by_rate` and `copy_x` match `try` and ignore `Err`. A stale id inside an updater does not surface. `copy_x` is worse, because both reads can fail:

```blood
let src = match try w.location(args.mob) {
    .Ok(p) => p
    .Err(_) => return
}
```

Proposal: change 2.4 so `f` returns `Result<(), Error>` (a value, not `fails`, so it can be stored) and `World.update` fails if any updater returns `Err`. Do not add a parallel non-failing World.

3. **The updater cannot see a local.** Storing a closure that names an outer id is `unsupported closure` (captures nothing). The scene has to pass a named function and pre-fill `Args`. `Args { rate: 2.0 }` is acceptable, because defaults exist. `Args { mob: src }` for `copy_x` is the struct-of-ids pattern, and it works, and it is far from the call. A Python `lambda m: m.match_x(other)` is not expressible. Proposal: do not allow stored capture. Say so in the user guide. `.animate` may capture, because it is not stored; that distinction is the part of 2.4 worth keeping.

4. **`Args` has a sentinel, and four fields will not survive contact with real updaters.** Index 0 is a live slot. Unused ids must be `MobId.none` (`u32.MAX`), not a zero handle. A test locks that: a default id is not remapped onto the copied child. Two `MobId`s and two `f64`s cannot say `next_to(other, direction, buff)`. Proposal: ask to change 2.4 from "a struct of MobIds and f64s" to `Option<MobId>` fields, and do not freeze one struct as the only `Args`. Several small arg structs, or an enum of layouts, still fits "plain data, no capture." One struct will not cover `always` / `f_always`.

5. **The method cannot be named `copy`.** `reserved_copy`: the language reserves `copy` and `clone`. The scene says `w.duplicate(g)?`. Proposal: freeze `duplicate` in the api-map. The compiler's other suggestion is `to_copy`, which is worse. This is not optional.

6. **`become` makes the caller build a twin.** The scene allocates `c` and `d` only so `other` has the same shape as `copied`. A mismatch fails `FamilyShape` and leaves the destination untouched (tested). Python would pad. This is the agreed shortcut, and it already feels like a trap in a 15-line scene. No change requested. WP-14 has to port `align_family` or `become` is not the Python operation.

7. **Copy does not know about handles the user kept.** `duplicate` remaps `Args` ids that sit in the copied family. It does not remap a `SceneHandles` field, and it would not remap `Axes { id, x_axis }`. Plan 2.3 already says that state lives in `extra` on the `Mob`. This spike has no `extra`. Proposal: no new API. WP-13's `extra` must take the same family-index walk as `Args`. The guide has to say a handle struct goes stale across `duplicate` unless the caller remaps it.

8. **`?` is the cost of `Stale`, and constructors disagree about it.** `w.point(ORIGIN)` cannot fail. `w.group([a, b])?` can. A Python user never saw a fallible `Group`. The `?` itself is fine: a stale handle failing closed is better than Python. Proposal: make every `World` method that takes an id `fails { Error }`, so the scene is uniform. Not a second API.

What was fine: `w.group([a, b])?` replaces `Group(a, b)` without pain. `RIGHT` / `UP` / `ORIGIN` make the one `shift` readable. Multi-parent is `w.group` plus `w.add`, and the child listing both parents is clearer than Python's back-pointer. `Stale` after reuse did not return the new point's `9.0`.

## What was run

In `blood/spikes/sp-2-arena`:

```text
blood test
ok listed=0 picked=10 executed=10 passed=10 failed=0 skipped=0 refused=0

blood check
ok: check

blood lint
ok: 0 lint findings
```

The 10 tests: stale reuse (old id fails `Stale`, a stale `shift` does not move the new mob, a second `free` does not kill it); multi-parent family and upward invalidation; copy does not share children and remaps a child id but not an outside id; a default `Args` id is not remapped onto slot 0; `become` copies records and keeps destination parents, and a shape mismatch fails `FamilyShape`; `rate * dt`; `Args.mob` copied as x; children-first update; `Cycle`; `scene_like`.

## Shortcuts

- `Kind` is only `Group` and `Value`. `Value` is three f32s. No other kind, no shader, no real uniform block (one opacity f32, copied on `duplicate` and `become`).
- `become` requires equal family shape: same length, same kind, same child count at each index. No `align_family`, no `align_data`. It does not copy updaters (Python's default). It does not copy `z_index` (Python doesn't either). It does copy `depth_test`.
- No bbox cache. Family invalidation walks parents and clears the family cache. A point edit should clear bbox upward without clearing family; that second walk was cut with the box math. WP-13 needs both.
- `duplicate` starts `version` at 0 instead of copying the counter, so a new mob is not skipped on first upload. Record writes bump it. Family edits do not.
- `set_location` writes one `Value` and does not move children. `shift` adds to every `Value` in the family. Python `move_to` moves the family by a delta. Not ported.
- No built-in updaters, no `frame_rate` split, no `updating_suspended`, no `has_updaters` short-circuit. `add_updater` always calls `update(id, 0.0)`, matching Python `call=True`.
- `Vec3` / `RIGHT` / `UP` / `ORIGIN` are local stand-ins. WP-13 should use `math.DVec3`. No math dependency.
- Adding a mob into its own family fails `Cycle`, including a longer cycle. Python only rejects a direct self-add and loops on the rest.
- Args remap is whole-family: every `Args` id in the copied tree that appears in the root family is rewritten by family index. Ids outside that family stay. This is stronger than Python (see below).

## Names invented

`MobId`, `MobId.none`, `MobId.index`, `MobId.generation`, `Kind.Group`, `Kind.Value`, `Error.Stale`, `Error.FamilyShape`, `Error.OutOfRange`, `Error.Cycle`, `Vec3`, `RIGHT`, `UP`, `ORIGIN`, `Args` (`mob`, `other`, `rate`, `extra`), `Updater.Custom`, `World`, `World.new`, `World.point`, `World.group`, `World.add`, `World.free`, `World.duplicate`, `World.become`, `World.shift`, `World.set_location`, `World.update`, `World.add_updater`, `World.family`, `World.parents`, `World.child`, `World.location`, `World.updater_args`. Private slot fields beyond the plan: `generation`, `live`. `move_by_rate`, `copy_x`, and `SceneHandles` are spike examples, not library API.

## Interface changes requested

- Freeze `duplicate`, not `copy`. Forced by `reserved_copy`.
- Change 2.4's `f: fn(mut World, MobId, Args, f64)` so it returns `Result<(), Error>`, and have `update` propagate that. Otherwise every updater swallows `Stale`.
- Change the 2.4 `.animate` sketch. `t.shift(UP)` cannot reach `World`. The inline `(mut World, MobId)` form above typechecks and still may capture.
- Do not freeze one four-field `Args`. Prefer `Option<MobId>` over `MobId.none`.
- Confirm `Cycle` (stricter than Python) and the whole-family Args remap (stronger than Python).
- No parallel API was added. No reference counting, no inheritance, no stored capturing closure.

## What WP-13 should know from `mobject.py`

- `copy` (645-681) shares updater closures (`result.updaters = list(self.updaters)`). Closed-over mobjects are not remapped. The `__dict__` remap is per object, against that object's own family, so a child's attribute that names a sibling is not remapped. Parents are not in the family, so they are not remapped. Copied children get `parents = [result]` only. The copy is not added to the original's parents. Our Args remap is the substitute, and it is deliberately stronger for ids inside the copied family.
- `become` (699-723) calls `align_family` first. Default `match_updaters=False`. It does not copy `z_index`.
- `insert_submobject` (484-487) inserts the child and does not append `self` to `child.parents`. `replace_submobject` does. The graph can lie.
- `Group.__add__` (2119) mutates. `Mobject.__add__` (148) returns a new group.
- `add_updater` (823-828) with `call=True` calls `self.update(0)`, which runs children first (813-815). It is not "call this function."
- `update` walks `submobjects`, not the family cache. A child of two parents updates twice if both parents update. No visited set. Python does the same.
- `note_changed_family` (398-404) walks parents with no cycle guard. A cycle does not terminate. `refresh_bounding_box` (344-354) is a separate upward walk and does not clear `family`.
- `get_family` (407-414) lists a child twice if `submobjects` lists it twice. `add` prevents that. `insert_submobject` does not.
