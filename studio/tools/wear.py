"""A garment of one character put on another (step S3: one coat on four characters).

    python -I tools/wear.py put WITH_SHEETS.glb --node sheet_clothes --on MODEL.glb --out OUT.glb [--name clothes_coat]
        [--gap-mm 6] [--report wear.json]
    python -I tools/wear.py check OUT.glb --node clothes_coat          how much of the body shows through, at rest and in poses

The garment is a light sheet as tools/garment_sheet.py makes it, on a sheet3d biped. Both characters have to have the same bone
names. Every point goes along with the bones that carry it: each bone's place, direction and length are taken from the
new body, the width from the shoulders. Then the sheet is moved off the body along the body's own surface
directions, and the moves are evened out over the neighbours so that the cloth keeps its shape. The bone weights come from
the nearest skin of the new body, so that the garment moves as that skin does. Colours, texture and the red "how far may
this point swing" stay as they were on the garment, so the plugin's soft body moves it as before.

The rest shape is made for each body: one sheet, as many shapes as people. The clothes painted on the body stay on it.
"""
import argparse, json, re, sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from garment_sheet import closest_on_triangles  # noqa: E402
from layers import acc_add, acc_read  # noqa: E402
from rig_clips import read_glb, write_glb  # noqa: E402

NEXT = {'spine_1': 'spine_2', 'spine_2': 'neck', 'neck': 'head'}
for _s in 'lr':
    NEXT.update({f'clavicle_{_s}': f'arm_1_{_s}', f'arm_1_{_s}': f'arm_2_{_s}', f'arm_2_{_s}': f'hand_{_s}',
                 f'leg_1_{_s}': f'leg_2_{_s}', f'leg_2_{_s}': f'leg_3_{_s}'})
THROUGH = 0.001            # a body point this far outside the garment counts as showing
# degrees about the world axes x (forward), y (up), z (to the character's side), at the joint named; the children follow
POSES = {'rest': {}, 'arms down': {'arm_1_l': (35, 0, 0), 'arm_1_r': (-35, 0, 0)},
         'arms forward': {'arm_1_l': (0, 0, 50), 'arm_1_r': (0, 0, 50)}, 'elbows': {'arm_2_l': (0, 0, 60), 'arm_2_r': (0, 0, 60)},
         'stride': {'leg_1_l': (0, 0, 25), 'leg_1_r': (0, 0, -20), 'leg_2_r': (0, 0, -20)}, 'bow': {'spine_2': (0, 0, -20)}}


def node_named(doc, name):
    i = next((i for i, n in enumerate(doc['nodes']) if n.get('name') == name and 'mesh' in n), None)
    if i is None:
        raise SystemExit(f"no mesh node {name!r} (there are {', '.join(n['name'] for n in doc['nodes'] if 'mesh' in n and 'name' in n)})")
    return doc['nodes'][i]


