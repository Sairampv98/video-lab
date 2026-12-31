"""material3d, step 1 (batch 64): a texture layout for every part of a GLB, its painted colours in a picture, and a flat
swatch laid on a named part at a size in centimetres.

    python -I tools/material3d.py layout MODEL.glb --out OUT.glb [--density 1024] [--report REPORT.json] [--pictures DIR]
    python -I tools/material3d.py swatch OUT.glb --part clothes --maps DIR --size-cm 10 --out OUT2.glb [--keep-colour]
    python -I tools/material3d.py checker --out DIR [--squares 2]      a checker swatch (two squares a side) to test with
    python -I tools/material3d.py measure OUT.glb                       stretch and overlap of every part's layout

layout: every primitive (the body, the clothes, the hair, the built hands, the inside of the mouth) that has no texture
layout of its own, or only a projection of the pictures (sheet3d's TEXCOORD_0 lays each triangle on the picture it was
coloured from, so front and back share texels), gets a real one: the part is cut into charts whose triangles face
nearly the same way, each chart is laid flat on its own plane with up in the world up in the picture, and the charts are
packed into one square picture per part at the same number of pixels per metre. The colour the part shows now (vertex
colours times the old picture times the material's colour) is drawn into that picture, so the part looks the same with
plain white vertex colours. The painted vertex colours are kept as the attribute _PAINTED_COLOR.
Bones, weights, clips, face shapes, names and scale stay: points are only doubled along the cuts, with all their data.

swatch: the maps of a flat material (basecolor, normal, roughness, metallic, ao, as materials.py finds them; ambientCG
names work) are laid on one part so that one picture of the swatch covers SIZE cm of the surface. Each chart takes the
swatch in its own flat directions, with the swatch's top towards the world up, so a weave runs the same way on the
chest and the back. Normal maps are taken as OpenGL normals (green up), the convention glTF uses.

The layout of each part is kept in the mesh's extras (material3d_layout): picture size, pixels per metre and, for each
chart, its rectangle in the picture and where that rectangle starts on the chart's plane, so swatch needs no other file.
"""
import argparse, io, json, math, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from layers import acc_read, acc_add, read_glb, write_glb, compact  # noqa: E402
from materials import find_maps  # noqa: E402

UP = np.array([0.0, 1.0, 0.0])
FRONT = np.array([1.0, 0.0, 0.0])        # sheet3d builds face +X
CONE = math.cos(math.radians(50))        # a triangle may lean this far from its chart's direction
PAD = 3                                  # pixels round each chart


# ---------------------------------------------------------------- reading and writing pictures

def _image_bytes(doc, binc, tex_index):
    im = doc['images'][doc['textures'][tex_index]['source']]
    if 'bufferView' not in im:
        return None
    bv = doc['bufferViews'][im['bufferView']]
    o = bv.get('byteOffset', 0)
    return bytes(binc[o:o + bv['byteLength']])


def _add_image(doc, binc, img, name):
    from PIL import Image
    b = io.BytesIO()
    Image.fromarray(img).save(b, 'PNG', optimize=False, compress_level=6)
    data = b.getvalue()
    while len(binc) % 4:
        binc.append(0)
    doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(binc), 'byteLength': len(data)})
    binc.extend(data)
    doc.setdefault('images', []).append({'bufferView': len(doc['bufferViews']) - 1, 'mimeType': 'image/png', 'name': name})
    doc.setdefault('samplers', []).append({'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33071})
    doc.setdefault('textures', []).append({'source': len(doc['images']) - 1, 'sampler': len(doc['samplers']) - 1})
    return len(doc['textures']) - 1


def to_lin(c):
    c = np.asarray(c, np.float32)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(c):
    c = np.clip(np.asarray(c, np.float32), 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def bilinear(img, uv):
    """img (H, W, C) float, uv (N, 2) in 0..1 with v down (glTF), repeating; (N, C)"""
    h, w = img.shape[:2]
    x = (uv[:, 0] % 1.0) * w - 0.5
    y = (uv[:, 1] % 1.0) * h - 0.5
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x - x0)[:, None], (y - y0)[:, None]
    x0, x1, y0, y1 = x0 % w, (x0 + 1) % w, y0 % h, (y0 + 1) % h
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x1] * fx * (1 - fy) + img[y1, x0] * (1 - fx) * fy + img[y1, x1] * fx * fy)


# ---------------------------------------------------------------- charts

def tri_normals(pos, tris):
    c = np.cross(pos[tris[:, 1]] - pos[tris[:, 0]], pos[tris[:, 2]] - pos[tris[:, 0]])
    a = np.linalg.norm(c, axis=1)
    return c / np.maximum(a, 1e-20)[:, None], 0.5 * a


