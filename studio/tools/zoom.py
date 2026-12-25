"""A zoom through scales in one move, with a scale bar that is always right (tools/zoom/zoom.gd draws it in Godot).

    python -I tools/zoom.py check SPEC.json
    python -I tools/zoom.py render SPEC.json --out OUT_DIR [--res 960x540] [--from N --to M]   -> OUT_DIR/<id>.mp4

A spec (studio/templates/zoom.json):
    {"format": "zoom.v1", "id": "forest_to_atom", "fps": 24, "fov": 50, "seed": 5, "background": "#0d1117",
     "levels": [{"kind": "forest", "width_m": 200, "colour": "#3f6b2c"},
                {"kind": "leaf", "width_m": 0.08, "colour": "#4f8a32"},
                {"kind": "cells", "width_m": 0.0004, "colour": "#6aa84f"},
                {"kind": "molecules", "width_m": 2e-8, "colour": "#9fc5e8"},
                {"kind": "atom", "width_m": 5e-10, "colour": "#8ab4ff"}],
     "keys": [[0, 400], [10, 5e-10], [12, 5e-10], [16, 400]]}

`levels` go from the largest to the smallest; `width_m` is how wide the view is when that level fills it. Each level lies on top of
the one before it at the zoom's centre, so the next one is already in the middle of the picture. `keys` are [seconds, width in view
in metres]; between keys the width changes in log space with a smooth start and stop. Kinds: forest, leaf, cells, molecules, atom, drop (a raindrop on a leaf), water (water molecules).
The bar is a fifth of the view or less: 1, 2 or 5 of the largest unit that fits (m, mm, µm, nm, pm).
"""
import argparse
import json
import math
import shutil
import subprocess as sp
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

KINDS = ('forest', 'leaf', 'cells', 'molecules', 'atom', 'drop', 'water')
UNITS = [(1.0, 'm'), (1e-3, 'mm'), (1e-6, 'µm'), (1e-9, 'nm'), (1e-12, 'pm')]
PROJECT = """config_version=5
[application]
config/name="zoom"
run/main_scene="res://main.tscn"
config/features=PackedStringArray("4.8", "Forward Plus")
[display]
window/size/viewport_width={w}
window/size/viewport_height={h}
window/stretch/mode="viewport"
[rendering]
renderer/rendering_method="forward_plus"
anti_aliasing/quality/msaa_3d=2
"""
SCENE = """[gd_scene load_steps=2 format=3]
[ext_resource type="Script" path="res://zoom.gd" id="1"]
[node name="Zoom" type="Node3D"]
script = ExtResource("1")
"""


def problems(d):
    e = []
    if d.get('format') != 'zoom.v1':
        e.append('format must be "zoom.v1"')
    lv = d.get('levels') or []
    if len(lv) < 2:
        e.append('levels: give two or more, from the largest to the smallest')
    for i, l in enumerate(lv):
        if l.get('kind') not in KINDS:
            e.append(f'level {i + 1}: kind must be one of {", ".join(KINDS)}')
        if not (isinstance(l.get('width_m'), (int, float)) and 1e-13 < l['width_m'] < 1e7):
            e.append(f'level {i + 1}: width_m must be a width in metres')
    w = [l.get('width_m') for l in lv if isinstance(l.get('width_m'), (int, float))]
    if any(b >= a for a, b in zip(w, w[1:])):
        e.append('levels: each must be smaller than the one before it')
    ks = d.get('keys') or []
    if len(ks) < 2 or any(not (isinstance(k, list) and len(k) == 2 and k[1] > 0) for k in ks) or any(b[0] <= a[0] for a, b in zip(ks, ks[1:])):
        e.append('keys: two or more [seconds, width_m], in time order, widths above 0')
    return e


def width_at(keys, t):
    """the width in view at t (the same sums as zoom.gd width_at)"""
    if t <= keys[0][0]:
        return float(keys[0][1])
    for (t0, w0), (t1, w1) in zip(keys, keys[1:]):
        if t < t1:
            u = (t - t0) / max(t1 - t0, 1e-6)
            u = u * u * (3 - 2 * u)
            return math.exp(math.log(w0) + (math.log(w1) - math.log(w0)) * u)
    return float(keys[-1][1])


