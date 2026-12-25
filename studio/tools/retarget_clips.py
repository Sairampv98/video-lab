"""Put another skeleton's animation clips on a sheet3d character: run, jump, sit, sleep, flap, glide, attack and so on.

    python -I tools/retarget_clips.py MODEL_ANIM.glb --from CLIPS_DIR --body fox --out MODEL_ANIM.glb [--clips run,jump,sit]
    python -I tools/retarget_clips.py --from CLIPS_DIR --body fox --list

CLIPS_DIR holds one GLB a clip and a rest-pose.glb, as Mesh2Motion publishes them (CC0): +Z forward, +Y up, the left side
at +X. A clip is named after its file, with "_" for "-". Bodies: human, fox, horse, bird, dragon, kaiju (BODIES below maps
their bones to parts of a body; the character's own parts come from sheet3d's joint names).

How a clip is carried over, frame by frame:
  * a body, neck, head or tail joint turns in the world as far as its counterpart has turned from its own rest pose, so
    two characters with a different build keep their own shape; LIMITS says how far it may turn against its neighbour;
  * an arm or a wing bone points where its counterpart points, so a different rest pose (arms out, arms down) is no matter;
  * the hips and the feet travel as their counterparts do, scaled by the leg length, and thigh and shin are solved to
    join them. A foot that stands still in the clip so stands still here, whatever the length of the legs;
  * the skin is then measured: a standing foot is set exactly on the floor, and nothing sinks through it.
Speeds (m/s, for clips that walk or run on the spot) and lengths go in the GLB's extras (`clips`).
"""
import argparse, json, math, re, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rig_clips as rc      # noqa: E402

FPS = 30
TO_SOURCE = np.array([[0.0, 0, -1], [0, 1, 0], [1, 0, 0]])      # ours (+X forward, left -Z) to the clips' axes (+Z forward, left +X)


# how far a joint may turn against the one before it (degrees): a character has one or two joints where the clips' own
# skeletons have five, and the skin wrings when one joint takes the bend of them all
AFLOAT = re.compile(r'swim|fly|glide|flap|fall|climb|ladder|ledge|levitate|rope_(hang|swing)|wall_run|mount_idle')                  # clips in which no foot stands on the floor
LIMITS = {'spine': 42, 'neck': 45, 'head': 50, 'tail': 55, 'clavicle': 30}


def _legs(**kinds):
    return kinds


# parts of the body -> bones. {s} is the side. A leg is hip, knee, [ankle ...], foot, then the joints that touch the floor.
BODIES = {
    'human': {'hips': 'pelvis', 'chest': 'spine_03', 'neck': ['neck_01'], 'head': 'head', 'sides': 'lr',
              'legs': _legs(leg=['thigh_{s}', 'calf_{s}', 'foot_{s}', 'ball_{s}']), 'floor': {'leg': ['ball_{s}', 'ball_leaf_{s}']},
              'knees': True, 'collar': 'clavicle_{s}', 'arm': ['upperarm_{s}', 'lowerarm_{s}', 'hand_{s}', 'middle_01_{s}'], 'finger': '{f}_0{k}_{s}'},
    'fox': {'hips': 'hips', 'chest': 'spine_3', 'neck': ['spine_4', 'spine_5'], 'head': 'head', 'sides': 'lr',
            'tail': ['tail_1', 'tail_2', 'tail_3', 'tail_4'],
            'legs': _legs(hleg=['back_leg_upper_{s}', 'back_leg_lower_{s}', 'back_leg_ankle_{s}', 'back_leg_foot_{s}'],
                          fleg=['front_leg_upper_{s}', 'front_leg_lower_{s}', 'front_leg_ankle_{s}', 'front_leg_foot_{s}']),
            'floor': {'hleg': ['back_leg_toe_{s}', 'back_leg_tip_{s}'], 'fleg': ['front_leg_foot_{s}', 'front_leg_tip_{s}']}},
    'horse': {'hips': 'hips', 'chest': 'spine_4', 'neck': ['spine_5', 'spine_6'], 'head': 'head', 'sides': 'lr',
              'tail': ['tail_1', 'tail_2', 'tail_3', 'tail_4'],
              'legs': _legs(hleg=['back_leg_upper_{s}', 'back_leg_lower_{s}', 'back_leg_ankle_{s}', 'back_leg_foot_{s}'],
                            fleg=['front_leg_upper_{s}', 'front_leg_lower_{s}', 'front_leg_ankle_{s}', 'front_leg_foot_{s}']),
              'floor': {'hleg': ['back_leg_toe_{s}', 'back_leg_leaf_{s}'], 'fleg': ['front_leg_foot_{s}', 'front_leg_leaf_{s}']}},
    'bird': {'hips': 'hips', 'chest': 'spine_1', 'neck': ['spine_2', 'spine_3'], 'head': 'head', 'sides': 'LR',
             'tail': ['tail_1', 'tail_2', 'tail_3'], 'wing': ['wing_1_{s}', 'wing_2_{s}', 'wing_3_{s}', 'wing_4_{s}', 'wing_5_{s}', 'wing_tip_{s}'],
             'legs': _legs(leg=['UpperLeg_{s}', 'LowerLeg_{s}', 'AnkleLeg_{s}', 'Foot_{s}']), 'floor': {'leg': ['Toes_{s}', 'Toes_tip_{s}']}},
    'dragon': {'hips': 'hips', 'chest': 'spine_1', 'neck': ['spine_2', 'spine_3', 'spine_4'], 'head': 'head', 'sides': 'lr',
               'tail': ['tail_1', 'tail_2', 'tail_3', 'tail_4', 'tail_5', 'tail_6'],
               # shoulder_{s} is left out: it lies inside the spine and ours starts at the body's side. wing_3 lies close to
               # wing_4, and ours has four joints: the long outer bones that fold the wing must keep theirs
               'wing': ['wing_1_{s}', 'wing_2_{s}', 'wing_4_{s}', 'wing_5_{s}', 'wing_tip_{s}'],
               'legs': _legs(hleg=['back_leg_hip_{s}', 'back_leg_{s}', 'back_ankle_{s}', 'back_foot_{s}'],
                             fleg=['front_leg_collar_{s}', 'front_leg_{s}', 'front_ankle_{s}', 'front_foot_{s}']),
               'floor': {'hleg': ['back_toes_{s}', 'back_toes_tip_{s}'], 'fleg': ['front_toes_{s}', 'front_toes_tip_{s}']}},
    'kaiju': {'hips': 'hips', 'chest': 'spine_3', 'neck': ['spine_4', 'spine_5'], 'head': 'head', 'sides': 'lr',
              'tail': ['tail_1', 'tail_2', 'tail_3', 'tail_4', 'tail_5'],
              'legs': _legs(leg=['back_leg_upper_{s}', 'back_leg_lower_{s}', 'back_leg_ankle_{s}', 'back_leg_foot_{s}']),
              'floor': {'leg': ['back_leg_toe_1_{s}', 'back_leg_toe_2_{s}', 'back_leg_tip_{s}']},
              'collar': 'front_leg_shoulder_{s}', 'arm': ['front_leg_upper_{s}', 'front_leg_lower_{s}', 'hand_{s}', 'index_1_{s}']},
}