def neighbours(wt):
    """for each triangle the triangles across its three edges (-1: none), on welded point numbers"""
    t = len(wt)
    e = np.stack([wt[:, [0, 1]], wt[:, [1, 2]], wt[:, [2, 0]]], 1).reshape(-1, 2)
    e.sort(1)
    key = e[:, 0].astype(np.int64) * (int(wt.max()) + 1) + e[:, 1]
    order = np.argsort(key, kind='stable')
    k = key[order]
    same = np.nonzero(k[1:] == k[:-1])[0]          # pairs of neighbouring entries with the same edge
    a, b = order[same], order[same + 1]
    nb = -np.ones(t * 3, np.int64)
    nb[a] = b // 3
    nb[b] = a // 3
    return nb.reshape(t, 3)


def directions():
    d = np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0)], float)
    return d / np.linalg.norm(d, axis=1)[:, None]


def components(n, nb, label):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    i = np.repeat(np.arange(n), 3)
    j = nb.reshape(-1)
    ok = (j >= 0)
    ok[ok] &= label[i[ok]] == label[j[ok]]
    g = coo_matrix((np.ones(ok.sum()), (i[ok], j[ok])), shape=(n, n))
    return connected_components(g, directed=False)[1]


def charts(pos, tris, wt=None):
    """a chart number for each triangle: connected triangles that face within 50 degrees of one direction"""
    if wt is None:
        _, inv = np.unique(np.round(pos, 6), axis=0, return_inverse=True)
        wt = inv.reshape(-1)[tris]
    n, area = tri_normals(pos, tris)
    nb = neighbours(wt)
    D = directions()
    dots = n @ D.T
    lab = dots.argmax(1)
    for _ in range(4):                              # a triangle follows two neighbours that agree, if it faces their way
        nl = np.where(nb >= 0, lab[np.maximum(nb, 0)], -1)
        two = np.where((nl[:, 0] == nl[:, 1]) & (nl[:, 0] >= 0), nl[:, 0],
                       np.where((nl[:, 1] == nl[:, 2]) & (nl[:, 1] >= 0), nl[:, 1],
                                np.where((nl[:, 0] == nl[:, 2]) & (nl[:, 0] >= 0), nl[:, 0], -1)))
        ch = (two >= 0) & (two != lab)
        ch[ch] &= dots[np.nonzero(ch)[0], two[ch]] > CONE
        if not ch.any():
            break
        lab[ch] = two[ch]
    comp = components(len(tris), nb, lab)
    for _ in range(3):                              # small charts join the neighbour whose direction suits them best
        cnt = np.bincount(comp)
        mean = np.zeros((cnt.size, 3))
        np.add.at(mean, comp, n * area[:, None])
        mean /= np.maximum(np.linalg.norm(mean, axis=1), 1e-20)[:, None]
        small = cnt[comp] < 24
        if not small.any():
            break
        moved = False
        for t in np.nonzero(small)[0]:
            best, bd = -1, CONE
            for o in nb[t]:
                if o >= 0 and comp[o] != comp[t] and cnt[comp[o]] >= 24:
                    d = float(n[t] @ mean[comp[o]])
                    if d > bd:
                        best, bd = comp[o], d
            if best >= 0:
                comp[t] = best
                moved = True
        if not moved:
            break
        lab2 = comp
        comp = components(len(tris), nb, lab2)
    # a triangle that leans too far from its chart's mean direction (it would fold over) starts a chart of its own
    for _ in range(4):
        mean = np.zeros((comp.max() + 1, 3))
        np.add.at(mean, comp, n * area[:, None])
        mean /= np.maximum(np.linalg.norm(mean, axis=1), 1e-20)[:, None]
        bad = (np.einsum('ij,ij->i', n, mean[comp]) < 0.2) & (area > 1e-14)
        if not bad.any():
            break
        lab = comp.copy()
        lab[bad] = comp.max() + 1 + dots[bad].argmax(1)
        comp = components(len(tris), nb, lab)
    return np.unique(comp, return_inverse=True)[1]


def chart_axes(normal):
    """u (to the right seen from outside), v (world up laid on the chart), both unit, for a chart's normal"""
    ref = UP if abs(normal @ UP) < 0.9 else (FRONT if normal @ UP > 0 else -FRONT)
    v = ref - (ref @ normal) * normal
    v /= np.linalg.norm(v)
    u = np.cross(v, normal)
    return u, v


# ---------------------------------------------------------------- packing

def shelf_pack(sizes, side):
    """sizes (K, 2) in pixels with padding; the lower-left corners on shelves in a square of `side`, or None"""
    order = np.argsort(-sizes[:, 1], kind='stable')
    pos = np.zeros((len(sizes), 2))
    x = y = shelf_h = 0.0
    for k in order:
        w, h = sizes[k]
        if w > side:
            return None
        if x + w > side:
            x, y, shelf_h = 0.0, y + shelf_h, 0.0
        if y + h > side:
            return None
        pos[k] = (x, y)
        x += w
        shelf_h = max(shelf_h, h)
    return pos