def nice_bar(width_m):
    """(length in metres, the words) of the scale bar for a view width_m wide (the same sums as zoom.gd nice_bar)"""
    want = width_m / 5.0
    base = 10.0 ** math.floor(math.log10(want))
    pick = base
    for m in (1.0, 2.0, 5.0):
        if m * base <= want * 1.0001:
            pick = m * base
    unit = next((u for u in UNITS if pick >= u[0] * 0.999), UNITS[-1])
    n = pick / unit[0]
    words = f'{round(n)}' if abs(n - round(n)) < 1e-3 else f'{n:.1f}'
    return pick, f'{words} {unit[1]}'


def build(spec_path, proj, res):
    proj = Path(proj)
    proj.mkdir(parents=True, exist_ok=True)
    w, h = res.split('x')
    (proj / 'project.godot').write_text(PROJECT.format(w=w, h=h), encoding='utf-8')
    (proj / 'main.tscn').write_text(SCENE, encoding='utf-8')
    shutil.copyfile(HERE / 'zoom' / 'zoom.gd', proj / 'zoom.gd')
    shutil.copyfile(spec_path, proj / 'spec.json')
    return proj


def render(spec_path, out, res='960x540', start=0, to=None, keep_frames=False):
    from paths import P
    d = json.loads(Path(spec_path).read_text(encoding='utf-8'))
    e = problems(d)
    if e:
        raise SystemExit('ZOOM spec has problems:\n  ' + '\n  '.join(e))
    fps = int(d.get('fps', 24))
    last = int(round(d['keys'][-1][0] * fps)) if to is None else to
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix='zoom_', dir=out))
    proj = build(spec_path, work / 'proj', res)
    frames = work / 'frames'; frames.mkdir()
    n = last - start + 1
    cmd = [P('GODOT'), '--path', str(proj), '--rendering-method', 'forward_plus', '--write-movie', str(frames / 'frame.png'), '--fixed-fps', str(fps),
           '--resolution', res, '--quit-after', str(n + 31), '--', '--spec', 'res://spec.json', '--from', str(start), '--to', str(last)]
    import time
    t0 = time.time()
    r = sp.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=6 * 3600)
    dt = time.time() - t0
    files = sorted(frames.glob('frame*.png'))
    if r.returncode or len(files) < 2:
        raise SystemExit(f'ZOOM render failed ({r.returncode}):\n' + (r.stdout + r.stderr)[-2000:])
    files[0].unlink()                                       # the warm-up frame (zoom.gd)
    for i, f in enumerate(files[1:]):
        f.rename(frames / f'frame{i:08d}.png')
    mp4 = out / f'{d.get("id", "zoom")}.mp4'
    sp.run([P('FFMPEG', 'ffmpeg'), '-y', '-v', 'error', '-framerate', str(fps), '-i', str(frames / 'frame%08d.png'), '-c:v', 'libx264',
            '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', str(mp4)], check=True)
    if keep_frames:
        shutil.copytree(frames, out / 'frames', dirs_exist_ok=True)
    shutil.rmtree(work)
    print(f'ZOOM {d.get("id", "zoom")}: {n} frames in {dt:.0f} s ({dt / max(n, 1):.2f} s a frame) -> {mp4}')
    return mp4


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('check'); a.add_argument('spec')
    a = sub.add_parser('render'); a.add_argument('spec'); a.add_argument('--out', required=True); a.add_argument('--res', default='960x540')
    a.add_argument('--from', dest='start', type=int, default=0); a.add_argument('--to', type=int, default=None); a.add_argument('--keep-frames', action='store_true')
    a = ap.parse_args()
    if a.cmd == 'check':
        e = problems(json.loads(Path(a.spec).read_text(encoding='utf-8')))
        print('ZOOM ok' if not e else 'ZOOM has problems:\n  ' + '\n  '.join(e))
        return 1 if e else 0
    render(a.spec, a.out, a.res, a.start, a.to, a.keep_frames)
    return 0


if __name__ == '__main__':
    sys.exit(main())
