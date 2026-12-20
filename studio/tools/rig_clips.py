"""Add idle, walk and talk animation clips to a character GLB, made from its skeleton's shape (no motion capture).

    python -I tools/rig_clips.py MODEL.glb --out MODEL_ANIM.glb [--clips idle,walk,talk] [--report clips.json]

Works on two kinds of rig, found by the node names:
  * a sheet3d (Sculpta) skeleton: spine_1, spine_2, neck, head, clavicle_*, arm_1_* -> arm_2_* -> hand_*, leg_1_* -> leg_2_* ->
    leg_3_* (legs and arms of four-legged builds are told apart by whether the chain reaches the floor);
  * a rigid stand-in made of parts with pivots (tools/script3d.py): leg_l, leg_r, arm_l, arm_r, head (and head_*, parts
    that move with the head), or leg_fl, leg_fr, leg_bl, leg_br for four legs. A node "rig_root" is added above them.

Axes: glTF, Y up, the character faces +X, its left is -Z (sheet3d's convention). Every joint's rest rotation is kept;
a clip turns a joint by a small rotation in the axes of its rest pose:
  * idle (3 s loop): arms lowered from the A-pose to the sides, a slow breath in the chest, the head looking a little
    left and right;
  * walk, walk_slow, walk_fast (one stride cycle each, loops; the same stride at three cadences): legs swing about the hips with the knee bending on the forward swing, arms swing
    against the legs, the body bobs twice per cycle and the chest turns a little. Four legs move in diagonal pairs.
    The stride length and the cycle time come from the leg length, so script3d can match the walk to the move's speed;
  * talk (2 s loop): idle plus head nods and one forearm gesturing.
The cycle length and stride length go in the GLB's extras (`clips`), so the shot step can work out speed.
"""
import argparse, json, math, re, struct, sys
from pathlib import Path

import numpy as np

FPS = 24
WALKS = {'walk_slow': 1.4, 'walk': 1.0, 'walk_fast': 0.75}     # the same stride at three cadences; the shot picks the nearest speed


# ---------------------------------------------------------------- GLB in and out
def read_glb(path):
    b = Path(path).read_bytes()
    off, doc, binc = 12, None, b''
    while off < len(b):
        clen, ctype = struct.unpack_from('<I4s', b, off)
        if ctype == b'JSON':
            doc = json.loads(b[off + 8:off + 8 + clen].decode('utf-8'))
        elif ctype == b'BIN\x00':
            binc = b[off + 8:off + 8 + clen]
        off += 8 + clen
    return doc, bytearray(binc)


def write_glb(path, doc, binc):
    while len(binc) % 4:
        binc.append(0)
    doc['buffers'] = [{'byteLength': len(binc)}]
    j = json.dumps(doc, separators=(',', ':')).encode('utf-8')
    j += b' ' * ((4 - len(j) % 4) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(j) + 8 + len(binc)))
        f.write(struct.pack('<I4s', len(j), b'JSON')); f.write(j)
        f.write(struct.pack('<I4s', len(binc), b'BIN\x00')); f.write(bytes(binc))


def add_accessor(doc, binc, arr, typ):
    arr = np.ascontiguousarray(arr, dtype=np.float32)
    while len(binc) % 4:
        binc.append(0)
    off = len(binc)
    binc.extend(arr.tobytes())
    doc.setdefault('bufferViews', []).append({'buffer': 0, 'byteOffset': off, 'byteLength': arr.nbytes})
    acc = {'bufferView': len(doc['bufferViews']) - 1, 'componentType': 5126, 'count': int(arr.shape[0]), 'type': typ}
    if typ == 'SCALAR':
        acc['min'] = [float(arr.min())]; acc['max'] = [float(arr.max())]
    doc.setdefault('accessors', []).append(acc)
    return len(doc['accessors']) - 1


