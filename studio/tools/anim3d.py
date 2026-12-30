"""anim3d, step 1 (batch 69): any GLB in; its bones and weights checked in plain words, safe faults mended, our clips added,
and the foot rule for recorded motion.

    python -I tools/anim3d.py check MODEL.glb [--fix --out FIXED.glb]     a list of what is wrong; --fix mends what is safe
    python -I tools/anim3d.py clips MODEL.glb --out OUT.glb [--clips idle,walk,...]   our clips, through rig_clips.py
    python -I tools/anim3d.py feet MODEL.glb --out OUT.glb [--clips a,b] [--ground GROUND.glb] [--let-go 8]
                                                                            the foot rule on recorded clips

check, in plain words: bones whose names we don't know (ours are sheet3d's: spine_1, leg_1_l, hand_r ...; Mesh2Motion's
and Mixamo's are known too, and retarget_clips.py carries their clips over), points with no weight, points with more than
four weights, weights that do not add up to one, points far from the bone that moves them most, joints outside the body,
a size that looks like centimetres or millimetres, a model lying along another axis than Y up, a face toward +Z (glTF's
usual way) where our clips want +X. A model without bones is reported, not guessed: rigging it needs a tool on the T4.
--fix mends only what cannot hurt: weights made to add up to one, the four largest kept, a point without weight given the
weights of its nearest weighted point, centimetres or millimetres made metres, a model facing +Z turned to +X.
Names, far weights and joints outside the body are only reported.

feet (no network; measured on the laptop on 29 December, 36 clips of 6 people): a foot stands when its lowest joint,
ankle or toe, is under 7 cm above the ground under it and that joint moves slower than 0.25 m/s. While it stands THAT
joint is held still where it was when it came down (not the ankle); the ankle moves with it, and hip and knee are solved,
reaching at most 0.995 of the leg. When the foot lifts, the hold is let go over --let-go frames (default 8: over 4 the
foot still jumped up to 23 mm). The ground is flat at the floor, or the highest point under the foot of --ground's
meshes, so stairs and slopes count from the step under it. Our own clips (rig_clips.py: idle, walk, turn, talk ...)
plant the sole already and stay as they are; every other clip is taken as recorded motion unless --clips names them.
Legs are found by name: ours (leg_1_l, leg_2_l, leg_3_l, toe_l), Mesh2Motion's (thigh_l, calf_l, foot_l, ball_l) and
Mixamo's (LeftUpLeg, LeftLeg, LeftFoot, LeftToeBase). A clip made on the spot, as Mesh2Motion's are, is judged as if the
body went forward at the speed retarget_clips.py wrote for it (extras clips), so a foot that stands drifts back at that
speed and is held to it.
"""
import argparse, json, math, re, subprocess as sp, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rig_clips as RC  # noqa: E402
from layers import acc_read, acc_add, read_glb, write_glb, compact  # noqa: E402

OURS_RE = [r'spine_\d+', r'neck(_\d+)?', r'head', r'jaw', r'eye(_[lr])?', r'clavicle_[lr]', r'arm_\d_[lr]', r'hand_[lr]', r'grip_[lr]',
           r'leg_\d_[lr]', r'toe_[lr]', r'(index|middle|ring|pinky|thumb)_\d_[lr]', r'rig_root', r'tail_\d+', r'face_x',
           r'(leg|arm)_(f|b)?[lr]', r'.*_twist(_\d+)?', r'wing_\d_[lr]', r'(fleg|hleg)_\d_[lr]', r'root', r'armature',
           r'(index|middle|ring|pinky|thumb)_0\d_[lr]']
MIXAMO = ['Hips', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head', 'HeadTop_End', 'LeftShoulder', 'LeftArm', 'LeftForeArm', 'LeftHand',
          'RightShoulder', 'RightArm', 'RightForeArm', 'RightHand', 'LeftUpLeg', 'LeftLeg', 'LeftFoot', 'LeftToeBase', 'LeftToe_End',
          'RightUpLeg', 'RightLeg', 'RightFoot', 'RightToeBase', 'RightToe_End']
LEGS = [('leg_1_{s}', 'leg_2_{s}', 'leg_3_{s}', 'toe_{s}'), ('thigh_{s}', 'calf_{s}', 'foot_{s}', 'ball_{s}'),
        ('{S}UpLeg', '{S}Leg', '{S}Foot', '{S}ToeBase')]
OUR_CLIPS = ('idle', 'walk_slow', 'walk', 'walk_fast', 'turn', 'talk', 'point', 'blink')
FPS = 30
STAND_H, STAND_V, REACH, LET_GO = 0.07, 0.25, 0.995, 8


