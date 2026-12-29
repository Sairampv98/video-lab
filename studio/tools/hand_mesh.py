"""Real hands for realistic people: astra-hand's mesh (MIT) in place of the hands sheet3d built. A step after the build, like gnm_head.py.

    python -I tools/hand_mesh.py put --model rigged.glb --out hands.glb [--size film|game|N] [--preset woman] [--set tendons=0.5 ...]
    python -I tools/hand_mesh.py info                 the kit: sizes, presets, the sliders with their ranges
    python -I tools/hand_mesh.py picture [SCRIPT.json CHARACTER] [--set size=1.1 ..] --out hand.png   the right hand, no Godot
    python -I tools/hand_mesh.py sculpt SCRIPT.json CHARACTER saved.glb --out OUT   keep a hand sculpted in Blender
    python -I tools/hand_mesh.py presets --out presets.png   every preset open and as a fist

Batch 79: one kit for every kind of character that has hands (docs/research/2026-12-28-laptop/HANDS_79.md has the table of the 24 kinds).
Presets of the same mesh (man, woman, child, old, heavy, elf, dwarf, orc, giant, zombie, android with grooves at the joints, beast,
lizard, demon, cartoon_four); "fingers": 3, 4 or 6 take another kit mesh (assets/hands/make_fingers.py): whole fingers left out, or a
sixth beside the little one (bones extra_1..3); the bone names stay, the movements skip what is not there. Every arm that ends in
a hand bone (hand_l, hand_r, hand_l2 ...) gets a hand; a name that starts with l is a left one.

The hand is made again every time from the untouched kit (studio/assets/hands) and a few numbers, so nothing is changed for good.
The numbers come from the "hands" section of the character's edit file (tools/char_edit.py): the models step (script3d.py) calls
apply() after every build when that section is there, so the hands survive a rebuild from new pictures, and taking the section out
gives sheet3d's own hands back. Both hands follow one set of numbers; "l" or "r" in the section changes one side only. The sliders
(SLIDERS: size, palm, fingers, tips, tendons, veins, knuckles, creases, plumpness, nails up to a claw, colours, wrist) are applied to
the kit hand and its bones together, so the joints stay inside the knuckles and the clips still fit. A hand sculpted in Blender and
saved with the same points is kept as a difference on top of the sliders (models_edit/<character>_hands.glb; `sculpt`). Without
the section, or with --model and --set by hand, nothing else changes.

What it does, for each hand of the model that has a hand bone and five fingers (hand_l, thumb_1_l .. pinky_3_l):
1. The kit hand is turned so that its wrist, middle knuckle and the line from index to little finger agree with the old hand's, and
   scaled to 0.108 of the person's height from wrist to middle fingertip. The left hand is the right one mirrored.
2. The character's finger bones keep their names but get the kit hand's own rests (where its mesh has its joints); new inverse bind
   matrices. Clips that curl fingers about their own axes (rig_clips.py, hand_rig.gd) work on the new rests unchanged.
3. The wrist: the kit hand is cut 8 mm under the place where the old hand began, below that point it is drawn in to lie inside the arm
   or the sleeve, and over the 16 mm above it its section goes over into the old hand's top ring, shape and bone weights included,
   so there is no step and nothing shows through a sleeve.
4. Colour: the old hand's skin colour, darkened in creases as astra's field shades it; the nails a little lighter. A normal map holds
   what the smaller mesh loses (from the full mesh) and astra's own skin relief: palm lines, knuckle creases.
5. The thumb web gets smoother weights, so the skin there does not fold into a sharp edge when the thumb crosses the palm.
6. astra's 8 movements become clips for the fingers of both hands: fingers_wave, fingers_rps ... (finger bones only).
grip_l and grip_r are not moved. Drawn and cartoon characters, gloves, paws and hands of fewer than five fingers keep their hands:
this step is only called for realistic people.
"""
import argparse, io, json, sys, time
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rig_clips as rc  # noqa: E402

KIT = HERE.parent / 'assets' / 'hands'
SIZES = {'film': 8000, 'game': 2000}              # triangles a hand: the row of pictures in batch 73 (docs/research/2026-12-28-laptop/HANDS_73.md)
MAP = {2000: 512, 4000: 1024, 8000: 1024, 16000: 2048, 'full': 2048}
FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky')
KIT_BONE = {f'{f}_{i}': f'{f}_0{i}_r' for f in FINGERS + ('extra',) for i in (1, 2, 3)}
KITS = {5: 'hand_kit.npz', 3: 'hand_kit_f3.npz', 4: 'hand_kit_f4.npz', 6: 'hand_kit_f6.npz'}   # fingers, thumb counted (batch 79)
# the sliders (batch 78): name: (lowest, highest, default, what it changes). Proportions move the finger bones too, so the joints
# stay inside the knuckles; the relief is the smooth hand plus differences stored for each point (tendons, knuckles, creases)
SLIDERS = {
    'size': (.8, 1.25, 1., 'the whole hand, wrist to fingertip'),
    'palm_width': (.8, 1.25, 1., 'the palm, across'),
    'palm_thickness': (.75, 1.35, 1., 'the palm, back to front'),
    'finger_length': (.8, 1.25, 1., 'all fingers and the thumb, longer or shorter'),
    'finger_thickness': (.75, 1.4, 1., 'all fingers and the thumb, thicker or thinner'),
    **{f'{f}_{w}': ((.8, 1.25) if w == 'length' else (.75, 1.4)) + (1., f'the {f} only, {"longer" if w == "length" else "thicker"} at 1+')
       for f in FINGERS for w in ('length', 'thickness')},
    'tips': (-1., 1., 0., 'fingertips: -1 pointed, 1 blunt'),
    'tendons': (0., 2., 1., 'the tendons on the back of the hand'),
    'veins': (0., 2., 1., 'the veins and fine skin on the back of the hand (in the normal map)'),
    'knuckles': (0., 2., 1., 'the bumps of the knuckles'),
    'creases': (0., 2., 1., 'the palm lines and the creases of the fingers'),
    'plump': (-1., 1., 0., 'bony at -1, plump at 1'),
    'nail_length': (0., 1., 0., 'nails grown past the fingertip; 1 is 12 mm on a hand of 19 cm'),
    'nail_shape': (0., 1., 0., 'grown nails: 0 rounded, 1 a pointed claw that bends down'),
    'wrist_width': (.8, 1.25, 1., 'the wrist just above where the arm or sleeve ends'),
    'thumb_in': (-10., 30., 12., 'the thumb at rest, degrees towards the fingers'),
    'thumb_down': (-10., 18., 9., 'the thumb at rest, degrees towards the palm'),
    'nail_light': (0., .6, .18, 'how much lighter the nails are than the skin, when no nail colour is given'),
    'joint_lines': (0., 1., 0., 'grooves round every finger joint, in the normal map (an android\'s hand)'),
    'fingers': (3, 6, 5, 'fingers, the thumb counted: 3 and 4 leave whole fingers out, 6 has a sixth beside the little one'),
}
COLOURS = ('colour', 'nail_colour')               # "#rrggbb"; left out: the old hand's skin colour, the nails a little lighter
OTHER = ('preset', 'mesh', 'sculpt', 'l', 'r')    # the other keys of an edit file's "hands" section
DEFAULTS = {**{k: v[2] for k, v in SLIDERS.items()}, 'length': 0.108}
# presets (batch 79): a named set of the numbers above, on the one kit hand; the colour comes from the character's own skin, and
# fur, scales and the like from its material. The four-fingered and other hands are presets with "fingers"
PRESETS = {
    'man': {},
    'woman': {'tendons': .45, 'veins': .5, 'knuckles': .6},
    'child': {'plump': .7, 'tendons': 0., 'veins': 0., 'knuckles': .25, 'creases': .5, 'finger_length': .9, 'palm_thickness': 1.1,
              'finger_thickness': 1.05, 'tips': .5},
    'old': {'plump': -.8, 'tendons': 1.7, 'veins': 1.9, 'knuckles': 1.7, 'creases': 1.9, 'finger_thickness': .9},
    'heavy': {'plump': 1., 'finger_thickness': 1.3, 'palm_width': 1.15, 'palm_thickness': 1.3, 'tendons': .15, 'veins': .3, 'knuckles': .4,
              'tips': .4},
    'elf': {'finger_length': 1.2, 'finger_thickness': .82, 'palm_width': .88, 'palm_thickness': .9, 'tips': -.6, 'tendons': .4,
            'veins': .35, 'knuckles': .5, 'nail_length': .15},
    'dwarf': {'size': 1.2, 'finger_length': .85, 'finger_thickness': 1.3, 'palm_width': 1.2, 'palm_thickness': 1.25, 'tips': .8,
              'knuckles': 1.5, 'tendons': 1.3, 'veins': 1.2, 'plump': .3},
    'orc': {'size': 1.15, 'finger_thickness': 1.25, 'palm_width': 1.15, 'palm_thickness': 1.15, 'knuckles': 1.8, 'tendons': 1.6,
            'veins': 1.5, 'nail_length': .35, 'nail_shape': .5, 'tips': -.2},
    'giant': {'size': 1.1, 'palm_thickness': 1.3, 'finger_thickness': 1.3, 'palm_width': 1.1, 'knuckles': 1.6, 'creases': 1.6,
              'tendons': 1.2},
    'zombie': {'plump': -1., 'tendons': 2., 'veins': 1.6, 'knuckles': 2., 'creases': 1.8, 'finger_thickness': .8, 'nail_length': .3,
               'nail_shape': .3, 'nail_colour': '#6b5b45'},
    'android': {'tendons': 0., 'veins': 0., 'knuckles': .15, 'creases': 0., 'plump': .2, 'tips': .3, 'joint_lines': 1.},
    'beast': {'knuckles': 1.4, 'finger_thickness': 1.15, 'palm_thickness': 1.15, 'tips': -.5, 'nail_length': 1., 'nail_shape': 1.},
    'lizard': {'fingers': 4, 'finger_length': 1.1, 'finger_thickness': .9, 'knuckles': 1.3, 'creases': 1.4, 'nail_length': .8,
               'nail_shape': 1., 'tips': -.6},
    'demon': {'finger_length': 1.18, 'finger_thickness': .9, 'knuckles': 1.5, 'tendons': 1.5, 'tips': -.8, 'nail_length': 1.,
              'nail_shape': .9},
    'cartoon_four': {'fingers': 4, 'plump': .8, 'tendons': 0., 'veins': 0., 'knuckles': 0., 'creases': .2, 'finger_thickness': 1.3,
                     'tips': 1.},
}
WRIST_IN, WRIST_BLEND = 0.008, 0.016
NAIL_GROW = 0.012                                 # metres a nail grows at nail_length 1, on the kit's hand (190 mm)