def skin_of(doc, binc, node):
    """(joint names, their rest matrices in model space, parent of each as an index or -1)"""
    s = doc['skins'][node['skin']]
    ibm = acc_read(doc, binc, s['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1).astype(np.float64)
    names = [doc['nodes'][j]['name'] for j in s['joints']]
    up = {c: i for i, n in enumerate(doc['nodes']) for c in n.get('children', [])}
    at = {j: k for k, j in enumerate(s['joints'])}
    return names, np.linalg.inv(ibm), [at.get(up.get(j), -1) for j in s['joints']]


def mesh_of(doc, binc, node):
    """points, normals, joints, weights, triangles of a node's mesh"""
    P, N, J, W, T, base = [], [], [], [], [], 0
    for pr in doc['meshes'][node['mesh']]['primitives']:
        a = pr['attributes']
        P.append(acc_read(doc, binc, a['POSITION']).astype(np.float64)); N.append(acc_read(doc, binc, a['NORMAL']).astype(np.float64))
        J.append(acc_read(doc, binc, a['JOINTS_0'], as_float=False).astype(np.int64)); W.append(acc_read(doc, binc, a['WEIGHTS_0']).astype(np.float64))
        T.append(acc_read(doc, binc, pr['indices'], as_float=False).reshape(-1, 3).astype(np.int64) + base); base += len(P[-1])
    W = np.concatenate(W)
    return np.concatenate(P), np.concatenate(N), np.concatenate(J), W / np.maximum(W.sum(1, keepdims=True), 1e-9), np.concatenate(T)


def between(a, b):
    """the smallest rotation that turns direction a into b"""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), float(a @ b)
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / max(1 + c, 1e-6)


def carry(p, j, w, src, dst):
    """points of a garment moved from the bones of src to those of dst (each: names, rest matrices)"""
    (sn, sm, _), (dn, dm, _) = src, dst
    a, b = {n: sm[i][:3, 3] for i, n in enumerate(sn)}, {n: dm[i][:3, 3] for i, n in enumerate(dn)}
    missing = sorted({sn[k] for k in np.unique(j[w > 0.01])} - set(b))
    if missing:
        raise SystemExit(f"the new body has no bone {', '.join(missing)}")
    wide = np.linalg.norm(b['arm_1_l'] - b['arm_1_r']) / np.linalg.norm(a['arm_1_l'] - a['arm_1_r'])
    out = np.zeros_like(p)
    for k in np.unique(j[w > 0]):
        n = sn[k]
        nx = NEXT.get(n)
        if nx in a and nx in b:
            u, v = a[nx] - a[n], b[nx] - b[n]
            d = u / np.linalg.norm(u)
            m = between(u, v) @ (wide * (np.eye(3) - np.outer(d, d)) + np.linalg.norm(v) / np.linalg.norm(u) * np.outer(d, d))
        else:
            m = np.eye(3) * wide
        out += (w * (j == k)).sum(1)[:, None] * ((p - a[n]) @ m.T + b[n])
    return out


def welded(p, t):
    """points at one place become one: (index of each point's place, places, triangles over places)"""
    _, first, inv = np.unique(np.round(p, 5), axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    t = inv[t]
    return inv, first, t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])]


def tri_normals(p, t):
    n = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def open_points(t, n):
    e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1)
    e, c = np.unique(e, axis=0, return_counts=True)
    o = np.zeros(n, bool)
    o[e[c == 1].ravel()] = True
    return o


def outside(body, bn, p, t, reach=0.05):
    """for the body points the garment covers: (which, how far outside the garment (minus = under it), triangle, corner shares).
    Covered: the nearest place of the garment is within reach, is not its open edge, and both face the same way"""
    fn = tri_normals(p, t)
    kd = cKDTree(p[t].mean(1))
    near = np.nonzero(cKDTree(p).query(body, distance_upper_bound=reach + 0.03)[0] < np.inf)[0]
    if not len(near):
        return near, np.zeros(0), np.zeros(0, int), np.zeros((0, 3))
    k = min(10, len(t))
    cand = kd.query(body[near], k)[1].reshape(len(near), k)
    q = np.repeat(body[near], k, 0)
    c = t[cand.ravel()]
    r = closest_on_triangles(q, p[c[:, 0]], p[c[:, 1]], p[c[:, 2]])
    hit = r[0] if isinstance(r, tuple) else r
    d = np.linalg.norm(q - hit, axis=1)
    d = d + 0.05 * (np.einsum('ij,ij->i', fn[cand.ravel()], np.repeat(bn[near], k, 0)) < 0.2)
    b = d.reshape(-1, k).argmin(1) + np.arange(len(near)) * k
    tri, hit = cand.ravel()[b], hit[b]
    A, B, C = (p[t[tri, i]] for i in range(3))
    v0, v1, v2 = B - A, C - A, hit - A
    d00, d01, d11 = (np.einsum('ij,ij->i', x, y) for x, y in ((v0, v0), (v0, v1), (v1, v1)))
    d20, d21 = np.einsum('ij,ij->i', v2, v0), np.einsum('ij,ij->i', v2, v1)
    den = np.maximum(d00 * d11 - d01 * d01, 1e-18)
    y, z = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den
    share = np.clip(np.stack([1 - y - z, y, z], 1), 0, 1)
    edge = open_points(t, len(p))[t[tri]]
    ok = (d[b] < reach) & ~((share * ~edge).sum(1) < 0.15)
    return near[ok], np.einsum('ij,ij->i', body[near] - hit, fn[tri])[ok], tri[ok], share[ok]


def limb(names, j, w):
    """share of each point that hangs on the left arm, the right arm, and the rest"""
    side = np.array([0 if re.match(r'(arm|hand|grip|index|middle|ring|pinky|thumb)_.*l$', n) else
                     1 if re.match(r'(arm|hand|grip|index|middle|ring|pinky|thumb)_.*r$', n) else 2 for n in names])
    return np.stack([(w * (side[j] == k)).sum(1) for k in range(3)], 1)


