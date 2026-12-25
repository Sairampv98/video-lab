"""Contacts written in a video script: what touches what and when. The movement, the splash and the dent are timed to it.

    "contacts": [{"do": "leap",   "who": "fish",  "on": "pond",   "during": [0.3, 0.6], "to": [1, 0]}]
    "contacts": [{"do": "bounce", "who": "giant", "on": "castle", "during": [0.1, 0.8], "times": 3, "up_m": 0.5, "then": "sit"}]
    "contacts": [{"do": "bounce", "who": "giant", "on": "castle", "at": [0.5, 0], "during": [0.4, 0.7], "then": "sit"}]

    leap     out of the water where it stands in the cast (`at`), through the air, and in again at `to`. It breaks the surface
             at the start of `during`. up_m: how high its middle gets; without it the end of `during` decides
    bounce   jumps on something soft, `times` times and `up_m` high, then stands or sits (`then`). It starts at the start of
             `during` and takes the time the jumps need. dent_m: how deep it sinks when it lands. at: where on the piece it
             lands; from its place in the cast it walks round to the piece and jumps on from the ground, over the walls

A bouncing character may have `actions` in the cast, before and after `during`: they are mixed into its one clip, with
the walk, at the joins. Standing, an action moves the whole body; walking or sitting, only the chest, the arms and the
head, and while it sits the arm the action uses leaves the bed. A leap has none: it is under water before and after.

`on` names a set piece of the place: one with "water": {"size_m": [5, 3]} (made here), or any shape with "soft": true.

This is no full simulation. The body follows a written path: free fall in the air, a spring on the ground. Only the surface is
calculated, as one sheet of heights (Sheet) that the body's own vertices push; water and a bouncy castle differ in four
numbers. A splash is thrown, not simulated: points thrown up row after row make a sheet of water that tears, drops with
drag fly along it, drawn out along their way, and foam stays where they land (after AnyWater's breaking wave, MIT). On a
bouncy castle the dent slopes, the towers lean in and the sides swell. The result is baked into plain glTF, one file per
surface and scene in OUT/contacts, with no skin and no bones: a surface is a mesh with a few morph targets (the main
shapes of its movement), and the splash, the drops and the foam are meshes with one morph target for each frame of their
life. Weights stay 0 to 1 and add up to at most 1, as Godot needs. Any program that plays glTF plays them. Only numpy; a
scene takes a few seconds on the CPU.
"""
import copy
import math
import re
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import clip_check as CC    # noqa: E402
import hold as HO          # noqa: E402
import rig_clips as rc     # noqa: E402

DO = ('leap', 'bounce')
G = 9.81
CLIP = 'contact'
M = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.0]])         # a model's axes (Y up) to the script's (Z up)
POSES = {'stand': 'idle_subtle', 'air': 'jump_air', 'sit': 'sit_ground_idle', 'crouch': 'crouch_idle'}     # motion scripts, CC0


# ------------------------------------------------ the script
def pieces_of(d, sc):
    env = next((e for e in d.get('environments', []) if e.get('id') == sc.get('environment')), {})
    return {p.get('id'): p for p in env.get('set_pieces', [])}


def pair(v):
    """two numbers; the checker of the schema leaves None where it took a wrong value away"""
    return isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v)


def problems(d):
    """mistakes, in the words script3d.py check prints"""
    e, people = [], {c.get('id') for c in d.get('characters', [])}
    for env in d.get('environments', []):
        for p in env.get('set_pieces', []):
            size = (p.get('water') or {}).get('size_m') if isinstance(p.get('water', {}), dict) else 0
            if 'water' in p and not (isinstance(size, list) and len(size) == 2 and all(isinstance(v, (int, float)) and v > 0 for v in size)):
                e.append(f'environment {env.get("id")}: set piece {p.get("id")}: water needs "size_m": [length, width]')
    for sc in d.get('scenes', []):
        cast, there, seen = {c.get('id'): c for c in sc.get('cast') or []}, pieces_of(d, sc), set()
        for x in sc.get('contacts') or []:
            w = f'scene {sc.get("id")}: contact {x.get("do")} of {x.get("who")}'
            if x.get('do') not in DO:
                e.append(f'{w}: `do` must be one of {", ".join(DO)}'); continue
            if x.get('who') not in cast or x['who'] not in people:
                e.append(f'{w}: `who` must be a character in the cast of the scene'); continue
            if x['who'] in seen:
                e.append(f'{w}: one contact for each character in a scene')
            seen.add(x['who'])
            c, on = cast[x['who']], there.get(x.get('on'))
            if c.get('move_to'):
                e.append(f'{w}: the contact, with actions before and after it, is all it does in this scene; leave out move_to '
                         '(the contact\'s `at` makes it walk there)')
            if c.get('holds') is not None and not (isinstance(c['holds'], list) and len(c['holds']) <= 1):
                e.append(f'{w}: `holds` is one prop at most during a contact')
            du = x.get('during', [0.2, 0.6])
            for a in c.get('actions') or []:
                if x['do'] == 'leap':
                    e.append(f'{w}: a leap is all it does in this scene, under water before and after; leave out its actions'); break
                if not isinstance(a, dict):
                    continue
                if a.get('prop'):
                    e += prop_problems(w, a, x, du); continue
                ad = a.get('during', [0.2, 0.8])
                if pair(ad) and pair(du) and ad[0] < du[1] and du[0] < ad[1]:
                    e.append(f'{w}: action "{a.get("do")}" is during the contact; put it before or after `during`')
            for o in sc.get('cast') or []:                      # somebody gives it something
                for a in o.get('actions') or [] if o is not c else ():
                    if isinstance(a, dict) and a.get('do') == 'give' and a.get('to') == x['who'] and pair(du) and \
                            pair(a.get('during', [0.2, 0.8])) and a.get('during', [0.2, 0.8])[0] >= du[0]:
                        e.append(f'{w}: {o.get("id")} gives it {a.get("prop")} after its contact begins; it takes things only before '
                                 'it walks to the piece, standing on the ground')
            if 'at' in x and (x['do'] != 'bounce' or not (isinstance(x['at'], list) and len(x['at']) == 2
                                                         and all(isinstance(v, (int, float)) for v in x['at']))):
                e.append(f'{w}: `at` is for a bounce: the place [x, y] on the set piece where it lands'
                         + ('; a leap starts where it stands in the cast' if x['do'] == 'leap' else ''))
            need = 'water' if x['do'] == 'leap' else 'soft'
            if not on or not on.get(need):
                e.append(f'{w}: `on` must be a set piece of its place with "{need}"')
            if not (isinstance(du, list) and len(du) == 2 and all(isinstance(v, (int, float)) for v in du) and 0 <= du[0] < du[1] <= 1):
                e.append(f'{w}: `during` must be [start, end], two parts of the scene from 0 to 1')
            to = x.get('to')
            if x['do'] == 'leap' and not (isinstance(to, list) and len(to) == 2 and all(isinstance(v, (int, float)) for v in to)):
                e.append(f'{w}: `to` must be the place [x, y] where it goes in again')
            elif x['do'] == 'leap' and on and on.get('water') and not e:
                size, at = on['water']['size_m'], on.get('at', [0, 0])
                for name, p in (('at', c.get('at', [0, 0])), ('to', to)):
                    if pair(p) and pair(at) and sum(((p[i] - at[i]) / (0.5 * size[i])) ** 2 for i in (0, 1)) > 0.8:
                        e.append(f'{w}: `{name}` is not in the water, or too close to its edge')
            if x.get('then', 'stand') not in ('stand', 'sit'):
                e.append(f'{w}: `then` must be stand or sit')
            if not (isinstance(x.get('times', 2), int) and 1 <= x.get('times', 2) <= 10):
                e.append(f'{w}: `times` must be a whole number from 1 to 10')
            for k in ('up_m', 'dent_m'):
                if k in x and not (isinstance(x[k], (int, float)) and x[k] > 0):
                    e.append(f'{w}: `{k}` must be more than 0')
    return e


BEFORE_ONLY = ('pick_up', 'put_down', 'give')             # on the ground, where the props plan puts the prop and the other one


def prop_problems(w, a, x, du):
    """an action with a prop by somebody with a contact: one that hands it from or to a place or a person (tools/handling.py)
    comes before the walk to the piece, where it stands on the ground; a throw may also come once it sits; never during the
    jump or the bounce, where the hands are busy"""
    import handling as HD
    if not HD.handles(a):
        return [f'{w}: action "{a.get("do")}" with {a.get("prop")}: in a scene with a contact only pick_up, put_down, give and throw are done with a prop']
    ad = a.get('during', [0.2, 0.8])
    if not (pair(ad) and pair(du)) or ad[0] < du[0]:
        return []
    if a['do'] in BEFORE_ONLY:
        return [f'{w}: action "{a["do"]}" {a["prop"]} starts during or after the contact; it comes before the walk to the piece, '
                'standing on the ground (start it before `during`)']
    if x.get('then') != 'sit' or ad[0] < du[1]:
        return [f'{w}: action "throw" {a["prop"]} falls during the contact; throw before `during`, or after it with "then": "sit"']
    return []


# ------------------------------------------------ small mathematics
def ease(t, a, b):
    u = np.clip((t - a) / max(b - a, 1e-6), 0, 1)
    return u * u * (3 - 2 * u)


def turn(axis, a):
    """rotation matrices about an axis, one per angle in radians"""
    a = np.asarray(a, float)[..., None, None]
    x, y, z = np.asarray(axis, float) / np.linalg.norm(axis)
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(a) * k + (1 - np.cos(a)) * (k @ k)


def quats(R):
    q = np.array([rc.mat_quat(m) for m in R])
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    return np.concatenate([q[:1], q[1:] * np.cumprod(np.where((q[1:] * q[:-1]).sum(1) < 0, -1, 1))[:, None]])


def blur(a, n=1):
    for _ in range(n):
        p = np.pad(a, 1, mode='edge')
        a = (p[1:-1, 1:-1] * 4 + 2 * (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:])
             + p[:-2, :-2] + p[:-2, 2:] + p[2:, :-2] + p[2:, 2:]) / 16
    return a


class Sheet:
    """A surface as one sheet of heights over a grid: waves with speed `wave`, a pull back to rest `back` (turns per second), a
    loss `loss`, and `inside` (0 to 1 per cell: how free it is to move). A body pushes it down (`below`) or takes it along"""

    def __init__(self, lo, hi, cells, wave, back, loss, inside):
        self.lo, self.hi = np.asarray(lo, float), np.asarray(hi, float)
        self.dx = float((self.hi - self.lo).max()) / cells
        self.n = np.maximum(8, np.ceil((self.hi - self.lo) / self.dx).astype(int)) + 1
        self.x, self.y = (self.lo[i] + self.dx * np.arange(self.n[i]) for i in (0, 1))
        X, Y = np.meshgrid(self.x, self.y, indexing='ij')
        self.free = inside(X, Y)
        self.wave, self.back, self.loss = wave, (2 * math.pi * back) ** 2, loss
        self.h, self.v = np.zeros(self.n), np.zeros(self.n)

    def cell(self, p):
        """grid indices of points, and which of them lie on the grid"""
        i = np.round((p - self.lo) / self.dx).astype(int)
        return i, ((i >= 0) & (i < self.n)).all(-1)

    def lowest(self, P):
        """per cell the lowest point of a body over it (inf: none), its gaps closed"""
        i, ok = self.cell(P[:, :2])
        low = np.full(self.n, np.inf)
        np.minimum.at(low, (i[ok, 0], i[ok, 1]), P[ok, 2])
        p = np.pad(low, 1, constant_values=np.inf)
        near = np.stack([p[1 + a:p.shape[0] - 1 + a, 1 + b:p.shape[1] - 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)])
        return np.where(np.isfinite(low), low, near.min(0))

    def step(self, dt, below=None, taken=None):
        n = max(1, int(math.ceil(dt * self.wave / (0.5 * self.dx))), int(math.ceil(dt * math.sqrt(self.back) / 0.4)))
        s = dt / n
        for _ in range(n):
            p = np.pad(self.h, 1, mode='edge')
            bend = (p[2:, 1:-1] + p[:-2, 1:-1] + p[1:-1, 2:] + p[1:-1, :-2] - 4 * self.h) / self.dx ** 2
            self.v = (self.v + s * (self.wave ** 2 * bend - self.back * self.h)) * math.exp(-self.loss * s)
            if taken is not None:                              # (share, speed): it moves with the body
                self.v += (taken[1] - self.v) * taken[0] * min(1.0, 14 * s)
            h = (self.h + s * self.v) * self.free
            if below is not None:
                h = np.minimum(h, np.where(self.free > 0, np.where(np.isfinite(below), below, 0) * self.free + np.where(np.isfinite(below), 0, 1e9), 0))
            self.v, self.h = (h - self.h) / s, h
        return self.h


# ------------------------------------------------ baking
def shapes(H, close=0.04):
    """a movement H (frames, points) as poses of it and how much of each a frame has: weights (frames, k) @ poses (k, points).
    A frame lies between two poses that follow each other, so the weights are 0 to 1 and add up to 1 at most: Godot keeps
    only the direction of a normal after each shape it adds, and large weights would turn the light over on the way"""
    n, most = len(H), np.abs(H).max()
    if most < 1e-9:
        return np.zeros((n, 1)), np.zeros((1, H.shape[1])), 0.0
    keys, off = [0], 0.0
    while keys[-1] < n - 1:
        a, good = keys[-1], keys[-1] + 1
        for b in range(a + 2, n):                               # as far as a straight way between two poses is good enough
            u = (np.arange(a + 1, b) - a)[:, None] / (b - a)
            miss = np.abs(H[a + 1:b] - H[a] * (1 - u) - H[b] * u).max() / most
            if miss > close:
                break
            good, last = b, miss
            off = max(off, float(last))
        keys.append(good)
    W = np.stack([np.interp(np.arange(n), keys, np.eye(len(keys))[k]) for k in range(len(keys))], 1)
    B = H[keys]
    some = np.abs(B).max(1) > 1e-4 * most                       # at rest it is the mesh itself
    return W[:, some], B[some], off


def index_accessor(d, b, F):
    b.extend(b'\0' * (-len(b) % 4))
    raw = F.astype(np.uint32).tobytes()
    d.setdefault('bufferViews', []).append({'buffer': 0, 'byteOffset': len(b), 'byteLength': len(raw), 'target': 34963})
    b.extend(raw)
    d.setdefault('accessors', []).append({'bufferView': len(d['bufferViews']) - 1, 'componentType': 5125, 'count': F.size, 'type': 'SCALAR'})
    return len(d['accessors']) - 1


def positions(d, b, P):
    a = rc.add_accessor(d, b, P, 'VEC3')
    d['accessors'][a].update(min=[float(v) for v in P.min(0)], max=[float(v) for v in P.max(0)])
    return a


def short(d, b, V, bits=16):
    """vectors with 8 or 16 bits a number instead of 32, when all numbers are from -1 to 1. Of 16 bits a step is 0.03 mm.
    glTF wants the extension under extensionsRequired as well, but Godot 4.8 refuses a file that has it there; it reads the
    short numbers right"""
    if not len(V) or np.abs(V).max() > 1:
        return positions(d, b, V)
    kind, code = ((np.int16, 5122), (np.int8, 5120))[bits == 8]
    q = np.zeros((len(V), 4), kind)                             # the fourth is only there because a row starts at a multiple of 4 bytes
    q[:, :3] = np.round(np.asarray(V) * np.iinfo(kind).max)
    b.extend(b'\0' * (-len(b) % 4))
    d.setdefault('bufferViews', []).append({'buffer': 0, 'byteOffset': len(b), 'byteLength': q.nbytes, 'byteStride': q.strides[0]})
    b.extend(q.tobytes())
    d.setdefault('accessors', []).append({'bufferView': len(d['bufferViews']) - 1, 'componentType': code, 'normalized': True, 'count': len(V), 'type': 'VEC3',
                                          'min': q[:, :3].min(0).tolist(), 'max': q[:, :3].max(0).tolist()})
    d['extensionsUsed'] = sorted({*d.get('extensionsUsed', []), 'KHR_mesh_quantization'})
    return len(d['accessors']) - 1