class Refused(Exception):
    """a sculpted hand that does not fit, in one sentence for a person"""


def colour(v):
    """'#rrggbb' or [r, g, b] (0..1, as seen) to linear 0..1 RGB, or None"""
    if v is None:
        return None
    if isinstance(v, str):
        v = v.lstrip('#')
        v = [int(v[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return np.asarray(v, float) ** 2.2


def problems(h):
    """mistakes in an edit file's "hands" section (a dict), each as words for a sentence; [] when it is right"""
    if not isinstance(h, dict) or not h:
        return ['hands is {"preset": "woman", "size": 1.1, ...}: the sliders of tools/hand_mesh.py info']
    out = []

    def one(x, where):
        for k, v in x.items():
            if k == 'fingers' and v not in KITS:
                out.append(f'hands{where}: fingers is {", ".join(map(str, sorted(KITS)))} (the thumb counted), not {json.dumps(v)}')
            elif k in SLIDERS:
                lo, hi = SLIDERS[k][:2]
                if not (isinstance(v, (int, float)) and not isinstance(v, bool) and lo <= v <= hi):
                    out.append(f'hands{where}: {k} is a number from {lo:g} to {hi:g}, not {json.dumps(v)}')
            elif k in COLOURS:
                if v is not None and not (isinstance(v, str) and len(v) == 7 and v[0] == '#'
                                          and all(c in '0123456789abcdefABCDEF' for c in v[1:])):
                    out.append(f'hands{where}: {k} is a colour like "#c99a82", not {json.dumps(v)}')
            elif where or k not in OTHER:
                out.append(f'hands{where}: no slider "{k}" (python tools/hand_mesh.py info lists them)')
    one({k: v for k, v in h.items() if k not in OTHER}, '')
    for s in 'lr':
        if s in h:
            if isinstance(h[s], dict) and h[s]:
                one(h[s], f': {s}')
            else:
                out.append(f'hands: "{s}" is {{slider: value}} for the {"left" if s == "l" else "right"} hand only')
    if 'preset' in h and h['preset'] not in PRESETS:
        out.append(f'hands: preset is one of {", ".join(sorted(PRESETS))}, not {json.dumps(h["preset"])}')
    if 'mesh' in h and h['mesh'] not in (*SIZES, 2000, 4000, 8000, 16000, 'full'):
        out.append(f'hands: mesh is film, game, 2000, 4000, 8000, 16000 or full, not {json.dumps(h["mesh"])}')
    if 'sculpt' in h:
        sc = h['sculpt']
        if not (isinstance(sc, dict) and isinstance(sc.get('file'), str) and isinstance(sc.get('over', {}), dict)):
            out.append('hands: sculpt is {"file": "models_edit/<character>_hands.glb", "over": {the numbers it was sculpted on}}; '
                       'python tools/hand_mesh.py sculpt adds it')
        else:
            out += [f'hands: sculpt: over: {t[7:]}' for t in problems(sc['over'])] if sc.get('over') else []
    return out


def sides(h):
    """an edit file's "hands" section to the numbers of each hand: {'l': numbers, 'r': numbers}"""
    base = {k: v for k, v in h.items() if k not in OTHER}
    return {s: numbers(h.get('preset'), **base, **(h.get(s) or {})) for s in 'lr'}


def mesh_size(h):
    m = h.get('mesh', 'film')
    return m if m in SIZES or m == 'full' else int(m)


def _view(doc, binc, raw):
    while len(binc) % 4:
        binc.append(0)
    doc.setdefault('bufferViews', []).append({'buffer': 0, 'byteOffset': len(binc), 'byteLength': len(raw)})
    binc.extend(raw)
    return len(doc['bufferViews']) - 1


def _add(doc, binc, arr, typ):
    """an accessor that keeps the array's type (rig_clips.add_accessor writes floats only)"""
    arr = np.ascontiguousarray(arr)
    acc = {'bufferView': _view(doc, binc, arr.tobytes()), 'count': int(arr.shape[0]), 'type': typ,
           'componentType': {np.dtype(np.float32): 5126, np.dtype(np.uint16): 5123, np.dtype(np.uint32): 5125}[arr.dtype]}
    if arr.dtype == np.float32 and typ in ('SCALAR', 'VEC3'):
        a2 = arr.reshape(len(arr), -1)
        acc['min'], acc['max'] = a2.min(0).tolist(), a2.max(0).tolist()
    doc.setdefault('accessors', []).append(acc)
    return len(doc['accessors']) - 1


def numbers(preset=None, **set_):
    n = dict(DEFAULTS)
    n.update(PRESETS.get(preset or 'man', {}))
    n.update(set_)
    return n


_kits, _now = {}, 5


def use(fingers):
    """which kit hand the next calls make: 5 fingers (astra's), or 3, 4, 6 (batch 79: whole fingers left out or doubled)"""
    global _now
    if int(fingers) not in KITS:
        raise ValueError(f'a hand of the kit has {", ".join(map(str, sorted(KITS)))} fingers, not {fingers}')
    _now = int(fingers)


def kit():
    if _now not in _kits:
        z = np.load(KIT / KITS[_now])
        K = {k: z[k] for k in z.files}
        for name in ('relief', 'pigment'):
            K[name] = np.asarray(Image.open(KIT / f'astra_{name}.jpg').convert('RGB'), np.float32) / 255
        K.setdefault('missing', np.array([], '<U11'))          # finger bones whose finger the mesh left out
        _kits[_now] = K
    return _kits[_now]


def finger_bones(names):
    """the kit's finger bones, in the order of its clips (all but the hand and the forearm)"""
    return [i for i, n in enumerate(names) if n not in ('hand_r', 'lowerarm_r')]


def normals(P, T):
    n = np.zeros_like(P)
    f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    for k in range(3):
        np.add.at(n, T[:, k], f)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


_parts = {}


def relief_parts():
    """the kit's relief split into what the sliders change, for each point: (back, knuckles, front) weights that add up to 1.
    The knuckles are the back of the hand within 9 mm of a finger's first joint and 7 mm of the others; the rest of the back holds
    the tendons; the front (palm and the inside of the fingers) holds the creases"""
    if _now not in _parts:
        K = kit()
        S = K['full_smooth'].astype(float)
        d = K['full_dorsal'].astype(float)
        names = list(K['bone_names'])
        AB = K['bone_rest'].astype(float)
        kn = np.zeros(len(S))
        for f in FINGERS + ('extra',):
            if f'{f}_01_r' not in names or f'{f}_01_r' in K['missing']:
                continue
            for i in ((2, 3) if f == 'thumb' else (1, 2, 3)):
                r = .009 if i == 1 else .007
                dist = np.linalg.norm(S - AB[names.index(f'{f}_0{i}_r')][:3, 3], axis=1)
                kn = np.maximum(kn, np.clip(1 - (dist / r) ** 2, 0, 1) ** 2)
        _parts[_now] = (d * (1 - kn), d * kn, 1 - d)
    return _parts[_now]


def shape(num):
    """the full right hand in the kit's frame (metres) after the relief numbers and plumpness: the smooth hand plus its relief
    (tendons, knuckles, creases each scaled by its number), all moved along the smooth hand's normals"""
    K = kit()
    S, r = K['full_smooth'].astype(float), K['full_relief'].astype(float)
    back, kn, front = relief_parts()
    rel = r * (back * num['tendons'] + kn * num['knuckles'] + front * num['creases'])
    plump = num['plump'] * .0016 * (1 - .8 * K['full_nail'])          # thinner skin over the bones, or a fuller hand; nails stay
    return S + normals(S, K['full_tris']) * (rel + plump)[:, None]


CHAINS = {f: [f'{f}_0{i}_r' for i in (1, 2, 3)] for f in FINGERS + ('extra',)}


def proportions(P, F, AB, names, num):
    """the sliders that change proportions, on the full right hand (kit frame) and its bones. Each bone scales the points it
    carries (by their weights) about its own axis: along it by the length, across it by the thickness; the joints move with the
    bone before them, so they stay inside the knuckles. The palm widens and thickens from the wrist to the knuckles. Then the
    fingertips (pointed or blunt), grown nails, and the wrist. Returns the points, the bones, and how far each point is nail (0..1)."""
    K = kit()
    o = AB[:, :3, 3].copy()
    R = AB[:, :3, :3]
    h = o[0]
    X = frame(o[names.index('middle_01_r')] - h, o[names.index('pinky_01_r')] - o[names.index('index_01_r')])
    knuck = o[[names.index(f'{f}_01_r') for f in FINGERS[1:]]]
    centre = h + X[:, 0] * ((knuck - h) @ X[:, 0]).mean() + X[:, 2] * ((knuck - h) @ X[:, 2]).mean()

    def palm(p, full=False):
        a = (p - h) @ X[:, 1]
        w = np.ones(len(p)) if full else smoothstep(.0, .045, a)
        loc = (p - centre) @ X
        loc[:, 0] *= 1 + (num['palm_width'] - 1) * w
        loc[:, 2] *= 1 + (num['palm_thickness'] - 1) * w
        return centre + loc @ X.T

    newo = o.copy()
    out = F[:, 0:1] * palm(P) + F[:, 16:17] * P
    nail = K['full_nail'].astype(float)
    for f, chain in CHAINS.items():
        if chain[0] not in names:
            continue
        ids = [names.index(b) for b in chain]
        L = num['finger_length'] * num[f'{f if f != "extra" else "pinky"}_length']
        T = num['finger_thickness'] * num[f'{f if f != "extra" else "pinky"}_thickness']
        newo[ids[0]] = palm(o[ids[0]][None], full=f != 'thumb')[0]
        if f == 'thumb':                                               # the ball of the thumb is palm: it widens with it (batch 73
            out += F[:, ids[0]:ids[0] + 1] * palm(P)                   # fix), and the thumb's two visible bones start where it ends
            newo[ids[1]] = palm(o[ids[1]][None])[0]
        for k, b in enumerate(ids):
            if f == 'thumb' and k == 0:
                continue
            loc = (P - o[b]) @ R[b]                                    # in the bone's frame: y along it
            if k == 2 and (F[:, b] > .5).any():                       # the last bone: the tip and a grown nail
                mine = F[:, b] > .5
                tipl = loc[mine, 1].max()
                t = np.clip(loc[:, 1] / tipl, 0, 1)
                end = mine & (t > .6)
                c = loc[end][:, [0, 2]].mean(0)
                lat = loc[:, [0, 2]] - c
                rad = np.percentile(np.linalg.norm(lat[end], axis=1), 95)
                up = np.sign(loc[K['full_nail'] & mine][:, 2].mean() - c[1]) if (K['full_nail'] & mine).any() else 1.
                tip = smoothstep(.45, 1, t) if num['tips'] < 0 else smoothstep(.4, .85, t) * (1 - .6 * smoothstep(.88, 1, t))
                lat *= (1 + num['tips'] * (.22 if num['tips'] > 0 else .45) * tip)[:, None]      # blunt keeps a round end
                if num['nail_length'] > 0:
                    top = smoothstep(.05, .75, lat[:, 1] * up / rad)
                    grow = num['nail_length'] * NAIL_GROW * smoothstep(.62, 1, t) ** 2 * top * (F[:, b] > .02)
                    q = grow / NAIL_GROW
                    loc[:, 1] += grow
                    lat[:, 0] *= 1 - num['nail_shape'] * .8 * q                        # a claw narrows to a point
                    lat[:, 1] -= up * num['nail_shape'] * .7 * grow * q                 # and bends towards the palm
                    nail = np.maximum(nail, smoothstep(.0008, .002, grow) * F[:, b])
                loc[:, [0, 2]] = c + lat
            loc[:, 1] *= L
            loc[:, [0, 2]] *= T
            out += F[:, b:b + 1] * (newo[b] + loc @ R[b].T)
            if k < 2:
                newo[ids[k + 1]] = newo[b] + R[b] @ (((o[ids[k + 1]] - o[b]) @ R[b]) * [T, L, T])
    if num['wrist_width'] != 1:
        a = (P - h) @ X[:, 1]
        w = 1 - smoothstep(.02, .045, a)
        loc = (out - centre) @ X
        loc[:, [0, 2]] *= (1 + (num['wrist_width'] - 1) * w)[:, None]
        out = centre + loc @ X.T
    AB = AB.copy()
    AB[:, :3, 3] = newo
    return out, AB, nail


def rot(axis, deg):
    a = np.asarray(axis, float) / np.linalg.norm(axis)
    K_ = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    t = np.radians(deg)
    return np.eye(3) + np.sin(t) * K_ + (1 - np.cos(t)) * K_ @ K_


def thumb_rest(P, F, AB, names, num):
    """astra's open hand holds the thumb further out than a relaxed hand: turn it at its base (thumb_01) thumb_in degrees towards the
    fingers and thumb_down degrees towards the palm, so that the clips' curls close it over the palm; the skin follows by the weights"""
    pos = lambda n: AB[names.index(n)][:3, 3]
    h = pos('hand_r')
    mid = pos('middle_01_r') - h
    n = np.cross(mid, pos('pinky_01_r') - pos('index_01_r'))
    n /= np.linalg.norm(n)
    d = pos('thumb_03_r') - pos('thumb_02_r')
    side = np.cross(n, mid)
    sign = 1 if (d @ side) > 0 else -1                        # turning by +sign about n brings it towards the middle finger
    R = rot(n, -sign * num['thumb_in'])
    lift = np.cross(d, n)
    R = rot(lift, num['thumb_down']) @ R if np.linalg.norm(lift) > 1e-9 else R
    o = pos('thumb_01_r')
    M = np.eye(4)
    M[:3, :3] = R
    M[:3, 3] = o - R @ o
    ids = [names.index(f'thumb_0{i}_r') for i in (1, 2, 3)]
    w = F[:, ids].sum(1)[:, None]
    P = P * (1 - w) + (P @ R.T + M[:3, 3]) * w
    AB = AB.copy()
    for i in ids:
        AB[i] = M @ AB[i]
    return P, AB


def _seg(P, a, b):
    """distance of points P to the segment a-b, and where along it they lie (0 at a, 1 at b, unclipped)"""
    d = b - a
    s = (P - a) @ d / (d @ d)
    return np.linalg.norm(P - (a + np.clip(s, 0, 1)[:, None] * d), axis=1), s


_web = {}


def smooth_web(J, W, T, n, it=100):
    """the kit's bone weights (kit bone indices: 0 hand, 13 thumb_01, 14 thumb_02), with the thumb's ball carried by its first bone.
    astra gives thumb_01 no skin at all: the ball of the thumb stays with the hand while the thumb turns at its base, so a fist folds
    the skin there into a flat sharp flap, and the thumb turned in at rest (thumb_rest) leaves a corner on the back (batch 73 fix,
    29 Dec). The points around the thumb's metacarpal (nearer to it than to the other four) move from the hand to thumb_01, fading
    towards the wrist and the index finger's metacarpal; then the weights between hand, thumb_01 and thumb_02 are smoothed over about
    15 mm, so the skin there stretches over a band instead of folding at one edge"""
    if (_now, len(J), n) in _web:
        return _web[(_now, len(J), n)].copy()
    K = kit()
    F = np.zeros((n, len(K['bone_names'])))
    np.put_along_axis(F, J.astype(int), W.astype(float), 1)
    F /= F.sum(1, keepdims=True)                           # the kit's weights are half floats: make them add up to 1
    S = K['full_smooth'].astype(float)
    o = K['bone_rest'][:, :3, 3].astype(float)
    dt, st = _seg(S, o[13], o[14])
    dother = np.min([_seg(S, o[0], o[i])[0] for i in (1, 4, 7, 10)], 0)
    share = dother / (dt + dother + 1e-9)
    w = smoothstep(.42, .72, share) * smoothstep(-.45, .15, st)
    move = F[:, 0] * w
    F[:, 0] -= move
    F[:, 13] += move
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    e = np.concatenate([e, e[:, ::-1]])
    deg = np.bincount(e[:, 0], minlength=n).astype(float)
    thumbish = F[:, [13, 14]].sum(1)
    web = (thumbish > .02) & (thumbish < .98) & (F[:, 0] > .02)
    grow = web.copy()
    for _ in range(28):                                     # about 15 mm around the seams
        g = grow.copy()
        np.logical_or.at(g, e[:, 0], grow[e[:, 1]])
        grow = g
    from scipy.sparse import coo_matrix
    M = coo_matrix((1 / np.maximum(deg, 1)[e[:, 0]], (e[:, 0], e[:, 1])), shape=(n, n)).tocsr()
    for _ in range(it):
        F[grow] = .5 * F[grow] + .5 * (M @ F)[grow]
    F /= F.sum(1, keepdims=True)
    _web[(_now, len(J), n)] = F
    return F.copy()


def tangents(P, N, UV, T):
    t = np.zeros_like(P)
    b = np.zeros_like(P)
    e1, e2 = P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]
    d1, d2 = UV[T[:, 1]] - UV[T[:, 0]], UV[T[:, 2]] - UV[T[:, 0]]
    r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    r = np.where(abs(r) < 1e-14, 1e-14, r)
    ft = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / r[:, None]
    fb = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / r[:, None]
    for k in range(3):
        np.add.at(t, T[:, k], ft)
        np.add.at(b, T[:, k], fb)
    t -= N * (t * N).sum(1, keepdims=True)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-12)
    w = np.where((np.cross(N, t) * b).sum(1) < 0, -1., 1.)
    return np.c_[t, w]


def sample(img, u, v):
    h, w, _ = img.shape
    x, y = np.clip(u * w - .5, 0, w - 1.001), np.clip(v * h - .5, 0, h - 1.001)
    x0, y0 = x.astype(int), y.astype(int)
    fx, fy = (x - x0)[:, None], (y - y0)[:, None]
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy) + img[y0 + 1, x0] * (1 - fx) * fy
            + img[y0 + 1, x0 + 1] * fx * fy)