def pack(ext_m, density, max_side=4096, min_side=256):
    """ext_m (K, 2) chart sizes in metres; (side in pixels, pixels per metre, corners in pixels). The picture is the
    smallest power of two that holds the charts at `density`, else max_side at fewer pixels per metre"""
    need = float(((ext_m[:, 0] * density + 2 * PAD) * (ext_m[:, 1] * density + 2 * PAD)).sum())
    side = min_side
    while side < max_side and side * side * 0.72 < need:
        side *= 2
    lo, hi = 0.0, float(density)
    best = None
    for _ in range(18):
        s = hi if best is None and lo == 0 else 0.5 * (lo + hi)
        pos = shelf_pack(np.ceil(ext_m * s) + 2 * PAD + 1, side)
        if pos is not None:
            best, lo = (s, pos), s
            if s == density:
                break
        else:
            hi = s
    if best is None:             # the margins of many tiny charts alone are too much for this size
        if side >= 4 * max_side:
            raise SystemExit(f'{len(ext_m)} charts do not fit in a picture of {side} pixels')
        return pack(ext_m, density, max(max_side, side * 2), side * 2)
    s, pos = best
    return side, s, pos


# ---------------------------------------------------------------- rasterising in picture space

def raster(uvpx, tris, side, chunk=40000):
    """every texel centre covered by a triangle: (texel index y*side+x, triangle, barycentric weights (N, 3)).
    uvpx in pixels. A texel under two triangles appears twice (that is overlap)."""
    outs = []
    for s in range(0, len(tris), chunk):
        t = tris[s:s + chunk]
        p = uvpx[t]                                         # (T, 3, 2)
        lo = np.floor(p.min(1) - 0.5).astype(np.int64) + 1  # first texel centre >= min
        hi = np.floor(p.max(1) - 0.5).astype(np.int64)
        lo = np.clip(lo, 0, side - 1)
        hi = np.clip(hi, -1, side - 1)
        w = np.maximum(hi[:, 0] - lo[:, 0] + 1, 0)
        h = np.maximum(hi[:, 1] - lo[:, 1] + 1, 0)
        cnt = w * h
        if cnt.sum() == 0:
            continue
        ti = np.repeat(np.arange(len(t)), cnt)
        start = np.cumsum(cnt) - cnt
        k = np.arange(cnt.sum()) - np.repeat(start, cnt)
        x = lo[ti, 0] + k % np.maximum(w[ti], 1)
        y = lo[ti, 1] + k // np.maximum(w[ti], 1)
        cx, cy = x + 0.5, y + 0.5
        a, b, c = p[ti, 0], p[ti, 1], p[ti, 2]
        d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
        ok = np.abs(d) > 1e-12
        d = np.where(ok, d, 1.0)
        l0 = ((b[:, 1] - c[:, 1]) * (cx - c[:, 0]) + (c[:, 0] - b[:, 0]) * (cy - c[:, 1])) / d
        l1 = ((c[:, 1] - a[:, 1]) * (cx - c[:, 0]) + (a[:, 0] - c[:, 0]) * (cy - c[:, 1])) / d
        l2 = 1 - l0 - l1
        inside = ok & (l0 >= 0) & (l1 >= 0) & (l2 >= 0)
        outs.append((y[inside] * side + x[inside], s + ti[inside], np.stack([l0, l1, l2], 1)[inside]))
    if not outs:
        return np.zeros(0, np.int64), np.zeros(0, np.int64), np.zeros((0, 3))
    return tuple(np.concatenate(z) for z in zip(*outs))


def fill_gaps(img, covered):
    """every texel no triangle covers takes the colour of the nearest covered one, so mipmaps and filtering at the
    chart edges do not pull in black"""
    from scipy.ndimage import distance_transform_edt
    if covered.all() or not covered.any():
        return img
    idx = distance_transform_edt(~covered, return_distances=False, return_indices=True)
    return img[idx[0], idx[1]]


# ---------------------------------------------------------------- one primitive

def flatten(pos, tris, chart):
    """per corner coordinates in metres on each chart's plane (x right, y down), and each chart's axes"""
    n, area = tri_normals(pos, tris)
    k = chart.max() + 1
    mean = np.zeros((k, 3))
    np.add.at(mean, chart, n * area[:, None])
    nn = np.linalg.norm(mean, axis=1)
    mean = np.where(nn[:, None] > 1e-20, mean / np.maximum(nn, 1e-20)[:, None], n[np.unique(chart, return_index=True)[1]])
    axes = np.array([chart_axes(m) for m in mean])          # (K, 2, 3): u, v
    ax = axes[chart]                                         # (T, 2, 3)
    p = pos[tris]                                            # (T, 3, 3)
    a = np.einsum('tcj,tj->tc', p, ax[:, 0])
    b = -np.einsum('tcj,tj->tc', p, ax[:, 1])                 # down in the picture is down in the world
    return np.stack([a, b], 2), axes, mean


