"""Measure the animation clips in a character GLB: play each one on the skinned mesh and report what looks wrong.

    python -I tools/clip_check.py MODEL_ANIM.glb [--clips walk,idle] [--json out.json] [--no-inside]
    python -I tools/clip_check.py MODEL_ANIM.glb --strip walk --frames 6 --out strip.glb     (then sheet_views.mjs --facing x)

What it measures, for each clip (lengths are percent of the model's height, so a gull and a kaiju compare):
  * slide: how far a foot that is on the floor slips along it, percent of the stride for a walk (the floor moves back at
    the clip's own speed, from the GLB's extras `clips`), percent of the height for a clip that stays in place. A foot is on
    the floor when it is within GROUNDED of the floor itself, as well as of the lowest foot: a foot coming down in a run is
    the lowest one while it is still in the air, and its speed there is no slide;
  * touch: the same for any part that lies on the floor (each arm, leg, wing and tail, and the rest of the body), the part
    that slips most named: the knees and hands of a crawl, the body of a death;
  * sink and hover: how far the lowest foot goes under the floor, and how far above it when it should stand on it;
  * jump: how much the pose differs between the last key and the first, and how much the speed changes there (1 = no
    more than the clip's usual change from frame to frame), so a loop that hitches shows;
  * inside: the share of each arm's, leg's, wing's and tail's vertices that are inside another part of the body, above
    the share that is inside in the rest pose (winding number of the rest of the mesh, so small holes don't matter).
--strip writes a still GLB with evenly spaced frames of one clip side by side in rows, each on a floor line.
Axes as in rig_clips.py: Y up, the character faces +X, its left is -Z.
"""
import argparse, json, math, re, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rig_clips as rc      # noqa: E402

GROUNDED = 0.012            # a foot this close to the lowest foot (share of the height) is standing
OFF_FLOOR = 0.05            # the lowest foot is this far off the floor (share of the height): nobody is standing
AIRBORNE = ('jump', 'run', 'fly', 'glide', 'flap', 'take_off', 'land', 'hop')   # clips whose feet may leave the floor together


accessor = rc.accessor


def quat_mats(q):
    q = q / np.linalg.norm(q, axis=1, keepdims=True)
    x, y, z, w = q.T
    return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w),
                     2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w),
                     2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], 1).reshape(-1, 3, 3)


def sample(times, vals, ts, quat):
    """linear keys at times ts (quaternions: normalised lerp along the short way, near enough between close keys)"""
    k = np.clip(np.searchsorted(times, ts, side='right') - 1, 0, max(0, len(times) - 2))
    if len(times) == 1:
        return np.repeat(vals[:1], len(ts), 0)
    u = np.clip((ts - times[k]) / np.maximum(times[k + 1] - times[k], 1e-9), 0, 1)[:, None]
    a, b = vals[k].astype(float), vals[k + 1].astype(float)
    if quat:
        b = np.where((a * b).sum(1, keepdims=True) < 0, -b, b)
    v = a * (1 - u) + b * u
    return v / np.linalg.norm(v, axis=1, keepdims=True) if quat else v


