"""Bones: add, move, remove, rename and reweight the joints of a skinned character GLB, from a small JSON spec that a
person or an LLM writes. The spec is kept with the project and applied again after every model build, so edits last.

    python -I tools/bones.py list  MODEL.glb [--json]                     bones, where they are, how much mesh each moves
    python -I tools/bones.py face  MODEL.glb --spec SPEC.json [--picture FACE.png] [--eyes 0|1|2]
                                                                         finds the eyes and mouth, writes a spec that
                                                                         adds a jaw and eye bones (and fixes the head)
    python -I tools/bones.py apply MODEL.glb SPEC.json --out OUT.glb [--report R.json] [--picture CHECK.png]
    python -I tools/bones.py check MODEL.glb SPEC.json                    validate only, change nothing
    python -I tools/bones.py picture MODEL.glb --out FRONT.png [--bones]  front view of the head with bones marked

Spec (format "bones.v1"): {"format": "bones.v1", "ops": [ ... ]}, applied in order. Every op has "op" and "name".
  add       {"op": "add", "name": "jaw", "parent": "head", "at": POS, "region": REGION, "soft": 0.02,
             "take_from": ["head"], "amount": 1.0, "mirror": false, "face": {"kind": "jaw", "open_deg": 16}}
            A new joint at POS under PARENT. Mesh inside REGION is handed to it from the bones in take_from (all bones
            if left out), fading to nothing over `soft` metres outside the region. "mirror": true adds a second one
            on the other side (z -> -z, _l <-> _r). "face" is stored on the joint for the clips and the shots.
  move      {"op": "move", "name": "head", "at": POS}          moves a joint; its children and the mesh stay put
  reweight  {"op": "reweight", "name": "head", "region": REGION, "soft": 0.03, "take_from": ["neck"], "amount": 1}
  remove    {"op": "remove", "name": "tail_3", "give_to": "tail_2"}   its mesh goes to give_to (default: its parent),
            its children move up to its parent
  rename    {"op": "rename", "name": "grip_r", "to": "hold_r"}
  mouth     {"op": "mouth", "jaw": "jaw", "y": 1.73, "half_width": 0.045}   parts the lips along height y (the jaw's
            mesh below, the head's above) and puts a dark mouth inside; optional "front_x", "lip_depth", "height", "color"
POS is [x, y, z] in metres (glTF: Y up, the character faces +X, its left is -Z), or {"bone": "head", "offset": [x, y, z]}.
REGION is {"shape": "sphere", "center": POS, "radius": r} | {"shape": "ellipsoid", "center": POS, "radii": [rx, ry, rz]}
  | {"shape": "box", "min": POS, "max": POS} | {"shape": "capsule", "a": POS, "b": POS, "radius": r}, with optional
  "above": y and "below": y (keep only that side of a height) and "side": "l" | "r" (keep z < 0 or z > 0).

Exit codes: 0 done; 1 no head bone (face); 2 the spec is wrong (nothing written); 3 done, but part of it found
nothing: a jaw, eye or mouth op that moved no vertices or cut no triangles, or a face search that found no eyes or no
mouth line. Code 3 still writes the model and the spec; look at the picture before trusting it.

Face joints (from `face`, or written by hand): "jaw" turns about the character's side axis to open the mouth
(face.open_deg); "eye_l", "eye_r" (or "eye" for one eye) close the eye by squashing it toward the lower lid (bone scale
Y). rig_clips.py animates them (a blink in idle, the jaw in talk) and the shots move them from the voice's word times.
"""
import argparse, io, json, math, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rig_clips import read_glb, write_glb, compact, local_matrix, Rig   # noqa: E402

FACE_KINDS = ('jaw', 'eye')


# ---------------------------------------------------------------- reading and writing accessors
_DT = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8, 5122: np.int16, 5120: np.int8}
_NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def read_acc(doc, binc, i):
    a = doc['accessors'][i]
    n, dt = _NC[a['type']], _DT[a['componentType']]
    bv = doc['bufferViews'][a['bufferView']]
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    size = np.dtype(dt).itemsize * n
    stride = bv.get('byteStride') or size
    raw = np.frombuffer(bytes(binc[off:off + stride * (a['count'] - 1) + size]), np.uint8)
    if stride == size:
        out = raw.view(dt).reshape(a['count'], n)
    else:
        out = np.lib.stride_tricks.as_strided(raw, (a['count'], size), (stride, 1)).copy().view(dt).reshape(a['count'], n)
    if a.get('normalized'):
        out = out.astype(np.float32) / float(np.iinfo(dt).max)
    return out


def add_acc(doc, binc, arr, typ, ctype=5126):
    arr = np.ascontiguousarray(arr, dtype=_DT[ctype])
    while len(binc) % 4:
        binc.append(0)
    off = len(binc)
    binc.extend(arr.tobytes())
    doc.setdefault('bufferViews', []).append({'buffer': 0, 'byteOffset': off, 'byteLength': arr.nbytes})
    acc = {'bufferView': len(doc['bufferViews']) - 1, 'componentType': ctype, 'count': int(arr.shape[0]), 'type': typ}
    doc['accessors'].append(acc)
    return len(doc['accessors']) - 1