def is_layout(doc, binc, pr, tris):
    """the primitive's TEXCOORD_0 is a real layout: under 1% of its texels covered twice, and no triangle squashed flat
    (a projection of the pictures lays the triangles that face away from the camera on a line: stretch near 100)"""
    if 'TEXCOORD_0' not in pr['attributes']:
        return False
    uv = acc_read(doc, binc, pr['attributes']['TEXCOORD_0']).astype(np.float64)
    pos = acc_read(doc, binc, pr['attributes']['POSITION']).astype(np.float64)
    m = measure_uv(pos, tris, uv, 512)
    return m['overlap'] < 0.01 and m['stretch_p95'] < 2.0 and m['scale_p5'] > 0.5


def current_colour(doc, binc, pr, idx_corner, bary_src):
    """linear RGBA the primitive shows at points given as (corner vertex numbers (N, 3), weights (N, 3))"""
    a = pr['attributes']
    mat = (doc.get('materials') or [{}])[pr['material']] if 'material' in pr else {}
    pbr = mat.get('pbrMetallicRoughness', {})
    col = np.ones((len(idx_corner), 4), np.float32) * np.asarray(pbr.get('baseColorFactor', [1, 1, 1, 1]), np.float32)
    if 'COLOR_0' in a:
        vc = acc_read(doc, binc, a['COLOR_0'])
        if vc.shape[1] == 3:
            vc = np.concatenate([vc, np.ones((len(vc), 1), vc.dtype)], 1)
        col *= np.einsum('nk,nkc->nc', bary_src, vc[idx_corner])
    t = pbr.get('baseColorTexture')
    if t and f"TEXCOORD_{t.get('texCoord', 0)}" in a:
        data = _image_bytes(doc, binc, t['index'])
        if data:
            from PIL import Image
            img = np.asarray(Image.open(io.BytesIO(data)).convert('RGBA'), np.float32) / 255.0
            img[..., :3] = to_lin(img[..., :3])
            uv = acc_read(doc, binc, a[f"TEXCOORD_{t.get('texCoord', 0)}"])
            col *= bilinear(img, np.einsum('nk,nkc->nc', bary_src, uv[idx_corner]))
    return col


