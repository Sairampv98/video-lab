"""Props in a character's hands: the prop says where it is gripped and how it is carried, and the arms are posed to it.

    python -I tools/hold.py PERSON.glb PROP.glb --out OUT.glb --id box [--grip '{"at": "sides"}'] [--clips idle,walk]
                            [--stand idle] [--moves '[{"do": "pick_up"}]'] [--report R.json] [--show SHOW.glb]

The character gets one more bone for the prop, hold_<id>. Whatever is put on that bone (Godot: a BoneAttachment3D) is
carried. For every clip in --clips a second one is written, held_<id>__<clip>: the same movement, with the bone where the
prop is carried and the arms bent so that the hands stay on its grip points. The legs, back and head are not touched, so
this works on a clip from any source and with any style.

The grip, all of it optional ({} finds everything from the prop's size):
    hands   1 or 2. Default: 2 when it is too big for one hand
    side    r or l, the hand of a one-handed prop. Default r
    at      where it is held: top (a handle: it hangs), middle, low (a stick, a torch, a sword), sides (two hands), or a point
            [back to front, right to left, bottom to top], each 0 to 1 of the prop's size
    carry   low (the arm hangs, like a bucket), raised (held out in front, like a lantern), upright (in the fist, thumb
            up, like a torch; a long one leans outwards, clear of the face), front (two hands before the belly)
With two hands, sides and front mean flat hands on both sides (a box); top, middle, low and upright mean two fists on one
handle (a big sword, a pole): `side` has it, the other hand helps.

    python -I tools/hold.py check OUT.glb PROP.glb R.json       how well the hands stay on it, and whether it cuts into the body

--moves makes the clips in which the prop changes place, each with the prop's path in the character's own space:
    pick_up   from where it stands (up_m: how high that is, 0 is the ground) into the hands
    put_down  the other way
    give      held out to somebody in front (up_m: how high the hands are); take is the same moment seen by the one who gets it
    throw     along with a clip that throws (clip: its name): the prop goes with the hand and is let go at its fastest.
              Without a clip a prop held at its sides is pushed off from the chest with both hands
The report says for each: the clip, its length, when the prop changes hands (switch_s) and where it is then, as
[forward, to the left, up] from the character: its middle at the bottom (middle) and its own origin (rest, rest_yaw).
tools/handling.py puts these into the scenes of a video script.

Only numpy. Needs a sheet3d person: arm_1, arm_2, hand and leg_1, leg_2, leg_3 joints that rest unturned.
"""
import argparse, copy, json, math, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clip_check as CC
import rig_clips as rc

FPS = 30
X, Y, Z = np.eye(3)
OUT = {'r': Z, 'l': -Z}                                     # away from the body on each side
CARRY = ('low', 'raised', 'upright', 'front')
SPOTS = ('top', 'middle', 'low', 'sides')
THROW = 'overhandthrow'                                     # the throw of one hand: Mesh2Motion's (CC0), read as a motion script
MOVES = ('pick_up', 'put_down', 'give', 'take', 'throw')
FLAT = {'index': (8, 10, 6), 'middle': (8, 10, 6), 'ring': (8, 12, 6), 'pinky': (10, 12, 6), 'thumb': (2, 4, 4)}
FIST = {'index': (62, 82, 48), 'middle': (66, 84, 48), 'ring': (68, 84, 48), 'pinky': (70, 84, 48), 'thumb': (18, 30, 25)}
FLAT['extra'], FIST['extra'] = FLAT['pinky'], FIST['pinky']   # a sixth finger (hand_mesh.py, batch 79)


# ---------------------------------------------------------------- small maths, one row per frame
def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def dot(a, b):
    return (a * b).sum(-1, keepdims=True)


def square_to(v, n):
    """v without its part along n, as a unit vector"""
    return unit(v - dot(v, n) * n)


def frame(a, b):
    """rotation whose columns are a, b (made square to a) and a x b"""
    a = unit(a)
    b = square_to(b, a)
    return np.stack([a, b, np.cross(a, b)], -1)


def turn(axis, deg):
    """rotation matrices about an axis, one per angle"""
    a = np.radians(np.asarray(deg, float))[..., None, None]
    x, y, z = unit(np.asarray(axis, float))
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(a) * k + (1 - np.cos(a)) * (k @ k)


def along(axis, deg):
    """rotation matrices about one axis per frame"""
    a, s = np.radians(deg)[:, None, None], unit(axis)
    k = np.zeros((len(s), 3, 3))
    k[:, 0, 1], k[:, 0, 2], k[:, 1, 0], k[:, 1, 2], k[:, 2, 0], k[:, 2, 1] = -s[:, 2], s[:, 1], s[:, 2], -s[:, 0], -s[:, 1], s[:, 0]
    return np.eye(3) + np.sin(a) * k + (1 - np.cos(a)) * (k @ k)


def mix(A, B, w):
    """from rotation A to B by the share w of the turn between them"""
    D = np.swapaxes(A, 1, 2) @ B
    ang = np.arccos(np.clip((np.trace(D, axis1=1, axis2=2) - 1) / 2, -1, 1))
    ax = np.stack([D[:, 2, 1] - D[:, 1, 2], D[:, 0, 2] - D[:, 2, 0], D[:, 1, 0] - D[:, 0, 1]], 1)
    return A @ along(np.where(np.linalg.norm(ax, axis=1, keepdims=True) < 1e-7, Y, ax), np.degrees(ang) * w)


def ease(t, a, b):
    """0 before a, 1 after b, starting and stopping softly"""
    u = np.clip((t - a) / max(b - a, 1e-6), 0, 1)
    return u ** 3 * (10 - 15 * u + 6 * u * u)


def two_bone(S, T, la, lb, pole):
    """middle joint, end and hinge axis of a limb from S towards T, its middle joint pointing at `pole`"""
    d = T - S
    L = np.linalg.norm(d, axis=1, keepdims=True)
    line = d / np.maximum(L, 1e-9)
    L = np.clip(L, abs(la - lb) + 1e-4, 0.998 * (la + lb))
    e = square_to(np.broadcast_to(pole, d.shape), line)
    x = (la * la - lb * lb + L * L) / (2 * L)
    return S + line * x + e * np.sqrt(np.maximum(la * la - x * x, 0)), S + line * L, np.cross(e, line)


# ---------------------------------------------------------------- the prop
class Prop:
    def __init__(self, path):
        doc, binc = rc.read_glb(path)
        rig, pts = rc.Rig(doc), []
        for i, n in enumerate(doc['nodes']):
            for p in doc['meshes'][n['mesh']]['primitives'] if 'mesh' in n else []:
                v = rc.accessor(doc, binc, p['attributes']['POSITION'])
                pts.append(v @ rig.world[i][:3, :3].T + rig.world[i][:3, 3])
        if not pts:
            raise ValueError(f'{path}: no mesh in it')
        P = np.concatenate(pts)
        self.path, self.lo, self.hi = path, P.min(0), P.max(0)
        self.size = self.hi - self.lo                           # front to back, height, side to side

    def point(self, f):
        """a point given as shares [back to front, right to left, bottom to top] of the prop's box, in its own space"""
        return self.lo + self.size * np.array([f[0], f[2], 1 - f[1]])


def problem(grip):
    """what is wrong with a grip in a script, or None"""
    if not isinstance(grip, dict):
        return 'grip must be like {"at": "top", "carry": "raised"}; {} finds it from the size'
    for k, ok in (('hands', (1, 2)), ('side', ('r', 'l')), ('carry', CARRY)):
        if k in grip and grip[k] not in ok:
            return f'grip.{k} must be one of {", ".join(map(str, ok))}'
    at = grip.get('at')
    point = isinstance(at, list) and len(at) == 3 and all(isinstance(v, (int, float)) and 0 <= v <= 1 for v in at)
    if at is not None and at not in SPOTS and not point:
        return f'grip.at must be one of {", ".join(SPOTS)}, or three shares of its size from 0 to 1'
    odd = set(grip) - {'hands', 'side', 'at', 'carry'}
    if odd:
        return f'grip has no "{sorted(odd)[0]}"; it has hands, side, at and carry'
    if grip.get('hands') == 1 and (at == 'sides' or grip.get('carry') == 'front'):
        return 'grip: the sides and carrying in front need two hands'
    if grip.get('hands') == 2 and grip.get('carry') in ('low', 'raised'):
        return 'grip: two hands carry a prop in front (at its sides) or upright (by its handle)'
    if (at == 'sides' and grip.get('carry', 'front') != 'front') or (at in ('top', 'middle', 'low') and grip.get('carry') == 'front'):
        return 'grip: "front" is for a prop held at its sides, "upright" for one held by its handle'
    return None