def push_out(q, t, body, bn, gap, on, body_on, rounds=30):
    """moves the garment off the body, along the body's own surface directions; the moves are evened out over the neighbours, so
    the cloth keeps its shape. A point of a sleeve looks only at that arm, a point of the trunk only at the trunk (on, body_on:
    limb()); in the armpit the two would push against each other"""
    n = len(q)
    e = np.unique(np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1), axis=0)
    deg = np.maximum(np.bincount(e.ravel(), minlength=n), 1)[:, None]
    mine = on.argmax(1)
    trees = {k: (np.nonzero(body_on[:, k] > 0.3)[0]) for k in np.unique(mine)}
    trees = {k: (i, cKDTree(body[i])) for k, i in trees.items() if len(i)}
    d = np.zeros_like(q)

    def off(d):
        x = q + d
        for k, (i, kd) in trees.items():
            m = np.nonzero(mine == k)[0]
            dist, c = kd.query(x[m], 6)
            f = 1 / np.maximum(dist, 1e-4)[..., None]
            nn = (bn[i[c]] * f).sum(1); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
            s = np.einsum('ij,ij->i', x[m] - (body[i[c]] * f).sum(1) / f.sum(1), nn)
            d[m] += nn * np.clip(gap - s, 0, 0.02)[:, None]
        return d
    for it in range(rounds):
        a = np.zeros((n, 3))
        np.add.at(a, e[:, 0], d[e[:, 1]]); np.add.at(a, e[:, 1], d[e[:, 0]])
        d = off(0.5 * d + 0.5 * a / deg)
        if it >= rounds - 8:                               # what still stands through between the points
            who, s, tri, share = outside(body, bn, q + d, t)
            c = t[tri]
            same = body_on[who[:, None], mine[c]].min(1) > 0.3 if len(who) else np.zeros(0, bool)
            bad = (s > -0.25 * gap) & (s < 0.03) & same
            need = np.minimum(s[bad] + 0.25 * gap, 0.01)[:, None] * share[bad] / np.maximum((share[bad] ** 2).sum(1, keepdims=True), 0.34)
            top, mv = np.zeros(n), np.zeros((n, 3))
            np.maximum.at(top, c[bad].ravel(), need.ravel())
            np.add.at(mv, c[bad].ravel(), np.repeat(bn[who[bad]], 3, 0) * need.reshape(-1, 1))
            d += mv / np.maximum(np.linalg.norm(mv, axis=1, keepdims=True), 1e-9) * top[:, None]
    return q + d


def skin_weights(q, t, body, bj, bw, on, body_on, joints, own_j, own_w):
    """bone weights for the garment from the nearest skin of the same limb, evened out; far from the skin the garment's own stay"""
    full = np.zeros((len(body), joints)); np.add.at(full, (np.arange(len(body))[:, None], bj), bw)
    own = np.zeros((len(q), joints)); np.add.at(own, (np.arange(len(q))[:, None], own_j), own_w)
    mine, got, near = on.argmax(1), own.copy(), np.zeros(len(q))
    for k in np.unique(mine):
        i, m = np.nonzero(body_on[:, k] > 0.3)[0], np.nonzero(mine == k)[0]
        if len(i):
            d, c = cKDTree(body[i]).query(q[m], 8)
            f = 1 / np.maximum(d, 2e-3)
            got[m] = (full[i[c]] * f[..., None]).sum(1) / f.sum(1, keepdims=True)
            near[m] = np.clip((0.12 - d[:, 0]) / 0.06, 0, 1)
    x = own + (got - own) * near[:, None]
    e = np.unique(np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1), axis=0)
    deg = np.maximum(np.bincount(e.ravel(), minlength=len(q)), 1)[:, None]
    for _ in range(2):
        a = np.zeros_like(x)
        np.add.at(a, e[:, 0], x[e[:, 1]]); np.add.at(a, e[:, 1], x[e[:, 0]])
        x = 0.5 * x + 0.5 * a / deg
    j = np.argsort(-x, 1)[:, :4]
    w = np.take_along_axis(x, j, 1)
    return j, w / w.sum(1, keepdims=True)


