"""Clothes and hair as their own pieces over a base body, on the character's one skeleton (decision 10).

    python -I tools/layers.py split CLOTHED.glb --base BASE.glb --out LAYERED.glb [--report layers.json]
    python -I tools/layers.py split CLOTHED.glb --regions REGIONS.glb --clothes top,bottom --hair hair --out LAYERED.glb
    python -I tools/layers.py show LAYERED.glb            the pieces in a layered model
    python -I tools/layers.py parts REGIONS.glb           a model's colour parts, to choose from

Two ways, one before the build and one after it:

* **From the base body pictures** (`--base`; CHARACTER_SHEET_PROMPT section 8): the same character in a grey bodysuit and
  bald, built by sheet3d like the normal pictures. The body is that base model. Clothes and hair are the parts of the
  normal model that stand off the base body, or whose colour differs from it (a tight shirt over the grey suit). What is
  above the neck is hair (a turban or a hat counts as hair too); the rest is clothes. Hands, face and feet that show
  bare in both stay with the body.
* **From the colour parts of a model already built** (`--regions`, `sheet3d regions`): you name which parts are clothes
  and which are hair. There is no body under them (it was never seen), so the body is the whole model as it was and the
  clothes are a copy of those parts lifted a little off it: they can be hidden, recoloured, given their own material or
  moved by cloth, but under them the body still shows the painted clothes.

A model that comes with its hair as a piece of its own (sheet3d builds people so, over a skull) keeps that node "hair" as it
is; no second one is cut out of the body.

The output keeps the normal model's skeleton, its bone edits and face joints: the body, clothes and hair are three
meshes (nodes "body", "clothes", "hair") skinned to the same joints, each with its own material, so every animation
clip moves them together. The base body takes the bone weights of the nearest point of the normal model. The pieces are
listed in the GLB's extras ("layers") for the cloth and hair steps.

Axes as everywhere in the studio: glTF, Y up, the character faces +X.
"""
import argparse, json, re, struct, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rig_clips import read_glb, write_glb, compact  # noqa: E402

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
NORM = {np.uint8: 255.0, np.uint16: 65535.0, np.int8: 127.0, np.int16: 32767.0}


def acc_read(doc, binc, i, as_float=True):
    a = doc['accessors'][i]
    v = doc['bufferViews'][a['bufferView']]
    dt = np.dtype(CT[a['componentType']])
    n = NC[a['type']]
    off = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    stride = v.get('byteStride') or dt.itemsize * n
    raw = np.frombuffer(bytes(binc[off:off + stride * (a['count'] - 1) + dt.itemsize * n]) if a['count'] else b'', np.uint8)
    if stride == dt.itemsize * n:
        arr = np.frombuffer(raw.tobytes(), dt).reshape(a['count'], n) if a['count'] else np.zeros((0, n), dt)
    else:
        arr = np.stack([np.frombuffer(raw[k * stride:k * stride + dt.itemsize * n].tobytes(), dt) for k in range(a['count'])])
    if as_float and a.get('normalized') and dt.type in NORM:
        return arr.astype(np.float32) / NORM[dt.type]
    return arr


def acc_add(doc, binc, arr, typ, ctype=5126, normalized=False, target=None):
    dt = CT[ctype]
    arr = np.ascontiguousarray(arr)
    if normalized and np.dtype(dt).type in NORM and arr.dtype.kind == 'f':
        arr = np.clip(np.round(arr * NORM[np.dtype(dt).type]), 0, NORM[np.dtype(dt).type])
    arr = arr.astype(dt)
    while len(binc) % 4:
        binc.append(0)
    off = len(binc)
    binc.extend(arr.tobytes())
    view = {'buffer': 0, 'byteOffset': off, 'byteLength': arr.nbytes}
    if target:
        view['target'] = target
    doc['bufferViews'].append(view)
    a = {'bufferView': len(doc['bufferViews']) - 1, 'componentType': ctype, 'count': int(arr.shape[0]), 'type': typ}
    if normalized:
        a['normalized'] = True
    if typ == 'VEC3' and ctype == 5126 and len(arr):
        a['min'] = [float(x) for x in arr.min(0)]; a['max'] = [float(x) for x in arr.max(0)]
    if typ == 'SCALAR' and len(arr):
        a['min'] = [int(arr.min())]; a['max'] = [int(arr.max())]
    doc['accessors'].append(a)
    return len(doc['accessors']) - 1


