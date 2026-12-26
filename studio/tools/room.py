"""A room from measurements (cloud batch 34): walls, floor and ceiling from plain numbers in the script, with doors and
windows cut where they are asked for and furniture as named boxes (or props of the script). No picture is read.

In a video script a place's set piece can be a room:
    {"id": "study", "at": [0, 0], "room": {
        "width_m": 4.0, "length_m": 5.0, "height_m": 2.6,            width across (x), length away from the camera (y), height
        "wall_m": 0.15, "ceiling": true,                              wall thickness (default 0.15), a ceiling (default yes)
        "openings": [{"kind": "door", "wall": "front", "at_m": 0.5, "width_m": 0.9, "height_m": 2.0},
                     {"kind": "window", "wall": "back", "at_m": 1.2, "width_m": 1.6, "height_m": 1.2, "sill_m": 0.9}],
        "furniture": [{"name": "desk", "size_m": [1.4, 0.7, 0.75], "at": [1.0, 1.6], "turn_deg": 0},
                      {"name": "lamp", "prop": "lamp", "at": [-1.4, 2.0]}]}}
The walls are front (nearest the default camera, at -y), back, left (-x) and right (+x). An opening's at_m is where it begins
along its wall, in metres from the wall's left end as you look at the room from the front: from the left side for the front
and back walls, from the front for the left and right walls. A furniture's at is its middle on the floor, in metres from the
room's middle (x right, y away from the camera), size_m [across, deep, high], turned by turn_deg like a cast's face_deg.
A piece with "prop" is that prop of the script, stood there instead of a box.

    python -I tools/room.py ROOM.json --out room.glb          build one from a JSON file of the room's numbers
    python -I tools/room.py ROOM.json --check                 only say what is impossible

The GLB is in metres, Y up, the back wall toward -Z, centred on the room's middle, like tools/floorplan.py; its floor stands
3 cm above the ground (LIFT), with a slab under it down into the land, so uneven land never shows through.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

WALLS = ('front', 'back', 'left', 'right')
COLOURS = {'walls': [0.86, 0.82, 0.74, 1.0], 'floor': [0.48, 0.36, 0.25, 1.0], 'ceiling': [0.93, 0.92, 0.89, 1.0]}
WOOD = [0.55, 0.40, 0.27]
LIFT = 0.03          # the floor stands this far above the ground, so uneven land never shows through it


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def wall_length(r, wall):
    return float(r['width_m']) if wall in ('front', 'back') else float(r['length_m'])


def problems(r, where='room', props=()):
    """every impossible number of a room, each in a plain sentence"""
    e = []
    if not isinstance(r, dict):
        return [f'{where}: room must be an object with width_m, length_m and height_m']
    for k, lo, hi in (('width_m', 1.0, 100.0), ('length_m', 1.0, 100.0), ('height_m', 1.8, 30.0)):
        v = r.get(k)
        if not _num(v):
            e.append(f'{where}: room {k} must be a number of metres; it says {v!r}')
        elif not lo <= v <= hi:
            e.append(f'{where}: room {k} is {v} m; a room needs {lo} to {hi} m')
    if e:
        return e
    t = r.get('wall_m', 0.15)
    if not _num(t) or not 0.02 <= t <= min(1.0, r['width_m'] / 4, r['length_m'] / 4):
        e.append(f'{where}: wall_m is {t!r}; a wall can be 0.02 m to {min(1.0, r["width_m"] / 4, r["length_m"] / 4):.2f} m thick here')
    spans = {w: [] for w in WALLS}
    for i, o in enumerate(r.get('openings', [])):
        name = f'{where}: opening {i + 1} ({o.get("kind", "?")} in the {o.get("wall", "?")} wall)'
        if o.get('kind') not in ('door', 'window'):
            e.append(f'{name}: kind must be door or window; it says {o.get("kind")!r}'); continue
        if o.get('wall') not in WALLS:
            e.append(f'{name}: wall must be front, back, left or right; it says {o.get("wall")!r}'); continue
        bad = [k for k in ('at_m', 'width_m', 'height_m') if not _num(o.get(k))]
        if bad:
            e.append(f'{name}: {", ".join(bad)} must be numbers of metres'); continue
        L, H = wall_length(r, o['wall']), float(r['height_m'])
        sill = float(o.get('sill_m', 0.0 if o['kind'] == 'door' else 0.9))
        if o['width_m'] <= 0 or o['height_m'] <= 0:
            e.append(f'{name}: width_m and height_m must be more than 0')
            continue
        if o['at_m'] < 0:
            e.append(f'{name}: at_m is {o["at_m"]} m; it must be 0 or more (the wall\'s left end)')
        if o['at_m'] + o['width_m'] > L:
            e.append(f'{name}: it runs from {o["at_m"]} to {o["at_m"] + o["width_m"]:g} m, past the end of its {L:g} m wall')
        if o['kind'] == 'window' and sill <= 0:
            e.append(f'{name}: sill_m is {sill} m; a window\'s sill must be above the floor (a door has none)')
        if sill + o['height_m'] > H - 0.05:
            e.append(f'{name}: its top is at {sill + o["height_m"]:g} m, not below the {H:g} m ceiling')
        if o['kind'] == 'door' and o['height_m'] < 1.5:
            e.append(f'{name}: a door {o["height_m"]} m high is too low to walk through (1.5 m at least)')
        for a, b, j in spans[o['wall']]:
            if o['at_m'] < b and a < o['at_m'] + o['width_m']:
                e.append(f'{name}: it overlaps opening {j + 1} in the same wall')
        spans[o['wall']].append((o['at_m'], o['at_m'] + o['width_m'], i))
    W2, L2, H = r['width_m'] / 2, r['length_m'] / 2, float(r['height_m'])
    for i, f in enumerate(r.get('furniture', [])):
        name = f'{where}: furniture {f.get("name") or i + 1}'
        if not f.get('name'):
            e.append(f'{where}: furniture {i + 1} needs a name')
        at = f.get('at')
        if not (isinstance(at, list) and len(at) == 2 and all(_num(v) for v in at)):
            e.append(f'{name}: at must be [x, y] in metres from the room\'s middle'); continue
        if 'prop' in f:
            if props and f['prop'] not in props:
                e.append(f'{name}: there is no prop "{f["prop"]}" in the script')
            if not (abs(at[0]) < W2 and abs(at[1]) < L2):
                e.append(f'{name}: it stands at {at}, outside the room ({r["width_m"]:g} by {r["length_m"]:g} m)')
            continue
        s = f.get('size_m')
        if not (isinstance(s, list) and len(s) == 3 and all(_num(v) for v in s)):
            e.append(f'{name}: size_m must be [across, deep, high] in metres'); continue
        if min(s) <= 0:
            e.append(f'{name}: size_m {s} has a side of 0 or less')
            continue
        if s[2] > H:
            e.append(f'{name}: it is {s[2]} m high, taller than the {H:g} m room')
        cx, cy = _footprint(f)
        if cx.max() > W2 + 1e-6 or -cx.min() > W2 + 1e-6 or cy.max() > L2 + 1e-6 or -cy.min() > L2 + 1e-6:
            e.append(f'{name}: at {at} and {s[0]:g} by {s[1]:g} m it pokes through a wall of the {r["width_m"]:g} by {r["length_m"]:g} m room')
    return e


def _footprint(f):
    """the four corners of a box on the floor, in room metres (x, y), after its turn"""
    w, d = f['size_m'][0] / 2, f['size_m'][1] / 2
    a = math.radians(f.get('turn_deg', 0))
    c, s = math.cos(a), math.sin(a)
    xs = np.array([-w, w, w, -w]); ys = np.array([-d, -d, d, d])
    return f['at'][0] + xs * c - ys * s, f['at'][1] + xs * s + ys * c


def _wall(parts, x0, x1, z0, z1, H, cuts, along):
    """one wall from x0..x1, z0..z1 (GLB axes), with cuts [(a, b, bottom, top)] measured along `along` ('x' or '-z')"""
    from floorplan import box_mesh
    L = (x1 - x0) if along == 'x' else (z1 - z0)

    def piece(a, b, y0, y1):
        if b - a < 1e-6 or y1 - y0 < 1e-6:
            return
        if along == 'x':
            parts['walls'].append(box_mesh(x0 + a, x0 + b, y0, y1, z0, z1))
        else:                                       # along -z: from the front (z1) back
            parts['walls'].append(box_mesh(x0, x1, y0, y1, z1 - b, z1 - a))
    pos = 0.0
    for a, b, lo, hi in sorted(cuts):
        piece(pos, a, 0.0, H)
        piece(a, b, 0.0, lo)
        piece(a, b, hi, H)
        pos = b
    piece(pos, L, 0.0, H)


def build(r, out):
    """write the room's GLB; returns a report"""
    W, L, H, t = float(r['width_m']), float(r['length_m']), float(r['height_m']), float(r.get('wall_m', 0.15))
    parts = {'walls': [], 'floor': [], 'ceiling': []}
    from floorplan import box_mesh
    cuts = {w: [] for w in WALLS}
    for o in r.get('openings', []):
        sill = float(o.get('sill_m', 0.0 if o['kind'] == 'door' else 0.9))
        a = float(o['at_m'])
        cuts[o['wall']].append((a, a + float(o['width_m']), sill, sill + float(o['height_m'])))
    # the front and back walls run the full outside width (they cover the corners), measured from the inside left
    _wall(parts, -W / 2 - t, W / 2 + t, L / 2, L / 2 + t, H, [(a + t, b + t, lo, hi) for a, b, lo, hi in cuts['front']], 'x')
    _wall(parts, -W / 2 - t, W / 2 + t, -L / 2 - t, -L / 2, H, [(a + t, b + t, lo, hi) for a, b, lo, hi in cuts['back']], 'x')
    _wall(parts, -W / 2 - t, -W / 2, -L / 2, L / 2, H, cuts['left'], '-z')
    _wall(parts, W / 2, W / 2 + t, -L / 2, L / 2, H, cuts['right'], '-z')
    parts['floor'].append(box_mesh(-W / 2 - t, W / 2 + t, -0.3, 0.0, -L / 2 - t, L / 2 + t))         # down into the land
    if r.get('ceiling', True):
        parts['ceiling'].append(box_mesh(-W / 2 - t, W / 2 + t, H, H + t, -L / 2 - t, L / 2 + t))
    furn = []
    for f in r.get('furniture', []):
        if 'prop' in f:
            continue
        w, d, h = (float(v) for v in f['size_m'])
        p, n, tri = box_mesh(-w / 2, w / 2, 0.0, h, -d / 2, d / 2)
        a = math.radians(f.get('turn_deg', 0))
        c, s = math.cos(a), math.sin(a)
        # room (x, y) -> GLB (x, -z); a turn like face_deg turns about the vertical axis
        tp = [(x * c + z * s + f['at'][0], y, -x * s + z * c - f['at'][1]) for x, y, z in p]
        tn = [(x * c + z * s, y, -x * s + z * c) for x, y, z in n]
        furn.append((f['name'], (tp, tn, tri), list(f.get('colour', WOOD)) + [1.0]))
    lift = lambda m: ([(x, y + LIFT, z) for x, y, z in m[0]], m[1], m[2])          # noqa: E731
    parts = {k: [lift(m) for m in v] for k, v in parts.items()}
    furn = [(nm, lift(m), col) for nm, m, col in furn]
    write_glb(out, parts, furn)
    return {'size_m': [W, L, H], 'walls': len(parts['walls']), 'openings': sum(len(v) for v in cuts.values()),
            'furniture': [f[0] for f in furn], 'glb': str(out)}


