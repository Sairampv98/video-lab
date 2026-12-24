"""Godot 4.8 with its main renderer on a Google Colab GPU, from notebook cells only.

    import colab_godot as cg
    cg.setup()                                                     # once per runtime, about 30 s
    cg.unpack('/content/project.zip', '/content/project')
    cg.movie('/content/project', '/content/out.mp4', fps=24, res='1920x1080', scene='res://shot.tscn', user='--sun 2.0')
    print(cg.run('/content/project', '--script res://tool.gd -- 5'))   # anything else; returns what Godot printed

On your own computer, to get files there and back (COLAB_URL and COLAB_TOKEN are `connectionInfo` of get_runtime):

    python colab_godot.py pack PROJECT project.zip                 # without the .godot cache
    python colab_godot.py send project.zip /content/project.zip
    python colab_godot.py fetch /content/out.mp4 out.mp4

Free Colab: cells only, no web interface, no tunnel, no remote desktop. Guide: studio/guides/godot-on-colab.md.

Colab's NVIDIA driver can draw with Vulkan but not to a window, so Godot finds no screen it can use and falls back to
the CPU or OpenGL. WRAP is a small layer over the driver that gives Godot a window made of plain images nobody sees.
"""
import base64, json, os, re, shlex, subprocess, sys, time, urllib.parse, urllib.request, zipfile
from pathlib import Path

VERSION = '4.8-stable'
HOME = Path('/content/godot')
BIN = HOME / f'Godot_v{VERSION}_linux.x86_64'
ICD = HOME / 'wrap_icd.json'
DRIVER = '/usr/lib64-nvidia'
PACKAGES = ('libvulkan1 libvulkan-dev xvfb libxcursor1 libxinerama1 libxrandr2 libxi6 libxkbcommon0 libasound2t64 '
            'libfontconfig1 libdbus-1-3')


def sh(cmd, timeout=600):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, errors='replace', timeout=timeout)
    return r.returncode, (r.stdout + r.stderr).strip()