def detail(rest_mm, n, num, dorsal):
    """astra's skin relief at rest points (mm, kit frame): the normal bent as its viewer bends it (viewer/shading.js, skinDetail)"""
    K = kit()
    u, v = (rest_mm[:, 0] + 112) / 448, (128 - rest_mm[:, 1]) / 336
    a, b = sample(K['relief'], u, v), sample(K['relief'], u + .5, v)
    err = np.abs(np.c_[a[:, 2], b[:, 2]] - .5) * 182 - 0
    err = np.abs((np.c_[a[:, 2], b[:, 2]] - .5) * 182 - rest_mm[:, 2:3])
    back = err[:, 1] < err[:, 0]
    x = np.clip((err.min(1) - 1.2) / 4.8, 0, 1)
    visible = 1 - x * x * (3 - 2 * x)
    slope = (np.where(back[:, None], b, a)[:, :2] - .5) / .78
    g = np.c_[slope, np.zeros(len(slope))]
    s = g - n * (g * n).sum(1, keepdims=True)
    strength = 1 / np.sqrt(1 + 5.2 * (s * s).sum(1))
    amount = .83 * visible * strength * (num['creases'] + (num['veins'] - num['creases']) * dorsal)
    m = n + s * amount[:, None]
    return m / np.linalg.norm(m, axis=1, keepdims=True)