def posed(skin, turns):
    """each joint's move (4x4) from rest for a pose"""
    names, rest, parent = skin
    out = [None] * len(names)

    def of(i):
        if out[i] is None:
            up = of(parent[i]) if parent[i] >= 0 else np.eye(4)
            x, y, z = np.radians(turns.get(names[i], (0, 0, 0)))
            rx = np.array([[1, 0, 0], [0, np.cos(x), -np.sin(x)], [0, np.sin(x), np.cos(x)]])
            ry = np.array([[np.cos(y), 0, np.sin(y)], [0, 1, 0], [-np.sin(y), 0, np.cos(y)]])
            rz = np.array([[np.cos(z), -np.sin(z), 0], [np.sin(z), np.cos(z), 0], [0, 0, 1]])
            m = np.eye(4)
            m[:3, :3] = rz @ ry @ rx
            m[:3, 3] = rest[i][:3, 3] - m[:3, :3] @ rest[i][:3, 3]
            out[i] = up @ m
        return out[i]
    return np.array([of(i) for i in range(len(names))])


def bend(p, j, w, moves, n=None):
    m = np.einsum('ij,ijkl->ikl', w, moves[j])
    q = np.einsum('ijk,ik->ij', m[:, :3, :3], p) + m[:, :3, 3]
    if n is None:
        return q
    n = np.einsum('ijk,ik->ij', m[:, :3, :3], n)
    return q, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def check(path, node, body='body', log=print):
    """{pose: share of the covered body points that stand through, deepest in mm}"""
    doc, binc = read_glb(path)
    g, b = node_named(doc, node), node_named(doc, body)
    sg, sb = skin_of(doc, binc, g), skin_of(doc, binc, b)
    p, _, j, w, t = mesh_of(doc, binc, g)
    bp, bn, bj, bw, _ = mesh_of(doc, binc, b)
    _, first, tw = welded(p, t)
    out = {}
    for name, turns in POSES.items():
        q = bend(p, j, w, posed(sg, turns))[first]
        x, xn = bend(bp, bj, bw, posed(sb, turns), bn)
        who, s, _, _ = outside(x, xn, q, tw)
        through = s > THROUGH
        out[name] = {'covered': int(len(s)), 'through_percent': round(100 * float(through.mean()), 3) if len(s) else None,
                     'deepest_mm': round(1000 * float(max(s.max(), 0)), 1) if len(s) else None}
        log(f"CHECK {name}: {out[name]['through_percent']}% of {len(s)} covered body points show through, deepest {out[name]['deepest_mm']} mm")
    return out


