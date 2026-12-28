"""Real hands for realistic people: astra-hand's mesh (MIT) in place of the hands sheet3d built. A step after the build, like gnm_head.py.

    python -I tools/hand_mesh.py put --model rigged.glb --out hands.glb [--size film|game|N] [--preset woman] [--set tendons=0.5 ...]
    python -I tools/hand_mesh.py info                 the kit: sizes, presets, numbers

The hand is made again every time from the untouched kit (studio/assets/hands) and a few numbers, so nothing is changed for good:
the numbers come from --preset and --set now, and from the character's edit file later (batch 78). Without this step the model stays
as sheet3d built it.

What it does, for each hand of the model that has a hand bone and five fingers (hand_l, thumb_1_l .. pinky_3_l):
1. The kit hand is turned so that its wrist, middle knuckle and the line from index to little finger agree with the old hand's, and
   scaled to 0.108 of the person's height from wrist to middle fingertip. The left hand is the right one mirrored.
2. The character's finger bones keep their names but get the kit hand's own rests (where its mesh has its joints); new inverse bind
   matrices. Clips that curl fingers about their own axes (rig_clips.py, hand_rig.gd) work on the new rests unchanged.
3. The wrist: the kit hand is cut 8 mm under the place where the old hand began, below that point it is drawn in to lie inside the arm
   or the sleeve, and over the 16 mm above it its section goes over into the old hand's top ring, shape and bone weights included,
   so there is no step and nothing shows through a sleeve.
4. Colour: the old hand's skin colour, darkened in creases as astra's field shades it; the nails a little lighter. A normal map holds
   what the smaller mesh loses (from the full mesh) and astra's own skin relief: palm lines, knuckle creases.
5. The thumb web gets smoother weights, so the skin there does not fold into a sharp edge when the thumb crosses the palm.
6. astra's 8 movements become clips for the fingers of both hands: fingers_wave, fingers_rps ... (finger bones only).
grip_l and grip_r are not moved. Drawn and cartoon characters, gloves, paws and hands of fewer than five fingers keep their hands:
this step is only called for realistic people.
"""
import argparse, io, json, sys, time
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rig_clips as rc  # noqa: E402

KIT = HERE.parent / 'assets' / 'hands'
SIZES = {'film': 8000, 'game': 2000}              # triangles a hand: the row of pictures in batch 73 (docs/research/2026-12-28-laptop/HANDS_73.md)
MAP = {2000: 512, 4000: 1024, 8000: 1024, 16000: 2048, 'full': 2048}
FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky')
KIT_BONE = {f'{f}_{i}': f'{f}_0{i}_r' for f in FINGERS for i in (1, 2, 3)}
DEFAULTS = {'thumb_in': 12.0, 'thumb_down': 9.0, 'tendons': 1.0, 'veins': 1.0, 'creases': 1.0, 'nail_light': 0.18, 'length': 0.108}
PRESETS = {'man': {}, 'woman': {'tendons': 0.45, 'veins': 0.5}}
WRIST_IN, WRIST_BLEND = 0.008, 0.016


def _view(doc, binc, raw):
    while len(binc) % 4:
        binc.append(0)
    doc.setdefault('bufferViews', []).append({'buffer': 0, 'byteOffset': len(binc), 'byteLength': len(raw)})
    binc.extend(raw)
    return len(doc['bufferViews']) - 1


def _add(doc, binc, arr, typ):
    """an accessor that keeps the array's type (rig_clips.add_accessor writes floats only)"""
    arr = np.ascontiguousarray(arr)
    acc = {'bufferView': _view(doc, binc, arr.tobytes()), 'count': int(arr.shape[0]), 'type': typ,
           'componentType': {np.dtype(np.float32): 5126, np.dtype(np.uint16): 5123, np.dtype(np.uint32): 5125}[arr.dtype]}
    if arr.dtype == np.float32 and typ in ('SCALAR', 'VEC3'):
        a2 = arr.reshape(len(arr), -1)
        acc['min'], acc['max'] = a2.min(0).tolist(), a2.max(0).tolist()
    doc.setdefault('accessors', []).append(acc)
    return len(doc['accessors']) - 1


def numbers(preset=None, **set_):
    n = dict(DEFAULTS)
    n.update(PRESETS.get(preset or 'man', {}))
    n.update(set_)
    return n


_kit = None


def kit():
    global _kit
    if _kit is None:
        z = np.load(KIT / 'hand_kit.npz')
        _kit = {k: z[k] for k in z.files}
        for name in ('relief', 'pigment'):
            _kit[name] = np.asarray(Image.open(KIT / f'astra_{name}.jpg').convert('RGB'), np.float32) / 255
    return _kit


