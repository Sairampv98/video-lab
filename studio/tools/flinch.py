"""Somebody flinches when a ball hits them. Nothing is simulated on the body: the clip is ready before the shot is made, and the
moment is worked out on the CPU.

script3d.py calls this in two places. In the models step `add` makes five short clips for everybody who can be hit: from the
front, the back, the left, the right and from above. Each is the character's own standing clip with a push on top, so it fits
every style and body, and hold.py can put a prop in its hands. In the shots step `Hits` finds when a ball touches whom, and
`react` puts the clip on the character's track at that moment.

What counts as a ball:
    a soft_ball with `drop_at`       it falls straight down until it touches somebody (Godot simulates it; the way down is the same)
    a prop that is thrown            handling.py works out its path, and it bounces off the body it meets

It is the first touch that counts. Where a soft ball rolls after that only the simulation knows, and it is slow by then.
Somebody does not flinch while walking, while doing something once (a wave, a pick-up), or in a contact (tools/contacts.py):
that clip would be cut in two. The shots step says so.

Models look to +X with Y up and their right at +Z; a script has Z up.
"""
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import clip_check as CC    # noqa: E402
import rig_clips as rc     # noqa: E402

G = 9.81
FPS = 30
FADE = 0.25                # the cross-fade between clips in Godot (script3d.py gives it to every character)
LEAD = FADE                # it only stands for this long first, or the fade would swallow the push
LONG = LEAD + 0.95 + FADE  # the push, the way back, and standing again while the next clip fades in
SLOWEST = 1.5              # m/s: a ball that touches somebody slower than this moves nobody
AIR = 0.3                  # the solver of the soft ball slows everything by this share of its speed each second
# the way the push goes in the model's own axes, by where it comes from
PUSH = {'front': (-1.0, 0, 0), 'back': (1.0, 0, 0), 'left': (0, 0, 1.0), 'right': (0, 0, -1.0), 'top': (1.0, 0, 0)}
KEY = 'flinch|'            # its clips are kept beside the actions of a character, as (key, clip) like them


# ---------------------------------------------------------------- the clip
def push(t, late=0.0):
    """0 before the hit, 1 from 0.1 to 0.16 s after it, then back with a small swing past the middle"""
    u = np.asarray(t, float) - LEAD - late
    up = np.clip(u / 0.1, 0, 1)
    v = np.clip((u - 0.16) / 0.75, 0, 1)
    back = (1 - v) ** 1.5 * np.cos(1.25 * math.pi * v)
    return np.where(u < 0.1, up * up * (3 - 2 * up), back)


def about(axis, deg):
    """(frames, 3, 3) turns about one axis"""
    x, y, z = np.asarray(axis, float) / np.linalg.norm(axis)
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    a = np.radians(np.asarray(deg, float))[:, None, None]
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * (K @ K)


def onto(a, b):
    """(frames, 3, 3) the shortest turns that bring a to b"""
    a, b = (v / np.linalg.norm(v, axis=1, keepdims=True) for v in (a, b))
    v, c = np.cross(a, b), (a * b).sum(1)
    K = np.zeros((len(a), 3, 3))
    K[:, 0, 1], K[:, 0, 2], K[:, 1, 0], K[:, 1, 2], K[:, 2, 0], K[:, 2, 1] = -v[:, 2], v[:, 1], v[:, 2], -v[:, 0], -v[:, 1], v[:, 0]
    return np.eye(3) + K + K @ K / (1 + c)[:, None, None]