def compact(doc, binc):
    """Drop accessors and buffer views nothing refers to any more, and the bytes they held. Index order is kept.
    Files with sparse accessors or buffer extensions are left as they are."""
    if any(acc.get('sparse') for acc in doc.get('accessors', [])) or doc.get('extensionsUsed'):
        return binc
    used = set()
    for m in doc.get('meshes', []):
        for pr in m.get('primitives', []):
            used.update(pr.get('attributes', {}).values())
            if 'indices' in pr:
                used.add(pr['indices'])
            for t in pr.get('targets', []):
                used.update(t.values())
    for sk in doc.get('skins', []):
        if 'inverseBindMatrices' in sk:
            used.add(sk['inverseBindMatrices'])
    for an in doc.get('animations', []):
        for sm in an.get('samplers', []):
            used.update((sm['input'], sm['output']))
    accs = doc.get('accessors', [])
    amap = {old: new for new, old in enumerate(i for i in range(len(accs)) if i in used)}
    views_used = {accs[i]['bufferView'] for i in amap if 'bufferView' in accs[i]}
    views_used |= {im['bufferView'] for im in doc.get('images', []) if 'bufferView' in im}
    views = doc.get('bufferViews', [])
    vmap, out, new_views = {}, bytearray(), []
    for i, v in enumerate(views):
        if i not in views_used:
            continue
        while len(out) % 4:
            out.append(0)
        start = v.get('byteOffset', 0)
        nv = dict(v, byteOffset=len(out))
        out.extend(binc[start:start + v['byteLength']])
        vmap[i] = len(new_views)
        new_views.append(nv)
    doc['bufferViews'] = new_views
    new_accs = []
    for old in sorted(amap):
        acc = dict(accs[old])
        if 'bufferView' in acc:
            acc['bufferView'] = vmap[acc['bufferView']]
        new_accs.append(acc)
    doc['accessors'] = new_accs
    for im in doc.get('images', []):
        if 'bufferView' in im:
            im['bufferView'] = vmap[im['bufferView']]
    for m in doc.get('meshes', []):
        for pr in m.get('primitives', []):
            pr['attributes'] = {k: amap[v] for k, v in pr.get('attributes', {}).items()}
            if 'indices' in pr:
                pr['indices'] = amap[pr['indices']]
            if 'targets' in pr:
                pr['targets'] = [{k: amap[v] for k, v in t.items()} for t in pr['targets']]
    for sk in doc.get('skins', []):
        if 'inverseBindMatrices' in sk:
            sk['inverseBindMatrices'] = amap[sk['inverseBindMatrices']]
    for an in doc.get('animations', []):
        for sm in an.get('samplers', []):
            sm['input'], sm['output'] = amap[sm['input']], amap[sm['output']]
    return out


# ---------------------------------------------------------------- small rotation maths (quaternions x, y, z, w)
def q_axis(axis, deg):
    a = np.asarray(axis, float)
    n = np.linalg.norm(a)
    if n < 1e-12 or abs(deg) < 1e-12:
        return np.array([0.0, 0.0, 0.0, 1.0])
    a = a / n
    h = math.radians(deg) / 2
    return np.array([*(a * math.sin(h)), math.cos(h)])


def q_mul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return np.array([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz])


def q_mat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def local_matrix(n):
    if 'matrix' in n:
        return np.array(n['matrix'], float).reshape(4, 4).T
    m = np.eye(4)
    r = q_mat(n.get('rotation', [0, 0, 0, 1]))
    s = np.diag(n.get('scale', [1, 1, 1]))
    m[:3, :3] = r @ s
    m[:3, 3] = n.get('translation', [0, 0, 0])
    return m


# ---------------------------------------------------------------- the rig
class Rig:
    def __init__(self, doc):
        self.doc = doc
        nodes = doc['nodes']
        self.parent = {}
        for i, n in enumerate(nodes):
            for c in n.get('children', []):
                self.parent[c] = i
        self.world = {}
        for i in range(len(nodes)):
            self.world[i] = self._world(i)
        self.by_name = {}
        for i, n in enumerate(nodes):
            self.by_name.setdefault(n.get('name', ''), i)
        # height from the meshes' bounds, in world space (lowest point = the floor)
        ys = []
        for i, n in enumerate(nodes):
            if 'mesh' in n:
                for p in doc['meshes'][n['mesh']]['primitives']:
                    a = doc['accessors'][p['attributes']['POSITION']]
                    if 'min' in a and 'max' in a:
                        w = self.world[i] if 'skin' not in n else np.eye(4)
                        for c in (a['min'], a['max']):
                            ys.append((w @ np.array([*c, 1.0]))[1])
        self.floor = min(ys) if ys else 0.0
        self.height = (max(ys) - self.floor) if ys else 1.0

    def _world(self, i):
        m = local_matrix(self.doc['nodes'][i])
        p = self.parent.get(i)
        return m if p is None else self._world(p) @ m

    def pos(self, i):
        return self.world[i][:3, 3]

    def idx(self, name):
        return self.by_name.get(name)

    def rest_rot(self, i):
        n = self.doc['nodes'][i]
        if 'matrix' in n:
            m = local_matrix(n)[:3, :3]
            m = m / np.linalg.norm(m, axis=0)
            return mat_quat(m)
        return np.array(n.get('rotation', [0, 0, 0, 1]), float)

    def rest_trans(self, i):
        n = self.doc['nodes'][i]
        if 'matrix' in n:
            return local_matrix(n)[:3, 3]
        return np.array(n.get('translation', [0, 0, 0]), float)


