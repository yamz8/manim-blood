# SP-1: wgpu-native offscreen

Yes. Blood can drive wgpu-native v29 offscreen: a read-only storage buffer bound with a dynamic offset, a `depth24plus-stencil8` target, the stencil fill from `drawing.py`, and a mapped-buffer readback to PNG. The picture is one filled, stroked circle from the unchanged `fill.wgsl` and `stroke.wgsl`.

Run from `blood/spikes/sp-1-wgpu` with `BLOOD_CC=$HOME/.local/bin/wgpu-clang` (no system packages installed):

- `blood test`: 4 passed, 0 failed (`picked=4 executed=4 passed=4 failed=0`).
- `blood check`: ok.
- `blood lint`: exit 0. Advice only (mark handles `Copy`; several wgpu descriptors are larger than the Copy size hint).
- `blood run sp1.main` wrote the PNG and printed the alignments below.

The frame is a 256x256 `rgba8unorm` texture. After the render pass, the color texture is copied into a `MAP_READ` buffer and mapped with `map_async`. `image.png_encode` writes the PNG.

`circle.png` in the spike directory shows a blue disc (32, 110, 214) with an amber stroke (232, 164, 36) on `#333333` (51, 51, 51). Center, ring, and corner samples matched those colors exactly.

Install and link. wgpu-native v29.0.1.1 was already at `$HOME/.local/wgpu-native`. `BLOOD_CC` is `$HOME/.local/bin/wgpu-clang`, which adds `-I`, `-L`, and `-Wl,-rpath` for that prefix. The package links `-lwgpu_native` and `-pthread`. Compile-only clang invocations warn about those link flags, so the package passes `-Wno-unused-command-line-argument`. No machine path is in the package.

Callbacks. `shim.c` is only the wait loop. It requests the adapter and device, installs the uncaptured-error and device-lost callbacks, and implements `map_async` by polling `wgpuDevicePoll` and `wgpuInstanceProcessEvents`. Blood calls the other `wgpu*` functions itself, including `set_bind_group` with a dynamic offset. A layout test checks every descriptor `sizeof` against `webgpu.h`.

Alignment and stencil. This device reported `minUniformBufferOffsetAlignment` and `minStorageBufferOffsetAlignment` of 256. The draw used offset 0, which is a multiple of 256, on both the mobject uniform and the storage buffer. The depth attachment is `depth24plus-stencil8`. Passes match `drawing.py`: winding count (increment-wrap front, decrement-wrap back, no color), fill border (`IS_FILL_BORDER`, stencil equal to 0), cover (not-equal, then zero), then stroke.

Software Vulkan. No lavapipe, and no other software ICD, is installed. The only ICDs are Intel (`libvulkan_intel.so`, `libvulkan_intel_hasvk.so`). This headless run succeeded on that Intel ICD with no display. A machine without a GPU needs a software ICD the owner has not installed.

Go for section 2.1. The FFI line holds: an `extern service` over `webgpu.h`, plus a small C shim for callbacks, and the WGSL copied unchanged. No change to that decision.

## Report

Built: `blood/spikes/sp-1-wgpu/` (`package.blood`, `package.lock`, `shim.c`, `wgpu.blood`, `shader.blood`, `pack.blood`, `draw.blood`, `sp1.blood`, `sp1_tests.blood`, byte-identical `shaders/`, generated `generated/{fill,stroke,border}.wgsl`, `circle.png`) and this file.

Tests: `BLOOD_CC=$HOME/.local/bin/wgpu-clang blood test` in the spike directory: 4 passed, 0 failed.

Not ported, each on purpose: geometry (eight hardcoded quadratic components, not `bezier.py`); anything but the default camera; MSAA, textures, bundling, the shared-buffer allocator; the other 20 shaders; error scopes (the uncaptured callback was enough); windowing.

Interface changes: none.

Later packages (WP-03, WP-22, WP-23): both dynamic-offset alignments were 256 here. `WGPUStatus` success is 1, not 0. A 2D color attachment needs `depthSlice` of `u32` max, not 0. Texture copy rows must be a multiple of 256. Create calls can return a handle and still report failure only through the error callback. Python sends `get_view_matrix().T.flatten()` because numpy is row-major and the WGSL `mat4` is column-major; identity hid that. The fill is three draws, not two: the border pass is the stroke shader with `IS_FILL_BORDER`. The extra border curve reads past the record array; out-of-bounds storage reads are 0. Default `depth_test` is false, so compare is always and the stroke is not hidden by the fill's depth write. Nested pointers in descriptors must stay alive for the call (`defer keep` on the `Vec`). No software ICD is on this machine.
