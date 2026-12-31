// Callback shim for the SP-1 spike. Blood calls wgpu-native itself. This file only
// waits out the callbacks webgpu.h will not deliver as return values (adapter, device,
// map_async, device errors), plus an address helper and sizeof probes so Blood can
// check its descriptor layouts against this header.
#define _POSIX_C_SOURCE 200809L
#include <stdbool.h>
#include <stdatomic.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <pthread.h>
#include <webgpu/webgpu.h>
#include <webgpu/wgpu.h>

static pthread_mutex_t err_mu = PTHREAD_MUTEX_INITIALIZER;
static char err_buf[8192];
static size_t err_len;

static void set_error(const char *text) {
    pthread_mutex_lock(&err_mu);
    if (!text) text = "";
    size_t n = strlen(text);
    if (n >= sizeof(err_buf)) n = sizeof(err_buf) - 1;
    memcpy(err_buf, text, n);
    err_buf[n] = 0;
    err_len = n;
    pthread_mutex_unlock(&err_mu);
}

static void set_error_view(const char *prefix, WGPUStringView msg) {
    char tmp[8192];
    size_t pref = prefix ? strlen(prefix) : 0;
    if (pref >= sizeof(tmp)) pref = sizeof(tmp) - 1;
    if (prefix && pref) memcpy(tmp, prefix, pref);
    size_t room = sizeof(tmp) - 1 - pref;
    size_t n = 0;
    if (msg.data && msg.length && msg.length != WGPU_STRLEN && room) {
        n = msg.length < room ? msg.length : room;
        memcpy(tmp + pref, msg.data, n);
    }
    tmp[pref + n] = 0;
    set_error(tmp);
}

size_t sp1_take_error(char *dst, size_t cap) {
    pthread_mutex_lock(&err_mu);
    size_t n = err_len;
    if (dst && cap) {
        size_t copy = n < cap - 1 ? n : cap - 1;
        if (copy) memcpy(dst, err_buf, copy);
        dst[copy] = 0;
        n = copy;
    }
    err_buf[0] = 0;
    err_len = 0;
    pthread_mutex_unlock(&err_mu);
    return n;
}

uint64_t sp1_addr(const void *p) {
    return (uint64_t)(uintptr_t)p;
}

// Ids shared with sp1.wgpu.layout_mismatches. 0 is unknown.
uint32_t sp1_c_size(uint32_t id) {
    switch (id) {
    case 1: return (uint32_t)sizeof(WGPUBufferDescriptor);
    case 2: return (uint32_t)sizeof(WGPUTextureDescriptor);
    case 3: return (uint32_t)sizeof(WGPUShaderSourceWGSL);
    case 4: return (uint32_t)sizeof(WGPUShaderModuleDescriptor);
    case 5: return (uint32_t)sizeof(WGPUBindGroupLayoutEntry);
    case 6: return (uint32_t)sizeof(WGPUBindGroupLayoutDescriptor);
    case 7: return (uint32_t)sizeof(WGPUBindGroupEntry);
    case 8: return (uint32_t)sizeof(WGPUBindGroupDescriptor);
    case 9: return (uint32_t)sizeof(WGPUPipelineLayoutDescriptor);
    case 10: return (uint32_t)sizeof(WGPUBlendState);
    case 11: return (uint32_t)sizeof(WGPUColorTargetState);
    case 12: return (uint32_t)sizeof(WGPUVertexState);
    case 13: return (uint32_t)sizeof(WGPUPrimitiveState);
    case 14: return (uint32_t)sizeof(WGPUDepthStencilState);
    case 15: return (uint32_t)sizeof(WGPUMultisampleState);
    case 16: return (uint32_t)sizeof(WGPUFragmentState);
    case 17: return (uint32_t)sizeof(WGPURenderPipelineDescriptor);
    case 18: return (uint32_t)sizeof(WGPURenderPassColorAttachment);
    case 19: return (uint32_t)sizeof(WGPURenderPassDepthStencilAttachment);
    case 20: return (uint32_t)sizeof(WGPURenderPassDescriptor);
    case 21: return (uint32_t)sizeof(WGPUTextureViewDescriptor);
    case 22: return (uint32_t)sizeof(WGPUTexelCopyTextureInfo);
    case 23: return (uint32_t)sizeof(WGPUTexelCopyBufferInfo);
    case 24: return (uint32_t)sizeof(WGPUExtent3D);
    case 25: return (uint32_t)sizeof(WGPULimits);
    case 26: return (uint32_t)sizeof(WGPUCommandEncoderDescriptor);
    case 27: return (uint32_t)sizeof(WGPUCommandBufferDescriptor);
    case 28: return (uint32_t)sizeof(WGPUStringView);
    case 29: return (uint32_t)sizeof(WGPUChainedStruct);
    case 30: return (uint32_t)sizeof(WGPUOrigin3D);
    case 31: return (uint32_t)sizeof(WGPUColor);
    case 32: return (uint32_t)sizeof(WGPUStencilFaceState);
    case 33: return (uint32_t)sizeof(WGPUBlendComponent);
    case 34: return (uint32_t)sizeof(WGPUBufferBindingLayout);
    case 35: return (uint32_t)sizeof(WGPUInstanceDescriptor);
    default: return 0;
    }
}