def lay_out_primitive(doc, binc, pr, density, name):
    a = pr['attributes']
    pos = acc_read(doc, binc, a['POSITION']).astype(np.float64)
    tris = acc_read(doc, binc, pr['indices'], as_float=False).reshape(-1, 3).astype(np.int64) if 'indices' in pr \
        else np.arange(len(pos)).reshape(-1, 3)
    chart = charts(pos, tris)
    flat, axes, normals = flatten(pos, tris, chart)
    k = chart.max() + 1
    lo = np.full((k, 2), np.inf)
    hi = np.full((k, 2), -np.inf)
    np.minimum.at(lo, chart, flat.min(1))
    np.maximum.at(hi, chart, flat.max(1))
    side, s, corner = pack(hi - lo, density)
    # the new points: one for each old point and chart it is in
    key = tris.reshape(-1) * k + np.repeat(chart, 3)
    uniq, newc = np.unique(key, return_inverse=True)
    old = uniq // k
    newt = newc.reshape(-1, 3)
    px = (flat - lo[chart][:, None, :]) * s + (corner[chart] + PAD)[:, None, :]
    uvpx = np.zeros((len(uniq), 2))
    uvpx[newc] = px.reshape(-1, 2)
    # the colour the part shows now, drawn into the picture
    tex, ti, bc = raster(uvpx, newt, side)
    col = current_colour(doc, binc, pr, tris[ti], bc)
    img = np.zeros((side * side, 4), np.float32)
    img[tex] = col
    covered = np.zeros(side * side, bool)
    covered[tex] = True
    img = fill_gaps(img.reshape(side, side, 4), covered.reshape(side, side))
    rgba = np.concatenate([to_srgb(img[..., :3]), np.clip(img[..., 3:], 0, 1)], 2)
    rgba8 = np.round(rgba * 255).astype(np.uint8)
    opaque = (rgba8[..., 3] == 255).all()
    # the primitive with doubled points
    new = {}
    for key_, ai in a.items():
        acc = doc['accessors'][ai]
        arr = acc_read(doc, binc, ai, as_float=False)[old]
        if key_ == 'COLOR_0':
            key_ = '_PAINTED_COLOR'
        if key_ == 'TEXCOORD_0':
            continue
        new[key_] = acc_add(doc, binc, arr, acc['type'], acc['componentType'], normalized=bool(acc.get('normalized')), target=34962)
    new['TEXCOORD_0'] = acc_add(doc, binc, (uvpx / side).astype(np.float32), 'VEC2', target=34962)
    if 'targets' in pr:
        tg = []
        for t in pr['targets']:
            tg.append({kk: acc_add(doc, binc, acc_read(doc, binc, v, as_float=False)[old], doc['accessors'][v]['type'],
                                   doc['accessors'][v]['componentType'], normalized=bool(doc['accessors'][v].get('normalized')))
                       for kk, v in t.items()})
        pr['targets'] = tg
    pr['attributes'] = new
    pr['indices'] = acc_add(doc, binc, newt.astype(np.uint32).reshape(-1, 1), 'SCALAR', 5125, target=34963)
    pr.pop('mode', None)
    ti_ = _add_image(doc, binc, rgba8 if not opaque else rgba8[..., :3].copy(), f'{name}_colour')
    old_mat = (doc.get('materials') or [{}])[pr['material']] if 'material' in pr else {}
    m = json.loads(json.dumps(old_mat))
    m['name'] = old_mat.get('name', name)
    pbr = m.setdefault('pbrMetallicRoughness', {})
    pbr['baseColorFactor'] = [1, 1, 1, 1]
    pbr['baseColorTexture'] = {'index': ti_}
    pbr.setdefault('metallicFactor', 0.0)
    pbr.setdefault('roughnessFactor', 0.8)
    doc.setdefault('materials', []).append(m)
    pr['material'] = len(doc['materials']) - 1
    rects = [[float(corner[c, 0]), float(corner[c, 1]), float(corner[c, 0] + (hi[c, 0] - lo[c, 0]) * s + 2 * PAD),
              float(corner[c, 1] + (hi[c, 1] - lo[c, 1]) * s + 2 * PAD), float(lo[c, 0]), float(lo[c, 1])] for c in range(k)]
    lay = {'side': int(side), 'px_per_m': float(s), 'pad': PAD, 'axes': np.round(axes, 6).tolist(), 'rects': rects}
    return lay, img_stats(doc, binc, pr, side, s), rgba8


def img_stats(doc, binc, pr, side, s):
    a = pr['attributes']
    pos = acc_read(doc, binc, a['POSITION']).astype(np.float64)
    uv = acc_read(doc, binc, a['TEXCOORD_0']).astype(np.float64)
    tris = acc_read(doc, binc, pr['indices'], as_float=False).reshape(-1, 3).astype(np.int64)
    return measure_uv(pos, tris, uv, side, s)


def measure_uv(pos, tris, uv, side, s=None):
    """stretch and overlap of a layout. Stretch: for each triangle the two singular values of the map from the surface to
    the picture (s1 >= s2), as s1/s2 (1 = no shearing or squashing), area-weighted median and 95th percentile; and how far
    each triangle's pixels per metre are from the part's own (p5 to p95 of the ratio). Overlap: the share of covered
    texels that more than one triangle covers, at the picture's own size."""
    p = pos[tris]
    q = uv[tris] * side
    e1, e2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]
    l1 = np.linalg.norm(e1, axis=1)
    ok = l1 > 1e-12
    x = e1 / np.maximum(l1, 1e-20)[:, None]
    nrm = np.cross(e1, e2)
    area = 0.5 * np.linalg.norm(nrm, axis=1)
    ok &= area > 1e-14
    y = np.cross(nrm / np.maximum(2 * area, 1e-20)[:, None], x)
    P = np.stack([np.stack([l1, np.zeros_like(l1)], 1), np.stack([np.einsum('ij,ij->i', e2, x), np.einsum('ij,ij->i', e2, y)], 1)], 2)
    Q = np.stack([q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]], 2)
    J = Q[ok] @ np.linalg.inv(P[ok])
    sv = np.linalg.svd(J, compute_uv=False)
    w = area[ok] / area[ok].sum()
    ratio = sv[:, 0] / np.maximum(sv[:, 1], 1e-12)
    scale = np.sqrt(sv[:, 0] * sv[:, 1])
    s = s or float(np.sum(scale * w))

    def wpct(v, pc):
        o = np.argsort(v)
        c = np.cumsum(w[o])
        return float(v[o][min(np.searchsorted(c, pc / 100.0), len(v) - 1)])
    tex, _, _ = raster(uv * side, tris, side)
    cnt = np.bincount(tex, minlength=side * side)
    cov = int((cnt > 0).sum())
    return {'triangles': int(len(tris)), 'stretch_median': round(wpct(ratio, 50), 4), 'stretch_p95': round(wpct(ratio, 95), 4),
            'scale_p5': round(wpct(scale / s, 5), 4), 'scale_p95': round(wpct(scale / s, 95), 4),
            'overlap': round(float((cnt > 1).sum() / max(cov, 1)), 5), 'picture_used': round(cov / side / side, 4)}


