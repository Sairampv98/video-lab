"""Contacts written in a video script: what touches what and when. The movement, the splash and the dent are timed to it.

    "contacts": [{"do": "leap",   "who": "fish",  "on": "pond",   "during": [0.3, 0.6], "to": [1, 0]}]
    "contacts": [{"do": "bounce", "who": "giant", "on": "castle", "during": [0.1, 0.8], "times": 3, "up_m": 0.5, "then": "sit"}]

    leap     out of the water where it stands in the cast (`at`), through the air, and in again at `to`. It breaks the surface
             at the start of `during`. up_m: how high its middle gets; without it the end of `during` decides
    bounce   jumps on something soft, `times` times and `up_m` high, then stands or sits (`then`). It starts at the start of
             `during` and takes the time the jumps need. dent_m: how deep it sinks when it lands

`on` names a set piece of the place: one with "water": {"size_m": [5, 3]} (made here), or any shape with "soft": true.

This is no full simulation. The body follows a written path: free fall in the air, a spring on the ground. Only the surface is
calculated, as one sheet of heights (Sheet) that the body's own vertices push; water and a bouncy castle differ in four
numbers. The drops are thrown and fall, no more. The result is baked into plain glTF, one file per surface and scene in
OUT/contacts: a surface is a mesh with a few morph targets (the main shapes of its movement), the drops are a skinned mesh.
Any program that plays glTF plays them. Only numpy; a scene takes a few seconds on the CPU.
"""
import copy
import math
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
            if c.get('actions') or c.get('move_to') or c.get('holds'):
                e.append(f'{w}: the contact is all it does in this scene; leave out its actions, move_to and holds')
            need = 'water' if x['do'] == 'leap' else 'soft'
            if not on or not on.get(need):
                e.append(f'{w}: `on` must be a set piece of its place with "{need}"')
            du = x.get('during', [0.2, 0.6])
            if not (isinstance(du, list) and len(du) == 2 and all(isinstance(v, (int, float)) for v in du) and 0 <= du[0] < du[1] <= 1):
                e.append(f'{w}: `during` must be [start, end], two parts of the scene from 0 to 1')
            to = x.get('to')
            if x['do'] == 'leap' and not (isinstance(to, list) and len(to) == 2 and all(isinstance(v, (int, float)) for v in to)):
                e.append(f'{w}: `to` must be the place [x, y] where it goes in again')
            elif x['do'] == 'leap' and on and on.get('water') and not e:
                size, at = on['water']['size_m'], on.get('at', [0, 0])
                for name, p in (('at', c.get('at', [0, 0])), ('to', to)):
                    if sum(((p[i] - at[i]) / (0.5 * size[i])) ** 2 for i in (0, 1)) > 0.8:
                        e.append(f'{w}: `{name}` is not in the water, or too close to its edge')
            if x.get('then', 'stand') not in ('stand', 'sit'):
                e.append(f'{w}: `then` must be stand or sit')
            if not (isinstance(x.get('times', 2), int) and 1 <= x.get('times', 2) <= 10):
                e.append(f'{w}: `times` must be a whole number from 1 to 10')
            for k in ('up_m', 'dent_m'):
                if k in x and not (isinstance(x[k], (int, float)) and x[k] > 0):
                    e.append(f'{w}: `{k}` must be more than 0')
    return e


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


def add_morphs(d, b, node, parts, W, ts):
    """the movement on a mesh: parts [(primitive, [(shape's shift, shape's turn of the normals), ...])], W the weights"""
    for pr, deltas in parts:
        pr['targets'] = [{'POSITION': positions(d, b, p), 'NORMAL': rc.add_accessor(d, b, n, 'VEC3')} for p, n in deltas]
    d['meshes'][d['nodes'][node]['mesh']]['weights'] = [0.0] * W.shape[1]
    an = next((a for a in d.setdefault('animations', []) if a['name'] == CLIP), None)
    if an is None:
        an = {'name': CLIP, 'samplers': [], 'channels': []}
        d['animations'].append(an)
    an['samplers'].append({'input': rc.add_accessor(d, b, ts, 'SCALAR'), 'output': rc.add_accessor(d, b, W.reshape(-1), 'SCALAR'), 'interpolation': 'LINEAR'})
    an['channels'].append({'sampler': len(an['samplers']) - 1, 'target': {'node': node, 'path': 'weights'}})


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
        gx, gy = (g.reshape(len(B), -1)[:, used] for g in slopes(sheet, B))
        zero = np.zeros(len(used))
        add_morphs(d, bb, 0, [(water, [(np.stack([zero, B[j, used], zero], 1), HO.unit(np.stack([-gx[j], zero + 1, gy[j]], 1)) - [0, 1.0, 0]) for j in range(len(B))])], W, ts)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    rc.write_glb(out, d, bb)
    return off