def known_names():
    names = set(MIXAMO)
    try:
        import retarget_clips as RT
        def walk(o):
            if isinstance(o, str):
                for s in 'lr':
                    names.add(o.replace('{s}', s))
            elif isinstance(o, dict):
                for v in o.values():
                    walk(v)
            elif isinstance(o, (list, tuple)):
                for v in o:
                    walk(v)
        walk(RT.BODIES)
    except Exception:  # noqa: BLE001
        pass
    return names


def is_known(name, extra):
    base = re.sub(r'^mixamorig\d*:', '', name)
    base = re.sub(r'_leaf', '', base)
    return base in extra or any(re.fullmatch(p, base, re.I) for p in OURS_RE)


# ---------------------------------------------------------------- check

def skinned(doc, binc):
    """(node, primitive, positions, joints (N, k), weights (N, k)) of every skinned primitive"""
    out = []
    for i, n in enumerate(doc['nodes']):
        if 'mesh' in n and 'skin' in n:
            for pr in doc['meshes'][n['mesh']]['primitives']:
                a = pr['attributes']
                if 'JOINTS_0' not in a:
                    continue
                J = [acc_read(doc, binc, a['JOINTS_0'], as_float=False).astype(np.int64)]
                W = [acc_read(doc, binc, a['WEIGHTS_0']).astype(np.float64)]
                if 'JOINTS_1' in a and 'WEIGHTS_1' in a:
                    J.append(acc_read(doc, binc, a['JOINTS_1'], as_float=False).astype(np.int64))
                    W.append(acc_read(doc, binc, a['WEIGHTS_1']).astype(np.float64))
                out.append((i, pr, acc_read(doc, binc, a['POSITION']).astype(np.float64), np.concatenate(J, 1), np.concatenate(W, 1)))
    return out


def inside(points, tris_pos, dirs=((1, 0, 0), (0, 0, 1), (0.3, 0.9, 0.2))):
    """for each point: inside the closed surface, by counting crossings of rays in three directions (two of three agree)"""
    a, b, c = tris_pos[:, 0], tris_pos[:, 1], tris_pos[:, 2]
    e1, e2 = b - a, c - a
    votes = np.zeros(len(points), int)
    for d in dirs:
        d = np.asarray(d, float) / np.linalg.norm(d)
        h = np.cross(d, e2)
        det = np.einsum('ij,ij->i', e1, h)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        for k, p in enumerate(points):
            s = p - a
            u = np.einsum('ij,ij->i', s, h) * inv
            q = np.cross(s, e1)
            v = (q @ d) * inv
            t = np.einsum('ij,ij->i', e2, q) * inv
            hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)
            votes[k] += int(hit.sum()) % 2
    return votes >= 2