# ---------------------------------------------------------------- whole model

def parts(doc):
    """(node name, mesh index, primitive index, primitive) for every primitive, each mesh once"""
    seen, out = set(), []
    for nd in doc['nodes']:
        if 'mesh' in nd and nd['mesh'] not in seen:
            seen.add(nd['mesh'])
            for i, pr in enumerate(doc['meshes'][nd['mesh']]['primitives']):
                out.append((nd.get('name') or doc['meshes'][nd['mesh']].get('name') or f'mesh{nd["mesh"]}', nd['mesh'], i, pr))
    return out


def part_name(doc, node, mi, i):
    pr = doc['meshes'][mi]['primitives'][i]
    if i == 0:
        return node
    m = (doc.get('materials') or [{}])[pr['material']].get('name') if 'material' in pr else None
    return m or f'{node}_{i}'


def layout(model, out, density=1024.0, pictures=None, force=False, log=print):
    doc, binc = read_glb(model)
    report = {}
    for node, mi, i, pr in parts(doc):
        name = part_name(doc, node, mi, i)
        tris = acc_read(doc, binc, pr['indices'], as_float=False).reshape(-1, 3).astype(np.int64) if 'indices' in pr else None
        if tris is None or pr.get('mode', 4) != 4:
            log(f'LAYOUT {name}: skipped, not triangles')
            continue
        had = 'TEXCOORD_0' in pr['attributes']
        if had and not force and is_layout(doc, binc, pr, tris):
            report[name] = {'kept': 'it already has a layout'}
            log(f'LAYOUT {name}: kept its own')
            continue
        lay, stats, rgba = lay_out_primitive(doc, binc, pr, density, name)
        ex = doc['meshes'][mi].setdefault('extras', {}).setdefault('material3d_layout', {})
        ex[str(i)] = lay
        stats.update(charts=len(lay['rects']), picture=lay['side'], px_per_m=round(lay['px_per_m'], 1),
                     replaced='a projection of the pictures' if had else 'none')
        report[name] = stats
        if pictures:
            from PIL import Image
            Path(pictures).mkdir(parents=True, exist_ok=True)
            Image.fromarray(rgba).save(Path(pictures) / f'{name}_colour.png')
        log(f"LAYOUT {name}: {stats['charts']} charts in {stats['picture']} px at {stats['px_per_m']:.0f} px/m; stretch median "
            f"{stats['stretch_median']}, p95 {stats['stretch_p95']}; pixels per metre p5..p95 {stats['scale_p5']}..{stats['scale_p95']}"
            f" of the part's; overlap {100 * stats['overlap']:.3f}%")
    drop_unused_images(doc)
    binc = compact(doc, binc)
    doc.setdefault('extras', {})['material3d'] = {'layout': {k: v for k, v in report.items()}, 'density_px_per_m': density}
    write_glb(out, doc, binc)
    return report


def drop_unused_images(doc):
    """pictures, textures and materials nothing uses any more (the old projected picture) go"""
    used_m = {pr['material'] for m in doc['meshes'] for pr in m['primitives'] if 'material' in pr}
    mats = doc.get('materials') or []
    keep_m = sorted(used_m)
    remap_m = {o: n for n, o in enumerate(keep_m)}
    for m in doc['meshes']:
        for pr in m['primitives']:
            if 'material' in pr:
                pr['material'] = remap_m[pr['material']]
    doc['materials'] = [mats[o] for o in keep_m]

    def walk(o, f):
        if isinstance(o, dict):
            for k, v in list(o.items()):
                if isinstance(v, dict) and 'index' in v and k.endswith('Texture'):
                    f(v)
                walk(v, f)
        elif isinstance(o, list):
            for v in o:
                walk(v, f)
    used_t = set()
    walk(doc['materials'], lambda v: used_t.add(v['index']))
    texs = doc.get('textures') or []
    keep_t = sorted(used_t)
    rt = {o: n for n, o in enumerate(keep_t)}
    walk(doc['materials'], lambda v: v.__setitem__('index', rt[v['index']]))
    texs = [texs[o] for o in keep_t]
    keep_i = sorted({t['source'] for t in texs})
    ri = {o: n for n, o in enumerate(keep_i)}
    imgs = doc.get('images') or []
    for t in texs:
        t['source'] = ri[t['source']]
    keep_s = sorted({t['sampler'] for t in texs if 'sampler' in t})
    rs = {o: n for n, o in enumerate(keep_s)}
    for t in texs:
        if 'sampler' in t:
            t['sampler'] = rs[t['sampler']]
    samplers = doc.get('samplers') or []
    doc['textures'], doc['images'], doc['samplers'] = texs, [imgs[o] for o in keep_i], [samplers[o] for o in keep_s]
    for k in ('textures', 'images', 'samplers', 'materials'):
        if not doc[k]:
            doc.pop(k)