def normals(P, T):
    n = np.zeros_like(P)
    f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    for k in range(3):
        np.add.at(n, T[:, k], f)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def shape(num):
    """the full right hand in the kit's frame (metres) after the numbers: the smooth hand plus its relief, the back's scaled by tendons"""
    K = kit()
    S, r, d = K['full_smooth'].astype(float), K['full_relief'].astype(float), K['full_dorsal'].astype(float)
    rel = r * (1 + (num['tendons'] - 1) * d)
    return S + normals(S, K['full_tris']) * rel[:, None]


def rot(axis, deg):
    a = np.asarray(axis, float) / np.linalg.norm(axis)
    K_ = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    t = np.radians(deg)
    return np.eye(3) + np.sin(t) * K_ + (1 - np.cos(t)) * K_ @ K_


def thumb_rest(P, F, AB, names, num):
    """astra's open hand holds the thumb further out than a relaxed hand: turn it at its base (thumb_01) thumb_in degrees towards the
    fingers and thumb_down degrees towards the palm, so that the clips' curls close it over the palm; the skin follows by the weights"""
    pos = lambda n: AB[names.index(n)][:3, 3]
    h = pos('hand_r')
    mid = pos('middle_01_r') - h
    n = np.cross(mid, pos('pinky_01_r') - pos('index_01_r'))
    n /= np.linalg.norm(n)
    d = pos('thumb_03_r') - pos('thumb_02_r')
    side = np.cross(n, mid)
    sign = 1 if (d @ side) > 0 else -1                        # turning by +sign about n brings it towards the middle finger
    R = rot(n, -sign * num['thumb_in'])
    lift = np.cross(d, n)
    R = rot(lift, num['thumb_down']) @ R if np.linalg.norm(lift) > 1e-9 else R
    o = pos('thumb_01_r')
    M = np.eye(4)
    M[:3, :3] = R
    M[:3, 3] = o - R @ o
    ids = [names.index(f'thumb_0{i}_r') for i in (1, 2, 3)]
    w = F[:, ids].sum(1)[:, None]
    P = P * (1 - w) + (P @ R.T + M[:3, 3]) * w
    AB = AB.copy()
    for i in ids:
        AB[i] = M @ AB[i]
    return P, AB


def smooth_web(J, W, T, n, it=10):
    """smoother weights where the thumb's first bone meets the hand (kit bone indices: 0 hand, 13 thumb_01)"""
    F = np.zeros((n, 17))
    np.put_along_axis(F, J.astype(int), W.astype(float), 1)
    web = ((F[:, 13] > .03) & (F[:, 13] < .97)) | ((F[:, 0] > .03) & (F[:, 13] > .03))
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    e = np.concatenate([e, e[:, ::-1]])
    deg = np.bincount(e[:, 0], minlength=n).astype(float)
    grow = web.copy()
    for _ in range(4):                                      # a few rings around the seam
        g = grow.copy()
        np.logical_or.at(g, e[:, 0], grow[e[:, 1]])
        grow = g
    for _ in range(it):
        acc = np.zeros_like(F)
        np.add.at(acc, e[:, 0], F[e[:, 1]])
        F[grow] = .5 * F[grow] + .5 * (acc / np.maximum(deg, 1)[:, None])[grow]
    return F


def tangents(P, N, UV, T):
    t = np.zeros_like(P)
    b = np.zeros_like(P)
    e1, e2 = P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]
    d1, d2 = UV[T[:, 1]] - UV[T[:, 0]], UV[T[:, 2]] - UV[T[:, 0]]
    r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    r = np.where(abs(r) < 1e-14, 1e-14, r)
    ft = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / r[:, None]
    fb = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / r[:, None]
    for k in range(3):
        np.add.at(t, T[:, k], ft)
        np.add.at(b, T[:, k], fb)
    t -= N * (t * N).sum(1, keepdims=True)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-12)
    w = np.where((np.cross(N, t) * b).sum(1) < 0, -1., 1.)
    return np.c_[t, w]


def sample(img, u, v):
    h, w, _ = img.shape
    x, y = np.clip(u * w - .5, 0, w - 1.001), np.clip(v * h - .5, 0, h - 1.001)
    x0, y0 = x.astype(int), y.astype(int)
    fx, fy = (x - x0)[:, None], (y - y0)[:, None]
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy) + img[y0 + 1, x0] * (1 - fx) * fy
            + img[y0 + 1, x0 + 1] * fx * fy)