def check(model, fix_out=None, log=print):
    """the problems in plain sentences; with fix_out, a mended copy is written there. ([problems], [mended])"""
    doc, binc = read_glb(model)
    probs, mended = [], []
    if not doc.get('skins'):
        probs.append('the model has no bones: rigging it needs a tool on the T4 (being looked at); nothing is guessed')
        for p in probs:
            log(f'CHECK {Path(model).name}: {p}')
        return probs, mended
    sk = doc['skins'][0]
    joints = sk['joints']
    names = [doc['nodes'][j].get('name', f'node {j}') for j in joints]
    extra = known_names()
    unknown = [n for n in names if not is_known(n, extra)]
    if unknown:
        probs.append(f'{len(unknown)} bones have names we don\'t know: {", ".join(unknown[:8])}' + (' ...' if len(unknown) > 8 else ''))
    from layers import joint_points
    jp = joint_points(doc, binc)
    jpos = np.array([jp[n] if n in jp else [0, 0, 0] for n in names], float)
    rig = RC.Rig(doc)
    # the bind pose is in the space the skeleton hangs in; a node above it (as --fix's face_x) turns the whole model
    top = next((j for j in joints if rig.parent.get(j) not in joints), joints[0])
    up_node = rig.parent.get(top)
    M = rig.world[up_node] if up_node is not None else np.eye(4)
    jw = {n: M[:3, :3] @ v + M[:3, 3] for n, v in jp.items()}
    allp = np.concatenate([p for _, _, p, _, _ in skinned(doc, binc)] or [np.zeros((1, 3))])
    lo, hi = allp.min(0), allp.max(0)
    ext = hi - lo
    height = float(ext.max())
    up = int(np.argmax(ext))
    if height > 20:
        probs.append(f'the model is {height:.0f} units high: it looks like {"millimetres" if height > 300 else "centimetres"}')
    elif height < 0.2:
        probs.append(f'the model is only {height * 100:.1f} cm high: check its scale')
    down = np.zeros(3)                           # which way the legs hang, hip to foot, tells up from a long body
    for conv in LEGS:
        for s_, S in (('l', 'Left'), ('r', 'Right')):
            hipn, footn = conv[0].format(s=s_, S=S), conv[2].format(s=s_, S=S)
            if hipn in jw and footn in jw:
                down += jw[footn] - jw[hipn]
    for n in names:
        m = re.fullmatch(r'(back|front)_leg_upper_([lr])', n)
        if m and f'{m.group(1)}_leg_foot_{m.group(2)}' in jw:
            down += jw[f'{m.group(1)}_leg_foot_{m.group(2)}'] - jw[n]
    if np.linalg.norm(down) > 1e-6:
        axis = int(np.argmax(np.abs(down)))
        if axis != 1 or down[1] > 0:
            probs.append(f'the legs hang along {"+-"[int(down[axis] < 0)]}{"XYZ"[axis]}: glTF and our clips want Y up')
    elif up != 1 and ext[up] > 1.4 * ext[1]:
        probs.append(f'the model lies along {"XYZ"[up]}: glTF and our clips want Y up')
    facing = None
    for l, a_ in ((('toe_l', 'leg_3_l'), ('toe_r', 'leg_3_r')), (('ball_l', 'foot_l'), ('ball_r', 'foot_r')),
                  (('LeftToeBase', 'LeftFoot'), ('RightToeBase', 'RightFoot'))):
        if all(x in jw for pair in (l, a_) for x in pair):
            f = (jw[l[0]] - jw[l[1]]) + (jw[a_[0]] - jw[a_[1]])
            f[1] = 0
            facing = 'XYZ'[int(np.argmax(np.abs(f)))] if np.linalg.norm(f) > 1e-6 else None
            sign = np.sign(f[int(np.argmax(np.abs(f)))])
            if facing == 'Z' and sign > 0:
                probs.append('the model faces +Z (glTF\'s usual way); our clips want it facing +X')
                facing = '+Z'
            break
    # weights
    meshes = skinned(doc, binc)
    tri_pos = []
    for ni, pr, pos, J, W in meshes:
        t = acc_read(doc, binc, pr['indices'], as_float=False).reshape(-1, 3).astype(np.int64) if 'indices' in pr else np.arange(len(pos)).reshape(-1, 3)
        tri_pos.append(pos[t])
        name = doc['nodes'][ni].get('name', 'a mesh')
        s = W.sum(1)
        none = s < 1e-6
        many = (W > 1e-4).sum(1) > 4
        off = ~none & (np.abs(s - 1) > 0.01)
        if none.any():
            probs.append(f'{name}: {int(none.sum())} points have no weight (they stay behind when the body moves)')
        if many.any():
            probs.append(f'{name}: {int(many.sum())} points have more than four weights')
        if off.any():
            probs.append(f'{name}: the weights of {int(off.sum())} points do not add up to one')
        main = J[np.arange(len(J)), W.argmax(1)]
        far_lim = 0.25 * height
        # the bone of a joint runs to its first child joint
        child = {}
        for k, j in enumerate(joints):
            for c in doc['nodes'][j].get('children', []):
                if c in joints:
                    child.setdefault(k, joints.index(c))
        a = jpos[main]
        b = np.array([jpos[child[m]] if m in child else jpos[m] for m in main])
        ab = b - a
        u = np.clip(np.einsum('ij,ij->i', pos - a, ab) / np.maximum(np.einsum('ij,ij->i', ab, ab), 1e-12), 0, 1)
        dist = np.linalg.norm(pos - (a + u[:, None] * ab), axis=1)
        far = (dist > far_lim) & ~none
        if far.any():
            worst = np.bincount(main[far], minlength=len(names)).argmax()
            probs.append(f'{name}: {int(far.sum())} points are moved by a bone more than {far_lim * 100:.0f} cm away, most by {names[worst]}')
    tp = np.concatenate(tri_pos)
    skip = re.compile(r'(.*(grip|eye|leaf|end|top|jaw).*|root|armature|rig_root)', re.I)
    test = [k for k, n in enumerate(names) if not skip.fullmatch(n)]
    if test and len(tp) < 2_000_000:
        ins = np.zeros(len(test), bool)          # inside any one closed part (a joint is inside the body and the clothes)
        for part in tri_pos:
            ins |= inside(jpos[test], part)
        from scipy.spatial import cKDTree
        d, _ = cKDTree(tp.reshape(-1, 3)).query(jpos[test])
        out = [names[test[k]] for k in range(len(test)) if not ins[k] and d[k] > 0.02 * height]
        if out:
            probs.append(f'{len(out)} joints are outside the body: {", ".join(out[:8])}' + (' ...' if len(out) > 8 else ''))
    for p in probs:
        log(f'CHECK {Path(model).name}: {p}')
    if not probs:
        log(f'CHECK {Path(model).name}: right ({len(names)} bones)')
    if fix_out:
        mended = fix(doc, binc, height, facing)
        binc = compact(doc, binc)
        write_glb(fix_out, doc, binc)
        for m in mended:
            log(f'FIX {Path(model).name}: {m}')
    return probs, mended