def joint_lines(p, n, AB, names, depth):
    """grooves round the finger joints (an android's hand), as bent normals at points p: across each finger bone's start"""
    K = kit()
    for f, chain in CHAINS.items():
        for b in chain:
            if b not in names or b in K['missing']:
                continue
            o, y = AB[names.index(b)][:3, 3], AB[names.index(b)][:3, 1]
            d = (p - o) @ y
            r = np.linalg.norm((p - o) - d[:, None] * y, axis=1)
            w = .0005
            g = depth * 2 * d / (w * w) * np.exp(-(d / w) ** 2) * (r < .014)
            n = n - y * g[:, None]
            n /= np.linalg.norm(n, axis=1, keepdims=True)
    return n


def bake(P, T, UV, NL, TL, rest, Pfull, Nfull, num, dorsal_full, size, AB=None):
    """the normal map of a smaller mesh: for every texel the full mesh's normal near that point, bent by astra's skin relief,
    in the smaller mesh's tangent frame"""
    px, tri, bary = [], [], []
    U = UV * size - .5
    for f, (a, b, c) in enumerate(T):
        q = U[[a, b, c]]
        lo, hi = np.floor(q.min(0)).astype(int), np.ceil(q.max(0)).astype(int)
        xs, ys = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
        pts = np.c_[xs.ravel(), ys.ravel()].astype(float)
        m = np.array([q[1] - q[0], q[2] - q[0]]).T
        if abs(np.linalg.det(m)) < 1e-12:
            continue
        l12 = np.linalg.solve(m, (pts - q[0]).T).T
        l0 = 1 - l12.sum(1)
        ok = (l0 > -.02) & (l12[:, 0] > -.02) & (l12[:, 1] > -.02)
        if ok.any():
            px.append(pts[ok].astype(int))
            tri.append(np.full(ok.sum(), f))
            bary.append(np.c_[l0[ok], l12[ok]])
    px, tri, bary = np.concatenate(px), np.concatenate(tri), np.clip(np.concatenate(bary), 0, 1)
    bary /= bary.sum(1, keepdims=True)
    inside = (px >= 0).all(1) & (px < size).all(1)
    px, tri, bary = px[inside], tri[inside], bary[inside]
    corner = T[tri]
    p = np.einsum('ij,ijk->ik', bary, P[corner])
    n = np.einsum('ij,ijk->ik', bary, NL[corner])
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    t = np.einsum('ij,ijk->ik', bary, TL[corner][:, :, :3])
    t -= n * (t * n).sum(1, keepdims=True)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-12)
    w = TL[corner[:, 0], 3]
    bt = np.cross(n, t) * w[:, None]
    # the full mesh's normal where the line along n meets it: of the 8 nearest full points, the one closest to that line
    d, i = cKDTree(Pfull).query(p, 8)
    rel = Pfull[i] - p[:, None]
    perp = np.linalg.norm(rel - (rel * n[:, None]).sum(2)[:, :, None] * n[:, None], axis=2)
    perp += 1e3 * ((Nfull[i] * n[:, None]).sum(2) < .2)
    best = np.argsort(perp, 1)[:, :3]
    wt = 1 / (np.take_along_axis(perp, best, 1) + 1e-5)
    nf = (Nfull[np.take_along_axis(i, best, 1)] * wt[:, :, None]).sum(1)
    nf /= np.linalg.norm(nf, axis=1, keepdims=True)
    dor = (dorsal_full[np.take_along_axis(i, best[:, :1], 1)[:, 0]]).astype(float)
    rest_mm = np.einsum('ij,ijk->ik', bary, rest[corner]) * 1000
    nf = detail(rest_mm, nf, num, dor)
    if num.get('joint_lines', 0) > 0 and AB is not None:
        nf = joint_lines(p, nf, AB, list(kit()['bone_names']), .0003 * num['joint_lines'])
    enc = np.c_[(nf * t).sum(1), (nf * bt).sum(1), (nf * n).sum(1)]
    img = np.zeros((size, size, 3), np.float32)
    have = np.zeros((size, size), bool)
    img[px[:, 1], px[:, 0]] = enc * .5 + .5
    have[px[:, 1], px[:, 0]] = True
    for _ in range(6):                                          # spread the edges of the charts outwards, so mipmaps do not bleed
        grow = np.zeros_like(img)
        cnt = np.zeros((size, size))
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            sh = np.roll(np.roll(have, dy, 0), dx, 1)
            grow += np.roll(np.roll(img, dy, 0), dx, 1) * sh[:, :, None]
            cnt += sh
        new = ~have & (cnt > 0)
        img[new] = grow[new] / cnt[new][:, None]
        have |= new
    img[~have] = (.5, .5, 1)
    return Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype(np.uint8))


def lod_name(size):
    s = SIZES.get(size, size)
    return 'full' if s in ('full', 0, '0') else int(s)


def hand(num, size):
    """the right hand at one size: points, normals, tangents, UVs, triangles, kit bone weights, nail and ao, the normal map"""
    use(num.get('fingers', 5))
    K = kit()
    lod = lod_name(size)
    Tf = K['full_tris']
    Ff = smooth_web(K['full_joints'], K['full_weights'], Tf, len(K['full_smooth']))
    names = list(K['bone_names'])
    Pf, AB, nail = proportions(shape(num), Ff, K['bone_rest'].astype(float), names, num)
    Pf, AB = thumb_rest(Pf, Ff, AB, names, num)
    Nf = normals(Pf, Tf)
    vid, uv, ct = K[f'lod{lod}_vid'], K[f'lod{lod}_uv'], K[f'lod{lod}_tris']
    LT = vid[ct]                                              # the same triangles on the points of the full mesh
    used = np.unique(LT)
    Nl = normals(Pf, LT)[vid]
    P = Pf[vid]
    TL = tangents(P, Nl, uv, ct)
    F = Ff[vid]
    rest = K['full_smooth'].astype(float) + normals(K['full_smooth'].astype(float), Tf) * K['full_relief'].astype(float)[:, None]
    nmap = bake(P, ct, uv, Nl, TL, rest[vid], Pf, Nf, num, K['full_dorsal'], MAP[lod], AB)
    del used
    return dict(P=P, N=Nl, TAN=TL, UV=uv, T=ct, F=F, nail=nail[vid], ao=K['full_ao'][vid].astype(float), map=nmap, lod=lod, AB=AB, Pf=Pf,
                tipf=Ff[:, names.index('middle_03_r')] > .5)


def frame(y, x):
    y = y / np.linalg.norm(y)
    x = x - y * (x @ y)
    x /= np.linalg.norm(x)
    return np.stack([x, y, np.cross(x, y)], 1)


def ring(X, c, axis, ref, bins=24):
    """median radius and centre of points X around an axis through c, per angle bin (ref: the direction of angle 0)"""
    rel = X - c
    rel = rel - (rel @ axis)[:, None] * axis
    side = np.cross(axis, ref)
    ang = np.arctan2(rel @ side, rel @ ref)
    k = ((ang + np.pi) / (2 * np.pi) * bins).astype(int) % bins
    cen = rel.mean(0)
    rad = np.linalg.norm(rel - cen, axis=1)
    out = np.array([np.median(rad[k == b]) if (k == b).sum() else np.nan for b in range(bins)])
    good = ~np.isnan(out)
    out = np.interp(np.arange(bins), np.flatnonzero(good), out[good], period=bins)
    return out, cen