def settle(grip, size, tall):
    """the grip with everything it leaves out filled in for a prop of this size and a person this tall"""
    g = dict(grip or {})
    two = g.get('at') == 'sides' or g.get('carry') == 'front'
    one = g.get('at') in ('top', 'middle', 'low') or g.get('carry') in ('low', 'raised', 'upright') or 'side' in g
    long = size[1] > 2.5 * max(size[0], size[2])                # a sword or a torch has its handle at the bottom
    g.setdefault('hands', 2 if two else 1 if one else 2 if min(size[0], size[2]) > 0.09 * tall else 1)
    if g['hands'] == 2 and not (one or (long and not two)):
        g.setdefault('at', 'sides'); g['carry'] = 'front'
    elif g['hands'] == 2:
        g.setdefault('side', 'r'); g.setdefault('at', 'low' if long else 'middle'); g['carry'] = 'upright'
    else:
        g.setdefault('side', 'r')
        g.setdefault('at', 'top' if g.get('carry') in ('low', 'raised') else 'low' if long else 'middle')
        g.setdefault('carry', 'low' if g['at'] == 'top' else 'upright')
    return g


# ---------------------------------------------------------------- the person
class Holder:
    def __init__(self, glb, prop, pid, grip, keep=False):
        self.body = b = CC.Body(glb)
        self.doc, self.bin, self.rig = b.doc, b.bin, b.rig
        self.prop, self.pid, self.bone = prop, pid, f'hold_{pid}'
        idx = self.rig.idx
        need = [f'{n}_{s}' for s in 'lr' for n in ('arm_1', 'arm_2', 'hand', 'leg_1', 'leg_2', 'leg_3')] + ['spine_1', 'spine_2']
        if any(idx(n) is None for n in need):
            raise ValueError('it has no person\'s arms and legs, so it cannot hold anything')
        self.H, self.floor = self.rig.height, self.rig.floor
        self.grip = settle(grip, prop.size, self.H)
        self.flat = self.grip['carry'] == 'front'               # flat hands on its sides, not fists round a handle
        s = self.grip.get('side', 'r')
        self.sides = ['r', 'l'] if self.flat else [s, 'lr'['rl'.index(s)]][:self.grip['hands']]      # the first one has it
        self.tilt = np.eye(3)
        self.chest, self.root = idx('spine_2'), idx('spine_1')
        hands = rc.find_hands(self.rig)
        self.fingers = {s: h['chains'] for s, h in hands.items()}
        # palms: the way the fingers point, the way the palm looks, and where a flat thing or a stick touches it
        self.hand = {}
        for s in 'lr':
            h = idx(f'hand_{s}')
            P = lambda n: self.rig.pos(idx(f'{n}_{s}')) if idx(f'{n}_{s}') is not None else None
            tip = P('middle_1') if P('middle_1') is not None else P('grip')
            f = unit(tip - self.rig.pos(h)) if tip is not None else unit(self.rig.pos(h) - P('arm_2'))
            n = square_to(np.cross(f, X) * (-1 if s == 'r' else 1), f)
            if s in hands:
                n = square_to(hands[s]['palm'], f)
            mid = (P('grip') if P('grip') is not None else tip if tip is not None else self.rig.pos(h) + 0.035 * self.H * f) - self.rig.pos(h)
            mine = b.share([h]) > 0.6
            thick = float(np.percentile((b.P[mine] - self.rig.pos(h) - mid) @ n, 97)) if mine.any() else 0.012 * self.H
            self.hand[s] = {'frame': frame(f, n), 'flat': mid + max(thick, 0.004 * self.H) * n, 'fist': self.crook(s, mid, n)}
        self.ready(keep)

    def crook(self, s, mid, n):
        """the middle of the closed fist, from the wrist"""
        js = [j for j, _ in (self.fingers.get(s) or {}).get('middle', [])]
        if len(js) < 3:
            return mid + 0.02 * self.H * n
        o, R, p, pts = self.rig.pos(self.rig.idx(f'hand_{s}')), np.eye(3), None, []
        for (j, ax), a in zip(self.fingers[s]['middle'], FIST['middle']):
            p = self.rig.pos(j) if p is None else p + R @ (self.rig.pos(j) - last)
            last = self.rig.pos(j)
            R = R @ turn(ax, a)
            pts.append(p)
        return np.mean([*pts, mid + o], 0) - o + 0.004 * self.H * n

    def ready(self, keep=False):
        """the prop's bone in the skeleton, and nothing left of an earlier run. It hangs from the hand that has the prop, or
        from the chest for two flat hands: while a player blends one clip into the next the prop then goes along with them"""
        d = self.doc
        d['animations'] = [a for a in d.get('animations', []) if keep or not str(a.get('name')).startswith(f'held_{self.pid}__')]
        self.anims = {a['name']: a for a in d['animations']}
        self.node = self.rig.idx(self.bone)
        self.under = self.chest if self.flat else self.rig.idx(f'hand_{self.sides[0]}')
        at = self.rig.pos(self.chest) + 0.2 * self.H * X if self.node is None else self.rig.pos(self.node)
        if self.node is None:
            self.node, skin = len(d['nodes']), d['skins'][0]
            d['nodes'].append({'name': self.bone})
            inv = rc.accessor(d, self.bin, skin['inverseBindMatrices']).astype(float).reshape(-1, 4, 4)
            m = np.eye(4); m[3, :3] = -at                       # glTF keeps matrices by columns
            skin['joints'].append(self.node)
            skin['inverseBindMatrices'] = rc.add_accessor(d, self.bin, np.concatenate([inv, m[None]]).reshape(-1, 16), 'MAT4')
        if not keep:
            for n in d['nodes']:
                if self.node in n.get('children', []):
                    n['children'] = [i for i in n['children'] if i != self.node]
                    if not n['children']:
                        del n['children']
            d['nodes'][self.under].setdefault('children', []).append(self.node)
            d['nodes'][self.node]['translation'] = [float(v) for v in at - self.rig.pos(self.under)]

    # ------------------------------------------------ reading a clip
    def clip(self, name):
        """(times, {node: (frames, 4, 4)}, does it repeat) of a clip"""
        an = self.anims[name]
        L = max(float(rc.accessor(self.doc, self.bin, s['input'])[-1, 0]) for s in an['samplers'])
        ts = np.arange(max(2, int(round(L * FPS)) + 1)) / FPS
        W = self.body.worlds(an, np.minimum(ts, L))
        gap = max(np.abs(W[j][0, :3, :3] - W[j][-1, :3, :3]).max() for j in self.body.joints)
        return ts, W, gap < 0.05

    # ------------------------------------------------ how it is carried
    def front(self, clips, lo, hi, half):
        """how far the body, without its arms, comes forward between two heights in these clips"""
        b = self.body
        arms = {j for g, js in b.groups().items() if g.startswith('arm') for j in js}
        arms |= {self.rig.idx(f'clavicle_{s}') for s in 'lr'}
        v = np.nonzero(b.share(arms) < 0.4)[0][::7]
        far = 0.0
        for _, W, _ in clips:
            some = {k: m[::5] for k, m in W.items()}
            V = b.skin(some, v)
            c = some[self.chest][:, :3, 3]
            hit = (V[..., 1] > lo) & (V[..., 1] < hi) & (np.abs(V[..., 2] - c[:, None, 2]) < half)
            if hit.any():
                far = max(far, float((V[..., 0] - c[:, None, 0])[hit].max()))
        return far

    def place(self, clips):
        """where the prop is carried: its own origin from the chest, and what a one-handed one needs from the shoulder"""
        r, pr, H = self.rig, self.prop, self.H
        s = self.sides[0]
        S, C = r.pos(r.idx(f'arm_1_{s}')), r.pos(self.chest)
        self.la = {k: float(np.linalg.norm(r.pos(r.idx(f'arm_2_{k}')) - r.pos(r.idx(f'arm_1_{k}')))) for k in 'lr'}
        self.lb = {k: float(np.linalg.norm(r.pos(r.idx(f'hand_{k}')) - r.pos(r.idx(f'arm_2_{k}')))) for k in 'lr'}
        arm = self.la[s] + self.lb[s]
        g, how = self.grip, self.grip['carry']
        self.warn = []
        if how == 'front':
            up = 0.5 if g['at'] == 'sides' else g['at'][2]
            if g['at'] == 'sides':
                up = min(0.5, max(0.45, 0.05 * H / max(pr.size[1], 1e-6)))
            x = 0.35 if g['at'] == 'sides' else g['at'][0]
            self.holds = {k: pr.point([x, 0.0 if k == 'r' else 1.0, up]) for k in 'lr'}
            y = S[1] - 0.80 * self.la[s] - 0.02 * H             # the hands at about the height of the bent elbows
            base = y - (self.holds['r'][1] - pr.lo[1])
            deep = self.front(clips, base, base + pr.size[1], pr.size[2] / 2) + 0.012 * H
            at = np.array([C[0] + deep - pr.lo[0], base - pr.lo[1], C[2] - (pr.lo[2] + pr.hi[2]) / 2])
            reach = max(np.linalg.norm(at + self.holds[k] - r.pos(r.idx(f'arm_1_{k}'))) for k in 'lr') - 0.06 * H
            if reach > 0.98 * arm:
                self.warn.append(f'it is too big for these arms ({100 * reach / arm:.0f}% of their reach), so the hands do not get to its sides')
            self.carry = at - C
            return
        low = min(0.5, max(0.12, 0.035 * self.H / max(self.prop.size[1], 1e-6)))     # the fist is all on it
        up = {'top': 1.0, 'middle': 0.5, 'low': low}.get(g['at']) if not isinstance(g['at'], list) else None
        self.holds = {s: pr.point([0.5, 0.5, up] if up is not None else g['at'])}
        # the wrist from the shoulder, in shares of the arm: forward, up, out
        f, u, o = {'low': (0.05, -0.97, 0.16), 'raised': (0.74, -0.36, 0.16), 'upright': (0.62, -0.62, 0.14)}[how]
        if len(self.sides) == 2:                                # the other fist is on the same handle, a hand's width away
            far = (0.18 if g['at'] == 'middle' else 0.075) * H
            y = self.holds[s][1]
            first, second = (y + far, y) if y - pr.lo[1] < far else (y, y - far)
            if g['at'] == 'middle':
                first, second = y - far / 2, y + far / 2
            self.holds = {s: self.holds[s] * [1, 0, 1] + first * Y, self.sides[1]: self.holds[s] * [1, 0, 1] + second * Y}
            f, u, o = 0.66, -0.55, -0.22
        if how == 'upright':                                    # what goes up past the face leans outwards and forward
            over = float(np.clip(((pr.hi[1] - self.holds[s][1]) / H - 0.14) / 0.16, 0, 1))
            f, u, o = f - 0.10 * over, u - 0.14 * over, o + 0.16 * over
            self.tilt = turn(X, 30 * over * OUT[s][2]) @ turn(Z, -16 * over)
        self.wrist = arm * (f * X + u * Y + o * OUT[s])
        if how == 'low':                                        # beside the leg, not in it
            wide = pr.size[2] / 2 + 0.075 * H
            now = abs(S[2] + self.wrist[2])
            hips = abs(r.pos(r.idx(f'leg_1_{s}'))[2])
            self.wrist = self.wrist + OUT[s] * float(np.clip(hips + wide - now, 0, 0.45 * arm))

    def palm(self, s, yaw=None):
        """the hand's turn while it holds: which way the fingers point and the palm looks"""
        how = self.grip['carry']
        f, n = {'front': (X - 0.35 * Y, -OUT[s]), 'low': (-Y, -OUT[s]), 'raised': (X + 0.15 * Y, -Y - 0.25 * OUT[s]),
                'upright': (X - 0.1 * Y - 0.25 * OUT[s], -OUT[s])}[how]
        return frame(f, n) @ self.hand[s]['frame'].T

    def wrists(self, s, at, Rp, level, S, pole):
        """(wrist places, hand turns) that hold the prop there. The hand turns about what it holds, in line with the arm:
        flat on a box's side it points down when the box is low, and a fist goes round its handle"""
        how = self.grip['carry']
        axis = {'front': -OUT[s], 'low': X, 'raised': Z, 'upright': Y}[how]
        base, point = self.palm(s), self.hand[s]['frame'][:, 0]
        f0 = square_to(base @ point, axis)
        grip = at + (Rp @ self.holds[s])
        R = level @ base
        for i in range(12 if how == 'low' else 4):
            aim = grip - (R @ self.spot(s))
            E, T, _ = two_bone(S, aim, self.la[s], self.lb[s], pole)
            v = square_to(np.einsum('tji,tj->ti', level, T - E), axis)
            a = np.degrees(np.arctan2(np.cross(f0, v) @ axis, v @ f0))
            was, R = R, level @ turn(axis, 0.8 * np.clip(a, -115, 115)) @ base
            if how == 'low':                                # a wrist folds only so far: past that the fist tips towards the forearm
                p, arm = unit(R @ point), unit(T - E)
                fold, ax = np.degrees(np.arccos(np.clip(dot(p, arm)[:, 0], -1, 1))), np.cross(p, arm)
                R = along(np.where(np.linalg.norm(ax, axis=1, keepdims=True) < 1e-7, Y, ax), np.clip(fold - 50, 0, 75)) @ R
                R = mix(was, R, np.full(len(R), 0.5)) if i else R      # half way each time, or it swings to and fro and never settles
        return grip - (R @ self.spot(s)), R

    def spot(self, s):
        """where in the hand, from the wrist, the prop's grip point lies"""
        return self.hand[s]['flat' if self.flat else 'fist']

    def level(self, Rp):
        """the turns the hands go by: a fist round an upright handle leans with it, else only the way the prop faces"""
        return Rp if self.grip['carry'] == 'upright' else turn(Y, np.degrees(np.unwrap(np.arctan2(-Rp[:, 2, 0], Rp[:, 0, 0]))))

    def heading(self, W, loops):
        """how far the chest is turned about the upright axis in each frame, in degrees, a little steadier than it is"""
        x, z = W[self.chest][:, :3, 0], W[self.chest][:, :3, 2]
        ahead, across = x[:, [0, 2]], np.stack([z[:, 2], -z[:, 0]], 1)      # seen from above: where it looks, and the same told from its side
        # bent far over, it looks at the ground and then behind itself, so there its side tells the way; lying on its side, the other way round
        looks = np.maximum(ease(dot(ahead, across), 0.3, 0.7), 1 - ease(np.linalg.norm(across, axis=1, keepdims=True), 0.1, 0.4))
        way = looks * unit(ahead) + (1 - looks) * unit(across)
        return steady(np.degrees(np.unwrap(np.arctan2(-way[:, 1], way[:, 0]))), 0.10, loops)

    def carried(self, W, loops):
        """the prop's path while it is carried in a clip: (places, turns)"""
        yaw = self.heading(W, loops)
        R = turn(Y, yaw)
        if self.grip['carry'] == 'front':
            c = steady(W[self.chest][:, :3, 3], 0.05, loops)
            lean = np.degrees(np.arcsin(np.clip(-W[self.chest][:, 0, 1], -1, 1)))
            return c + (R @ self.carry), R @ turn(Z, 0.25 * steady(lean, 0.1, loops))
        s = self.sides[0]
        sh = steady(W[self.rig.idx(f'arm_1_{s}')][:, :3, 3], 0.05, loops)
        hand = sh + (R @ self.wrist)
        if self.grip['carry'] == 'low':                         # the arm keeps a part of its own swing
            own = W[self.rig.idx(f'hand_{s}')][:, :3, 3] - W[self.rig.idx(f'arm_1_{s}')][:, :3, 3]
            swing = np.einsum('tji,tj->ti', R, own)
            swing = (swing - swing.mean(0)) * np.array([0.35, 0.0, 0.0])
            hand = hand + np.einsum('tij,tj->ti', R, np.clip(swing, -0.1 * self.H, 0.1 * self.H))
        at = hand + (R @ self.tilt @ self.palm(s) @ self.spot(s))
        Rp = R @ self.hang(at, R, loops) if self.grip['at'] == 'top' and len(self.sides) == 1 else R @ self.tilt
        at = self.around(W, at - (Rp @ self.holds[s]), Rp, np.ones(len(at)), loops, 0.1 * self.H)
        if len(self.sides) == 2:
            at = self.within(W, at, Rp, np.ones(len(at)))
        # in a crouch it does not hang into the ground
        lowest = at[:, 1] + (np.einsum('tij,cj->tci', Rp, self.corners())[:, :, 1]).min(1)
        return at + np.maximum(0, self.floor + 0.004 * self.H - lowest)[:, None] * Y, Rp

    def corners(self):
        lo, hi = self.prop.lo, self.prop.hi
        return np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])

    def hang(self, at, R, loops):
        """a prop held by its top swings below the hand: small tilts, forward and sideways, from how the hand speeds up"""
        n = len(at)
        if n < 8:
            return np.broadcast_to(np.eye(3), (n, 3, 3))
        long = max(0.55 * self.prop.size[1], 0.03 * self.H)
        if loops:
            acc = (np.roll(at[:-1], -1, 0) - 2 * at[:-1] + np.roll(at[:-1], 1, 0)) * FPS ** 2
        else:
            acc = np.zeros((n, 3)); acc[1:-1] = (at[2:] - 2 * at[1:-1] + at[:-2]) * FPS ** 2
        acc = np.einsum('tji,tj->ti', R[:len(acc)], steady(acc, 0.08, False, wrap=loops))
        w = math.sqrt(9.81 / long) if self.H > 0.5 else math.sqrt(9.81 / (long * 1.7 / self.H))
        a, v, out, sub = np.zeros(2), np.zeros(2), np.zeros((len(acc), 2)), 8
        for lap in range(6 if loops else 1):                    # a clip that repeats is run until the swing repeats too
            for i in range(len(acc)):
                for _ in range(sub):
                    v += (-w * w * a - 2 * 0.25 * w * v - acc[i][[0, 2]] / long) / (FPS * sub)
                    a += v / (FPS * sub)
                out[i] = a
        out = np.clip(np.degrees(out), -14, 14)
        if loops:
            out = np.concatenate([out, out[:1]])
        return turn(Z, out[:, 0]) @ turn(X, -out[:, 1])

    # ------------------------------------------------ the arms
    def arms(self, W, at, Rp, share=None, sides=None):
        """turns {node: (frames, 3, 3)} that bring the hands onto the prop at `at`, `Rp`. `share` (0 to 1 per frame) goes
        from the clip's own arms to that"""
        out, n = {}, len(at)
        share = np.ones(n) if share is None else share
        idx, pos = self.rig.idx, self.rig.pos
        for s in sides or self.sides:
            c, a1, a2, h = (idx(f'{b}_{s}') for b in ('clavicle', 'arm_1', 'arm_2', 'hand'))
            level = self.level(Rp)
            chest = turn(Y, self.heading(W, False))
            pole = chest @ (-0.45 * X - 0.8 * Y + (0.55 if self.grip['carry'] == 'front' else 0.35) * OUT[s])
            aim, Rh = self.wrists(s, at, Rp, level, W[a1][:, :3, 3], pole)
            own = W[h][:, :3, 3]
            side = OUT[s] if self.grip['carry'] == 'front' else np.zeros(3)
            w = share[:, None]
            # on its way the hand goes a little round, so that it comes to a side from the outside
            goal = own + (aim - own) * w + (level @ (side * 0.07 * self.H)) * (4 * w * (1 - w))
            Rh = mix(W[h][:, :3, :3], Rh, share)
            S = W[a1][:, :3, 3].copy()
            la, lb = self.la[s], self.lb[s]
            if c is not None:                                   # the shoulder helps when the arm is nearly straight
                C = W[c][:, :3, 3]
                far = np.linalg.norm(goal - S, axis=1) / (la + lb)
                k = 22 * np.clip((far - 0.90) / 0.14, 0, 1) * np.clip(share * 1.5, 0, 1)
                ax = np.cross(S - C, goal - C)
                G = along(np.where(np.linalg.norm(ax, axis=1, keepdims=True) < 1e-7, Y, ax), k)
                S = C + np.einsum('tij,tj->ti', G, S - C)
                out[c] = G @ W[c][:, :3, :3]
            mine = W[a2][:, :3, 3] - (W[a1][:, :3, 3] + own) / 2  # where the clip itself has the elbow
            pole = unit(mine + 0.02 * self.H * pole) * (1 - w) + pole * w
            E, T, hinge = two_bone(S, goal, la, lb, pole)
            u, f = pos(a2) - pos(a1), pos(h) - pos(a2)
            up = frame(E - S, hinge) @ frame(u, np.cross(unit(u), X)).T
            fo = frame(T - E, hinge) @ frame(f, np.cross(unit(u), X)).T
            # half of the hand's turn about the forearm is made by the forearm, as the two bones in it do
            v = T - E
            rel = np.swapaxes(fo, 1, 2) @ Rh
            t = unit(f)
            q = np.array([rc.mat_quat(m) for m in rel])
            twist = 2 * np.degrees(np.arctan2(q[:, :3] @ t, q[:, 3]))
            twist = (twist + 180) % 360 - 180
            fo = along(v, 0.55 * np.clip(twist, -110, 110)) @ fo
            for j, R in ((a1, up), (a2, fo), (h, Rh)):
                out[j] = mix(W[j][:, :3, :3], R, np.clip(share * 6, 0, 1)) if share.min() < 1 / 6 and j != h else R
        return out

    def curl(self, W, share, sides=None):
        """the fingers' own turns (local) round the prop"""
        out = {}
        table = FLAT if self.grip['carry'] == 'front' else FIST
        for s in sides or self.sides:
            for f, chain in (self.fingers.get(s) or {}).items():
                for (j, ax), a in zip(chain, table[f]):
                    p = self.rig.parent[j]
                    now = np.swapaxes(W[p][:, :3, :3], 1, 2) @ W[j][:, :3, :3]
                    out[j] = mix(now, np.broadcast_to(turn(ax, a), now.shape), share)
        return out

    # ------------------------------------------------ writing clips
    def write(self, name, ts, W, turns, local, at, Rp, base=None):
        """add a clip: `base` (an animation) with the arms, fingers and the prop's bone replaced, or every joint of W"""
        d, b = self.doc, self.bin
        tin = rc.add_accessor(d, b, ts, 'SCALAR')
        an = {'name': f'held_{self.pid}__{name}', 'samplers': [], 'channels': []}
        full = {j: turns.get(j, W[j][:, :3, :3]) for j in self.body.order}
        put = set(turns) | set(local)
        for ch in (base or {}).get('channels', []):
            t = ch['target']
            if not (t['node'] in put and t['path'] == 'rotation') and t['node'] != self.node:
                an['samplers'].append(dict(base['samplers'][ch['sampler']]))
                an['channels'].append({'sampler': len(an['samplers']) - 1, 'target': dict(t)})

        def add(node, path, v):
            an['samplers'].append({'input': tin, 'output': rc.add_accessor(d, b, v, 'VEC4' if path == 'rotation' else 'VEC3'), 'interpolation': 'LINEAR'})
            an['channels'].append({'sampler': len(an['samplers']) - 1, 'target': {'node': node, 'path': path}})

        def quats(R):
            q = np.array([rc.mat_quat(m) for m in R])
            q /= np.linalg.norm(q, axis=1, keepdims=True)
            flip = np.cumprod(np.where((q[1:] * q[:-1]).sum(1) < 0, -1, 1))
            return np.concatenate([q[:1], q[1:] * flip[:, None]])

        for j in (put if base else [j for j in self.body.order if j in self.body.joints or j in put]):
            up = self.rig.parent.get(j)
            R = local[j] if j in local else full[j] if up is None else np.swapaxes(full[up], 1, 2) @ full[j]
            add(j, 'rotation', quats(R))
        if not base:
            p = self.rig.parent.get(self.root)
            add(self.root, 'translation', W[self.root][:, :3, 3] - (0 if p is None else self.rig.pos(p)))
        # the prop as seen from the joint it hangs from, where this clip has that joint
        way = [self.under]
        while way[-1] != self.chest:
            way.append(self.rig.parent[way[-1]])
        way = way[::-1]
        p = W[way[0]][:, :3, 3]
        for i, j in zip(way, way[1:]):
            p = p + np.einsum('tij,tkj,tk->ti', full[i], W[i][:, :3, :3], W[j][:, :3, 3] - W[i][:, :3, 3])
        back = np.swapaxes(full[self.under], 1, 2)
        add(self.node, 'translation', np.einsum('tij,tj->ti', back, at - p))
        add(self.node, 'rotation', quats(back @ Rp))
        d['animations'].append(an)
        return an['name']

    def hold(self, name):
        """the clip again, with the prop carried in it"""
        ts, W, loops = self.clip(name)
        at, Rp = self.carried(W, loops)
        if loops:
            at[-1], Rp = at[0], np.concatenate([Rp[:-1], Rp[:1]])
        one = np.ones(len(ts))
        return self.write(name, ts, W, self.arms(W, at, Rp), self.curl(W, one), at, Rp, self.anims[name])

    # ------------------------------------------------ the body bending to it
    def bend(self, W0, s, twist=0.0):
        """a standing pose (one frame per entry of s) crouched by s, 0 to 1: the feet stay, the back leans, the knees go
        forward and out; without its arms. twist: how far the back has turned about the upright axis at s = 1, in degrees"""
        n, idx, pos = len(s), self.rig.idx, self.rig.pos
        W = {j: np.repeat(m[:1], n, 0).copy() for j, m in W0.items()}
        leg = np.linalg.norm(pos(idx('leg_1_r')) - pos(idx('leg_2_r'))) + np.linalg.norm(pos(idx('leg_2_r')) - pos(idx('leg_3_r')))
        s = s[:, None]
        move = leg * (-0.72 * Y * s ** 1.3 - 0.34 * X * np.sin(np.pi / 2 * s))
        lean = {self.root: 54 * s[:, 0], self.chest: 38 * s[:, 0]}
        for j in (idx('neck'), idx('head')):
            if j is not None:
                lean[j] = -14 * s[:, 0]
        done = {}
        for j in self.body.order:
            p = self.rig.parent.get(j)
            if j == self.root:
                W[j][:, :3, 3] += move
            elif p in done:
                L = np.linalg.inv(W0[p][:1]) @ W0[j][:1]
                W[j] = W[p] @ L
            else:
                continue
            if j in lean:
                W[j][:, :3, :3] = turn(Z, -lean[j]) @ W[j][:, :3, :3]
            if twist and j in (self.root, self.chest):
                W[j][:, :3, :3] = turn(Y, (0.3 if j == self.root else 0.7) * twist * s[:, 0]) @ W[j][:, :3, :3]
            done[j] = True
        for k in 'lr':
            a, b, c = (idx(f'leg_{i}_{k}') for i in (1, 2, 3))
            S, T = W[a][:, :3, 3], np.repeat(W0[c][:1, :3, 3], n, 0)
            own = W0[b][0, :3, 3] - (W0[a][0, :3, 3] + W0[c][0, :3, 3]) / 2
            pole = unit(own + 0.004 * self.H * X) * (1 - np.minimum(1, 3 * s)) + (X + 0.55 * OUT[k]) * np.minimum(1, 3 * s)
            u, f = pos(b) - pos(a), pos(c) - pos(b)
            E, _, hinge = two_bone(S, T, np.linalg.norm(u), np.linalg.norm(f), pole)
            hx = np.cross(unit(u), -X)
            new = {a: frame(E - S, hinge) @ frame(u, hx).T, b: frame(T - E, hinge) @ frame(f, hx).T}
            keep = np.minimum(1, 8 * s[:, 0])                   # upright it is the clip's own leg
            for j, P in ((a, S), (b, E)):
                W[j][:, :3, :3] = mix(np.repeat(W0[j][:1, :3, :3], n, 0), new[j], keep)
                W[j][:, :3, 3] = P
            W[c][:, :3, :3], W[c][:, :3, 3] = W0[c][:1, :3, :3], T
            for j in self.body.order:                           # toes and whatever else hangs on the leg
                p = self.rig.parent.get(j)
                if p in (a, b, c) and j not in (a, b, c):
                    W[j] = W[p] @ (np.linalg.inv(W0[p][:1]) @ W0[j][:1])
        return W

    def before_toes(self, W0, R1):
        """how far in front a prop turned by R1 has its middle when it stands right before the toes"""
        pr, H = self.prop, self.H
        v = np.nonzero(self.body.share([j for s in 'lr' for j in self.body.under(self.rig.idx(f'leg_3_{s}'))]) > 0.5)[0]
        P = self.body.skin({k: m[:1] for k, m in W0.items()}, v)[0]
        deep = float(np.abs(R1 @ np.diag([pr.size[0], 0, pr.size[2]]) / 2)[0].sum())
        plain = float(P[:, 0].max()) + 0.025 * H + deep
        if deep < 0.51 * pr.size[0]:
            return plain
        # it stands at an angle: one foot may be beside its corner
        c = np.array([R1 @ [x * pr.size[0] / 2, 0, z * pr.size[2] / 2] for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))])
        edge = np.concatenate([a + (b - a) * np.linspace(0, 1, 60)[:, None] for a, b in zip(c, c[1:])])
        near = [x - edge[np.abs(edge[:, 2] - z) < 0.02 * H, 0].min() for x, _, z in P if (np.abs(edge[:, 2] - z) < 0.02 * H).any()]
        return max(max(near, default=plain) + 0.02 * H, plain - 0.5 * (deep - 0.5 * pr.size[0]) - 0.02 * H)

    def change(self, stand, do, up=0.0, yaw=0.0):
        """a clip in which the prop comes into the hands from a place in front (pick_up, take) or leaves them (put_down,
        give). Standing on the clip `stand`. up: how high the prop stands; yaw: how it is turned there, in degrees"""
        _, W0, _ = self.clip(stand)
        W0 = {j: m[:1] for j, m in W0.items()}
        pr, H, s0 = self.prop, self.H, self.sides[0]
        near, flat = do in ('pick_up', 'put_down'), self.flat
        square = 90 * round(yaw / 90)                           # it is carried square to the body
        carry_at, carry_R = self.carried({j: np.repeat(m, 8, 0) for j, m in W0.items()}, True)
        carry_at, carry_R = carry_at[0], carry_R[0]
        R1 = turn(Y, yaw - square)
        half = (pr.lo + pr.hi) / 2
        if near:
            side = 0.0 if len(self.sides) == 2 else 0.9 * abs(self.rig.pos(self.rig.idx(f'arm_1_{s0}'))[2]) * OUT[s0][2]
            place = np.array([self.before_toes(W0, R1), self.floor + up, side])
        else:
            arm = self.la[s0] + self.lb[s0]
            sh = W0[self.rig.idx(f'arm_1_{s0}')][0, :3, 3]
            low = (self.floor + up if up else sh[1] - 0.45 * arm) - (self.holds[s0][1] - pr.lo[1])
            place = np.array([sh[0] + 0.80 * arm + 0.5 * pr.size[0] * flat, low, 0.0])
        # as deep a crouch as it takes: the shoulders come within the arms' reach of the grip points
        levels = np.linspace(0, 1.15, 47)

        def reach(place, twist=0.0):
            B = self.bend(W0, levels, twist)
            at1 = place - R1 @ np.array([half[0], pr.lo[1], half[2]])
            n, far = len(levels), np.zeros(len(levels))
            for s in self.sides:
                S = B[self.rig.idx(f'arm_1_{s}')][:, :3, 3]
                many = np.repeat(R1[None], n, 0)
                aim, _ = self.wrists(s, np.repeat(at1[None], n, 0), many, many, S, -0.45 * X - 0.8 * Y + 0.5 * OUT[s])
                far = np.maximum(far, np.linalg.norm(aim - S, axis=1) / (self.la[s] + self.lb[s]))
            ok = np.nonzero(far < 0.97)[0]
            return at1, far, ok, levels[ok[0]] if len(ok) else levels[int(np.argmin(far))]
        at1, far, ok, deepest = reach(place)
        twist = 0.0
        if near and flat:                                       # the back turns until both hands reach their side: a box may stand at an
            tried = {t: reach(place, t) for t in range(-60, 61, 10)}                                    # angle, or the one who takes it
            best = lambda t: (0, tried[t][3] + 0.001 * abs(t)) if len(tried[t][2]) else (1, tried[t][1].min())
            twist = min(tried, key=best)
            at1, far, ok, deepest = tried[twist]
        if not near:                                            # two people hand a thing over standing up: they rather stand closer
            for step in np.linspace(0.72, 0.40, 5):
                if len(ok) and deepest < 0.04:
                    break
                closer = place * [0, 1, 1] + (sh[0] + step * arm + 0.5 * pr.size[0] * flat) * X
                new = reach(closer)
                if new[3] < deepest or not len(ok):
                    place, (at1, far, ok, deepest) = closer, new
        if not len(ok) and far.min() > 1.06:
            self.warn.append(f'{do}: the hands stay {100 * (far.min() - 1) * (self.la[s0] + self.lb[s0]) / H:.0f}% of its height away from the prop')
        big = self.grip['hands'] == 2
        t1 = (0.55 + 0.6 * deepest) * (1.15 if big else 1.0)
        rest = 0.18 if big else 0.10
        t2 = t1 + rest + (0.6 + 0.65 * deepest) * (1.15 if big else 1.0)
        ts = np.arange(int(round(t2 * FPS)) + 1) / FPS
        switch = round(FPS * (t1 + 0.5 * rest)) / FPS
        bow = deepest * (ease(ts, 0, t1) - ease(ts, t1 + rest, t2))
        W = self.bend(W0, bow, twist)
        c_at, c_R = self.carried(W, False)
        w = ease(ts, switch, t2 - 0.05)
        at = at1 + (c_at - at1) * w[:, None]
        Rp = mix(np.broadcast_to(R1, c_R.shape), c_R, w)
        for _ in range(4 if near and not flat else 1):          # round the leg, and still within reach
            if near and not flat:
                at = self.around(W, at, Rp, ease(ts, switch, switch + 0.2))
            at = self.within(W, at, Rp, ease(ts, switch, switch + 0.25))
        grab = ease(ts, 0.12 * t1, t1)
        end = ts >= t2 - 1e-6
        at[end], Rp[end] = c_at[end], c_R[end]
        turns = self.arms(W, at, Rp, grab)
        free = [s for s in 'lr' if s not in self.sides]
        turns.update(self.dangle(W, free, bow))
        local = self.curl(W, ease(ts, 0.55 * t1, t1 + 0.6 * rest))
        if do in ('put_down', 'give'):
            back = lambda m: m[::-1].copy()
            W, turns, local = ({k: back(m) for k, m in x.items()} for x in (W, turns, local))
            at, Rp, switch = back(at), back(Rp), float(ts[-1] - switch)
        name = f'{do}{"_" + str(round(100 * up)) if up else ""}{"_y" + str(round(yaw) % 360) if round(yaw) % 360 else ""}'
        clip = self.write(name, ts, W, turns, local, at, Rp)
        return {'clip': clip, 'loops': False, 'length_s': round(float(ts[-1]), 3), 'switch_s': round(float(switch), 3),
                'middle': self.told(place), 'rest': self.told(at1), 'rest_yaw': round(yaw - square, 2), 'crouch': round(float(deepest), 2)}

    def told(self, p):
        """a place in the character's space the way scripts tell it: [forward, to its left, up from the ground]"""
        return [round(float(v), 4) for v in (p[0], -p[2], p[1] - self.floor)]

    def within(self, W, at, Rp, when):
        """the prop's places, drawn towards the shoulders where the arms are too short to stay on it. when: 0 to 1, how much"""
        start = at
        level = self.level(Rp)
        for _ in range(4):
            pull = np.zeros_like(at)
            for s in self.sides:
                S = W[self.rig.idx(f'arm_1_{s}')][:, :3, 3]
                aim, _ = self.wrists(s, at, Rp, level, S, -0.45 * X - 0.8 * Y + 0.5 * OUT[s])
                L = np.linalg.norm(aim - S, axis=1, keepdims=True)
                pull += (S - aim) / L * np.maximum(0, L - 0.95 * (self.la[s] + self.lb[s])) / len(self.sides)
            at = at + 1.2 * pull
        return start + steady(at - start, 0.05, False) * when[:, None]

    def trunk(self):
        """some of the points of the skin that is not on the arms"""
        arms = {j for g, js in self.body.groups().items() if g.startswith('arm') for j in js} | {self.rig.idx(f'clavicle_{s}') for s in 'lr'}
        return np.nonzero(self.body.share(arms) < 0.2)[0][::5]

    def around(self, W, at, Rp, when, loops=False, most=None):
        """the prop's places, moved outwards where it would go through a leg or the trunk. when: 0 to 1, how much; most: no
        further than this"""
        side, lo, hi = OUT[self.sides[0]][2], self.prop.lo, self.prop.hi
        V = np.einsum('tji,tvj->tvi', Rp, self.body.skin(W, self.trunk()) - at[:, None])
        need = np.zeros(len(at))
        for _ in range(6):                                      # out of the front of the thigh it may meet the side of it
            U = V - np.array([0, 0, side]) * need[:, None, None]
            into = np.minimum(U - lo, hi - U).min(-1) > 0
            more = np.where(into, U[..., 2] - lo[2] if side > 0 else hi[2] - U[..., 2], 0).max(1)
            need = need + np.where(more > 0, more + 0.01 * self.H, 0)
        k = int(round(0.12 * FPS))                              # it is already out of the way a little before, and a little after
        need = np.minimum(need, most) if most else need
        if loops:                                               # its last frame is its first again
            need = np.max([np.roll(need[:-1], i) for i in range(-k, k + 1)], axis=0)
            need = np.append(need, need[0])
        else:
            need = np.max([np.roll(np.pad(need, k), i)[k:-k] for i in range(-k, k + 1)], axis=0)
        return at + Rp[:, :, 2] * (side * steady(need[:, None], 0.06, loops) * when[:, None])

    def dangle(self, W, sides, bow):
        """a free arm keeps hanging while the back leans"""
        out = {}
        for s in sides:
            lean = 60 * bow
            for j in self.body.under(self.rig.idx(f'arm_1_{s}')):       # fingers too
                out[j] = turn(Z, 0.8 * lean) @ W[j][:, :3, :3]
        return out

    def swing(self, name, let_go=False):
        """a clip whose own arm movement matters (a sword blow, a throw): the prop goes with the hand as it is held in it.
        let_go: it leaves the hand when it moves forward the fastest. With two hands the second one follows on the handle as
        far as it reaches; a prop held at its sides goes where the two hands of the clip are together"""
        ts, W, loops = self.clip(name)
        s, one, turns = self.sides[0], np.ones(len(ts)), {}
        if self.flat:
            at, Rp = self.between(W, loops)
            turns = self.arms(W, at, Rp)
        else:
            h = self.rig.idx(f'hand_{s}')
            R = W[h][:, :3, :3]
            Rp = R @ self.palm(s).T
            at = W[h][:, :3, 3] + R @ self.spot(s) - Rp @ self.holds[s]
        for o in [] if self.flat else self.sides[1:]:           # both hands stay on: the chest goes along, and the blow gets smaller
            W, turned = self.chest_along(W, at, Rp, loops)
            at = self.both_reach(W, at, Rp, loops)
            S = W[self.rig.idx(f'arm_1_{o}')][:, :3, 3]
            aim, _ = self.wrists(o, at, Rp, self.level(Rp), S, -0.45 * X - 0.8 * Y + 0.35 * OUT[o])
            far = np.linalg.norm(aim - S, axis=1) / (self.la[o] + self.lb[o])
            one = steady(np.clip((1.15 - far) / 0.1, 0, 1), 0.06, loops)
            turns = {**turned, **self.arms(W, at, Rp, np.ones(len(ts)), [s]), **self.arms(W, at, Rp, one, [o])}
            if (one < 0.5).any():
                self.warn.append(f'{name}: the second hand leaves the handle for {(one < 0.5).sum() / FPS:.1f} s, the blow is too wide for these arms; choose another movement')
        fingers = lambda shut: {**self.curl(W, shut, [s]), **self.curl(W, shut * one, self.sides[1:])}
        if not let_go:
            return {'clip': self.write(name, ts, W, turns, fingers(np.ones(len(ts))), at, Rp, self.anims[name])}
        mid = at + Rp @ ((self.prop.lo + self.prop.hi) / 2)
        v = np.gradient(steady(mid, 0.04, False), 1 / FPS, axis=0)
        k = int(np.argmax(np.linalg.norm(v, axis=1) * (v[:, 0] > 0)))
        shut = 1 - ease(ts, ts[k] - 0.05, ts[k] + 0.08)
        clip = self.write(f'throw_{name}', ts, W, turns, fingers(shut), at, Rp, self.anims[name])
        return self.let_go(clip, ts, k, at, Rp, mid[k], v[k])

    def too_far(self, W, at, Rp):
        """{side: (from the wrist's place to the shoulder, how much of that the arm cannot bridge)}"""
        out, level = {}, self.level(Rp)
        for s in self.sides:
            S = W[self.rig.idx(f'arm_1_{s}')][:, :3, 3]
            aim, _ = self.wrists(s, at, Rp, level, S, -0.45 * X - 0.8 * Y + 0.35 * OUT[s])
            L = np.linalg.norm(S - aim, axis=1, keepdims=True)
            out[s] = (unit(S - aim), np.maximum(0, L - 0.95 * (self.la[s] + self.lb[s])))
        return out

    def chest_along(self, W, at, Rp, loops, most=40):
        """(worlds, turns) with the chest turned about the upright axis, no more than it takes for both arms to reach the
        handle; the head goes on looking where it looked"""
        up = [j for j in self.body.under(self.chest) if j in W]
        pivot = W[self.chest][:, :3, 3]

        def turned(deg):
            T, new = turn(Y, deg), dict(W)
            for j in up:
                new[j] = W[j].copy()
                new[j][:, :3, :3] = T @ W[j][:, :3, :3]
                new[j][:, :3, 3] = pivot + np.einsum('tij,tj->ti', T, W[j][:, :3, 3] - pivot)
            return new
        angles = np.arange(-most, most + 1, 8)
        cost = np.stack([sum(m[:, 0] for _, m in self.too_far(turned(np.full(len(at), float(a))), at, Rp).values()) / self.H + 0.0008 * abs(a) for a in angles])
        W1 = turned(steady(angles[cost.argmin(0)].astype(float)[:, None], 0.09, loops)[:, 0])
        turns = {self.chest: W1[self.chest][:, :3, :3]}
        head = self.rig.idx('neck') if self.rig.idx('neck') is not None else self.rig.idx('head')
        if head is not None:
            turns[head] = W[head][:, :3, :3]
        return W1, turns

    def both_reach(self, W, at, Rp, loops):
        """the handle's path, drawn in until each arm is long enough for its place on it"""
        start = at
        for lap in range(5):
            for _ in range(12):
                for s in self.sides:
                    way, miss = self.too_far(W, at, Rp)[s]
                    at = at + way * miss
            if lap < 4:
                at = start + steady(at - start, 0.04, loops)
        return at

    def let_go(self, clip, ts, k, at, Rp, mid, v):
        return {'clip': clip, 'loops': False, 'length_s': round(float(ts[-1]), 3), 'switch_s': round(float(ts[k]), 3),
                'middle': self.told(mid), 'rest': self.told(at[k]), 'turn': [[round(float(x), 4) for x in r] for r in Rp[k]],
                'speed': [round(float(x), 3) for x in (v[0], -v[2], v[1])],
                'box': [[round(float(x), 4) for x in p] for p in (self.prop.lo, self.prop.hi)]}

    def between(self, W, loops):
        """a box in a clip whose hands do something else: its path is that of the middle between the two hands, never closer to
        the chest than it is carried, and within the arms' reach"""
        R = turn(Y, self.heading(W, loops))
        spots = []
        for s in self.sides:
            m = W[self.rig.idx(f'hand_{s}')]
            spots.append(m[:, :3, 3] + m[:, :3, :3] @ self.spot(s))
        mid = steady((spots[0] + spots[1]) / 2, 0.04, loops)
        c = W[self.chest][:, :3, 3]
        own = np.einsum('tji,tj->ti', R, mid - c)               # forward, up and sideways from the chest
        lean = steady(np.clip(W[self.chest][:, :1, 1], 0, 1), 0.05, loops)      # bent over, it is further in front
        near = self.carry + (self.holds['r'] + self.holds['l']) / 2 + 0.2 * self.H * lean * X
        own[:, 0] = np.maximum(own[:, 0], near[:, 0])
        own[:, 2] *= 0.6
        up = np.degrees(np.arctan2(own[:, 1] - near[:, 1], np.maximum(own[:, 0], 0.1 * self.H)))
        Rp, mids = R @ turn(Z, 0.5 * np.clip(up, -60, 80)), (self.holds['r'] + self.holds['l']) / 2
        put = lambda k: c + np.einsum('tij,tj->ti', R, near + (own - near) * k) - Rp @ mids
        k = np.zeros((len(mid), 1))                             # as much of the clip's own way as the arms are long enough for
        for much in np.linspace(0, 1, 13)[1:]:
            far = np.zeros(len(mid))
            for s in self.sides:
                S = W[self.rig.idx(f'arm_1_{s}')][:, :3, 3]
                aim, _ = self.wrists(s, put(much), Rp, self.level(Rp), S, -0.45 * X - 0.8 * Y + 0.5 * OUT[s])
                far = np.maximum(far, np.linalg.norm(aim - S, axis=1) / (self.la[s] + self.lb[s]))
            k[far < 0.95] = much
        return self.within(W, put(steady(k, 0.05, loops)), Rp, np.ones(len(mid))), Rp

    def heave(self, stand):
        """a prop held at its sides pushed off with both hands: down and close, then up and forward until the arms are long"""
        _, W0, _ = self.clip(stand)
        t1, t2, t3, t4 = 0.55, 0.75, 0.95, 1.65                 # drawn in, let go, the arms at their longest, standing again
        ts = np.arange(int(round(t4 * FPS)) + 1) / FPS
        W = self.bend({j: m[:1] for j, m in W0.items()}, 0.30 * (ease(ts, 0, t1) - ease(ts, t1 - 0.05, t2)) + 0.06 * (ease(ts, t1, t2) - ease(ts, t3, t4)))
        at, Rp = self.carried(W, False)
        arm, k = self.la['r'] + self.lb['r'], int(round(t2 * FPS))
        mids = (self.holds['r'] + self.holds['l']) / 2
        R = turn(Y, self.heading(W, False))
        S = sum(W[self.rig.idx(f'arm_1_{s}')][:, :3, 3] for s in 'lr') / 2
        far = (S + (R @ (arm * (0.93 * X - 0.16 * Y))) - (Rp @ mids))[k]     # the hands before the chest, the arms nearly straight
        push = np.clip((ts - t1) / (t2 - t1), 0, None)
        push = np.where(push < 1, push ** 2, 1 + 0.12 * (1 - np.exp(-16 * np.maximum(push - 1, 0))))     # at its fastest when it is let go
        at = at - 0.10 * self.H * Y * ease(ts, 0, t1)[:, None]
        at = at + (far - at) * push[:, None]
        mid = at + Rp @ ((self.prop.lo + self.prop.hi) / 2)
        v = 1.25 * np.linalg.norm(mid[k] - mid[k - 1]) * FPS * unit(X + 0.7 * Y)      # the last push of the wrists sends it forward
        holds = 1 - ease(ts, t3, t4 - 0.1)
        clip = self.write('throw', ts, W, self.arms(W, at, Rp, holds), self.curl(W, holds), at, Rp)
        return self.let_go(clip, ts, k, at, Rp, mid[k], v)