def ball():
    """a small ball of 42 points"""
    g = (1 + 5 ** 0.5) / 2
    P = [(-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1)]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
         (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    P, mid, G2 = [np.array(p, float) for p in P], {}, []

    def half(i, j):
        k = (min(i, j), max(i, j))
        if k not in mid:
            mid[k] = len(P); P.append((P[i] + P[j]) / 2)
        return mid[k]
    for i, j, k in F:
        x, y, z = half(i, j), half(j, k), half(k, i)
        G2 += [(i, x, z), (j, y, x), (k, z, y), (x, y, z)]
    P = np.array(P)
    return P / np.linalg.norm(P, axis=1, keepdims=True), np.array(G2)


def throw_drops(rng, n, at, t, speed, way, size, spread):
    """[(time, place, speed, radius)]: a crown of drops thrown up and outwards round a place"""
    out = []
    for _ in range(n):
        a = rng.uniform(0, 2 * math.pi)
        o = np.array([math.cos(a), math.sin(a)])
        up = speed * rng.uniform(0.25, 0.8) * (0.6 + 0.4 * rng.random())
        v = np.array([*(o * speed * rng.uniform(0.08, 0.3) + 0.22 * way), up])
        out.append((t + rng.uniform(0, 0.07), np.array([*(at + o * spread * rng.uniform(0.5, 1.1)), 0.0]), v, size * rng.uniform(0.35, 1.0) ** 2.6))
    return out


def fly(drops, ts):
    """places (frames, drops, 3) and sizes (frames, drops); and where and when each comes down on the water"""
    P, S, down = np.zeros((len(ts), len(drops), 3)), np.zeros((len(ts), len(drops))), []
    for i, (t0, p, v, r) in enumerate(drops):
        t = ts - t0
        T = (v[2] + math.sqrt(v[2] ** 2 + 2 * G * max(p[2], 0))) / G
        u = np.clip(t, 0, T)[:, None]
        P[:, i] = p + v * u - 0.5 * G * u ** 2 * [0, 0, 1]
        S[:, i] = r * ((t >= 0) & (t < T))
        down.append((t0 + T, p + v * T, r))
    return P, S, down


def write_drops(out, P, S, ts):
    """the drops as one skinned mesh: a ball for each, on its own bone"""
    d, b = {'asset': {'version': '2.0', 'generator': 'video-lab contacts.py'}, 'scene': 0,
            'materials': [{'name': 'drops', 'pbrMetallicRoughness': {'baseColorFactor': [0.2, 0.42, 0.5, 1], 'metallicFactor': 0.0, 'roughnessFactor': 0.08}}]}, bytearray()
    V, F = ball()
    n, k = P.shape[1], len(V)
    d['nodes'] = [{'name': 'drops', 'mesh': 0, 'skin': 0}, {'name': 'drop_root', 'children': list(range(2, 2 + n))}] + [{'name': f'drop_{i}'} for i in range(n)]
    d['scenes'] = [{'nodes': [0, 1]}]
    J = np.zeros((n * k, 4), np.uint16); J[:, 0] = np.repeat(np.arange(n), k)
    b.extend(J.tobytes())
    d['bufferViews'] = [{'buffer': 0, 'byteOffset': 0, 'byteLength': J.nbytes}]
    d['accessors'] = [{'bufferView': 0, 'componentType': 5123, 'count': len(J), 'type': 'VEC4'}]
    pr = {'attributes': {'POSITION': positions(d, b, np.tile(V, (n, 1))), 'NORMAL': rc.add_accessor(d, b, np.tile(V, (n, 1)), 'VEC3'), 'JOINTS_0': 0,
                         'WEIGHTS_0': rc.add_accessor(d, b, np.tile([1.0, 0, 0, 0], (n * k, 1)), 'VEC4')},
          'indices': index_accessor(d, b, (F[None] + k * np.arange(n)[:, None, None]).reshape(-1, 3)), 'material': 0}
    d['meshes'] = [{'name': 'drops', 'primitives': [pr]}]
    d['skins'] = [{'skeleton': 1, 'joints': list(range(2, 2 + n)), 'inverseBindMatrices': rc.add_accessor(d, b, np.tile(np.eye(4).ravel(), (n, 1)), 'MAT4')}]
    an, tin = {'name': CLIP, 'samplers': [], 'channels': []}, rc.add_accessor(d, b, ts, 'SCALAR')
    for i in range(n):
        size = np.maximum(S[:, i], 1e-5)
        for path, v in (('translation', P[:, i] @ M), ('scale', np.repeat(size[:, None], 3, 1))):
            an['samplers'].append({'input': tin, 'output': rc.add_accessor(d, b, v, 'VEC3'), 'interpolation': 'STEP' if path == 'scale' else 'LINEAR'})
            an['channels'].append({'sampler': len(an['samplers']) - 1, 'target': {'node': 2 + i, 'path': path}})
    d['animations'] = [an]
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


def bounce_path(ts, t0, times, up, dent, rest):
    """height of the lowest point over the surface: (z, {name: share per frame} of the poses, when it lands, when it sits)"""
    v = math.sqrt(2 * G * up)
    z, crouch, air, settle = np.full(len(ts), -rest), np.zeros(len(ts)), np.zeros(len(ts)), 1e9
    down, rise, flight, press = 0.32, 0.5 * math.pi * dent / v, 2 * v / G, math.pi * dent / v
    t, lands = t0, []

    def put(a, b, fz, fc, fa=0.0):
        k = (ts >= a) & (ts < b)
        u = (ts[k] - a) / max(b - a, 1e-6)
        z[k], crouch[k], air[k] = fz(u), fc(u) if callable(fc) else fc, fa(u) if callable(fa) else fa
    put(t, t + down, lambda u: -rest - (dent - rest) * ease(u, 0, 1), lambda u: ease(u, 0, 1)); t += down
    put(t, t + rise, lambda u: -dent * np.cos(0.5 * math.pi * u), lambda u: 1 - ease(u, 0, 1)); t += rise
    for i in range(times):
        put(t, t + flight, lambda u: v * u * flight - 0.5 * G * (u * flight) ** 2, lambda u: 0.35 * ease(u, 0.7, 1), lambda u: np.sin(math.pi * u) ** 0.7)
        t += flight
        lands.append(t)
        if i < times - 1:
            put(t, t + press, lambda u: -dent * np.sin(math.pi * u), lambda u: 0.35 * (1 - u) + 0.65 * np.sin(math.pi * u)); t += press
    settle = t
    w, k = v / dent, 3.2                                       # the last time it swings out like a weight on a spring
    q = ts >= t
    s = ts[q] - t
    z[q] = -rest + np.exp(-k * s) * (rest * np.cos(w * s) + (k * rest - v) / w * np.sin(w * s))
    crouch[q] = 0.35 * np.exp(-6 * s) + 0.75 * np.clip(-(z[q] + rest) / dent, 0, 1)
    return z, crouch, air, lands, settle, flight


def pose(actor, name, ts):
    """{joint: turns, 'move': the top joint's own shift} of a clip over the scene, again and again"""
    an = actor.anims.get(name)
    if an is None:
        return None
    L = max(float(rc.accessor(actor.doc, actor.bin, s['input'])[-1, 0]) for s in an['samplers'])
    W = actor.body.worlds(an, L - np.abs((ts % (2 * L)) - L) if L > 0.05 else 0 * ts)       # there and back: no jump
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
    """the pose with the palms on the bed (bed(points) tells its height under them) or on the thighs. share: 0 to 1 per frame.
    Returns (pose, how far the hands stay off at most)"""
    i = act.rig.idx
    W, turns, off = act.worlds(ts, local, place), {}, 0.0
    for s in 'lr':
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
            add_morphs(d, b, i, parts, W, ts)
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
def plan(d, sc, models, pieces, out, head, dur, total, fps, ground=lambda x, y: 0.0, say=print):
    """bakes the contacts of a scene. pieces: {id: the place's own object, with its pos, rot and glb}. Returns None, or
    {'who': {character: {glb, pos, deg, height, clip}}, 'pieces': {set piece: glb}, 'more': [objects], 'facts': [...]}"""
    if not sc.get('contacts'):
        return None
    folder = Path(out) / 'contacts'
    folder.mkdir(parents=True, exist_ok=True)
    ts = np.arange(int(round(total * fps)) + 2) / fps
    got = {'who': {}, 'pieces': {}, 'more': [], 'facts': []}
    script, cast = pieces_of(d, sc), {c['id']: c for c in sc.get('cast', [])}
    for on in dict.fromkeys(x['on'] for x in sc['contacts']):
        t = time.time()
        mine = [x for x in sc['contacts'] if x['on'] == on]
        run = on_water if script[on].get('water') else on_soft
        facts = run(d, sc, script[on], pieces[on], mine, cast, models, folder, got, ts, head, dur, total, fps, Path(out), say)
        got['facts'] += [{**f, 'seconds': round(time.time() - t, 2)} for f in facts]
    return got


def actor_of(models, out, who):
    return Actor(out / models[who]['glb'])


def on_water(d, sc, piece, obj, mine, cast, models, folder, got, ts, head, dur, total, fps, out, say):
    a, b, level = pond(piece)
    pos, tag = np.array(obj['pos'], float), f'{sc["id"]}__{piece["id"]}'
    sheet = Sheet([-a / 2, -b / 2], [a / 2, b / 2], 110, 0.75 * math.sqrt(G * 0.06 * min(a, b)), 0, 0.9, ellipse(a / 2 * 1.03, b / 2 * 1.03, 0.12))
    rng, drops, bodies, facts = np.random.default_rng(7), [], [], []
    for x in mine:
        c, act = cast[x['who']], actor_of(models, out, x['who'])
        local, place, (t0, t1), deg, f = leap(act, x, c, ts, head + x.get('during', [0.2, 0.6])[0] * dur, dur, 0.0)
        if t1 > total:
            say(f'scene {sc["id"]}: {x["who"]} leap: WARN it is still in the air when the scene ends; start it earlier')
        at = np.array(c.get('at', [0, 0]), float)
        z = float(pos[2]) + level
        glb = folder / f'{sc["id"]}__{x["who"]}.glb'
        V = stage(act.write(glb, ts, local, place), at, deg, z) - [pos[0], pos[1], z]
        bodies.append(V)
        long = float(np.ptp(act.body.P, 0).max())
        w = (np.array(x['to'], float) - at) / max(t1 - t0, 1e-6)
        size = min(0.034 * long, 0.02)
        drops += throw_drops(rng, 130, at - pos[:2], t0, f['speed'], w, size, 0.16 * long)
        drops += throw_drops(rng, 280, np.array(x['to'], float) - pos[:2], t1, 1.15 * f['speed'], 0.6 * w, 1.15 * size, 0.2 * long)
        for k in range(36):                                     # water runs off it in the air
            s = t0 + (t1 - t0) * rng.uniform(0.02, 0.75)
            i = min(int(s * fps), len(ts) - 2)
            p = V[i, rng.integers(V.shape[1])]
            if p[2] > 0.02:
                drops.append((s, p, (V[i + 1].mean(0) - V[i].mean(0)) * fps * 0.75 + rng.normal(0, 0.12, 3), size * rng.uniform(0.2, 0.55)))
        got['who'][x['who']] = {'glb': f'contacts/{glb.name}', 'pos': [float(at[0]), float(at[1]), z], 'deg': deg,
                                'look': [float((at[0] + x['to'][0]) / 2), float((at[1] + x['to'][1]) / 2), z], 'height': f['up_m'] + long / 2}
        facts.append({'who': x['who'], 'do': 'leap', 'on': piece['id'], **{k: v for k, v in f.items() if k != 'speed'}})
    P, S, down = fly(drops, ts)
    H, X = np.zeros((len(ts), sheet.h.size)), np.stack(np.meshgrid(sheet.x, sheet.y, indexing='ij'), -1)
    for f in range(len(ts)):
        share, speed = np.zeros(sheet.n), np.zeros(sheet.n)
        for V in bodies:                                       # where a body goes through the surface it takes the water along
            i, ok = sheet.cell(V[f, :, :2])
            hi, lo = np.full(sheet.n, -np.inf), np.full(sheet.n, np.inf)
            np.maximum.at(hi, (i[ok, 0], i[ok, 1]), V[f, ok, 2]); np.minimum.at(lo, (i[ok, 0], i[ok, 1]), V[f, ok, 2])
            through = blur(((hi > -0.01) & (lo < 0.02)).astype(float), 2)
            v = (V[min(f + 1, len(ts) - 1), :, 2] - V[max(f - 1, 0), :, 2]).mean() * fps / 2
            share = np.maximum(share, np.clip(1.6 * through, 0, 1)); speed = np.where(through > 0, 0.42 * v, speed)
        for t, p, r in down:                                   # rings where the drops fall
            if f and ts[f - 1] <= t < ts[f]:
                sheet.v -= 0.5 * np.exp(-((X - p[:2]) ** 2).sum(-1) / (2 * (1.6 * sheet.dx) ** 2)) * min(1.0, r / 0.02)
        h = sheet.step(1 / fps, taken=(share, speed) if share.any() else None)
        most = 0.95 * level
        H[f] = np.where(h < 0, most * np.tanh(h / most), 2.2 * most * np.tanh(h / (2.2 * most))).ravel()     # no hole deeper than the pond
    off = write_pond(folder / f'{tag}.glb', piece, 11, sheet, H, ts)
    write_drops(folder / f'{tag}__drops.glb', P, S, ts)
    got['pieces'][piece['id']] = f'contacts/{tag}.glb'
    got['more'].append({'name': f'Drops_{piece["id"]}', 'glb': f'contacts/{tag}__drops.glb', 'pos': [pos[0], pos[1], pos[2] + level]})
    for f in facts:
        f.update(drops=len(drops), wave_m=round(float(np.abs(H).max()), 3), off=round(off, 4))
    return facts


def quilt(glb):
    """a soft set piece gets its tubes when the place is built, so that it looks the same in every scene"""
    s = Soft(glb, [0, 0])
    return s.quilt(glb)


def on_soft(d, sc, piece, obj, mine, cast, models, folder, got, ts, head, dur, total, fps, out, say):
    pos, a = np.array(obj['pos'], float), math.radians(obj.get('rot', [0, 0, 0])[2])
    back = np.array([[math.cos(a), math.sin(a), 0], [-math.sin(a), math.cos(a), 0], [0, 0, 1]])     # the script's space to the piece's
    tag, facts, bodies, sits = f'{sc["id"]}__{piece["id"]}', [], [], []
    home = lambda p: (back @ (np.array([*p, 0.0]) - [pos[0], pos[1], 0]))[:2]
    soft = Soft(out / obj['glb'], home(cast[mine[0]['who']].get('at', [0, 0])))
    thick = soft.bed - soft.lo[2]
    for x in mine:
        c, act = cast[x['who']], actor_of(models, out, x['who'])
        tall = act.rig.height
        dent = min(float(x.get('dent_m', 0.13 * tall)), 0.7 * thick)
        times, up = int(x.get('times', 2)), float(x.get('up_m', 0.25 * tall))
        rest = 0.4 * dent
        z, crouch, air, lands, settle, flight = bounce_path(ts, head + x.get('during', [0.2, 0.6])[0] * dur, times, up, dent, rest)
        if settle > head + dur:
            say(f'scene {sc["id"]}: {x["who"]} bounce: WARN it lands {settle - head - dur:.1f} s after the scene; fewer `times`, less `up_m` or more `hold_s`')
        local, hands = None, None
        try:
            import motion_script as MS
            tmp = folder / f'{sc["id"]}__{x["who"]}__poses.glb'
            want = {k: n for k, n in POSES.items() if k != 'sit' or x.get('then') == 'sit'}
            rep = MS.play_on(out / models[x['who']]['glb'], tmp, list(want.values()), [POSES['stand']])
            act = Actor(tmp); tmp.unlink()
            p = {k: pose(act, rep[n]['clip'], ts if k in ('stand', 'sit') else 0 * ts + 0.3) for k, n in want.items()}
            local = mix(mix(p['stand'], p['crouch'], 0.75 * crouch), p['air'], 0.8 * air)
            if 'sit' in p:                                      # it draws its legs in during the last flight
                p['sit'], hands = lean_to_hands(act, p['sit'], ts, rest)
                local = mix(local, p['sit'], ease(ts, settle - 0.75 * flight, settle - 0.02))
        except (ValueError, KeyError, StopIteration) as err:
            tmp.unlink(missing_ok=True)
            act = actor_of(models, out, x['who'])
            say(f'scene {sc["id"]}: {x["who"]} bounce: WARN it has no poses for jumping ({err}); it moves as one piece')
        if local is None:
            local = next((q for q in (pose(act, n, ts) for n in ('idle', *act.anims)) if q), {})
        still = np.repeat(np.eye(4)[None], len(ts), 0)
        V = act.write(None, ts, dict(local), still)
        spine = V.mean(1)[:, [0, 2]]
        spine = np.stack([np.convolve(np.pad(s, 6, mode='edge'), np.ones(13) / 13, 'valid') for s in spine.T], 1)
        still[:, 1, 3] = z - V[:, :, 1].min(1)                   # its lowest point is where the path says
        still[:, [0, 2], 3] = -(spine - spine[:1])               # and it comes down where it jumped off
        deg, at = float(c.get('face_deg', 0)), np.array(c.get('at', [0, 0]), float)
        glb = folder / f'{sc["id"]}__{x["who"]}.glb'
        V = stage(act.write(None, ts, local, still), at, deg, 0.0)
        bodies.append((V - [pos[0], pos[1], 0]) @ back.T)
        sits.append((act, glb, local, still, at, deg, hands, ease(ts, settle + 0.1, settle + 0.6)))
        got['who'][x['who']] = {'glb': f'contacts/{glb.name}', 'pos': [float(at[0]), float(at[1]), float(pos[2]) + soft.bed], 'deg': deg,
                                'look': [float(at[0]), float(at[1]), float(pos[2]) + soft.bed], 'height': tall + 0.5 * up}
        facts.append({'who': x['who'], 'do': 'bounce', 'on': piece['id'], 'lands_s': [round(float(t), 3) for t in lands], 'dent_m': round(dent, 3), 'bed_m': round(soft.bed, 3)})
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
    for (act, glb, local, still, at, deg, hands, share), f in zip(sits, facts):
        if hands:
            def bed(P):
                q = (stage(P[:, None], at, deg, 0.0)[:, 0] - [pos[0], pos[1], 0]) @ back.T
                n, ok = sheet.cell(q[:, :2])
                n = np.clip(n, 0, sheet.n - 1)
                return np.where(ok, H.reshape(len(ts), *sheet.n)[np.arange(len(ts)), n[:, 0], n[:, 1]], 0)
            local, far = put_hands(act, local, still, ts, share, hands, bed)
            f.update(hands=hands, hands_off_m=round(far, 3))
        act.write(glb, ts, local, still)
    off = soft.write(folder / f'{tag}.glb', sheet, H, ts)
    got['pieces'][piece['id']] = f'contacts/{tag}.glb'
    for f in facts:
        f.update(sinks_m=round(float(-H.min()), 3), leans_m=round(soft.leans, 3), cuts_in_m=round(cut, 3), off=round(off, 4))
    return facts