class Body:
    """a skinned (or rigid) GLB whose clips can be played on its vertices"""

    def __init__(self, path):
        self.doc, self.bin = rc.read_glb(path)
        self.rig = rc.Rig(self.doc)
        self.limbs = rc.find_limbs(self.rig)
        nodes = self.doc['nodes']
        self.order = []
        todo = [i for i in range(len(nodes)) if i not in self.rig.parent]
        while todo:
            i = todo.pop()
            self.order.append(i)
            todo += nodes[i].get('children', [])
        P, J, W, F, self.parts = [], [], [], [], []
        base = 0
        for i, n in enumerate(nodes):
            if 'mesh' not in n:
                continue
            skin = self.doc['skins'][n['skin']] if 'skin' in n else None
            for pr in self.doc['meshes'][n['mesh']]['primitives']:
                p = accessor(self.doc, self.bin, pr['attributes']['POSITION']).astype(float)
                if skin and 'JOINTS_0' in pr['attributes']:
                    j = np.asarray(skin['joints'])[accessor(self.doc, self.bin, pr['attributes']['JOINTS_0']).astype(int)]
                    w = accessor(self.doc, self.bin, pr['attributes']['WEIGHTS_0']).astype(float)
                    w = w / np.maximum(w.sum(1, keepdims=True), 1e-9)
                else:
                    j = np.full((len(p), 4), i); w = np.tile([1.0, 0, 0, 0], (len(p), 1))
                f = accessor(self.doc, self.bin, pr['indices']).astype(int).reshape(-1, 3) if 'indices' in pr \
                    else np.arange(len(p)).reshape(-1, 3)
                self.parts.append({'prim': pr, 'start': base, 'count': len(p)})
                P.append(p); J.append(j); W.append(w); F.append(f + base)
                base += len(p)
        self.P, self.J, self.W, self.F = np.concatenate(P), np.concatenate(J), np.concatenate(W), np.concatenate(F)
        self.inv = {i: np.eye(4) for i in range(len(nodes))}
        for sk in self.doc.get('skins', []):
            if 'inverseBindMatrices' in sk:
                m = accessor(self.doc, self.bin, sk['inverseBindMatrices']).astype(float).reshape(-1, 4, 4).transpose(0, 2, 1)
                self.inv.update({j: m[k] for k, j in enumerate(sk['joints'])})
        self.floor, self.H = self.rig.floor, self.rig.height
        self.joints = [i for i in self.order if any((self.J == i).any(1))]

    def under(self, i):
        out, todo = set(), [i]
        while todo:
            k = todo.pop(); out.add(k); todo += self.doc['nodes'][k].get('children', [])
        return out

    def worlds(self, anim, ts):
        """{node: (frames, 4, 4)} for the clip (None: the rest pose)"""
        nodes, T = self.doc['nodes'], len(ts)
        keys = {}
        for ch in (anim or {}).get('channels', []):
            s = anim['samplers'][ch['sampler']]
            keys[(ch['target']['node'], ch['target']['path'])] = (accessor(self.doc, self.bin, s['input'])[:, 0].astype(float),
                                                                 accessor(self.doc, self.bin, s['output']))
        W = {}
        for i in self.order:
            n = nodes[i]
            if 'matrix' in n and not any((i, p) in keys for p in ('rotation', 'translation', 'scale')):
                L = np.repeat(rc.local_matrix(n)[None], T, 0)
            else:
                def get(path, rest):
                    if (i, path) in keys:
                        return sample(*keys[(i, path)], ts, path == 'rotation')
                    return np.repeat(np.asarray(rest, float)[None], T, 0)
                R = quat_mats(get('rotation', self.rig.rest_rot(i)))
                L = np.zeros((T, 4, 4)); L[:, 3, 3] = 1
                L[:, :3, :3] = R * get('scale', n.get('scale', [1, 1, 1]))[:, None, :]
                L[:, :3, 3] = get('translation', self.rig.rest_trans(i))
            p = self.rig.parent.get(i)
            W[i] = L if p is None else W[p] @ L
        return W

    def skin(self, worlds, sel=None):
        """(frames, vertices, 3)"""
        sel = np.arange(len(self.P)) if sel is None else sel
        P1 = np.concatenate([self.P[sel], np.ones((len(sel), 1))], 1)
        T = len(next(iter(worlds.values())))
        out = np.zeros((T, len(sel), 3))
        for i in self.joints:
            w = (self.W[sel] * (self.J[sel] == i)).sum(1)
            v = np.nonzero(w > 0)[0]
            if len(v):
                M = (worlds[i] @ self.inv[i])[:, :3]
                out[:, v] += np.einsum('tij,vj->tvi', M, P1[v]) * w[v][None, :, None]
        return out

    def share(self, joints):
        return (self.W * np.isin(self.J, list(joints))).sum(1)

    def groups(self):
        """{name: joints} for each arm, leg, wing and tail"""
        out = {}
        for i, n in enumerate(self.doc['nodes']):
            m = re.fullmatch(r'(arm|leg|fleg|hleg|wing)_1_([lr])|(tail)_1|(arm|leg)_([lr]|fl|fr|bl|br)', n.get('name', ''))
            if m:
                out[n['name'].replace('_1', '')] = self.under(i)
        return out

    def feet(self):
        """{leg name: vertices of its sole}"""
        out = {}
        for leg in self.limbs['legs']:
            top = self.doc['nodes'][leg['chain'][0]]['name'].replace('_1', '')
            s = np.nonzero(self.share(self.under(leg['chain'][0])) > 0.5)[0]
            if not len(s):
                continue
            y = self.rest[s, 1]
            out[top] = s[y < y.min() + 0.02 * self.H]
        return out

    @property
    def rest(self):
        if not hasattr(self, '_rest'):
            self._rest = self.skin(self.worlds(None, np.zeros(1)))[0]
        return self._rest


