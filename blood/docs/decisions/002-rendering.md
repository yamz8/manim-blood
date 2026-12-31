# 002. Rendering: wgpu-native, WGSL reused

Date: 2026-12-31. Status: go, after SP-1. PLAN.md section 2.1. Byte layout is `blood/docs/contracts.md`.

`workspace.blood` has a `toolchain` field. This workspace pins `0.0.28`. The field was not invented.

## Binding

PLAN.md section 2.1:

> Blood's `gpu` package defines a `Gpu` service but ships only a simulator, and its pipeline descriptor has no stencil state, so it cannot express manim's fill. Blood's `ui` package already links wgpu-native v29 on Linux through C. We do the same in our own FFI package:
>
> - Package `manim.wgpu`: an `extern service` over `webgpu.h` plus a small C shim for callbacks (`map_async`, device errors). It is the only package with `ffi`.
> - The 22 WGSL files are copied unchanged. The `#INSERT` preprocessor and the code generation for `// DATA_LAYOUT`, `// MOBJECT_UNIFORMS` and `// TEXTURES` are ported from `renderer/shader_source.py`.
> - Everything above the FFI line talks to a `Draw` service, so the core library and its tests run without a GPU. A recording layer (`Draw.Tape`) stands in for the device in tests.

This package freezes `manim.render.Draw` and the layer `manim.render.Draw.Tape`. Service methods take `Vec` and `fail`. Nothing here names `manim.wgpu` or `manim.window`. Byte offsets and bind groups are WP-03.

## Rejected

A CPU rasterizer in pure Blood. It would need every shader rewritten, would not match reference pixels, and 3D with lighting and depth would be slow at 1080p and above.

Also rejected here: hiding `Draw` behind a struct. The service compiled with `Vec` arguments and `fails { manim.Error }`.

## Open

SP-1 is a go (`blood/docs/spikes/SP-1.md`). This note was written before that merge and is corrected here. No software Vulkan ICD is installed. WP-23 still has to bind wgpu-native. Contracts are WP-03, merged.
