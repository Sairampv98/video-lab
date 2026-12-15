"""Build and render cpp-motion-guide films on Windows with MinGW g++ (no MSVC needed).

The upstream launcher (guide.py) calls engine/compile.cmd, which needs Visual Studio's `cl`.
This script does the same two builds with g++:
  1. the renderer library  Guide.dll  (cpu.cpp = software rasteriser, or renderer.cpp = Direct3D 11)
  2. one film program       <film>.exe (your film.cpp, linked against Guide.dll)
then runs `<film>.exe first count pass clean`, which writes raw 1920x1080 RGB frames to stdout,
and pipes them into ffmpeg -> H.264 MP4. Nothing is buffered: one frame per worker in memory.

Passes (the WHITEOUT idea): guide = shaded grey-box with fog and shadow, wire = outlines,
depth = white near / black far, ids = flat colour per object group (a matte for compositing).

Usage:
  python cmg.py build  <film_dir> [--renderer cpu|d3d]
  python cmg.py info   <film_dir>
  python cmg.py render <film_dir> --pass guide|wire|depth|ids|clean [--renderer cpu|d3d] [--shot N | --first F --count N] --out x.mp4
"""
import argparse, hashlib, os, subprocess as sp, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
VENDOR = HERE.parents[1] / 'vendor' / 'cpp-motion-guide'
ENGINE = VENDOR / 'engine'
BUILD = HERE / '.build'
PASSES = {'guide': 0, 'clean': 0, 'wire': 1, 'depth': 2, 'ids': 3}
GXX = ['g++', '-std=c++17', '-O2', '-ffast-math', '-static']


def sha(paths):
    h = hashlib.sha256()
    for p in paths:
        h.update(Path(p).read_bytes())
    return h.hexdigest()[:12]


def build(film_dir, renderer):
    film_dir = Path(film_dir).resolve()
    lib_dir = BUILD / renderer
    lib_dir.mkdir(parents=True, exist_ok=True)
    dll = lib_dir / 'Guide.dll'
    if not dll.exists():
        t = time.perf_counter()
        if renderer == 'cpu':
            cmd = GXX + ['-shared', '-DBUILD_GUIDE', '-o', dll, ENGINE / 'cpu.cpp', f'-Wl,--out-implib,{lib_dir / "libGuide.a"}']
        else:   # MSVC compiles SSE intrinsics without flags; g++ needs them switched on
            cmd = GXX + ['-mssse3', '-msse4.1', '-shared', '-o', dll, ENGINE / 'renderer.cpp',
                         '-ld3d11', '-ldxgi', '-ld3dcompiler', f'-Wl,--out-implib,{lib_dir / "libGuide.a"}']
            (lib_dir / 'preview.hlsl').write_bytes((ENGINE / 'preview.hlsl').read_bytes())
        sp.run([str(c) for c in cmd], check=True)
        print(f'built {renderer} renderer in {time.perf_counter() - t:.1f}s')
    src = film_dir / 'film.cpp'
    exe = lib_dir / f'{film_dir.name}-{sha([src, ENGINE / "scene.hpp", ENGINE / "film.hpp"])}.exe'
    if not exe.exists():
        t = time.perf_counter()
        sp.run([str(c) for c in GXX + [f'-I{ENGINE}', '-o', exe, src, f'-L{lib_dir}', '-lGuide']], check=True)
        print(f'built film {exe.name} in {time.perf_counter() - t:.1f}s')
    lines = sp.check_output([str(exe)], cwd=lib_dir).decode().split('\n')
    fps = int(lines[0]); shots = []; first = 0
    for ln in lines[1:]:
        if ln.strip():
            n, name = ln.split('\t', 1)
            shots.append((name.strip(), first, int(n))); first += int(n)
    return exe, fps, shots, first


def render(film_dir, pas, renderer, out, shot=None, first=None, count=None):
    exe, fps, shots, total = build(film_dir, renderer)
    if shot:
        _, first, count = shots[shot - 1]
    first = first or 0
    count = count or total - first
    args = [str(exe), str(first), str(count), str(PASSES[pas]), '1' if pas == 'clean' else '0']
    ff = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pixel_format', 'rgb24', '-video_size', '1920x1080',
          '-framerate', str(fps), '-i', 'pipe:0', '-vf', 'scale=out_color_matrix=bt709:flags=lanczos,format=yuv420p',
          '-c:v', 'libx264', '-preset', 'fast', '-crf', '16', '-threads', '4', '-color_primaries', 'bt709',
          '-colorspace', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', out]
    t = time.perf_counter()
    src = sp.Popen(args, cwd=exe.parent, stdout=sp.PIPE)
    enc = sp.run(ff, stdin=src.stdout)
    src.stdout.close(); src.wait()
    secs = time.perf_counter() - t
    if src.returncode or enc.returncode:
        sys.exit(f'renderer {src.returncode}, ffmpeg {enc.returncode}')
    print(f'RESULT {renderer} {pas} {count} frames {secs:.2f}s = {secs / count:.4f} s/frame -> {out}')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['build', 'info', 'render'])
    ap.add_argument('film')
    ap.add_argument('--renderer', default='cpu', choices=['cpu', 'd3d'])
    ap.add_argument('--pass', dest='pas', default='guide', choices=list(PASSES))
    ap.add_argument('--shot', type=int)
    ap.add_argument('--first', type=int)
    ap.add_argument('--count', type=int)
    ap.add_argument('--out')
    a = ap.parse_args()
    if a.cmd == 'render':
        render(a.film, a.pas, a.renderer, a.out, a.shot, a.first, a.count)
    else:
        exe, fps, shots, total = build(a.film, a.renderer)
        print(f'{exe.name}: {fps} fps, {total} frames')
        for i, (n, f, c) in enumerate(shots, 1):
            print(f'  shot {i:02d} {n:24s} first {f:5d} frames {c}')