def winding(points, tri):
    """generalised winding number of the triangles (n, 3, 3) at each point"""
    out = np.zeros(len(points))
    for k in range(0, len(points), 64):
        d = tri[None] - points[k:k + 64, None, None]
        n = np.linalg.norm(d, axis=-1)
        a, b, c = d[:, :, 0], d[:, :, 1], d[:, :, 2]
        num = np.einsum('ijk,ijk->ij', a, np.cross(b, c))
        den = n.prod(-1) + (a * b).sum(-1) * n[..., 2] + (b * c).sum(-1) * n[..., 0] + (c * a).sum(-1) * n[..., 1]
        out[k:k + 64] = np.arctan2(num, den).sum(1) / (2 * math.pi)
    return out


def inside_share(body, V, joints, rng, points=120, tris=1500):
    """share of the limb's vertices that are inside the rest of the body, for each frame of V"""
    s = body.share(joints)
    mine = np.nonzero(s > 0.9)[0]
    rest = body.F[(s[body.F] < 0.1).all(1)]
    if len(mine) < 20 or len(rest) < 50:
        return None
    mine = rng.choice(mine, min(points, len(mine)), replace=False)
    if len(rest) > tris:
        # a coarse stand-in for the body: merge vertices on a grid until few enough triangles are left
        P = body.rest
        cell = 0.01 * body.H
        while True:
            key = np.floor((P - P.min(0)) / cell).astype(np.int64)
            _, rep, invk = np.unique(key @ np.array([1, 100003, 100003 ** 2]), return_index=True, return_inverse=True)
            f = rep[invk.reshape(-1)[rest]]
            f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
            if len(f) <= tris:
                rest = f
                break
            cell *= 1.25
    return np.array([(np.abs(winding(v[mine], v[rest])) > 0.5).mean() for v in V])


def gait(body, anim, fps=24):
    """(length_s, speeds) of a clip made in place: how fast the body has to go forward (+X) at each frame of it so that whatever
    lies on the floor then stays where it is (a foot, a hand, a knee, the body), worked out from those parts themselves. Frames
    where nothing is on the floor take their speed from the frames round them; a three-frame median takes away the odd frame where
    a sole rolls from heel to toe. None when nothing is ever on the floor (a flight, a swim)"""
    L = max(float(accessor(body.doc, body.bin, s['input'])[-1, 0]) for s in anim['samplers'])
    n = max(2, int(round(L * fps)))
    ts = np.linspace(0, L, n + 1)
    dt = L / n
    V = body.skin(body.worlds(anim, ts))
    H = body.H
    parts = {g: np.nonzero(body.share(js) > 0.5)[0] for g, js in body.groups().items()}
    limbs = np.unique(np.concatenate([v for v in parts.values()] + [np.zeros(0, int)]))
    parts['body'] = np.setdiff1d(np.arange(V.shape[1]), limbs)
    v = np.full(n, np.nan)
    for t in range(n):
        got = []
        for s in parts.values():
            if len(s) and (V[t:t + 2, s, 1].min(1) - body.floor).max() < GROUNDED * H:
                y = V[t, s, 1]
                c = s[y <= y.min() + 0.004 * H]                     # the part of it that is down
                got.append(-(V[t + 1, c, 0] - V[t, c, 0]).mean() / dt)
        if got:
            v[t] = float(np.median(got))
    ok = ~np.isnan(v)
    if not ok.any():
        return None
    k = np.arange(n)
    v = np.interp(k, k[ok], v[ok], period=n)
    v = np.median(np.stack([np.roll(v, 1), v, np.roll(v, -1)]), 0)
    return L, np.maximum(v, 0.0)


