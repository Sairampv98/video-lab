"""CPU style pass for a WHITEOUT grey-box: turn the blocking render into a finished flat-toon look.

Idea (first principles): the grey-box renderer can draw the same frame several ways ("passes").
  ids   : every object group painted one flat, exact colour  -> tells us WHAT each pixel is
  depth : brightness = closeness                              -> tells us HOW FAR each pixel is
  guide : grey shading with sun and cast shadows              -> tells us HOW LIT each pixel is
A style pass is just a function  (what, how far, how lit) -> final colour, run on every pixel.
Here: palette colour per group, two-tone cel shading from the guide's light, ink lines where
the object or the depth changes sharply, atmospheric fade with distance, light paper grain.

It reads the three passes losslessly, straight from the film program's raw RGB output (three
pipes in step), so there is no compression noise in the ID colours. One frame of each pass is
in memory at a time. Output: H.264 MP4 via ffmpeg.

The same three passes are what a GPU style pass on Colab would take later: depth (and the ID
matte) as the control video for an open video model such as Wan 2.2 (Apache-2.0), and a FLUX.1
Schnell keyframe (Apache-2.0) as the look. See COLAB-PLAN.md.

Usage: python -I style_pass.py films/ep01_find63 out.mp4 [--first F --count N]
"""
import argparse, subprocess as sp, sys, time
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cmg import build   # noqa: E402

W, H = 1920, 1080
# matte() colours in engine/cpu.cpp, by group  ->  studio palette (scripts/STYLE.md)
MATTE = {0: (0, 0, 0), 1: (26, 38, 51), 2: (219, 71, 43), 4: (255, 203, 108), 8: (41, 217, 212),
         9: (46, 120, 189), 10: (130, 76, 163), 12: (82, 148, 171), 13: (240, 117, 33)}
PALETTE = {  # lit colour, shadow colour
    0: ((0xF4, 0xEF, 0xE6), (0xDD, 0xD3, 0xC3)),   # floor: warm paper
    1: ((0x3A, 0x45, 0x58), (0x2B, 0x33, 0x42)),   # dropped cells / set: slate
    12: ((0xFF, 0xFB, 0xF2), (0xE3, 0xDC, 0xCB)),  # live cells: cream
    8: ((0x2E, 0xC4, 0xB6), (0x1F, 0x9C, 0x91)),   # found: teal
    9: ((0x3B, 0x82, 0xF6), (0x25, 0x63, 0xEB)),   # low: blue
    2: ((0xEF, 0x44, 0x44), (0xC2, 0x2F, 0x2F)),   # high: red
    4: ((0xF5, 0xB7, 0x31), (0xD9, 0x96, 0x14)),   # mid: amber
    10: ((0x8B, 0x5C, 0xF6), (0x6D, 0x40, 0xD9)),  # range bar: violet
    13: ((0x1B, 0x1F, 0x2A), (0x1B, 0x1F, 0x2A)),  # value ticks: ink
}
INK = np.array((0x1B, 0x1F, 0x2A), np.float32)
SKY_TOP, SKY_BOTTOM = np.array((0xE9, 0xF1, 0xF7), np.float32), np.array((0xFB, 0xF7, 0xEF), np.float32)


def key(rgb):  # pack 3 bytes into one int so a whole frame can be looked up at once
    return (rgb[..., 0].astype(np.int32) << 16) | (rgb[..., 1].astype(np.int32) << 8) | rgb[..., 2]


MATTE_KEYS = np.array([(r << 16) | (g << 8) | b for (r, g, b) in MATTE.values()])
MATTE_GROUPS = np.array(list(MATTE.keys()))
LIT = np.zeros((16, 3), np.float32); SHADE = np.zeros((16, 3), np.float32)
for g, (a, b) in PALETTE.items():
    LIT[g], SHADE[g] = a, b
yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
SKY = SKY_TOP * (1 - yy) + SKY_BOTTOM * yy
rng = np.random.default_rng(7)                       # seeded: the grain is the same every render
GRAIN = rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32).repeat(2, 0).repeat(2, 1)[..., None]


def stylise(ids, depth, guide):
    k = key(ids)
    order = np.argsort(MATTE_KEYS)
    pos = np.clip(np.searchsorted(MATTE_KEYS[order], k), 0, len(order) - 1)
    group = np.where(MATTE_KEYS[order][pos] == k, MATTE_GROUPS[order][pos], 0)
    hit = depth[..., 0] > 0                                   # depth pass is black where nothing was drawn
    light = guide.astype(np.float32).mean(-1)
    out = SKY.repeat(W, 1).copy()
    for g in np.unique(group[hit]):                           # cel shading: compare each pixel with its group's typical light
        m = hit & (group == g)
        ref = np.median(light[m])
        dark = m & (light < ref * 0.86)
        out[m] = LIT[g]; out[dark] = SHADE[g]
    d = depth[..., 0].astype(np.float32) / 255.0              # 1 = near, 0 = far
    fade = np.clip((0.55 - d) / 0.55, 0, 1)[..., None] * 0.55 # atmosphere: far things drift toward the sky colour
    out = np.where(hit[..., None], out * (1 - fade) + SKY.repeat(W, 1) * fade, out)
    # ink: where the group changes, or depth jumps (a silhouette over its own background)
    edge = np.zeros((H, W), bool)
    edge[:, 1:] |= group[:, 1:] != group[:, :-1]; edge[1:, :] |= group[1:, :] != group[:-1, :]
    dz = np.abs(np.diff(d, axis=1, prepend=d[:, :1])) + np.abs(np.diff(d, axis=0, prepend=d[:1, :]))
    edge |= dz > 0.06
    thick = edge.copy(); thick[1:, :] |= edge[:-1, :]; thick[:, 1:] |= edge[:, :-1]   # 2 px line
    out[thick] = out[thick] * 0.15 + INK * 0.85
    out += GRAIN * 3.0
    return np.clip(out, 0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('film'); ap.add_argument('out')
    ap.add_argument('--first', type=int, default=0); ap.add_argument('--count', type=int)
    a = ap.parse_args()
    exe, fps, shots, total = build(a.film, 'cpu')
    count = a.count or total - a.first
    run = lambda p: sp.Popen([str(exe), str(a.first), str(count), str(p), '0'], cwd=exe.parent, stdout=sp.PIPE, bufsize=W * H * 3)
    srcs = {name: run(p) for name, p in (('guide', 0), ('depth', 2), ('ids', 3))}
    ff = sp.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pixel_format', 'rgb24', '-video_size', f'{W}x{H}',
                   '-framerate', str(fps), '-i', 'pipe:0', '-vf', 'format=yuv420p', '-c:v', 'libx264', '-preset', 'medium',
                   '-crf', '18', '-threads', '4', '-movflags', '+faststart', a.out], stdin=sp.PIPE)
    t0 = time.perf_counter()
    for f in range(count):
        frames = {n: np.frombuffer(s.stdout.read(W * H * 3), np.uint8).reshape(H, W, 3) for n, s in srcs.items()}
        ff.stdin.write(stylise(frames['ids'], frames['depth'], frames['guide']).tobytes())
        if f % 60 == 0:
            print(f'frame {f}/{count} {time.perf_counter() - t0:.1f}s', flush=True)
    ff.stdin.close(); ff.wait()
    for s in srcs.values():
        s.wait()
    secs = time.perf_counter() - t0
    print(f'RESULT style pass {count} frames {secs:.1f}s = {secs / count:.3f} s/frame -> {a.out}')


if __name__ == '__main__':
    main()