def add_morphs(d, b, node, parts, W, ts, bits=16):
    """the movement on a mesh: parts [(primitive, [(shape's shift, shape's turn of the normals), ...])], W the weights. With 8
    `bits` the normals are up to half a degree off: good enough for what does not shine"""
    for pr, deltas in parts:
        pr['targets'] = [{'POSITION': short(d, b, p), 'NORMAL': short(d, b, n, bits)} for p, n in deltas]
    d['meshes'][d['nodes'][node]['mesh']]['weights'] = [0.0] * W.shape[1]
    an = next((a for a in d.setdefault('animations', []) if a['name'] == CLIP), None)
    if an is None:
        an = {'name': CLIP, 'samplers': [], 'channels': []}
        d['animations'].append(an)
    an['samplers'].append({'input': rc.add_accessor(d, b, ts, 'SCALAR'), 'output': rc.add_accessor(d, b, W.reshape(-1), 'SCALAR'), 'interpolation': 'LINEAR'})
    an['channels'].append({'sampler': len(an['samplers']) - 1, 'target': {'node': node, 'path': 'weights'}})


def on_sheet(sheet, h, P):
    """the height of a surface under points"""
    q = np.clip((P[:, :2] - sheet.lo) / sheet.dx, 0, sheet.n - 1.001)
    i, h = q.astype(int), h.reshape(sheet.n)
    u, v = (q - i).T
    return (h[i[:, 0], i[:, 1]] * (1 - u) + h[i[:, 0] + 1, i[:, 1]] * u) * (1 - v) + (h[i[:, 0], i[:, 1] + 1] * (1 - u) + h[i[:, 0] + 1, i[:, 1] + 1] * u) * v


def slopes(sheet, B):
    """how steep each shape is along x and y"""
    B = B.reshape(-1, *sheet.n)
    return np.gradient(B, sheet.dx, axis=1), np.gradient(B, sheet.dx, axis=2)


def ellipse(a, b, soft):
    return lambda x, y: np.clip((1 - np.sqrt((x / a) ** 2 + (y / b) ** 2)) / soft, 0, 1)


# ------------------------------------------------ water
def pond(piece):
    """(length, width, height of the water over the ground) of a pond"""
    a, b = piece['water']['size_m']
    return float(a), float(b), float(piece['water'].get('level_m', min(0.35, 0.07 * min(a, b))))


def write_pond(out, piece, seed, sheet=None, H=None, ts=None):
    """the pond as glTF: its water with the movement H, and a bank round it"""
    a, b, level = pond(piece)
    d, bb = {'asset': {'version': '2.0', 'generator': 'video-lab contacts.py'}, 'scene': 0, 'scenes': [{'nodes': [0, 1]}],
             'nodes': [{'name': 'water', 'mesh': 0}, {'name': 'bank', 'mesh': 1}],
             'materials': [{'name': 'water', 'pbrMetallicRoughness': {'baseColorFactor': [0.035, 0.16, 0.2, 1], 'metallicFactor': 0.1, 'roughnessFactor': 0.12}},
                           {'name': 'bank', 'pbrMetallicRoughness': {'baseColorFactor': [0.2, 0.16, 0.1, 1], 'metallicFactor': 0, 'roughnessFactor': 0.95}}]}, bytearray()
    if sheet is None:
        sheet = Sheet([-a / 2, -b / 2], [a / 2, b / 2], 24, 1, 0, 1, ellipse(a / 2, b / 2, 0.2))
    X, Y = np.meshgrid(sheet.x, sheet.y, indexing='ij')
    keep = ((X / (a / 2)) ** 2 + (Y / (b / 2)) ** 2 < 1.08).ravel()
    P = np.stack([X.ravel(), np.full(X.size, level), -Y.ravel()], 1)
    n, m = sheet.n
    q = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)[None]).ravel()
    F = np.concatenate([np.stack([q, q + m, q + m + 1], 1), np.stack([q, q + m + 1, q + 1], 1)])
    F = F[keep[F].all(1)]
    used, F = np.unique(F, return_inverse=True); F = F.reshape(-1, 3)
    water = {'attributes': {'POSITION': positions(d, bb, P[used]), 'NORMAL': rc.add_accessor(d, bb, np.tile([0, 1.0, 0], (len(used), 1)), 'VEC3'),
                            'TEXCOORD_0': rc.add_accessor(d, bb, P[used][:, [0, 2]], 'VEC2')},
             'indices': index_accessor(d, bb, F), 'material': 0}
    # the bank: a low uneven ring, from under the water to the ground outside
    rng, k = np.random.default_rng(seed), 96
    t = np.linspace(0, 2 * math.pi, k + 1)[:-1]
    rough = sum(rng.uniform(0.3, 1) / f * np.sin(f * t + rng.uniform(0, 6.28)) for f in (2, 3, 5, 8, 13)) * 0.5
    wide = 0.07 * min(a, b)
    ring = [(-0.55, -1.4 * level), (-0.12, 0.02 * level), (0.25, 0.42 * level), (0.7, 0.2 * level), (1.35, -1.25 * level)]     # (outwards, over the water)
    R = np.concatenate([np.stack([np.cos(t) * (a / 2 + wide * (o + 0.22 * rough)), level + z + (0.16 * level * rough if 0 < o < 1 else 0 * t),
                                  -np.sin(t) * (b / 2 + wide * (o + 0.22 * rough))], 1) for o, z in ring])
    i = np.arange(k)
    BF = np.concatenate([np.concatenate([np.stack([r * k + i, (r + 1) * k + i, (r + 1) * k + (i + 1) % k], 1),
                                         np.stack([r * k + i, (r + 1) * k + (i + 1) % k, r * k + (i + 1) % k], 1)]) for r in range(len(ring) - 1)])
    N = np.zeros_like(R)
    fn = np.cross(R[BF[:, 1]] - R[BF[:, 0]], R[BF[:, 2]] - R[BF[:, 0]])
    if fn[:, 1].sum() < 0:
        BF, fn = BF[:, ::-1], -fn
    for c in range(3):
        np.add.at(N, BF[:, c], fn)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    bank = {'attributes': {'POSITION': positions(d, bb, R), 'NORMAL': rc.add_accessor(d, bb, N, 'VEC3')}, 'indices': index_accessor(d, bb, BF), 'material': 1}
    d['meshes'] = [{'name': 'water', 'primitives': [water]}, {'name': 'bank', 'primitives': [bank]}]
    off = 0.0
    if H is not None:
        W, B, off = shapes(H)
        H[:] = W @ B                                            # what lies on the water lies on what is shown
        gx, gy = (g.reshape(len(B), -1)[:, used] for g in slopes(sheet, B))
        zero = np.zeros(len(used))
        add_morphs(d, bb, 0, [(water, [(np.stack([zero, B[j, used], zero], 1), HO.unit(np.stack([-gx[j], zero + 1, gy[j]], 1)) - [0, 1.0, 0]) for j in range(len(B))])], W, ts)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    rc.write_glb(out, d, bb)
    return off


# ------------------------------------------------ a splash
# The way of AnyWater's breaking wave (interactions/physics.mjs by Apekshik Panigrahi, MIT), written again with numpy: points
# thrown up row after row make a sheet of water that tears, drops with drag fly along, and foam stays where they land.
SHUTTER = 0.5 / 24                                              # seconds: a drop is drawn as long as it flies in that time


def flown(p, v, k, t):
    """place and speed of what is thrown from p with speed v after t seconds; the air takes the share k of its speed a second"""
    s, down = (1 - np.exp(-k * t)) / k, np.array([0, 0, G])
    return p + v * s - down * (t - s) / k, v * np.exp(-k * t) - down * s


def drop_shape(rings):
    """a drop along x as (points, faces): two ends, and two rings round it for one that is large enough to be looked at"""
    if not rings:
        return (np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1.0]]),
                np.array([[0, 2, 4], [0, 4, 3], [0, 3, 5], [0, 5, 2], [1, 4, 2], [1, 3, 4], [1, 5, 3], [1, 2, 5]]))
    a, n = np.linspace(0, 2 * math.pi, 7)[:-1], 6
    ring = np.stack([0 * a, 0.88 * np.cos(a), 0.88 * np.sin(a)], 1)
    i, j = np.arange(n), (np.arange(n) + 1) % n
    return (np.concatenate([[[1, 0, 0], [-1, 0, 0]], ring + [0.5, 0, 0], ring - [0.6, 0, 0]]),
            np.concatenate([np.stack([0 * i, 2 + i, 2 + j], 1), np.stack([2 + i, 8 + i, 8 + j], 1), np.stack([2 + i, 8 + j, 2 + j], 1), np.stack([0 * i + 1, 8 + j, 8 + i], 1)]))


class Splash:
    """the water one body throws up where it goes through the surface. at: (x, y) in the pond, t0: when, speed: of the body,
    way: (x, y) its speed along the water, around: how far from its middle the water rises, size: of the largest drops"""
    ROWS, ROUND = 10, 96

    def __init__(self, rng, at, t0, speed, way, around, size, drops, lasts, power=1.0, more=()):
        R, K = self.ROWS, self.ROUND
        a, i = np.linspace(0, 2 * math.pi, K, endpoint=False), np.arange(R)[:, None] / (R - 1)
        self.t0, self.at, self.around, self.first, self.frames = t0, np.asarray(at, float), around, None, []
        p1, p2, p3, p4, p5 = rng.uniform(0, 2 * math.pi, 5)
        ripple = (np.sin(5 * a + p1) + 0.6 * np.cos(11 * a + p2) + 0.3 * np.cos(23 * a + p3)) / 1.9
        out = np.stack([np.cos(a), np.sin(a)], 1)
        share = power * (1 - i) ** 0.8                          # each row is thrown less than the one before
        front = 1 + 0.35 * np.clip(out @ np.asarray(way, float) / max(speed, 1e-6), -1, 1)
        self.born = np.repeat(t0 + lasts * i, K, 1)
        self.p = np.concatenate([self.at + out * (around * (0.9 + 0.3 * i))[..., None], np.zeros((R, K, 1))], 2)
        self.v = np.concatenate([out * (speed * (0.2 + 0.07 * ripple) * share * front)[..., None] + 0.12 * share[..., None] * np.asarray(way, float),
                                 (speed * (0.5 + 0.13 * ripple) * share)[..., None]], 2)
        loose = rng.uniform(-1, 1, (R, K, 2)) * [0.42 * 2 * math.pi / K, 0.05]      # no even net: its holes would be square
        self.v *= 1 + loose[..., 1:]
        c, s = np.cos(loose[..., 0]), np.sin(loose[..., 0])
        q = self.p[..., :2] - self.at
        self.p[..., :2] = self.at + np.stack([c * q[..., 0] - s * q[..., 1], s * q[..., 0] + c * q[..., 1]], -1)
        self.up = np.zeros((R, K), bool)
        n = np.arange(R - 1)[:, None]
        rough = (np.sin(7 * a + p4 + 0.6 * n) + 0.6 * np.sin(13 * a + p5 - 0.9 * n) + 0.5 * np.sin(29 * a + p1 + 2 * n)) / 4.2 + 0.5
        self.tears = self.born[:-1] + np.maximum(0.05, 2 * self.v[:-1, :, 2] / G * (0.18 + 0.36 * rough + rng.uniform(-0.05, 0.05, (R - 1, K))))
        self.apart = rng.uniform(-0.03, 0.03, (R - 1, K, 2))    # the two halves of a piece do not go at the same time
        # drops thrown with the rows, drops the sheet breaks into, and those that run off the body (more: time, place, speed, size)
        chance = np.repeat(share ** 1.65, K, 1) * (1 + 0.5 * ripple)
        c = rng.choice(R * K, drops, p=chance.ravel() / chance.sum())
        torn = rng.choice((R - 1) * K, int(0.4 * drops), p=(chance[:-1] / chance[:-1].sum()).ravel())
        m = drops + len(torn) + len(more)
        fine = rng.random(m)
        self.dr = size * np.where(fine < 0.06, rng.uniform(0.6, 1, m), 0.13 + 0.5 * fine ** 4)
        self.large = self.dr > 0.35 * size
        self.dk = (0.13 + 0.68 * (1 - fine))[:, None]
        self.dq = np.concatenate([np.full(drops, -1), torn, np.full(len(more), -1)])
        self.db = np.concatenate([self.born.ravel()[c] + rng.uniform(0, lasts / R, drops), self.tears.ravel()[torn], [x[0] for x in more]])
        v = self.v.reshape(-1, 3)[c]
        v = v * np.stack([*[rng.uniform(0.25, 2.2, drops)] * 2, rng.uniform(0.25, 1.25, drops)], 1) + rng.normal(0, 0.05 * speed * power, (drops, 3)) * [1, 1, 0.3]
        self.dp = np.concatenate([self.p.reshape(-1, 3)[c], np.zeros((len(torn), 3)), np.reshape([x[1] for x in more], (-1, 3))])
        self.dv = np.concatenate([v, rng.normal(0, 0.05 * speed * power, (len(torn), 3)), np.reshape([x[2] for x in more], (-1, 3))])
        self.dr[drops + len(torn):] = [x[3] for x in more]
        self.free = np.arange(m) >= drops + len(torn)           # it starts where it is told, not on the water
        self.going, self.done = np.zeros(m, bool), np.zeros(m, bool)

    def step(self, t, water):
        """one frame at the time t; water(P) tells the height under points. Returns [(x, y, size)] of the drops that come down"""
        if t < self.t0 and not (self.db <= t).any():
            return np.zeros((0, 3))
        new = (self.born <= t) & ~self.up
        self.p[new, 2] = water(self.p[new])
        self.up |= new
        P, v = flown(self.p, self.v, 0.3, np.maximum(t - self.born, 0)[..., None])
        P[..., 2] = np.maximum(np.where(self.up, P[..., 2], -9), water(P.reshape(-1, 3)).reshape(P.shape[:2]) - 0.01)
        around, up = np.roll(P, -1, 1) - np.roll(P, 1, 1), np.gradient(P, axis=0)
        N = HO.unit(np.cross(around, -up) + 1e-12)
        at = lambda A: np.stack([A[:-1], A[1:], np.roll(A, -1, 1)[1:], np.roll(A, -1, 1)[:-1]], 2)      # the four corners of each piece
        C, Cn = at(P), at(N)
        mid = C.mean(2, keepdims=True)
        half = [0, 1, 2, 0, 2, 3]
        C, Cn = (A[:, :, half].reshape(*A.shape[:2], 2, 3, 3) for A in (C, Cn))
        Cn = HO.unit(np.where(Cn[..., 2:] < 0, -Cn, Cn) + [0, 0, 0.8])      # light goes through it: no side of it is dark
        whole = np.clip(1 - (t - self.tears[..., None] - self.apart) / 0.06, 0, 1) * self.up[:-1, :, None]
        inner = C.mean(3, keepdims=True)
        C = inner + (C - inner) * whole[..., None, None]
        # the drops
        go = (self.db <= t) & ~self.going
        q = go & (self.dq >= 0)
        self.dp[q] = mid.reshape(-1, 3)[self.dq[q]]
        self.dv[q] += v[:-1].reshape(-1, 3)[self.dq[q]]
        q = go & (self.dq < 0) & ~self.free
        self.dp[q, 2] = water(self.dp[q])
        self.going |= go
        X, V = flown(self.dp, self.dv, self.dk, np.maximum(t - self.db, 0)[:, None])
        falls = self.going & ~self.done & (V[:, 2] < 0) & (X[:, 2] < water(X))
        self.done |= falls
        fast = np.linalg.norm(V, axis=1)
        a = V / np.maximum(fast, 1e-9)[:, None]
        b = HO.unit(np.cross(a, [0.31, 0.95, 0.02])); c = np.cross(a, b)
        long = self.dr + 0.5 * SHUTTER * fast
        wide = self.dr * (self.dr / long) ** 0.25
        there = (self.going & ~self.done)[:, None]
        drops = []
        for q, shape in ((~self.large, drop_shape(False)[0]), (self.large, drop_shape(True)[0])):
            axes = np.stack([a[q], b[q], c[q]], 1)
            stretch = np.stack([long[q], wide[q], wide[q]], 1) * there[q]
            drops += [X[q][:, None] + np.einsum('kc,ic,icd->ikd', shape, stretch, axes), HO.unit(np.einsum('kc,icd->ikd', shape / [2, 1, 1], axes))]
        if self.first is None:
            self.first = t
        self.frames.append((t, C.reshape(-1, 3), Cn.reshape(-1, 3), *[x.reshape(-1, 3) for x in drops]))
        return np.concatenate([X[falls][:, :2], self.dr[falls][:, None]], 1)

    def over(self, t):
        return bool(self.done.all()) and t > self.tears.max() + 0.1

    def parts(self):
        """[(material, points of one piece, faces, points per frame, normals per frame)]"""
        out = [(1, 3, np.arange(len(self.frames[0][1])).reshape(-1, 3), 1)]
        for at, some, (V, F) in ((3, ~self.large, drop_shape(False)), (5, self.large, drop_shape(True))):
            if some.any():
                out.append((0, len(V), (np.arange(some.sum())[:, None, None] * len(V) + F).reshape(-1, 3), at))
        return [(mat, k, F, [f[at] for f in self.frames], [f[at + 1] for f in self.frames]) for mat, k, F, at in out]