def make(body, stand, side):
    """write one flinch into the body's GLB, on top of the clip `stand`; returns its name"""
    import hold as HO
    doc, b, rig = body.doc, body.bin, body.rig
    an = next(a for a in doc['animations'] if a.get('name') == stand)
    long = max(float(CC.accessor(doc, b, s['input'])[-1, 0]) for s in an['samplers'])
    ts = np.arange(int(round(LONG * FPS)) + 1) / FPS
    W = body.worlds(an, np.mod(ts, long) if long < LONG else ts)
    way = np.array(PUSH[side])
    lean = np.cross([0, 1.0, 0], way)                       # what tips over towards `way`
    legs = {j for leg in body.limbs['legs'] for j in leg['chain']}
    head = rig.idx('head')
    chain = [] if head is None else [head]
    while chain and chain[-1] in rig.parent:
        chain.append(rig.parent[chain[-1]])
    chain = [j for j in chain[::-1] if not (body.under(j) & legs) and j in body.joints]      # nothing that a leg hangs from
    if not chain:
        raise ValueError('no head to push')
    name = lambda j: doc['nodes'][j].get('name', '')
    top = [j for j in chain if name(j).startswith(('neck', 'head'))]
    low = [j for j in chain if j not in top]
    extra = {}
    for part, deg, late in ((low, 9.0 if side == 'top' else 18.0, 0.0), (top, 24.0 if side == 'top' else 20.0, 0.03)):
        for j in part:
            extra[j] = about(lean, push(ts, late) * deg / len(part))
    for s in 'lr':                                          # the hands come up a little
        a, h = rig.idx(f'arm_2_{s}'), rig.idx(f'hand_{s}')
        if a is None or h is None:
            continue
        fore = W[h][0, :3, 3] - W[a][0, :3, 3]
        hinge = np.cross(fore, [0.8, 0.6, 0])
        if np.linalg.norm(hinge) > 1e-6:
            extra[a] = about(hinge, 38.0 * push(ts, 0.04))
    local = lambda j: W[j][:, :3, :3] if rig.parent.get(j) is None else np.swapaxes(W[rig.parent[j]][:, :3, :3], 1, 2) @ W[j][:, :3, :3]
    turned = {}
    for j, Q in extra.items():
        up = rig.parent.get(j)
        P = np.eye(3)[None] if up is None else W[up][:, :3, :3]
        turned[j] = np.swapaxes(P, 1, 2) @ Q @ W[j][:, :3, :3]
    # the knees give way and the feet stay where they are
    down, moved = {}, None
    root = rig.idx('spine_1')
    joints = {s: [rig.idx(f'leg_{n}_{s}') for n in (1, 2, 3)] for s in 'lr'}
    if root is not None and all(j is not None and rig.parent.get(q[0]) == root for q in joints.values() for j in q):
        drop = (0.045 if side == 'top' else 0.02) * body.H * np.clip(push(ts), 0, 1)
        for hip, knee, foot in joints.values():
            S, E, T = (W[j][:, :3, 3] for j in (hip, knee, foot))
            S2 = S - drop[:, None] * np.array([0, 1.0, 0])
            la, lb = (float(np.linalg.norm(v[0])) for v in (E - S, T - E))
            mid = E - 0.5 * (S + T) + 0.02 * body.H * W[hip][:, :3, :3] @ np.array([1.0, 0, 0])      # the knee goes on pointing where it did
            E2, T2, _ = HO.two_bone(S2, T, la, lb, mid)
            Rh, Rk = (onto(E - S, E2 - S2) @ W[hip][:, :3, :3], onto(T - E, T2 - E2) @ W[knee][:, :3, :3])
            back = lambda A, B: np.swapaxes(A, 1, 2) @ B
            down.update({hip: back(W[root][:, :3, :3], Rh), knee: back(Rh, Rk), foot: back(Rk, W[foot][:, :3, :3])})
        up = rig.parent.get(root)
        at = W[root][:, :3, 3] - drop[:, None] * np.array([0, 1.0, 0])
        moved = at if up is None else np.einsum('tji,tj->ti', W[up][:, :3, :3], at - W[up][:, :3, 3])
    turned.update(down)
    out = {'name': f'flinch_{side}', 'samplers': [], 'channels': []}
    tin = rc.add_accessor(doc, b, ts, 'SCALAR')

    def put(node, path, v):
        if path == 'rotation':
            v = v / np.linalg.norm(v, axis=1, keepdims=True)
            v = np.concatenate([v[:1], v[1:] * np.cumprod(np.where((v[1:] * v[:-1]).sum(1) < 0, -1, 1))[:, None]])
        out['samplers'].append({'input': tin, 'output': rc.add_accessor(doc, b, v, 'VEC4' if path == 'rotation' else 'VEC3'), 'interpolation': 'LINEAR'})
        out['channels'].append({'sampler': len(out['samplers']) - 1, 'target': {'node': node, 'path': path}})
    has = {(c['target']['node'], c['target']['path']) for c in an['channels']}
    for j in sorted(set(turned) | {n for n, p in has if p == 'rotation'}):
        put(j, 'rotation', np.array([rc.mat_quat(m) for m in (turned[j] if j in turned else local(j))]))
    for j in sorted({n for n, p in has if p == 'translation'} | ({root} if moved is not None else set())):
        up = rig.parent.get(j)
        own = W[j][:, :3, 3] if up is None else np.einsum('tji,tj->ti', W[up][:, :3, :3], W[j][:, :3, 3] - W[up][:, :3, 3])
        put(j, 'translation', moved if j == root and moved is not None else own)
    doc['animations'].append(out)
    return out['name']