def floors(set_pieces, objects):
    """cloud batch 37: each room's floor in the stage, from the place's set pieces and the env's objects (where each room
    stands): (x, y, floor height, half width, half length, cos, sin of its turn). The floor stands LIFT above the ground at
    the room's middle, so what stands inside stands on the floor, not 3 cm down in it."""
    at = {o.get('id'): o for o in objects if o.get('kind') == 'set_piece'}
    out = []
    for p in set_pieces:
        r, o = p.get('room'), at.get(p.get('id'))
        if not isinstance(r, dict) or not o:
            continue
        t = float(r.get('wall_m', 0.15))
        a = math.radians(o.get('rot', [0, 0, 0])[2])
        out.append((o['pos'][0], o['pos'][1], o['pos'][2] + LIFT, float(r['width_m']) / 2 + t, float(r['length_m']) / 2 + t, math.cos(a), math.sin(a)))
    return out


def floor_at(fl, x, y):
    """the height of the room floor under (x, y), or None outside every room"""
    for cx, cy, z, hw, hl, c, s in fl:
        dx, dy = x - cx, y - cy
        if abs(dx * c + dy * s) <= hw and abs(-dx * s + dy * c) <= hl:
            return z
    return None


def props_of(r, at, face_deg, ground_z):
    """the furniture that is a prop of the script: (name, prop id, stage position, turn), the room set at `at`, turned face_deg;
    on the floor, LIFT above the ground under the room's middle (cloud batch 37)"""
    a = math.radians(face_deg)
    c, s = math.cos(a), math.sin(a)
    out = []
    for f in r.get('furniture', []):
        if 'prop' in f:
            x, y = f['at']
            out.append((f.get('name', f['prop']), f['prop'], [round(at[0] + x * c - y * s, 3), round(at[1] + x * s + y * c, 3), round(ground_z + LIFT, 3)],
                        face_deg + f.get('turn_deg', 0)))
    return out