def texture_colours(doc, binc, pr, uv):
    """linear RGBA per vertex from the primitive's base colour texture at its UVs (times the colour factor), or None
    when the primitive has no texture. A model built with pictures taken at an angle is coloured this way."""
    mats = doc.get('materials') or []
    pbr = (mats[pr['material']] if 'material' in pr and pr['material'] < len(mats) else {}).get('pbrMetallicRoughness') or {}
    ti = (pbr.get('baseColorTexture') or {}).get('index')
    if ti is None or uv is None:
        return None
    import io
    from PIL import Image
    img = doc['images'][doc['textures'][ti]['source']]
    bv = doc['bufferViews'][img['bufferView']]
    raw = bytes(binc[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']])
    im = np.asarray(Image.open(io.BytesIO(raw)).convert('RGBA'), np.float32) / 255.0
    h, w = im.shape[:2]
    x = np.clip(uv[:, 0] % 1.0 * (w - 1), 0, w - 1)
    y = np.clip(uv[:, 1] % 1.0 * (h - 1), 0, h - 1)
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    x1, y1 = np.minimum(x0 + 1, w - 1), np.minimum(y0 + 1, h - 1)
    fx, fy = (x - x0)[:, None], (y - y0)[:, None]
    c = (im[y0, x0] * (1 - fx) * (1 - fy) + im[y0, x1] * fx * (1 - fy) + im[y1, x0] * (1 - fx) * fy + im[y1, x1] * fx * fy)
    rgb = np.where(c[:, :3] <= 0.04045, c[:, :3] / 12.92, ((c[:, :3] + 0.055) / 1.055) ** 2.4)    # the texture is sRGB
    f = np.asarray(pbr.get('baseColorFactor', [1, 1, 1, 1]), np.float32)
    return (np.hstack([rgb, c[:, 3:4]]) * f).astype(np.float32)


def skinned_mesh(doc, binc, bake=False, node=None):
    """(node index, attributes {name: array}, triangles (n,3), triangle part names) of the model's skinned mesh,
    its primitives joined; the part name is the primitive's material name (the colour regions). The UVs come along
    (TEXCOORD_0) when every primitive has them; with bake, a textured primitive's texture goes into its vertex colours,
    so the pieces can be coloured from the vertices alone. node: another mesh than the first."""
    ni = node if node is not None else next((i for i, n in enumerate(doc['nodes']) if 'mesh' in n and 'skin' in n), None)
    if ni is None:
        raise SystemExit('no skinned mesh: layers works on a model with a skeleton (a sheet3d build)')
    mesh = doc['meshes'][doc['nodes'][ni]['mesh']]
    names = ('POSITION', 'NORMAL', 'COLOR_0', 'JOINTS_0', 'WEIGHTS_0', 'TEXCOORD_0')
    attrs, tris, part, base, extra = {k: [] for k in names}, [], [], 0, []
    skinned_mesh.baked = False
    painted = any('COLOR_0' in pr['attributes'] for pr in mesh['primitives'])
    for pr in mesh['primitives']:
        a = pr['attributes']
        if 'POSITION' not in a or (painted and 'COLOR_0' not in a):
            extra.append(pr)            # a piece with its own material (the inside of the mouth): kept with the body
            continue
        pos = acc_read(doc, binc, a['POSITION'])
        n = len(pos)
        for k in names:
            if k in a:
                x = acc_read(doc, binc, a[k], as_float=(k != 'JOINTS_0'))
                if k == 'COLOR_0' and x.shape[1] == 3:
                    x = np.hstack([x, np.ones((n, 1), np.float32)])
                attrs[k].append(x)
            else:
                attrs[k].append(None)
        if bake:
            tc = texture_colours(doc, binc, pr, attrs['TEXCOORD_0'][-1])
            if tc is not None:
                attrs['COLOR_0'][-1] = tc if attrs['COLOR_0'][-1] is None else (attrs['COLOR_0'][-1] * tc).astype(np.float32)
                skinned_mesh.baked = True
        idx = acc_read(doc, binc, pr['indices'], as_float=False).reshape(-1, 3).astype(np.int64) if 'indices' in pr \
            else np.arange(n).reshape(-1, 3)
        tris.append(idx + base)
        mat = doc.get('materials', [])[pr['material']].get('name', f'part_{pr["material"]}') if 'material' in pr else 'part'
        part += [mat] * len(idx)
        base += n
    out = {}
    for k, xs in attrs.items():
        if all(x is not None for x in xs):
            out[k] = np.concatenate(xs)
    for k in ('POSITION', 'JOINTS_0', 'WEIGHTS_0'):
        if k not in out:
            raise SystemExit(f'the skinned mesh has no {k}')
    if 'COLOR_0' not in out:
        out['COLOR_0'] = np.full((len(out['POSITION']), 4), 0.7, np.float32)
    if 'NORMAL' not in out:
        out['NORMAL'] = normals(out['POSITION'], np.concatenate(tris))
    skinned_mesh.extra = extra
    return ni, out, np.concatenate(tris), np.array(part)


def normals(pos, tris):
    fn = np.cross(pos[tris[:, 1]] - pos[tris[:, 0]], pos[tris[:, 2]] - pos[tris[:, 0]])
    vn = np.zeros_like(pos)
    for k in range(3):
        np.add.at(vn, tris[:, k], fn)
    return (vn / np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)).astype(np.float32)


def joint_points(doc, binc):
    """{joint name: bind-pose position}, from the skin's inverse bind matrices"""
    sk = doc['skins'][0]
    ibm = acc_read(doc, binc, sk['inverseBindMatrices']).reshape(-1, 4, 4)
    out = {}
    for j, m in zip(sk['joints'], ibm):
        w = np.linalg.inv(m.T)              # glTF matrices are column-major
        out[doc['nodes'][j].get('name', f'j{j}')] = w[:3, 3]
    return out


def lab(rgb):
    """linear RGB 0..1 (n,3), as glTF vertex colours are, -> CIE Lab"""
    c = np.clip(rgb, 0, 1)
    xyz = c @ np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]).T
    xyz /= np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2])], 1)