def in_reach(d, cid):
    """can a ball hit this character in any scene of the script?"""
    places = {e.get('id'): e for e in d.get('environments', [])}
    for sc in d.get('scenes', []):
        cast = sc.get('cast') or []
        if cid not in [c.get('id') for c in cast] or any(x.get('who') == cid for x in sc.get('contacts') or []):
            continue
        if any('drop_at' in (p.get('soft_ball') or {}) for p in (places.get(sc.get('environment')) or {}).get('set_pieces', [])):
            return True
        if any(x.get('do') == 'throw' and x.get('prop') for c in cast if c.get('id') != cid for x in c.get('actions') or []):
            return True
    return False


def add(c, d, info, glb, say=print):
    """the models step: the five clips, for somebody a ball can hit"""
    cl = info.get('clips') or {}
    if not in_reach(d, c['id']):
        return
    try:
        body = CC.Body(glb)
        names = [f'flinch_{s}' for s in PUSH]
        if any(a.get('name') in names for a in body.doc.get('animations', [])):
            body.doc['animations'] = [a for a in body.doc['animations'] if a.get('name') not in names]
            body.bin = rc.compact(body.doc, body.bin)
        stand = (cl.get('names') or {}).get('idle', 'idle')
        made = {s: make(body, stand, s) for s in PUSH}
    except (ValueError, StopIteration) as err:
        say(f'FLINCH {c["id"]}: WARN {err or "it has no clip that stands"}; it does not react to a ball'); return
    rc.write_glb(glb, body.doc, body.bin)
    cl.setdefault('actions', {}).update({KEY + s: {'clip': n, 'loops': False, 'from': 'preset'} for s, n in made.items()})
    say(f'FLINCH {c["id"]}: {len(made)} clips, for when a ball hits it')


# ---------------------------------------------------------------- where everybody is
def at_time(keys, t):
    """the value of a track of [time, [x, y, z], easing] keys"""
    if t <= keys[0][0]:
        return np.array(keys[0][1], float)
    for a, b in zip(keys, keys[1:]):
        if t < b[0]:
            u = (t - a[0]) / (b[0] - a[0])
            u = 0.0 if a[2] == 'step' else 0.5 - 0.5 * math.cos(math.pi * u) if a[2] == 'in_out_sine' else u
            return np.array(a[1], float) + u * (np.array(b[1], float) - np.array(a[1], float))
    return np.array(keys[-1][1], float)


def shape(glb):
    """(ends, ends, radii) of the capsules of a standing body in its own axes. The arms of a model stick out at rest, so here
    they hang from the shoulders"""
    import bends as BE
    m = BE.body(glb)
    J, H = m['joints'], m['height']
    caps = [(q['a'], q['b'], q['r']) for q in m['capsules'] if not q['bone'].startswith(('arm', 'hand', 'clavicle'))]
    for s in 'lr':
        if f'arm_1_{s}' in J and f'hand_{s}' in J:
            a = np.array(J[f'arm_1_{s}'], float)
            caps.append((a, a - [0, float(np.linalg.norm(np.array(J[f'hand_{s}']) - a)), 0], 0.03 * H))
    return np.array([c[0] for c in caps], float), np.array([c[1] for c in caps], float), np.array([c[2] for c in caps], float)