def measure(model):
    doc, binc = read_glb(model)
    out = {}
    for node, mi, i, pr in parts(doc):
        lay = (doc['meshes'][mi].get('extras') or {}).get('material3d_layout', {}).get(str(i))
        if not lay:
            continue
        out[part_name(doc, node, mi, i)] = img_stats(doc, binc, pr, lay['side'], lay['px_per_m'])
    return out


# ---------------------------------------------------------------- swatch

def load_maps(maps):
    from PIL import Image
    out = {}
    for k, p in maps.items():
        im = Image.open(p)
        if k in ('basecolor', 'normal'):
            out[k] = np.asarray(im.convert('RGB'), np.float32) / 255.0
        else:
            out[k] = np.asarray(im.convert('L'), np.float32)[..., None] / 255.0
    return out


def chart_coords(lay, side):
    """for every texel inside a chart's rectangle: (texel index, chart, x and y in metres on that chart's plane)"""
    s, rects = lay['px_per_m'], np.asarray(lay['rects'])
    idx, ch, xm, ym = [], [], [], []
    for c, (x0, y0, x1, y1, ax, by) in enumerate(rects):
        xs = np.arange(int(math.floor(x0)), min(int(math.ceil(x1)), side))
        ys = np.arange(int(math.floor(y0)), min(int(math.ceil(y1)), side))
        if not len(xs) or not len(ys):
            continue
        X, Y = np.meshgrid(xs, ys)
        idx.append((Y * side + X).ravel())
        ch.append(np.full(X.size, c))
        xm.append(ax + (X.ravel() + 0.5 - x0 - lay['pad']) / s)
        ym.append(by + (Y.ravel() + 0.5 - y0 - lay['pad']) / s)
    return np.concatenate(idx), np.concatenate(ch), np.concatenate(xm), np.concatenate(ym)


def find_part(doc, part):
    for node, mi, i, pr in parts(doc):
        if part in (part_name(doc, node, mi, i), node if i == 0 else None, doc['meshes'][mi].get('name') if i == 0 else None):
            return node, mi, i, pr
    names = sorted(part_name(doc, n, m, i) for n, m, i, _ in parts(doc))
    raise SystemExit(f'no part {part!r} (the model has {", ".join(names)})')