def detail(rest_mm, n, num, dorsal):
    """astra's skin relief at rest points (mm, kit frame): the normal bent as its viewer bends it (viewer/shading.js, skinDetail)"""
    K = kit()
    u, v = (rest_mm[:, 0] + 112) / 448, (128 - rest_mm[:, 1]) / 336
    a, b = sample(K['relief'], u, v), sample(K['relief'], u + .5, v)
    err = np.abs(np.c_[a[:, 2], b[:, 2]] - .5) * 182 - 0
    err = np.abs((np.c_[a[:, 2], b[:, 2]] - .5) * 182 - rest_mm[:, 2:3])
    back = err[:, 1] < err[:, 0]
    x = np.clip((err.min(1) - 1.2) / 4.8, 0, 1)
    visible = 1 - x * x * (3 - 2 * x)
    slope = (np.where(back[:, None], b, a)[:, :2] - .5) / .78
    g = np.c_[slope, np.zeros(len(slope))]
    s = g - n * (g * n).sum(1, keepdims=True)
    strength = 1 / np.sqrt(1 + 5.2 * (s * s).sum(1))
    amount = .83 * visible * strength * (num['creases'] + (num['veins'] - num['creases']) * dorsal)
    m = n + s * amount[:, None]
    return m / np.linalg.norm(m, axis=1, keepdims=True)


def bake(P, T, UV, NL, TL, rest, Pfull, Nfull, num, dorsal_full, size):
    """the normal map of a smaller mesh: for every texel the full mesh's normal near that point, bent by astra's skin relief,
    in the smaller mesh's tangent frame"""
    px, tri, bary = [], [], []
    U = UV * size - .5
    for f, (a, b, c) in enumerate(T):
        q = U[[a, b, c]]
        lo, hi = np.floor(q.min(0)).astype(int), np.ceil(q.max(0)).astype(int)
        xs, ys = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
        pts = np.c_[xs.ravel(), ys.ravel()].astype(float)
        m = np.array([q[1] - q[0], q[2] - q[0]]).T
        if abs(np.linalg.det(m)) < 1e-12:
            continue
        l12 = np.linalg.solve(m, (pts - q[0]).T).T
        l0 = 1 - l12.sum(1)
        ok = (l0 > -.02) & (l12[:, 0] > -.02) & (l12[:, 1] > -.02)
        if ok.any():
            px.append(pts[ok].astype(int))
            tri.append(np.full(ok.sum(), f))
            bary.append(np.c_[l0[ok], l12[ok]])
    px, tri, bary = np.concatenate(px), np.concatenate(tri), np.clip(np.concatenate(bary), 0, 1)
    bary /= bary.sum(1, keepdims=True)
    inside = (px >= 0).all(1) & (px < size).all(1)
    px, tri, bary = px[inside], tri[inside], bary[inside]
    corner = T[tri]
    p = np.einsum('ij,ijk->ik', bary, P[corner])
    n = np.einsum('ij,ijk->ik', bary, NL[corner])
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    t = np.einsum('ij,ijk->ik', bary, TL[corner][:, :, :3])
    t -= n * (t * n).sum(1, keepdims=True)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-12)
    w = TL[corner[:, 0], 3]
    bt = np.cross(n, t) * w[:, None]
    # the full mesh's normal where the line along n meets it: of the 8 nearest full points, the one closest to that line
    d, i = cKDTree(Pfull).query(p, 8)
    rel = Pfull[i] - p[:, None]
    perp = np.linalg.norm(rel - (rel * n[:, None]).sum(2)[:, :, None] * n[:, None], axis=2)
    perp += 1e3 * ((Nfull[i] * n[:, None]).sum(2) < .2)
    best = np.argsort(perp, 1)[:, :3]
    wt = 1 / (np.take_along_axis(perp, best, 1) + 1e-5)
    nf = (Nfull[np.take_along_axis(i, best, 1)] * wt[:, :, None]).sum(1)
    nf /= np.linalg.norm(nf, axis=1, keepdims=True)
    dor = (dorsal_full[np.take_along_axis(i, best[:, :1], 1)[:, 0]]).astype(float)
    rest_mm = np.einsum('ij,ijk->ik', bary, rest[corner]) * 1000
    nf = detail(rest_mm, nf, num, dor)
    enc = np.c_[(nf * t).sum(1), (nf * bt).sum(1), (nf * n).sum(1)]
    img = np.zeros((size, size, 3), np.float32)
    have = np.zeros((size, size), bool)
    img[px[:, 1], px[:, 0]] = enc * .5 + .5
    have[px[:, 1], px[:, 0]] = True
    for _ in range(6):                                          # spread the edges of the charts outwards, so mipmaps do not bleed
        grow = np.zeros_like(img)
        cnt = np.zeros((size, size))
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            sh = np.roll(np.roll(have, dy, 0), dx, 1)
            grow += np.roll(np.roll(img, dy, 0), dx, 1) * sh[:, :, None]
            cnt += sh
        new = ~have & (cnt > 0)
        img[new] = grow[new] / cnt[new][:, None]
        have |= new
    img[~have] = (.5, .5, 1)
    return Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype(np.uint8))