def froth(rng, flecks, water, ts, most=800):
    """foam: small ragged patches that lie on the water and get smaller. flecks: [(x, y, time, size, drift)], water(frame, P)"""
    pick = flecks if len(flecks) <= most else [flecks[i] for i in rng.choice(len(flecks), most, replace=False)]
    at, born, size, drift = (np.array([x[i] for x in pick], float) for i in range(4))
    life, a = rng.uniform(0.9, 1.9, len(pick)), np.linspace(0, 2 * math.pi, 8)[:-1]
    rim = np.stack([np.cos(a), np.sin(a)], 1) * rng.uniform(0.45, 1, (len(pick), 7, 1))
    frames = []
    for f in np.nonzero((ts >= born.min()) & (ts <= (born + life).max() + 0.05))[0]:
        age = np.maximum(ts[f] - born, 0)
        r = size * np.minimum(1, age / 0.12) * np.clip(1 - (age / life) ** 2, 0, 1)
        mid = at + drift * age[:, None]
        P = mid[:, None] + np.concatenate([np.zeros((len(pick), 1, 2)), rim], 1) * r[:, None, None]
        P = P.reshape(-1, 2)
        z = water(f, P) + 0.006
        frames.append((ts[f], np.concatenate([P, z[:, None]], 1), np.tile([0, 0, 1.0], (len(P), 1))))
    k = np.arange(len(pick))[:, None, None] * 8
    F = (k + np.stack([np.zeros(7, int), 1 + np.arange(7), 1 + (np.arange(7) + 1) % 7], 1)).reshape(-1, 3)
    return frames[0][0], [(2, 8, F, [f[1] for f in frames], [f[2] for f in frames])]


def write_splash(out, things, ts):
    """things: [(time of the first frame, parts)]: each a mesh that has one pose for every frame of its life, and is nowhere else"""
    look = lambda name, c, rough, **k: {'name': name, 'pbrMetallicRoughness': {'baseColorFactor': c, 'metallicFactor': 0.0, 'roughnessFactor': rough}, **k}
    d, b = {'asset': {'version': '2.0', 'generator': 'video-lab contacts.py'}, 'scene': 0, 'nodes': [], 'meshes': [],
            'materials': [look('drops', [0.8, 0.91, 0.94, 0.75], 0.1, alphaMode='BLEND'), look('sheet', [0.6, 0.81, 0.87, 0.5], 0.08, alphaMode='BLEND'),
                          look('foam', [0.86, 0.95, 0.97, 0.55], 0.9, alphaMode='BLEND')]}, bytearray()
    for t0, parts in things:
        node, n = len(d['nodes']), len(parts[0][3])
        d['nodes'].append({'name': f'splash_{node}', 'mesh': node})
        made = []
        for mat, k, F, P, N in parts:
            size = F.max() + 1                                  # before and after, each piece is one point
            if mat:                                             # thin: each side is a face, as Godot turns the normal of a
                F = np.concatenate([F, F[:, ::-1]])             # double-sided one over when it is seen from behind
            rest = np.repeat(P[0].reshape(-1, k, 3).mean(1), k, 0) @ M
            up = np.tile([0, 1.0, 0], (size, 1))
            pr = {'attributes': {'POSITION': positions(d, b, rest), 'NORMAL': rc.add_accessor(d, b, up, 'VEC3'), 'TEXCOORD_0': rc.add_accessor(d, b, rest[:, [0, 2]], 'VEC2')},
                  'indices': index_accessor(d, b, F), 'material': mat}
            made.append((pr, [(p @ M - rest, m @ M - up) for p, m in zip(P, N)]))
        d['meshes'].append({'name': f'splash_{node}', 'primitives': [pr for pr, _ in made]})
        W, f0 = np.zeros((len(ts), n)), int(np.argmin(np.abs(ts - t0)))
        W[f0 + np.arange(n), np.arange(n)] = 1
        add_morphs(d, b, node, made, W, ts)
    d['scenes'] = [{'nodes': list(range(len(d['nodes'])))}]
    rc.write_glb(out, d, b)