def steady(x, sigma, loops, wrap=False):
    """x smoothed over time by sigma seconds; a clip that repeats is smoothed round its seam"""
    k = int(math.ceil(3 * sigma * FPS))
    if len(x) < 4 or k < 1:
        return x
    g = np.exp(-0.5 * (np.arange(-k, k + 1) / (sigma * FPS)) ** 2)
    g /= g.sum()
    ends = loops and not wrap
    y = x[:-1] if ends else x
    drift = (x[-1] - x[0]) if ends else 0 * x[0]                # a walk that travels goes on in the next round
    n = len(y)
    i = np.arange(-k, n + k)
    pad = y[i % n] + np.multiply.outer(i // n, drift) if ends or wrap else y[np.clip(i, 0, n - 1)]
    out = np.apply_along_axis(lambda c: np.convolve(c, g, 'valid'), 0, pad.reshape(len(pad), -1)).reshape(y.shape)
    return np.concatenate([out, out[:1] + drift]) if ends else out


def check(glb, prop_glb, rep):
    """how well the finished clips hold the prop, in percent of the person's height: {clip: {gap: the furthest a palm is
    from its grip point while it holds, jump: the most the prop moves between two frames beyond its speed before, inside:
    the deepest the prop's middle parts go into the legs and trunk}}"""
    p = Holder(glb, Prop(prop_glb), rep['bone'][5:], rep['grip'], keep=True)
    p.place([])
    b, out = p.body, {}
    v = p.trunk()
    held = {c: None for c in rep['clips'].values()}
    held.update({m['hold_clip']: m for m in rep['moves'] if m['do'] != 'throw'})
    for name, m in held.items():
        ts, W, _ = p.clip(name)
        at, Rp = W[p.node][:, :3, 3], W[p.node][:, :3, :3]
        on = np.ones(len(ts), bool)
        if m:
            on = ts >= m['switch_s'] if m['do'] in ('pick_up', 'take') else ts <= m['switch_s']
        gap = max(np.linalg.norm(W[p.rig.idx(f'hand_{s}')][:, :3, 3] + W[p.rig.idx(f'hand_{s}')][:, :3, :3] @ p.spot(s)
                                 - at - Rp @ p.holds[s], axis=1)[on].max() for s in p.sides)
        V = np.einsum('tji,tvj->tvi', Rp, b.skin(W, v) - at[:, None])
        deep = np.minimum(V - p.prop.lo, p.prop.hi - V).min(-1).max(1)
        a = np.diff(at, 2, axis=0) if len(at) > 3 else np.zeros((1, 3))
        out[name] = {'gap': round(100 * float(gap) / p.H, 2), 'inside': round(100 * max(0.0, float(deep.max())) / p.H, 2),
                     'jump': round(100 * float(np.linalg.norm(a, axis=1).max()) / p.H, 2)}
    return out


def add(glb, out, prop_glb, pid, grip=None, clips=(), stand=None, moves=(), swings=()):
    """write `out`: the character with the prop's bone and the clips that hold it. In `swings` the arm keeps the clip's own
    movement and the prop goes with the hand. Returns the report"""
    prop = Prop(prop_glb)
    p = Holder(glb, prop, pid, grip)
    clips = [c for c in dict.fromkeys(clips) if c in p.anims]
    stand = stand if stand in p.anims else clips[0] if clips else 'idle'
    calm = [c for c in clips if any(w in c for w in ('idle', 'walk', 'talk'))] or [stand]
    p.place([p.clip(c) for c in calm])
    rep = {'bone': p.bone, 'grip': p.grip, 'size_m': [round(float(v), 4) for v in (prop.size[0], prop.size[2], prop.size[1])],
           'origin': [round(float(v), 4) for v in ((prop.lo[0] + prop.hi[0]) / 2, -(prop.lo[2] + prop.hi[2]) / 2, prop.lo[1])],
           'clips': {}, 'moves': []}
    for c in clips:
        rep['clips'][c] = p.swing(c)['clip'] if c in swings else p.hold(c)
    for m in moves:
        push = m['do'] == 'throw' and p.flat and m.get('with', THROW) == THROW     # nobody throws a box over the shoulder
        if m['do'] == 'throw' and not push and m.get('clip') not in p.anims:
            p.warn.append('throw: there is no clip that throws')
            continue
        got = p.heave(stand) if push else p.swing(m['clip'], True) if m['do'] == 'throw' else p.change(stand, m['do'], float(m.get('up_m', 0)), float(m.get('yaw', 0)))
        rep['moves'].append({**m, **{('hold_clip' if k == 'clip' else k): v for k, v in got.items()}})
    rep['warn'] = list(dict.fromkeys(p.warn))
    rc.write_glb(out, p.doc, p.bin)
    return rep


def also(glb, out, prop_glb, pid, grip, names):
    """write `out`: the clips `names`, in which another prop is in one hand, once more with this one in the other hand (add()
    has been run for both). Returns {name: the new clip}"""
    p = Holder(glb, Prop(prop_glb), pid, grip, keep=True)
    p.place([])
    made = {c: p.hold(c) for c in dict.fromkeys(names) if c in p.anims}
    rc.write_glb(out, p.doc, p.bin)
    return made


def show(glb, prop_glb, bone, out):
    """a copy of the character with the prop's meshes on its bone, to look at in any viewer"""
    d, b = rc.read_glb(glb)
    q, c = rc.read_glb(prop_glb)
    while len(b) % 4:
        b.append(0)
    off = len(b)
    b.extend(c)
    base = {k: len(d.setdefault(k, [])) for k in ('bufferViews', 'accessors', 'images', 'samplers', 'textures', 'materials', 'meshes', 'nodes')}
    for v in q.get('bufferViews', []):
        d['bufferViews'].append({**v, 'byteOffset': v.get('byteOffset', 0) + off})

    def moved(x, key=None):
        names = {'bufferView': 'bufferViews', 'indices': 'accessors', 'material': 'materials', 'mesh': 'meshes', 'sampler': 'samplers', 'index': 'textures',
                 'source': 'images', 'POSITION': 'accessors', 'NORMAL': 'accessors', 'TEXCOORD_0': 'accessors', 'COLOR_0': 'accessors', 'TANGENT': 'accessors'}
        if isinstance(x, dict):
            return {k: moved(v, k) for k, v in x.items() if k not in ('extensions', 'extras')}
        if isinstance(x, list):
            return [v + base['nodes'] if key == 'children' else moved(v) for v in x]
        return x + base[names[key]] if key in names and isinstance(x, int) else x
    for k in ('accessors', 'images', 'samplers', 'textures', 'materials', 'meshes', 'nodes'):
        d[k] += [moved(copy.deepcopy(x)) for x in q.get(k, [])]
    kids = {v for n in q['nodes'] for v in n.get('children', [])}
    at = next(n for n in d['nodes'] if n.get('name') == bone)
    at['children'] = at.get('children', []) + [i + base['nodes'] for i in range(len(q['nodes'])) if i not in kids]
    for k in [k for k in base if not d[k]]:
        del d[k]
    rc.write_glb(out, d, b)


def main():
    if sys.argv[1:2] == ['check']:                              # hold.py check OUT.glb PROP.glb R.json
        for name, r in check(sys.argv[2], sys.argv[3], json.loads(Path(sys.argv[4]).read_text(encoding='utf-8'))).items():
            print(f'{name}: ' + ', '.join(f'{k} {v}%' for k, v in r.items()))
        return
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('model'); ap.add_argument('prop')
    ap.add_argument('--out', required=True); ap.add_argument('--id', default='prop')
    ap.add_argument('--grip', default='{}'); ap.add_argument('--clips', default='idle,walk'); ap.add_argument('--stand')
    ap.add_argument('--moves', default='[]'); ap.add_argument('--report'); ap.add_argument('--show')
    a = ap.parse_args()
    grip = json.loads(a.grip)
    if problem(grip):
        raise SystemExit(problem(grip))
    try:
        rep = add(a.model, a.out, a.prop, a.id, grip, a.clips.split(','), a.stand, json.loads(a.moves))
    except ValueError as err:
        raise SystemExit(f'HOLD {a.model}: {err}')
    if a.report:
        Path(a.report).write_text(json.dumps(rep, indent=1) + '\n', encoding='utf-8')
    if a.show:
        show(a.out, a.prop, rep['bone'], a.show)
    g = rep['grip']
    print(f'HOLD {a.id}: {g["hands"]} hand{"s" if g["hands"] == 2 else ""} at {g["at"]}, carried {g["carry"]}; '
          f'{len(rep["clips"])} clips' + ''.join(f', {m["do"]} {m["length_s"]} s' for m in rep['moves']))
    for w in rep['warn']:
        print(f'HOLD {a.id}: WARN {w}')


if __name__ == '__main__':
    main()