void sp1_alignments(WGPUDevice device, uint32_t *uniform_align, uint32_t *storage_align) {
    if (uniform_align) *uniform_align = 0;
    if (storage_align) *storage_align = 0;
    if (!device || !uniform_align || !storage_align) return;
    WGPULimits lim = WGPU_LIMITS_INIT;
    if (wgpuDeviceGetLimits(device, &lim) != WGPUStatus_Success) {
        set_error("wgpuDeviceGetLimits failed");
        return;
    }
    *uniform_align = lim.minUniformBufferOffsetAlignment;
    *storage_align = lim.minStorageBufferOffsetAlignment;
}

void sp1_flush(WGPUInstance instance, WGPUDevice device) {
    if (instance) wgpuInstanceProcessEvents(instance);
    if (device) wgpuDevicePoll(device, WGPU_TRUE, NULL);
    if (instance) wgpuInstanceProcessEvents(instance);
}

static void on_error(WGPUDevice const *device, WGPUErrorType type, WGPUStringView message, void *u1, void *u2) {
    (void)device; (void)u1; (void)u2;
    char prefix[64];
    snprintf(prefix, sizeof(prefix), "wgpu error %d: ", (int)type);
    set_error_view(prefix, message);
}

static void on_device_lost(WGPUDevice const *device, WGPUDeviceLostReason reason, WGPUStringView message, void *u1, void *u2) {
    (void)device; (void)u1; (void)u2;
    char prefix[64];
    snprintf(prefix, sizeof(prefix), "wgpu device lost %d: ", (int)reason);
    set_error_view(prefix, message);
}

typedef struct {
    atomic_uint refs;
    atomic_bool done;
    WGPUAdapter adapter;
} AdapterWait;

static void adapter_wait_release(AdapterWait *w) {
    if (atomic_fetch_sub_explicit(&w->refs, 1u, memory_order_acq_rel) == 1u) {
        if (w->adapter) wgpuAdapterRelease(w->adapter);
        free(w);
    }
}

static void on_adapter(WGPURequestAdapterStatus status, WGPUAdapter adapter, WGPUStringView message, void *u1, void *u2) {
    (void)u2;
    AdapterWait *w = (AdapterWait *)u1;
    if (!w) {
        if (adapter) wgpuAdapterRelease(adapter);
        return;
    }
    if (status == WGPURequestAdapterStatus_Success) {
        w->adapter = adapter;
    } else {
        if (adapter) wgpuAdapterRelease(adapter);
        set_error_view("request_adapter: ", message);
    }
    atomic_store_explicit(&w->done, true, memory_order_release);
    adapter_wait_release(w);
}

typedef struct {
    atomic_uint refs;
    atomic_bool done;
    WGPUDevice device;
} DeviceWait;

static void device_wait_release(DeviceWait *w) {
    if (atomic_fetch_sub_explicit(&w->refs, 1u, memory_order_acq_rel) == 1u) {
        if (w->device) wgpuDeviceRelease(w->device);
        free(w);
    }
}

static void on_device(WGPURequestDeviceStatus status, WGPUDevice device, WGPUStringView message, void *u1, void *u2) {
    (void)u2;
    DeviceWait *w = (DeviceWait *)u1;
    if (!w) {
        if (device) wgpuDeviceRelease(device);
        return;
    }
    if (status == WGPURequestDeviceStatus_Success) {
        w->device = device;
    } else {
        if (device) wgpuDeviceRelease(device);
        set_error_view("request_device: ", message);
    }
    atomic_store_explicit(&w->done, true, memory_order_release);
    device_wait_release(w);
}

static void pump_instance(WGPUInstance instance, atomic_bool *done) {
    for (int i = 0; i < 4000 && !atomic_load_explicit(done, memory_order_acquire); i++) {
        wgpuInstanceProcessEvents(instance);
        if (i >= 16 && !atomic_load_explicit(done, memory_order_acquire)) {
            struct timespec ts = { 0, 1000000L };
            nanosleep(&ts, NULL);
        }
    }
}

static uint64_t request_adapter(WGPUInstance instance, WGPUPowerPreference pref) {
    AdapterWait *w = calloc(1, sizeof(*w));
    if (!w) {
        set_error("out of memory");
        return 0;
    }
    atomic_init(&w->refs, 2u);
    atomic_init(&w->done, false);
    WGPURequestAdapterOptions opts = WGPU_REQUEST_ADAPTER_OPTIONS_INIT;
    opts.powerPreference = pref;
    opts.backendType = WGPUBackendType_Vulkan;
    WGPURequestAdapterCallbackInfo info = WGPU_REQUEST_ADAPTER_CALLBACK_INFO_INIT;
    info.mode = WGPUCallbackMode_AllowSpontaneous;
    info.callback = on_adapter;
    info.userdata1 = w;
    wgpuInstanceRequestAdapter(instance, &opts, info);
    pump_instance(instance, &w->done);
    WGPUAdapter adapter = NULL;
    if (atomic_load_explicit(&w->done, memory_order_acquire)) {
        adapter = w->adapter;
        w->adapter = NULL;
    } else {
        set_error("request_adapter timed out");
    }
    adapter_wait_release(w);
    return (uint64_t)(uintptr_t)adapter;
}