def profile(rel, u, levels, axis, ref, bins=24, half=.002):
    """rings (radius per angle bin) and centres of points around the axis at several heights"""
    R, C = [], []
    for lv in levels:
        sel = np.abs(u - lv) < half
        if sel.sum() < 12:
            sel = np.argsort(np.abs(u - lv))[:40]
        r, c = ring(rel[sel], np.zeros(3), axis, ref, bins)
        R.append(r)
        C.append(c)
    return np.array(R), np.array(C)


def cap_start(bu, br, b0):
    """from the arm's last point down to where its radius is 95 % of the radius 12 mm further down"""
    full = np.median(br[np.abs(bu - (b0 - .012)) < .0015]) if (np.abs(bu - (b0 - .012)) < .0015).sum() > 5 else None
    if full is None:
        return b0
    for d in np.arange(0, .010, .001):
        sel = np.abs(bu - (b0 - d)) < .0008
        if sel.sum() > 5 and np.median(br[sel]) >= .95 * full:
            return b0 - d
    return b0 - .010


def inside(V, cw, axis, ref, BP, b0, du=.002, bins=36):
    """kit points under the arm's end stay inside it: at most 0.9 of the arm's least radius near them, along the same direction"""
    side = np.cross(axis, ref)
    def polar(X):
        u = (X - cw) @ axis
        r = X - cw - u[:, None] * axis
        return u, np.linalg.norm(r, axis=1), ((np.arctan2(r @ side, r @ ref) + np.pi) / (2 * np.pi) * bins).astype(int) % bins, r
    bu, br, ba, _ = polar(BP)
    u, r, a, rv = polar(V)
    lo = b0 - .02
    cells = {}
    for i in np.flatnonzero((bu > lo) & (bu < b0 + .002)):
        key = (int((bu[i] - lo) / du), ba[i])
        cells[key] = min(cells.get(key, 1e9), br[i])
    V = V.copy()
    for i in np.flatnonzero((u < b0) & (u > lo)):
        c = int((u[i] - lo) / du)
        lim = min((cells.get((c + dc, (a[i] + da) % bins), 1e9) for dc in (-1, 0, 1) for da in (-1, 0, 1)))
        if lim < 1e8 and r[i] > .9 * lim:
            V[i] = cw + u[i] * axis + rv[i] * (.9 * lim / r[i])
    return V


def arm_end(doc, binc, joints, jname, s, cw, axis):
    """how far along the arm (from the wrist joint) the body's skin or sleeve ends: its points that follow the forearm or the hand"""
    want = {jname.index(n) for n in (f'arm_2_{s}', f'hand_{s}') if n in jname}
    best, pts, wts, cols = None, [], [], []
    for node in doc['nodes']:
        if 'mesh' not in node or 'skin' not in node or doc['meshes'][node['mesh']].get('name', '').startswith('hand_'):
            continue
        for pr in doc['meshes'][node['mesh']]['primitives']:
            at = pr['attributes']
            if 'JOINTS_0' not in at:
                continue
            P = rc.accessor(doc, binc, at['POSITION']).astype(float)
            J = rc.accessor(doc, binc, at['JOINTS_0']).astype(int)
            W = rc.accessor(doc, binc, at['WEIGHTS_0']).astype(float)
            dom = J[np.arange(len(J)), np.argmax(W, 1)]
            sel = np.isin(dom, list(want))
            if sel.any():
                u = (P[sel] - cw) @ axis
                d = np.linalg.norm((P[sel] - cw) - np.outer(u, axis), axis=1)
                near = d < .08
                if near.any():
                    best = max(best if best is not None else -1, float(np.percentile(u[near], 99.5)))
                    F = np.zeros((sel.sum(), len(joints)))
                    np.put_along_axis(F, J[sel], W[sel], 1)
                    pts.append(P[sel][near])
                    wts.append(F[near])
                    cols.append(point_colours(doc, binc, pr, np.flatnonzero(sel)[near]))
    if best is None:
        return None, None, None
    return best, np.concatenate(pts), np.concatenate(wts), np.concatenate(cols)


def point_colours(doc, binc, pr, idx):
    """the colour of some points of a primitive: its texture at their UVs times the factor, or their vertex colour (0..1 RGB)"""
    at = pr['attributes']
    mat = doc['materials'][pr['material']] if 'material' in pr else {}
    pbr = mat.get('pbrMetallicRoughness', {})
    col = np.tile(np.array(pbr.get('baseColorFactor', [1, 1, 1, 1])[:3], float), (len(idx), 1))
    if 'COLOR_0' in at:
        col *= rc.accessor(doc, binc, at['COLOR_0'])[idx, :3].astype(float)
    tex = pbr.get('baseColorTexture')
    if tex is not None and 'TEXCOORD_0' in at:
        img = doc['images'][doc['textures'][tex['index']]['source']]
        v = doc['bufferViews'][img['bufferView']]
        o = v.get('byteOffset', 0)
        im = np.asarray(Image.open(io.BytesIO(bytes(binc[o:o + v['byteLength']]))).convert('RGB'), np.float32) / 255
        uv = rc.accessor(doc, binc, at['TEXCOORD_0'])[idx].astype(float)
        h, w, _ = im.shape
        col *= (im[np.clip((uv[:, 1] % 1) * h, 0, h - 1).astype(int), np.clip((uv[:, 0] % 1) * w, 0, w - 1).astype(int)]) ** 2.2
    return col


def angle_bin(rel, axis, ref, bins=24):
    side = np.cross(axis, ref)
    ang = np.arctan2(rel @ side, rel @ ref)
    return (ang + np.pi) / (2 * np.pi) * bins