class Hits:
    """the balls of one scene against its characters. people: {id: (place keys, turn keys, GLB)}"""
    def __init__(self, people, say=print):
        self.people, self.shapes, self.found = {}, {}, []
        for cid, (pos, rot, glb) in people.items():
            try:
                self.shapes[cid] = shape(glb)
            except (ValueError, OSError):                   # a stand-in without a skeleton
                continue
            self.people[cid] = (pos, rot)

    def bodies(self, t, but=None):
        """[(who, ends, ends, radii)] in the scene's axes"""
        out = []
        for cid, (pos, rot) in self.people.items():
            if cid != but:
                a = math.radians(at_time(rot, t)[2])
                R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.0]])
                A, B, r = self.shapes[cid]
                p = at_time(pos, t)
                out.append((cid, A @ R.T + p, B @ R.T + p, r))
        return out

    def touch(self, t, x, v, r, what, but=None):
        """does a ball at x with radius r, going at v, run into somebody? Returns the way out of the body, and keeps the hit"""
        for cid, A, B, ra in self.bodies(t, but):
            u = B - A
            w = np.clip(((x - A) * u).sum(1) / np.maximum((u * u).sum(1), 1e-12), 0, 1)
            q = x - (A + w[:, None] * u)
            far = np.linalg.norm(q, axis=1)
            k = int((far - ra).argmin())
            if far[k] - ra[k] > r:
                continue
            n = q[k] / far[k] if far[k] > 1e-6 else -np.asarray(v) / max(np.linalg.norm(v), 1e-9)
            if v @ n >= 0:                                  # already on its way out
                continue
            if np.linalg.norm(v) >= SLOWEST:
                self.found.append({'t': round(float(t), 4), 'who': cid, 'what': what, 'from': self.side(cid, t, n if abs(n[2]) > 0.75 else -np.asarray(v)),
                                   'mps': round(float(np.linalg.norm(v)), 2)})
            return n
        return None

    def side(self, cid, t, back):
        """where it comes from, as the character sees it. back: the way from the body to the ball"""
        x, y, z = back / np.linalg.norm(back)
        if z > 0.75:
            return 'top'
        a = math.radians(at_time(self.people[cid][1], t)[2])
        fwd, left = x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)
        return ('front' if fwd > 0 else 'back') if abs(fwd) >= abs(left) else ('left' if left > 0 else 'right')

    def drop(self, what, x, r, t0, end, floor):
        """a soft ball that is let go at t0"""
        x, v, t, dt = np.array(x, float), np.zeros(3), t0, 1 / 240
        while t < end and x[2] - r > floor:
            if self.touch(t, x, v, r, what) is not None:
                return
            v = v * (1 - AIR * dt) - [0, 0, G * dt]
            x, t = x + v * dt, t + dt

    def balls(self, env, ground, head, dur, total):
        """every soft ball of the place that is dropped in this scene"""
        for p in env.get('set_pieces', []):
            b = p.get('soft_ball')
            if b and 'drop_at' in b:
                z = ground(*p['at'])
                self.drop(p['id'], [*p['at'], z + float(b.get('up_m', 1.0))], 0.5 * float(b.get('size_m', 0.5)), head + float(b['drop_at']) * dur, total, z)


# ---------------------------------------------------------------- the shots step
def scene(s, sc, hands, met, models, out, g, head, dur, total, fps, track):
    """(the hits of one scene, what handling.objects makes of its props). track: script3d.py's char_track"""
    import handling as HD
    env = s.envs[sc['environment']]
    thrown = hands and any(p['flights'] for p in hands['props'].values())
    if not thrown and not any('drop_at' in (p.get('soft_ball') or {}) for p in env.get('set_pieces', [])):
        return [], hands and HD.objects(hands, models, g.at, fps, total)
    people = {}
    for c in hands['cast'] if hands else sc.get('cast', []):
        if c['id'] in s.characters and not (met and c['id'] in met['who']):
            people[c['id']] = (*track(c, models[c['id']], g, dur, head), Path(out) / models[c['id']]['glb'])
    hits = Hits(people)
    hits.balls(env, g.at, head, dur, total)
    return hits.found, hands and HD.objects(hands, models, g.at, fps, total, hits)


def react(cid, hits, keys, info, clips, loops, pos, moves, total, say=print):
    """put the flinches of one character over its clip track. moves: [[from, to, ...]], what it does with props"""
    acts = (info.get('clips') or {}).get('actions') or {}
    last = -9.0
    for h in sorted((h for h in hits if h['who'] == cid), key=lambda h: h['t']):
        t, label = h['t'], f'FLINCH {cid}: {h["what"]} hits it from {"above" if h["from"] == "top" else "the " + h["from"]} at {h["t"]:.2f} s'
        if t - last < LONG - LEAD:
            continue
        a, b = round(max(0.0, t - LEAD), 3), round(max(0.0, t - LEAD) + LONG - FADE, 3)
        now = [n for at, n in keys if at <= t + 1e-6][-1]
        act = acts.get(KEY + h['from'])
        why = ('there is no clip for it; run the models step again' if not act else
               'it is walking' if np.linalg.norm(at_time(pos, min(t + 0.4, total)) - at_time(pos, max(t - 0.1, 0))) > 0.05 else
               'it has its hands on a prop' if any(m[0] < b and m[1] > a for m in moves) else
               f'it is in the middle of "{now}"' if now not in loops else None)
        if why:
            say(f'{label}: WARN no flinch, {why}'); continue
        after = [n for at, n in keys if at <= b][-1]
        keys = [k for k in keys if k[0] < a] + [[a, act['clip']]] + ([[b, after]] if b < total else []) + [k for k in keys if k[0] > b]
        clips[act['clip']] = act['clip']
        last = t
        say(label)
    return keys
