"""Shot spec -> cpp-motion-guide previz (the WHITEOUT grey box), with no C++ to write.

    python -I tools/previz2godot/spec2cmg.py render SPEC.json --pass guide|wire|depth|ids --out OUT.mp4
                                              [--renderer cpu|d3d] [--first F --count N] [--bake BAKE.bin]
    python -I tools/previz2godot/spec2cmg.py frames SPEC.json --pass ids --frames 0,120,240 --out-dir DIR
    python -I tools/previz2godot/spec2cmg.py info SPEC.json

1. shotspec.py evaluates every frame once (objects, shapes, camera) and this script writes a bake file
   (format in cmg_film/film.cpp), converted to the renderer's Y-up metres.
2. cmg_film/film.cpp, a generic film, is built once with MinGW through catalogue/cpp-motion-guide/cmg.py
   and reads the bake from SHOTSPEC_BAKE, so a changed spec re-renders in seconds without a rebuild.
3. 'frames' writes exact raw RGB PNGs of chosen frames (no video compression), for compare.py.
"""
import argparse, os, struct, subprocess as sp, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(STUDIO / 'catalogue' / 'cpp-motion-guide')); sys.path.insert(0, str(STUDIO / 'tools'))
import shotspec as ss  # noqa: E402
import cmg  # noqa: E402
from paths import out_dir  # noqa: E402

FILM = HERE / 'cmg_film'
PRIM = {'box': 0, 'ball': 1, 'cyl': 2}


def shape_list(spec):
    out = []
    for o in spec.order:
        for i, sh in enumerate(o.get('shapes', [])):
            out.append((o, i, sh))
    return out


def write_bake(spec, path, floor=True, floor_color='#E9E2D4'):
    shapes = shape_list(spec)
    with open(path, 'wb') as f:
        f.write(b'SSB1')
        f.write(struct.pack('<5iI', spec.fps, spec.frames, len(spec.shots), len(shapes), 1 if floor else 0, ss.color_int(floor_color)))
        for s in spec.shots:
            n = max(1, int(round((s['to_s'] - s['from_s']) * spec.fps)))
            f.write(struct.pack('<48si', s['name'].encode()[:47], n))
        for o, i, sh in shapes:
            size = sh['size']
            if sh['prim'] == 'box':
                sz = ss.s_zy(size)
            elif sh['prim'] == 'ball':
                sz = [v / 2 for v in ss.s_zy(size)]
            else:   # cylinder: radius, height (along local Y after conversion)
                sz = [size[0] / 2, size[2], 0.0]
            f.write(struct.pack('<iiI3f', PRIM[sh['prim']], spec.group_id(o), ss.color_int(sh.get('color', o.get('color', '#9aa3ad'))), *sz))
        local = {}
        for o, i, sh in shapes:
            local[(o['name'], i)] = ss.trs(sh.get('at', [0, 0, 0]), sh.get('rot', [0, 0, 0]), [1, 1, 1])
        for fr in range(spec.frames):
            t = fr / spec.fps
            cam = spec.camera(t)
            f.write(struct.pack('<8f', *ss.p_zy(cam['position']), *ss.p_zy(cam['target']), cam['lens'], ss.math.radians(cam['roll'])))
            world = spec.world_all(t)
            for o, i, sh in shapes:
                w, vis = world[o['name']]
                b, org = ss.compose(w, local[(o['name'], i)])
                by = ss.basis_zy(b)
                cols = [by[r][c] for c in range(3) for r in range(3)]
                f.write(struct.pack('<13f', 1.0 if vis and not o.get('hidden_in_previz') else 0.0, *cols, *ss.p_zy(org)))
    return len(shapes)


def prepare(spec_path, bake=None):
    spec = ss.Spec(spec_path)
    bake = Path(bake) if bake else out_dir('round3', 'previz') / f"{spec.d['id']}.ssb"
    bake.parent.mkdir(parents=True, exist_ok=True)
    t = time.perf_counter()
    n = write_bake(spec, bake, spec.d.get('floor', True), spec.d.get('floor_color', '#E9E2D4'))
    print(f'bake {bake} ({spec.frames} frames, {n} shapes) in {time.perf_counter() - t:.1f}s')
    os.environ['SHOTSPEC_BAKE'] = str(bake)
    return spec, bake


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['render', 'frames', 'info'])
    ap.add_argument('spec')
    ap.add_argument('--pass', dest='pas', default='guide', choices=list(cmg.PASSES))
    ap.add_argument('--renderer', default='cpu', choices=['cpu', 'd3d'])
    ap.add_argument('--first', type=int); ap.add_argument('--count', type=int)
    ap.add_argument('--out'); ap.add_argument('--bake')
    ap.add_argument('--frames', default='0'); ap.add_argument('--out-dir')
    a = ap.parse_args()
    spec, bake = prepare(a.spec, a.bake)
    if a.cmd == 'info':
        exe, fps, shots, total = cmg.build(FILM, a.renderer)
        print(f'{exe.name}: {fps} fps, {total} frames, shots {shots}')
    elif a.cmd == 'render':
        cmg.render(FILM, a.pas, a.renderer, a.out, None, a.first, a.count)
    else:
        from PIL import Image
        exe, fps, shots, total = cmg.build(FILM, a.renderer)
        od = Path(a.out_dir); od.mkdir(parents=True, exist_ok=True)
        for fr in [int(x) for x in a.frames.split(',')]:
            raw = sp.run([str(exe), str(fr), '1', str(cmg.PASSES[a.pas]), '0'], cwd=exe.parent, capture_output=True, check=True).stdout
            Image.frombytes('RGB', (1920, 1080), raw[:1920 * 1080 * 3]).save(od / f'cmg_{a.pas}_{fr:05d}.png')
            print('frame', fr, '->', od / f'cmg_{a.pas}_{fr:05d}.png')