def write_glb(out, parts, furniture=()):
    from layers import acc_add
    from rig_clips import write_glb as wg
    doc = {'asset': {'version': '2.0', 'generator': 'video-lab room.py'}, 'scene': 0, 'scenes': [{'nodes': []}],
           'nodes': [], 'meshes': [], 'materials': [], 'accessors': [], 'bufferViews': []}
    binc = bytearray()
    items = [(name, meshes, COLOURS[name]) for name, meshes in parts.items() if meshes] + [(n, [m], col) for n, m, col in furniture]
    for name, meshes, colour in items:
        p, n, t = [], [], []
        for mp, mn, mt in meshes:
            base = len(p)
            p += mp
            n += mn
            t += [(a + base, b + base, c + base) for a, b, c in mt]
        doc['materials'].append({'name': name, 'pbrMetallicRoughness': {'baseColorFactor': colour, 'metallicFactor': 0, 'roughnessFactor': 0.85}})
        prim = {'attributes': {'POSITION': acc_add(doc, binc, np.array(p, np.float32), 'VEC3', target=34962),
                               'NORMAL': acc_add(doc, binc, np.array(n, np.float32), 'VEC3', target=34962)},
                'indices': acc_add(doc, binc, np.array(t, np.uint32).reshape(-1, 1), 'SCALAR', 5125, target=34963),
                'material': len(doc['materials']) - 1}
        doc['meshes'].append({'name': name, 'primitives': [prim]})
        doc['nodes'].append({'name': name, 'mesh': len(doc['meshes']) - 1})
        doc['scenes'][0]['nodes'].append(len(doc['nodes']) - 1)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    wg(out, doc, binc)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('room'); ap.add_argument('--out'); ap.add_argument('--check', action='store_true')
    a = ap.parse_args(argv)
    r = json.loads(Path(a.room).read_text(encoding='utf-8'))
    r = r.get('room', r)
    bad = problems(r)
    for b in bad:
        print('ROOM ' + b)
    if bad or a.check:
        return 1 if bad else 0
    if not a.out:
        ap.error('give --out')
    print('ROOM ' + json.dumps(build(r, a.out)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