def welded(pos, tris):
    """the triangles with every place numbered once. A textured model has its points twice along the seams of the texture,
    and by the point numbers it falls into hundreds of patches that seem to have nothing to do with each other"""
    _, inv = np.unique(np.round(pos, 6), axis=0, return_inverse=True)
    return inv.reshape(-1)[tris]


def smooth_labels(tris, on, nverts, rounds=2):
    """a triangle follows most of its corners, a corner follows most of its triangles: removes speckle"""
    for _ in range(rounds):
        cnt = np.zeros(nverts); hit = np.zeros(nverts)
        for k in range(3):
            np.add.at(cnt, tris[:, k], 1); np.add.at(hit, tris[:, k], on.astype(float))
        vote = hit / np.maximum(cnt, 1) > 0.5
        on = vote[tris].sum(1) >= 2
    return on


def drop_small(tris, on, nverts, share=0.002):
    """layer pieces smaller than share of the layer triangles join the body (stray specks)"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    sel = np.flatnonzero(on)
    if not len(sel):
        return on
    t = tris[sel]
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    g = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nverts, nverts))
    _, lab_ = connected_components(g, directed=False)
    comp = lab_[t[:, 0]]
    sizes = np.bincount(comp)
    keep = sizes[comp] >= max(30, share * len(sel))
    on = on.copy()
    on[sel[~keep]] = False
    return on


def submesh(attrs, tris, sel):
    """the attributes and re-numbered triangles of the selected triangles"""
    t = tris[sel]
    used, inv = np.unique(t.ravel(), return_inverse=True)
    return {k: v[used] for k, v in attrs.items()}, inv.reshape(-1, 3), used


def lift(attrs, by):
    """move vertices out along their normals by `by` (a scalar or one per vertex)"""
    a = dict(attrs)
    a['POSITION'] = (a['POSITION'] + a['NORMAL'] * np.asarray(by, np.float32).reshape(-1, 1)).astype(np.float32)
    return a


def colour_diff(a, b):
    """how different two sets of linear colours are, mostly in hue and strength (Lab a, b): the light on the
    pictures differs between the two sets, the hue of a cloth over a grey suit does not"""
    la, lb = lab(a[:, :3]), lab(b[:, :3])
    return np.sqrt((0.35 * (la[:, 0] - lb[:, 0])) ** 2 + (la[:, 1] - lb[:, 1]) ** 2 + (la[:, 2] - lb[:, 2]) ** 2)


def classify_base(cl, tris, base_pos, base_col, height, stand_off, colour_de, joints):
    """per triangle of the normal model: 0 body, 1 clothes, 2 hair; and each vertex's distance to the base body.
    Clothes: a colour unlike the base body's grey suit, or standing off it. Hair (and hats): standing off the bald head."""
    from scipy.spatial import cKDTree
    d, nn = cKDTree(base_pos).query(cl['POSITION'], workers=-1)
    de = colour_diff(cl['COLOR_0'], base_col[nn])
    head_zone = np.zeros(len(d), bool)
    neck, head = joints.get('neck'), joints.get('head')
    if neck is not None and head is not None:
        p = cl['POSITION']
        head_zone = (p[:, 1] > neck[1] + 0.5 * (head[1] - neck[1])) & (np.linalg.norm((p - head)[:, [0, 2]], axis=1) < 0.11 * height)
    off = d > stand_off * height
    v_on = np.where(head_zone, off, off | (de > colour_de))
    on = v_on[tris].sum(1) >= 2
    joined = welded(cl['POSITION'], tris)
    on = smooth_labels(joined, on, len(d))
    on = drop_small(joined, on, len(d))
    on = ~drop_small(joined, ~on, len(d))                  # and small holes in a garment are not skin
    lab_t = on.astype(np.int8)
    lab_t[on & head_zone[tris].all(1)] = 2
    return lab_t, d