def fix(doc, binc, height, facing):
    mended = []
    for ni, pr, pos, J, W in skinned(doc, binc):
        a = pr['attributes']
        name = doc['nodes'][ni].get('name', 'a mesh')
        s0 = W.sum(1)
        none = s0 < 1e-6
        changed = False
        if none.any() and (~none).any():
            from scipy.spatial import cKDTree
            _, k = cKDTree(pos[~none]).query(pos[none])
            src = np.nonzero(~none)[0][k]
            J[none], W[none] = J[src], W[src]
            mended.append(f'{name}: {int(none.sum())} points without weight took the weights of their nearest weighted point')
            changed = True
        if J.shape[1] > 4 or ((W > 1e-4).sum(1) > 4).any():
            o = np.argsort(-W, axis=1)[:, :4]
            J, W = np.take_along_axis(J, o, 1), np.take_along_axis(W, o, 1)
            mended.append(f'{name}: only the four largest weights kept')
            changed = True
        s = W.sum(1)
        if (np.abs(s - 1) > 1e-3).any():
            W = W / np.maximum(s, 1e-9)[:, None]
            mended.append(f'{name}: weights made to add up to one')
            changed = True
        if changed:
            a['JOINTS_0'] = acc_add(doc, binc, J[:, :4].astype(np.uint16), 'VEC4', 5123)
            a['WEIGHTS_0'] = acc_add(doc, binc, W[:, :4].astype(np.float32), 'VEC4')
            a.pop('JOINTS_1', None)
            a.pop('WEIGHTS_1', None)
    if height > 20:
        k = 0.001 if height > 300 else 0.01
        RC.scale(doc, binc, k)
        mended.append(f'made {"millimetres" if k == 0.001 else "centimetres"} into metres')
    if facing == '+Z':
        import retarget_clips as RT
        RT.turn_to_x(doc)
        mended.append('turned from facing +Z to facing +X')
    return mended


def clips(model, out, which=None, log=print):
    """our clips (rig_clips.py) on a model that passed the check"""
    cmd = [sys.executable, '-I', str(HERE / 'rig_clips.py'), str(model), '--out', str(out)]
    if which:
        cmd += ['--clips', which]
    r = sp.run(cmd, capture_output=True, text=True)
    log((r.stdout + r.stderr).strip()[-600:])
    return r.returncode


# ---------------------------------------------------------------- the foot rule

def slerp(q0, q1, u):
    d = np.einsum('ij,ij->i', q0, q1)
    q1 = np.where(d[:, None] < 0, -q1, q1)
    d = np.abs(d)
    th = np.arccos(np.clip(d, -1, 1))
    s = np.sin(th)
    small = s < 1e-6
    a = np.where(small, 1 - u, np.sin((1 - u) * th) / np.where(small, 1, s))
    b = np.where(small, u, np.sin(u * th) / np.where(small, 1, s))
    q = a[:, None] * q0 + b[:, None] * q1
    return q / np.linalg.norm(q, axis=1, keepdims=True)


def sample_channel(doc, binc, sampler, path, times):
    t = acc_read(doc, binc, sampler['input']).reshape(-1).astype(np.float64)
    v = acc_read(doc, binc, sampler['output']).astype(np.float64)
    if sampler.get('interpolation') == 'CUBICSPLINE':
        v = v.reshape(len(t), 3, -1)[:, 1]
    v = v.reshape(len(t), -1)
    k = np.clip(np.searchsorted(t, times, side='right') - 1, 0, len(t) - 1)
    k1 = np.minimum(k + 1, len(t) - 1)
    span = np.maximum(t[k1] - t[k], 1e-9)
    u = np.clip((times - t[k]) / span, 0, 1)
    if sampler.get('interpolation') == 'STEP':
        u = np.zeros_like(u)
    if path == 'rotation':
        return slerp(v[k], v[k1], u)
    return v[k] * (1 - u)[:, None] + v[k1] * u[:, None]


def mat_from(trs_t, trs_r, trs_s):
    T = len(trs_t)
    m = np.zeros((T, 4, 4))
    x, y, z, w = trs_r.T
    R = np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1),
                  np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1),
                  np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], 1)
    m[:, :3, :3] = R * trs_s[:, None, :]
    m[:, :3, 3] = trs_t
    m[:, 3, 3] = 1
    return m