def put(doc, binc, num, size='film', log=print, delta=None, record=None):
    """the kit hands on a rigged sheet3d model (doc and binc from rig_clips.read_glb), in place; returns what it did per side.
    num: the numbers of both hands, or {'l': numbers, 'r': numbers}. delta: {side: (points, offsets)} of a sculpted hand (sculpt()),
    in the kit's frame; record: a dict that gets, per side, what sculpt() needs to compare a sculpted hand with this one"""
    use(5)
    K = kit()
    rig = rc.Rig(doc)
    per = num if isinstance(num.get('l'), dict) else {'l': num, 'r': num}
    made = {}
    skin = doc['skins'][0]
    joints = skin['joints']
    jname = [doc['nodes'][j].get('name', '') for j in joints]
    ibm = rc.accessor(doc, binc, skin['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)
    CB = np.linalg.inv(ibm)                                   # bind worlds
    done = {}
    mats = {}
    anims = {name: [] for name in K['clip_names']}
    # one hand for each arm that ends in a hand bone, whatever its name ends with (batch 79: four arms get four hands); a name that
    # starts with l is a left hand
    for s in sorted({n[5:] for n in jname if n.startswith('hand_')}, key=lambda x: (x.lstrip('lr'), x)):
        num = per.get(s) or per.get(s[:1]) or per['r']
        use(num.get('fingers', 5))
        K = kit()
        names = list(K['bone_names'])
        chains = [f for f in FINGERS + ('extra',) if f'{f}_01_r' in names and f'{f}_01_r' not in K['missing']]
        need = [f'hand_{s}', f'arm_2_{s}'] + [f'{f}_{i}_{s}' for f in chains if f != 'extra' for i in (1, 2, 3)]
        if any(n not in jname for n in need) or not any(m.get('name') == f'hand_{s}' for m in doc['meshes']):
            log(f'{s}: no hand with five finger bones and its own mesh; kept')
            continue
        if 'extra' in chains and f'extra_1_{s}' not in jname:        # a sixth finger: its three bones, under the hand
            up = joints[jname.index(f'hand_{s}')]
            for i in (1, 2, 3):
                doc['nodes'].append(dict(name=f'extra_{i}_{s}'))
                doc['nodes'][up].setdefault('children', []).append(len(doc['nodes']) - 1)
                up = len(doc['nodes']) - 1
                joints.append(up)
                jname.append(f'extra_{i}_{s}')
                CB = np.r_[CB, np.eye(4)[None]]
        tag = json.dumps(num, sort_keys=True)
        if tag not in made:
            made[tag] = hand(num, size)
        H = made[tag]
        AB = H['AB']
        c = lambda n: CB[jname.index(n)][:3, 3]
        mir = np.diag([-1., 1, 1]) if s.startswith('l') else np.eye(3)
        a = lambda n: mir @ AB[names.index(n)][:3, 3]
        aw, cw = a('hand_r'), c(f'hand_{s}')
        Ha = frame(a('middle_01_r') - aw, a('pinky_01_r') - a('index_01_r'))
        Hc = frame(c(f'middle_1_{s}') - cw, c(f'pinky_1_{s}') - c(f'index_1_{s}'))
        Q = Hc @ Ha.T
        L = np.linalg.norm(H['Pf'][H['tipf']] @ mir.T - aw, axis=1).max()      # the full hand's length: the same at every size
        k = num['length'] * num['size'] * rig.height / L
        V = (H['P'] @ mir.T - aw) @ Q.T * k + cw
        Vf = (H['Pf'] @ mir.T - aw) @ Q.T * k + cw              # the full hand: its wrist ring is the same at every size
        N = H['N'] @ mir.T @ Q.T
        TG = np.c_[H['TAN'][:, :3] @ mir.T @ Q.T, H['TAN'][:, 3] * np.linalg.det(mir)]
        # finger bones: the kit's rests, our names
        hand_j = jname.index(f'hand_{s}')
        hand_node = joints[hand_j]
        for f in chains:
            up_world = rig.world[hand_node]
            for i in (1, 2, 3):
                m = AB[names.index(f'{f}_0{i}_r')]
                X = np.eye(4)
                X[:3, :3] = Q @ mir @ m[:3, :3] @ mir
                X[:3, 3] = Q @ (mir @ m[:3, 3] - aw) * k + cw
                ji = jname.index(f'{f}_{i}_{s}')
                node = doc['nodes'][joints[ji]]
                loc = np.linalg.inv(up_world) @ X
                sc = np.linalg.norm(loc[:3, :3], axis=0)
                node.pop('matrix', None)
                node.pop('scale', None)
                node['translation'] = loc[:3, 3].tolist()
                node['rotation'] = [float(x) for x in rc.mat_quat(loc[:3, :3] / sc)]
                CB[ji] = X
                up_world = up_world @ loc
        # the wrist: where the old hand began, its top ring, and the kit hand drawn into it
        mesh = next(m for m in doc['meshes'] if m.get('name') == f'hand_{s}')
        prim = mesh['primitives'][0]
        OP = rc.accessor(doc, binc, prim['attributes']['POSITION']).astype(float)
        OJ = rc.accessor(doc, binc, prim['attributes']['JOINTS_0']).astype(int)
        OW = rc.accessor(doc, binc, prim['attributes']['WEIGHTS_0']).astype(float)
        OC = rc.accessor(doc, binc, prim['attributes']['COLOR_0'])[:, :3].astype(float) if 'COLOR_0' in prim['attributes'] else None
        axis = cw - c(f'arm_2_{s}')
        axis /= np.linalg.norm(axis)
        ref = Hc[:, 2] - axis * (Hc[:, 2] @ axis)
        ref /= np.linalg.norm(ref)
        ou = (OP - cw) @ axis
        u = (V - cw) @ axis
        b0, BP, BW, BC = arm_end(doc, binc, joints, jname, s, cw, axis)
        if b0 is None:                                        # no arm skin: the old hand's own top
            b0, BP, BW, BC = ou.min() + .01, OP, None, None
        rel = V - cw - u[:, None] * axis
        bu = (BP - cw) @ axis
        brel = BP - cw - bu[:, None] * axis
        b0 = cap_start(bu, np.linalg.norm(brel, axis=1), b0)  # the arm's end is often rounded inwards: join where it is still full
        end = np.abs(bu - (b0 - .002)) < .002
        R0, C0 = ring(brel[end], np.zeros(3), axis, ref) if end.sum() > 12 else ring(brel[np.argsort(np.abs(bu - b0))[:40]], np.zeros(3), axis, ref)
        uf = (Vf - cw) @ axis
        relf = Vf - cw - uf[:, None] * axis
        kend = np.abs(uf - (b0 - .002)) < .002
        K0, KC = ring(relf[kend], np.zeros(3), axis, ref) if kend.sum() > 12 else (R0, C0)
        skin_c = np.median(OC / (65535 if OC.max() > 255 else 255 if OC.max() > 1 else 1), 0) if OC is not None else np.array([.78, .58, .48])
        # a sleeve or a cuff (wider than the wrist and not of the skin's colour): the hand stays its own size inside it
        arm_c = np.median(BC[end], 0) if BC is not None and end.sum() else skin_c
        # (batch 73 fix, 29 Dec: the ring comes from the full hand and the width needs only 3 %, so the answer no longer changes
        # with the mesh size; the woman's sleeve was taken for skin at 4,000 and 8,000 and the hand was stretched over its rim)
        sleeve = float(np.median(R0 / K0)) > 1.03 and float(np.abs(arm_c ** (1 / 2.2) - skin_c ** (1 / 2.2)).max()) > .12
        q0 = np.ones(24) if sleeve else R0 / K0 * 1.01         # a hair wider, so the arm's rim is covered
        kb = angle_bin(rel - KC, axis, ref)
        x = np.r_[q0, q0[:1]]
        k0 = np.floor(kb).astype(int) % 24
        q = x[k0] * (1 - (kb - np.floor(kb))) + x[k0 + 1] * (kb - np.floor(kb))
        g = np.clip((u - b0) / WRIST_BLEND, 0, 1)
        g = g * g * (3 - 2 * g)                               # 0 where the arm ends, 1 at 16 mm above it
        under = np.clip((b0 - u) / WRIST_IN, 0, 1) * .08      # under the arm's end: drawn in, so it stays inside the arm
        f_ = np.where(u < b0, q * (1 - under), (1 - g) * q + g)
        cen = (C0 - KC) * np.where(u < b0, 1, 1 - g)[:, None]
        V = cw + u[:, None] * axis + (rel - KC) * f_[:, None] + KC + cen
        cut = b0 - WRIST_IN                                   # a clean edge: points of triangles that reach below the cut lie on it
        low = u < cut
        V[low] += (cut - u[low])[:, None] * axis
        V = inside(V, cw, axis, ref, BP, b0)
        if delta and s in delta:                              # a sculpted hand: its offsets, nothing of them where the arm ends
            idx, d = delta[s]
            before = V.copy()
            V[idx] += (np.asarray(d) @ mir.T @ Q.T) * k * g[idx, None]
            dn = (normals(V, H['T']) - normals(before, H['T'])) * np.linalg.det(mir)
            N = N + dn
            N /= np.linalg.norm(N, axis=1, keepdims=True)
            TG[:, :3] -= N * (TG[:, :3] * N).sum(1, keepdims=True)
            TG[:, :3] /= np.maximum(np.linalg.norm(TG[:, :3], axis=1, keepdims=True), 1e-12)
        r_old, r_new = R0, K0
        keep = (u[H['T']] > b0 - WRIST_IN).any(1)
        T = H['T'][keep]
        if s.startswith('l'):
            T = T[:, ::-1]
        # bone weights: the kit's mapped to ours, over into the old hand's top ring near the wrist
        to = np.zeros(len(names), int)
        for kn in names:
            ours = 'hand' if kn == 'hand_r' else 'arm_2' if kn == 'lowerarm_r' else next(o for o, v in KIT_BONE.items() if v == kn)
            to[names.index(kn)] = jname.index(f'{ours}_{s}') if f'{ours}_{s}' in jname else jname.index(f'hand_{s}')
        WC = np.zeros((len(V), len(joints)))
        for kb_ in range(len(names)):
            WC[:, to[kb_]] += H['F'][:, kb_]
        if BW is None:
            BW = np.zeros((len(OP), len(joints)))
            np.put_along_axis(BW, OJ, OW, 1)
        ring_pts = np.flatnonzero(np.abs(bu - b0) < .006)
        _, near = cKDTree(BP[ring_pts]).query(V)
        blend = (1 - g)[:, None]
        WC = WC * (1 - blend) + BW[ring_pts[near]] * blend
        jj = np.argsort(-WC, 1)[:, :4]
        ww = np.take_along_axis(WC, jj, 1)
        zero = ww.sum(1) < 1e-9
        jj[zero, 0], ww[zero] = jname.index(f'hand_{s}'), (1, 0, 0, 0)
        ww /= ww.sum(1, keepdims=True)
        # colour: the old hand's, darkened in creases; nails lighter
        if num.get('colour'):
            skin_c = colour(num['colour'])
        nail_c = colour(num['nail_colour']) if num.get('nail_colour') else skin_c + (1 - skin_c) * num['nail_light']
        col = (H['nail'][:, None] * nail_c + (1 - H['nail'][:, None]) * skin_c) * (.55 + .45 * H['ao'])[:, None]
        used = np.unique(T)
        re = -np.ones(len(V), int)
        re[used] = np.arange(len(used))
        T = re[T]
        if tag not in mats:
            buf = io.BytesIO()
            H['map'].save(buf, 'PNG')
            view = _view(doc, binc, buf.getvalue())
            doc.setdefault('images', []).append(dict(bufferView=view, mimeType='image/png', name='hand_normal'))
            doc.setdefault('samplers', []).append(dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071))
            doc.setdefault('textures', []).append(dict(source=len(doc['images']) - 1, sampler=len(doc['samplers']) - 1))
            doc['materials'].append(dict(name='hand_skin', normalTexture=dict(index=len(doc['textures']) - 1),
                                         pbrMetallicRoughness=dict(baseColorFactor=[1, 1, 1, 1], metallicFactor=0, roughnessFactor=.62)))
            mats[tag] = len(doc['materials']) - 1
        mat = mats[tag]
        attrs = dict(POSITION=_add(doc, binc, V[used].astype(np.float32), 'VEC3'),
                     NORMAL=_add(doc, binc, N[used].astype(np.float32), 'VEC3'),
                     TANGENT=_add(doc, binc, TG[used].astype(np.float32), 'VEC4'),
                     TEXCOORD_0=_add(doc, binc, H['UV'][used].astype(np.float32), 'VEC2'),
                     COLOR_0=_add(doc, binc, np.c_[col[used], np.ones(len(used))].astype(np.float32), 'VEC4'),
                     JOINTS_0=_add(doc, binc, jj[used].astype(np.uint16), 'VEC4'),
                     WEIGHTS_0=_add(doc, binc, ww[used].astype(np.float32), 'VEC4'))
        if record is not None:
            record[s] = dict(used=used, V=V[used], UV=H['UV'][used], Q=Q, k=k, mir=mir, g=g[used])
        mesh['primitives'] = [dict(attributes=attrs, indices=_add(doc, binc, T.astype(np.uint32).ravel(), 'SCALAR'), material=mat)]
        mesh.pop('weights', None)
        (mesh.get('extras') or {}).pop('targetNames', None)
        # the 8 movements as finger clips on this side
        Hrest = Q @ mir @ AB[names.index('hand_r')][:3, :3] @ mir
        CH = rig.world[hand_node][:3, :3]
        CH = CH / np.linalg.norm(CH, axis=0)
        for ai, name in enumerate(K['clip_names']):
            R = K['clip_local'][ai].astype(float)                  # 96 x fingers' bones x 3 x 3, relative to the parent in the kit
            for ci, kidx in enumerate(finger_bones(names)):
                kn = names[kidx]
                ours = next(o for o, v in KIT_BONE.items() if v == kn) + f'_{s}'
                if kn in K['missing'] or ours not in jname:          # the movements skip what is not there
                    continue
                loc = mir @ R[:, ci] @ mir
                if kn.endswith('_01_r'):
                    loc = (CH.T @ Hrest) @ loc
                q = np.array([rc.mat_quat(m) for m in loc])
                for t in range(1, len(q)):
                    if q[t] @ q[t - 1] < 0:
                        q[t] = -q[t]
                anims[name].append((joints[jname.index(ours)], q))
        done[s] = dict(scale=round(float(k), 4), triangles=int(len(T)), arm_end_mm=round(float(b0 * 1000), 1),
                       arm_mm=round(float(np.median(r_old) * 1000), 1), kit_wrist_mm=round(float(np.median(r_new) * 1000), 1), sleeve=sleeve, hand_mm=round(float(L * k * 1000)))
        log(f'{s}: {len(T)} triangles, scale {k:.3f}, arm ends {b0 * 1000:.0f} mm from the wrist joint, '
            f'radius there arm {np.median(r_old) * 1000:.1f} mm, kit {np.median(r_new) * 1000:.1f} mm'
            f'{", sleeve" if sleeve else ""}')
    use(5)
    if not done:
        return done
    ibm_new = np.stack([np.linalg.inv(m).T for m in CB]).astype(np.float32)
    skin['inverseBindMatrices'] = _add(doc, binc, ibm_new.reshape(-1, 16), 'MAT4')
    times = _add(doc, binc, (np.arange(96) / 24).astype(np.float32), 'SCALAR')
    doc['accessors'][times]['min'], doc['accessors'][times]['max'] = [0.0], [95 / 24]
    doc.setdefault('animations', [])
    for name, chans in anims.items():
        sm, ch = [], []
        for node, q in chans:
            sm.append(dict(input=times, output=_add(doc, binc, q.astype(np.float32), 'VEC4'), interpolation='LINEAR'))
            ch.append(dict(sampler=len(sm) - 1, target=dict(node=int(node), path='rotation')))
        doc['animations'] = [a for a in doc['animations'] if a.get('name') != f'fingers_{name}']
        doc['animations'].append(dict(name=f'fingers_{name}', samplers=sm, channels=ch))
    same = per['l'] == per['r']
    doc.setdefault('extras', {})['hand_mesh'] = dict(kit='astra-hand v6 7be9bec (MIT)', size=str(lod_name(size)),
                                                     numbers=per['r'] if same else per, sides=done)
    return done


# ---------------------------------------------------------------- the hand alone, for the desk and the tests (no Godot)

def kit_hand(num, size=2000):
    """the right hand after the numbers, without its normal map: points, triangles, weights, bones, nail (kit frame, one size)"""
    use(num.get('fingers', 5))
    K = kit()
    lod = lod_name(size)
    names = list(K['bone_names'])
    Ff = smooth_web(K['full_joints'], K['full_weights'], K['full_tris'], len(K['full_smooth']))
    Pf, AB, nail = proportions(shape(num), Ff, K['bone_rest'].astype(float), names, num)
    Pf, AB = thumb_rest(Pf, Ff, AB, names, num)
    vid, ct = K[f'lod{lod}_vid'], K[f'lod{lod}_tris']
    return dict(P=Pf[vid], T=ct, F=Ff[vid], AB=AB, nail=nail[vid], ao=K['full_ao'][vid].astype(float))


POSE_FRAMES = {'fist': ('rps', 0), 'point': ('rps', 0)}


def pose(P, F, AB, pose_name):
    """the kit hand in a pose: rest; fist (frame 0 of astra's rock-paper-scissors, the thumb across); point (that fist with the
    index straight). Linear blend skinning with the kit's weights; returns the points and the bone worlds"""
    K = kit()
    names = list(K['bone_names'])
    par = K['bone_parent']
    W = AB.copy()
    if pose_name != 'rest':
        clip, fr = POSE_FRAMES[pose_name]
        Rc = K['clip_local'][list(K['clip_names']).index(clip)][fr].astype(float)
        for ci, b in enumerate(finger_bones(names)):             # parents come first in the kit's order
            p = par[b]
            loc = Rc[ci]
            if pose_name == 'point' and names[b].startswith('index'):
                loc = AB[p][:3, :3].T @ AB[b][:3, :3]
            W[b] = np.eye(4)
            W[b][:3, :3] = W[p][:3, :3] @ loc
            W[b][:3, 3] = W[p][:3, 3] + W[p][:3, :3] @ (AB[p][:3, :3].T @ (AB[b][:3, 3] - AB[p][:3, 3]))
    M = np.einsum('bij,bjk->bik', W, np.linalg.inv(AB))
    Ph = np.c_[P, np.ones(len(P))]
    out = np.einsum('vb,bij,vj->vi', F, M, Ph)[:, :3]
    return out, W


def render(P, T, col, view, size=320):
    """a small picture of a mesh, drawn without Godot: orthographic, lit from the viewer's side. view: 'back' or 'palm'
    (the kit's right hand has its back, the side of the nails, towards +z)"""
    K = kit()
    zsign = 1 if view == 'back' else -1
    Q = P.copy()
    x, y, z = Q[:, 0] * zsign, Q[:, 1], Q[:, 2] * zsign         # looking at the back or the palm, fingers up
    lo, hi = np.array([x.min(), y.min()]), np.array([x.max(), y.max()])
    sc = (size - 16) / (hi - lo).max()
    off = (size - (hi - lo) * sc) / 2
    X = (x - lo[0]) * sc + off[0]
    Y = size - ((y - lo[1]) * sc + off[1])
    n = normals(np.c_[x, y, z], T)
    shade = np.clip(.25 + .75 * np.abs(n[:, 2]) ** .8, 0, 1)
    img = np.full((size, size, 3), 30, np.float32)
    zb = np.full((size, size), -1e9)
    for a, b, c in T:
        px, py = X[[a, b, c]], Y[[a, b, c]]
        x0, x1 = int(max(px.min(), 0)), int(min(px.max() + 1, size - 1))
        y0, y1 = int(max(py.min(), 0)), int(min(py.max() + 1, size - 1))
        if x1 < x0 or y1 < y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        d = (py[1] - py[2]) * (px[0] - px[2]) + (px[2] - px[1]) * (py[0] - py[2])
        if abs(d) < 1e-9:
            continue
        l0 = ((py[1] - py[2]) * (gx - px[2]) + (px[2] - px[1]) * (gy - py[2])) / d
        l1 = ((py[2] - py[0]) * (gx - px[2]) + (px[0] - px[2]) * (gy - py[2])) / d
        l2 = 1 - l0 - l1
        ins = (l0 >= 0) & (l1 >= 0) & (l2 >= 0)
        if not ins.any():
            continue
        zz = l0 * z[a] + l1 * z[b] + l2 * z[c]
        sub = zb[y0:y1 + 1, x0:x1 + 1]
        win = ins & (zz > sub)
        sub[win] = zz[win]
        c3 = (l0[..., None] * (col[a] * shade[a]) + l1[..., None] * (col[b] * shade[b]) + l2[..., None] * (col[c] * shade[c]))
        img[y0:y1 + 1, x0:x1 + 1][win] = c3[win] * 255
    del K
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def picture(h, out, size=260):
    """the desk's picture of an edit file's "hands" section: the right hand from the back and from the palm, open and as a fist"""
    num = sides(h)['r']
    H = kit_hand(num, 8000)
    skin = colour(num.get('colour')) if num.get('colour') else np.array([.78, .58, .48]) ** 2.2
    nail = colour(num['nail_colour']) if num.get('nail_colour') else skin + (1 - skin) * num['nail_light']
    col = (H['nail'][:, None] * nail + (1 - H['nail'][:, None]) * skin) ** (1 / 2.2) * (.7 + .3 * H['ao'])[:, None]
    sheet = Image.new('RGB', (size * 4, size), (30, 30, 30))
    for i, (p, v) in enumerate([('rest', 'back'), ('rest', 'palm'), ('fist', 'palm'), ('point', 'back')]):
        P, _ = pose(H['P'], H['F'], H['AB'], p)
        sheet.paste(render(P, H['T'], col, v, size), (i * size, 0))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out


def presets_sheet(out, size=200, per_row=8):
    """every preset as the kit makes it, open (from the back) and as a fist (from the palm), in one picture (batch 79)"""
    from PIL import ImageDraw
    cols = list(PRESETS)
    rows = (len(cols) + per_row - 1) // per_row
    sheet = Image.new('RGB', (size * per_row, (size * 2 + 18) * rows), (30, 30, 30))
    for k, name in enumerate(cols):
        i, y0 = k % per_row, (k // per_row) * (size * 2 + 18)
        num = numbers(name)
        H = kit_hand(num, 8000)
        skin = colour(num.get('colour')) if num.get('colour') else np.array([.78, .58, .48]) ** 2.2
        nail = colour(num['nail_colour']) if num.get('nail_colour') else skin + (1 - skin) * num['nail_light']
        col = (H['nail'][:, None] * nail + (1 - H['nail'][:, None]) * skin) ** (1 / 2.2) * (.7 + .3 * H['ao'])[:, None]
        for r, (p, v) in enumerate((('rest', 'back'), ('fist', 'palm'))):
            P, _ = pose(H['P'], H['F'], H['AB'], p)
            sheet.paste(render(P, H['T'], col, v, size), (i * size, y0 + 18 + r * size))
        ImageDraw.Draw(sheet).text((i * size + 4, y0 + 3), name, fill=(230, 230, 230))
    use(5)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out


# ---------------------------------------------------------------- the character's edit file (batch 78)

def sculpt_delta(doc, binc, h, project):
    """the offsets of a sculpted hand (the edit's "sculpt": a model saved from Blender, and the numbers it was sculpted on), in
    the kit's frame, for put(..., delta=). The hands are made again with those numbers on this model and matched point by point
    (by their UVs, which sculpting does not change); raises Refused when the points are not the same"""
    sc = h['sculpt']
    f = Path(project) / sc['file']
    if not f.is_file():
        raise Refused(f'{sc["file"]} is not there')
    over = {k: v for k, v in (sc.get('over') or {}).items() if k != 'sculpt'}
    rec = {}
    d0, b0 = json.loads(json.dumps(doc)), bytearray(binc)
    put(d0, b0, sides(over), mesh_size(over), log=lambda *a: None, record=rec)
    sd, sb = rc.read_glb(f)
    delta = {}
    for s, r in rec.items():
        m = next((m for m in sd.get('meshes', []) if m.get('name') == f'hand_{s}'), None)
        if m is None:
            raise Refused(f'{sc["file"]} has no mesh hand_{s}; save the whole model from Blender with the hands named as they were')
        at = m['primitives'][0]['attributes']
        P = rc.accessor(sd, sb, at['POSITION']).astype(float)
        if len(P) != len(r['used']) or 'TEXCOORD_0' not in at:
            raise Refused(f'{sc["file"]}: its hand_{s} has {len(P):,} points and the hands made now have {len(r["used"]):,}; sculpt the '
                          f'hands of this build without adding or taking away points (Sculpt mode, or moving points), or take the sculpt out')
        UV = rc.accessor(sd, sb, at['TEXCOORD_0']).astype(float)
        dist, cand = cKDTree(r['UV']).query(UV, 4)
        pick = np.empty(len(P), int)
        for i in range(len(P)):                                 # the same UV; where two points share it, the nearer one
            ok = cand[i][dist[i] < 1e-4]
            pick[i] = ok[np.argmin(np.linalg.norm(r['V'][ok] - P[i], axis=1))] if len(ok) else -1
        if (pick < 0).any() or len(np.unique(pick)) != len(pick):
            raise Refused(f'{sc["file"]}: its hand_{s} has as many points as the hands made now, but not the same ones (their UVs '
                          f'differ); sculpt the hands of this build without remeshing, or take the sculpt out')
        B = r['V'][pick]
        w = r['g'][pick] > .99                                  # line up on the hand itself, in case the model moved since
        cs, cb = P[w].mean(0), B[w].mean(0)
        U, _, Vt = np.linalg.svd((P[w] - cs).T @ (B[w] - cb))
        Rot = (U @ np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))]) @ Vt).T
        al = (P - cs) @ Rot.T + cb
        d = al - B
        delta[s] = (r['used'][pick], d @ r['Q'] @ r['mir'] / r['k'])
    return delta