def fit_body(body_pos, body_col, cl, tris, lab_t, gap):
    """the base body under the clothes: where it would show through a garment it is pulled in to `gap` under it, it
    never stands out past the normal model's surface, and where the normal model shows bare skin it takes that skin's
    colour (the base set wears a grey suit)"""
    from scipy.spatial import cKDTree
    nv = len(cl['POSITION'])
    v_lab = np.zeros(nv, np.int8)
    for k in range(3):
        np.maximum.at(v_lab, tris[:, k], lab_t)
    _, nn = cKDTree(cl['POSITION']).query(body_pos, workers=-1)
    pos, col = body_pos.copy(), body_col.copy()
    n = cl['NORMAL'][nn]
    s = np.einsum('ij,ij->i', body_pos - cl['POSITION'][nn], n)
    covered = v_lab[nn] > 0
    # under a garment the body keeps a gap below it; anywhere else it never stands out past the normal model's surface
    push = (covered & (s > -gap)) | (~covered & (s > 0))
    pos[push] -= n[push] * (s[push] + gap)[:, None]
    bare = ~covered
    col[bare] = cl['COLOR_0'][nn[bare]]
    return pos.astype(np.float32), col, int(push.sum()), nn


def own_hair(doc, ni):
    """the node of the hair, when the model was built with it as a piece of its own; None otherwise"""
    return next((i for i, n in enumerate(doc['nodes']) if i != ni and n.get('name') == 'hair' and 'mesh' in n), None)


