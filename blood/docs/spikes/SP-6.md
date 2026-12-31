# SP-6: hot reload

Usable. On Blood 0.0.28 a scene package can be rebuilt and an already-running host can keep an animation index and call the new code with no process restart. The phase-0 table says this feeds WP-41; the consumer is WP-55 and plan section 2.8. Nothing here changes text layout.

The installed guide has one line (`app.tick --dev --emit dylib --state-type app.State` for an `--export-rt` host). There is no loader in `std`. The host `dlopen`s the image and `dlsym`s `@export` symbols. State is a `std.hot` box in the host runtime, not a global.

## Flags and entry points

Worked, both `--dev`:

- Host: `blood build sp6host.main --dev --export-rt`
- Plugin: `blood build sp6.main --dev --emit dylib --state-type sp6.State -o <so>`

The plugin lists its export names in `ffi.symbols`. The host lists `dlopen`, `dlsym`, `dlclose`, `dlerror`, and `@indirect`, and calls the pointers through `@indirect`. Linux flags: `RTLD_NOW` (2). Exports used: `sp6_boot` (returns the box handle), `sp6_tick`, `sp6_index`, `sp6_code`.

The dylib's `DT_NEEDED` is only `libc.so.6` and `ld-linux-x86-64.so.2`. `__blood_*` symbols are undefined and resolve against the running `--export-rt` process. A host built without that flag fails at load:

```
dlopen failed: <dylib>: undefined symbol: __blood_hot_unwind
```

Exit 3. `--state-type` writes `<so>.state-abi.json`:

```
{"schema":"blood.hot_state_abi.v3","hash":"2e79b629e4ccd1122f47fb095ed9ad67"}
```

## State and new code

Same process. Index 3 stands in for `-n`. `code` is a constant in the plugin, so a new value means the new image ran. The host does not call `sp6_boot` again after the first load.

```
GEN1 claim=ok code=1 index=3 ticks=1
CLOSE1 rc=0 mapped=no
GEN2 claim=ok code=2 index=3 ticks=2
CLOSE2 rc=0 mapped=no
GEN3 claim=rejected code=3 index=0 ticks=0
CLOSE3 rc=0 mapped_v1=no mapped_v2=no mapped_v3=no
```

GEN2 is a body edit, rebuilt while the host was running, then `dlclose` + `dlopen`. Index stayed 3 and ticks went 1 to 2, so the box survived and was not recreated. The same result holds when the rebuild overwrites the mapped path: Blood replaces the inode, the host stays up, and after `dlclose` a `dlopen` of that path runs code 2 with the old index.

GEN3 adds `extra: u64`. The sidecar hash changes to `7320b919d4ce898971347dd69125a6f4`. The new image runs (`code=3`) and rejects the old handle (`index=0`, `ticks=0`). A body edit does not change the hash.

`dlclose` unmaps the image (`mapped=no`, basename absent from `/proc/self/maps`). Calling the old function pointer then is SIGSEGV, exit 139. A later `dlopen` may reuse the address; that is a new mapping.

A `str` in a second box survived that unmap: a 27-byte literal, its `.clone()`, and a 40-byte string built with `push` all compared equal after reload (`built=1 cloned=1 literal=1`). Code pointers do not. A 0.0.24 report (issue 8481) said image literals dangle after `dlclose`; that did not reproduce for these three strings. Do not keep function pointers from the old image. `box_new` is thread-pinned; this host is one thread.

## Rebuild time

Warm, this package, while the host ran: body-change `--emit dylib --state-type` 237 ms in `./run.sh` (other samples 238–312 ms); no-op 163 ms; added field 322 ms; same-path rebuild 533 ms. The `--export-rt` host is built once (about 1–2 s warm) and is not on the save path. Not measured: a cold store, `--release`, or a package the size of a scene. Re-measure before treating 0.3 s as the manim number. A restart-and-replay loop would also be cheap at this size, but it is not required.

## What WP-55 should do

Hot reload, not a process restart. On save: rebuild with the flags above, `dlclose`, `dlopen`, `dlsym` the new exports, call them with the existing handle. Keep the animation index in the `std.hot` box. Compare sidecar hashes, or treat a rejected claim as a layout change. If the layout moved, drop the handle, `box_new`, and replay to `-n` in the same process so the window can stay up. Rebuilding onto the same path is fine on Linux. Call the plugin on the thread that created the box. Look up `@export` names again after each load; do not store raw code pointers (a `FnToken` is the in-image name, and was not needed here).

## Commands

From `blood/spikes/sp-6-hot-reload`, `./run.sh` runs the gates, the builds, and the host. This run:

```
blood check   # ok: check
blood lint    # ok: 0 lint findings
blood test    # passed=2 failed=0 skipped=0 refused=0
```

Host stderr is the GEN lines above. Unload probe: `UNLOAD_RC 139`. Plain host: `PLAIN_RC 3` and the undefined-symbol line above.

Not tried: `--release`, a dylib without `--state-type`, `FnToken` dispatch, a second thread, a scene-sized package.