# ---------------------------------------------------------------- GLBs packed with EXT_meshopt_compression
def unpack_bytes(data, count, stride):
    """meshoptimizer's vertex codec, version 0: `count` rows of `stride` bytes, stored as packed byte differences"""
    if data[0] != 0xa0:
        raise ValueError(f'meshopt data of a kind this tool cannot read (header {data[0]:#x})')
    d = np.frombuffer(bytes(data), np.uint8)
    out, last = np.zeros((count, stride), np.uint8), d[len(d) - stride:].copy()
    most, at, row = min((8192 // stride) & ~15, 256), 1, 0
    while row < count:
        n = min(most, count - row)
        groups = (n + 15) // 16
        for k in range(stride):
            head, at = d[at:at + (groups + 3) // 4], at + (groups + 3) // 4
            v = np.zeros(groups * 16, np.uint8)
            for g in range(groups):
                bits = (0, 2, 4, 8)[(head[g // 4] >> (g % 4 * 2)) & 3]
                if bits == 8:
                    v[g * 16:g * 16 + 16] = d[at:at + 16]; at += 16
                elif bits:
                    packed = d[at:at + 2 * bits]; at += 2 * bits
                    x = (packed[:, None] >> np.arange(8 - bits, -1, -bits)[None]).reshape(-1) & ((1 << bits) - 1)
                    full = np.nonzero(x == (1 << bits) - 1)[0]           # too big for the bits: the whole byte follows
                    x[full] = d[at:at + len(full)]; at += len(full)
                    v[g * 16:g * 16 + 16] = x
            diff = (v[:n] >> 1) ^ (0 - (v[:n] & 1)).astype(np.uint8)
            out[row:row + n, k] = np.cumsum(np.concatenate([last[k:k + 1], diff]), dtype=np.uint8)[1:]
        last = out[row + n - 1].copy()
        row += n
    return out


def unfilter(rows, kind):
    if kind in (None, 'NONE'):
        return rows
    if kind == 'EXPONENTIAL':
        v = rows.reshape(-1).view('<i4')
        return np.ldexp(((v << 8) >> 8).astype(np.float32), v >> 24).astype('<f4').view(np.uint8).reshape(rows.shape)
    if kind == 'QUATERNION' and rows.shape[1] == 8:
        v = rows.reshape(-1).view('<i2').reshape(-1, 4).astype(int)
        q = v[:, :3] * (np.float32(1 / np.sqrt(2)) / (v[:, 3:] | 3))
        q = np.concatenate([np.sqrt(np.maximum(0, 1 - (q * q).sum(1, keepdims=True))), q], 1) * 32767
        out = np.zeros(v.shape, '<i2')
        np.put_along_axis(out, ((v[:, 3:] & 3) + np.arange(4)) & 3, np.trunc(q + np.where(q >= 0, 0.5, -0.5)).astype('<i2'), 1)
        return out.view(np.uint8).reshape(rows.shape)
    raise ValueError(f'meshopt filter {kind} is not one this tool can read')


def read_clip(path):
    """(doc, binary part) of a GLB, with packed buffer views unpacked"""
    doc, binc = rc.read_glb(path)
    out = bytearray()
    for v in doc.get('bufferViews', []):
        e = (v.get('extensions') or {}).get('EXT_meshopt_compression')
        if e:
            if e['mode'] != 'ATTRIBUTES' or e['buffer'] != 0:
                raise ValueError(f'{Path(path).name}: meshopt mode {e["mode"]} is not one this tool can read')
            a = e.get('byteOffset', 0)
            raw = unfilter(unpack_bytes(binc[a:a + e['byteLength']], e['count'], e['byteStride']), e.get('filter')).tobytes()
        else:
            a = v.get('byteOffset', 0)
            raw = bytes(binc[a:a + v['byteLength']])
        v.pop('extensions', None)
        v.update(buffer=0, byteOffset=len(out), byteLength=len(raw))
        out += raw + b'\0' * (-len(raw) % 4)
    return doc, out


# ---------------------------------------------------------------- playing the source clip
def quats_mats(q):
    q = q / np.maximum(np.linalg.norm(q, axis=-1, keepdims=True), 1e-12)
    x, y, z, w = np.moveaxis(q, -1, 0)
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1),
                     np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1),
                     np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)


def play(doc, binc, anim, ts):
    """{node name: (turns (T, 3, 3), places (T, 3))} in our axes; `anim` None gives the pose the nodes rest in"""
    keys = {}
    for ch in (anim or {}).get('channels', []):
        s = anim['samplers'][ch['sampler']]
        keys[ch['target']['node'], ch['target']['path']] = (rc.accessor(doc, binc, s['input'])[:, 0].astype(float),
                                                            rc.accessor(doc, binc, s['output']).astype(float), s.get('interpolation', 'LINEAR'))

    def value(i, path, rest):
        if (i, path) not in keys:
            return np.repeat(np.array(doc['nodes'][i].get(path, rest), float)[None], len(ts), 0)
        k, v, how = keys[i, path]
        if how == 'CUBICSPLINE':
            v, how = v.reshape(len(k), 3, -1)[:, 1], 'LINEAR'
        if len(k) == 1:
            return np.repeat(v, len(ts), 0)
        a = np.clip(np.searchsorted(k, ts, side='right') - 1, 0, len(k) - 2)
        f = np.clip((ts - k[a]) / (k[a + 1] - k[a]), 0, 1)[:, None]
        if how == 'STEP':
            f = np.floor(f)
        b = v[a + 1]
        if path == 'rotation':
            b = np.where((v[a] * b).sum(1, keepdims=True) < 0, -b, b)
        return v[a] + f * (b - v[a])

    par = {c: i for i, n in enumerate(doc['nodes']) for c in n.get('children', [])}
    done = {}

    def world(i):
        if i not in done:
            m = np.zeros((len(ts), 4, 4)); m[:, 3, 3] = 1
            m[:, :3, :3] = quats_mats(value(i, 'rotation', [0, 0, 0, 1])) * value(i, 'scale', [1, 1, 1])[:, None]
            m[:, :3, 3] = value(i, 'translation', [0, 0, 0])
            done[i] = world(par[i]) @ m if i in par else m
        return done[i]
    out = {}
    for i, n in enumerate(doc['nodes']):
        m = world(i)
        r = m[:, :3, :3] / np.linalg.norm(m[:, :3, :3], axis=1, keepdims=True)
        out[n.get('name', str(i))] = (np.einsum('ji,tjk,kl->til', TO_SOURCE, r, TO_SOURCE), m[:, :3, 3] @ TO_SOURCE)
    return out


# ---------------------------------------------------------------- the character's side
def spread(source, n):
    """n of the source chain's joints, evenly spaced from its first"""
    return [source[min(len(source) - 1, int(i * len(source) / n))] for i in range(n)]


def match(rig, body):
    """[(our joint, its counterpart, the next joints of both or None)] for all but the legs: with next joints a bone is
    made to point the same way, without them it turns as far"""
    have = lambda n: rig.idx(n) is not None
    out = [('spine_1', body['hips'], None), ('spine_2', body['chest'], None)]
    necks = [n for n in ('neck', 'neck_1', 'neck_2', 'neck_3') if have(n)]
    out += [(n, s, None) for n, s in zip(necks, spread(body['neck'], len(necks)))] + [('head', body['head'], None)]
    tail = [f'tail_{k}' for k in range(1, 9) if have(f'tail_{k}')]
    if 'tail' in body and tail:
        out += [(n, s, None) for n, s in zip(tail, spread(body['tail'], len(tail)))]
    for ours, side in zip('lr', body['sides']):
        at = lambda n: n.format(s=side)
        if 'arm' in body and have(f'arm_1_{ours}'):
            up, low, hand, past = map(at, body['arm'])
            out += [(f'clavicle_{ours}', at(body['collar']), None), (f'arm_1_{ours}', up, (f'arm_2_{ours}', low))]
            knuckle = next((n for n in (f'middle_1_{ours}', f'grip_{ours}') if have(n)), None)
            out.append((f'arm_2_{ours}', low, (f'hand_{ours}', hand) if have(f'hand_{ours}') else None))
            out.append((f'hand_{ours}', hand, (knuckle, past) if knuckle else None))
            if 'finger' in body:
                for f in rc.FINGERS:
                    b = lambda k: body['finger'].format(f=f, k=k, s=side)
                    out += [(f'{f}_{k}_{ours}', b(k), (f'{f}_{k + 1}_{ours}', b(k + 1)) if k < 3 else None) for k in (1, 2, 3)]
        wing = [f'wing_{k}_{ours}' for k in range(1, 9) if have(f'wing_{k}_{ours}')]
        if 'wing' in body and len(wing) > 1:
            src = [at(n) for n in body['wing']]
            # from the shoulder on, one to one: a wing folds in a Z, and a skipped elbow would let it trail behind the body
            pick = src[:len(wing)] if len(wing) <= len(src) else [src[round(i * (len(src) - 1) / (len(wing) - 1))] for i in range(len(wing))]
            out += [(wing[i], pick[i], (wing[i + 1], pick[i + 1]) if i + 1 < len(wing) else None) for i in range(len(wing))]
    return [(rig.idx(a), b, None if c is None else (rig.idx(c[0]), c[1])) for a, b, c in out if have(a)]


def arcs(a, d):
    """for every frame, the shortest turn that brings direction a to d[t]"""
    return np.array([rc.q_mat(rc.arc(a, x)) if np.linalg.norm(x) > 1e-9 else np.eye(3) for x in d])


class Target:
    """the character: its joints below one another, its legs, and the skin that must not go through the floor"""

    def __init__(self, doc, binc):
        self.doc, self.rig = doc, rc.Rig(doc)
        if not doc.get('skins') or any(np.abs(self.rig.world[j][:3, :3] - np.eye(3)).max() > 1e-3 for j in doc['skins'][0]['joints']):
            raise ValueError('needs a sheet3d skeleton: one skin, joints that rest unturned')
        self.joints = [j for j in doc['skins'][0]['joints']]
        rig, seen = self.rig, []
        while len(seen) < len(self.joints):                          # parents before children
            seen += [j for j in self.joints if j not in seen and (rig.parent.get(j) not in self.joints or rig.parent[j] in seen)]
        self.joints = seen
        self.par = {j: rig.parent[j] if rig.parent.get(j) in self.joints else None for j in seen}
        self.root = rig.idx('spine_1')
        self.limbs = rc.find_limbs(rig)
        skin = rc.skin_points(doc, binc)
        rc.find_soles(rig, self.limbs, skin)
        P, J, W = skin
        some = np.arange(0, len(P), max(1, len(P) // 5000))
        self.skin = P[some], J[some], W[some]
        self.legs = [l for l in self.limbs['legs'] if 'sole' in l]

    def places(self, turn, move, only=None):
        """(T, 3) of every joint, from its turn in the world and the hips' path"""
        at = {}
        for j in self.joints:
            p = self.par[j]
            at[j] = move if p is None else at[p] + turn[p] @ (self.rig.pos(j) - self.rig.pos(p))
        return at

    def heights(self, skin, turn, at, axis=1):
        """(T, points): how high each skin point is (or how far along another axis)"""
        P, J, W = skin
        y = np.zeros((len(at[self.root]), len(P)))
        for j in np.unique(J[W > 0]):
            j = int(j)
            k = j
            while k not in at:
                k = self.rig.parent[k]
            w = (W * (J == j)).sum(1)
            i = np.flatnonzero(w)                                    # a point follows a few joints, the others add nothing
            y[:, i] += w[i] * (turn[k][:, axis] @ (P[i] - self.rig.pos(k)).T + at[k][:, axis:axis + 1])
        return y


def turn_part(m, share):
    """rotations m (T, 3, 3) with their angle multiplied by share(angle in degrees)"""
    q = np.array([rc.mat_quat(x) for x in m])
    q = np.where(q[:, 3:] < 0, -q, q)
    n = np.linalg.norm(q[:, :3], axis=1)
    ang = 2 * np.degrees(np.arctan2(n, q[:, 3]))
    half = np.radians(ang * share(ang)) / 2
    return quats_mats(np.concatenate([q[:, :3] / np.maximum(n, 1e-12)[:, None] * np.sin(half)[:, None], np.cos(half)[:, None]], 1))


def within(limit):
    """leaves a turn alone up to 60% of the limit, then lets it approach the limit"""
    def share(a):
        free = 0.6 * limit
        over = np.maximum(a - free, 0)
        return np.where(a > free, (free + (limit - free) * np.tanh(over / (limit - free))) / np.maximum(a, 1e-9), 1.0)
    return share


def comes_back(clip, body, tall):
    """does the clip end as it begins, so that it can repeat? A hand or foot on the move may be a frame or two short of it"""
    limbs = [c[-1].format(s=s) for c in body['legs'].values() for s in body['sides']] + [body['arm'][2].format(s=s) for s in body['sides'] if 'arm' in body]
    for n in [body['hips'], body['head']] + limbs:
        if n in clip:
            p = clip[n][1]
            step = np.linalg.norm(np.diff(p, axis=0), axis=1).max() if n in limbs else 0.0
            if np.linalg.norm(p[-1] - p[0]) >= max(0.05 * tall, 2 * step):
                return False
    gap, step = seam(clip, body)
    return not (gap > 20 and gap > SEAM * step)           # the limbs would jump: a throw that ends with the arm out


SEAM = 2.8                                                 # frames that a clip which repeats may be short of its beginning


def seam(clip, body):
    """how far the limbs' joints turn from the last frame to the first, and in one frame around there (degrees, all joints together)"""
    turned = lambda a, b: np.degrees(np.arccos(np.clip((np.einsum('...ij,...ij->...', a, b) - 1) / 2, -1, 1)))
    chains = [[j.format(s=s) for j in c] for c in [*body['legs'].values(), *([body['arm'][:3]] if 'arm' in body else [])] for s in body['sides']]
    gap = step = 0.0
    for a, b in ((a, b) for c in chains for a, b in zip(c, c[1:]) if a in clip and b in clip):
        r = np.swapaxes(clip[a][0], 1, 2) @ clip[b][0]
        t = turned(r[:-1], r[1:])
        gap, step = gap + float(turned(r[-1], r[0])), step + float(t[0] + t[-1]) / 2
    return gap, step


def whole(play_at, length, body, rest, pace=1.0, travels=False):
    """(clip, its seconds before `pace`, does it repeat, the way it goes). `play_at(times)` gives the clip at those times.
    Many clips that repeat stop a frame short of their beginning: that frame is added, so that the last step is as long as the others.
    With `travels`, a clip that moves along evenly counts as one on the spot, and the way it goes is returned"""
    n = max(2, int(round(length * FPS)))
    ts = np.linspace(0, length, n + 1)
    clip, go = play_at(ts), np.zeros(3)
    if travels:
        hip = clip[body['hips']][1] * [1, 0, 1]
        way, k = hip[-1] - hip[0], max(1, n // 8)
        even = min(((hip[k] - hip[0]) @ way), ((hip[-1] - hip[-1 - k]) @ way)) * n / k
        if even > 0.3 * way @ way and np.linalg.norm(way) > 0.05 * rest[body['hips']][1][0, 1]:
            go = way
    spot = lambda c, t: {b: (r, p - (t / length)[:, None] * go) for b, (r, p) in c.items()}
    clip = spot(clip, ts)
    if not comes_back(clip, body, rest[body['head']][1][0, 1]):
        out = play_at(np.linspace(0, length, max(2, int(round(length / pace * FPS))) + 1))
        return out, length, False, np.zeros(3)
    gap, step = seam(clip, body)
    short = gap / step if step > 0 and gap <= SEAM * step else 0.0
    more = short * length / n if short > 0.3 else 0.0
    ts = np.linspace(0, length + more, max(2, int(round((length + more) / pace * FPS))) + 1)
    out = spot(play_at(np.minimum(ts, length)), np.minimum(ts, length))
    if not more:
        return close_loop(out), length, True, go
    f = np.clip((ts - length) / more, 0, 1)
    for b, (r, p) in out.items():
        r0, p0, r1, p1 = clip[b][0][0], clip[b][1][0], clip[b][0][-1], clip[b][1][-1]
        out[b] = turn_part(np.repeat((r0 @ r1.T)[None], len(ts), 0), lambda a: f) @ r, p + f[:, None] * (p0 - p1)
    return out, length + more, True, go * (length + more) / length


def close_loop(clip):
    """share the little that is left between the last frame and the first out over the clip"""
    out = {}
    for n, (r, p) in clip.items():
        f = np.linspace(0, 1, len(p))
        out[n] = (turn_part(np.repeat((r[0] @ r[-1].T)[None], len(p), 0), lambda a: f) @ r, p + f[:, None] * (p[0] - p[-1]))
    return out


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def smooth_max(need, reach):
    """a gentle curve over `need` that is never below it"""
    n = len(need)
    top = np.array([need[max(0, i - reach):i + reach + 1].max() for i in range(n)])
    k = np.hanning(2 * reach + 3)[1:-1]
    return np.maximum(need, np.convolve(np.pad(top, reach, mode='edge'), k / k.sum(), 'valid'))


def contacts(down, loops):
    """[frames of one contact, in order] of a foot; in a loop a contact may run on past the last frame"""
    n = len(down) - 1 if loops else len(down)
    d = down[:n].copy()
    if d.all():
        return [np.arange(len(down))]
    for t in range(n):                                               # one frame off the floor is noise
        if not d[t] and d[t - 1] and d[(t + 1) % n] and (loops or 0 < t < n - 1):
            d[t] = True
    out = []
    for t in range(n):
        if d[t] and (not d[t - 1] if loops or t else True):
            run = [t]
            while d[(run[-1] + 1) % n] and (loops or run[-1] + 1 < n) and len(run) < n:
                run.append(run[-1] + 1)
            if len(run) > 1:
                out.append(np.array(run))
    return out


def stride(feet, height):
    """in a loop that walks on the spot: say which frames a foot really stands and return the floor's speed (m/s), else 0.
    Height alone does not tell. A paw can swing forward a finger's width above the floor, and in a gallop it is down for a
    frame or two, so a foot stands while it is near the lowest point of its path and goes back with the floor."""
    n = len(feet[0]['goal']) - 1
    back = [(np.roll(f['goal'][:n, 0], 1) - np.roll(f['goal'][:n, 0], -1)) * FPS / 2 for f in feet]
    low = [f['up'][:n] < max(f['low'], 0.15 * np.ptp(f['up'][:n])) for f in feet]
    pace = [float(b[w & (b > 0)].mean()) if (w & (b > 0)).any() else 0.0 for b, w in zip(back, low)]
    speed = float(np.mean(pace))
    swing = [b.min() < -0.5 * speed for b in back]                   # every foot is also brought forward again
    still = max(float((np.abs(b[w]) < 0.1 * speed).mean()) if w.any() else 1.0 for b, w in zip(back, low))     # a hop on the spot
    if speed < 0.1 * height or min(pace) < 0.25 * speed or not all(swing) or still > 0.4:
        return 0.0
    downs = []
    for f, b, w in zip(feet, back, low):
        d = w & (b > 0.35 * speed)
        if not d.any():
            d[np.argmin(f['up'][:n])] = True
        rests = w & (b > -0.2 * speed)                               # a heavy foot lands and rests before the floor takes it back,
        for way in (1, -1):                                          # and may pause in mid step: it stands all that time
            for t in list(range(n)) * 2 if way > 0 else list(range(n - 1, -1, -1)) * 2:
                if rests[t] and d[(t - way) % n]:
                    d[t] = True
        if d.sum() == 1:                                             # a contact is at least from one frame to the next
            t = int(np.argmax(d))
            d[(t + 1) % n if f['up'][(t + 1) % n] <= f['up'][t - 1] else t - 1] = True
        downs.append(d)
    gap = ~np.any(downs, 0)
    for r in contacts(np.append(gap, gap[0]), True) if gap.any() else []:    # the clip has a foot low all the time between two steps, so
        r = r % n                                                    # the body does not fly: the one foot stays, the other lands early
        if np.any(low, 0)[r].all():
            left = next(d for d in downs if d[r[0] - 1])
            lands = next(d for d in downs if d[(r[-1] + 1) % n])
            left[r[:len(r) // 2 + 1]] = True
            lands[r[len(r) // 2:]] = True
    for f, d in zip(feet, downs):
        clear = np.zeros(n)
        for t in range(n):                                           # a swinging foot clears the floor
            if not d[t]:
                a = next(k for k in range(1, n + 1) if d[t - k])
                b_ = next(k for k in range(1, n + 1) if d[(t + k) % n])
                clear[t] = 0.03 * height * np.sin(np.pi * a / (a + b_)) ** 0.5
        f['down'], f['up'], f['clear'] = np.append(d, d[0]), np.zeros(n + 1), np.append(clear, clear[0])
    runs = [(f, r) for f in feet for r in contacts(f['down'], True)]
    return float(np.average([(f['goal'][r[0] % n, 0] - f['goal'][r[-1] % n, 0]) * FPS / (len(r) - 1) for f, r in runs],
                            weights=[len(r) for _, r in runs]))


def fill_between(fix, loops):
    """fill the frames of a correction (T, 2) that are not set, between the contacts around them; None if there is no contact"""
    n = len(fix) - 1
    known = np.nonzero(~np.isnan(fix[:n if loops else n + 1, 0]))[0]
    if not len(known):
        return None
    out = fix.copy()
    for t in range(n + 1):
        if loops and t == n:
            out[t] = out[0]
        elif np.isnan(fix[t, 0]):
            a, b = known[known < t], known[known > t]
            if not loops and (not len(a) or not len(b)):
                out[t] = fix[b[0] if len(b) else a[-1]]
                continue
            a, b = a[-1] if len(a) else known[-1] - n, b[0] if len(b) else known[0] + n
            k = ease((t - a) / (b - a))
            a, b = (a % n, b % n) if loops else (a, b)
            out[t] = fix[a] + (fix[b] - fix[a]) * k
    return out


def in_steps(f, r, height, late, half=3):
    """a paw that is dragged over the floor by a standing body steps there instead: [(frames, place)] of the holds, or None
    when there is no time for it. Marks the frames between them as a swing."""
    at = f['goal'][r][:, [0, 2]]
    way = at[-1] - at[0]
    far = float(np.linalg.norm(way))
    if far < 1e-6:
        return None
    steps = int(np.ceil(far / (0.6 * f['leg']['length'])))
    if len(r) < steps * (2 * half + 3) + 2:
        return None
    done = (at - at[0]) @ way / far ** 2
    mid = [int(np.argmax(done >= (i + 0.5) / steps)) + late for i in range(steps)]
    for i in range(steps):
        mid[i] = max(mid[i], (mid[i - 1] if i else -1) + 2 * half + 2)
    for i in reversed(range(steps)):
        mid[i] = min(mid[i], (mid[i + 1] if i + 1 < steps else len(r)) - 2 * half - 2 if i + 1 < steps else len(r) - half - 2)
    holds, start = [], 0
    for i, m in enumerate(mid):
        holds.append((r[start:m - half], at[0] + way * i / steps))
        air = r[m - half:m + half + 1]
        f['down'][air] = False
        f['clear'][air] = 0.05 * height * np.sin(np.pi * (np.arange(len(air)) + 1) / (len(air) + 1))
        start = m + half + 1
    holds.append((r[start:], at[-1]))
    return holds if all(len(h) for h, _ in holds) else None


def touch(f, r, height):
    """a landing or leaving foot stands only while it is nearly still: the fast frames at the ends of the contact r become
    part of the flight, a little clear of the floor. Returns the frames that are left."""
    at = f['goal'][:, [0, 2]]
    fast = np.linalg.norm(np.gradient(at, axis=0), axis=1)[r] > 0.012 * height
    if not fast.any() or fast.all():
        return r
    still = np.nonzero(~fast)[0]
    a, b = still[0], still[-1] + 1
    if r[0] == 0:                                                    # the clip starts or ends on this foot: leave that end
        a = 0
    if r[-1] == len(at) - 1:
        b = len(r)
    for t, d in [(r[i], a - i) for i in range(a)] + [(r[i], i - b + 1) for i in range(b, len(r))]:
        f['down'][t], f['clear'][t] = False, 0.05 * height * ease(d / 3)
    return r[a:b]


def plant(feet, loops, height, tall):
    """hold every standing foot still on the floor. The clips' own feet drift while they stand; here a contact keeps one
    place, or in a clip that walks on the spot goes back at one steady speed, which is returned (m/s). What that moves
    a foot by is let go again over the swing. `tall`: how high the body is held (1 as at rest)."""
    n = len(feet[0]['goal']) - 1
    speed = stride(feet, height) if loops else 0.0
    for f in feet:
        g = f['goal']
        fix = np.full((n + 1, 2), np.nan)
        f['held'] = []
        for r in contacts(f['down'], loops):
            r = r[:n] % n if loops else touch(f, r, height)
            if len(r) < 2:
                continue
            at = g[r][:, [0, 2]]
            if not speed and np.ptp(at, axis=0).max() > 0.3 * f['leg']['length']:
                holds = in_steps(f, r, height, -4 if f['leg']['side'] == 'l' else 4) if tall[r].mean() > 0.6 else None
                for h, place in holds or []:
                    fix[h] = place - g[h][:, [0, 2]]
                    f['held'].append(h)
                continue                                             # else it slides on purpose
            fix[r] = at.mean(0) + np.stack([-speed * (np.arange(len(r)) - (len(r) - 1) / 2) / FPS, np.zeros(len(r))], 1) - at
            f['held'].append(r)
        fix = fill_between(fix, loops)
        if fix is not None:
            g[:, [0, 2]] += fix
    return speed


def lay(tg, turn, at, much):
    """a lying body puts its head and its tail on the floor. Ours is thicker than the clips' skeleton, so with the same
    turns both would stay up in the air. `much` (T,): 0 a standing body, 1 a lying one."""
    rig = tg.rig
    named = {rig.doc['nodes'][j].get('name', ''): j for j in tg.joints}
    P, J, W = tg.skin
    for want in (('neck_', 'head'), ('tail_',)):
        chain = [named[n] for n in sorted(named, key=lambda n: (n == 'head', n)) if n.startswith(want) and not n.endswith(('_l', '_r'))]
        if not chain:
            continue
        end = (W * np.isin(J, rc.under(rig, chain[-1]))).sum(1) > 0.5
        if end.sum() < 8:
            continue
        part = P[end], J[end], W[end]
        gap = tg.heights(part, turn, at).min(1) - rig.floor
        way = np.stack([tg.heights(part, turn, at, k).mean(1) - at[chain[0]][:, k] for k in (0, 2)], 1)
        reach = np.maximum(np.linalg.norm(way, axis=1), 1e-6)
        ang = np.clip(np.arctan2(gap, reach), -0.6, 0.6) * much
        axis = np.stack([way[:, 1], np.zeros(len(way)), -way[:, 0]], 1) / reach[:, None]     # up x way: lowers the end
        for j in rc.under(rig, chain[0]):
            if j in turn:
                share = max(k + 1 for k, c in enumerate(chain) if j in rc.under(rig, c)) / len(chain)
                half = ang * share / 2
                turn[j] = quats_mats(np.concatenate([axis * np.sin(half)[:, None], np.cos(half)[:, None]], 1)) @ turn[j]


def clear_wings(tg, turn, at, wings):
    """tilt a wing or a tail up at its root when it would go through the floor: it must not lift the body off its feet"""
    rig = tg.rig
    for first, part in wings:
        x, y, z = (tg.heights(part, turn, at, k) for k in range(3))
        low = y.argmin(1)
        t = np.arange(len(y))
        deep = smooth_max(np.maximum(rig.floor + 0.01 * rig.height - y[t, low], 0), 3)
        if deep.max() < 1e-4 * rig.height:
            continue
        way = np.stack([x[t, low] - at[first][:, 0], z[t, low] - at[first][:, 2]], 1)
        reach = np.maximum(np.linalg.norm(way, axis=1), 0.05 * rig.height)
        half = np.clip(np.arctan2(deep, reach), 0, 0.6) / 2
        axis = np.stack([-way[:, 1], np.zeros(len(way)), way[:, 0]], 1) / np.maximum(np.linalg.norm(way, axis=1), 1e-6)[:, None]
        up = quats_mats(np.concatenate([axis * np.sin(half)[:, None], np.cos(half)[:, None]], 1))
        for j in rc.under(rig, first):
            if j in turn:
                turn[j] = up @ turn[j]


def stand_tall(clip, body, rest, knee=9.0):
    """a clip that stands on straighter legs: Mesh2Motion's people wait with their knees bent by 20 to 40 degrees. All of the
    body above the feet goes up by one height, until the straighter knee is bent by no more than this"""
    up, legs = np.inf, []
    for s in body['sides']:
        hip, shin, foot = (n.format(s=s) for n in body['legs']['leg'][:3])
        a, b = (np.linalg.norm(rest[y][1][0] - rest[x][1][0]) for x, y in ((hip, shin), (shin, foot)))
        want = math.sqrt(a * a + b * b + 2 * a * b * math.cos(math.radians(knee)))
        way = clip[hip][1] - clip[foot][1]
        level = (way[:, [0, 2]] ** 2).sum(1)
        up = min(up, float((np.sqrt(np.maximum(want ** 2 - level, 0)) - way[:, 1]).min()))
        legs += [(shin, 0.5), (foot, 0.0)] + [(n.format(s=s), 0.0) for n in (*body['legs']['leg'][3:], *body['floor']['leg'])]
    if up <= 0:
        return clip
    share = dict(legs)
    return {n: (r, p + [0, up * share.get(n, 1.0), 0]) for n, (r, p) in clip.items()}


def carry(tg, body, rest, clip, loops=False, grounded=True):
    """our joints' turns in the world {joint: (T, 3, 3)}, the hips' path (T, 3), the feet and the speed of a walk on the spot"""
    rig = tg.rig
    T = len(clip[body['hips']][0])
    since = lambda n: clip[n][0] @ rest[n][0][0].T                   # how far a bone has turned from its rest
    # the legs: which of theirs drives which of ours
    jobs = []
    for leg in tg.legs:
        kind = 'leg' if len(tg.legs) == 2 else 'fleg' if leg['front'] else 'hleg'
        kind = kind if kind in body['legs'] else 'leg' if 'leg' in body['legs'] else 'hleg'
        side = body['sides']['lr'.index(leg['side'])]
        jobs.append((leg, [n.format(s=side) for n in body['legs'][kind]], [n.format(s=side) for n in body['floor'][kind]], kind != 'fleg'))
    floor0 = min(rest[n][1][0, 1] for _, _, fl, _ in jobs for n in fl)
    high = lambda n: (clip[n][1][:, 1] - floor0) / (rest[n][1][0, 1] - floor0)
    tall = np.maximum(high(body['hips']), high(body['chest']))
    person = bool(body.get('knees'))                                 # built like the clips' own: straight legs, a head that needs no help
    longest = 0.997 if person else 0.985                             # share of a leg's length to use: 0.985 is a knee bent by 20 degrees
    lying = ease((0.45 - tall) / 0.15) * (grounded and not person)   # hips and chest are both down: a body that sits is not lying
    flat = ease((0.45 - (high(body['hips']) + high(body['chest'])) / 2) / 0.15) * grounded
    rolled = ease((0.45 - since(body['hips'])[:, 1, 1]) / 0.35) * (grounded and not person)        # 1: on its side or its back
    turn = {}
    for j, s, nxt in match(rig, body):
        D = since(s)
        if nxt:
            ours, theirs = rig.pos(nxt[0]) - rig.pos(j), rest[nxt[1]][1][0] - rest[s][1][0]
            if np.linalg.norm(ours) > 1e-6 and np.linalg.norm(theirs) > 1e-6:
                D = D @ rc.q_mat(rc.arc(ours, theirs))
        turn[j] = D
    if flat.any() and 'arm' in body:                                 # a body that leans forward at rest and one that stands up do not
        back = [(j, s) for j, s, _ in match(rig, body)               # lie down by the same turn: lying, the back points as theirs does
                if re.fullmatch(r'spine_\d|neck(_\d)?|head', rig.doc['nodes'][j].get('name', ''))]
        for (j, s), (j2, s2) in zip(back, back[1:]):
            theirs = clip[s2][1] - clip[s][1]
            far = np.linalg.norm(theirs, axis=1)
            if far.min() < 1e-6 or np.linalg.norm(rig.pos(j2) - rig.pos(j)) < 0.04 * rig.height:
                continue                                             # a bone too short to say where it points
            ours = turn[j] @ (rig.pos(j2) - rig.pos(j))
            ours, theirs = ours / np.linalg.norm(ours, axis=1)[:, None], theirs / far[:, None]
            q = np.concatenate([np.cross(ours, theirs), 1 + (ours * theirs).sum(1)[:, None]], 1)
            turn[j] = turn_part(quats_mats(q / np.maximum(np.linalg.norm(q, axis=1), 1e-9)[:, None]), lambda a: flat) @ turn[j]
    for j in tg.joints:                                              # parents first: each keeps within reach of the one before
        name = rig.doc['nodes'][j].get('name', '')
        limit = 110 if name.startswith('wing_1_') else LIMITS.get(re.sub(r'(_\d+)?(_[lr])?$', '', name))
        p = tg.par[j]
        if limit and p in turn and j in turn:
            turn[j] = turn[p] @ turn_part(np.swapaxes(turn[p], 1, 2) @ turn[j], within(limit))

    behind = [(leg, b) for leg, b, _, main in jobs if main]
    our_hip = np.mean([rig.pos(l['chain'][0]) for l, _ in behind], 0)
    their_hip0 = np.mean([rest[b[0]][1][0] for _, b in behind], 0)
    size = (our_hip[1] - rig.floor) / (their_hip0[1] - floor0)       # leg length against leg length
    hip = our_hip + size * (np.mean([clip[b[0]][1] for _, b in behind], 0) - their_hip0)
    move = hip - turn[tg.root] @ (our_hip - rig.pos(tg.root))

    for j in tg.joints:                                              # what has no counterpart goes with its parent
        if j not in turn:
            turn[j] = turn[tg.par[j]] if tg.par[j] is not None else np.repeat(np.eye(3)[None], T, 0)

    # the feet: a point under the toes travels as theirs does
    feet = []
    for leg, b, fl, main in jobs:
        c = leg['chain']
        toe, toe0 = np.mean([clip[n][1] for n in fl], 0), np.mean([rest[n][1][0] for n in fl], 0)
        up = np.min([clip[n][1][:, 1] - rest[n][1][0, 1] for n in fl], 0) * size
        low = leg['sole'][leg['sole'][:, 1] < leg['sole'][:, 1].min() + 0.02 * rig.height]
        under_toe = np.array([low[:, 0].max() * 0.6, leg['sole'][:, 1].min(), 0.0])
        Df = since(fl[0]) if len(fl) > 1 else since(b[-1])
        toe_joint = rc.toe_joint(rig, c[-1]) if fl[0] == b[-1] else None
        if toe_joint is not None:                                    # foot and toes each turn as theirs do, about the ball between them
            Df, toe, toe0 = since(b[-2]), clip[fl[0]][1], rest[fl[0]][1][0]
            under_toe[0] = rig.pos(toe_joint)[0] - rig.pos(c[-1])[0]
        goal = rig.pos(c[-1]) + under_toe + size * (toe - toe0)
        low_is = 0.035 * leg['length']
        feet.append({'leg': leg, 'toe': toe_joint and (toe_joint, since(fl[0])), 'turn': Df, 'goal': goal, 'off': under_toe, 'bones': b, 'front': not main, 'low': low_is, 'down': (up < low_is) & grounded & (rolled < 0.5),
                     'up': np.maximum(up, 0) * ease(up / (2 * low_is)), 'clear': np.zeros(T)})
    speed = plant(feet, loops, rig.height, tall) if grounded else 0.0

    def ways(f, at):
        """from the hip to where the ankle has to be (T, 3), and how long the two bones above it are"""
        c = f['leg']['chain']
        b = [rig.pos(y) - rig.pos(x) for x, y in zip(c, c[1:])]
        to = f['goal'] - f['turn'] @ f['off']
        for k in range(len(b) - 1, 1, -1):
            to = to - since(f['bones'][k]) @ b[k]
        return to - at[c[0]], np.linalg.norm(b[0]) + np.linalg.norm(b[1])

    def under_hips():
        """the clips' animals stand with their feet well before or behind the hips, ours has shorter or straighter legs: move
        a foot's whole path towards its hip by the least that puts its standing part within reach. A walk that is still too
        long takes shorter steps, all feet alike. Returns the share of the speed that is left."""
        at = tg.places(turn, move)
        if not speed:
            for f in feet:                                           # each contact on its own: the least that suits all its frames
                way, most = ways(f, at)
                room = np.sqrt(np.maximum((longest * most) ** 2 - np.maximum(-way[:, 1] - 0.12 * most, 0) ** 2 - way[:, 2] ** 2, (0.2 * most) ** 2))
                fix = np.full((T, 2), np.nan)
                every = np.concatenate(f['held']) if f['held'] else np.zeros(0, int)
                one = len(every) and (-room - way[:, 0])[every].max() <= (room - way[:, 0])[every].min()      # one shift suits them all
                for r in [every] if one else f['held']:
                    least, top = (-room - way[:, 0])[r].max(), (room - way[:, 0])[r].min()
                    fix[r] = (min(max(0.0, least), top) if least <= top else (least + top) / 2), 0.0
                fix = fill_between(fix, loops)
                if fix is not None:
                    f['goal'][:, [0, 2]] += fix
            return 1.0
        plan, share = [], 1.0
        for f in feet:
            way, most = ways(f, at)
            d = f['down']
            if not d.any():
                continue
            high_up = max(float(np.percentile(-way[d, 1], 90)) - 0.12 * most, 0.0)      # crouch() gives the rest
            room = np.sqrt(max((0.985 * most) ** 2 - high_up ** 2 - float(np.abs(way[d, 2]).mean()) ** 2, (0.2 * most) ** 2))
            plan.append((f, way[d, 0].min(), way[d, 0].max(), room))
            share = min(share, 2 * room / max(np.ptp(way[d, 0]), 1e-9))
        for f, a, b, room in plan:
            if share < 1:
                mid = f['goal'][:, 0].mean()
                hipx = at[f['leg']['chain'][0]][:, 0].mean()
                off = mid - hipx
                f['goal'][:, 0] = mid + share * (f['goal'][:, 0] - mid)
                a, b = off + share * (a - off), off + share * (b - off)
            f['goal'][:, 0] += -(a + b) / 2 if b - a > 2 * room else max(-room - a, 0) + min(room - b, 0)
        return share

    def crouch():
        """lower the body, by a fifth of a leg at most, where a standing foot is out of reach of its hip"""
        at = tg.places(turn, move)
        need = np.zeros(T)
        for f in feet:
            way, most = ways(f, at)
            room = np.sqrt(np.maximum((longest * most) ** 2 - (way[:, [0, 2]] ** 2).sum(1), 0))
            need = np.maximum(need, np.where(f['down'], np.clip(-way[:, 1] - room, 0, 0.2 * most), 0))
        if need.max() > 1e-4 * rig.height:
            if loops:                                                # the same at both ends of the loop
                need = smooth_max(np.concatenate([need[:-1]] * 3), 3)[T - 1:2 * T - 2]
                need = np.append(need, need[0])
            else:
                need = smooth_max(need, 3)
            move[:, 1] -= need

    def solve():
        at = tg.places(turn, move)
        for f in feet:
            c = f['leg']['chain']
            b = [rig.pos(y) - rig.pos(x) for x, y in zip(c, c[1:])]
            Rp = turn[tg.par[c[0]]]
            to = f['goal'] - f['turn'] @ f['off']
            turn[c[-1]] = f['turn']
            for k in range(len(b) - 1, 1, -1):                       # a bird's third bone turns as theirs does
                turn[c[k]] = since(f['bones'][k])
                to = to - turn[c[k]] @ b[k]
            way = to - at[c[0]]                                      # a spot out of reach comes nearer: along the floor if it can
            most = 0.998 * (np.linalg.norm(b[0]) + np.linalg.norm(b[1]))
            flat, far = np.linalg.norm(way[:, [0, 2]], axis=1), np.linalg.norm(way, axis=1)
            room = np.sqrt(np.maximum(most ** 2 - way[:, 1] ** 2, 0))
            level = np.abs(way[:, 1]) < 0.95 * most
            fit = np.where(level, np.minimum(1, room / np.maximum(flat, 1e-9)), np.minimum(1, most / np.maximum(far, 1e-9)))
            cut = way * (fit - 1)[:, None] * np.stack([np.ones(T), np.where(level, 0.0, 1.0), np.ones(T)], 1)
            f['goal'] += cut
            f['aim'][:, [0, 2]] += cut[:, [0, 2]]
            to = to + cut
            for t in range(T):
                q1, q2 = rc.bend_leg(b[0], b[1], Rp[t].T @ (to[t] - at[c[0]][t]), 1.0 if f['front'] else -1.0)
                turn[c[0]][t] = Rp[t] @ rc.q_mat(q1)
                turn[c[1]][t] = turn[c[0]][t] @ rc.q_mat(q2)
            if person:                                               # the knee goes to the side theirs goes to, as far as theirs bends
                n = f['bones']
                unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=1), 1e-9)[:, None]
                line, knee = unit(clip[n[2]][1] - clip[n[0]][1]), clip[n[1]][1] - clip[n[0]][1]
                out = knee - (knee * line).sum(1)[:, None] * line
                much = ease((np.linalg.norm(out, axis=1) / np.linalg.norm(knee, axis=1) - 0.12) / 0.25)
                line = unit(to - at[c[0]])
                ours = turn[c[0]] @ b[0]
                ours, out = (unit(v - (v * line).sum(1)[:, None] * line) for v in (ours, out))
                half = np.arctan2((np.cross(ours, out) * line).sum(1), (ours * out).sum(1)) * much / 2
                about = quats_mats(np.concatenate([line * np.sin(half)[:, None], np.cos(half)[:, None]], 1))
                turn[c[0]], turn[c[1]] = about @ turn[c[0]], about @ turn[c[1]]
            if rolled.any():                                         # a body that has rolled over does not stand: its legs turn as theirs do
                for j, n in zip(c, f['bones']):
                    turn[j] = turn[j] @ turn_part(np.swapaxes(turn[j], 1, 2) @ since(n), lambda a: rolled)
        for j in tg.joints:                                          # toes and the like, below a solved foot
            if any(j in rc.under(rig, f['leg']['chain'][-1])[1:] for f in feet):
                turn[j] = turn[tg.par[j]]
        for f in feet:
            if f['toe']:
                turn[f['toe'][0]] = f['toe'][1]
        return tg.places(turn, move)

    for f in feet:
        for j in f['leg']['chain']:
            turn[j] = np.repeat(np.eye(3)[None], T, 0)
        f['aim'] = f['goal'].copy()
    if grounded:
        speed *= under_hips()
        crouch()
    want = {id(f): f['goal'].copy() for f in feet}                   # the planted path, before any of it is cut to a leg's reach
    at = solve()
    feet_skin = np.zeros(len(tg.skin[0]), bool)
    for f in feet:
        c = f['leg']['chain']
        w = lambda k: (tg.skin[2] * np.isin(tg.skin[1], rc.under(rig, c[k]))).sum(1)
        feet_skin |= (w(-1) > 0.3) | ((w(1) > 0.3) & (tg.skin[0][:, 1] < rig.pos(c[-1])[1] * 1.3 - 0.3 * rig.floor))
    wings, wing_skin = [], np.zeros(len(tg.skin[0]), bool)
    for j in tg.joints:
        if re.fullmatch(r'wing_1_[lr]|tail_2', rig.doc['nodes'][j].get('name', '')):
            mine = (tg.skin[2] * np.isin(tg.skin[1], rc.under(rig, j))).sum(1) > 0.5
            if mine.any():
                wings.append((j, tuple(x[mine] for x in tg.skin)))
                wing_skin |= mine
    rest_of_it = tuple(x[~feet_skin & ~wing_skin] for x in tg.skin)
    legs_too = tuple(x[feet_skin] for x in tg.skin)
    settled = rolled * ease((0.6 - tall) / 0.2)
    for f in feet:
        P, J, W = f['leg']['skin']
        spot = rig.pos(f['leg']['chain'][-1]) + f['off']
        near = np.argsort(np.linalg.norm(P - spot, axis=1))[:max(8, len(P) // 5)]
        f['patch'] = (P[near], J[near], W[near]), P[near].mean(0) - spot
    for again in range(3):
        if lying.any():
            lay(tg, turn, at, lying)
            at = tg.places(turn, move)
        need = rig.floor - tg.heights(rest_of_it, turn, at).min(1)   # the belly of a lying body on the floor, not in it
        if need.max() > 1e-4 * rig.height:
            move[:, 1] += smooth_max(np.maximum(need, 0), 3)
        if settled.any():                                            # rolled over and down: it lies on whatever is lowest, legs and all
            at = tg.places(turn, move)
            move[:, 1] += settled * (rig.floor - np.minimum(tg.heights(rest_of_it, turn, at).min(1), tg.heights(legs_too, turn, at).min(1)))
            at = tg.places(turn, move)
        for f in feet:
            y = tg.heights(f['leg']['skin'], turn, at).min(1) - rig.floor
            for axis in (0, 2):                                      # the sole's own skin goes to the spot: a folded shin drags it off
                f['aim'][:, axis] += want[id(f)][:, axis] + f['turn'][:, axis] @ f['patch'][1] \
                    - tg.heights(f['patch'][0], turn, at, axis).mean(1)
            f['goal'][:, [0, 2]] = f['aim'][:, [0, 2]]
            f['goal'][:, 1] += np.where(f['down'], f['up'] - y, np.maximum(0, f['clear'] - y))
        at = solve()
        clear_wings(tg, turn, at, wings)
        at = tg.places(turn, move)
    for again in range(3 if grounded else 0):                        # what touches the floor changes as a paw tips onto its toes:
        for f in feet:                                               # follow the skin that is down from frame to frame
            x, y, z = (tg.heights(f['leg']['skin'], turn, at, k) for k in range(3))
            fix = np.full((T, 2), np.nan)
            for r in f['held']:
                slip = np.zeros((len(r), 2))
                for i, (a, b) in enumerate(zip(r[:-1], r[1:])):
                    c = y[a] <= y[a].min() + 0.004 * rig.height
                    slip[i + 1] = slip[i] + [(x[b, c] - x[a, c]).mean() + speed / FPS, (z[b, c] - z[a, c]).mean()]
                fix[r] = slip.mean(0) - slip
            fix = fill_between(fix, loops)
            if fix is not None:
                f['goal'][:, [0, 2]] += fix
            f['goal'][:, 1] += np.where(f['down'], f['up'], np.maximum(f['clear'], y.min(1) - rig.floor)) - (y.min(1) - rig.floor)
        at = solve()
    return turn, move, feet, speed


# ---------------------------------------------------------------- files
def load_body(folder, body):
    folder = Path(folder)
    files = {p.stem.replace('-', '_'): p for p in sorted(folder.glob('*.glb'))}
    if 'rest_pose' not in files:
        raise ValueError(f'{folder}: no rest-pose.glb')
    doc, binc = read_clip(files.pop('rest_pose'))
    return files, play(doc, binc, doc['animations'][0] if doc.get('animations') else None, np.zeros(1))


def add_clip(doc, binc, tg, name, turn, move):
    rig, n = tg.rig, len(move)
    tin = rc.add_accessor(doc, binc, np.arange(n) / FPS, 'SCALAR')
    an = {'name': name, 'samplers': [], 'channels': []}
    for j in tg.joints:
        p = tg.par[j]
        local = turn[j] if p is None else np.swapaxes(turn[p], 1, 2) @ turn[j]
        if np.abs(local - np.eye(3)).max() < 1e-5:
            continue
        q = np.array([rc.mat_quat(m) for m in local])
        q /= np.linalg.norm(q, axis=1, keepdims=True)
        for t in range(1, n):
            if q[t] @ q[t - 1] < 0:
                q[t] = -q[t]
        an['samplers'].append({'input': tin, 'output': rc.add_accessor(doc, binc, q, 'VEC4'), 'interpolation': 'LINEAR'})
        an['channels'].append({'sampler': len(an['samplers']) - 1, 'target': {'node': j, 'path': 'rotation'}})
    path = rig.rest_trans(tg.root) + move - rig.pos(tg.root)
    an['samplers'].append({'input': tin, 'output': rc.add_accessor(doc, binc, path, 'VEC3'), 'interpolation': 'LINEAR'})
    an['channels'].append({'sampler': len(an['samplers']) - 1, 'target': {'node': tg.root, 'path': 'translation'}})
    doc['animations'].append(an)


def retarget(model, folder, body_name, out, names=None, credit='Mesh2Motion (CC0 1.0)', prefix='', paces=None, stands=()):
    """write `out`: the model with the clips added, each named `prefix` + its name; returns {name: length, loops, speed}.
    `paces` {new name: (clip, pace)} adds a clip played slower or faster, its feet planted for that speed.
    `stands`: clips in which it only stands, on straighter legs than the clips' own"""
    body = BODIES[body_name]
    files, rest = load_body(folder, body)
    paces = paces or {}
    names = [n for n in names or files if n not in paces] + list(paces)
    origin = {n: paces.get(n, (n, 1.0)) for n in names}
    missing = [f for f, _ in origin.values() if f not in files]
    if missing:
        raise ValueError(f'no clip {", ".join(missing)} in {folder}; it has {", ".join(files)}')
    doc, binc = rc.read_glb(model)
    new = [prefix + n for n in names]
    if any(a.get('name') in new for a in doc.get('animations', [])):
        doc['animations'] = [a for a in doc['animations'] if a.get('name') not in new]
        binc = rc.compact(doc, binc)
    doc.setdefault('animations', [])
    tg = Target(doc, binc)
    info = doc.setdefault('extras', {}).setdefault('clips', {})
    report = {}
    for name in names:
        file, pace = origin[name]
        src, sbin = read_clip(files[file])
        anim = src['animations'][0]
        length = max(float(rc.accessor(src, sbin, s['input'])[-1, 0]) for s in anim['samplers'])
        clip, length, loops, _ = whole(lambda ts: play(src, sbin, anim, ts), length, body, rest, pace)
        if name in stands:
            clip = stand_tall(clip, body, rest)
        n = len(clip[body['hips']][1]) - 1
        turn, move, feet, speed = carry(tg, body, rest, clip, loops, not AFLOAT.search(name))
        add_clip(doc, binc, tg, prefix + name, turn, move)
        report[name] = {'length_s': round(n / FPS, 3), 'loops': loops, 'speed_mps': round(speed, 3)}
        info.setdefault('lengths_s', {})[prefix + name] = report[name]['length_s']
        info.setdefault('retargeted', {})[prefix + name] = dict(report[name], source=f'{body_name}/{files[file].name}', credit=credit, **({'pace': pace} if pace != 1 else {}))
    rc.write_glb(out, doc, binc)
    return report


def joint_names(doc):
    """the names of a GLB's skin joints (all its nodes when it has no skin)"""
    if doc.get('skins'):
        return {doc['nodes'][j].get('name', '') for j in doc['skins'][0]['joints']}
    return {n.get('name', '') for n in doc['nodes']}


def native_body(doc, folder):
    """which of Mesh2Motion's bodies this model's skeleton is (its joints, all its leg joints among them, are that body's
    rest pose's joints, as in a model made in Mesh2Motion or taken from its library), or None. Its clips then fit as they are and are not carried over"""
    ours, best = joint_names(doc), (0.0, None)
    for b in BODIES:
        f = Path(folder) / b / 'rest-pose.glb'
        if not f.is_file():
            continue
        theirs = joint_names(read_clip(f)[0])
        legs = {n.format(s=s) for c in BODIES[b]['legs'].values() for n in c for s in BODIES[b]['sides']} | {BODIES[b]['hips'], BODIES[b]['head']}
        if not legs <= ours:
            continue
        known = len(ours & theirs) / max(len(ours), 1)             # a model may leave out joints (fingers), never add its own
        if known >= 0.95 and len(ours & theirs) / max(len(theirs), 1) > best[0]:
            best = (len(ours & theirs) / max(len(theirs), 1), b)
    return best[1]


def _height_of(doc, binc, name):
    """(world height of a joint above the lowest joint, the world scale of its parent) in the pose the nodes rest in"""
    ts = np.zeros(1)
    pose = play(doc, binc, None, ts)
    floor = min(p[0, 1] for _, p in pose.values())
    par = {c: i for i, n in enumerate(doc['nodes']) for c in n.get('children', [])}
    i = next(k for k, n in enumerate(doc['nodes']) if n.get('name') == name)
    k = 1.0
    j = par.get(i)
    while j is not None:
        k *= float(np.mean(doc['nodes'][j].get('scale', [1, 1, 1])))
        j = par.get(j)
    return pose[name][1][0, 1] - floor, k


def turn_to_x(doc):
    """a Mesh2Motion model faces +Z, ours face +X: put the scene's top nodes under one node turned 90 degrees about +Y"""
    sc = doc['scenes'][doc.get('scene', 0)]
    doc['nodes'].append({'name': 'face_x', 'rotation': [0.0, math.sin(math.pi / 4), 0.0, math.cos(math.pi / 4)], 'children': list(sc['nodes'])})
    sc['nodes'] = [len(doc['nodes']) - 1]


def copy_clips(model, folder, body_name, out, names=None, credit='Mesh2Motion (CC0 1.0)', prefix=''):
    """write `out`: a model whose skeleton is Mesh2Motion's own (native_body) with that body's clips added as they are, each
    named `prefix` + its name; returns {name: length_s, loops, speed_mps}, as retarget does. Turns are copied joint by joint;
    the hips' path is scaled from the clips' legs to this model's, and no other joint moves, so a model built heavier or
    taller than the clips' own keeps its bones' lengths"""
    body = BODIES[body_name]
    files, rest = load_body(folder, body)
    names = list(names or files)
    missing = [n for n in names if n not in files]
    if missing:
        raise ValueError(f'no clip {", ".join(missing)} in {folder}; it has {", ".join(files)}')
    doc, binc = rc.read_glb(model)
    new = [prefix + n for n in names]
    if any(a.get('name') in new for a in doc.get('animations', [])):
        doc['animations'] = [a for a in doc['animations'] if a.get('name') not in new]
        binc = rc.compact(doc, binc)
    doc.setdefault('animations', [])
    by_name = {n.get('name'): i for i, n in enumerate(doc['nodes'])}
    rdoc, rbin = read_clip(Path(folder) / 'rest-pose.glb')
    hm, km = _height_of(doc, binc, body['hips'])
    hc, kc = _height_of(rdoc, rbin, body['hips'])
    size = hm / max(hc, 1e-9)                                      # the model against the clips' skeleton, in the world
    local = size * kc / km                                         # and in the hips' parent's own space
    h0 = np.array(doc['nodes'][by_name[body['hips']]].get('translation', [0, 0, 0]), float)
    r0 = None
    info = doc.setdefault('extras', {}).setdefault('clips', {})
    report = {}
    for name in names:
        src, sbin = read_clip(files[name])
        anim = src['animations'][0]
        sname = {i: n.get('name') for i, n in enumerate(src['nodes'])}
        if r0 is None:
            ri = next(i for i, n in sname.items() if n == body['hips'])
            r0 = np.array(src['nodes'][ri].get('translation', [0, 0, 0]), float)
        length = max(float(rc.accessor(src, sbin, s['input'])[-1, 0]) for s in anim['samplers'])
        an = {'name': prefix + name, 'samplers': [], 'channels': []}
        times = {}
        for ch in anim['channels']:
            j, path = by_name.get(sname.get(ch['target']['node'])), ch['target']['path']
            if j is None or path == 'scale' or (path == 'translation' and sname[ch['target']['node']] != body['hips']):
                continue
            smp = anim['samplers'][ch['sampler']]
            if smp['input'] not in times:
                times[smp['input']] = rc.add_accessor(doc, binc, rc.accessor(src, sbin, smp['input']).astype(float), 'SCALAR')
            v = rc.accessor(src, sbin, smp['output']).astype(float)
            if path == 'translation':
                v = h0 + local * (v - r0)
            how = smp.get('interpolation', 'LINEAR')
            an['samplers'].append({'input': times[smp['input']], 'output': rc.add_accessor(doc, binc, v, 'VEC4' if path == 'rotation' else 'VEC3'),
                                   'interpolation': how})
            an['channels'].append({'sampler': len(an['samplers']) - 1, 'target': {'node': j, 'path': path}})
        doc['animations'].append(an)
        clip, _, loops, _ = whole(lambda ts: play(src, sbin, anim, ts), length, body, rest)
        speed = 0.0
        if loops and not AFLOAT.search(name):
            feet = []
            for kind, chain in body['legs'].items():
                for sd in body['sides']:
                    fl = [n.format(s=sd) for n in body['floor'][kind]]
                    ch = [n.format(s=sd) for n in chain]
                    reach = sum(np.linalg.norm(rest[b][1][0] - rest[a][1][0]) for a, b in zip(ch, ch[1:]))
                    up = np.min([clip[n][1][:, 1] - rest[n][1][0, 1] for n in fl], 0)
                    feet.append({'goal': np.mean([clip[n][1] for n in fl], 0), 'up': np.maximum(up, 0), 'low': 0.035 * reach})
            speed = stride(feet, hc) * size
        report[name] = {'length_s': round(length, 3), 'loops': bool(loops), 'speed_mps': round(float(speed), 3)}
        info.setdefault('lengths_s', {})[prefix + name] = report[name]['length_s']
        info.setdefault('retargeted', {})[prefix + name] = dict(report[name], source=f'{body_name}/{files[name].name}', credit=credit, native=True)
    rc.write_glb(out, doc, binc)
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('model', nargs='?'); ap.add_argument('--from', dest='folder', required=True); ap.add_argument('--body', required=True, choices=sorted(BODIES))
    ap.add_argument('--out'); ap.add_argument('--clips', help='names, comma separated (default: every clip in the folder)')
    ap.add_argument('--list', action='store_true'); ap.add_argument('--report')
    a = ap.parse_args()
    if a.list:
        print(', '.join(load_body(a.folder, BODIES[a.body])[0]))
        return 0
    if not a.model or not a.out:
        ap.error('needs MODEL.glb and --out')
    r = retarget(a.model, a.folder, a.body, a.out, [re.sub('-', '_', c.strip()) for c in a.clips.split(',')] if a.clips else None)
    if a.report:
        Path(a.report).write_text(json.dumps(r, indent=1), encoding='utf-8')
    print(f'RETARGET {Path(a.out).name}: ' + ', '.join(f'{k} {v["length_s"]} s{" loops" if v["loops"] else ""}{" at " + str(v["speed_mps"]) + " m/s" if v["speed_mps"] else ""}' for k, v in r.items()))
    return 0


if __name__ == '__main__':
    sys.exit(main())