# ---------------------------------------------------------------- the model as one editable thing
class Model:
    def __init__(self, path):
        self.doc, self.binc = read_glb(path)
        d = self.doc
        if not d.get('skins'):
            raise SystemExit(f'BONES {path}: no skin (a rigid stand-in has no bones to edit)')
        self.skin = d['skins'][0]
        self.prims = []            # (node index, primitive dict) of every skinned primitive
        for i, n in enumerate(d['nodes']):
            if 'skin' in n and 'mesh' in n:
                for p in d['meshes'][n['mesh']]['primitives']:
                    if 'JOINTS_0' in p['attributes']:
                        self.prims.append((i, p))
        self.P = [read_acc(d, self.binc, p['attributes']['POSITION']).astype(np.float64) for _, p in self.prims]
        self.Jt = [read_acc(d, self.binc, p['attributes']['JOINTS_0']).astype(np.int64) for _, p in self.prims]
        self.Wt = [read_acc(d, self.binc, p['attributes']['WEIGHTS_0']).astype(np.float64) for _, p in self.prims]
        self.dirty = False
        self.log = []
        self._refresh()

    def _refresh(self):
        self.rig = Rig(self.doc)
        self.joints = list(self.skin['joints'])
        self.parent = self.rig.parent

    # names and positions
    def names(self):
        return [self.doc['nodes'][j].get('name', '') for j in self.joints]

    def node(self, name):
        for j in self.joints:
            if self.doc['nodes'][j].get('name') == name:
                return j
        return None

    def need(self, name):
        j = self.node(name)
        if j is None:
            raise ValueError(f'no bone named "{name}" (bones: {", ".join(self.names())})')
        return j

    def world(self, j):
        return self.rig.world[j]

    def pos(self, j):
        return self.rig.world[j][:3, 3].copy()

    def resolve(self, p):
        if isinstance(p, dict):
            return self.pos(self.need(p['bone'])) + np.asarray(p.get('offset', [0, 0, 0]), float)
        a = np.asarray(p, float)
        if a.shape != (3,):
            raise ValueError(f'a position is [x, y, z] or {{"bone": ..., "offset": [...]}}, not {p}')
        return a

    def all_points(self):
        return np.concatenate(self.P) if self.P else np.zeros((0, 3))

    def weight_of(self, j):
        """per-vertex weight of joint node j, all primitives joined"""
        k = self.joints.index(j)
        return np.concatenate([(w * (jt == k)).sum(1) for jt, w in zip(self.Jt, self.Wt)])

    # region and weights
    def region_weight(self, P, reg, soft):
        sh = reg.get('shape', 'sphere')
        if sh == 'sphere':
            c, r = self.resolve(reg['center']), float(reg['radius'])
            d = np.linalg.norm(P - c, axis=1) - r
        elif sh == 'ellipsoid':
            c, rr = self.resolve(reg['center']), np.maximum(np.asarray(reg['radii'], float), 1e-6)
            q = np.linalg.norm((P - c) / rr, axis=1)
            d = (q - 1.0) * rr.min()                        # outside distance, scaled by the smallest radius
        elif sh == 'box':
            lo, hi = self.resolve(reg['min']), self.resolve(reg['max'])
            lo, hi = np.minimum(lo, hi), np.maximum(lo, hi)
            o = np.maximum(np.maximum(lo - P, P - hi), 0.0)
            d = np.linalg.norm(o, axis=1)
            inside = np.all((P >= lo) & (P <= hi), axis=1)
            d[inside] = -1.0
        elif sh == 'capsule':
            a, b, r = self.resolve(reg['a']), self.resolve(reg['b']), float(reg['radius'])
            ab = b - a
            t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-12), 0, 1)
            d = np.linalg.norm(P - (a + t[:, None] * ab), axis=1) - r
        else:
            raise ValueError(f'unknown region shape "{sh}" (sphere, ellipsoid, box, capsule)')
        w = fade(d, soft)
        if 'above' in reg:
            w *= fade(float(reg['above']) - P[:, 1], soft)
        if 'below' in reg:
            w *= fade(P[:, 1] - float(reg['below']), soft)
        if reg.get('side') in ('l', 'r'):
            w *= fade(P[:, 2] if reg['side'] == 'l' else -P[:, 2], soft)
        return w

    def hand_over(self, target, reg, soft, take_from, amount):
        """move weight inside the region from take_from bones (node indices; None = every other bone) to target"""
        k_new = self.joints.index(target)
        ks = None if take_from is None else {self.joints.index(t) for t in take_from}
        moved_total, verts = 0.0, 0
        for pi, P in enumerate(self.P):
            r = amount * self.region_weight(P, reg, soft)
            hit = r > 1e-4
            if not hit.any():
                continue
            jt, w = self.Jt[pi], self.Wt[pi]
            src = np.ones_like(jt, bool) if ks is None else np.isin(jt, list(ks))
            src &= (jt != k_new)
            take = w * src * r[:, None]
            moved = take.sum(1)
            w2 = w - take
            # put the moved weight on the target: its existing slot, else the weakest slot
            have = (jt == k_new) & (w2 > 0)
            slot = np.where(have.any(1), np.argmax(have, 1), np.argmin(np.where(src | (w2 <= 0), w2, w2 + 10), 1))
            rows = np.nonzero(hit & (moved > 1e-6))[0]
            for v in rows:
                s = slot[v]
                if jt[v, s] != k_new:
                    # slot is taken by another bone: spread its weight over the others before reusing it
                    lost = w2[v, s]
                    w2[v, s] = 0.0
                    rest = w2[v].sum()
                    if rest > 1e-9 and lost > 0:
                        w2[v] += w2[v] / rest * lost
                    jt[v, s] = k_new
                    w2[v, s] = 0.0
                w2[v, s] += moved[v]
            sums = w2.sum(1, keepdims=True)
            w2 = np.where(sums > 1e-9, w2 / np.maximum(sums, 1e-9), w)
            self.Wt[pi] = w2
            self.Jt[pi] = jt
            moved_total += float(moved[rows].sum())
            verts += len(rows)
        self.dirty = True
        return verts, moved_total

    # joints
    def add_joint(self, name, parent, at, extras=None):
        if self.node(name) is not None:
            raise ValueError(f'a bone named "{name}" already exists')
        pj = self.need(parent)
        pw = self.world(pj)
        local = np.linalg.inv(pw) @ np.array([*at, 1.0])
        node = {'name': name, 'translation': [round(float(v), 6) for v in local[:3]]}
        if extras:
            node['extras'] = extras
        self.doc['nodes'].append(node)
        j = len(self.doc['nodes']) - 1
        self.doc['nodes'][pj].setdefault('children', []).append(j)
        self.skin['joints'].append(j)
        self._refresh()
        return j

    def move_joint(self, j, at):
        old_world = {c: self.world(c).copy() for c in self.doc['nodes'][j].get('children', [])}
        pj = self.parent.get(j)
        pw = self.world(pj) if pj is not None else np.eye(4)
        n = self.doc['nodes'][j]
        m = local_matrix(n)
        m[:3, 3] = (np.linalg.inv(pw) @ np.array([*at, 1.0]))[:3]
        set_local(n, m)
        self._refresh()
        nw = self.world(j)
        for c, cw in old_world.items():
            set_local(self.doc['nodes'][c], np.linalg.inv(nw) @ cw)
        self._refresh()

    def remove_joint(self, j, give_to):
        k_old, k_new = self.joints.index(j), self.joints.index(give_to)
        for pi in range(len(self.P)):
            jt, w = self.Jt[pi], self.Wt[pi]
            hit = jt == k_old
            if hit.any():
                # merge into give_to's slot when the vertex has one
                for v in np.nonzero(hit.any(1))[0]:
                    s = int(np.argmax(hit[v]))
                    t = np.nonzero(jt[v] == k_new)[0]
                    if len(t):
                        w[v, t[0]] += w[v, s]; w[v, s] = 0.0; jt[v, s] = k_new
                    else:
                        jt[v, s] = k_new
            jt[jt > k_old] -= 1
        nodes = self.doc['nodes']
        pj = self.parent.get(j)
        kids = nodes[j].get('children', [])
        for c in kids:
            cw = self.world(c).copy()
            nodes[pj].setdefault('children', []).append(c)
            set_local(nodes[c], np.linalg.inv(self.world(pj)) @ cw)
        nodes[pj]['children'] = [c for c in nodes[pj]['children'] if c != j]
        nodes[j]['children'] = []
        # the joint's inverse bind matrix goes too
        ibm = read_acc(self.doc, self.binc, self.skin['inverseBindMatrices']).reshape(-1, 16)
        ibm = np.delete(ibm, k_old, axis=0)
        self.skin['joints'] = [x for x in self.skin['joints'] if x != j]
        self.skin['inverseBindMatrices'] = add_acc(self.doc, self.binc, ibm, 'MAT4')
        remove_nodes(self.doc, {j})
        self._refresh()
        self.dirty = True

    def rebuild_ibm(self):
        ibm = np.array([np.linalg.inv(self.world(j)).T.reshape(16) for j in self.skin['joints']], np.float32)
        self.skin['inverseBindMatrices'] = add_acc(self.doc, self.binc, ibm, 'MAT4')

    def save(self, path):
        d = self.doc
        for (ni, p), jt, w in zip(self.prims, self.Jt, self.Wt):
            ct = 5121 if len(self.joints) < 256 else 5123
            p['attributes']['JOINTS_0'] = add_acc(d, self.binc, jt.astype(_DT[ct]), 'VEC4', ct)
            p['attributes']['WEIGHTS_0'] = add_acc(d, self.binc, w.astype(np.float32), 'VEC4')
        self.rebuild_ibm()
        self.binc = compact(d, self.binc)
        write_glb(path, d, self.binc)