class Clip:
    """one clip sampled at FPS: every node's local translation, rotation and scale, and world matrices on demand"""

    def __init__(self, doc, binc, anim, fps=FPS):
        self.doc, self.anim = doc, anim
        end = 0.0
        for s in anim['samplers']:
            a = doc['accessors'][s['input']]
            end = max(end, float(a['max'][0]) if 'max' in a else float(acc_read(doc, binc, s['input']).max()))
        self.times = np.arange(0, end + 1e-9, 1.0 / fps)
        if self.times[-1] < end - 1e-6:
            self.times = np.append(self.times, end)
        T = len(self.times)
        self.parent = {}
        for i, n in enumerate(doc['nodes']):
            for c in n.get('children', []):
                self.parent[c] = i
        self.local = {}
        for i, n in enumerate(doc['nodes']):
            if 'matrix' in n:
                m = np.array(n['matrix'], float).reshape(4, 4).T
                tr = m[:3, 3]
                sc = np.linalg.norm(m[:3, :3], axis=0)
                rq = RC.mat_quat(m[:3, :3] / sc)
            else:
                tr, rq, sc = n.get('translation', [0, 0, 0]), n.get('rotation', [0, 0, 0, 1]), n.get('scale', [1, 1, 1])
            self.local[i] = {'translation': np.tile(np.asarray(tr, float), (T, 1)), 'rotation': np.tile(np.asarray(rq, float), (T, 1)),
                             'scale': np.tile(np.asarray(sc, float), (T, 1))}
        for c in anim['channels']:
            node, path = c['target'].get('node'), c['target']['path']
            if node is None or path not in ('translation', 'rotation', 'scale'):
                continue
            self.local[node][path] = sample_channel(doc, binc, anim['samplers'][c['sampler']], path, self.times)
        self._world = {}

    def world(self, i):
        if i not in self._world:
            L = self.local[i]
            m = mat_from(L['translation'], L['rotation'], L['scale'])
            p = self.parent.get(i)
            self._world[i] = m if p is None else self.world(p) @ m
        return self._world[i]

    def forget(self):
        self._world = {}


def find_legs(doc):
    by = {n.get('name'): i for i, n in enumerate(doc['nodes'])}
    out = []
    for conv in LEGS:
        for s, S in (('l', 'Left'), ('r', 'Right')):
            names = [c.format(s=s, S=S) for c in conv]
            names = [n if n in by else 'mixamorig:' + n if 'mixamorig:' + n in by else n for n in names]
            if all(n in by for n in names[:3]):
                out.append({'side': s, 'hip': by[names[0]], 'knee': by[names[1]], 'ankle': by[names[2]],
                            'toe': by.get(names[3]), 'names': names})
        if out:
            return out
    return out


def ground_fn(ground, floor):
    """the height of the ground under points (x, z): flat at `floor`, or the highest triangle of a ground GLB under each"""
    if not ground:
        return lambda p: np.full(len(p), floor)
    gd, gb = read_glb(ground)
    tris = []
    for nd in gd['nodes']:
        if 'mesh' in nd:
            for pr in gd['meshes'][nd['mesh']]['primitives']:
                pos = acc_read(gd, gb, pr['attributes']['POSITION']).astype(np.float64)
                if 'translation' in nd:
                    pos = pos + np.asarray(nd['translation'], float)
                t = acc_read(gd, gb, pr['indices'], as_float=False).reshape(-1, 3).astype(np.int64)
                tris.append(pos[t])
    tp = np.concatenate(tris)

    def at(p):
        out = np.full(len(p), -np.inf)
        a, b, c = tp[:, 0], tp[:, 1], tp[:, 2]
        for k, q in enumerate(p):
            v0, v1, v2 = b[:, [0, 2]] - a[:, [0, 2]], c[:, [0, 2]] - a[:, [0, 2]], q[[0, 2]] - a[:, [0, 2]]
            den = v0[:, 0] * v1[:, 1] - v1[:, 0] * v0[:, 1]
            ok = np.abs(den) > 1e-12
            den = np.where(ok, den, 1)
            l1 = (v2[:, 0] * v1[:, 1] - v1[:, 0] * v2[:, 1]) / den
            l2 = (v0[:, 0] * v2[:, 1] - v2[:, 0] * v0[:, 1]) / den
            hit = ok & (l1 >= -1e-9) & (l2 >= -1e-9) & (l1 + l2 <= 1 + 1e-9)
            if hit.any():
                y = a[hit, 1] + l1[hit] * (b[hit, 1] - a[hit, 1]) + l2[hit] * (c[hit, 1] - a[hit, 1])
                below = y[y <= q[1] + 0.3]
                out[k] = below.max() if len(below) else y.min()
        return np.where(np.isfinite(out), out, floor)
    return at