# ------------------------------------------------ bodies
class Actor:
    """a character whose one clip of a scene is written here"""

    def __init__(self, glb):
        self.body = CC.Body(glb)
        self.doc, self.bin, self.rig = self.body.doc, self.body.bin, self.body.rig
        self.anims = {a['name']: a for a in self.doc.get('animations', [])}
        self.top = next(j for j in self.body.order if j in self.body.joints or self.rig.by_name.get('spine_1') == j)
        few = np.arange(0, len(self.body.P), max(1, len(self.body.P) // 9000))
        self.few = few
        self.fixed = {}                                         # {node: {path: value}}: held as it is the whole clip (holding())

    def rest(self):
        return self.body.worlds(None, np.zeros(1))

    def worlds(self, ts, local, place):
        """{node: (frames, 4, 4)} for local {joint: turns} and place (frames, 4, 4): the whole body moved in the model's own space"""
        W = {}
        for j in self.body.order:
            up = self.rig.parent.get(j)
            L = np.repeat(np.asarray(rc.local_matrix(self.doc['nodes'][j]), float)[None], len(ts), 0)
            if j in local:
                L[:, :3, :3] = local[j] * np.asarray(self.doc['nodes'][j].get('scale', [1, 1, 1]), float)
            if j == self.top:
                L[:, :3, 3] = local.get('move', self.rig.rest_trans(j))
                P = np.eye(4) if up is None else W[up][0]
                L = np.linalg.inv(P) @ place @ P @ L
            W[j] = L if up is None else W[up] @ L
        return W

    def turned(self, W, local, turns):
        """the pose `local`, whose worlds are W, with the joints in `turns` turned to these ways in the model's space"""
        new, G = dict(local), {}
        for j in self.body.order:
            up = self.rig.parent.get(j)
            if up is None:
                G[j] = turns.get(j, W[j][:, :3, :3])
                continue
            own = np.swapaxes(W[up][:, :3, :3], 1, 2) @ W[j][:, :3, :3]
            G[j] = turns.get(j, G[up] @ own)
            if j in turns:
                new[j] = np.swapaxes(G[up], 1, 2) @ turns[j]
        return new

    def write(self, out, ts, local, place):
        """its clip, see worlds()"""
        if not out:
            return self.body.skin(self.worlds(ts, local, place), self.few)
        d, b = self.doc, self.bin
        for a in d.get('animations', []):
            a['name'] = 'old_' + a['name']
        d['animations'] = []                                   # this copy is for one scene and has one clip
        an, tin = {'name': CLIP, 'samplers': [], 'channels': []}, rc.add_accessor(d, b, ts, 'SCALAR')

        def add(j, path, v):
            an['samplers'].append({'input': tin, 'output': rc.add_accessor(d, b, v, 'VEC4' if path == 'rotation' else 'VEC3'), 'interpolation': 'LINEAR'})
            an['channels'].append({'sampler': len(an['samplers']) - 1, 'target': {'node': j, 'path': path}})
        up = self.rig.parent.get(self.top)
        P = np.eye(4) if up is None else self.rest()[up][0]
        L = np.repeat(np.eye(4)[None], len(ts), 0)
        L[:, :3, :3] = local.get(self.top, rc_rest(self.rig, self.top))
        L[:, :3, 3] = local.get('move', self.rig.rest_trans(self.top))
        T = np.linalg.inv(P) @ place @ P @ L
        add(self.top, 'translation', T[:, :3, 3]); add(self.top, 'rotation', quats(T[:, :3, :3]))
        for j, R in local.items():
            if j not in ('move', self.top):
                add(j, 'rotation', quats(R))
        for j, paths in self.fixed.items():
            for path, v in paths.items():
                add(j, path, np.repeat(np.asarray(v, float)[None], len(ts), 0))
        d['animations'].append(an)
        rc.write_glb(out, d, b)
        return self.body.skin(self.body.worlds(an, ts), self.few)


def rc_rest(rig, j):
    return CC.quat_mats(np.asarray(rig.rest_rot(j), float)[None])


def stage(V, at, deg, z):
    """a character's points in the script's space, standing at `at`, looking to deg"""
    a = math.radians(deg - 90)
    R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    return V @ M.T @ R.T + np.array([*at, z])


def leap(actor, x, c, ts, t0, dur, surface):
    """the way of a fish through the air and back; returns (local, place, times, deg, facts)"""
    r, P = actor.rig, actor.body.skin(actor.rest(), actor.few)[0]
    A, B = np.array(c.get('at', [0, 0]), float), np.array(x['to'], float)
    mid, size = (P.min(0) + P.max(0)) / 2, P.max(0) - P.min(0)
    way = float(np.linalg.norm(B - A))
    T = 2 * math.sqrt(2 * x['up_m'] / G) if x.get('up_m') else (x.get('during', [0.2, 0.6])[1] - x.get('during', [0.2, 0.6])[0]) * dur
    T = min(max(T, 0.25), 2.5)
    up, along = G * T / 2, way / T
    deg = math.degrees(math.atan2(B[0] - A[0], -(B[1] - A[1]))) if way > 0.05 else float(c.get('face_deg', 90))
    t = ts - t0
    high = up * t - 0.5 * G * t * t
    deep = -1.3 * float(size.max())                             # under water it levels out, where nobody sees it
    z = np.where(high > deep, high, deep)
    s = np.clip(t, -0.5, T + 0.5) * along                      # forward
    before = np.clip(t, -0.5, T + 0.5)
    pitch = np.arctan2(up - G * before, max(along, 0.35 * up))
    # the body swings from side to side, more and faster where it drives itself out and in the air
    drive = 0.35 + 0.65 * np.exp(-((t - 0.05) / 0.35) ** 2) + 0.5 * ((t > 0) & (t < T))
    phase = 2 * math.pi * np.cumsum(1.6 + 1.6 * np.minimum(drive, 1)) * (ts[1] - ts[0])
    local, chain = {}, []
    for name, amp, lag in [(f'spine_{i}', 4, 0.2 * i) for i in range(2, 6)] + [(f'neck_{i}', -3, 0.4) for i in (1, 2)] + [('head', -3, 0.5)] \
            + [(f'tail_{i}', 6 + 3 * i, 0.5 + 0.45 * i) for i in range(1, 9)]:
        j = r.idx(name)
        if j is not None and j != actor.top:
            chain.append(name)
            local[j] = rc_rest(r, j) @ turn([0, 1, 0], np.radians(amp) * drive * np.sin(phase - lag))
    roll = 0.25 * np.sin(np.clip(t / T, 0, 1) * math.pi)
    R = turn([0, 0, 1], pitch) @ turn([1, 0, 0], roll)
    place = np.repeat(np.eye(4)[None], len(ts), 0)
    place[:, :3, :3] = R
    place[:, :3, 3] = np.stack([s, z + surface, 0 * s], 1) - np.einsum('tij,j->ti', R, mid)
    return local, place, (t0, t0 + T), deg, {'out_s': round(t0, 3), 'in_s': round(t0 + T, 3), 'up_m': round(up * up / (2 * G), 3), 'speed': up, 'bones': len(chain)}


def first_flight(ground, apex):
    """(speed up, time in the air) of a jump from `ground` to the bed (0) over `apex`, all heights over the bed"""
    v = math.sqrt(2 * G * (apex - ground))
    return v, v / G + math.sqrt(2 * apex / G)


def bounce_path(ts, t0, times, up, dent, rest, start=None):
    """height of the lowest point over the surface: (z, {name: share per frame} of the poses, when it lands, when it sits,
    the last flight, (start, end) of the first flight). start: (ground, apex), heights over the bed: the first jump goes
    from the ground beside the piece onto it, as high as `apex`"""
    v = math.sqrt(2 * G * up)
    z, crouch, air, settle = np.full(len(ts), -rest if start is None else start[0]), np.zeros(len(ts)), np.zeros(len(ts)), 1e9
    down, rise, flight, press = 0.32, 0.5 * math.pi * dent / v, 2 * v / G, math.pi * dent / v
    t, lands, first = t0, [], None

    def put(a, b, fz, fc, fa=0.0):
        k = (ts >= a) & (ts < b)
        u = (ts[k] - a) / max(b - a, 1e-6)
        z[k], crouch[k], air[k] = fz(u), fc(u) if callable(fc) else fc, fa(u) if callable(fa) else fa
    if start is None:
        put(t, t + down, lambda u: -rest - (dent - rest) * ease(u, 0, 1), lambda u: ease(u, 0, 1)); t += down
        put(t, t + rise, lambda u: -dent * np.cos(0.5 * math.pi * u), lambda u: 1 - ease(u, 0, 1)); t += rise
    else:                                                       # hard ground: it crouches and pushes off where it stands
        g0 = start[0]
        put(t, t + down, lambda u: g0 + 0 * u, lambda u: ease(u, 0, 1)); t += down
        put(t, t + 0.12, lambda u: g0 + 0 * u, lambda u: 1 - ease(u, 0, 1)); t += 0.12
    for i in range(times):
        if i == 0 and start is not None:
            v1, T1 = first_flight(*start)
            put(t, t + T1, lambda u: g0 + v1 * u * T1 - 0.5 * G * (u * T1) ** 2, lambda u: 0.35 * ease(u, 0.7, 1), lambda u: np.sin(math.pi * u) ** 0.7)
            first, t = (t, t + T1), t + T1
            flight_now = T1
        else:
            put(t, t + flight, lambda u: v * u * flight - 0.5 * G * (u * flight) ** 2, lambda u: 0.35 * ease(u, 0.7, 1), lambda u: np.sin(math.pi * u) ** 0.7)
            t += flight
            flight_now = flight
        lands.append(t)
        if i < times - 1:
            put(t, t + press, lambda u: -dent * np.sin(math.pi * u), lambda u: 0.35 * (1 - u) + 0.65 * np.sin(math.pi * u)); t += press
    settle = t
    w, k = v / dent, 3.2                                       # the last time it swings out like a weight on a spring
    q = ts >= t
    s = ts[q] - t
    z[q] = -rest + np.exp(-k * s) * (rest * np.cos(w * s) + (k * rest - v) / w * np.sin(w * s))
    crouch[q] = 0.35 * np.exp(-6 * s) + 0.75 * np.clip(-(z[q] + rest) / dent, 0, 1)
    return z, crouch, air, lands, settle, flight_now, first


def clip_length(actor, name):
    an = actor.anims.get(name)
    return None if an is None else max(float(rc.accessor(actor.doc, actor.bin, s['input'])[-1, 0]) for s in an['samplers'])


def pose(actor, name, ts, start=None, loops=True):
    """{joint: turns, 'move': the top joint's own shift} of a clip over the scene. Without `start`: there and back, again and
    again (a pose that hardly moves, without a jump). With it: the clip begins then, and runs round and round (`loops`: a
    walk) or once, holding its last frame"""
    an = actor.anims.get(name)
    if an is None:
        return None
    L = clip_length(actor, name)
    if L <= 0.05:
        u = 0 * ts
    elif start is None:
        u = L - np.abs((ts % (2 * L)) - L)                      # there and back: no jump
    else:
        u = np.mod(ts - start, L) if loops else np.clip(ts - start, 0, L)
    W = actor.body.worlds(an, u)
    out = {}
    for j in actor.body.order:
        if j in actor.body.joints or j == actor.top:
            up = actor.rig.parent.get(j)
            Q = W[j] if up is None else np.linalg.inv(W[up]) @ W[j]
            out[j] = Q[:, :3, :3]
            if j == actor.top:
                out['move'] = Q[:, :3, 3]
    return out


def mix(a, b, w):
    """between two poses, w 0 to 1 per frame"""
    out = {}
    for j in a:
        if j == 'move':
            out[j] = a[j] + (b[j] - a[j]) * w[:, None]
            continue
        p, q = quats(a[j]), quats(b[j])
        dot = (p * q).sum(1, keepdims=True)
        q, dot = np.where(dot < 0, -q, q), np.clip(np.abs(dot), 0, 1)
        th = np.arccos(dot); s = np.sin(th); u = w[:, None]
        near = s < 1e-4
        m = np.where(near, p * (1 - u) + q * u, (np.sin((1 - u) * th) * p + np.sin(u * th) * q) / np.where(near, 1, s))
        out[j] = CC.quat_mats(m / np.linalg.norm(m, axis=1, keepdims=True))
    return out


def mix_some(a, b, w, joints):
    """a, with the joints in `joints` turned towards b's, w 0 to 1 per frame; its shift stays a's"""
    some = [j for j in joints if j in a and j in b]
    if not some:
        return dict(a)
    return {**a, **mix({j: a[j] for j in some}, {j: b[j] for j in some}, w)}


def window(ts, a, b, fade=0.25):
    """0 to 1 per frame: 1 from a to b, eased in and out over `fade` round each end"""
    return ease(ts, a - fade / 2, a + fade / 2) * (1 - ease(ts, b - fade / 2, b + fade / 2))


def upper(actor):
    """the joints of the chest, the arms, the neck and the head: what an action moves while the legs walk or sit"""
    i = actor.rig.idx('spine_2')
    return set() if i is None else set(rc.under(actor.rig, i))


def apart(A, B):
    """the angle in degrees between two rotations, per frame"""
    c = (np.einsum('tij,tij->t', A, B) - 1) / 2
    return np.degrees(np.arccos(np.clip(c, -1, 1)))


def arms_used(actor, act, w, stand=None, moves=25.0, away=50.0):
    """the sides of the arms that an action uses: they move more than `moves` degrees in it, or stay more than `away`
    degrees from the standing pose `stand`. A wave uses one arm; the other hangs and can rest on the bed, also when it stirs a
    little: a hand that strays less than 0.6 times as far from where it hangs as the other one is not used"""
    i, on, out = actor.rig.idx, w > 0.5, set()
    if not on.any():
        return out
    for s in 'lr':
        for n in ('arm_1', 'arm_2'):
            j = i(f'{n}_{s}')
            if j is None or j not in act:
                continue
            A = act[j][on]
            if apart(A, np.repeat(A[:1], len(A), 0)).max() > moves or (stand and j in stand and apart(A, stand[j][on]).mean() > away):
                out.add(s)
    chest = i('spine_2')
    if len(out) == 2 and stand and chest is not None and all(i(f'hand_{s}') is not None for s in 'lr'):
        far, eye = {}, np.repeat(np.eye(4)[None], len(w), 0)
        A, B = (actor.worlds(np.arange(len(w)), x, eye) for x in (act, stand))
        for s in 'lr':
            a, b = (np.einsum('tji,tj->ti', M[chest][:, :3, :3], M[i(f'hand_{s}')][:, :3, 3] - M[i(f'arm_1_{s}')][:, :3, 3]) for M in (A, B))
            far[s] = float(np.linalg.norm(a - b, axis=1)[on].max())
        less = min(far, key=far.get)
        if far[less] < 0.6 * max(far.values()):
            out.discard(less)
    return out


def hold_of(d, c, models, who, say=print, where=''):
    """(prop, its held clip) that a character in a contact has in its hands the whole scene, or None. The cast entry's `holds`,
    or the character's own; one prop, with the clips the models step made for holding it"""
    own = next((p.get('holds') for p in d.get('characters', []) if p.get('id') == who), None)
    want = c.get('holds', own) or []
    if not want:
        return None
    pid = want[0]
    clip = (((models[who].get('held') or {}).get(pid) or {}).get('clips') or {}).get('idle')
    if not clip:
        say(f'{where}{who} holds {pid}: WARN it has no clips to hold {pid} with (see the models step); {pid} is left out')
        return None
    return pid, clip


def holding(act, held_glb, pid, clip, local, ts, w=None):
    """(pose, sides): `local` with the arms that hold the prop turned as in the first frame of its held clip, the whole scene,
    or as much as `w` (0 to 1 per frame) says: only while the prop is in the hands. The hands close round it and the arms keep
    it in front of the chest while the body walks and jumps. held_glb: the model with that clip, when the actor's own copy has
    lost it. sides: the arms it takes ('l', 'r' or both)"""
    src = act if clip in act.anims else Actor(held_glb)
    hp = pose(src, clip, ts[:1])
    ip = pose(src, 'idle', ts[:1]) if 'idle' in src.anims else None
    i, name = src.rig.idx, {j: n for n, j in src.rig.by_name.items()}
    hang = name.get(src.rig.parent.get(i(f'hold_{pid}')), '')
    sides = {s for s in 'lr' if hang.endswith(f'_{s}') and hang.startswith(('hand', 'arm', 'finger'))}
    for s in 'lr':
        js = [i(f'{n}_{s}') for n in ('arm_1', 'arm_2')]
        if ip is not None and all(j in hp and j in ip for j in js if j is not None) and \
                max(float(apart(hp[j], ip[j])[0]) for j in js if j is not None) > 15:
            sides.add(s)
    out, k = dict(local), act.rig.idx(f'hold_{pid}')
    an = src.anims[clip]
    for ch in an['channels']:                                   # the point the prop hangs from, where the held clip has it
        if ch['target']['node'] == i(f'hold_{pid}') and k is not None and ch['target']['path'] in ('translation', 'rotation'):
            v = rc.accessor(src.doc, src.bin, an['samplers'][ch['sampler']]['output'])
            act.fixed.setdefault(k, {})[ch['target']['path']] = v[0]
    for s in sorted(sides):
        top = i(f'arm_1_{s}')
        for j in rc.under(src.rig, top) if top is not None else ():
            k = act.rig.idx(name.get(j, ''))
            if j in hp and k is not None and k in local:
                want = np.repeat(hp[j][:1], len(ts), 0)
                out[k] = want if w is None else mix({k: out[k]}, {k: want}, w)[k]
    return out, ''.join(sorted(sides))


def hold_point(act, local, place, f, pid):
    """where the bone hold_<pid> is at frame f, in the model's space with the body placed by `place`: the point a prop held
    there leaves the hand from. None if it has no such bone"""
    k = act.rig.idx(f'hold_{pid}')
    up = act.rig.parent.get(k) if k is not None else None
    if up is None:
        return None
    W = act.worlds(np.zeros(1), {j: v[f:f + 1] for j, v in local.items()}, place[f:f + 1])
    if up not in W:
        return None
    L = np.asarray(rc.local_matrix(act.doc['nodes'][k]), float)
    fx = act.fixed.get(k, {})
    if 'rotation' in fx:
        L[:3, :3] = CC.quat_mats(np.asarray(fx['rotation'], float)[None])[0]
    if 'translation' in fx:
        L[:3, 3] = fx['translation']
    return (W[up][0] @ L)[:3, 3]


def over_the_chest(actor, sit, act, ts, sides):
    """the pose `sit` with the head and the arms of `sides` turned as they are in the pose `act`; the chest stays as it sits"""
    i, eye = actor.rig.idx, np.repeat(np.eye(4)[None], len(ts), 0)
    tops = [j for j in (i('neck') if i('neck') is not None else i('head'), *(i(f'arm_1_{s}') for s in sides)) if j is not None]
    parts = set().union(*(rc.under(actor.rig, j) for j in tops)) if tops else set()
    W, A = actor.worlds(ts, sit, eye), actor.worlds(ts, act, eye)
    return actor.turned(W, {**sit, **{j: act[j] for j in parts if j in act}}, {j: A[j][:, :3, :3] for j in tops})


WAVES = re.compile(r'greet|wav(e|ing)|hello', re.I)


def raise_wave(actor, local, ts, s, w):
    """the pose with the elbow of a waving arm lifted to the height of the shoulder, out to the side, so that the hand is beside
    the head: somebody who sits leans back, and a wave made for standing comes up only to the chest. The forearm and the hand
    keep their turns, so it waves as before; only while the forearm points up"""
    a, e, h = (actor.rig.idx(f'{n}_{s}') for n in ('arm_1', 'arm_2', 'hand'))
    if None in (a, e, h):
        return local
    W = actor.worlds(ts, local, np.repeat(np.eye(4)[None], len(ts), 0))
    A, E, T = (W[j][:, :3, 3] for j in (a, e, h))
    old, fore = HO.unit(E - A), HO.unit(T - E)
    want = HO.unit(np.array([0.5, 0.1, 0.85 if s == 'r' else -0.85]))
    ax = np.cross(old, np.broadcast_to(want, old.shape))
    ang = np.degrees(np.arctan2(np.linalg.norm(ax, axis=1), old @ want))
    ang = np.where(old[:, 1] < want[1], ang, 0) * w * ease(fore[:, 1], 0.0, 0.7)
    turns = {j: W[j][:, :3, :3] for j in (e, h)}
    turns[a] = HO.along(np.where(np.linalg.norm(ax, axis=1, keepdims=True) < 1e-9, [0, 1.0, 0], ax), ang) @ W[a][:, :3, :3]
    return actor.turned(W, local, turns)


# ------------------------------------------------ the hands of somebody who sits
def hand_points(act, s, most=1200):
    v = np.nonzero(act.body.share(act.body.under(act.rig.idx(f'hand_{s}'))) > 0.6)[0]
    return v[::max(1, len(v) // most)]


def on_thigh(act, W, s):
    """where the wrist is and how the hand is turned when the palm lies on the thigh"""
    r, i = act.rig, act.rig.idx
    hip, knee = W[i(f'leg_1_{s}')][:, :3, 3], W[i(f'leg_2_{s}')][:, :3, 3]
    way = HO.unit(knee - hip)
    up = HO.square_to(np.broadcast_to([0, 1.0, 0], way.shape), way)
    v = np.nonzero(act.body.share({i(f'leg_1_{s}')}) > 0.6)[0]
    v = v[::max(1, len(v) // 1200)]
    far = act.body.skin(W, v) - (hip + 0.6 * (knee - hip))[:, None]
    thick = np.percentile(np.einsum('tvi,ti->tv', far, up), 96, axis=1)[:, None]
    h = r.pos(i(f'hand_{s}'))
    tip = next((r.pos(i(f'{n}_{s}')) for n in ('middle_1', 'grip') if i(f'{n}_{s}') is not None), h + (h - r.pos(i(f'arm_2_{s}'))))
    f = HO.unit(tip - h)
    n = HO.square_to(np.cross(f, [1.0, 0, 0]) * (-1 if s == 'r' else 1), f)      # the way the palm looks
    R = np.stack([way, -up, np.cross(way, -up)], -1) @ HO.frame(f, n).T
    P = act.body.P[hand_points(act, s)] - h
    palm = float(np.percentile(P @ n, 97))
    return hip + 0.6 * (knee - hip) + up * (thick + palm) - way * float(np.linalg.norm(tip - h)), R


def lean_to_hands(act, sit, ts, sunk):
    """the sitting pose with the back turned as little as it takes for both hands to reach the bed, or else the thighs: a
    clip's hands stand on the ground, but a body with shorter arms than the clip's does not get down to it. sunk: how deep it
    sits in the bed. Returns (pose, 'bed', 'thigh' or None)"""
    r, i = act.rig, act.rig.idx
    if any(i(f'{n}_{s}') is None for n in ('arm_1', 'arm_2', 'hand', 'leg_1', 'leg_2') for s in 'lr') or i('spine_1') is None:
        return sit, None
    full = act.worlds(ts, sit, np.repeat(np.eye(4)[None], len(ts), 0))
    some = np.unique(np.linspace(0, len(ts) - 1, 12).astype(int))        # it hardly moves: a few frames tell enough
    W = {j: m[some] for j, m in full.items()}
    low = act.body.skin(W, act.few)[..., 1].min(1)
    keep = {i(f'leg_1_{s}'): full[i(f'leg_1_{s}')][:, :3, :3] for s in 'lr'}
    hip, best = W[i('spine_1')][:, :3, 3], None
    long = {s: np.linalg.norm(r.pos(i(f'arm_1_{s}')) - r.pos(i(f'arm_2_{s}'))) + np.linalg.norm(r.pos(i(f'arm_2_{s}')) - r.pos(i(f'hand_{s}'))) for s in 'lr'}
    for where in ('bed', 'thigh'):
        aims = {}
        for s in 'lr':
            hand = W[i(f'hand_{s}')][:, :3, 3]
            under = hand[:, 1] - act.body.skin(W, hand_points(act, s))[..., 1].min(1)
            aims[s] = np.stack([hand[:, 0], low + sunk + under, hand[:, 2]], 1) if where == 'bed' else on_thigh(act, W, s)[0]
        for a in sorted(range(-30, 31, 2), key=abs):             # degrees, forward is less than 0
            T = turn([0, 0, 1], math.radians(a))
            far = max(float(np.percentile(np.linalg.norm(hip + (W[i(f'arm_1_{s}')][:, :3, 3] - hip) @ T.T - aims[s], axis=1), 95)) / long[s] for s in 'lr')
            if far < 0.95:
                best = (where, T)
                break
        if best:
            break
    if not best:
        return sit, None
    where, T = best
    W = full
    turns = {i('spine_1'): T @ W[i('spine_1')][:, :3, :3], **keep}
    head = i('neck') if i('neck') is not None else i('head')
    if head is not None:                                         # it goes on looking where it looked
        turns[head] = W[head][:, :3, :3]
    return act.turned(W, sit, turns), where


def put_hands(act, local, place, ts, share, where, bed):
    """the pose with the palms on the bed (bed(points) tells its height under them) or on the thighs. share: 0 to 1 per frame,
    or {'l': ..., 'r': ...}: one for each side, so that an arm that does something else leaves the bed. Returns (pose, how far
    the hands stay off at most)"""
    i = act.rig.idx
    W, turns, off = act.worlds(ts, local, place), {}, 0.0
    sides = share if isinstance(share, dict) else {'l': share, 'r': share}
    for s in 'lr':
        share = sides[s]
        a, e, h = (i(f'{n}_{s}') for n in ('arm_1', 'arm_2', 'hand'))
        A, E, wrist, Rh = W[a][:, :3, 3], W[e][:, :3, 3], W[h][:, :3, 3], W[h][:, :3, :3]
        if where == 'bed':
            V = act.body.skin(W, hand_points(act, s))
            k = V[..., 1].argmin(1)
            low = V[np.arange(len(ts)), k]
            aim = wrist + (bed(low) - low[:, 1])[:, None] * [0, 1.0, 0]
        else:
            aim, R = on_thigh(act, W, s)
            Rh = HO.mix(Rh, R, share)
        aim = wrist + (aim - wrist) * share[:, None]
        la, lb = np.linalg.norm(E - A, axis=1).mean(), np.linalg.norm(wrist - E, axis=1).mean()
        line = HO.unit(aim - A)
        side = np.array([-0.6, 0, 0.8 if s == 'r' else -0.8])    # elbows go back and out
        pole = HO.square_to(E - A, line) * np.linalg.norm(np.cross(E - A, line), axis=1, keepdims=True) + 0.15 * la * side
        E1, T1, _ = HO.two_bone(A, aim, la, lb, pole)
        for j, old, new in ((a, E - A, E1 - A), (e, wrist - E, T1 - E1)):
            ax, ang = np.cross(old, new), np.degrees(np.arctan2(np.linalg.norm(np.cross(old, new), axis=1), (old * new).sum(1)))
            turns[j] = HO.along(np.where(np.linalg.norm(ax, axis=1, keepdims=True) < 1e-9, [0, 1.0, 0], ax), ang * (share > 0)) @ W[j][:, :3, :3]
        turns[h] = Rh
        done = share > 0.99
        if done.any():
            off = max(off, float(np.linalg.norm(T1 - aim, axis=1)[done].max()))
    return act.turned(W, local, turns), off


# ------------------------------------------------ something soft
def finer(P, attrs, F, inside, edge, count=(1.0, 1.0, 1.0)):
    """triangles split until those inside have no edge longer than `edge`; attrs: arrays with a row per point. count: how
    much a length counts along x, y and z"""
    for _ in range(7):
        long = np.stack([np.linalg.norm((P[F[:, i]] - P[F[:, (i + 1) % 3]]) * count, axis=1) for i in range(3)], 1)
        hit = inside(P[F].reshape(-1, 3)).reshape(-1, 3).any(1) | inside(P[F].mean(1))
        for k in np.nonzero(~hit & (long.max(1) > 3 * edge))[0]:   # a large face with its corners outside: look all over it
            n = int(min(60, np.ceil(long[k].max() / (2 * edge)))) + 1
            u, v = (x.ravel() / n for x in np.meshgrid(np.arange(n + 1), np.arange(n + 1)))
            u, v = u[u + v <= 1 + 1e-9], v[u + v <= 1 + 1e-9]
            hit[k] = inside(np.outer(1 - u - v, P[F[k, 0]]) + np.outer(u, P[F[k, 1]]) + np.outer(v, P[F[k, 2]])).any()
        need = (long > edge) & hit[:, None]
        if not need.any() or len(F) > 200000:
            break
        # an edge is split for both of its triangles, so no gaps open: points in the same place count as one
        _, same = np.unique(np.round(P, 6), axis=0, return_inverse=True)
        same = same.ravel()
        E = np.stack([F, np.roll(F, -1, 1)], 2)
        key = np.sort(same[E], 2); key = key[..., 0].astype(np.int64) * (same.max() + 1) + key[..., 1]
        need = np.isin(key, key[need])
        mine = np.sort(E, 2); mine = mine[..., 0].astype(np.int64) * len(P) + mine[..., 1]
        ids, first, inv = np.unique(mine[need], return_index=True, return_inverse=True)
        ends = E[need][first]
        new = np.full(F.shape, -1); new[need] = len(P) + inv.ravel()
        P = np.concatenate([P, P[ends].mean(1)])
        attrs = [np.concatenate([a, a[ends].mean(1)]) for a in attrs]
        out = [F[~need.any(1)]]
        for n in (1, 2, 3):
            for i in range(3):
                k = np.nonzero(need.sum(1) == n)[0]
                a, b, c = F[k, i], F[k, (i + 1) % 3], F[k, (i + 2) % 3]
                x, y, z = new[k, i], new[k, (i + 1) % 3], new[k, (i + 2) % 3]
                if n == 1:
                    s = x >= 0; out += [np.stack([a, x, c], 1)[s], np.stack([x, b, c], 1)[s]]
                elif n == 2:
                    s = (x >= 0) & (y >= 0); out += [np.stack([a, x, c], 1)[s], np.stack([x, y, c], 1)[s], np.stack([x, b, y], 1)[s]]
                elif i == 0:
                    out += [np.stack([a, x, z], 1), np.stack([x, b, y], 1), np.stack([z, y, c], 1), np.stack([x, y, z], 1)]
        F = np.concatenate(out)
    return P, attrs, F


class Soft:
    """a set piece that gives way: its own mesh, and the flat part of its top that somebody can stand on"""

    def __init__(self, glb, at):
        self.doc, self.bin = rc.read_glb(glb)
        self.rig = rc.Rig(self.doc)
        self.parts, seen = [], set()
        for i, n in enumerate(self.doc['nodes']):
            if n.get('mesh') in seen:                           # two nodes with one mesh move differently: each gets its own
                self.doc['meshes'].append(copy.deepcopy(self.doc['meshes'][n['mesh']]))
                n['mesh'] = len(self.doc['meshes']) - 1
            elif 'mesh' in n:
                seen.add(n['mesh'])
            for pr in self.doc['meshes'][n['mesh']]['primitives'] if 'mesh' in n and 'skin' not in n else []:
                P = rc.accessor(self.doc, self.bin, pr['attributes']['POSITION']).astype(float)
                F = rc.accessor(self.doc, self.bin, pr['indices']).astype(int).reshape(-1, 3) if 'indices' in pr else np.arange(len(P)).reshape(-1, 3)
                W = self.rig.world[i]
                self.parts.append([i, pr, P @ W[:3, :3].T + W[:3, 3], F, W[:3, :3]])
        if not self.parts:
            raise ValueError('no mesh in it')
        A = np.concatenate([p[2] for p in self.parts]) @ M.T
        self.lo, self.hi = A.min(0), A.max(0)
        # how high its top is, over a grid
        self.dx = float((self.hi - self.lo)[:2].max()) / 90
        n = np.ceil((self.hi - self.lo)[:2] / self.dx).astype(int) + 1
        self.top = np.full(n, -np.inf)
        for _, _, P, F, _ in self.parts:
            tri = (P @ M.T)[F]
            need = np.linalg.norm((tri - np.roll(tri, 1, 1))[..., :2], axis=2).max(1) / self.dx
            steps = np.array([2, 4, 8, 16, 32, 64, 130])        # each triangle as closely as its own size asks: no cell is left out
            size = steps[np.minimum(np.searchsorted(steps, need), len(steps) - 1)]
            for k in np.unique(size):
                a, c = (x.ravel() for x in np.meshgrid(np.arange(k + 1), np.arange(k + 1)))
                share = np.stack([a, c, k - a - c], 1)[a + c <= k] / k
                some = max(1, 400000 // len(share))
                for T in (tri[size == k][s:s + some] for s in range(0, (size == k).sum(), some)):
                    q = np.einsum('mc,tcd->mtd', share, T).reshape(-1, 3)
                    i = np.clip(np.round((q[:, :2] - self.lo[:2]) / self.dx).astype(int), 0, n - 1)
                    np.maximum.at(self.top, (i[:, 0], i[:, 1]), q[:, 2])
        c = np.clip(np.round((np.asarray(at) - self.lo[:2]) / self.dx).astype(int), 3, n - 4)
        self.bed = float(np.max(self.top[c[0] - 3:c[0] + 4, c[1] - 3:c[1] + 4]))
        if not np.isfinite(self.bed) or self.bed <= self.lo[2] + 1e-3:
            raise ValueError('there is nothing to stand on where the character is')
        # the part joined to that place at about that height; its edge is held by the walls
        flat = np.abs(self.top - self.bed) < 0.25 * (self.bed - self.lo[2])
        there = np.zeros_like(flat); there[c[0] - 1:c[0] + 2, c[1] - 1:c[1] + 2] = True
        for _ in range(sum(n)):
            p = np.pad(there, 1)
            grown = (there | p[2:, 1:-1] | p[:-2, 1:-1] | p[1:-1, 2:] | p[1:-1, :-2]) & flat
            if (grown == there).all():
                break
            there = grown
        self.there = there.astype(float)

    def free(self, x, y):
        i = [np.clip(np.round((v - self.lo[k]) / self.dx).astype(int), 0, self.there.shape[k] - 1) for k, v in enumerate((x, y))]
        edge = np.pad(self.there, 1)[1:-1, 1:-1]
        out = edge[i[0], i[1]]
        out[[0, -1]] = 0; out[:, [0, -1]] = 0
        far = np.minimum(blur(out, 6) * out * 2 - 0.9, 1)
        return np.clip(far, 0, 1)

    def quilt(self, out):
        """the model with its bed made of tubes side by side, as bouncy castles are: on a plain colour a dent is hard to see.
        A bed with a picture on it is left as it is"""
        d, b = self.doc, self.bin
        wide = float((self.hi - self.lo)[0])
        tube = wide / max(4, round(wide / (0.6 * (self.bed - self.lo[2])))) if self.bed > self.lo[2] else wide
        deep = min(0.16 * tube, 0.055 * (self.bed - self.lo[2]))      # what lies under the bed does not show through

        def on_bed(P):
            q = P @ M.T
            i = [np.clip(np.round((q[:, k] - self.lo[k]) / self.dx).astype(int), 0, self.there.shape[k] - 1) for k in (0, 1)]
            return (np.abs(q[:, 2] - self.bed) < 0.02 * (self.bed - self.lo[2])) & (self.there[i[0], i[1]] > 0)
        done = False
        for i, pr, P, F, R in self.parts:
            at_ = pr['attributes']
            mat = d.get('materials', [{}])[pr['material']] if 'material' in pr else {}
            if 'baseColorTexture' in mat.get('pbrMetallicRoughness', {}) or 'COLOR_0' in at_ or 'NORMAL' not in at_:
                continue
            names = [k for k in at_ if k != 'POSITION']
            attrs = [rc.accessor(d, b, at_[k]).astype(float) for k in names]
            if any(d['accessors'][at_[k]]['componentType'] != 5126 for k in names):
                continue
            P, attrs, F = finer(P, attrs, F, on_bed, tube / 7, (1.0, 1.0, 0.25))       # a tube is straight along z
            x, bed = (P[:, 0] - self.lo[0]) / tube, on_bed(P)
            if not bed.any():
                continue
            u = 2 * (x - np.floor(x)) - 1                       # -1 and 1 at the seams, 0 on top of a tube
            drop, slope = deep * u ** 4, deep * 4 * u ** 3 * 2 / tube
            N = attrs[names.index('NORMAL')]
            Nw = HO.unit(N @ np.linalg.inv(R))
            up = bed & (Nw[:, 1] > 0.7)
            Nw[up, 0] += slope[up]
            N = np.where(up[:, None], HO.unit(HO.unit(Nw) @ R), N)
            P = P - (drop * bed)[:, None] * [0, 1.0, 0]
            world = np.linalg.inv(self.rig.world[i])
            new = {'POSITION': positions(d, b, P @ world[:3, :3].T + world[:3, 3]), 'NORMAL': rc.add_accessor(d, b, N, 'VEC3')}
            new.update({k: rc.add_accessor(d, b, a, d['accessors'][at_[k]]['type']) for k, a in zip(names, attrs) if k != 'NORMAL'})
            new['COLOR_0'] = rc.add_accessor(d, b, np.concatenate([np.repeat((1 - 0.6 * up * u ** 8)[:, None], 3, 1), np.ones((len(P), 1))], 1), 'VEC4')
            pr['attributes'], pr['indices'] = new, index_accessor(d, b, F)
            done = True
        if done:
            rc.write_glb(out, d, b)
        return done

    def write(self, out, sheet, H, ts):
        """the same model with the movement on it; the bottom stays where it is. What stands round the bed leans in when the
        bed goes down, and the sides below it swell: the air goes there"""
        thick, tall = self.bed - self.lo[2], self.hi[2] - self.bed
        mid, half = (self.lo + self.hi)[:2] / 2, (self.hi - self.lo)[:2] / 2
        sunk = np.clip(np.percentile(-H, 97, axis=1) / (0.35 * thick), 0, 1.2)
        lean, v, L = float(sunk[0]), 0.0, []
        for f in range(len(ts)):                                # it follows a little late, and swings
            for _ in range(8):
                s = (ts[1] - ts[0]) / 8
                v += s * ((2 * math.pi * 2.2) ** 2 * (sunk[f] - lean) - 2 * 0.3 * 2 * math.pi * 2.2 * v)
                lean += s * v
            L.append(lean)
        L = np.array(L)
        self.leans = float(0.17 * max(tall, 0) * L.max())
        much = 0.5 * np.abs(H).max()                            # the lean is one more number of each pose
        W, B, off = shapes(np.concatenate([H, much * L[:, None]], 1))
        B, lean_at = B[:, :-1], B[:, -1] / max(much, 1e-9)
        gx, gy = slopes(sheet, B)
        B = B.reshape(len(B), *sheet.n)
        moved = np.abs(H).max(0).reshape(sheet.n) > 0.002 * np.abs(H).max()

        def grid(P):
            q = np.clip((P @ M.T)[:, :2] - sheet.lo, 0, (sheet.n - 1.001) * sheet.dx) / sheet.dx
            i = q.astype(int); return i, q - i

        def at(A, i, f):
            a = A[..., i[:, 0], i[:, 1]] * (1 - f[:, 1]) + A[..., i[:, 0], i[:, 1] + 1] * f[:, 1]
            b = A[..., i[:, 0] + 1, i[:, 1]] * (1 - f[:, 1]) + A[..., i[:, 0] + 1, i[:, 1] + 1] * f[:, 1]
            return a * (1 - f[:, 0]) + b * f[:, 0]

        def inside(P):
            i, _ = grid(P)
            q = P @ M.T
            # what stands round the bed bends at the height of the bed: it needs points there
            side = (np.abs(q[:, :2] - mid) > 0.65 * half).any(1) & (q[:, 2] < self.bed + 0.15 * thick) & (q[:, 2] > self.lo[2] + 0.02 * thick)
            return (moved[i[:, 0], i[:, 1]] & (q[:, 2] > self.lo[2] + 0.3 * thick)) | side
        d, b = self.doc, self.bin
        d['animations'] = []
        nodes = {}
        for i, pr, P, F, R in self.parts:
            at_ = pr['attributes']
            names = [k for k in at_ if k != 'POSITION']
            attrs = [rc.accessor(d, b, at_[k]).astype(float) for k in names]
            types = {k: d['accessors'][at_[k]]['type'] for k in names}
            whole = {k: d['accessors'][at_[k]].get('normalized') for k in names}
            attrs = [a / np.iinfo(CC_INT[d['accessors'][at_[k]]['componentType']]).max if whole[k] and a.max() > 1.5 else a for k, a in zip(names, attrs)]
            P, attrs, F = finer(P, attrs, F, inside, 2.6 * sheet.dx)
            back = np.linalg.inv(R)
            world = np.linalg.inv(self.rig.world[i])
            N = attrs[names.index('NORMAL')] if 'NORMAL' in names else None
            if N is None:
                fn, N = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), np.zeros_like(P)
                for c in range(3):
                    np.add.at(N, F[:, c], fn)
                N = N @ R                                       # as if they had been stored in the node's own space
            N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
            new = {'POSITION': positions(d, b, P @ world[:3, :3].T + world[:3, 3]), 'NORMAL': rc.add_accessor(d, b, N, 'VEC3')}
            new.update({k: rc.add_accessor(d, b, a, types[k]) for k, a in zip(names, attrs) if k != 'NORMAL'})
            if 'TEXCOORD_0' not in new:                         # Godot asks for them on a mesh with shapes
                new['TEXCOORD_0'] = rc.add_accessor(d, b, P[:, [0, 2]], 'VEC2')
            pr['attributes'], pr['indices'] = new, index_accessor(d, b, F)
            i2, f = grid(P)
            share = np.clip((P[:, 1] - self.lo[2]) / (self.bed - self.lo[2]), 0, 1)
            Nw = N @ back                                       # normals go by the inverse transpose
            Nw /= np.maximum(np.linalg.norm(Nw, axis=1, keepdims=True), 1e-9)
            q, Nq, deltas = P @ M.T, Nw @ M.T, []
            out_ = (q[:, :2] - mid) / half
            low = np.clip((q[:, 2] - self.lo[2]) / thick, 0, 1)
            lean = -0.17 * np.maximum(q[:, 2] - self.bed, 0) + 0.16 * thick * 4 * low * (1 - low)         # outwards, by height
            tilt = np.where(q[:, 2] > self.bed, -0.17, 0.16 * 4 * (1 - 2 * low))
            flat = np.concatenate([lean[:, None] * out_, np.zeros((len(P), 1))], 1) @ M
            turned = np.concatenate([(lean[:, None] / half) * Nq[:, :2], (tilt * (out_ * Nq[:, :2]).sum(1))[:, None]], 1) @ M
            for k in range(len(B)):
                h, sx, sy = (at(A[k], i2, f) * share for A in (B, gx, gy))
                shift, bent = np.zeros_like(P), np.zeros_like(P)
                shift[:, 1] = h
                bent[:, 0], bent[:, 2] = -sx * Nw[:, 1], sy * Nw[:, 1]
                deltas.append(((shift + flat * lean_at[k]) @ back.T, HO.unit((Nw + bent - turned * lean_at[k]) @ R) - N))
            nodes.setdefault(i, []).append((pr, deltas))
        for i, parts in nodes.items():
            add_morphs(d, b, i, parts, W, ts, bits=8)
        rc.write_glb(out, d, b)
        return off


def stretched(sheet, low, reach):
    """the heights a cloth takes over what presses it down: it slopes towards it over `reach`"""
    down = np.where(np.isfinite(low), np.minimum(low, 0), 0) * (sheet.free > 0)
    deep = -float(down.min())
    if deep < 1e-4:
        return np.zeros(sheet.n)
    i, j = np.nonzero(down < -0.15 * deep)
    k = max(1, len(i) // 160)
    i, j = i[::k], j[::k]
    n, m = sheet.n
    X, Y = np.meshgrid(np.arange(-n, n + 1), np.arange(-m, m + 1), indexing='ij')
    slope = np.clip(1 - np.hypot(X, Y) * sheet.dx / reach, 0, 1) ** 2      # round one point; each point takes its window of it
    out = np.zeros((n, m))
    for a, c in zip(i, j):
        np.minimum(out, down[a, c] * slope[n - a:2 * n - a, m - c:2 * m - c], out=out)
    return out * sheet.free


CC_INT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32}


# ------------------------------------------------ one scene
def plan(d, sc, models, pieces, out, head, dur, total, fps, ground=lambda x, y: 0.0, say=print, around=(), hands=None):
    """bakes the contacts of a scene. pieces: {id: the place's own object, with its pos, rot and glb}. around: the place's
    other objects (trees, set pieces: env.json "objects"), which a jump on a soft piece walks round and the camera must see
    past. hands: the scene's props plan (tools/handling.py plan): what somebody with a contact does with props before its bounce
    and after it sits goes into its baked clip, and it holds them only while they are in its hands. Returns None, or
    {'who': {character: {glb, pos, deg, height, clip}}, 'pieces': {set piece: glb}, 'more': [objects], 'facts': [...]}"""
    if not sc.get('contacts'):
        return None
    folder = Path(out) / 'contacts'
    folder.mkdir(parents=True, exist_ok=True)
    ts = np.arange(int(round(total * fps)) + 2) / fps
    got = {'who': {}, 'pieces': {}, 'more': [], 'facts': []}
    script, cast = pieces_of(d, sc), {c['id']: c for c in sc.get('cast', [])}
    if hands:                                                   # where the props plan has it stand to reach a prop
        cast.update({c['id']: c for c in hands['cast'] if c.get('id') in cast})
    for on in dict.fromkeys(x['on'] for x in sc['contacts']):
        t = time.time()
        mine = [x for x in sc['contacts'] if x['on'] == on]
        run = on_water if script[on].get('water') else on_soft
        facts = run(d, sc, script[on], pieces[on], mine, cast, models, folder, got, ts, head, dur, total, fps, Path(out), say, ground=ground,
                    around=[o for o in around if o is not pieces[on] and o.get('id', o.get('name')) != on], props=hands)
        got['facts'] += [{**f, 'seconds': round(time.time() - t, 2)} for f in facts]
    return got


def actor_of(models, out, who):
    return Actor(out / models[who]['glb'])


def on_water(d, sc, piece, obj, mine, cast, models, folder, got, ts, head, dur, total, fps, out, say, ground=None, around=(), props=None):
    a, b, level = pond(piece)
    pos, tag = np.array(obj['pos'], float), f'{sc["id"]}__{piece["id"]}'
    sheet = Sheet([-a / 2, -b / 2], [a / 2, b / 2], 110, 0.75 * math.sqrt(G * 0.06 * min(a, b)), 0, 0.9, ellipse(a / 2 * 1.03, b / 2 * 1.03, 0.12))
    rng, splashes, bodies, facts = np.random.default_rng(7), [], [], []
    for x in mine:
        c, act = cast[x['who']], actor_of(models, out, x['who'])
        local, place, (t0, t1), deg, f = leap(act, x, c, ts, head + x.get('during', [0.2, 0.6])[0] * dur, dur, 0.0)
        held = hold_of(d, c, models, x['who'], say, f'scene {sc["id"]}: ')
        if held:
            local, f['holds_with'] = holding(act, out / models[x['who']]['glb'], *held, local, ts)
            f['holds'] = held[0]
        if t1 > total:
            say(f'scene {sc["id"]}: {x["who"]} leap: WARN it is still in the air when the scene ends; start it earlier')
        at = np.array(c.get('at', [0, 0]), float)
        z = float(pos[2]) + level
        glb = folder / f'{sc["id"]}__{x["who"]}.glb'
        V = stage(act.write(glb, ts, local, place), at, deg, z) - [pos[0], pos[1], z]
        bodies.append(V)
        long = float(np.ptp(act.body.P, 0).max())
        w = (np.array(x['to'], float) - at) / max(t1 - t0, 1e-6)
        size = min(0.022 * long, 0.011)
        runs = []
        for k in range(60):                                     # water runs off it in the air
            s = t0 + (t1 - t0) * rng.uniform(0.02, 0.75)
            i = min(int(s * fps), len(ts) - 2)
            p = V[i, rng.integers(V.shape[1])]
            if p[2] > 0.02:
                runs.append((s, p, (V[i + 1].mean(0) - V[i].mean(0)) * fps * 0.75 + rng.normal(0, 0.12, 3), size * rng.uniform(0.12, 0.4)))
        thick, lasts = 0.4 * float(np.sort(np.ptp(act.body.P, 0))[1]), float(np.clip(long / f['speed'], 0.06, 0.2))
        splashes += [Splash(rng, at - pos[:2], t0, f['speed'], w, thick, size, 420, lasts, 0.6, runs),
                     Splash(rng, np.array(x['to'], float) - pos[:2], t1, 1.1 * f['speed'], 0.6 * w, 1.15 * thick, 1.1 * size, 1200, lasts)]
        got['who'][x['who']] = {'glb': f'contacts/{glb.name}', 'pos': [float(at[0]), float(at[1]), z], 'deg': deg,
                                'look': [float((at[0] + x['to'][0]) / 2), float((at[1] + x['to'][1]) / 2), z], 'height': f['up_m'] + long / 2}
        facts.append({'who': x['who'], 'do': 'leap', 'on': piece['id'], **{k: v for k, v in f.items() if k != 'speed'}})
    H, down, flecks = np.zeros((len(ts), sheet.h.size)), np.zeros((0, 3)), []
    for f in range(len(ts)):
        share, speed = np.zeros(sheet.n), np.zeros(sheet.n)
        for V in bodies:                                       # where a body goes through the surface it takes the water along
            i, ok = sheet.cell(V[f, :, :2])
            hi, lo = np.full(sheet.n, -np.inf), np.full(sheet.n, np.inf)
            np.maximum.at(hi, (i[ok, 0], i[ok, 1]), V[f, ok, 2]); np.minimum.at(lo, (i[ok, 0], i[ok, 1]), V[f, ok, 2])
            through = blur(((hi > -0.01) & (lo < 0.02)).astype(float), 2)
            v = (V[min(f + 1, len(ts) - 1), :, 2] - V[max(f - 1, 0), :, 2]).mean() * fps / 2
            share = np.maximum(share, np.clip(1.6 * through, 0, 1)); speed = np.where(through > 0, 0.42 * v, speed)
        if len(down):                                          # rings where the drops fall
            i, ok = sheet.cell(down[:, :2])
            hit = np.zeros(sheet.n); np.add.at(hit, (i[ok, 0], i[ok, 1]), 6 * np.minimum(1, down[ok, 2] / 0.02))
            sheet.v -= blur(hit, 3)
        h = sheet.step(1 / fps, taken=(share, speed) if share.any() else None)
        most = 0.95 * level
        H[f] = np.where(h < 0, most * np.tanh(h / most), 2.2 * most * np.tanh(h / (2.2 * most))).ravel()     # no hole deeper than the pond
        now = [s.step(ts[f], lambda P: on_sheet(sheet, H[f], P)) for s in splashes if not s.over(ts[f])]
        down = np.concatenate([*now, np.zeros((0, 3))])
        for x, y, r in down[rng.random(len(down)) < 0.3]:
            flecks.append(((x, y), ts[f], rng.uniform(0.6, 2.0) * min(size, 0.02), rng.normal(0, 0.03, 2)))
    for s in splashes:                                          # and where the body went through
        for _ in range(260):
            a, r = rng.uniform(0, 2 * math.pi), s.around * 1.7 * math.sqrt(rng.random())
            o = np.array([math.cos(a), math.sin(a)])
            flecks.append((s.at + o * r, s.t0 + rng.uniform(0.06, 0.4), (0.04 + 0.12 * rng.random() ** 3) * s.around, o * rng.uniform(0.02, 0.12)))
    off = write_pond(folder / f'{tag}.glb', piece, 11, sheet, H, ts)
    flecks = [x for x in flecks if sheet.free[tuple(np.clip(sheet.cell(np.array(x[0]))[0], 0, sheet.n - 1))] > 0.3 and x[1] < ts[-1] - 0.1]
    things = [(s.first, s.parts()) for s in splashes if s.frames]
    if flecks:
        things.append(froth(rng, flecks, lambda f, P: on_sheet(sheet, H[f], P), ts))
    write_splash(folder / f'{tag}__splash.glb', things, ts)
    got['pieces'][piece['id']] = f'contacts/{tag}.glb'
    got['more'].append({'name': f'Splash_{piece["id"]}', 'glb': f'contacts/{tag}__splash.glb', 'pos': [pos[0], pos[1], pos[2] + level]})
    for f in facts:
        f.update(drops=sum(len(s.dr) for s in splashes), foam=len(flecks), wave_m=round(float(np.abs(H).max()), 3), off=round(off, 4))
    return facts


def quilt(glb):
    """a soft set piece gets its tubes when the place is built, so that it looks the same in every scene"""
    s = Soft(glb, [0, 0])
    return s.quilt(glb)


# ------------------------------------------------ before and after a bounce
def facing(dx, dy):
    """the script's face_deg of a way across the ground"""
    return math.degrees(math.atan2(dy, dx)) + 90


def near(a, b):
    """the angle b, as close to a as it goes: no turn of more than half a circle"""
    return a + ((b - a + 180) % 360 - 180)


def turn_time(by):
    """how long somebody takes to step round by so many degrees; a small turn needs no steps"""
    return 0.0 if abs(by) < 20 else min(max(0.35 + abs(by) / 260, 0.65), 1.1)


def to_model(r, deg):
    """shifts in the script's space ((frames, 2): x, y) as shifts in the model's own space of a character that looks to deg"""
    a = math.radians(deg - 90)
    R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    return np.concatenate([r, np.zeros((len(r), 1))], 1) @ R @ M


def top_at(soft, q, inner=False):
    """how high the piece stands over its bed at points q (..., 2) of its own space; -inf where it is not. inner: a cell
    from its edges, so that a point that only grazes a wall does not count"""
    top = soft.top
    if inner:
        p = np.pad(top, 1, constant_values=-np.inf)
        top = np.min([p[1 + a:p.shape[0] - 1 + a, 1 + b:p.shape[1] - 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)], 0)
    n = np.array(top.shape)
    c = np.round((q - soft.lo[:2]) / soft.dx).astype(int)
    ok = ((c >= 0) & (c < n)).all(-1)
    out = np.full(q.shape[:-1], -np.inf)
    out[ok] = top[c[ok][:, 0], c[ok][:, 1]] - soft.bed
    return out


def with_room(soft, room):
    """the piece with everything on it `room` wider on all sides"""
    k, wide = int(math.ceil(room / soft.dx)), copy.copy(soft)
    wide.top, wide.lo = np.pad(soft.top, k, constant_values=-np.inf), np.array(soft.lo, float) - [k * soft.dx, k * soft.dx, 0]
    for axis in (0, 1):
        n = wide.top.shape[axis]
        wide.top = np.max([np.take(wide.top, np.clip(np.arange(n) + d, 0, n - 1), axis) for d in range(-k, k + 1)], 0)
    return wide


def way_on(soft, home, away, spot, start, reach, shape, room, apex, seen=None, free=None):
    """how somebody who stands at `start` gets onto the piece at `spot` (both in the script): it walks to a place beside the
    piece, `reach` away from it, and jumps from there. Of the places round the piece it takes one where the jump is lowest,
    and of those the nearest. shape: points of its body in the script's axes, looking to +X, round the point that goes along
    the path (z: over its lowest point); room: how far it stays from walls. apex(place, parts of the way, how high its lowest point must be there) tells how high a
    jump has to go. seen(place in the script, how high the jump goes): whether the camera sees it there and in the air; of
    the places it sees, the lowest jump wins, and only when it sees none, any place. Returns (the place, in the script; parts of
    the way of the jump, 0 to 1; how high its lowest point must be there so that no part of it touches the piece; how high the
    jump goes; whether the camera sees it, None without `seen`), or None when `start` is on the piece. free(place in the
    script): False where it cannot stand or cannot walk there from `start` (a tree, another set piece, somebody standing)"""
    S, P0, lo, hi = home(start), home(spot), soft.lo[:2], soft.hi[:2]
    if (S > lo - 0.02).all() and (S < hi + 0.02).all():
        return None
    o = home(np.zeros(2))
    axes = np.stack([home(np.array([1.0, 0])) - o, home(np.array([0, 1.0])) - o])
    turned = lambda v: v @ axes                            # a way in the script's axes, in the piece's
    wide = with_room(soft, room)
    us = np.linspace(0, 1, 41)
    feet = shape[shape[:, 2] < 0.15 * np.ptp(shape[:, 2])][:, :2]
    a, b = lo - reach, hi + reach
    side = [np.stack([np.arange(a[0], b[0], 0.1), np.full(len(np.arange(a[0], b[0], 0.1)), y)], 1) for y in (a[1], b[1])] \
        + [np.stack([np.full(len(np.arange(a[1], b[1], 0.1)), x), np.arange(a[1], b[1], 0.1)], 1) for x in (a[0], b[0])]
    best = []
    for E in np.concatenate(side):
        go = away(E) - away(P0)
        k = math.atan2(-go[1], -go[0])                         # it looks the way it jumps
        R = np.array([[math.cos(k), -math.sin(k)], [math.sin(k), math.cos(k)]])
        body = turned(shape[:, :2] @ R.T)
        if np.isfinite(top_at(soft, E + turned(feet @ R.T))).any():     # it stands clear of the piece
            continue
        walk = S + (E - S) * np.linspace(0, 1, 30)[:, None]    # and walks round it, not over it
        if ((walk > lo - 0.1) & (walk < hi + 0.1)).all(1).any():
            continue
        if free is not None and not free(away(E)):             # nor through a tree, another piece or somebody
            continue
        need = np.max(top_at(wide, (E + (P0 - E) * us[:, None])[:, None] + body[None]) - shape[None, :, 2], axis=1)
        best.append((apex(away(E), us, need), float(np.linalg.norm(E - S)), E, need))
    if not best:
        return None
    shown = None
    if seen is not None:
        shown = [x for x in best if seen(away(x[2]), x[0])]
        best, shown = shown or best, bool(shown)
    low = min(x[0] for x in best)
    A, _, E, need = min((x for x in best if x[0] <= low + 0.15), key=lambda x: x[1])
    return away(E), us, need, A, shown


GLB_SIZE = {}


def glb_size(path):
    """(width across, height) of a GLB from its accessors' bounds (glTF Y up), read once"""
    if path not in GLB_SIZE:
        try:
            doc, _ = rc.read_glb(path)
            lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
            for m in doc.get('meshes', []):
                for pr in m['primitives']:
                    a = doc['accessors'][pr['attributes']['POSITION']]
                    if 'min' in a:
                        lo, hi = np.minimum(lo, a['min']), np.maximum(hi, a['max'])
            GLB_SIZE[path] = (float(max(hi[0] - lo[0], hi[2] - lo[2])), float(hi[1] - lo[1])) if np.isfinite(lo).all() else (1.0, 1.0)
        except (OSError, ValueError, KeyError):
            GLB_SIZE[path] = (1.0, 1.0)
    return GLB_SIZE[path]


def blockers(around, out, people, near_xy, far=25.0):
    """what stands in the way, as upright cylinders [(x, y, radius on the ground, radius higher up, foot z, top z)], in the
    script's space: trees (a trunk at the ground, the crown above a third of the height), other set pieces, and the people
    standing in the scene (`people`: [(x, y, z, height)])"""
    got = []
    for o in around:
        pos = np.array(o.get('pos', [0, 0, 0]), float)
        if o.get('kind') not in ('tree', 'set_piece') or np.linalg.norm(pos[:2] - near_xy) > far:
            continue
        k = float(np.mean(o.get('scale', [1, 1, 1])))
        wide, tall = glb_size(Path(out) / o['glb']) if o.get('glb') else (2 * float(o.get('radius', 0.5)), 2.0)
        wide, tall = wide * k, tall * k
        if o['kind'] == 'tree':
            crown = float(o.get('radius', 0.5 * wide))
            got.append((pos[0], pos[1], max(0.15, 0.06 * crown), 0.8 * crown, pos[2], pos[2] + tall, 0.35))
        else:
            got.append((pos[0], pos[1], 0.5 * wide, 0.5 * wide, pos[2], pos[2] + tall, 1.0))
    for x, y, z, h in people:
        got.append((x, y, 0.18 * h, 0.18 * h, z, z + h, 1.0))
    return got


def walk_clear(block, a, b, room):
    """whether somebody `room` wide walks from a to b (the script's ground) past every blocker's foot"""
    for x, y, r, _, _, _, _ in block:
        c = np.array([x, y]); d = b - a
        u = float(np.clip(np.dot(c - a, d) / max(np.dot(d, d), 1e-9), 0, 1))
        if np.linalg.norm(a + u * d - c) < r + room:
            return False
    return True


def sight_clear(block, cam, p, near=0.3):
    """whether the line from the camera to p (the script's space) passes every blocker, but for its last `near` metres"""
    cam, p = np.asarray(cam, float), np.asarray(p, float)
    d = p - cam
    for x, y, r0, r1, z0, z1, up in block:
        for u in np.linspace(0, 1 - near / max(np.linalg.norm(d), near + 1e-6), 60):
            q = cam + u * d
            if not z0 <= q[2] <= z1:
                continue
            r = r0 if q[2] < z0 + up * (z1 - z0) else r1
            if math.hypot(q[0] - x, q[1] - y) < r:
                return False
    return True


def shot_camera(sc, cast, models, ground, total, head, dur):
    """the camera of a scene given only as a shot type, from where the cast stands at the start (the final camera also
    follows the walks, so this is near it, not the same): one place, or None"""
    import script3d as S3
    class G:
        at = staticmethod(lambda x, y: ground(x, y))
    subjects = []
    for c in cast.values():
        if c.get('id') in models:
            at = list(c.get('at', [0, 0]))[:2]
            subjects.append({'id': c['id'], 'height': float(models[c['id']].get('height_m', 1.7)), 'keys': [[0.0, [*at, ground(*at)]]]})
    try:
        keys = S3.camera_keys(sc, subjects, G, total, head, dur)
    except (KeyError, ValueError, ZeroDivisionError, IndexError):
        return None
    return np.array(keys[0]['position'], float) if keys and 'position' in keys[0] else None


def camera_at(sc, t):
    """where the scene's camera is `t` seconds into the scene, when the script keys it; None for a shot that is worked out later"""
    cam = sc.get('camera') or {}
    keys = sorted((float(k['t']), np.array(k['position'], float)) for k in cam.get('keys') or [] if 'position' in k)
    if cam.get('shot') != 'keys' or not keys:
        return None
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, p), (b, q) in zip(keys, keys[1:]):
        if t <= b:
            return p + (q - p) * (t - a) / max(b - a, 1e-6)
    return keys[-1][1]


def in_sight(soft, home, bed_z, cam, p, near=0.3):
    """whether the line from the camera to `p` (both in the script) misses the piece, but for the last `near` metres"""
    d = np.asarray(p, float) - cam
    n = max(2, int(np.linalg.norm(d) / (0.5 * soft.dx)))
    q = cam + d * np.linspace(0, 1 - near / max(np.linalg.norm(d), near + 1e-6), n)[:, None]
    over = q[:, 2] - bed_z                                     # over the bed; the piece reaches from its foot to its top
    top = top_at(soft, np.array([home(x) for x in q[:, :2]]))
    return not ((over < top) & (over > soft.lo[2] - soft.bed)).any()


def apex_over(ground, up, us, need, clear):
    """how high over the bed the first jump has to go for its lowest point to be `clear` over `need` all the way"""
    walls = need > max(0.02, need[-1] + 0.02)                 # over the bed itself it lands; what it lands in, no jump helps
    A = max(up, float(np.max(need[walls], initial=0.0)) + clear, 0.1)
    for _ in range(40):
        v, T = first_flight(ground, A)
        t = us * T
        if (ground + v * t - 0.5 * G * t * t >= need + clear)[walls].all():
            break
        A += 0.05
    return A


def on_soft(d, sc, piece, obj, mine, cast, models, folder, got, ts, head, dur, total, fps, out, say, ground=lambda x, y: 0.0, around=(), props=None):
    import clip_source as CS                                  # an action's clip, and what marks a clip's source
    pos, a = np.array(obj['pos'], float), math.radians(obj.get('rot', [0, 0, 0])[2])
    back = np.array([[math.cos(a), math.sin(a), 0], [-math.sin(a), math.cos(a), 0], [0, 0, 1]])     # the script's space to the piece's
    tag, facts, bodies, sits = f'{sc["id"]}__{piece["id"]}', [], [], []
    home = lambda p: (back @ (np.array([*p, 0.0]) - [pos[0], pos[1], 0]))[:2]
    away = lambda q: (back.T @ np.array([*q, 0.0]))[:2] + pos[:2]
    spot_of = lambda x: np.array(x.get('at', cast[x['who']].get('at', [0, 0])), float)
    soft = Soft(out / obj['glb'], home(spot_of(mine[0])))
    thick = soft.bed - soft.lo[2]
    for x in mine:
        c, act = cast[x['who']], actor_of(models, out, x['who'])
        info = models[x['who']].get('clips') or {}
        tall = act.rig.height
        dent = min(float(x.get('dent_m', 0.13 * tall)), 0.7 * thick)
        times, up = int(x.get('times', 2)), float(x.get('up_m', 0.25 * tall))
        rest = 0.4 * dent
        spot, start, deg = spot_of(x), np.array(c.get('at', [0, 0]), float), float(c.get('face_deg', 0))
        t0, top_z = head + x.get('during', [0.2, 0.6])[0] * dur, float(pos[2]) + soft.bed
        mh = (props or {}).get('people', {}).get(x['who']) or {}      # what it does with props (tools/handling.py)
        moves = [m_ for m_ in mh.get('moves', []) if m_[2].get('hold_clip')]
        before = max((b_ for a_, b_, _ in moves if a_ < t0), default=None)    # done standing where it is, before it walks
        p = None                                                # its poses for jumping
        try:
            import motion_script as MS
            tmp = folder / f'{sc["id"]}__{x["who"]}__poses.glb'
            want = {k: n for k, n in POSES.items() if k != 'sit' or x.get('then') == 'sit'}
            rep = MS.play_on(out / models[x['who']]['glb'], tmp, list(want.values()), [POSES['stand']])
            act = Actor(tmp); tmp.unlink()
            p = {k: pose(act, rep[n]['clip'], ts if k in ('stand', 'sit') else 0 * ts + 0.3) for k, n in want.items()}
        except (ValueError, KeyError, StopIteration) as err:
            tmp.unlink(missing_ok=True)
            act = actor_of(models, out, x['who'])
            say(f'scene {sc["id"]}: {x["who"]} bounce: WARN it has no poses for jumping ({err}); it moves as one piece')
        # it walks to the piece and jumps onto it from the ground, when the contact's `at` is somewhere else
        way, walk, start_z = None, None, None
        if 'at' in x and np.linalg.norm(start - spot) > 0.05:
            P = [act.body.skin(act.rest(), act.few)[0]]
            if p:                                               # as it stands and as it flies: at rest its arms are spread
                two = {k: pose(act, rep[want[k]]['clip'], np.full(2, 0.3)) for k in ('stand', 'air')}
                P = [act.write(None, np.arange(2.0), q, np.repeat(np.eye(4)[None], 2, 0))[0] for q in (two['stand'], mix(two['stand'], two['air'], np.full(2, 0.8)))]
                there = P[0].mean(0)[[0, 2]]                    # below, the middle of all its points goes along the path, not its feet
                for q in P:
                    q[:, [0, 2]] += there - q.mean(0)[[0, 2]]
                    q[:, 1] -= q[:, 1].min()
            P = np.concatenate(P) @ M.T                         # the script's axes; it looks to +X
            P = P[np.argsort(P[:, 2])] - [0, 0, P[:, 2].min()]
            P = P[np.unique(np.round(P[:, :2] / (0.02 * tall)), axis=0, return_index=True)[1]]      # what hangs lowest, all over it
            half = float(np.abs(P[:, :2]).max())
            cam, seen = camera_at(sc, t0 - head), None
            if cam is None and (sc.get('camera') or {}).get('shot'):     # a shot type: where it will stand, near enough
                cam = shot_camera(sc, cast, models, ground, total, head, dur)
            people = [(*np.array(o.get('at', [0, 0]), float)[:2], ground(*o.get('at', [0, 0])[:2]), float(models[o['id']].get('height_m', 1.7)))
                      for o in cast.values() if o.get('id') != x['who'] and o.get('id') in models and 'at' in o
                      and o.get('id') in {k.get('id') for k in d.get('characters', [])}]      # a prop that stands in the cast is no person
            block = blockers(around, out, people, spot)
            if cam is not None:                                 # the camera has to see the take-off and the flight
                def seen(E, A):
                    g0 = ground(*E) - top_z
                    v, T = first_flight(g0, A)
                    at = [(E, g0 + k * tall) for k in (0.5, 0.9)] + [(E + (spot - E) * u, g0 + v * u * T - 0.5 * G * (u * T) ** 2 + 0.5 * tall)
                                                                     for u in (0.2, 0.4, 0.6, 0.8)]
                    return all(in_sight(soft, home, top_z, cam, [*q, top_z + z]) and sight_clear(block, cam, [*q, top_z + z]) for q, z in at)
            way = way_on(soft, home, away, spot, start, half + 0.3, P, 0.03 * tall,      # with a run-up
                         lambda E, us, need: apex_over(ground(*E) - top_z, up, us, need, 0.06 * tall), seen,
                         lambda E: walk_clear(block, start, np.asarray(E, float), half))
            if way is None:
                say(f'scene {sc["id"]}: {x["who"]} bounce: WARN it stands on {piece["id"]} in the cast, or cannot walk round it, so it starts at the contact\'s `at`')
            elif way[4] is False:
                say(f'scene {sc["id"]}: {x["who"]} bounce: WARN the camera sees no place round {piece["id"]} to jump from, so it jumps from the best '
                    f'one, out of sight; another `at`, another place in the cast or another camera')
                start = spot
        if not way and before is not None and t0 < before + 0.2:
            t0 = before + 0.2
            say(f'scene {sc["id"]}: {x["who"]} bounce: what it does with props first ends at {before - head:.1f} s, so it jumps at {t0 - head:.1f} s')
        turns = []                                              # (from, to, degrees) of each time it steps round on the spot
        if way:
            edge = way[0]
            start_z = (ground(*edge) - top_z, way[3])
            far = float(np.linalg.norm(edge - start))
            h_go = near(deg, facing(*(edge - start))) if far > 0.2 else deg
            h_jump = near(h_go, facing(*(spot - edge)))
            h_end = near(h_jump, deg)
            pause = turn_time(h_jump - h_go)                    # it has walked there, steps round to the piece, and then jumps
            if far <= 0.2:
                t0 = max(t0, pause, (before + 0.1 + pause) if before is not None else 0)
            if far > 0.2:
                speeds = info.get('walk_speeds_mps') or {}
                if speeds:
                    runs = 1.6 * math.sqrt(float(info.get('height_m') or 1.7))      # a body of this height cannot walk faster than this
                    walks = [w for w in speeds if speeds[w] <= runs] or [min(speeds, key=speeds.get)]
                    name = min(walks, key=lambda w: abs(math.log(max(speeds[w], 1e-3) / 1.2)))      # an easy walk
                    walk = {'clip': (info.get('names') or {}).get(name, name), 'speed': float(speeds[name])}
                else:
                    walk = {'clip': None, 'speed': 1.0}
                    say(f'scene {sc["id"]}: {x["who"]} bounce: WARN it has no walk clip, so it glides to {piece["id"]}')
                need = far / walk['speed']                     # the clip's own speed: the feet do not slide
                if t0 - need - pause < 0.1:
                    say(f'scene {sc["id"]}: {x["who"]} bounce: WARN the walk to {piece["id"]} takes {need + pause:.1f} s, so it jumps at '
                        f'{need + pause + 0.1 - head:.1f} s and not at the start of `during`; a later `during` or a nearer `at` in the cast')
                    t0 = need + pause + 0.1
                if before is not None and t0 - need - pause < before + 0.1:
                    t0 = before + 0.1 + need + pause
                    say(f'scene {sc["id"]}: {x["who"]} bounce: what it does with props first ends at {before - head:.1f} s, so it walks then and jumps at {t0 - head:.1f} s')
                walk.update(t=(t0 - pause - need, t0 - pause), m=far)
                first_turn = max(0.0, walk['t'][0] + 0.1 - turn_time(h_go - deg))
                turns.append((first_turn, max(first_turn + 0.4, walk['t'][0] + 0.1), h_go - deg))
            turns.append((t0 - max(pause, 0.3), t0, h_jump - h_go))
        z, crouch, air, lands, settle, flight, first = bounce_path(ts, t0, times, up, dent, rest, start_z)
        if way:                                                 # it turns back in the air, if there is a flight left for it
            if times > 1:
                last_turn = (lands[1] - flight, lands[1])
            elif x.get('then') == 'sit':
                last_turn = (0.5 * (first[0] + first[1]), first[1])
            else:
                last_turn = (settle + 0.3, settle + 0.3 + max(turn_time(h_end - h_jump), 0.5))
                turns.append((*last_turn, h_end - h_jump))
        if settle > head + dur:
            say(f'scene {sc["id"]}: {x["who"]} bounce: WARN it lands {settle - head - dur:.1f} s after the scene; fewer `times`, less `up_m` or more `hold_s`')
        local, hands = None, None
        if p:
            local = mix(mix(p['stand'], p['crouch'], 0.75 * crouch), p['air'], 0.8 * air)
            if 'sit' in p:                                      # it draws its legs in during the last flight
                p['sit'], hands = lean_to_hands(act, p['sit'], ts, rest)
                local = mix(local, p['sit'], ease(ts, settle - 0.75 * flight, settle - 0.02))
        if local is None:
            local = next((q for q in (pose(act, n, ts) for n in ('idle', *act.anims)) if q), {})
        # the walk, and what it does before and after: an action moves the whole body while it stands, and only the arms,
        # the chest and the head while it walks or sits. While it sits, an arm that the action moves leaves the bed
        played, done, free = [], [], {'l': np.zeros(len(ts)), 'r': np.zeros(len(ts))}
        for a_, b_, by in turns:
            tp = None
            if abs(by) >= 20 and act.anims.get('turn') is not None:     # one round of its steps in the time there is: both feet step
                tp = pose(act, 'turn', a_ + (ts - a_) * clip_length(act, 'turn') / (b_ - a_), a_, True)
            if tp is not None:
                local = mix(local, tp, window(ts, a_, b_))
        if walk and walk['clip']:
            wp = pose(act, walk['clip'], ts, walk['t'][0], True)
            if wp is None:
                say(f'scene {sc["id"]}: {x["who"]} bounce: WARN it has no clip {walk["clip"]}, so it glides to {piece["id"]}')
            else:
                local = mix(local, wp, window(ts, *walk['t']))
                played.append(walk['clip'])
        busy = (t0 - (pause if way else 0) - 0.15, settle + (0.6 if x.get('then') == 'sit' else 0.3))     # the bounce: nothing else then
        chest, whole = upper(act), [j for j in local if j != 'move']
        seat = None                                             # the pose before it does something while it sits
        for y in sorted(c.get('actions') or [], key=lambda y: y.get('during', [0.2, 0.8])[0]):
            if y.get('prop'):
                continue
            clip = (info.get('actions') or {}).get(CS.key_of(y))
            if not clip or clip['clip'] not in act.anims:
                say(f'scene {sc["id"]}: {x["who"]} action "{y["do"]}": WARN it has no clip; run the models step again')
                continue
            ta, tb = (head + f * dur for f in y.get('during', [0.2, 0.8]))
            if tb >= head + dur - 1e-6:
                tb = total
            if ta < busy[0] < tb:
                say(f'scene {sc["id"]}: {x["who"]} action "{y["do"]}": WARN it runs into the bounce, so it stops at {busy[0] - head:.1f} s')
                tb = busy[0]
            elif busy[0] <= ta < busy[1]:
                say(f'scene {sc["id"]}: {x["who"]} action "{y["do"]}": WARN it is still bouncing then, so it starts at {busy[1] - head:.1f} s')
                ta = busy[1]
            if tb - ta < 0.3:
                say(f'scene {sc["id"]}: {x["who"]} action "{y["do"]}": WARN no time is left for it; left out')
                continue
            if tb - ta < 0.9 * clip.get('needs_s', 0):
                say(f'scene {sc["id"]}: {x["who"]} action "{y["do"]}": WARN it takes {clip["needs_s"]:.1f} s and has {tb - ta:.1f} s here, so it is cut off')
            ap = pose(act, clip['clip'], ts, ta, bool(clip.get('loops')))
            w = window(ts, ta, tb + 1 if tb >= total else tb)      # to the end of the scene, it does not fade before it
            walking = walk is not None and walk.get('t') and min(tb, walk['t'][1]) - max(ta, walk['t'][0]) > 0.25
            sitting = x.get('then') == 'sit' and ta >= settle
            used = arms_used(act, ap, w, pose(act, 'idle', ts) if 'idle' in act.anims else None) if sitting else ()
            for s in used:
                free[s] = np.maximum(free[s], w)
            if sitting and seat is None:
                seat = local
            if sitting and len(used) < 2:                       # the chest stays, or the hand that rests would leave the bed
                local = over_the_chest(act, local, mix_some(local, ap, w, chest), ts, used)
            else:
                local = mix_some(local, ap, w, chest if walking or sitting else whole)
            if WAVES.search(str(y['do'])):
                for s in used:
                    local = raise_wave(act, local, ts, s, w)
            played.append(clip['clip'])
            done.append({'do': y['do'], 'from_s': round(ta, 2), 'to_s': round(tb, 2), 'moves': 'arms, chest and head' if walking or sitting else 'whole body'})
        # what it does with props: the move's clip at its time (the whole body while it stands before the walk, the arms, the chest
        # and the head once it sits); never while it walks, jumps or bounces, where its hands are busy
        handled = []
        for a_, b_, k in moves:
            name, lab = k['hold_clip'], f'scene {sc["id"]}: {x["who"]} {k.get("do")} {k.get("prop")}'
            on_way = walk is not None and walk.get('t') and a_ < walk['t'][1] and b_ > walk['t'][0]
            if name not in act.anims:
                say(f'{lab}: WARN it has no clip for this; run the models step again'); continue
            if on_way or (a_ < busy[1] and b_ > busy[0]):
                say(f'{lab}: WARN it falls at {a_ - head:.1f} to {b_ - head:.1f} s, while it {"walks to" if on_way else "jumps or bounces on"} '
                    f'{piece["id"]}; left out: do it before the contact, or a throw after it sits')
                continue
            ap = pose(act, name, ts, a_, False)
            w = window(ts, a_, b_, 0.2)
            sitting = x.get('then') == 'sit' and a_ >= settle
            used = arms_used(act, ap, w, pose(act, 'idle', ts) if 'idle' in act.anims else None) if sitting else ()
            for s in used:
                free[s] = np.maximum(free[s], w)
            if sitting and seat is None:
                seat = local
            if sitting and len(used) < 2:
                local = over_the_chest(act, local, mix_some(local, ap, w, chest), ts, used)
            else:
                local = mix_some(local, ap, w, chest if sitting else whole)
            played.append(name)
            handled.append(k)
            done.append({'do': k.get('do'), 'prop': k.get('prop'), 'from_s': round(a_, 2), 'to_s': round(b_, 2), 'moves': 'arms, chest and head' if sitting else 'whole body'})
        # its arms keep what it holds while it is in its hands, also in the air; they leave the bed
        spans, glb_h = mh.get('spans') or [], out / models[x['who']]['glb']
        held, with_ = None, ''
        if spans:
            for a_, b_, pid in spans:
                clip = (((models[x['who']].get('held') or {}).get(pid) or {}).get('clips') or {}).get('idle')
                if not clip:
                    say(f'scene {sc["id"]}: {x["who"]} holds {pid}: WARN it has no clips to hold {pid} with (see the models step); left out'); continue
                w = window(ts, a_, ts[-1] + 1 if b_ is None else b_, 0.2)
                local, sides = holding(act, glb_h, pid, clip, local, ts, w)
                seat = seat and holding(act, glb_h, pid, clip, seat, ts, w)[0]
                for s_ in sides:
                    free[s_] = np.maximum(free[s_], w)
                held, with_ = held or pid, ''.join(sorted(set(with_) | set(sides)))
        elif not props or x['who'] not in (props.get('people') or {}):
            held = hold_of(d, c, models, x['who'], say, f'scene {sc["id"]}: ')
            if held:
                local, with_ = holding(act, glb_h, *held, local, ts)
                seat = seat and holding(act, glb_h, *held, seat, ts)[0]
                for s_ in with_:
                    free[s_] = np.ones(len(ts))
                held = held[0]
        still = np.repeat(np.eye(4)[None], len(ts), 0)
        V = act.write(None, ts, dict(seat or local), still)      # who sits does not slide when an arm goes up
        spine = V.mean(1)[:, [0, 2]]
        spine = np.stack([np.convolve(np.pad(s, 6, mode='edge'), np.ones(13) / 13, 'valid') for s in spine.T], 1)
        still[:, 1, 3] = z - V[:, :, 1].min(1)                   # its lowest point is where the path says
        still[:, [0, 2], 3] = -(spine - spine[:1])               # and it comes down where it jumped off
        place, keys = np.repeat(spot[None], len(ts), 0), [[0.0, [float(spot[0]), float(spot[1]), top_z]]]
        if way:                                                 # where it is and which way it looks, frame by frame
            edge, (f0, f1) = way[0], first
            place[:] = edge
            if walk:
                u = np.clip((ts - walk['t'][0]) / (walk['t'][1] - walk['t'][0]), 0, 1)
                place = start + (edge - start) * u[:, None]
            place = place + (spot - place) * np.clip((ts - f0) / (f1 - f0), 0, 1)[:, None]
            look = deg + sum(by * ease(ts, a_, b_) for a_, b_, by in turns[:2 if walk else 1]) + (h_end - h_jump) * ease(ts, *last_turn)
            low = ts < f0                                       # the ground on the way may slope
            still[low, 1, 3] += np.array([ground(*q) for q in place[low]]) - top_z - start_z[0]
            T = np.repeat(np.eye(4)[None], len(ts), 0)
            T[:, :3, :3] = turn([0, 1, 0], np.radians(look - deg))
            T[:, :3, 3] = to_model(place - spot, deg)
            still = T @ still
            step = max(1, int(round(fps / 4)))
            keys = [[round(float(ts[k]), 3), [float(place[k, 0]), float(place[k, 1]), round(top_z + float(z[k]), 3)]] for k in range(0, len(ts), step)]
        releases = []                                           # where each throw leaves the hand, in the scene's space
        for k in handled:
            if k.get('do') == 'throw':
                f_ = min(len(ts) - 1, int(round((float(k['switch_s']) + next(a_ for a_, b_, kk in moves if kk is k)) * fps)))
                q = hold_point(act, local, still, f_, k['prop'])
                if q is not None:
                    releases.append({'prop': k['prop'], 't': round(float(ts[f_]), 4), 'at': [round(float(v), 4) for v in stage(q, spot, deg, top_z)]})
        glb = folder / f'{sc["id"]}__{x["who"]}.glb'
        V = stage(act.write(None, ts, local, still), spot, deg, 0.0)
        bodies.append((V - [pos[0], pos[1], 0]) @ back.T)
        sits.append((act, glb, local, still, spot, deg, hands, ease(ts, settle + 0.1, settle + 0.6), free))
        got['who'][x['who']] = {'glb': f'contacts/{glb.name}', 'pos': [float(spot[0]), float(spot[1]), top_z], 'deg': deg,
                                'look': [float(spot[0]), float(spot[1]), top_z], 'keys': keys, 'height': tall + 0.5 * up,
                                'sources': sorted(k for k, m in CS.MARK.items() if any(n.startswith(m) for n in played)), 'releases': releases}
        f = {'who': x['who'], 'do': 'bounce', 'on': piece['id'], 'lands_s': [round(float(t), 3) for t in lands], 'dent_m': round(dent, 3), 'bed_m': round(soft.bed, 3)}
        if way:
            f['turns_s'] = [[round(a_ - head, 2), round(b_ - head, 2), round(by)] for a_, b_, by in turns if abs(by) >= 20]
            f['turns_back_s'] = [round(t - head, 2) for t in last_turn]
            f.update(walk_m=round(walk['m'], 2) if walk else 0.0, walk_s=[round(t - head, 2) for t in walk['t']] if walk else None,
                     jump_from_m=round(-start_z[0], 3), jump_over_m=round(start_z[1], 3), jump_at=[round(float(q), 2) for q in way[0]])
            if way[4] is not None:
                f['jump_seen'] = way[4]
        if done:
            f['actions'] = done
        if held:
            f.update(holds=held, holds_with=with_)
        facts.append(f)
    for B, f in zip(bodies, facts):                             # a part of the body in what stands round the bed
        top = top_at(soft, B[..., :2], inner=True)              # over the bed, as the body's heights are
        into = np.where(top > 0.02, top - B[..., 2], 0).max(1)
        f['into_walls_m'] = round(float(into.max()), 3)
        if into.max() > 0.05:
            k = int(into.argmax())
            say(f'scene {sc["id"]}: {f["who"]} bounce: WARN a part of it goes {into.max():.2f} m into the walls of {piece["id"]} at '
                f'{ts[k] - head:.1f} s ({int((into > 0.05).sum())} frames); it is too big for its place there: move `at` from the walls, or make it smaller')
    n = 84
    size = float((soft.hi - soft.lo)[:2].max())
    turns = 2.6                                                 # it swings back so many times a second
    sheet = Sheet(soft.lo[:2], soft.hi[:2], n, 2 * math.pi * turns * 0.14 * min(size, 2.2 * act.rig.height), turns, 5.0, soft.free)
    H, cut = np.zeros((len(ts), sheet.h.size)), 0.0
    for f in range(len(ts)):
        low = np.min([sheet.lowest(V[f]) for V in bodies], 0)
        wide = stretched(sheet, low, 0.22 * size)
        for _ in range(1 if f else 30):                         # it has been standing there for a while
            h = sheet.step(1 / fps, below=low)
        lost = -h[h < 0].sum() / max((sheet.free > 0).sum(), 1)
        H[f] = np.maximum(np.minimum(h + 0.5 * lost * sheet.free, np.minimum(low, np.where(wide < 0, wide, np.inf))), -0.92 * thick).ravel()       # the air goes somewhere: the rest swells
        seen = np.isfinite(low) & (sheet.free > 0.9)
        cut = max(cut, float((H[f].reshape(sheet.n) - low)[seen].max(initial=0)))
    # the bed has its shape now: the hands are put on it
    for (act, glb, local, still, spot, deg, hands, share, free), f in zip(sits, facts):
        if hands:
            def bed(P, spot=spot, deg=deg):
                q = (stage(P[:, None], spot, deg, 0.0)[:, 0] - [pos[0], pos[1], 0]) @ back.T
                n, ok = sheet.cell(q[:, :2])
                n = np.clip(n, 0, sheet.n - 1)
                return np.where(ok, H.reshape(len(ts), *sheet.n)[np.arange(len(ts)), n[:, 0], n[:, 1]], 0)
            local, far = put_hands(act, local, still, ts, {s: share * (1 - free[s]) for s in 'lr'}, hands, bed)
            f.update(hands=hands, hands_off_m=round(far, 3))
            if any(free[s].max() > 0.5 for s in 'lr'):
                f['hands_up'] = ''.join(s for s in 'lr' if free[s].max() > 0.5)
        act.write(glb, ts, local, still)
    off = soft.write(folder / f'{tag}.glb', sheet, H, ts)
    got['pieces'][piece['id']] = f'contacts/{tag}.glb'
    for f in facts:
        f.update(sinks_m=round(float(-H.min()), 3), leans_m=round(soft.leans, 3), cuts_in_m=round(cut, 3), off=round(off, 4))
    return facts