def lod_name(size):
    s = SIZES.get(size, size)
    return 'full' if s in ('full', 0, '0') else int(s)


def hand(num, size):
    """the right hand at one size: points, normals, tangents, UVs, triangles, kit bone weights, nail and ao, the normal map"""
    K = kit()
    lod = lod_name(size)
    Tf = K['full_tris']
    Ff = smooth_web(K['full_joints'], K['full_weights'], Tf, len(K['full_smooth']))
    Pf, AB = thumb_rest(shape(num), Ff, K['bone_rest'].astype(float), list(K['bone_names']), num)
    Nf = normals(Pf, Tf)
    vid, uv, ct = K[f'lod{lod}_vid'], K[f'lod{lod}_uv'], K[f'lod{lod}_tris']
    LT = vid[ct]                                              # the same triangles on the points of the full mesh
    used = np.unique(LT)
    Nl = normals(Pf, LT)[vid]
    P = Pf[vid]
    TL = tangents(P, Nl, uv, ct)
    F = Ff[vid]
    rest = K['full_smooth'].astype(float) + normals(K['full_smooth'].astype(float), Tf) * K['full_relief'].astype(float)[:, None]
    nmap = bake(P, ct, uv, Nl, TL, rest[vid], Pf, Nf, num, K['full_dorsal'], MAP[lod])
    del used
    return dict(P=P, N=Nl, TAN=TL, UV=uv, T=ct, F=F, nail=K['full_nail'][vid], ao=K['full_ao'][vid].astype(float), map=nmap, lod=lod, AB=AB)


def frame(y, x):
    y = y / np.linalg.norm(y)
    x = x - y * (x @ y)
    x /= np.linalg.norm(x)
    return np.stack([x, y, np.cross(x, y)], 1)


def ring(X, c, axis, ref, bins=24):
    """median radius and centre of points X around an axis through c, per angle bin (ref: the direction of angle 0)"""
    rel = X - c
    rel = rel - (rel @ axis)[:, None] * axis
    side = np.cross(axis, ref)
    ang = np.arctan2(rel @ side, rel @ ref)
    k = ((ang + np.pi) / (2 * np.pi) * bins).astype(int) % bins
    cen = rel.mean(0)
    rad = np.linalg.norm(rel - cen, axis=1)
    out = np.array([np.median(rad[k == b]) if (k == b).sum() else np.nan for b in range(bins)])
    good = ~np.isnan(out)
    out = np.interp(np.arange(bins), np.flatnonzero(good), out[good], period=bins)
    return out, cen


def profile(rel, u, levels, axis, ref, bins=24, half=.002):
    """rings (radius per angle bin) and centres of points around the axis at several heights"""
    R, C = [], []
    for lv in levels:
        sel = np.abs(u - lv) < half
        if sel.sum() < 12:
            sel = np.argsort(np.abs(u - lv))[:40]
        r, c = ring(rel[sel], np.zeros(3), axis, ref, bins)
        R.append(r)
        C.append(c)
    return np.array(R), np.array(C)


def cap_start(bu, br, b0):
    """from the arm's last point down to where its radius is 95 % of the radius 12 mm further down"""
    full = np.median(br[np.abs(bu - (b0 - .012)) < .0015]) if (np.abs(bu - (b0 - .012)) < .0015).sum() > 5 else None
    if full is None:
        return b0
    for d in np.arange(0, .010, .001):
        sel = np.abs(bu - (b0 - d)) < .0008
        if sel.sum() > 5 and np.median(br[sel]) >= .95 * full:
            return b0 - d
    return b0 - .010