def check_clip(body, anim, speed=0.0, inside=True, fps=24):
    name = anim.get('name', '?')
    L = max(float(accessor(body.doc, body.bin, s['input'])[-1, 0]) for s in anim['samplers'])
    n = max(2, int(round(L * fps)))
    ts = np.linspace(0, L, n + 1)
    dt = L / n
    W = body.worlds(anim, ts)
    V = body.skin(W)
    H = body.H
    out = {'clip': name, 'length_s': round(L, 3)}
    # feet
    feet = body.feet()
    if feet:
        low = {k: V[:, s, 1].min(1) - body.floor for k, s in feet.items()}
        ground = np.min(list(low.values()), 0)
        out['sink_pct'] = round(float(max(0, -ground.min())) / H * 100, 2)
        out['hover_pct'] = round(float(max(0, ground.max())) / H * 100, 2)
        slip = {}
        for k, s in feet.items():
            d = 0.0
            for t in range(n):
                if max(ground[t], ground[t + 1]) > OFF_FLOOR * H:      # nobody stands: a jump, or the flight of a gallop
                    continue
                if max(low[k][t], low[k][t + 1]) < GROUNDED * H and \
                        low[k][t] - ground[t] < GROUNDED * H and low[k][t + 1] - ground[t + 1] < GROUNDED * H:     # on the floor, not only the lowest
                    y = V[t, s, 1]
                    c = s[y <= y.min() + 0.004 * H]                 # the part of the sole that is down
                    m = (V[t + 1, c] - V[t, c]).mean(0)
                    d += math.hypot(m[0] + speed * dt, m[2])        # the floor goes back under a walk
            slip[k] = d
        whole = speed * L if speed else H
        out['slide_pct'] = round(max(slip.values()) / whole * 100, 1)
        out['slide_of'] = 'stride' if speed else 'height'
        # whatever else lies on the floor: knees and hands in a crawl, the body that lies down in a death
        parts = {g: np.nonzero(body.share(js) > 0.5)[0] for g, js in body.groups().items()}
        limbs = np.unique(np.concatenate([v for v in parts.values()] + [np.zeros(0, int)]))
        parts['body'] = np.setdiff1d(np.arange(V.shape[1]), limbs)
        touch = {}
        for g, s in parts.items():
            if not len(s):
                continue
            lo = V[:, s, 1].min(1) - body.floor
            d = 0.0
            for t in range(n):
                if max(lo[t], lo[t + 1]) < GROUNDED * H:
                    y = V[t, s, 1]
                    c = s[y <= y.min() + 0.004 * H]
                    m = (V[t + 1, c] - V[t, c]).mean(0)
                    d += math.hypot(m[0] + speed * dt, m[2])
            touch[g] = d
        g = max(touch, key=touch.get)
        out['touch_pct'], out['touch_part'] = round(touch[g] / whole * 100, 1), g
    out['mesh_sink_pct'] = round(float(max(0, body.floor - V[..., 1].min())) / H * 100, 2)
    # the loop
    J = np.stack([W[i][:, :3, 3] for i in body.joints], 1)
    v = np.diff(J, axis=0) / dt
    acc = np.linalg.norm(np.diff(v, axis=0), axis=-1).max(1) if n > 2 else np.array([1.0])
    out['jump_pct'] = round(float(np.linalg.norm(J[-1] - J[0], axis=-1).max()) / H * 100, 2)
    out['jump_speed'] = round(float(np.linalg.norm(v[0] - v[-1], axis=-1).max() / max(np.percentile(acc, 90), 1e-9)), 2) \
        if np.abs(v).max() > 1e-6 else 0.0
    if inside:
        pick = np.unique(np.linspace(0, n, 7).round().astype(int)[:-1])
        ins = {}
        for g, js in body.groups().items():
            r0 = inside_share(body, body.rest[None], js, np.random.default_rng(1))
            if r0 is None:
                continue
            r = inside_share(body, V[pick], js, np.random.default_rng(1))
            ins[g] = round(float(r.max() - r0[0]) * 100, 1)
        out['inside_pct'] = ins
    return out