def primitive(doc, binc, a, t):
    """a piece's points and triangles written to the model, with the material added last"""
    return {'attributes': {
        'POSITION': acc_add(doc, binc, a['POSITION'].astype(np.float32), 'VEC3', target=34962),
        'NORMAL': acc_add(doc, binc, a['NORMAL'].astype(np.float32), 'VEC3', target=34962),
        'COLOR_0': acc_add(doc, binc, a['COLOR_0'].astype(np.float32), 'VEC4', 5121, normalized=True, target=34962),
        'JOINTS_0': acc_add(doc, binc, a['JOINTS_0'], 'VEC4', 5123 if a['JOINTS_0'].max() > 255 else 5121, target=34962),
        'WEIGHTS_0': acc_add(doc, binc, a['WEIGHTS_0'].astype(np.float32), 'VEC4', target=34962),
        **({'TEXCOORD_0': acc_add(doc, binc, a['TEXCOORD_0'].astype(np.float32), 'VEC2', target=34962)}
           if 'TEXCOORD_0' in a else {})},
        'indices': acc_add(doc, binc, t.reshape(-1, 1), 'SCALAR', 5125, target=34963), 'material': len(doc['materials']) - 1}


def build(doc, binc, ni, pieces, mode, report, extra=()):
    """replace the skinned mesh by one mesh per piece (body, clothes, hair) on the same skin"""
    node = doc['nodes'][ni]
    skin = node['skin']
    base_mat = doc['materials'][doc['meshes'][node['mesh']]['primitives'][0].get('material', 0)] \
        if doc.get('materials') else {'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0, 'roughnessFactor': 0.9}}
    doc['materials'] = doc.get('materials', [])
    scene = doc['scenes'][doc.get('scene', 0)]
    out_pieces = []
    for name, (a, t) in pieces.items():
        if not len(t):
            continue
        mat = json.loads(json.dumps(base_mat)); mat['name'] = name
        if 'TEXCOORD_0' not in a:
            mat.get('pbrMetallicRoughness', {}).pop('baseColorTexture', None)
        doc['materials'].append(mat)
        prim = primitive(doc, binc, a, t)
        doc['meshes'].append({'name': name, 'primitives': [prim] + (list(extra) if name == 'body' else [])})
        if name == 'body':
            node['mesh'] = len(doc['meshes']) - 1
            node['name'] = 'body'
        else:
            doc['nodes'].append({'name': name, 'mesh': len(doc['meshes']) - 1, 'skin': skin})
            scene['nodes'].append(len(doc['nodes']) - 1)
        out_pieces.append({'name': name, 'triangles': int(len(t)), 'vertices': int(len(a['POSITION']))})
    hi = own_hair(doc, ni) if 'hair' not in pieces else None
    if hi is not None:
        a = doc['meshes'][doc['nodes'][hi]['mesh']]['primitives']
        out_pieces.append({'name': 'hair', 'triangles': sum(doc['accessors'][p['indices']]['count'] // 3 for p in a),
                           'vertices': sum(doc['accessors'][p['attributes']['POSITION']]['count'] for p in a)})
    # drop the old mesh (no node uses it now), then the bytes nothing refers to
    used = {n['mesh'] for n in doc['nodes'] if 'mesh' in n}
    keep = [i for i in range(len(doc['meshes'])) if i in used]
    mmap = {o: n for n, o in enumerate(keep)}
    doc['meshes'] = [doc['meshes'][i] for i in keep]
    for n in doc['nodes']:
        if 'mesh' in n:
            n['mesh'] = mmap[n['mesh']]
    used_m = {p.get('material') for m in doc['meshes'] for p in m['primitives'] if 'material' in p}
    mk = [i for i in range(len(doc['materials'])) if i in used_m]
    matmap = {o: n for n, o in enumerate(mk)}
    doc['materials'] = [doc['materials'][i] for i in mk]
    for m in doc['meshes']:
        for p in m['primitives']:
            if 'material' in p:
                p['material'] = matmap[p['material']]
    report['pieces'] = out_pieces
    report['mode'] = mode
    doc.setdefault('extras', {})['layers'] = {'mode': mode, 'pieces': [p['name'] for p in out_pieces]}
    return compact(doc, binc)


def split(clothed, out, base=None, regions=None, clothes=(), hair=(), stand_off=0.012, colour_de=10.0, lift_m=None):
    doc, binc = read_glb(clothed)
    ni, cl, tris, _ = skinned_mesh(doc, binc, bake=bool(base))
    extra = skinned_mesh.extra
    baked = skinned_mesh.baked
    height = float(np.ptp(cl['POSITION'][:, 1])) or 1.0
    lift_m = 0.004 * height if lift_m is None else lift_m
    joints = joint_points(doc, binc)
    rep = {'model': str(clothed), 'height_m': round(height, 3)}
    own = own_hair(doc, ni) is not None
    if own:
        rep['hair'] = 'the piece the model came with'
    if base:
        bdoc, bbin = read_glb(base)
        _, ba, btri, _ = skinned_mesh(bdoc, bbin, bake=True)
        baked = baked or skinned_mesh.baked
        # line the base body up with the normal model: same feet, same middle (the pictures share a camera)
        shift = np.array([np.median(cl['POSITION'][:, 0]) - np.median(ba['POSITION'][:, 0]),
                          cl['POSITION'][:, 1].min() - ba['POSITION'][:, 1].min(),
                          np.median(cl['POSITION'][:, 2]) - np.median(ba['POSITION'][:, 2])], np.float32)
        ba['POSITION'] = ba['POSITION'] + shift
        lab_t, dist = classify_base(cl, tris, ba['POSITION'], ba['COLOR_0'], height, stand_off, colour_de, joints)
        if own:                     # under it is a skull, which is body
            lab_t[lab_t == 2] = 0
        bpos, bcol, pushed, nn = fit_body(ba['POSITION'], ba['COLOR_0'], cl, tris, lab_t, lift_m)
        body = {'POSITION': bpos, 'NORMAL': normals(bpos, btri), 'COLOR_0': bcol,
                'JOINTS_0': cl['JOINTS_0'][nn], 'WEIGHTS_0': cl['WEIGHTS_0'][nn]}
        rep['body_points_pulled_in'] = pushed
        pieces = {'body': (body, btri)}
        for code, name in ((1, 'clothes'), (2, 'hair'))[:1 if own else 2]:
            a, t, used = submesh(cl, tris, lab_t == code)
            if len(t):
                a = lift(a, np.maximum(0.0, lift_m - dist[used]))
            pieces[name] = (a, t)
        rep['base'] = str(base)
        rep['base_shift_m'] = [round(float(x), 4) for x in shift]
        mode = 'base'
    else:
        rdoc, rbin = read_glb(regions)
        _, ra, rtri, part = skinned_mesh(rdoc, rbin)
        names = sorted(set(part.tolist()))
        bad = [x for x in list(clothes) + list(hair) if x not in names]
        if bad:
            raise SystemExit(f'no part named {", ".join(bad)}; the parts are {", ".join(names)}')
        if not clothes and not hair:
            raise SystemExit(f'name the parts that are clothes (--clothes) and hair (--hair): {", ".join(names)}')
        from scipy.spatial import cKDTree
        _, nn = cKDTree(cl['POSITION']).query(ra['POSITION'], workers=-1)
        ra = dict(ra, JOINTS_0=cl['JOINTS_0'][nn], WEIGHTS_0=cl['WEIGHTS_0'][nn])     # the bones as in the finished model
        pieces = {'body': (cl, tris)}
        # Clothes don't sit on the head: hair or a shadow under the nose as dark as a shirt falls in its colour part,
        # and would float off the face as strips. Above the head bone's start (the chin) only headwear stays clothes.
        head = joints.get('head')
        above = np.zeros(len(rtri), bool)
        if head is not None:
            above = ra['POSITION'][rtri].mean(1)[:, 1] > head[1]
        headwear = re.compile(r'hat|cap|helmet|hood|crown|turban|band|scarf|veil|mask|glass', re.I)
        for name, want in (('clothes', clothes), ('hair', hair))[:1 if own else 2]:
            sel = np.isin(part, list(want))
            if name == 'clothes':
                keep = np.isin(part, [x for x in set(part.tolist()) if headwear.search(str(x))])
                off = sel & above & ~keep
                if off.any():
                    rep['clothes_triangles_on_the_head_left_out'] = int(off.sum())
                sel = sel & ~off
            a, t, _ = submesh(ra, rtri, sel)
            if len(t):
                a = lift(a, lift_m)
            pieces[name] = (a, t)
        rep['regions'] = str(regions)
        rep['parts'] = {'clothes': list(clothes), 'hair': list(hair), 'all': names}
        mode = 'regions'
    if baked:                       # the colours are in the vertices now: the pieces carry no texture
        pieces = {k: ({n: v for n, v in a.items() if n != 'TEXCOORD_0'}, t) for k, (a, t) in pieces.items()}
        rep['texture_baked'] = True
    binc = build(doc, binc, ni, pieces, mode, rep, extra)
    write_glb(out, doc, binc)
    return rep


def scalp(model, out):
    """Adds the node "scalp" to a model that came with its hair: a copy of the skull under the hair, with the body's bone
    weights and colours, for strands to grow on. It lies exactly on the body, so whoever draws the model hides it.
    Hair also touches the cheeks and the back, where none grows: the scalp is what the hair covers above the eyes, and
    behind the ears down to the nape. The eyes and the nape follow from the skull's breadth, as in sheet3d/src/skull.rs."""
    from scipy.spatial import cKDTree
    doc, binc = read_glb(model)
    skull = next((i for i, n in enumerate(doc['nodes']) if n.get('name') == 'head' and 'mesh' in n and 'skin' in n), None)      # a head of its own (gnm_head.py)
    ni, a, tris, _ = skinned_mesh(doc, binc, node=skull)
    hi = own_hair(doc, ni)
    if hi is None:
        raise SystemExit('no node "hair": the scalp is made for a model that came with its hair as a piece of its own')
    if any(n.get('name') == 'scalp' for n in doc['nodes']):
        raise SystemExit('the model has a node "scalp" already')
    prims = [p['attributes'] for p in doc['meshes'][doc['nodes'][hi]['mesh']]['primitives']]
    hp, hn = (np.concatenate([acc_read(doc, binc, p[k]) for p in prims]) for k in ('POSITION', 'NORMAL'))
    p = a['POSITION']
    height = float(p[:, 1].max() - (p if skull is None else skinned_mesh(doc, binc)[1]['POSITION'])[:, 1].min())
    top = float(p[:, 1].max())

    def row(y):
        return p[abs(p[:, 1] - y) < 0.004 * height]
    breadth = 0.08 * height
    for _ in range(12):             # the skull is widest 0.61 of its breadth below the crown
        breadth = 0.5 * (breadth + float(np.ptp(row(top - 0.61 * breadth)[:, 2])))
    eyes, brow = top - 0.71 * breadth, row(top - 0.61 * breadth)
    ears = 0.5 * float(brow[:, 0].min() + brow[:, 0].max())
    d, nn = cKDTree(hp).query(p, workers=-1)
    under = (d < 0.006 * height) & (np.einsum('ij,ij->i', a['NORMAL'], hn[nn]) < 0)     # the hair's inside faces the skull
    grows = (p[:, 1] > eyes) | ((p[:, 0] < ears) & (p[:, 1] > eyes - 0.42 * breadth))
    joined = welded(p, tris)
    on = drop_small(joined, smooth_labels(joined, (under & grows)[tris].sum(1) >= 2, len(p)), len(p))
    if not on.any():
        raise SystemExit('the hair covers no part of the head')
    on = ~drop_small(joined, ~on, len(p))                    # small holes in it
    s, t, _ = submesh(a, tris, on)
    old = doc['meshes'][doc['nodes'][ni]['mesh']]['primitives'][0].get('material')
    mat = json.loads(json.dumps(doc['materials'][old])) if old is not None else {}
    doc.setdefault('materials', []).append(dict(mat, name='scalp'))
    doc['meshes'].append({'name': 'scalp', 'primitives': [primitive(doc, binc, s, t)]})
    doc['nodes'].append({'name': 'scalp', 'mesh': len(doc['meshes']) - 1, 'skin': doc['nodes'][ni]['skin']})
    doc['scenes'][doc.get('scene', 0)]['nodes'].append(len(doc['nodes']) - 1)
    write_glb(out, doc, binc)
    return {'triangles': int(len(t)), 'vertices': int(len(s['POSITION'])), 'breadth_m': round(breadth, 4), 'eyes_y': round(eyes, 4)}


def parts(regions):
    """the colour parts of a sheet3d regions model: [{name, colour '#rrggbb' (sRGB), share of the surface}]"""
    doc, binc = read_glb(regions)
    _, a, t, part = skinned_mesh(doc, binc)
    out = []
    for n in sorted(set(part.tolist())):
        sel = t[part == n].ravel()
        lin = np.clip(a['COLOR_0'][sel, :3].mean(0), 0, 1)
        srgb = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)
        out.append({'name': n, 'colour': '#' + ''.join(f'{int(round(x * 255)):02x}' for x in srgb),
                    'share': round(float((part == n).mean()), 3)})
    return out


def show(path):
    doc, _ = read_glb(path)
    lay = (doc.get('extras') or {}).get('layers')
    meshes = [(n.get('name'), doc['meshes'][n['mesh']].get('name')) for n in doc['nodes'] if 'mesh' in n]
    return {'layers': lay, 'meshes': meshes}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('split')
    s.add_argument('model'); s.add_argument('--out', required=True)
    g = s.add_mutually_exclusive_group(required=True)
    g.add_argument('--base', help='the base body model (a sheet3d build of the base_* pictures)')
    g.add_argument('--regions', help="the model's colour parts (sheet3d regions writes <model>_regions.glb)")
    s.add_argument('--clothes', default='', help='with --regions: the parts that are clothes, comma separated')
    s.add_argument('--hair', default='', help='with --regions: the parts that are hair')
    s.add_argument('--stand-off', type=float, default=0.012, help='with --base: how far off the body (share of the height) counts as clothes')
    s.add_argument('--colour-diff', type=float, default=10.0, help='with --base: a colour this different from the base body is clothes')
    s.add_argument('--report')
    sh = sub.add_parser('show'); sh.add_argument('model')
    sc = sub.add_parser('scalp', help='add the node "scalp" under the hair a model came with'); sc.add_argument('model'); sc.add_argument('--out', required=True)
    pp = sub.add_parser('parts'); pp.add_argument('regions')
    a = ap.parse_args(argv)
    if a.cmd in ('show', 'parts'):
        print(json.dumps(show(a.model) if a.cmd == 'show' else parts(a.regions), indent=1))
        return 0
    if a.cmd == 'scalp':
        rep = scalp(a.model, a.out)
        print(f'SCALP {rep["triangles"]:,} triangles under the hair, not to be drawn with the body -> {a.out}')
        return 0
    rep = split(a.model, a.out, base=a.base, regions=a.regions,
                clothes=[x for x in a.clothes.split(',') if x], hair=[x for x in a.hair.split(',') if x],
                stand_off=a.stand_off, colour_de=a.colour_diff)
    if a.report:
        Path(a.report).write_text(json.dumps(rep, indent=1), encoding='utf-8')
    print('LAYERS ' + ', '.join(f'{p["name"]} {p["triangles"]:,} triangles' for p in rep['pieces']) + f' ({rep["mode"]}) -> {a.out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