def inside(V, cw, axis, ref, BP, b0, du=.002, bins=36):
    """kit points under the arm's end stay inside it: at most 0.9 of the arm's least radius near them, along the same direction"""
    side = np.cross(axis, ref)
    def polar(X):
        u = (X - cw) @ axis
        r = X - cw - u[:, None] * axis
        return u, np.linalg.norm(r, axis=1), ((np.arctan2(r @ side, r @ ref) + np.pi) / (2 * np.pi) * bins).astype(int) % bins, r
    bu, br, ba, _ = polar(BP)
    u, r, a, rv = polar(V)
    lo = b0 - .02
    cells = {}
    for i in np.flatnonzero((bu > lo) & (bu < b0 + .002)):
        key = (int((bu[i] - lo) / du), ba[i])
        cells[key] = min(cells.get(key, 1e9), br[i])
    V = V.copy()
    for i in np.flatnonzero((u < b0) & (u > lo)):
        c = int((u[i] - lo) / du)
        lim = min((cells.get((c + dc, (a[i] + da) % bins), 1e9) for dc in (-1, 0, 1) for da in (-1, 0, 1)))
        if lim < 1e8 and r[i] > .9 * lim:
            V[i] = cw + u[i] * axis + rv[i] * (.9 * lim / r[i])
    return V


def arm_end(doc, binc, joints, jname, s, cw, axis):
    """how far along the arm (from the wrist joint) the body's skin or sleeve ends: its points that follow the forearm or the hand"""
    want = {jname.index(n) for n in (f'arm_2_{s}', f'hand_{s}') if n in jname}
    best, pts, wts, cols = None, [], [], []
    for node in doc['nodes']:
        if 'mesh' not in node or 'skin' not in node or doc['meshes'][node['mesh']].get('name', '').startswith('hand_'):
            continue
        for pr in doc['meshes'][node['mesh']]['primitives']:
            at = pr['attributes']
            if 'JOINTS_0' not in at:
                continue
            P = rc.accessor(doc, binc, at['POSITION']).astype(float)
            J = rc.accessor(doc, binc, at['JOINTS_0']).astype(int)
            W = rc.accessor(doc, binc, at['WEIGHTS_0']).astype(float)
            dom = J[np.arange(len(J)), np.argmax(W, 1)]
            sel = np.isin(dom, list(want))
            if sel.any():
                u = (P[sel] - cw) @ axis
                d = np.linalg.norm((P[sel] - cw) - np.outer(u, axis), axis=1)
                near = d < .08
                if near.any():
                    best = max(best if best is not None else -1, float(np.percentile(u[near], 99.5)))
                    F = np.zeros((sel.sum(), len(joints)))
                    np.put_along_axis(F, J[sel], W[sel], 1)
                    pts.append(P[sel][near])
                    wts.append(F[near])
                    cols.append(point_colours(doc, binc, pr, np.flatnonzero(sel)[near]))
    if best is None:
        return None, None, None
    return best, np.concatenate(pts), np.concatenate(wts), np.concatenate(cols)


def point_colours(doc, binc, pr, idx):
    """the colour of some points of a primitive: its texture at their UVs times the factor, or their vertex colour (0..1 RGB)"""
    at = pr['attributes']
    mat = doc['materials'][pr['material']] if 'material' in pr else {}
    pbr = mat.get('pbrMetallicRoughness', {})
    col = np.tile(np.array(pbr.get('baseColorFactor', [1, 1, 1, 1])[:3], float), (len(idx), 1))
    if 'COLOR_0' in at:
        col *= rc.accessor(doc, binc, at['COLOR_0'])[idx, :3].astype(float)
    tex = pbr.get('baseColorTexture')
    if tex is not None and 'TEXCOORD_0' in at:
        img = doc['images'][doc['textures'][tex['index']]['source']]
        v = doc['bufferViews'][img['bufferView']]
        o = v.get('byteOffset', 0)
        im = np.asarray(Image.open(io.BytesIO(bytes(binc[o:o + v['byteLength']]))).convert('RGB'), np.float32) / 255
        uv = rc.accessor(doc, binc, at['TEXCOORD_0'])[idx].astype(float)
        h, w, _ = im.shape
        col *= (im[np.clip((uv[:, 1] % 1) * h, 0, h - 1).astype(int), np.clip((uv[:, 0] % 1) * w, 0, w - 1).astype(int)]) ** 2.2
    return col


def angle_bin(rel, axis, ref, bins=24):
    side = np.cross(axis, ref)
    ang = np.arctan2(rel @ side, rel @ ref)
    return (ang + np.pi) / (2 * np.pi) * bins