def cut_mouth(model, op):
    """Part the lips: delete the row of triangles that crosses the mouth line in the mouth's width, split the weights
    hard there (below: jaw, above: head) and put a dark mouth inside, so an open jaw shows a mouth, not stretched skin."""
    H = model.rig.height
    jaw = model.need(op.get('jaw', 'jaw'))
    head = model.parent.get(jaw)
    if head not in model.joints:
        raise ValueError('the jaw needs a parent bone (the head) to share the lips with')
    my = float(op['y'])
    hw = float(op.get('half_width', 0.02 * H))
    lip = float(op.get('lip_depth', 0.025 * H))
    pts = model.all_points()
    near = pts[(np.abs(pts[:, 1] - my) < 0.006 * H) & (np.abs(pts[:, 2]) < 0.3 * hw)]
    fx = float(op['front_x']) if 'front_x' in op else (float(near[:, 0].max()) if len(near) else model.pos(jaw)[0] + 0.05 * H)
    kj, kh = model.joints.index(jaw), model.joints.index(head)
    cut = split = 0
    for pi, ((ni, p), P) in enumerate(zip(model.prims, model.P)):
        slot = (P[:, 0] > fx - lip) & (np.abs(P[:, 2]) < hw) & (np.abs(P[:, 1] - my) < 0.035 * H)
        if not slot.any():
            continue
        split += int(slot.sum())
        I = read_acc(model.doc, model.binc, p['indices']).reshape(-1, 3).astype(np.int64)
        ys = P[I][:, :, 1]
        cross = slot[I].all(1) & (ys.min(1) < my) & (ys.max(1) >= my)
        if cross.any():
            # the lips' edges: the points of the cut row move onto the mouth line (a hair above or below it), so the
            # lips meet at rest instead of leaving a jagged open slot, and part only when the jaw opens
            edge = np.unique(I[cross])
            eps = 0.00005 * H
            P[edge, 1] = np.where(P[edge, 1] >= my, my + eps, my - eps)
            P32 = P.astype(np.float32)
            acc = add_acc(model.doc, model.binc, P32, 'VEC3')
            model.doc['accessors'][acc]['min'] = [float(x) for x in P32.min(0)]
            model.doc['accessors'][acc]['max'] = [float(x) for x in P32.max(0)]
            p['attributes']['POSITION'] = acc
            I = I[~cross]
            p['indices'] = add_acc(model.doc, model.binc, I.reshape(-1, 1).astype(np.uint32), 'SCALAR', 5125)
            cut += int(cross.sum())
        # hard split of the weights at the line, eased toward the corners so they stay joined
        t = np.clip((hw - np.abs(P[:, 2])) / (0.3 * hw), 0.0, 1.0)
        below = slot & (P[:, 1] < my)
        above = slot & (P[:, 1] >= my)
        share = np.where(below, 0.5 + 0.5 * t, 0.5 - 0.5 * t)
        jt, w = model.Jt[pi], model.Wt[pi]
        old_jaw = (w * (jt == kj)).sum(1)
        band = fade(np.abs(P[:, 1] - my) - 0.004 * H, 0.008 * H)      # the split is hard only near the line
        share = band * share + (1.0 - band) * old_jaw
        idx = np.nonzero(below | above)[0]
        jt[idx] = [kj, kh, kh, kh]
        w[idx] = 0.0
        w[idx, 0] = share[idx]
        w[idx, 1] = 1.0 - share[idx]
    # the mouth inside: a dark closed shape just behind the lips, its upper half on the head, lower half on the jaw
    ry = float(op.get('height', 0.009 * H))
    rx = 0.9 * lip
    c = np.array([fx - 1.05 * lip, my, 0.0])
    nu, nv = 24, 14
    V, N = [], []
    for i in range(nv + 1):
        th = math.pi * i / nv
        for k in range(nu):
            ph = 2 * math.pi * k / nu
            n = np.array([math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph)])
            V.append(c + n * [rx, ry, 1.35 * hw])
            N.append(n)
    V, N = np.array(V), np.array(N)
    # keep the front of the shape behind the skin: under each point, the skin's front, less a quarter of the lip depth
    from scipy.spatial import cKDTree
    skin = pts[(pts[:, 0] > fx - 2.5 * lip) & (np.abs(pts[:, 1] - my) < ry + 0.02 * H) & (np.abs(pts[:, 2]) < hw + 0.02 * H)]
    if len(skin):
        tree = cKDTree(skin[:, 1:])
        for i, q in enumerate(V):
            near_ = tree.query_ball_point(q[1:], 0.006 * H)
            if near_:
                V[i, 0] = min(V[i, 0], float(skin[near_, 0].max()) - 0.25 * lip)
    F = []
    for i in range(nv):
        for k in range(nu):
            a, b = i * nu + k, i * nu + (k + 1) % nu
            F += [(a, b + nu, b), (a, a + nu, b + nu)]
    F = np.array(F, np.uint32)
    lo = np.clip((my + 0.25 * ry - V[:, 1]) / (0.5 * ry), 0.0, 1.0)       # 1 well below the line .. 0 above it
    jt = np.zeros((len(V), 4), np.int64); jt[:, 0], jt[:, 1:] = kj, kh
    w = np.zeros((len(V), 4)); w[:, 0], w[:, 1] = lo, 1.0 - lo
    d = model.doc
    mats = d.setdefault('materials', [])
    mats.append({'name': 'mouth_inside', 'doubleSided': True,
                 'pbrMetallicRoughness': {'baseColorFactor': op.get('color', [0.16, 0.04, 0.04, 1.0]), 'metallicFactor': 0.0,
                                          'roughnessFactor': 1.0}})
    ni, p0 = model.prims[0]
    a_pos = add_acc(d, model.binc, V.astype(np.float32), 'VEC3')
    d['accessors'][a_pos]['min'] = V.min(0).tolist()
    d['accessors'][a_pos]['max'] = V.max(0).tolist()
    prim = {'attributes': {'POSITION': a_pos, 'NORMAL': add_acc(d, model.binc, N.astype(np.float32), 'VEC3'),
                           'JOINTS_0': 0, 'WEIGHTS_0': 0},
            'indices': add_acc(d, model.binc, F.reshape(-1, 1), 'SCALAR', 5125), 'material': len(mats) - 1}
    d['meshes'][d['nodes'][ni]['mesh']]['primitives'].append(prim)
    model.prims.append((ni, prim))
    model.P.append(V)
    model.Jt.append(jt)
    model.Wt.append(w)
    model.dirty = True
    return {'op': 'mouth', 'name': op.get('name', 'mouth'), 'y': round(my, 4), 'half_width': round(hw, 4), 'front_x': round(fx, 4),
            'triangles_cut': cut, 'split_vertices': split, 'inside_vertices': len(V)}