def rot_between(a, b):
    """the smallest rotation (3x3, one per row) that turns directions a into b"""
    a = a / np.linalg.norm(a, axis=1, keepdims=True)
    b = b / np.linalg.norm(b, axis=1, keepdims=True)
    v = np.cross(a, b)
    c = np.einsum('ij,ij->i', a, b)
    vx = np.zeros((len(a), 3, 3))
    vx[:, 0, 1], vx[:, 0, 2], vx[:, 1, 0], vx[:, 1, 2], vx[:, 2, 0], vx[:, 2, 1] = -v[:, 2], v[:, 1], v[:, 2], -v[:, 0], -v[:, 1], v[:, 0]
    k = 1 / np.maximum(1 + c, 1e-9)
    return np.eye(3)[None] + vx + vx @ vx * k[:, None, None]


def rot3(m):
    r = m[:, :3, :3]
    return r / np.linalg.norm(r, axis=1, keepdims=True)


def quat_of(R):
    return np.array([RC.mat_quat(r) for r in R])


def stance(clip, leg, ground, travel=None):
    """for every frame: is the foot standing, which joint is lowest (0 ankle, 1 toe), the height of each above the ground.
    travel (T, 3): how far a clip made on the spot has carried the body; the feet are seen as they move over the ground"""
    joints = [leg['ankle']] + ([leg['toe']] if leg['toe'] is not None else [])
    P = np.stack([clip.world(j)[:, :3, 3] for j in joints], 1)          # (T, k, 3)
    if travel is not None:
        P = P + travel[:, None, :]
    H = np.stack([P[:, k, 1] - ground(P[:, k]) for k in range(P.shape[1])], 1)
    low = H.argmin(1)
    lp = P[np.arange(len(P)), low]
    dt = np.gradient(clip.times) if len(clip.times) > 1 else np.ones(1)
    v = np.linalg.norm(np.gradient(lp, axis=0), axis=1) / np.maximum(dt, 1e-9)
    st = (H[np.arange(len(H)), low] < STAND_H) & (v < STAND_V)
    for k in range(1, len(st) - 1):          # a single frame on its own is not a step
        if st[k] and not st[k - 1] and not st[k + 1]:
            st[k] = False
    return st, low, P, H


def solve_leg(clip, leg, target_ankle):
    """new world rotations (T, 3, 3) for hip, knee and ankle that bring the ankle to target, the foot keeping its turn"""
    h = clip.world(leg['hip'])[:, :3, 3]
    k = clip.world(leg['knee'])[:, :3, 3]
    a = clip.world(leg['ankle'])[:, :3, 3]
    la, lb = np.linalg.norm(k - h, axis=1), np.linalg.norm(a - k, axis=1)
    d = target_ankle - h
    c = np.linalg.norm(d, axis=1)
    cmax = REACH * (la + lb)
    over = c > cmax
    d = np.where(over[:, None], d / np.maximum(c, 1e-9)[:, None] * cmax[:, None], d)
    c = np.minimum(c, cmax)
    t = h + d
    ax = d / np.maximum(c, 1e-9)[:, None]
    x = (la ** 2 - lb ** 2 + c ** 2) / (2 * np.maximum(c, 1e-9))
    y = np.sqrt(np.maximum(la ** 2 - x ** 2, 0))
    pole = (k - h) - np.einsum('ij,ij->i', k - h, ax)[:, None] * ax
    pole /= np.maximum(np.linalg.norm(pole, axis=1), 1e-9)[:, None]
    k2 = h + ax * x[:, None] + pole * y[:, None]
    Wh, Wk, Wa = rot3(clip.world(leg['hip'])), rot3(clip.world(leg['knee'])), rot3(clip.world(leg['ankle']))
    R1 = rot_between(k - h, k2 - h)
    a1 = h + np.einsum('tij,tj->ti', R1, a - h)
    k1 = h + np.einsum('tij,tj->ti', R1, k - h)
    R2 = rot_between(a1 - k1, t - k2)
    return R1 @ Wh, R2 @ R1 @ Wk, Wa, over