def swatch(model, part, maps, size_cm, out, keep_colour=False, log=print):
    """lay a flat swatch's maps on one part, one swatch picture to size_cm of the surface"""
    from PIL import Image
    doc, binc = read_glb(model)
    node, mi, i, pr = find_part(doc, part)
    lay = (doc['meshes'][mi].get('extras') or {}).get('material3d_layout', {}).get(str(i))
    if not lay:
        raise SystemExit(f'{part} has no layout from material3d yet: run material3d.py layout first')
    side = lay['side']
    sw = load_maps({k: v for k, v in maps.items() if k in ('basecolor', 'normal', 'roughness', 'metallic', 'ao')})
    if not sw:
        raise SystemExit('the swatch has no basecolor, normal, roughness, metallic or ao map')
    idx, ch, xm, ym = chart_coords(lay, side)
    size = size_cm / 100.0
    st = np.stack([xm / size, ym / size], 1)          # one swatch picture per size: x right, y down, as in the swatch
    mat = json.loads(json.dumps(doc['materials'][pr['material']]))
    pbr = mat.setdefault('pbrMetallicRoughness', {})
    made = []

    def picture(vals, ch_n, base):
        img = np.zeros((side * side, ch_n), np.float32)
        img[:] = base
        img[idx] = vals
        return img.reshape(side, side, ch_n)
    if 'basecolor' in sw:
        c = to_lin(bilinear(sw['basecolor'], st))
        if keep_colour:          # the painted colour stays; the swatch adds its pattern around its own mean
            old = pbr.get('baseColorTexture')
            data = _image_bytes(doc, binc, old['index']) if old else None
            if data:
                base = to_lin(np.asarray(Image.open(io.BytesIO(data)).convert('RGB'), np.float32) / 255.0).reshape(-1, 3)[idx]
                c = base * c / np.maximum(to_lin(sw['basecolor']).reshape(-1, 3).mean(0), 1e-4)
        img = picture(to_srgb(c), 3, to_srgb(np.asarray(c, np.float64).mean(0)))      # not white: it showed as light lines at the borders
        pbr['baseColorTexture'] = {'index': _add_image(doc, binc, np.round(img * 255).astype(np.uint8), f'{part}_swatch_colour')}
        pbr['baseColorFactor'] = [1, 1, 1, 1]
        made.append('basecolor')
    if 'normal' in sw:
        n = bilinear(sw['normal'], st) * 2 - 1
        n /= np.maximum(np.linalg.norm(n, axis=1), 1e-6)[:, None]
        img = picture(n * 0.5 + 0.5, 3, np.array([0.5, 0.5, 1.0]))
        mat['normalTexture'] = {'index': _add_image(doc, binc, np.round(img * 255).astype(np.uint8), f'{part}_swatch_normal')}
        made.append('normal')
    if any(k in sw for k in ('roughness', 'metallic', 'ao')):
        o = bilinear(sw['ao'], st)[:, 0] if 'ao' in sw else np.ones(len(idx))
        r = bilinear(sw['roughness'], st)[:, 0] if 'roughness' in sw else np.full(len(idx), float(pbr.get('roughnessFactor', 0.8)))
        m = bilinear(sw['metallic'], st)[:, 0] if 'metallic' in sw else np.full(len(idx), float(pbr.get('metallicFactor', 0.0)))
        img = picture(np.stack([o, r, m], 1), 3, np.array([1.0, 0.8, 0.0]))
        t = _add_image(doc, binc, np.round(img * 255).astype(np.uint8), f'{part}_swatch_orm')
        pbr['metallicRoughnessTexture'] = {'index': t}
        pbr['metallicFactor'] = pbr['roughnessFactor'] = 1.0
        if 'ao' in sw:
            mat['occlusionTexture'] = {'index': t}
        made += [k for k in ('roughness', 'metallic', 'ao') if k in sw]
    mat['name'] = f'{part}_swatch'
    doc['materials'].append(mat)
    pr['material'] = len(doc['materials']) - 1
    drop_unused_images(doc)
    binc = compact(doc, binc)
    doc.setdefault('extras', {}).setdefault('material3d', {}).setdefault('swatches', {})[part] = {
        'maps': {k: Path(v).name for k, v in maps.items()}, 'size_cm': size_cm, 'keep_colour': keep_colour}
    write_glb(out, doc, binc)
    log(f'SWATCH {part}: {", ".join(made)}, one swatch every {size_cm:g} cm, picture {side} px')
    return {'part': part, 'maps': made, 'size_cm': size_cm, 'picture': side}


def checker(out, squares=2, px=256, colours=((235, 235, 235), (40, 90, 200))):
    """a swatch picture of squares x squares checks (basecolor) and a flat normal map, to test layouts with"""
    from PIL import Image
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    y, x = np.mgrid[0:px, 0:px] * squares // px
    a = ((x + y) % 2).astype(bool)
    img = np.where(a[..., None], np.array(colours[1], np.uint8), np.array(colours[0], np.uint8)).astype(np.uint8)
    img[: px // (squares * 6), : px // (squares * 6)] = (220, 40, 40)      # a red corner shows which way is up and right
    Image.fromarray(img).save(out / 'checker_basecolor.png')
    return find_maps(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('layout'); a.add_argument('model'); a.add_argument('--out', required=True)
    a.add_argument('--density', type=float, default=1024.0, help='pixels per metre of surface (at most 4096 px a part)')
    a.add_argument('--report'); a.add_argument('--pictures', help='also save each part\'s colour picture here')
    a.add_argument('--force', action='store_true', help='make a new layout also where a part has one')
    b = sub.add_parser('swatch'); b.add_argument('model'); b.add_argument('--part', required=True); b.add_argument('--maps', required=True)
    b.add_argument('--size-cm', type=float, required=True); b.add_argument('--out', required=True)
    b.add_argument('--keep-colour', action='store_true', help='keep the painted colour and add the swatch\'s pattern to it')
    c = sub.add_parser('checker'); c.add_argument('--out', required=True); c.add_argument('--squares', type=int, default=2)
    d = sub.add_parser('measure'); d.add_argument('model')
    x = ap.parse_args(argv)
    if x.cmd == 'layout':
        rep = layout(x.model, x.out, x.density, x.pictures, x.force)
        if x.report:
            Path(x.report).write_text(json.dumps(rep, indent=1), encoding='utf-8')
    elif x.cmd == 'swatch':
        maps = find_maps(x.maps)
        if not maps:
            raise SystemExit(f'no maps in {x.maps}')
        swatch(x.model, x.part, maps, x.size_cm, x.out, x.keep_colour)
    elif x.cmd == 'checker':
        print(json.dumps({k: str(v) for k, v in checker(x.out, x.squares).items()}, indent=1))
    else:
        print(json.dumps(measure(x.model), indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