def fade(d, soft):
    """1 inside (d <= 0), smooth to 0 at d = soft"""
    if soft <= 0:
        return (d <= 0).astype(float)
    t = np.clip(d / soft, 0.0, 1.0)
    return 1.0 - t * t * (3 - 2 * t)


def set_local(n, m):
    for k in ('matrix', 'translation', 'rotation', 'scale'):
        n.pop(k, None)
    t = m[:3, 3]
    s = np.linalg.norm(m[:3, :3], axis=0)
    r = m[:3, :3] / np.maximum(s, 1e-12)
    from rig_clips import mat_quat
    q = mat_quat(r)
    if np.allclose(q, [0, 0, 0, 1], atol=1e-9) or np.allclose(q, [0, 0, 0, -1], atol=1e-9):
        pass
    else:
        n['rotation'] = [round(float(v), 7) for v in q]
    if not np.allclose(s, 1, atol=1e-6):
        n['scale'] = [round(float(v), 6) for v in s]
    n['translation'] = [round(float(v), 6) for v in t]


def remove_nodes(doc, gone):
    """drop nodes and renumber every reference to the ones that stay"""
    keep = [i for i in range(len(doc['nodes'])) if i not in gone]
    mp = {old: new for new, old in enumerate(keep)}
    doc['nodes'] = [doc['nodes'][i] for i in keep]
    for n in doc['nodes']:
        if 'children' in n:
            n['children'] = [mp[c] for c in n['children'] if c in mp]
            if not n['children']:
                n.pop('children')
    for sc in doc.get('scenes', []):
        sc['nodes'] = [mp[c] for c in sc.get('nodes', []) if c in mp]
    for sk in doc.get('skins', []):
        sk['joints'] = [mp[c] for c in sk['joints'] if c in mp]
        if 'skeleton' in sk:
            sk['skeleton'] = mp.get(sk['skeleton'], sk['joints'][0] if sk['joints'] else 0)
    for an in doc.get('animations', []):
        chans = [c for c in an['channels'] if c['target'].get('node') in mp]
        for c in chans:
            c['target']['node'] = mp[c['target']['node']]
        an['channels'] = chans


# ---------------------------------------------------------------- applying a spec
def mirror_op(op):
    def flip(p):
        if isinstance(p, dict):
            o = list(p.get('offset', [0, 0, 0]))
            return dict(p, bone=swap(p['bone']), offset=[o[0], o[1], -o[2]])
        return [p[0], p[1], -p[2]]

    def flip_reg(r):
        r = dict(r)
        for k in ('center', 'min', 'max', 'a', 'b'):
            if k in r:
                r[k] = flip(r[k])
        if r.get('side') in ('l', 'r'):
            r['side'] = 'r' if r['side'] == 'l' else 'l'
        return r
    m = dict(op, name=swap(op['name']), mirror=False)
    if 'at' in m:
        m['at'] = flip(m['at'])
    if 'region' in m:
        m['region'] = flip_reg(m['region'])
    if 'parent' in m:
        m['parent'] = swap(m['parent'])
    if 'take_from' in m:
        m['take_from'] = [swap(t) for t in m['take_from']]
    return m


def swap(name):
    for a, b in (('_l', '_r'), ('_r', '_l')):
        if name.endswith(a):
            return name[:-2] + b
    return name


def expand(ops):
    out = []
    for op in ops:
        out.append(op)
        if op.get('mirror'):
            out.append(mirror_op(op))
    return out


def apply_spec(model, spec):
    if spec.get('format') != 'bones.v1':
        raise ValueError('the spec needs "format": "bones.v1"')
    rep = []
    H = model.rig.height
    for op in expand(spec.get('ops', [])):
        kind, name = op.get('op'), op.get('name')
        if not name and kind != 'mouth':
            raise ValueError(f'op without a name: {op}')
        soft = float(op.get('soft', 0.02 * H))
        take = None if op.get('take_from') is None else [model.need(t) for t in op['take_from']]
        if kind == 'add':
            at = model.resolve(op['at'])
            extras = {'face': op['face']} if op.get('face') else None
            j = model.add_joint(name, op.get('parent', 'head'), at, extras)
            v = m = 0
            if op.get('region'):
                v, m = model.hand_over(j, op['region'], soft, take, float(op.get('amount', 1.0)))
            rep.append({'op': 'add', 'name': name, 'at': [round(float(x), 4) for x in at], 'vertices': v, 'weight_moved': round(m, 1)})
            model.dirty = True
        elif kind == 'move':
            j = model.need(name)
            at = model.resolve(op['at'])
            was = model.pos(j)
            model.move_joint(j, at)
            model.dirty = True
            rep.append({'op': 'move', 'name': name, 'from': [round(float(x), 4) for x in was], 'to': [round(float(x), 4) for x in at]})
        elif kind == 'reweight':
            j = model.need(name)
            v, m = model.hand_over(j, op['region'], soft, take, float(op.get('amount', 1.0)))
            rep.append({'op': 'reweight', 'name': name, 'vertices': v, 'weight_moved': round(m, 1)})
        elif kind == 'remove':
            j = model.need(name)
            give = model.need(op['give_to']) if op.get('give_to') else model.parent.get(j)
            if give not in model.joints:
                raise ValueError(f'"{name}" has no parent bone to give its mesh to; say "give_to"')
            model.remove_joint(j, give)
            rep.append({'op': 'remove', 'name': name, 'give_to': model.doc['nodes'][give].get('name') if give < len(model.doc['nodes']) else '?'})
        elif kind == 'mouth':
            rep.append(cut_mouth(model, op))
        elif kind == 'rename':
            j = model.need(name)
            if model.node(op['to']) is not None:
                raise ValueError(f'a bone named "{op["to"]}" already exists')
            model.doc['nodes'][j]['name'] = op['to']
            model._refresh()
            model.dirty = True
            rep.append({'op': 'rename', 'name': name, 'to': op['to']})
        else:
            raise ValueError(f'unknown op "{kind}" (add, move, reweight, remove, rename, mouth)')
    return rep