def feet(model, out, which=None, ground=None, let_go=LET_GO, log=print):
    """the foot rule on every recorded clip of a model; {clip: numbers}"""
    doc, binc = read_glb(model)
    legs = find_legs(doc)
    if not legs:
        raise SystemExit('no legs found by name (leg_1_l / thigh_l / LeftUpLeg ...): the foot rule has nothing to hold')
    rig = RC.Rig(doc)
    floor = rig.floor
    gfn = ground_fn(ground, floor)
    ex = (doc.get('extras') or {}).get('clips') or {}
    retargeted = ex.get('retargeted') or {}
    speeds = ex.get('walk_speeds_mps') or {}
    fwd = np.zeros(3)
    for leg in legs:                    # the way the body faces: from the ankles to the toes at rest, else +X (sheet3d's)
        if leg['toe'] is not None:
            fwd += rig.pos(leg['toe']) - rig.pos(leg['ankle'])
    fwd[1] = 0
    forward = fwd / np.linalg.norm(fwd) if np.linalg.norm(fwd) > 1e-6 else np.array([1.0, 0, 0])
    report = {}
    for anim in doc.get('animations', []):
        name = anim.get('name', '')
        recorded = name in retargeted or name not in OUR_CLIPS
        if (which and name not in which) or (not which and not recorded):
            continue
        clip = Clip(doc, binc, anim)
        T = len(clip.times)
        if T < 3:
            continue
        # a clip made on the spot (its hips don't travel) walks at the speed retarget_clips wrote down: the feet are judged
        # over the ground as if the body went forward at that speed
        speed = float((retargeted.get(name) or {}).get('speed_mps') or speeds.get(name) or 0.0)
        hips = clip.world(legs[0]['hip'])[:, :3, 3]
        went = np.linalg.norm((hips[-1] - hips[0])[[0, 2]])
        travel = None
        if speed > 0 and went < 0.25 * speed * clip.times[-1]:
            travel = np.outer(clip.times, forward * speed)
        new_local = {}
        stats = {'stand_frames': 0, 'slide_mm_before': [], 'slide_mm_after': [], 'jump_mm': 0.0, 'reach_clamped': 0}
        plans = []
        for leg in legs:
            st, low, P, H = stance(clip, leg, gfn, travel)
            delta = np.zeros((T, 3))
            cur = np.zeros(3)
            held, hold_j, since = None, None, 0
            release_from, rel_k = None, 0
            for f in range(T):
                if st[f]:
                    if held is None or low[f] != hold_j:
                        hold_j, held = low[f], P[f, low[f]] + cur           # take the foot where it is now, no jump
                    cur = held - P[f, hold_j]
                    release_from, rel_k = None, 0
                else:
                    if held is not None:
                        release_from, rel_k, held = cur.copy(), 0, None
                    if release_from is not None:
                        rel_k += 1
                        u = min(1.0, rel_k / max(let_go, 1))
                        cur = release_from * (1 - (3 * u * u - 2 * u ** 3))
                        if u >= 1:
                            release_from = None
                delta[f] = cur
            plans.append((leg, st, low, P, delta))
            # letting go: how far the corrected foot moves from one frame to the next beyond the recording, once it lifts
            jump = np.linalg.norm(np.diff(delta, axis=0), axis=1)[~st[1:]]
            stats['jump_mm'] = max(stats['jump_mm'], float(jump.max() * 1000) if len(jump) else 0.0)
            ank = clip.world(leg['ankle'])[:, :3, 3]
            Wh, Wk, Wa, over = solve_leg(clip, leg, ank + delta)
            stats['reach_clamped'] += int(over.sum())
            ph = clip.parent.get(leg['hip'])
            Wp = rot3(clip.world(ph)) if ph is not None else np.tile(np.eye(3), (T, 1, 1))
            moved = np.linalg.norm(delta, axis=1) > 1e-7
            for node, R in ((leg['hip'], np.einsum('tji,tjk->tik', Wp, Wh)), (leg['knee'], np.einsum('tji,tjk->tik', Wh, Wk)),
                            (leg['ankle'], np.einsum('tji,tjk->tik', Wk, Wa))):
                q = quat_of(R)
                old = clip.local[node]['rotation']
                q = np.where(moved[:, None], q, old)
                q = np.where((np.einsum('ij,ij->i', q, old) < 0)[:, None], -q, q)
                new_local[node] = q
        # measure: the held joint's slide while standing, before and after; knees
        knee_before = {}
        for leg, st, low, P, delta in plans:
            hk = [clip.world(leg[j])[:, :3, 3] for j in ('hip', 'knee', 'ankle')]
            knee_before[leg['side']] = angle(*hk)
        old_rot = {n: clip.local[n]['rotation'].copy() for n in new_local}
        for n, q in new_local.items():
            clip.local[n]['rotation'] = q
        clip.forget()
        for leg, st, low, P, delta in plans:
            joints = [leg['ankle']] + ([leg['toe']] if leg['toe'] is not None else [])
            P2 = np.stack([clip.world(j)[:, :3, 3] for j in joints], 1)
            if travel is not None:
                P2 = P2 + travel[:, None, :]
            for f in range(1, T):
                if st[f] and st[f - 1] and low[f] == low[f - 1]:
                    stats['slide_mm_before'].append(np.linalg.norm(P[f, low[f]] - P[f - 1, low[f]]) * 1000)
                    stats['slide_mm_after'].append(np.linalg.norm(P2[f, low[f]] - P2[f - 1, low[f]]) * 1000)
            stats['stand_frames'] += int(st.sum())
            hk = [clip.world(leg[j])[:, :3, 3] for j in ('hip', 'knee', 'ankle')]
            ka = angle(*hk)
            kb = knee_before[leg['side']]
            stats.setdefault('knee_change_deg', []).append(float(np.abs(ka - kb).mean()))
            stats.setdefault('knee_speed_before', []).append(float(np.abs(np.diff(kb)).max()))
            stats.setdefault('knee_speed_after', []).append(float(np.abs(np.diff(ka)).max()))
        for n, q in old_rot.items():
            clip.local[n]['rotation'] = q
        # write the new rotations as channels at the sampled times
        tin = acc_add(doc, binc, clip.times.astype(np.float32).reshape(-1, 1), 'SCALAR')
        doc['accessors'][tin].update(min=[float(clip.times[0])], max=[float(clip.times[-1])])
        for node, q in new_local.items():
            out_ = acc_add(doc, binc, q.astype(np.float32), 'VEC4')
            for c in anim['channels']:
                if c['target'].get('node') == node and c['target']['path'] == 'rotation':
                    anim['samplers'].append({'input': tin, 'output': out_, 'interpolation': 'LINEAR'})
                    c['sampler'] = len(anim['samplers']) - 1
                    break
            else:
                anim['samplers'].append({'input': tin, 'output': out_, 'interpolation': 'LINEAR'})
                anim['channels'].append({'sampler': len(anim['samplers']) - 1, 'target': {'node': node, 'path': 'rotation'}})
        used = {c['sampler'] for c in anim['channels']}
        keep = sorted(used)
        remap = {o: n for n, o in enumerate(keep)}
        anim['samplers'] = [anim['samplers'][o] for o in keep]
        for c in anim['channels']:
            c['sampler'] = remap[c['sampler']]
        sb, sa = stats.pop('slide_mm_before'), stats.pop('slide_mm_after')
        r = {'stand_frames': stats['stand_frames'], 'slide_mm_per_frame_before': round(float(np.mean(sb)), 3) if sb else 0.0,
             'slide_mm_per_frame_after': round(float(np.mean(sa)), 3) if sa else 0.0, 'let_go_jump_mm': round(stats['jump_mm'], 2),
             'knee_change_deg': round(float(np.mean(stats.get('knee_change_deg', [0]))), 2),
             'knee_fastest_deg_per_frame_before': round(float(max(stats.get('knee_speed_before', [0]))), 2),
             'knee_fastest_deg_per_frame_after': round(float(max(stats.get('knee_speed_after', [0]))), 2),
             'reach_clamped_frames': stats['reach_clamped'], 'on_the_spot_at_mps': round(speed, 3) if travel is not None else None}
        report[name] = r
        log(f"FEET {name}: {r['stand_frames']} standing frames; slide {r['slide_mm_per_frame_before']:.2f} -> "
            f"{r['slide_mm_per_frame_after']:.2f} mm a frame; knees moved {r['knee_change_deg']:.1f} degrees on average, fastest "
            f"{r['knee_fastest_deg_per_frame_before']:.1f} -> {r['knee_fastest_deg_per_frame_after']:.1f} degrees a frame; "
            f"letting go jumps at most {r['let_go_jump_mm']:.1f} mm")
    binc = compact(doc, binc)
    doc.setdefault('extras', {}).setdefault('anim3d', {})['feet'] = {'rule': {'stand_below_m': STAND_H, 'slower_than_mps': STAND_V,
                                                                              'reach': REACH, 'let_go_frames': let_go},
                                                                     'clips': report}
    write_glb(out, doc, binc)
    return report