uint64_t sp1_request_adapter(WGPUInstance instance) {
    if (!instance) {
        set_error("null instance");
        return 0;
    }
    uint64_t adapter = request_adapter(instance, WGPUPowerPreference_HighPerformance);
    if (adapter) {
        sp1_take_error(NULL, 0);
        return adapter;
    }
    adapter = request_adapter(instance, WGPUPowerPreference_Undefined);
    if (adapter) sp1_take_error(NULL, 0);
    return adapter;
}

uint64_t sp1_request_device(WGPUInstance instance, WGPUAdapter adapter) {
    if (!instance || !adapter) {
        set_error("null instance or adapter");
        return 0;
    }
    DeviceWait *w = calloc(1, sizeof(*w));
    if (!w) {
        set_error("out of memory");
        return 0;
    }
    atomic_init(&w->refs, 2u);
    atomic_init(&w->done, false);
    WGPUDeviceDescriptor desc = WGPU_DEVICE_DESCRIPTOR_INIT;
    desc.deviceLostCallbackInfo.mode = WGPUCallbackMode_AllowSpontaneous;
    desc.deviceLostCallbackInfo.callback = on_device_lost;
    desc.uncapturedErrorCallbackInfo.callback = on_error;
    WGPURequestDeviceCallbackInfo info = WGPU_REQUEST_DEVICE_CALLBACK_INFO_INIT;
    info.mode = WGPUCallbackMode_AllowSpontaneous;
    info.callback = on_device;
    info.userdata1 = w;
    wgpuAdapterRequestDevice(adapter, &desc, info);
    pump_instance(instance, &w->done);
    WGPUDevice device = NULL;
    if (atomic_load_explicit(&w->done, memory_order_acquire)) {
        device = w->device;
        w->device = NULL;
    } else {
        set_error("request_device timed out");
    }
    device_wait_release(w);
    return (uint64_t)(uintptr_t)device;
}

typedef struct {
    atomic_uint refs;
    atomic_bool done;
    WGPUMapAsyncStatus status;
    WGPUBuffer buf;
} MapWait;

static void map_wait_release(MapWait *w) {
    if (atomic_fetch_sub_explicit(&w->refs, 1u, memory_order_acq_rel) == 1u) {
        if (w->buf && w->status == WGPUMapAsyncStatus_Success) wgpuBufferUnmap(w->buf);
        free(w);
    }
}

static void on_map(WGPUMapAsyncStatus status, WGPUStringView message, void *u1, void *u2) {
    (void)u2;
    MapWait *w = (MapWait *)u1;
    if (!w) return;
    w->status = status;
    if (status != WGPUMapAsyncStatus_Success) set_error_view("map_async: ", message);
    atomic_store_explicit(&w->done, true, memory_order_release);
    map_wait_release(w);
}

int sp1_map_copy(WGPUInstance instance, WGPUDevice device, WGPUBuffer buffer, uint64_t offset, void *dst, size_t size) {
    if (!buffer || !dst || !size) {
        set_error("map_copy: bad arguments");
        return 1;
    }
    MapWait *w = calloc(1, sizeof(*w));
    if (!w) {
        set_error("out of memory");
        return 1;
    }
    atomic_init(&w->refs, 2u);
    atomic_init(&w->done, false);
    w->buf = buffer;
    WGPUBufferMapCallbackInfo info = WGPU_BUFFER_MAP_CALLBACK_INFO_INIT;
    info.mode = WGPUCallbackMode_AllowSpontaneous;
    info.callback = on_map;
    info.userdata1 = w;
    wgpuBufferMapAsync(buffer, WGPUMapMode_Read, (size_t)offset, size, info);
    if (device) wgpuDevicePoll(device, WGPU_TRUE, NULL);
    for (int i = 0; i < 64 && !atomic_load_explicit(&w->done, memory_order_acquire); i++) {
        if (instance) wgpuInstanceProcessEvents(instance);
        if (device) wgpuDevicePoll(device, WGPU_TRUE, NULL);
    }
    if (!atomic_load_explicit(&w->done, memory_order_acquire)) {
        set_error("map_async timed out");
        map_wait_release(w);
        return 2;
    }
    WGPUMapAsyncStatus status = w->status;
    w->buf = NULL;
    map_wait_release(w);
    if (status != WGPUMapAsyncStatus_Success) return 3;
    const void *mapped = wgpuBufferGetConstMappedRange(buffer, (size_t)offset, size);
    if (!mapped) {
        wgpuBufferUnmap(buffer);
        set_error("mapped range is null");
        return 4;
    }
    memcpy(dst, mapped, size);
    wgpuBufferUnmap(buffer);
    return 0;
}