def strip(body, anim, frames, cols, path):
    """a still GLB of evenly spaced frames, left to right then down, seen from the side (sheet_views.mjs --views right)"""
    L = max(float(accessor(body.doc, body.bin, s['input'])[-1, 0]) for s in anim['samplers'])
    ts = np.linspace(0, L, frames, endpoint=False)
    V = body.skin(body.worlds(anim, ts))
    span = np.ptp(V.reshape(-1, 3), axis=0)
    dx, dy = span[0] * 1.05 + 0.02 * body.H, span[1] * 1.12 + 0.02 * body.H
    doc = {k: v for k, v in body.doc.items() if k not in ('nodes', 'meshes', 'skins', 'animations', 'scenes', 'scene', 'extras')}
    doc = json.loads(json.dumps(doc))
    binc = bytearray(body.bin)
    doc.setdefault('materials', []).append({'name': 'floor', 'pbrMetallicRoughness': {'baseColorFactor': [0.85, 0.1, 0.1, 1]}})
    doc.update(nodes=[], meshes=[], scene=0)
    lo = V.reshape(-1, 3).min(0)
    for k in range(frames):
        at = np.array([(k % cols) * dx - lo[0], -(k // cols) * dy, 0.0])
        prims = []
        for part in body.parts:
            v = V[k, part['start']:part['start'] + part['count']] + at
            f = accessor(body.doc, body.bin, part['prim']['indices']).astype(int).reshape(-1, 3) if 'indices' in part['prim'] \
                else np.arange(len(v)).reshape(-1, 3)
            nrm = np.zeros_like(v)
            fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
            for c in range(3):
                np.add.at(nrm, f[:, c], fn)
            nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
            at_ = {a: i for a, i in part['prim']['attributes'].items() if a.startswith(('COLOR', 'TEXCOORD'))}
            pos = rc.add_accessor(doc, binc, v, 'VEC3')
            doc['accessors'][pos].update(min=[float(x) for x in v.min(0)], max=[float(x) for x in v.max(0)])
            at_.update(POSITION=pos, NORMAL=rc.add_accessor(doc, binc, nrm, 'VEC3'))
            pr = {'attributes': at_}
            pr.update({a: part['prim'][a] for a in ('indices', 'material') if a in part['prim']})
            prims.append(pr)
        x0, x1, y, t = at[0] + lo[0], at[0] + lo[0] + dx * 0.96, body.floor + at[1], 0.004 * body.H
        z = float(V[..., 2].max()) + 0.01
        q = np.array([[x0, y - t, z], [x1, y - t, z], [x1, y, z], [x0, y, z], [x0, y - t, -z], [x0, y, -z], [x1, y, -z], [x1, y - t, -z]])
        pos = rc.add_accessor(doc, binc, q[[0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7]], 'VEC3')
        doc['accessors'][pos].update(min=[float(a) for a in q.min(0)], max=[float(a) for a in q.max(0)])
        prims.append({'attributes': {'POSITION': pos}, 'material': len(doc['materials']) - 1})
        doc['meshes'].append({'primitives': prims})
        doc['nodes'].append({'name': f'frame_{k}', 'mesh': k})
    doc['scenes'] = [{'nodes': list(range(frames))}]
    rc.write_glb(path, doc, binc)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('model'); ap.add_argument('--clips'); ap.add_argument('--json')
    ap.add_argument('--no-inside', action='store_true', help='skip the slow limbs-inside-the-body check')
    ap.add_argument('--strip', metavar='CLIP'); ap.add_argument('--frames', type=int, default=6)
    ap.add_argument('--cols', type=int, default=3); ap.add_argument('--out')
    a = ap.parse_args()
    body = Body(a.model)
    anims = {x.get('name'): x for x in body.doc.get('animations', [])}
    if a.strip:
        if a.strip not in anims or not a.out:
            print(f'CHECK no clip "{a.strip}" in {a.model} (it has {", ".join(anims) or "none"}), or no --out'); return 2
        strip(body, anims[a.strip], a.frames, a.cols, a.out)
        print(f'CHECK wrote {a.out}: {a.frames} frames of {a.strip}')
        return 0
    made = body.doc.get('extras', {}).get('clips') or {}
    speeds = {**made.get('walk_speeds_mps', {}), **{k: v['speed_mps'] for k, v in made.get('retargeted', {}).items()},
              **{k: v['speed_mps'] for k, v in (body.doc.get('extras') or {}).get('unimate', {}).items() if 'speed_mps' in v}}
    rows = []
    for name, an in anims.items():
        if a.clips and name not in a.clips.split(','):
            continue
        r = check_clip(body, an, speeds.get(name, 0.0), not a.no_inside)
        rows.append(r)
        ins = ' '.join(f'{k}+{v:g}' for k, v in (r.get('inside_pct') or {}).items() if v >= 3)
        print(f'CHECK {Path(a.model).stem} {name}: slide {r.get("slide_pct", "-")}% of {r.get("slide_of", "-")}, '
              f'touch {r.get("touch_pct", "-")}% ({r.get("touch_part", "-")}), sink {r.get("sink_pct", "-")}%, '
              f'hover {r.get("hover_pct", "-")}%, body under floor {r["mesh_sink_pct"]}%, jump {r["jump_pct"]}% x{r["jump_speed"]}'
              + (f', inside: {ins}' if ins else ''))
    if a.json:
        Path(a.json).write_text(json.dumps({'model': Path(a.model).name, 'height_m': round(body.H, 4), 'clips': rows}, indent=1), encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