def mat_quat(m):
    tr = m[0, 0] + m[1, 1] + m[2, 2]
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2
        return np.array([(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, 0.25 * s])
    i = int(np.argmax([m[0, 0], m[1, 1], m[2, 2]]))
    j, k = (i + 1) % 3, (i + 2) % 3
    s = math.sqrt(1.0 + m[i, i] - m[j, j] - m[k, k]) * 2
    q = np.zeros(4)
    q[i] = 0.25 * s; q[j] = (m[j, i] + m[i, j]) / s; q[k] = (m[k, i] + m[i, k]) / s; q[3] = (m[k, j] - m[j, k]) / s
    return q


def find_limbs(rig):
    """{'legs': [{'side', 'front', 'chain': [node...]}], 'arms': [...]}, root node, chest, neck, head nodes"""
    nodes = rig.doc['nodes']
    chains = {}
    for i, n in enumerate(nodes):
        name = n.get('name', '')
        m = re.fullmatch(r'(arm|leg)_(\d)_([lr])', name)
        if m:
            chains.setdefault((m.group(1), m.group(3)), []).append((int(m.group(2)), i))
            continue
        m = re.fullmatch(r'(arm|leg)_(l|r|fl|fr|bl|br)', name)
        if m:
            chains.setdefault((m.group(1), m.group(2)), []).append((1, i))
    limbs = {'legs': [], 'arms': []}
    H = rig.height
    for (kind, side), lst in chains.items():
        lst = [i for _, i in sorted(lst)]
        end = lst[-1]
        # the chain's lowest point: the end joint, or for a rigid part its mesh bottom
        low = rig.pos(end)[1]
        n = nodes[end]
        if 'mesh' in n:
            for p in rig.doc['meshes'][n['mesh']]['primitives']:
                a = rig.doc['accessors'][p['attributes']['POSITION']]
                if 'min' in a:
                    low = min(low, (rig.world[end] @ np.array([*a['min'], 1.0]))[1])
        if kind == 'arm' and 'hand_' + side[-1] in rig.by_name and len(side) == 1:
            hand = rig.idx('hand_' + side)
            if hand is not None:
                low = min(low, rig.pos(hand)[1])
        touches = low - rig.floor < 0.12 * H
        entry = {'kind': kind, 'side': side[-1], 'chain': lst, 'front': rig.pos(lst[0])[0] > 0.02 * H or side.startswith('f'),
                 'length': float(rig.pos(lst[0])[1] - low), 'touches': touches}
        (limbs['legs'] if touches else limbs['arms']).append(entry)
    return limbs


# ---------------------------------------------------------------- the clips
DOWN = np.array([0.0, -1.0, 0.0])
LATERAL = np.array([0.0, 0.0, 1.0])      # turning about +Z swings a hanging limb toward +X (forward)
UP = np.array([0.0, 1.0, 0.0])


def arm_down(rig, arm):
    """Rotation that brings an A-pose arm to hang about 8 degrees out from the body."""
    a = rig.pos(arm['chain'][0])
    end = rig.idx('hand_' + arm['side']) if len(arm['chain']) > 1 else None
    b = rig.pos(end) if end is not None else rig.pos(arm['chain'][-1])
    if end is None and len(arm['chain']) == 1:      # rigid arm part: its mesh hangs from the pivot
        b = a + DOWN * 0.3 * rig.height
        return np.array([0.0, 0.0, 0.0, 1.0]), 0.0
    d = b - a
    d[0] = 0.0                                     # only the out-from-the-body part (the Y-Z plane)
    n = np.linalg.norm(d)
    if n < 1e-9:
        return np.array([0.0, 0.0, 0.0, 1.0]), 0.0
    d /= n
    ang = math.degrees(math.acos(max(-1.0, min(1.0, float(d @ DOWN)))))
    if ang < 12:
        return np.array([0.0, 0.0, 0.0, 1.0]), 0.0
    axis = np.cross(d, DOWN)
    return q_axis(axis, ang - 8.0), ang - 8.0


def build_clips(rig, limbs, which):
    H = rig.height
    legs, arms = limbs['legs'], limbs['arms']
    quad = len(legs) >= 4
    leg_len = max([l['length'] for l in legs] + [0.45 * H])
    cycle = round(1.05 * math.sqrt(max(0.2, leg_len) / 0.9), 3)          # seconds per stride cycle (two steps)
    swing = 24.0 if not quad else 20.0
    stride = 2 * 2 * leg_len * math.sin(math.radians(swing)) * 0.9      # metres per cycle (two steps)
    downs = {id(a): arm_down(rig, a) for a in arms}
    root = rig.idx('spine_1') if rig.idx('spine_1') is not None else rig.idx('rig_root')
    chest = rig.idx('spine_2')
    head = rig.idx('head')
    heads = [i for i, n in enumerate(rig.doc['nodes']) if n.get('name', '').startswith('head_')]   # stand-in parts that move with the head

    lengths = {'idle': 3.0, 'talk': 2.0, **{w: round(cycle * k, 3) for w, k in WALKS.items()}}

    def pose(clip, t):
        """{node: delta quaternion} and the root's translation offset at time t"""
        rot, off = {}, np.zeros(3)

        def add(i, q):
            if i is None:
                return
            rot[i] = q_mul(rot.get(i, np.array([0.0, 0.0, 0.0, 1.0])), q)
        if clip.startswith('walk'):
            p = 2 * math.pi * t / lengths[clip]           # the clip's own (rounded) length, so it loops exactly
            for leg in legs:
                ph = 0.0 if leg['side'] == 'l' else math.pi
                if quad and not leg['front']:
                    ph += math.pi                                     # diagonal pairs
                s = math.sin(p + ph)
                add(leg['chain'][0], q_axis(LATERAL, swing * s))
                if len(leg['chain']) > 1:
                    bend = 8 + 32 * max(0.0, math.sin(p + ph + 1.2))     # the knee folds while the leg swings forward
                    add(leg['chain'][1], q_axis(LATERAL, -bend if not (quad and leg['front']) else bend))
                if len(leg['chain']) > 2:
                    add(leg['chain'][2], q_axis(LATERAL, 10 * max(0.0, math.sin(p + ph + 2.4))))
            for arm in arms:
                q0, _ = downs[id(arm)]
                ph = math.pi if arm['side'] == 'l' else 0.0           # against the leg on its side
                add(arm['chain'][0], q_mul(q_axis(LATERAL, 18 * math.sin(p + ph)), q0))
                if len(arm['chain']) > 1:
                    add(arm['chain'][1], q_axis(LATERAL, 12 + 8 * max(0.0, math.sin(p + ph))))
            off = np.array([0.0, 0.018 * H * math.cos(2 * p) - 0.01 * H, 0.0])
            add(chest, q_axis(UP, 4 * math.sin(p)))
            add(head, q_axis(UP, -3 * math.sin(p)))
            for hp in heads:
                add(hp, q_axis(UP, -3 * math.sin(p)))
        else:
            T = 3.0 if clip == 'idle' else 2.0
            p = 2 * math.pi * t / T
            for arm in arms:
                q0, _ = downs[id(arm)]
                add(arm['chain'][0], q_mul(q_axis(LATERAL, 2 * math.sin(p + (0 if arm['side'] == 'l' else 1.5))), q0))
                if len(arm['chain']) > 1:
                    add(arm['chain'][1], q_axis(LATERAL, 10))
            add(chest, q_axis(LATERAL, 1.5 * math.sin(p)))
            look = 5 * math.sin(p) if clip == 'idle' else 3 * math.sin(p)
            nod = 0.0 if clip == 'idle' else -6 * (0.5 + 0.5 * math.sin(2 * p))
            for hp in [head] + heads:
                add(hp, q_mul(q_axis(UP, look), q_axis(LATERAL, nod)))
            off = np.array([0.0, 0.004 * H * math.sin(p), 0.0])
            if clip == 'talk' and arms:
                arm = next((a for a in arms if a['side'] == 'r'), arms[0])
                g = 0.5 + 0.5 * math.sin(2 * p)
                add(arm['chain'][0], q_axis(LATERAL, 14 * g))
                if len(arm['chain']) > 1:
                    add(arm['chain'][1], q_axis(LATERAL, 30 + 25 * g))
        return rot, off

    clips = {}
    for c in which:
        L = lengths[c]
        n = max(2, int(round(L * FPS)))
        ts = np.linspace(0.0, L, n + 1)
        frames = [pose(c, float(t)) for t in ts]
        clips[c] = {'times': ts, 'frames': frames}
    meta = {'cycle_s': cycle, 'stride_m': round(stride, 4),
            'walk_speeds_mps': {w: round(stride / lengths[w], 3) for w in WALKS}, 'leg_m': round(leg_len, 4), 'height_m': round(H, 4),
            'four_legs': quad, 'legs': len(legs), 'arms': len(arms), 'arms_lowered_deg': [round(downs[id(a)][1], 1) for a in arms]}
    return clips, root, meta


def add_rigid_root(doc):
    """A stand-in has its parts at the top of the scene: put them under one node, so the body can bob."""
    sc = doc['scenes'][doc.get('scene', 0)]
    doc['nodes'].append({'name': 'rig_root', 'children': list(sc['nodes'])})
    sc['nodes'] = [len(doc['nodes']) - 1]
    return len(doc['nodes']) - 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('model'); ap.add_argument('--out', required=True); ap.add_argument('--clips', default='idle,walk_slow,walk,walk_fast,talk')
    ap.add_argument('--report')
    a = ap.parse_args()
    doc, binc = read_glb(a.model)
    if doc.get('animations'):
        n0 = len(doc['animations'])
        doc['animations'] = [x for x in doc['animations'] if x.get('name') not in a.clips.split(',')]
        if len(doc['animations']) < n0:     # clips made by an earlier run: drop their data too, so a re-run gives the same file
            binc = compact(doc, binc)
    if 'spine_1' not in {n.get('name') for n in doc['nodes']} and 'rig_root' not in {n.get('name') for n in doc['nodes']}:
        add_rigid_root(doc)
    rig = Rig(doc)
    limbs = find_limbs(rig)
    if not limbs['legs']:
        print(f'CLIPS {a.model}: no legs found (names leg_1_l / leg_l ...), nothing added')
        return 1
    clips, root, meta = build_clips(rig, limbs, a.clips.split(','))
    anims = doc.setdefault('animations', [])
    for name, c in clips.items():
        tin = add_accessor(doc, binc, c['times'], 'SCALAR')
        samplers, channels = [], []
        joints = sorted({i for rot, _ in c['frames'] for i in rot})
        for i in joints:
            r0 = rig.rest_rot(i)
            vals = []
            for rot, _ in c['frames']:
                q = q_mul(r0, rot.get(i, np.array([0.0, 0.0, 0.0, 1.0])))
                if vals and float(np.dot(vals[-1], q)) < 0:
                    q = -q
                vals.append(q / np.linalg.norm(q))
            samplers.append({'input': tin, 'output': add_accessor(doc, binc, np.array(vals), 'VEC4'), 'interpolation': 'LINEAR'})
            channels.append({'sampler': len(samplers) - 1, 'target': {'node': i, 'path': 'rotation'}})
        if root is not None:
            t0 = rig.rest_trans(root)
            vals = np.array([t0 + off for _, off in c['frames']])
            samplers.append({'input': tin, 'output': add_accessor(doc, binc, vals, 'VEC3'), 'interpolation': 'LINEAR'})
            channels.append({'sampler': len(samplers) - 1, 'target': {'node': root, 'path': 'translation'}})
        anims.append({'name': name, 'samplers': samplers, 'channels': channels})
    doc.setdefault('extras', {})['clips'] = {'lengths_s': {k: round(float(v['times'][-1]), 4) for k, v in clips.items()},
                                             'walk_stride_m': meta['stride_m'], 'walk_speeds_mps': meta['walk_speeds_mps']}
    write_glb(a.out, doc, binc)
    meta['clips'] = {k: round(float(v['times'][-1]), 3) for k, v in clips.items()}
    if a.report:
        Path(a.report).write_text(json.dumps(meta, indent=1), encoding='utf-8')
    print(f'CLIPS {Path(a.out).name}: {", ".join(clips)}; {meta["legs"]} legs, {meta["arms"]} arms, walk cycle {meta["cycle_s"]} s '
          f'for {meta["stride_m"]} m, arms lowered {meta["arms_lowered_deg"]} degrees')
    return 0


if __name__ == '__main__':
    sys.exit(main())