def put(garment, node, model, out, name='clothes_coat', gap=0.006, log=print):
    gd, gb = read_glb(garment)
    doc, binc = read_glb(model)
    binc = bytearray(binc)
    gn, bn_ = node_named(gd, node), node_named(doc, 'body')
    src, dst = skin_of(gd, gb, gn), skin_of(doc, binc, bn_)
    if any(n.get('name') == name for n in doc['nodes']):
        raise SystemExit(f'the model already has a node {name}')
    prs = gd['meshes'][gn['mesh']]['primitives']
    if len(prs) != 1:
        raise SystemExit(f'{node} has {len(prs)} parts; a sheet of garment_sheet.py has one')
    p, _, j, w, t = mesh_of(gd, gb, gn)
    p = p.copy()
    inv, first, tw = welded(p, t)
    body, bn, bj, bw, _ = mesh_of(doc, binc, bn_)
    q0 = carry(p, j, w, src, dst)[first]
    on, body_on = limb(src[0], j, w)[first], limb(dst[0], bj, bw)
    q = push_out(q0, tw, body, bn, gap, on, body_on)
    vn = np.zeros_like(q)
    np.add.at(vn, tw.ravel(), np.repeat(np.cross(q[tw[:, 1]] - q[tw[:, 0]], q[tw[:, 2]] - q[tw[:, 0]]), 3, 0))
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
    a = prs[0]['attributes']
    to = np.array([dst[0].index(n) if n in dst[0] else 0 for n in src[0]])
    nj, nw = skin_weights(q, tw, body, bj, bw, on, body_on, len(dst[0]), to[j[first]], w[first])
    nj, nw = nj[inv], nw[inv]
    at = {'POSITION': acc_add(doc, binc, q[inv].astype(np.float32), 'VEC3', 5126), 'NORMAL': acc_add(doc, binc, vn[inv].astype(np.float32), 'VEC3', 5126),
          'JOINTS_0': acc_add(doc, binc, np.where(nw > 0, nj, 0).astype(np.uint16), 'VEC4', 5123), 'WEIGHTS_0': acc_add(doc, binc, nw.astype(np.float32), 'VEC4', 5126)}
    for k, ty in (('TEXCOORD_0', 'VEC2'), ('COLOR_0', 'VEC4')):
        if k in a:
            v = acc_read(gd, gb, a[k]).astype(np.float32)
            at[k] = acc_add(doc, binc, v, ty if v.shape[1] != 3 else 'VEC3', 5126)
    mat = json.loads(json.dumps(gd['materials'][prs[0]['material']])) if 'material' in prs[0] else {'doubleSided': True}
    pbr, tex = mat.get('pbrMetallicRoughness', {}), None
    for k in [k for k in mat if k.endswith('Texture')] + ['metallicRoughnessTexture']:
        mat.pop(k, None); pbr.pop(k, None) if k == 'metallicRoughnessTexture' else None
    if 'baseColorTexture' in pbr:
        im = gd['images'][gd['textures'][pbr['baseColorTexture']['index']]['source']]
        bv = gd['bufferViews'][im['bufferView']]
        data = bytes(gb[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']])
        while len(binc) % 4:
            binc.append(0)
        doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(binc), 'byteLength': len(data)}); binc += data
        doc.setdefault('images', []).append({'bufferView': len(doc['bufferViews']) - 1, 'mimeType': im['mimeType'], 'name': name})
        doc.setdefault('textures', []).append({'source': len(doc['images']) - 1})
        tex = len(doc['textures']) - 1
        pbr['baseColorTexture'] = {'index': tex}
    mat.update(name=name, doubleSided=True)
    doc.setdefault('materials', []).append(mat)
    doc['meshes'].append({'name': name, 'primitives': [{'attributes': at, 'material': len(doc['materials']) - 1,
                                                       'indices': acc_add(doc, binc, t.reshape(-1).astype(np.uint32), 'SCALAR', 5125)}]})
    doc['nodes'].append({'name': name, 'mesh': len(doc['meshes']) - 1, 'skin': bn_['skin']})
    i, k = doc['nodes'].index(bn_), len(doc['nodes']) - 1
    next((n['children'] for n in doc['nodes'] if i in n.get('children', [])), doc['scenes'][doc.get('scene', 0)]['nodes']).append(k)
    doc['buffers'][0]['byteLength'] = len(binc)
    write_glb(out, doc, bytes(binc))
    e = np.unique(np.sort(np.concatenate([tw[:, [0, 1]], tw[:, [1, 2]], tw[:, [2, 0]]]), 1), axis=0)
    ln = lambda x: np.linalg.norm(x[e[:, 0]] - x[e[:, 1]], axis=1)
    st = ln(q) / np.maximum(ln(p[first]), 1e-6)
    rep = {'points': len(q), 'pushed_mm_p95': round(1000 * float(np.percentile(np.linalg.norm(q - q0, axis=1), 95)), 1),
           'edge_length_against_the_garment_p5_p50_p95': [round(float(x), 2) for x in np.percentile(st, [5, 50, 95])],
           'most_stretched_edge': round(float(st.max()), 2), 'longest_edge_mm': [round(1000 * float(ln(x).max())) for x in (p[first], q)]}
    log(f"WEAR {name}: {rep['points']} points, pushed out up to {rep['pushed_mm_p95']} mm (95%), edges "
        f"{'/'.join(map(str, rep['edge_length_against_the_garment_p5_p50_p95']))} of the garment's length (5/50/95%), "
        f"longest edge {rep['longest_edge_mm'][1]} mm (on the garment {rep['longest_edge_mm'][0]})")
    rep['check'] = check(out, name, log=log)
    return rep


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('put'); a.add_argument('garment'); a.add_argument('--node', default='sheet_clothes'); a.add_argument('--on', required=True)
    a.add_argument('--out', required=True); a.add_argument('--name', default='clothes_coat'); a.add_argument('--gap-mm', type=float, default=6.0); a.add_argument('--report')
    a = sub.add_parser('check'); a.add_argument('model'); a.add_argument('--node', default='clothes_coat')
    o = ap.parse_args()
    if o.cmd == 'check':
        check(o.model, o.node)
    else:
        r = put(o.garment, o.node, o.on, o.out, o.name, o.gap_mm / 1000)
        if o.report:
            Path(o.report).write_text(json.dumps(r, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