# ---------------------------------------------------------------- listing
def listing(model):
    rows = []
    allw = {j: model.weight_of(j) for j in model.joints}
    for j in model.joints:
        n = model.doc['nodes'][j]
        p = model.parent.get(j)
        w = allw[j]
        # "vertices": every vertex the bone moves at all; "mostly": the ones it moves at least half (a 0.5/0.5 split, as
        # Blender's normalise leaves at a seam, counts for both bones)
        rows.append({'name': n.get('name', ''), 'parent': model.doc['nodes'][p].get('name', '') if p is not None else None,
                     'at': [round(float(x), 4) for x in model.pos(j)], 'vertices': int((w > 0.01).sum()),
                     'mostly': int((w >= 0.5 - 1e-6).sum()),
                     'face': (n.get('extras') or {}).get('face')})
    pts = model.all_points()
    return {'height_m': round(model.rig.height, 4), 'floor_y': round(model.rig.floor, 4),
            'bounds': [[round(float(x), 4) for x in pts.min(0)], [round(float(x), 4) for x in pts.max(0)]], 'bones': rows}


# ---------------------------------------------------------------- the face: a front picture, eyes, mouth
def textures(model):
    d, b = model.doc, model.binc
    cache = {}

    def get(mat):
        from PIL import Image
        if mat is None or not d.get('materials'):
            return None, np.ones(3)
        m = d['materials'][mat].get('pbrMetallicRoughness', {})
        f = np.array(m.get('baseColorFactor', [1, 1, 1, 1])[:3], np.float32)
        t = m.get('baseColorTexture')
        if t is None:
            return None, f
        im = d['images'][d['textures'][t['index']]['source']]
        if 'bufferView' not in im:
            return None, f
        bv = d['bufferViews'][im['bufferView']]
        if im['bufferView'] not in cache:
            raw = bytes(b[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']])
            cache[im['bufferView']] = np.asarray(Image.open(io.BytesIO(raw)).convert('RGB'), np.float32) / 255
        return cache[im['bufferView']], f
    return get


def front_view(model, S=512, frac=0.32):
    """the top `frac` of the character seen from the front (+X), coloured; returns image, cover mask and the mapping"""
    get = textures(model)
    d, H = model.doc, model.rig.height
    top = max(float(P[:, 1].max()) for P in model.P)
    y_lo = top - frac * H
    hw = frac * H / 2
    sc = S / (top - y_lo)
    img = np.zeros((S, S, 3), np.float32)
    dep = np.full(S * S, -1e9)
    depx = np.full(S * S, np.nan)
    cov = np.zeros(S * S, bool)
    g = np.array([(a / 6, c / 6, 1 - a / 6 - c / 6) for a in range(7) for c in range(7 - a)])
    for (ni, p), P in zip(model.prims, model.P):
        A = p['attributes']
        I = read_acc(d, model.binc, p['indices']).reshape(-1, 3).astype(np.int64)
        T = I[P[I][:, :, 1].max(1) > y_lo]
        if not len(T):
            continue
        tex, f = get(p.get('material'))
        C = read_acc(d, model.binc, A['COLOR_0'])[:, :3].astype(np.float32) if 'COLOR_0' in A else np.ones((len(P), 3), np.float32)
        UV = read_acc(d, model.binc, A['TEXCOORD_0']).astype(np.float32) if 'TEXCOORD_0' in A else None
        for ch in np.array_split(np.arange(len(T)), max(1, len(T) // 4000)):
            t = T[ch]
            pos = np.einsum('gk,tkd->tgd', g, P[t]).reshape(-1, 3)
            col = np.einsum('gk,tkd->tgd', g, C[t]).reshape(-1, 3) * f
            if tex is not None and UV is not None:
                uv = np.einsum('gk,tkd->tgd', g, UV[t]).reshape(-1, 2)
                th, tw = tex.shape[:2]
                col = col * tex[np.clip((uv[:, 1] * th).astype(int), 0, th - 1), np.clip((uv[:, 0] * tw).astype(int), 0, tw - 1)]
            ix = ((pos[:, 2] + hw) / (2 * hw) * S).astype(int)
            iy = (S - 1 - (pos[:, 1] - y_lo) * sc).astype(int)
            ok = (ix >= 0) & (ix < S) & (iy >= 0) & (iy < S)
            k = (iy * S + ix)[ok]
            dd = pos[ok, 0]
            col = col[ok]
            o = np.argsort(dd)
            k, dd, col = k[o], dd[o], col[o]
            bt = dd > dep[k]
            img.reshape(-1, 3)[k[bt]] = col[bt]
            np.maximum.at(dep, k, dd)
            cov[k] = True
    dep[~cov] = np.nan
    view = {'S': S, 'top': top, 'y_lo': y_lo, 'hw': hw, 'sc': sc}
    return img, cov.reshape(S, S), dep.reshape(S, S), view


def to_px(view, y, z):
    S = view['S']
    return (z + view['hw']) / (2 * view['hw']) * S, S - 1 - (y - view['y_lo']) * view['sc']


def find_face(model, eyes=None, mouth=None):
    """eyes (1 or 2) and mouth from the front picture; returns a dict of positions in metres"""
    from scipy import ndimage as ndi
    H = model.rig.height
    img, cov, dep, v = front_view(model)
    S, top, sc = v['S'], v['top'], v['sc']
    L = img @ np.array([0.3, 0.59, 0.11], np.float32)
    e = 0.015 * H * sc

    def blur(a, s, m):
        vv = np.where(m, a, 0.0)
        return ndi.gaussian_filter(vv, s) / np.maximum(ndi.gaussian_filter(m.astype(float), s), 1e-6)
    inner = ndi.binary_erosion(cov, iterations=max(1, int(e)))
    dog = blur(L, 1.0 * e, cov) - blur(L, 0.3 * e, cov)
    dog[~inner] = -1
    zz = (np.arange(S) - S / 2) / S * 2 * v['hw']
    yy = top - np.arange(S) / sc
    # eyes lie between the neck joint and the top of the head. sheet3d starts the head bone at the chin, close above the
    # neck joint: then they are about half way up it (0.44 to 0.49 on six people). In older models it sat half way up the head
    hy = model.pos(model.need('head'))[1]
    ny = model.pos(model.need('neck'))[1] if model.node('neck') is not None else hy - 0.08 * H
    vb = (yy > ny + 0.35 * (hy - ny)) & (yy < hy + 0.5 * (top - hy))
    if hy - ny < 0.3 * (top - ny):
        vb = (yy > hy + 0.25 * (top - hy)) & (yy < hy + 0.62 * (top - hy))
    band = (np.abs(zz) > 0.016 * H) & (np.abs(zz) < 0.045 * H)
    pair = np.minimum(dog, dog[:, ::-1])
    ps = np.where(vb[:, None] & band[None, :], pair, -1)
    iy, ix = np.unravel_index(np.argmax(ps), ps.shape)
    cen = np.where(vb[:, None] & (np.abs(zz) < 0.012 * H)[None, :], dog, -1)
    cy, cx = np.unravel_index(np.argmax(cen), cen.shape)
    one = eyes == 1          # one eye only when told (a cyclops): a single blob is too easy to find by mistake
    if eyes == 0:
        found = []
    elif one:
        found = [(float(yy[cy]), 0.0, float(cen[cy, cx]))]
    else:
        z = abs(float(zz[ix]))
        found = [(float(yy[iy]), -z, float(ps[iy, ix])), (float(yy[iy]), z, float(ps[iy, ix]))]
    missing = []
    if eyes != 0 and (not found or found[0][2] <= 0):
        missing.append('no eyes (a dark pair either side of the middle of the face)')
    eye_y = found[0][0] if found else top - 0.09 * H
    # mouth: the strongest dark horizontal line in the middle of the face, below the eyes. Nose, lips and the shadow
    # under the chin all make such lines, so this is a guess to check on the picture (bones.py face --mouth Y fixes it)
    mid = np.abs(zz) < 0.01 * H
    prof = np.array([L[r, mid][cov[r, mid]].mean() if cov[r, mid].any() else 1.0 for r in range(S)])
    sm = ndi.gaussian_filter1d(prof, 1.0)
    line = ndi.gaussian_filter1d(sm, 0.8 * e) - sm
    hs = max(top - ny, 0.1 * H)                    # head size, top to neck joint
    rows = (yy < eye_y - 0.1 * hs) & (yy > eye_y - 0.6 * hs)
    # a nose that stands out of the face (sheet3d's face template) casts the darkest line under it: when the middle of
    # the face is furthest forward in the upper part of the search rows, the mouth is well below that tip
    colm = dep[:, mid]
    dmid = np.array([np.nanmax(colm[r]) if np.isfinite(colm[r]).any() else np.nan for r in range(S)])
    win = np.nonzero(rows & np.isfinite(dmid))[0]
    below_nose = False
    if len(win) > 4:
        tip = win[int(np.nanargmax(dmid[win]))]
        lowest = np.nanmin(dmid[win])
        if tip < win[0] + 0.5 * (win[-1] - win[0]) and dmid[tip] - lowest > 0.006 * H:
            rows = rows & (yy < yy[tip] - 0.45 * (eye_y - yy[tip]))
            below_nose = True
    if mouth is not None:
        mouth_y = float(mouth)
    else:
        score = np.where(rows, line, -1)
        mouth_y = float(yy[int(np.argmax(score))])
        if below_nose and score.max() > 0:
            # under a nose the chin and the shadow below it make lines as dark as the lips: the mouth is the highest
            # line nearly as strong as the strongest (rows run from the top down)
            peaks = [r for r in range(1, S - 1) if score[r] >= 0.75 * score.max() and score[r] >= score[r - 1] and score[r] >= score[r + 1]]
            if peaks:
                mouth_y = float(yy[peaks[0]])
        if float(score.max()) <= 0:
            missing.append('no dark mouth line below the eyes (give --mouth Y)')
    my = int(round((top - mouth_y) * sc))
    # the mouth's width: the dark run along the mouth line, out from the middle
    sur = blur(L, (0.6 * e, 1.5 * e), cov)
    dk = (L[max(0, my - 1):my + 2].min(0) < sur[my] - 0.04) & cov[my]
    c0 = S // 2
    a_ = b_ = c0
    while a_ > 0 and (dk[a_ - 1] or dk[max(0, a_ - 2)]):
        a_ -= 1
    while b_ < S - 1 and (dk[b_ + 1] or dk[min(S - 1, b_ + 2)]):
        b_ += 1
    run = (b_ - a_) / S * 2 * v['hw'] if dk[c0 - 2:c0 + 3].any() else 0.0
    mouth_hw = float(np.clip(0.8 * run, 0.012 * H, 0.03 * H))
    if len(found) == 2:
        # a mouth is about as wide as the eyes are apart (a beard or a shadow can stretch the dark run)
        mouth_hw = min(mouth_hw, 0.85 * abs(found[1][1]))
    # the front of the face and the head's depth at the mouth
    col = dep[:, mid]
    front_at = lambda r: float(np.nanmax(col[max(0, r - 2):r + 3])) if np.isfinite(col[max(0, r - 2):r + 3]).any() else model.pos(model.need('head'))[0]
    eye_rows = [int(round((top - y) * sc)) for y, _, _ in found]
    eyes_out = []
    spacing = 2 * abs(found[1][1]) if len(found) == 2 else 0.0
    ew = 0.38 * spacing if spacing else 0.035 * H
    for (y, z, s), r in zip(found, eye_rows):
        c = int(round(S / 2 + z / (2 * v['hw']) * S))
        x = float(np.nanmax(dep[max(0, r - 2):r + 3, max(0, c - 2):c + 3])) if np.isfinite(dep[max(0, r - 2):r + 3, max(0, c - 2):c + 3]).any() else front_at(r)
        eyes_out.append({'at': [round(x, 4), round(y, 4), round(z, 4)], 'width': round(ew, 4), 'height': round(0.62 * ew, 4), 'score': round(s, 3)})
    chin_y = mouth_y - 0.5 * (eye_y - mouth_y)
    return {'top': top, 'eyes': eyes_out, 'mouth_y': round(mouth_y, 4), 'mouth_half_width': round(mouth_hw, 4), 'mouth_front_x': round(front_at(my), 4),
            'chin_y': round(chin_y, 4), 'eye_y': round(eye_y, 4), 'height': H, 'missing': missing}, (img, cov, v)


def face_spec(model, f):
    """a bones.v1 spec for the face: head fix, jaw, eyes"""
    H = f['height']
    head = model.need('head')
    hp = model.pos(head)
    pts = model.all_points()
    near = pts[(np.abs(pts[:, 1] - f['mouth_y']) < 0.01 * H) & (np.abs(pts[:, 2]) < 0.06 * H)]
    back_x = float(near[:, 0].min()) if len(near) else hp[0] - 0.05 * H
    front_x = f['mouth_front_x']
    depth = max(front_x - back_x, 0.04 * H)
    head_hw = 0.75 * (f['top'] - f['chin_y'])          # half width of the head region, generous (manes, hair)
    ops = []
    note = []
    # 1. the head joint at the top of the neck, and everything above the chin moving with the head
    neck = model.node('neck')
    head_y = f['chin_y'] + 0.25 * (f['mouth_y'] - f['chin_y'])
    if hp[1] > f['mouth_y']:
        ops.append({'op': 'move', 'name': 'head', 'at': [round(float(hp[0]), 4), round(head_y, 4), 0.0],
                    'note': 'the head joint sat above the mouth, so the face moved with the neck; now it pivots at the chin'})
        if neck is not None and model.pos(neck)[1] > head_y - 0.03 * H:
            ny = head_y - 0.06 * H
            ops.append({'op': 'move', 'name': 'neck', 'at': [round(float(model.pos(neck)[0]), 4), round(ny, 4), 0.0],
                        'note': 'neck kept below the new head joint'})
        note.append('head moved down to the chin')
    take = [n for n in ('neck', 'spine_2') if model.node(n) is not None]
    ops.append({'op': 'reweight', 'name': 'head',
                'region': {'shape': 'ellipsoid', 'center': [round(float(hp[0]), 4), round(0.5 * (f['top'] + f['chin_y']), 4), 0.0],
                           'radii': [round(1.2 * head_hw, 4), round(0.5 * (f['top'] - f['chin_y']) + 0.04 * H, 4), round(head_hw, 4)],
                           'above': round(f['chin_y'], 4)},
                'soft': round(0.02 * H, 4), 'take_from': take,
                'note': 'the whole head, above the chin, moves with the head joint'})
    # 2. the jaw: pivot behind the mouth, the lower face below the mouth line
    jaw_x = back_x + 0.45 * depth
    ops.append({'op': 'add', 'name': 'jaw', 'parent': 'head', 'at': [round(jaw_x, 4), f['mouth_y'], 0.0],
                'region': {'shape': 'box', 'min': [round(jaw_x - 0.1 * depth, 4), round(f['chin_y'] - 0.03 * H, 4), round(-0.45 * head_hw, 4)],
                           'max': [round(front_x + 0.02 * H, 4), round(f['mouth_y'] - 0.003 * H, 4), round(0.45 * head_hw, 4)]},
                'soft': round(0.006 * H, 4), 'take_from': ['head'] + take,
                'face': {'kind': 'jaw', 'open_deg': round(math.degrees(math.atan2(0.02 * H, max(front_x - jaw_x, 0.02 * H))), 1)},
                'note': 'lower jaw, below the mouth line; open_deg opens the lips about 2% of the height'})
    ops.append({'op': 'mouth', 'name': 'mouth', 'jaw': 'jaw', 'y': f['mouth_y'], 'half_width': f['mouth_half_width'],
                'note': 'the lips part along this line and a dark mouth shows behind them'})
    # 3. the eyes: squash toward the lower lid
    for i, e in enumerate(f['eyes']):
        x, y, z = e['at']
        nm = 'eye' if len(f['eyes']) == 1 else ('eye_l' if z < 0 else 'eye_r')
        ops.append({'op': 'add', 'name': nm, 'parent': 'head', 'at': [x, round(y - 0.3 * e['height'], 4), z],
                    'region': {'shape': 'ellipsoid', 'center': [round(x - 0.004 * H, 4), y, z],
                               'radii': [round(0.012 * H, 4), round(0.75 * e['height'], 4), round(0.62 * e['width'], 4)]},
                    'soft': round(0.35 * e['height'], 4), 'take_from': ['head'],
                    'face': {'kind': 'eye', 'closed_scale': 0.12}, 'note': f'painted eye {"left" if z < 0 else "right" if z > 0 else "(one eye)"}'})
    return {'format': 'bones.v1', 'made_by': 'bones.py face (check the picture, then edit any position)', 'found': {
        'eyes': f['eyes'], 'mouth_y': f['mouth_y'], 'chin_y': f['chin_y']}, 'ops': ops}


def posed(model, deltas):
    """vertex positions with some joints turned or scaled: deltas {node: 4x4 local change}; linear blend skinning"""
    from rig_clips import local_matrix as lm
    nodes = model.doc['nodes']
    memo = {}

    def pw(i):
        if i in memo:
            return memo[i]
        m = lm(nodes[i]) @ deltas.get(i, np.eye(4))
        p = model.parent.get(i)
        memo[i] = m if p is None else pw(p) @ m
        return memo[i]
    ibm = read_acc(model.doc, model.binc, model.skin['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
    M = np.array([pw(j) @ ibm[k] for k, j in enumerate(model.joints)])
    out = []
    for P, jt, w in zip(model.P, model.Jt, model.Wt):
        Ph = np.c_[P, np.ones(len(P))]
        acc = np.zeros((len(P), 3))
        for s_ in range(4):
            acc += w[:, s_:s_ + 1] * np.einsum('nij,nj->ni', M[jt[:, s_]], Ph)[:, :3]
        out.append(acc)
    return out


def face_deltas(model, jaw=0.0, blink=0.0):
    d = {}
    for j in model.joints:
        nm = model.doc['nodes'][j].get('name', '')
        f = (model.doc['nodes'][j].get('extras') or {}).get('face') or \
            ({'kind': 'jaw'} if nm == 'jaw' else {'kind': 'eye'} if nm in ('eye', 'eye_l', 'eye_r') else {})
        m = np.eye(4)
        if f.get('kind') == 'jaw' and jaw:
            a = -math.radians(float(f.get('open_deg', 14)) * jaw)
            m[:2, :2] = [[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]
            d[j] = m
        elif f.get('kind') == 'eye' and blink:
            m[1, 1] = 1.0 - (1.0 - float(f.get('closed_scale', 0.12))) * blink
            d[j] = m
    return d


def draw_picture(model, path, marks=True, jaw=0.0, blink=0.0):
    from PIL import Image, ImageDraw
    keep = model.P
    if jaw or blink:
        model.P = posed(model, face_deltas(model, jaw, blink))
    try:
        img, cov, dep, v = front_view(model)
    finally:
        model.P = keep
    im = Image.fromarray((img.clip(0, 1) * 255).astype(np.uint8))
    im = im.resize((v['S'] * 2, v['S'] * 2), Image.LANCZOS)
    dr = ImageDraw.Draw(im)
    k = 2
    # a 5 cm grid with heights, so a person or an LLM can read positions off the picture
    step = 0.05
    y = math.ceil(v['y_lo'] / step) * step
    while y < v['top'] + step:
        _, py = to_px(v, y, 0)
        dr.line([(0, py * k), (24, py * k)], fill=(255, 255, 255), width=1)
        dr.text((28, py * k - 6), f'y {y:.2f}', fill=(255, 255, 255))
        y += step
    for z in np.arange(-0.2, 0.21, 0.05):
        px, _ = to_px(v, 0, z)
        dr.line([(px * k, v['S'] * k - 16), (px * k, v['S'] * k)], fill=(255, 255, 255), width=1)
        dr.text((px * k - 14, v['S'] * k - 30), f'z {z:+.2f}', fill=(255, 255, 255))
    if marks:
        for j in model.joints:
            n = model.doc['nodes'][j]
            p = model.pos(j)
            px, py = to_px(v, p[1], p[2])
            if not (0 <= px < v['S'] and 0 <= py < v['S']):
                continue
            face = (n.get('extras') or {}).get('face')
            c = (0, 255, 120) if face else (255, 80, 255)
            r = 7 if face else 5
            dr.ellipse([px * k - r, py * k - r, px * k + r, py * k + r], outline=c, width=3)
            dr.text((px * k + 9, py * k - 6), n.get('name', ''), fill=c)
    im.save(path)
    return path


# ---------------------------------------------------------------- the command line
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('list'); a.add_argument('model'); a.add_argument('--json', action='store_true')
    a = sub.add_parser('face'); a.add_argument('model'); a.add_argument('--spec', required=True); a.add_argument('--picture')
    a.add_argument('--eyes', type=int, choices=[0, 1, 2], help='how many eyes (default 2; 1 for a cyclops)')
    a.add_argument('--mouth', type=float, help='height of the mouth line in metres, read off the picture')
    a = sub.add_parser('apply'); a.add_argument('model'); a.add_argument('spec'); a.add_argument('--out', required=True)
    a.add_argument('--report'); a.add_argument('--picture')
    a = sub.add_parser('check'); a.add_argument('model'); a.add_argument('spec')
    a = sub.add_parser('picture'); a.add_argument('model'); a.add_argument('--out', required=True); a.add_argument('--bones', action='store_true')
    a.add_argument('--jaw', type=float, default=0.0, help='0 shut .. 1 open'); a.add_argument('--blink', type=float, default=0.0, help='0 open .. 1 shut')
    args = ap.parse_args(argv)
    model = Model(args.model)
    if args.cmd == 'list':
        L = listing(model)
        if args.json:
            print(json.dumps(L, indent=1))
        else:
            print(f'height {L["height_m"]} m, floor y {L["floor_y"]}, {len(L["bones"])} bones')
            for r in L['bones']:
                print(f'  {r["name"]:<12} parent {str(r["parent"]):<12} at {r["at"]}  moves {r["vertices"]} vertices'
                      f' ({r["mostly"]} at least half)'
                      + (f'  face {r["face"]}' if r['face'] else ''))
        return 0
    if args.cmd == 'picture':
        draw_picture(model, args.out, marks=args.bones, jaw=args.jaw, blink=args.blink)
        print(f'PICTURE {args.out}')
        return 0
    if args.cmd == 'face':
        if model.node('head') is None:
            print(f'FACE {args.model}: no "head" bone, nothing proposed')
            return 1
        f, _ = find_face(model, args.eyes, args.mouth)
        spec = face_spec(model, f)
        Path(args.spec).write_text(json.dumps(spec, indent=1), encoding='utf-8')
        if args.picture:
            tmp = Model(args.model)
            apply_spec(tmp, spec)
            draw_picture(tmp, args.picture)
        print(f'FACE {Path(args.model).name}: {len(f["eyes"])} eye(s) at y {f["eye_y"]}, mouth y {f["mouth_y"]}, chin y {f["chin_y"]} -> {args.spec}')
        for m in f.get('missing', []):
            print(f'FACE WARN: found {m}; the spec is a guess, check the picture')
        return 3 if f.get('missing') else 0
    spec = json.loads(Path(args.spec).read_text(encoding='utf-8'))
    try:
        rep = apply_spec(model, spec)
    except (ValueError, KeyError) as e:
        print(f'BONES {Path(args.spec).name}: {e}')
        return 2
    if args.cmd == 'check':
        empty = empty_face_ops(model, rep)
        print(f'BONES {Path(args.spec).name}: {len(rep)} ops OK' + (f', {len(empty)} found nothing' if empty else ''))
        for e in empty:
            print(f'BONES WARN: {e}')
        return 3 if empty else 0
    if model.doc.get('animations'):
        print('BONES note: the model has animation clips made before these edits; run rig_clips.py again')
    model.save(args.out)
    if args.picture:
        draw_picture(Model(args.out), args.picture)
    if args.report:
        Path(args.report).write_text(json.dumps({'ops': rep, 'bones': listing(Model(args.out))['bones']}, indent=1), encoding='utf-8')
    for r in rep:
        print('BONES ' + ', '.join(f'{k} {v}' for k, v in r.items()))
    empty = empty_face_ops(model, rep)
    for e in empty:
        print(f'BONES WARN: {e}')
    return 3 if empty else 0


def empty_face_ops(model, rep):
    """the face ops that did nothing: a jaw or eye bone that moves no mesh, a mouth that cut nothing"""
    out = []
    for r in rep:
        face = (model.doc['nodes'][model.node(r['name'])].get('extras') or {}).get('face') if r.get('op') in ('add', 'reweight') \
            and model.node(r['name']) is not None else None
        if face and r.get('vertices', 1) == 0:
            out.append(f'{r["op"]} {r["name"]} ({face.get("kind")}) moved no vertices: its region misses the mesh')
        if r.get('op') == 'mouth' and r.get('split_vertices', 1) == 0:
            out.append(f'mouth at y {r.get("y")} found no lips to part: the line misses the face')
    return out


if __name__ == '__main__':
    sys.exit(main())