def setup():
    """Installs Godot and the layer, and says which GPU Godot draws with. Stops if that is not the NVIDIA one."""
    t = time.time()
    code, gpu = sh('nvidia-smi --query-gpu=name,driver_version --format=csv,noheader')
    if code:
        raise SystemExit('No GPU here. Runtime > Change runtime type > T4 GPU > Save, then run this again.')
    HOME.mkdir(parents=True, exist_ok=True)
    jobs = [f'(apt-get update -qq; apt-get install -y -qq {PACKAGES}) 2>&1']
    if not BIN.exists():
        zip_ = f'{BIN.name}.zip'
        jobs.append(f'cd {HOME} && curl -fsSL -O https://github.com/godotengine/godot/releases/download/{VERSION}/{zip_} && unzip -qo {zip_} && rm {zip_}')
    running = [subprocess.Popen(j, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for j in jobs]
    for p in running:
        said = p.communicate()[0]
        if p.returncode:
            raise SystemExit(said[-1500:])
    (HOME / 'wrap.c').write_text(WRAP)
    code, said = sh(f'gcc -shared -fPIC -O1 -w -o {HOME}/libwrap.so {HOME}/wrap.c -ldl')
    if code:
        raise SystemExit(said)
    ICD.write_text(json.dumps({'file_format_version': '1.0.1', 'ICD': {'library_path': f'{HOME}/libwrap.so', 'api_version': '1.4.312'}}))
    test = HOME / 'test'
    test.mkdir(exist_ok=True)
    (test / 'project.godot').write_text('config_version=5\n')
    (test / 'who.gd').write_text('extends SceneTree\nfunc _initialize() -> void:\n\tawait process_frame\n\tprint("DRAWS WITH ", '
                                 'RenderingServer.get_video_adapter_name(), ", ", RenderingServer.get_current_rendering_method())\n\tquit()\n')
    said = run(test, '--script res://who.gd', timeout=60)
    m = re.search(r'DRAWS WITH (.*)', said)
    if not m or gpu.split(',')[0].strip() not in m.group(1):
        raise SystemExit('Godot does not draw with the NVIDIA GPU:\n' + said[-2000:])
    print(f'{gpu.splitlines()[0]} | Godot draws with {m.group(1)} | ready in {time.time() - t:.0f} s')


def pack(project, zip_path):
    """A Godot project as a zip, without what Godot can make again and without git."""
    project = Path(project)
    if not (project / 'project.godot').exists():
        raise SystemExit(f'no project.godot in {project}')
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(project.rglob('*')):
            inside = f.relative_to(project)
            if f.is_file() and not {'.godot', '.git'} & set(inside.parts) and f.resolve() != Path(zip_path).resolve():
                z.write(f, inside.as_posix())
    print(f'{zip_path}: {Path(zip_path).stat().st_size / 1e6:.1f} MB')


def _ask(path, data=None):
    try:
        url, token = os.environ['COLAB_URL'], os.environ['COLAB_TOKEN']
    except KeyError as e:
        raise SystemExit(f'{e.args[0]} is not set: take it from connectionInfo of get_runtime')
    head = {'X-Colab-Runtime-Proxy-Token': token, 'Content-Type': 'application/json'}
    return urllib.request.urlopen(urllib.request.Request(url + path, data, head, method='PUT' if data else 'GET'), timeout=300)


def send(file, remote, piece=30_000_000):
    """A file to the runtime over its own HTTP API, in pieces, as one request may hold less than 50 MB."""
    size, at = os.path.getsize(file), 0
    path = '/api/contents/' + urllib.parse.quote(remote.lstrip('/'))
    with open(file, 'rb') as f:
        k = 1
        while True:
            part = f.read(piece)
            at += len(part)
            what = {'type': 'file', 'format': 'base64', 'content': base64.b64encode(part).decode()}
            if size > piece:
                what['chunk'] = -1 if at >= size else k
            _ask(path, json.dumps(what).encode()).read()
            k += 1
            if at >= size:
                break
    print(f'{remote}: {size / 1e6:.1f} MB sent')


def fetch(remote, file):
    with _ask('/files/' + urllib.parse.quote(remote.lstrip('/'))) as r, open(file, 'wb') as f:
        while part := r.read(1 << 20):
            f.write(part)
    print(f'{file}: {os.path.getsize(file) / 1e6:.1f} MB')


def unpack(zip_path, to):
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(to)


def run(project, args='', timeout=3600, screen='1920x1080', live=False):
    """Runs Godot on a project. A string of arguments, as on the command line. With live, prints while it runs."""
    env = {**os.environ, 'LD_LIBRARY_PATH': DRIVER, 'VK_DRIVER_FILES': str(ICD)}
    cmd = ['timeout', str(timeout), 'xvfb-run', '-a', '-s', f'-screen 0 {screen}x24', str(BIN), '--audio-driver', 'Dummy',
           '--rendering-driver', 'vulkan', '--path', str(project), *shlex.split(args)]
    p = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')
    said = []
    for line in p.stdout:
        said.append(line)
        if live:
            print(line, end='')
    p.wait()
    return ''.join(said) + ('' if p.returncode == 0 else f'\n[Godot ended with code {p.returncode}]')


def movie(project, out, fps=24, res='1920x1080', scene='', user='', extra='', timeout=3600, crf=16):
    """Every frame of a scene, however long one takes, to an .mp4 (or .avi, or .png for a folder of frames). The scene has to
    quit by itself, or give extra='--quit-after FRAMES'. `user` is what the scene's own script gets after the --."""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if not (Path(project) / '.godot').exists():
        run(project, '--import', timeout=900)
    # A project with stretch mode "viewport" draws at its own size and --resolution changes only the window: set it there too
    settings = Path(project) / 'project.godot'
    was = now = settings.read_text(encoding='utf-8')
    for side, px in zip(('width', 'height'), res.split('x')):
        now = re.sub(rf'(?m)^(window/size/viewport_{side}=)\d+', rf'\g<1>{px}', now)
    if now != was:
        settings.write_text(now, encoding='utf-8')
    raw = out.with_suffix('.avi') if out.suffix == '.mp4' else out
    t = time.time()
    said = run(project, f'{scene} {extra} --write-movie {shlex.quote(str(raw))} --fixed-fps {fps} --resolution {res} -- {user}', timeout, res)
    bad = [l for l in said.splitlines() if 'SCRIPT ERROR' in l or 'Failed' in l]
    m = re.search(r'(\d+) frames at', said)
    if not m:
        raise RuntimeError('no frames were written:\n' + said[-2500:])
    frames, took = int(m.group(1)), time.time() - t
    if raw != out:
        code, enc = sh(f'ffmpeg -y -v error -i {shlex.quote(str(raw))} -c:v libx264 -crf {crf} -preset medium -pix_fmt yuv420p -c:a aac {shlex.quote(str(out))}', timeout)
        if code:
            raise RuntimeError(enc)
        raw.unlink()
    print(f'{out}: {frames} frames in {took:.1f} s, {took / frames:.3f} s a frame' + (f' | {len(bad)} errors, first: {bad[0]}' if bad else ''))
    return said


WRAP = r'''
// NVIDIA's driver without a display: the window's surface and swapchain are plain images that nobody sees.
#define _GNU_SOURCE
#include <dlfcn.h>
#include <string.h>
#include <stdlib.h>
#include <stdint.h>
#include <vulkan/vulkan.h>
typedef PFN_vkVoidFunction fn; typedef fn (*gpa)(void*, const char*);
static void* lib(void) { static void* h; if (!h) h = dlopen("/usr/lib64-nvidia/libEGL_nvidia.so.0", RTLD_NOW | RTLD_LOCAL); return h; }
static VkInstance inst; static VkPhysicalDevice gpu0;
static fn real(const char* n) { return ((gpa)dlsym(lib(), "vk_icdGetInstanceProcAddr"))(inst, n); }
static fn dev(VkDevice d, const char* n) { return ((PFN_vkGetDeviceProcAddr)real("vkGetDeviceProcAddr"))(d, n); }
#define N 3
typedef struct { VkImage im[N]; VkDeviceMemory mem[N]; uint32_t next; } Chain;
static VkResult ci(const VkInstanceCreateInfo* a, const VkAllocationCallbacks* b, VkInstance* o) { inst = 0; VkResult r = ((PFN_vkCreateInstance)real("vkCreateInstance"))(a, b, o); inst = *o; return r; }
static VkResult mks(VkInstance i, const void* a, const VkAllocationCallbacks* b, VkSurfaceKHR* s) { *s = (VkSurfaceKHR)(uintptr_t)malloc(64); memset((void*)*s, 0, 64); return 0; }
static void dels(VkInstance i, VkSurfaceKHR s, const VkAllocationCallbacks* b) {}
static VkResult sup(VkPhysicalDevice g, uint32_t f, VkSurfaceKHR s, VkBool32* y) { gpu0 = g; *y = f == 0; return 0; }
static VkResult cap(VkPhysicalDevice g, VkSurfaceKHR s, VkSurfaceCapabilitiesKHR* c) {
    gpu0 = g; memset(c, 0, sizeof *c); c->minImageCount = 2; c->maxImageCount = N; c->currentExtent.width = c->currentExtent.height = 0xffffffff;
    c->minImageExtent.width = c->minImageExtent.height = 1; c->maxImageExtent.width = c->maxImageExtent.height = 16384; c->maxImageArrayLayers = 1; c->supportedTransforms = c->currentTransform = 1;
    c->supportedCompositeAlpha = 1; c->supportedUsageFlags = VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT | VK_IMAGE_USAGE_TRANSFER_DST_BIT | VK_IMAGE_USAGE_TRANSFER_SRC_BIT; return 0; }
static VkResult cap2(VkPhysicalDevice g, const void* i, VkSurfaceCapabilities2KHR* c) { return cap(g, 0, &c->surfaceCapabilities); }
static VkResult fmt(VkPhysicalDevice g, VkSurfaceKHR s, uint32_t* n, VkSurfaceFormatKHR* f) { if (f && *n) { f[0].format = VK_FORMAT_B8G8R8A8_UNORM; f[0].colorSpace = 0; } *n = 1; return 0; }
static VkResult fmt2(VkPhysicalDevice g, const void* i, uint32_t* n, VkSurfaceFormat2KHR* f) { if (f && *n) { f[0].surfaceFormat.format = VK_FORMAT_B8G8R8A8_UNORM; f[0].surfaceFormat.colorSpace = 0; } *n = 1; return 0; }
static VkResult pm(VkPhysicalDevice g, VkSurfaceKHR s, uint32_t* n, VkPresentModeKHR* m) { static const VkPresentModeKHR all[2] = {VK_PRESENT_MODE_FIFO_KHR, VK_PRESENT_MODE_IMMEDIATE_KHR}; if (m) for (uint32_t k = 0; k < *n && k < 2; ++k) m[k] = all[k]; *n = 2; return 0; }
static VkBool32 xl(VkPhysicalDevice g, uint32_t f, void* d, unsigned long v) { return f == 0; }
static VkResult mkc(VkDevice d, const VkSwapchainCreateInfoKHR* a, const VkAllocationCallbacks* b, VkSwapchainKHR* o) {
    Chain* c = calloc(1, sizeof *c); VkPhysicalDeviceMemoryProperties mp; ((PFN_vkGetPhysicalDeviceMemoryProperties)real("vkGetPhysicalDeviceMemoryProperties"))(gpu0, &mp);
    for (int k = 0; k < N; ++k) {
        VkImageCreateInfo i = {VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO}; i.flags = a->flags & VK_SWAPCHAIN_CREATE_MUTABLE_FORMAT_BIT_KHR ? VK_IMAGE_CREATE_MUTABLE_FORMAT_BIT : 0; i.imageType = VK_IMAGE_TYPE_2D; i.format = a->imageFormat;
        i.extent.width = a->imageExtent.width; i.extent.height = a->imageExtent.height; i.extent.depth = 1; i.mipLevels = i.arrayLayers = 1; i.samples = 1; i.usage = a->imageUsage;
        VkResult r = ((PFN_vkCreateImage)dev(d, "vkCreateImage"))(d, &i, 0, &c->im[k]); if (r) return r;
        VkMemoryRequirements q; ((PFN_vkGetImageMemoryRequirements)dev(d, "vkGetImageMemoryRequirements"))(d, c->im[k], &q);
        VkMemoryAllocateInfo m = {VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO}; m.allocationSize = q.size;
        for (uint32_t t = 0; t < mp.memoryTypeCount; ++t) if ((q.memoryTypeBits >> t & 1) && (mp.memoryTypes[t].propertyFlags & VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT)) { m.memoryTypeIndex = t; break; }
        r = ((PFN_vkAllocateMemory)dev(d, "vkAllocateMemory"))(d, &m, 0, &c->mem[k]); if (r) return r;
        ((PFN_vkBindImageMemory)dev(d, "vkBindImageMemory"))(d, c->im[k], c->mem[k], 0);
    }
    *o = (VkSwapchainKHR)(uintptr_t)c; return 0; }
static void delc(VkDevice d, VkSwapchainKHR s, const VkAllocationCallbacks* b) { Chain* c = (Chain*)(uintptr_t)s; if (!c) return;
    for (int k = 0; k < N; ++k) { ((PFN_vkDestroyImage)dev(d, "vkDestroyImage"))(d, c->im[k], 0); ((PFN_vkFreeMemory)dev(d, "vkFreeMemory"))(d, c->mem[k], 0); } free(c); }
static VkResult imgs(VkDevice d, VkSwapchainKHR s, uint32_t* n, VkImage* o) { Chain* c = (Chain*)(uintptr_t)s; if (o) for (uint32_t k = 0; k < *n && k < N; ++k) o[k] = c->im[k]; *n = N; return 0; }
static VkDevice D;
static VkResult acq(VkDevice d, VkSwapchainKHR s, uint64_t t, VkSemaphore sem, VkFence f, uint32_t* i) {
    Chain* c = (Chain*)(uintptr_t)s; *i = c->next++ % N; D = d; VkQueue q; ((PFN_vkGetDeviceQueue)dev(d, "vkGetDeviceQueue"))(d, 0, 0, &q);
    VkSubmitInfo u = {VK_STRUCTURE_TYPE_SUBMIT_INFO}; u.signalSemaphoreCount = sem ? 1 : 0; u.pSignalSemaphores = &sem; return ((PFN_vkQueueSubmit)dev(d, "vkQueueSubmit"))(q, 1, &u, f); }
static VkResult pres(VkQueue q, const VkPresentInfoKHR* p) {
    VkPipelineStageFlags st[8]; for (int k = 0; k < 8; ++k) st[k] = VK_PIPELINE_STAGE_ALL_COMMANDS_BIT;
    VkSubmitInfo u = {VK_STRUCTURE_TYPE_SUBMIT_INFO}; u.waitSemaphoreCount = p->waitSemaphoreCount; u.pWaitSemaphores = p->pWaitSemaphores; u.pWaitDstStageMask = st;
    if (p->pResults) for (uint32_t k = 0; k < p->swapchainCount; ++k) p->pResults[k] = 0;
    return ((PFN_vkQueueSubmit)dev(D, "vkQueueSubmit"))(q, 1, &u, 0); }
static fn gdpa(VkDevice d, const char* n);
static fn mine(const char* n) {
#define M(a, b) if (!strcmp(n, a)) return (fn)b;
    M("vkCreateInstance", ci) M("vkCreateXlibSurfaceKHR", mks) M("vkCreateXcbSurfaceKHR", mks) M("vkDestroySurfaceKHR", dels) M("vkGetPhysicalDeviceSurfaceSupportKHR", sup) M("vkGetPhysicalDeviceSurfaceCapabilitiesKHR", cap)
    M("vkGetPhysicalDeviceSurfaceCapabilities2KHR", cap2) M("vkGetPhysicalDeviceSurfaceFormatsKHR", fmt) M("vkGetPhysicalDeviceSurfaceFormats2KHR", fmt2) M("vkGetPhysicalDeviceSurfacePresentModesKHR", pm) M("vkGetPhysicalDeviceXlibPresentationSupportKHR", xl)
    M("vkCreateSwapchainKHR", mkc) M("vkDestroySwapchainKHR", delc) M("vkGetSwapchainImagesKHR", imgs) M("vkAcquireNextImageKHR", acq) M("vkQueuePresentKHR", pres) M("vkGetDeviceProcAddr", gdpa)
    return 0; }
static fn gdpa(VkDevice d, const char* n) { fn m = strcmp(n, "vkCreateInstance") ? mine(n) : 0; return m ? m : dev(d, n); }
__attribute__((visibility("default"))) fn vk_icdGetInstanceProcAddr(VkInstance i, const char* n) { fn m = mine(n); return m ? m : ((gpa)dlsym(lib(), "vk_icdGetInstanceProcAddr"))(i, n); }
__attribute__((visibility("default"))) fn vk_icdGetPhysicalDeviceProcAddr(VkInstance i, const char* n) { fn m = mine(n); if (m) return !strncmp(n, "vkGetPhysicalDevice", 19) ? m : 0; gpa g = (gpa)dlsym(lib(), "vk_icdGetPhysicalDeviceProcAddr"); return g ? g(i, n) : 0; }
__attribute__((visibility("default"))) VkResult vk_icdNegotiateLoaderICDInterfaceVersion(uint32_t* v) { VkResult (*f)(uint32_t*) = dlsym(lib(), "vk_icdNegotiateLoaderICDInterfaceVersion"); return f ? f(v) : 0; }
'''


if __name__ == '__main__':
    jobs = {'pack': pack, 'send': send, 'fetch': fetch}
    if len(sys.argv) != 4 or sys.argv[1] not in jobs:
        raise SystemExit(__doc__)
    jobs[sys.argv[1]](sys.argv[2], sys.argv[3])