def angle(h, k, a):
    u, v = h - k, a - k
    c = np.einsum('ij,ij->i', u, v) / np.maximum(np.linalg.norm(u, axis=1) * np.linalg.norm(v, axis=1), 1e-12)
    return np.degrees(np.arccos(np.clip(c, -1, 1)))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('check'); c.add_argument('model'); c.add_argument('--fix', action='store_true'); c.add_argument('--out')
    k = sub.add_parser('clips'); k.add_argument('model'); k.add_argument('--out', required=True); k.add_argument('--clips')
    f = sub.add_parser('feet'); f.add_argument('model'); f.add_argument('--out', required=True); f.add_argument('--clips')
    f.add_argument('--ground'); f.add_argument('--let-go', type=int, default=LET_GO); f.add_argument('--report')
    x = ap.parse_args(argv)
    if x.cmd == 'check':
        if x.fix and not x.out:
            ap.error('--fix needs --out')
        probs, _ = check(x.model, x.out if x.fix else None)
        return 1 if probs else 0
    if x.cmd == 'clips':
        return clips(x.model, x.out, x.clips)
    rep = feet(x.model, x.out, x.clips.split(',') if x.clips else None, x.ground, x.let_go)
    if x.report:
        Path(x.report).write_text(json.dumps(rep, indent=1), encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