def put(doc, binc, num, size='film', log=print):
    """the kit hands on a rigged sheet3d model (doc and binc from rig_clips.read_glb), in place; returns what it did per side"""
    K = kit()
    rig = rc.Rig(doc)
    H = hand(num, size)
    names = list(K['bone_names'])
    AB = H['AB']
    skin = doc['skins'][0]
    joints = skin['joints']
    jname = [doc['nodes'][j].get('name', '') for j in joints]
    ibm = rc.accessor(doc, binc, skin['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)
    CB = np.linalg.inv(ibm)                                   # bind worlds
    tipmask = H['F'][:, names.index('middle_03_r')] > .5
    done = {}
    img = H['map']
    buf = io.BytesIO()
    img.save(buf, 'PNG')
    mat = None
    anims = {name: [] for name in K['clip_names']}
    for s in 'lr':
        need = [f'hand_{s}', f'arm_2_{s}'] + [f'{f}_{i}_{s}' for f in FINGERS for i in (1, 2, 3)]
        if any(n not in jname for n in need) or not any(m.get('name') == f'hand_{s}' for m in doc['meshes']):
            log(f'{s}: no five-fingered hand with its own mesh; kept')
            continue
        c = lambda n: CB[jname.index(n)][:3, 3]
        mir = np.eye(3) if s == 'r' else np.diag([-1., 1, 1])
        a = lambda n: mir @ AB[names.index(n)][:3, 3]
        aw, cw = a('hand_r'), c(f'hand_{s}')
        Ha = frame(a('middle_01_r') - aw, a('pinky_01_r') - a('index_01_r'))
        Hc = frame(c(f'middle_1_{s}') - cw, c(f'pinky_1_{s}') - c(f'index_1_{s}'))
        Q = Hc @ Ha.T
        L = np.linalg.norm(H['P'][tipmask] @ mir.T - aw, axis=1).max()
        k = num['length'] * rig.height / L
        V = (H['P'] @ mir.T - aw) @ Q.T * k + cw
        N = H['N'] @ mir.T @ Q.T
        TG = np.c_[H['TAN'][:, :3] @ mir.T @ Q.T, H['TAN'][:, 3] * np.linalg.det(mir)]
        # finger bones: the kit's rests, our names
        hand_j = jname.index(f'hand_{s}')
        hand_node = joints[hand_j]
        for f in FINGERS:
            up_world = rig.world[hand_node]
            for i in (1, 2, 3):
                m = AB[names.index(f'{f}_0{i}_r')]
                X = np.eye(4)
                X[:3, :3] = Q @ mir @ m[:3, :3] @ mir
                X[:3, 3] = Q @ (mir @ m[:3, 3] - aw) * k + cw
                ji = jname.index(f'{f}_{i}_{s}')
                node = doc['nodes'][joints[ji]]
                loc = np.linalg.inv(up_world) @ X
                sc = np.linalg.norm(loc[:3, :3], axis=0)
                node.pop('matrix', None)
                node.pop('scale', None)
                node['translation'] = loc[:3, 3].tolist()
                node['rotation'] = [float(x) for x in rc.mat_quat(loc[:3, :3] / sc)]
                CB[ji] = X
                up_world = up_world @ loc
        # the wrist: where the old hand began, its top ring, and the kit hand drawn into it
        mesh = next(m for m in doc['meshes'] if m.get('name') == f'hand_{s}')
        prim = mesh['primitives'][0]
        OP = rc.accessor(doc, binc, prim['attributes']['POSITION']).astype(float)
        OJ = rc.accessor(doc, binc, prim['attributes']['JOINTS_0']).astype(int)
        OW = rc.accessor(doc, binc, prim['attributes']['WEIGHTS_0']).astype(float)
        OC = rc.accessor(doc, binc, prim['attributes']['COLOR_0'])[:, :3].astype(float) if 'COLOR_0' in prim['attributes'] else None
        axis = cw - c(f'arm_2_{s}')
        axis /= np.linalg.norm(axis)
        ref = Hc[:, 2] - axis * (Hc[:, 2] @ axis)
        ref /= np.linalg.norm(ref)
        ou = (OP - cw) @ axis
        u = (V - cw) @ axis
        b0, BP, BW, BC = arm_end(doc, binc, joints, jname, s, cw, axis)
        if b0 is None:                                        # no arm skin: the old hand's own top
            b0, BP, BW, BC = ou.min() + .01, OP, None, None
        rel = V - cw - u[:, None] * axis
        bu = (BP - cw) @ axis
        brel = BP - cw - bu[:, None] * axis
        b0 = cap_start(bu, np.linalg.norm(brel, axis=1), b0)  # the arm's end is often rounded inwards: join where it is still full
        end = np.abs(bu - (b0 - .002)) < .002
        R0, C0 = ring(brel[end], np.zeros(3), axis, ref) if end.sum() > 12 else ring(brel[np.argsort(np.abs(bu - b0))[:40]], np.zeros(3), axis, ref)
        kend = np.abs(u - (b0 - .002)) < .002
        K0, KC = ring(rel[kend], np.zeros(3), axis, ref) if kend.sum() > 12 else (R0, C0)
        skin_c = np.median(OC / (65535 if OC.max() > 255 else 255 if OC.max() > 1 else 1), 0) if OC is not None else np.array([.78, .58, .48])
        # a sleeve or a cuff (wider than the wrist and not of the skin's colour): the hand stays its own size inside it
        arm_c = np.median(BC[end], 0) if BC is not None and end.sum() else skin_c
        sleeve = float(np.median(R0 / K0)) > 1.15 and float(np.abs(arm_c ** (1 / 2.2) - skin_c ** (1 / 2.2)).max()) > .12
        q0 = np.ones(24) if sleeve else R0 / K0 * 1.01         # a hair wider, so the arm's rim is covered
        kb = angle_bin(rel - KC, axis, ref)
        x = np.r_[q0, q0[:1]]
        k0 = np.floor(kb).astype(int) % 24
        q = x[k0] * (1 - (kb - np.floor(kb))) + x[k0 + 1] * (kb - np.floor(kb))
        g = np.clip((u - b0) / WRIST_BLEND, 0, 1)
        g = g * g * (3 - 2 * g)                               # 0 where the arm ends, 1 at 16 mm above it
        under = np.clip((b0 - u) / WRIST_IN, 0, 1) * .08      # under the arm's end: drawn in, so it stays inside the arm
        f_ = np.where(u < b0, q * (1 - under), (1 - g) * q + g)
        cen = (C0 - KC) * np.where(u < b0, 1, 1 - g)[:, None]
        V = cw + u[:, None] * axis + (rel - KC) * f_[:, None] + KC + cen
        V = inside(V, cw, axis, ref, BP, b0)
        r_old, r_new = R0, K0
        keep = (u[H['T']] > b0 - WRIST_IN).any(1)
        T = H['T'][keep]
        if s == 'l':
            T = T[:, ::-1]
        # bone weights: the kit's mapped to ours, over into the old hand's top ring near the wrist
        to = np.zeros(17, int)
        for kn in names:
            to[names.index(kn)] = jname.index(f'hand_{s}') if kn == 'hand_r' else jname.index(f'arm_2_{s}') if kn == 'lowerarm_r' else \
                jname.index(next(o for o, v in KIT_BONE.items() if v == kn) + f'_{s}')
        WC = np.zeros((len(V), len(joints)))
        for kb_ in range(17):
            WC[:, to[kb_]] += H['F'][:, kb_]
        if BW is None:
            BW = np.zeros((len(OP), len(joints)))
            np.put_along_axis(BW, OJ, OW, 1)
        ring_pts = np.flatnonzero(np.abs(bu - b0) < .006)
        _, near = cKDTree(BP[ring_pts]).query(V)
        blend = (1 - g)[:, None]
        WC = WC * (1 - blend) + BW[ring_pts[near]] * blend
        jj = np.argsort(-WC, 1)[:, :4]
        ww = np.take_along_axis(WC, jj, 1)
        zero = ww.sum(1) < 1e-9
        jj[zero, 0], ww[zero] = jname.index(f'hand_{s}'), (1, 0, 0, 0)
        ww /= ww.sum(1, keepdims=True)
        # colour: the old hand's, darkened in creases; nails lighter
        nail_c = skin_c + (1 - skin_c) * num['nail_light']
        col = np.where(H['nail'][:, None], nail_c, skin_c) * (.55 + .45 * H['ao'])[:, None]
        used = np.unique(T)
        re = -np.ones(len(V), int)
        re[used] = np.arange(len(used))
        T = re[T]
        if mat is None:
            view = _view(doc, binc, buf.getvalue())
            doc.setdefault('images', []).append(dict(bufferView=view, mimeType='image/png', name='hand_normal'))
            doc.setdefault('samplers', []).append(dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071))
            doc.setdefault('textures', []).append(dict(source=len(doc['images']) - 1, sampler=len(doc['samplers']) - 1))
            doc['materials'].append(dict(name='hand_skin', normalTexture=dict(index=len(doc['textures']) - 1),
                                         pbrMetallicRoughness=dict(baseColorFactor=[1, 1, 1, 1], metallicFactor=0, roughnessFactor=.62)))
            mat = len(doc['materials']) - 1
        attrs = dict(POSITION=_add(doc, binc, V[used].astype(np.float32), 'VEC3'),
                     NORMAL=_add(doc, binc, N[used].astype(np.float32), 'VEC3'),
                     TANGENT=_add(doc, binc, TG[used].astype(np.float32), 'VEC4'),
                     TEXCOORD_0=_add(doc, binc, H['UV'][used].astype(np.float32), 'VEC2'),
                     COLOR_0=_add(doc, binc, np.c_[col[used], np.ones(len(used))].astype(np.float32), 'VEC4'),
                     JOINTS_0=_add(doc, binc, jj[used].astype(np.uint16), 'VEC4'),
                     WEIGHTS_0=_add(doc, binc, ww[used].astype(np.float32), 'VEC4'))
        mesh['primitives'] = [dict(attributes=attrs, indices=_add(doc, binc, T.astype(np.uint32).ravel(), 'SCALAR'), material=mat)]
        mesh.pop('weights', None)
        (mesh.get('extras') or {}).pop('targetNames', None)
        # the 8 movements as finger clips on this side
        Hrest = Q @ mir @ AB[names.index('hand_r')][:3, :3] @ mir
        CH = rig.world[hand_node][:3, :3]
        CH = CH / np.linalg.norm(CH, axis=0)
        for ai, name in enumerate(K['clip_names']):
            R = K['clip_local'][ai].astype(float)                  # 96 x 15 x 3 x 3, relative to the parent in the kit
            for kidx in range(1, 16):
                kn = names[kidx]
                ours = next(o for o, v in KIT_BONE.items() if v == kn) + f'_{s}'
                loc = mir @ R[:, kidx - 1] @ mir
                if kn.endswith('_01_r'):
                    loc = (CH.T @ Hrest) @ loc
                q = np.array([rc.mat_quat(m) for m in loc])
                for t in range(1, len(q)):
                    if q[t] @ q[t - 1] < 0:
                        q[t] = -q[t]
                anims[name].append((joints[jname.index(ours)], q))
        done[s] = dict(scale=round(float(k), 4), triangles=int(len(T)), arm_end_mm=round(float(b0 * 1000), 1),
                       arm_mm=round(float(np.median(r_old) * 1000), 1), kit_wrist_mm=round(float(np.median(r_new) * 1000), 1), sleeve=sleeve, hand_mm=round(float(L * k * 1000)))
        log(f'{s}: {len(T)} triangles, scale {k:.3f}, arm ends {b0 * 1000:.0f} mm from the wrist joint, '
            f'radius there arm {np.median(r_old) * 1000:.1f} mm, kit {np.median(r_new) * 1000:.1f} mm'
            f'{", sleeve" if sleeve else ""}')
    if not done:
        return done
    ibm_new = np.stack([np.linalg.inv(m).T for m in CB]).astype(np.float32)
    skin['inverseBindMatrices'] = _add(doc, binc, ibm_new.reshape(-1, 16), 'MAT4')
    times = _add(doc, binc, (np.arange(96) / 24).astype(np.float32), 'SCALAR')
    doc['accessors'][times]['min'], doc['accessors'][times]['max'] = [0.0], [95 / 24]
    doc.setdefault('animations', [])
    for name, chans in anims.items():
        sm, ch = [], []
        for node, q in chans:
            sm.append(dict(input=times, output=_add(doc, binc, q.astype(np.float32), 'VEC4'), interpolation='LINEAR'))
            ch.append(dict(sampler=len(sm) - 1, target=dict(node=int(node), path='rotation')))
        doc['animations'] = [a for a in doc['animations'] if a.get('name') != f'fingers_{name}']
        doc['animations'].append(dict(name=f'fingers_{name}', samplers=sm, channels=ch))
    doc.setdefault('extras', {})['hand_mesh'] = dict(kit='astra-hand v6 7be9bec (MIT)', size=str(H['lod']), numbers=num, sides=done)
    return done


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('put')
    p.add_argument('--model', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--size', default='film', help='film, game, or a kit size: 2000 4000 8000 16000 full')
    p.add_argument('--preset', choices=sorted(PRESETS))
    p.add_argument('--set', nargs='*', default=[], help='number=value, e.g. tendons=0.5')
    sub.add_parser('info')
    o = ap.parse_args()
    if o.cmd == 'info':
        K = kit()
        print(json.dumps(dict(sizes=SIZES, kit=[k[3:-4] for k in K if k.endswith('_vid')], presets=PRESETS, defaults=DEFAULTS,
                              clips=[f'fingers_{n}' for n in K['clip_names']]), indent=1))
        return
    t0 = time.time()
    num = numbers(o.preset, **{k: float(v) for k, v in (x.split('=') for x in o.set)})
    doc, binc = rc.read_glb(o.model)
    done = put(doc, binc, num, o.size if o.size in SIZES else ('full' if o.size == 'full' else int(o.size)))
    if not done:
        print('no hand to replace; nothing written')
        sys.exit(3)
    rc.write_glb(o.out, doc, binc)
    print(f'{o.out}: {time.time() - t0:.1f} s')


if __name__ == '__main__':
    main()