def apply(src, out, h, project=None, log=print):
    """the hands of an edit file's "hands" section (h) on the model src, written to out; returns what put() did per side ({} when
    the model has no five-fingered hand: then nothing is written). A sculpt that does not fit is left out with a WARN line"""
    bad = problems(h)
    if bad:
        raise ValueError('; '.join(bad))
    doc, binc = rc.read_glb(src)
    delta = None
    if 'sculpt' in h:
        try:
            delta = sculpt_delta(doc, binc, h, project or '.')
        except Refused as e:
            log(f'WARN: {e}; the hands are made without the sculpt')
    done = put(doc, binc, sides(h), mesh_size(h), log=log, delta=delta)
    if done:
        doc['extras']['hand_mesh']['edit'] = {k: v for k, v in h.items() if k != 'sculpt'}
        if delta:
            doc['extras']['hand_mesh']['sculpt'] = h['sculpt']['file']
        rc.write_glb(out, doc, binc)
    return done


def _value(v):
    try:
        return float(v)
    except ValueError:
        return v


def _section(script, cid):
    import char_edit as CE
    x = CE.read(Path(script).parent, cid) or {}
    return x.get('hands') or {}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('put')
    p.add_argument('--model', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--size', default='film', help='film, game, or a kit size: 2000 4000 8000 16000 full')
    p.add_argument('--preset', choices=sorted(PRESETS))
    p.add_argument('--set', nargs='*', default=[], help='number=value, e.g. tendons=0.5 colour=#c99a82')
    sub.add_parser('info')
    p = sub.add_parser('presets', help='every preset open and as a fist, in one picture')
    p.add_argument('--out', required=True)
    p = sub.add_parser('picture', help='the right hand of a character\'s edit file (or of --set), back and palm, open, fist, point')
    p.add_argument('script', nargs='?')
    p.add_argument('character', nargs='?')
    p.add_argument('--set', nargs='*', default=[])
    p.add_argument('--out', required=True)
    p = sub.add_parser('sculpt', help='keep a hand sculpted in Blender as a difference on top of the sliders')
    p.add_argument('script')
    p.add_argument('character')
    p.add_argument('glb', help='the model saved from Blender, with hand_l and hand_r as the models step made them')
    p.add_argument('--out', required=True, help='the models step\'s output folder (it holds work/models/<character>/before_hands.glb)')
    o = ap.parse_args()
    if o.cmd == 'info':
        K = kit()
        print(json.dumps(dict(sizes=SIZES, kit=[k[3:-4] for k in K if k.endswith('_vid')], presets=PRESETS,
                              sliders={k: dict(lowest=v[0], highest=v[1], default=v[2], what=v[3]) for k, v in SLIDERS.items()},
                              colours='colour, nail_colour: "#rrggbb"', clips=[f'fingers_{n}' for n in K['clip_names']]), indent=1))
        return
    if o.cmd == 'presets':
        print(presets_sheet(o.out))
        return
    if o.cmd == 'picture':
        h = _section(o.script, o.character) if o.script else {}
        h = {**h, **{k: _value(v) for k, v in (x.split('=', 1) for x in o.set)}} or {'preset': 'man'}
        print(picture(h, o.out))
        return
    if o.cmd == 'sculpt':
        import shutil
        import char_edit as CE
        project = Path(o.script).parent
        h = _section(o.script, o.character)
        if not h:
            sys.exit(f'{o.character} has no real hands yet: add a "hands" section first (the desk, or char_edit.py add)')
        base = Path(o.out) / 'work' / 'models' / o.character / 'before_hands.glb'
        if not base.is_file():
            sys.exit(f'{base} is not there: run the models step once with the hands on')
        over = {k: v for k, v in h.items() if k != 'sculpt'}
        dest = Path('models_edit') / f'{o.character}_hands.glb'
        (project / 'models_edit').mkdir(exist_ok=True)
        keep = (project / dest).read_bytes() if (project / dest).is_file() else None
        shutil.copyfile(o.glb, project / dest)
        doc, binc = rc.read_glb(base)
        try:
            sculpt_delta(doc, binc, {**over, 'sculpt': {'file': dest.as_posix(), 'over': over}}, project)
        except Refused as e:
            if keep is None:
                (project / dest).unlink()
            else:
                (project / dest).write_bytes(keep)
            sys.exit(str(e))
        d = json.loads(Path(o.script).read_text(encoding='utf-8'))
        CE.add(project, d, o.character, 'hands', {'sculpt': {'file': dest.as_posix(), 'over': over}}, what='hands sculpted in Blender')
        print(f'{dest}: kept as a difference on top of the sliders; the next models run puts it on')
        return
    t0 = time.time()
    num = numbers(o.preset, **{k: _value(v) for k, v in (x.split('=', 1) for x in o.set)})
    doc, binc = rc.read_glb(o.model)
    done = put(doc, binc, num, o.size if o.size in SIZES else ('full' if o.size == 'full' else int(o.size)))
    if not done:
        print('no hand to replace; nothing written')
        sys.exit(3)
    rc.write_glb(o.out, doc, binc)
    print(f'{o.out}: {time.time() - t0:.1f} s')


if __name__ == '__main__':
    main()
