"""detail3d, step 1 (batch 67): close-up views of a model's parts for an image model to draw finer detail over, and the
check that refuses a returned picture whose outline or large shapes moved.

    python -I tools/detail3d.py views MODEL.glb --out DIR [--parts face,hands,shirt,trousers,shoes] [--size 768]
    python -I tools/detail3d.py check DIR/PART RETURNED.png       ACCEPTED or REFUSED with the reasons; exit code 1 if refused
    python -I tools/detail3d.py apply LAID.glb --views DIR --returned RDIR --out OUT.glb [--heights HDIR] [--no-colour]
                                     step 2 (batch 68): accepted close-ups into each part's normal, height and colour maps

views: for each part a folder DIR/<part> (hands give hands_left and hands_right) with
  colour.png   the part lit softly from the camera's upper left, on a magenta background (#FF00FF): the picture to draw over
  albedo.png   the same colours without light
  outline.png  white where the model is, black where it is not
  part.png     white where the part itself is (the face, not the hair beside it)
  depth.npy    the distance from the camera along its axis, in metres, for every pixel (NaN where the model is not)
  depth.png    the same as a 16-bit picture, near light and far dark, for looking at
  normal.png   the surface's direction in the model's own axes (x, y, z to red, green, blue, 0.5 + 0.5 n), alpha = outline
  camera.json  where the camera stands, what it looks at, its lens, the picture size, its matrices, the background colour
  request.txt  the text for the image model: finer detail over exactly this picture, nothing moved
Parts are found by the model's bones when it has ours (sheet3d's names: head, neck, spine_1, hand_l, leg_3_l, ...),
else by height (face: the top 13%, shirt: 52 to 82%, trousers: 6 to 54%, shoes: the bottom 7%). Each part is seen from the
front of the model (+X, as sheet3d builds face), the hands from outside. The drawing is our own: no image model runs here.

views --turns 0,30 adds a view of every part turned 30 degrees round, so close-ups overlap.

apply (step 2): LAID.glb is a model laid out by material3d.py (every part has a texture layout), the views were made from
it, and RDIR holds the returned pictures as <view>.png. Each one is checked first; a refused one is left out. Without a
neural network: the light we drew is taken out (colour.png over albedo.png is our light), and the light that is finer
than a hundredth of the close-up is taken as relief, darker deeper (DEPTH_MM per step of e). Every texel of a part is
looked up in each close-up that sees it (by depth), weighted by how squarely the camera sees it and faded out toward the
close-up's outline and edge, so overlapping close-ups blend without a seam. The heights become a normal map in each
chart's own directions (added to a swatch's normals where there is one), a 16-bit height picture in the material's
extras (detail3d.heightTexture), and the colour without light goes into the colour picture where a close-up saw it.

check: the returned picture (resized when it has the same shape but another size) is compared with the close-up. Its
outline is where it is not the background colour. It is REFUSED when the outline moved, turned, grew or shrank, or lies
on average more than 1.5 pixels from the model's, or when the large shapes inside it moved or changed: both pictures are
blurred until only shapes larger than a sixtieth of the picture remain, and those must match and must not have shifted.
Fine detail (folds, seams, pores) and a small change of brightness pass.
"""
import argparse, json, math, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from layers import acc_read, read_glb  # noqa: E402

BG = (255, 0, 255)
LENS = 85.0                       # millimetres on a 36 mm wide sensor
PARTS = ('face', 'hands', 'shirt', 'trousers', 'shoes')
DETAIL = {'face': 'pores, fine wrinkles round the eyes and mouth, lip lines, eyebrow hairs, stubble where the skin shows it',
          'hands': 'knuckle creases, fine skin lines, nail edges and cuticles, tendons under the skin',
          'shirt': 'the weave of the cloth, seams and their stitching, small folds and creases, buttons and buttonholes',
          'trousers': 'the weave of the cloth, seams and stitching, pocket edges, small folds at the knees',
          'shoes': 'stitching, the edge of the sole and its tread, laces, creases in the leather or cloth'}
# what a check allows
MAX_SHIFT_PX, MAX_TURN_DEG, MAX_SCALE, MAX_EDGE_PX, MIN_IOU = 1.5, 1.0, 0.015, 1.5, 0.97
MAX_INNER_SHIFT_PX, MIN_INNER_MATCH = 2.0, 0.8


# ---------------------------------------------------------------- the model

def load_model(path):
    """every triangle primitive: (node name, positions, triangles, normals, colours per point (linear RGB), primitive)"""
    import material3d as M3
    doc, binc = read_glb(path)
    out = []
    for node, mi, i, pr in M3.parts(doc):
        if pr.get('mode', 4) != 4:
            continue
        a = pr['attributes']
        pos = acc_read(doc, binc, a['POSITION']).astype(np.float64)
        tris = acc_read(doc, binc, pr['indices'], as_float=False).reshape(-1, 3).astype(np.int64) if 'indices' in pr \
            else np.arange(len(pos)).reshape(-1, 3)
        nrm = acc_read(doc, binc, a['NORMAL']).astype(np.float64) if 'NORMAL' in a else None
        out.append({'node': node, 'pos': pos, 'tris': tris, 'nrm': nrm, 'pr': pr, 'doc': doc, 'binc': binc})
    joints = {}
    if doc.get('skins'):
        from layers import joint_points
        joints = {k: np.asarray(v, float) for k, v in joint_points(doc, binc).items()}
    return out, joints


def part_points(meshes, joints, part):
    """the points (all meshes) that make up a part, and the way the camera looks from: [(view name, points, from)]"""
    allp = np.concatenate([m['pos'] for m in meshes])
    lo, hi = allp.min(0), allp.max(0)
    h = hi[1] - lo[1]
    front = np.array([1.0, 0, 0])

    def nodes(*names):
        ms = [m for m in meshes if m['node'] in names]
        return np.concatenate([m['pos'] for m in ms]) if ms else None
    j = joints
    has = all(k in j for k in ('head', 'neck', 'spine_1', 'hand_l', 'hand_r', 'leg_3_l', 'leg_3_r'))
    if part == 'hands':
        out = []
        for side, key, node in (('left', 'hand_l', 'hand_l'), ('right', 'hand_r', 'hand_r')):
            p = nodes(node)
            if p is None:
                if has:
                    c = j[key]
                    p = allp[np.linalg.norm(allp - c, axis=1) < 0.13]
                else:
                    z = allp[:, 2]
                    p = allp[(z < lo[2] + 0.08) if side == 'left' else (z > hi[2] - 0.08)]
            out_dir = np.array([0, 0, -1.0 if side == 'left' else 1.0])
            out.append((f'hands_{side}', p, out_dir))
        return out
    y = allp[:, 1]
    if has:
        neck, hips, ankle = j['neck'][1], j['spine_1'][1], max(j['leg_3_l'][1], j['leg_3_r'][1])
        half_w = abs(j['arm_1_l'][2]) + 0.06 if 'arm_1_l' in j else 0.25
    else:
        neck, hips, ankle = lo[1] + 0.87 * h, lo[1] + 0.54 * h, lo[1] + 0.07 * h
        half_w = 0.13 * h
    lat = np.abs(allp[:, 2] - (lo[2] + hi[2]) / 2)
    if part == 'face':
        sel = (y >= neck + 0.02 * h) & (lat <= 0.075 * h)
    elif part == 'shirt':
        sel = (y >= hips - 0.02 * h) & (y <= neck) & (lat <= half_w)
    elif part == 'trousers':
        sel = (y >= ankle) & (y <= hips + 0.02 * h) & (lat <= half_w)
    elif part == 'shoes':
        sel = y <= ankle + 0.02 * h
    else:
        raise SystemExit(f'no part {part!r}: the parts are {", ".join(PARTS)}')
    p = allp[sel]
    if part == 'face':                       # only the front half of the head: the back of it is not in the picture
        p = p[p[:, 0] >= np.median(p[:, 0])]
    return [(part, p, front)]


# ---------------------------------------------------------------- the camera

def camera_for(points, look_from, size, lens=LENS, margin=1.12):
    """a camera that looks at the points from `look_from` (a direction from the part toward the camera), framing them"""
    d = look_from / np.linalg.norm(look_from)
    up0 = np.array([0, 1.0, 0]) if abs(d[1]) < 0.95 else np.array([1.0, 0, 0])
    r = np.cross(up0, d)
    r /= np.linalg.norm(r)
    u = np.cross(d, r)
    pr, pu = points @ r, points @ u                        # framed on the part's bulk: a stray point does not widen it
    (r0, r1), (u0, u1) = np.percentile(pr, [1, 99]), np.percentile(pu, [1, 99])
    c = points.mean(0)
    c = c + ((r0 + r1) / 2 - c @ r) * r + ((u0 + u1) / 2 - c @ u) * u
    q = points - c
    half = max(r1 - r0, u1 - u0) / 2 * margin
    t = 18.0 / lens
    depth = np.abs(q @ d).max()
    dist = half / t + depth
    return make_camera(c + d * dist, c, u, lens, size)


def make_camera(position, target, up, lens, size):
    position, target = np.asarray(position, float), np.asarray(target, float)
    f = target - position
    f /= np.linalg.norm(f)
    r = np.cross(f, up)
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    view = np.eye(4)
    view[0, :3], view[1, :3], view[2, :3] = r, u, -f
    view[:3, 3] = -view[:3, :3] @ position
    t = 18.0 / lens
    near, far = 0.01, 100.0
    proj = np.zeros((4, 4))
    proj[0, 0], proj[1, 1] = 1 / t, size[0] / size[1] / t
    proj[2, 2], proj[2, 3], proj[3, 2] = -(far + near) / (far - near), -2 * far * near / (far - near), -1
    return {'position': position.tolist(), 'target': target.tolist(), 'up': u.tolist(), 'lens_mm': lens, 'sensor_mm': 36,
            'width': int(size[0]), 'height': int(size[1]), 'near': near, 'far': far, 'axes': 'the model\'s own (glTF: Y up)',
            'view': view.tolist(), 'projection': proj.tolist(), 'background': '#%02X%02X%02X' % BG,
            'pixel': 'x = (1 + X/Z / tan) * width / 2, y = (1 - Y/Z / tan * width/height) * height / 2, with X, Y, Z = '
                     'the point in camera axes (Z = depth, toward what it looks at), tan = 18 / lens_mm'}


def to_camera(cam, p):
    v = np.asarray(cam['view'])
    q = p @ v[:3, :3].T + v[:3, 3]
    return np.stack([q[:, 0], q[:, 1], -q[:, 2]], 1)        # x right, y up, depth forward


def to_pixels(cam, pc):
    t = 18.0 / cam['lens_mm']
    w, h = cam['width'], cam['height']
    z = np.maximum(pc[:, 2], 1e-9)
    x = (1 + pc[:, 0] / z / t) * w / 2
    y = (1 - pc[:, 1] / z / t * w / h) * h / 2
    return np.stack([x, y], 1)


# ---------------------------------------------------------------- drawing

def raster(cam, meshes, chunk=60000):
    """the nearest triangle under every pixel: (pixel index, mesh, triangle, perspective-correct weights, depth)"""
    w, h = cam['width'], cam['height']
    best_d = np.full(w * h, np.inf)
    best_m = -np.ones(w * h, np.int64)
    best_t = -np.ones(w * h, np.int64)
    best_b = np.zeros((w * h, 3))
    for mi, m in enumerate(meshes):
        pc = to_camera(cam, m['pos'])
        px = to_pixels(cam, pc)
        z = pc[:, 2]
        for s in range(0, len(m['tris']), chunk):
            t = m['tris'][s:s + chunk]
            ok = (z[t] > cam['near']).all(1)
            p = px[t]
            ok &= (p[:, :, 0].max(1) >= 0) & (p[:, :, 0].min(1) < w) & (p[:, :, 1].max(1) >= 0) & (p[:, :, 1].min(1) < h)
            idx = np.nonzero(ok)[0]
            if not len(idx):
                continue
            p, tz = p[idx], z[t[idx]]
            lo = np.clip(np.floor(p.min(1) - 0.5).astype(np.int64) + 1, 0, [w - 1, h - 1])
            hi = np.clip(np.floor(p.max(1) - 0.5).astype(np.int64), -1, [w - 1, h - 1])
            bw, bh = np.maximum(hi[:, 0] - lo[:, 0] + 1, 0), np.maximum(hi[:, 1] - lo[:, 1] + 1, 0)
            cnt = bw * bh
            if cnt.sum() == 0:
                continue
            ti = np.repeat(np.arange(len(idx)), cnt)
            k = np.arange(cnt.sum()) - np.repeat(np.cumsum(cnt) - cnt, cnt)
            x = lo[ti, 0] + k % np.maximum(bw[ti], 1)
            y = lo[ti, 1] + k // np.maximum(bw[ti], 1)
            a, b, c = p[ti, 0], p[ti, 1], p[ti, 2]
            cx, cy = x + 0.5, y + 0.5
            dd = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
            good = np.abs(dd) > 1e-12
            dd = np.where(good, dd, 1.0)
            l0 = ((b[:, 1] - c[:, 1]) * (cx - c[:, 0]) + (c[:, 0] - b[:, 0]) * (cy - c[:, 1])) / dd
            l1 = ((c[:, 1] - a[:, 1]) * (cx - c[:, 0]) + (a[:, 0] - c[:, 0]) * (cy - c[:, 1])) / dd
            l2 = 1 - l0 - l1
            inside = good & (l0 >= 0) & (l1 >= 0) & (l2 >= 0)
            if not inside.any():
                continue
            ti, x, y = ti[inside], x[inside], y[inside]
            L = np.stack([l0[inside], l1[inside], l2[inside]], 1)
            zz = tz[ti]
            inv = (L / zz).sum(1)
            depth = 1 / inv
            pb = (L / zz) / inv[:, None]
            pix = y * w + x
            order = np.lexsort((depth, pix))
            pix, depth, pb, ti = pix[order], depth[order], pb[order], ti[order]
            first = np.ones(len(pix), bool)
            first[1:] = pix[1:] != pix[:-1]
            pix, depth, pb, ti = pix[first], depth[first], pb[first], ti[first]
            win = depth < best_d[pix]
            pix = pix[win]
            best_d[pix], best_m[pix], best_t[pix], best_b[pix] = depth[win], mi, s + idx[ti[win]], pb[win]
    cov = np.nonzero(best_m >= 0)[0]
    return cov, best_m[cov], best_t[cov], best_b[cov], best_d[cov]


def draw(cam, meshes, part_pts=None):
    """the pictures of one close-up: {colour, albedo, outline, part, depth, normal}"""
    import material3d as M3
    w, h = cam['width'], cam['height']
    pix, mid, tid, bary, depth = raster(cam, meshes)
    alb = np.zeros((w * h, 3))
    nrm = np.zeros((w * h, 3))
    for mi, m in enumerate(meshes):
        sel = mid == mi
        if not sel.any():
            continue
        corners = m['tris'][tid[sel]]
        col = M3.current_colour(m['doc'], m['binc'], m['pr'], corners, bary[sel])[:, :3]
        alb[pix[sel]] = col
        if m['nrm'] is not None:
            n = np.einsum('nk,nkc->nc', bary[sel], m['nrm'][corners])
        else:
            p = m['pos'][corners]
            n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        nrm[pix[sel]] = n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
    mask = np.zeros(w * h, bool)
    mask[pix] = True
    # soft light from the camera's upper left, so the image model sees the form
    v = np.asarray(cam['view'])[:3, :3]
    light = -v[2] + 0.6 * v[1] - 0.5 * v[0]
    light /= np.linalg.norm(light)
    shade = 0.35 + 0.65 * np.clip(nrm @ light, 0, 1)
    lit = alb * shade[:, None]
    bg = np.array(BG, float) / 255

    def rgb(c):
        o = np.tile(bg, (w * h, 1))
        o[mask] = M3.to_srgb(c[mask])
        return np.round(o.reshape(h, w, 3) * 255).astype(np.uint8)
    dep = np.full(w * h, np.nan, np.float32)
    dep[pix] = depth
    part = np.zeros(w * h, bool)
    if part_pts is not None and len(part_pts):
        # the pixels whose surface point is near the part's own points (the hair beside a face is not the face)
        from scipy.spatial import cKDTree
        world = np.zeros((len(pix), 3))
        for mi, m in enumerate(meshes):
            sel = mid == mi
            if sel.any():
                world[sel] = np.einsum('nk,nkc->nc', bary[sel], m['pos'][m['tris'][tid[sel]]])
        dist, _ = cKDTree(part_pts).query(world, k=1)
        part[pix[dist < 0.02]] = True
    nimg = np.zeros((w * h, 4), np.uint8)
    nimg[mask, :3] = np.round((nrm[mask] * 0.5 + 0.5) * 255)
    nimg[mask, 3] = 255
    return {'colour': rgb(lit), 'albedo': rgb(alb), 'outline': mask.reshape(h, w), 'part': part.reshape(h, w),
            'depth': dep.reshape(h, w), 'normal': nimg.reshape(h, w, 4)}


REQUEST = """Draw finer detail over this picture, and nothing else.

The picture (colour.png, {w} x {h} pixels) is a close-up of the {what} of a 3D character, softly lit from the upper left,
on a flat magenta background (#FF00FF). Add the small detail a real {what} has: {detail}.

Keep exactly:
- the outline: every edge of the {what} and of the character stays on the same pixel; nothing moves, turns, grows or shrinks
- the large shapes inside it: where the eyes, the nose, a collar, a pocket, a fold or a fingertip is stays where it is
- the colours of each area, the light from the upper left, and the magenta background
- the size: {w} x {h} pixels, the same framing, no border, no text

Return one picture of the same size.
"""


def turned(look, deg):
    a = math.radians(deg)
    return np.array([look[0] * math.cos(a) + look[2] * math.sin(a), look[1], -look[0] * math.sin(a) + look[2] * math.cos(a)])


def views(model, out, parts=PARTS, size=768, turns=(0,), log=print):
    """the close-ups of a model's parts; each turn (degrees about the up axis) gives one more view of every part, named
    <part>_turn<deg>, so two close-ups overlap and step 2 can blend them"""
    from PIL import Image
    meshes, joints = load_model(model)
    out = Path(out)
    made = []
    for part in parts:
        for name0, pts, look0 in part_points(meshes, joints, part):
            for turn in turns:
                name = name0 if not turn else f'{name0}_turn{int(turn)}'
                look = turned(look0, turn)
                if pts is None or len(pts) < 3:
                    log(f'VIEW {name}: no points found for it; skipped')
                    continue
                cam = camera_for(pts, look, (size, size))
                pics = draw(cam, meshes, pts)
                d = out / name
                d.mkdir(parents=True, exist_ok=True)
                Image.fromarray(pics['colour']).save(d / 'colour.png')
                Image.fromarray(pics['albedo']).save(d / 'albedo.png')
                Image.fromarray((pics['outline'] * 255).astype(np.uint8)).save(d / 'outline.png')
                Image.fromarray((pics['part'] * 255).astype(np.uint8)).save(d / 'part.png')
                Image.fromarray(pics['normal']).save(d / 'normal.png')
                np.save(d / 'depth.npy', pics['depth'])
                dep = pics['depth']
                vis = np.zeros(dep.shape, np.uint16)
                ok = np.isfinite(dep)
                if ok.any():
                    lo_, hi_ = np.nanmin(dep), np.nanmax(dep)
                    vis[ok] = np.round(65535 * (1 - (dep[ok] - lo_) / max(hi_ - lo_, 1e-9)) * 0.9 + 6553).astype(np.uint16)
                Image.fromarray(vis).save(d / 'depth.png')
                cam.update(part=name, model=str(model))
                (d / 'camera.json').write_text(json.dumps(cam, indent=1), encoding='utf-8')
                what = {'hands_left': 'left hand', 'hands_right': 'right hand'}.get(name, name)
                (d / 'request.txt').write_text(REQUEST.format(w=size, h=size, what=what, detail=DETAIL[part]), encoding='utf-8')
                made.append(name)
                log(f'VIEW {name}: {d} ({int(pics["outline"].sum())} pixels of model, {int(pics["part"].sum())} of the part)')
    return made


# ---------------------------------------------------------------- the check

def foreground(img, bg=BG, tol=60.0):
    """where a returned picture is not the background colour, as one clean region"""
    from scipy.ndimage import binary_opening, binary_closing, binary_fill_holes
    d = np.linalg.norm(img[..., :3].astype(np.float32) - np.array(bg, np.float32), axis=2)
    m = d > tol
    m = binary_closing(binary_opening(m, iterations=1), iterations=1)
    return binary_fill_holes(m)


def moments(m):
    ys, xs = np.nonzero(m)
    if not len(xs):
        return None
    c = np.array([xs.mean(), ys.mean()])
    q = np.stack([xs - c[0], ys - c[1]], 1)
    cov = q.T @ q / len(q)
    ev, evec = np.linalg.eigh(cov)
    ang = math.degrees(math.atan2(evec[1, 1], evec[0, 1]))
    return {'centre': c, 'area': float(len(xs)), 'angle': ang, 'elong': float(ev[1] / max(ev[0], 1e-9))}


def edge_distance(a, b):
    """mean and largest distance (pixels) from each outline pixel of b to the outline of a"""
    from scipy.ndimage import distance_transform_edt, binary_erosion
    ea = a & ~binary_erosion(a)
    eb = b & ~binary_erosion(b)
    if not ea.any() or not eb.any():
        return np.inf, np.inf
    dt = distance_transform_edt(~ea)
    d = dt[eb]
    return float(d.mean()), float(np.percentile(d, 99))


def luminance(img):
    import material3d as M3
    lin = M3.to_lin(img[..., :3].astype(np.float32) / 255)
    return lin @ np.array([0.2126, 0.7152, 0.0722], np.float32)


def check(view_dir, returned, log=print):
    """(accepted, reasons, numbers) for a picture returned for one close-up"""
    from PIL import Image
    from scipy.ndimage import gaussian_filter, binary_erosion
    d = Path(view_dir)
    cam = json.loads((d / 'camera.json').read_text(encoding='utf-8'))
    w, h = cam['width'], cam['height']
    bg = tuple(int(cam.get('background', '#FF00FF')[i:i + 2], 16) for i in (1, 3, 5))
    im = Image.open(returned).convert('RGB')
    reasons = []
    if im.size != (w, h):
        if abs(im.size[0] / im.size[1] - w / h) > 0.01:
            return False, [f'the picture is {im.size[0]} x {im.size[1]}; it must have the close-up\'s shape, {w} x {h}'], {}
        im = im.resize((w, h), Image.LANCZOS)
    got = np.asarray(im)
    mine = np.asarray(Image.open(d / 'colour.png').convert('RGB'))
    M = foreground(mine, bg)                 # both outlines found the same way, so only a real change shows
    R = foreground(got, bg)
    if not R.any():
        return False, ['nothing in the picture differs from the background: the model is gone'], {}
    iou = float((M & R).sum() / max((M | R).sum(), 1))
    a, b = moments(M), moments(R)
    dx, dy = b['centre'] - a['centre']
    scale = math.sqrt(b['area'] / a['area']) - 1
    turn = ((b['angle'] - a['angle'] + 90) % 180) - 90 if a['elong'] > 1.3 else 0.0
    mean_e, far_e = edge_distance(M, R)
    num = {'outline_overlap': round(iou, 4), 'moved_px': [round(float(dx), 2), round(float(dy), 2)], 'size_change': round(scale, 4),
           'turned_deg': round(turn, 2), 'outline_mean_px': round(mean_e, 2), 'outline_p99_px': round(far_e, 2)}
    if math.hypot(dx, dy) > MAX_SHIFT_PX:
        where = ' and '.join(x for x in (f'{abs(dx):.0f} px {"right" if dx > 0 else "left"}' if round(abs(dx)) >= 1 else '',
                                         f'{abs(dy):.0f} px {"down" if dy > 0 else "up"}' if round(abs(dy)) >= 1 else '') if x)
        reasons.append(f'the outline moved {where}')
    if abs(turn) > MAX_TURN_DEG:
        reasons.append(f'the outline turned {abs(turn):.1f} degrees {"clockwise" if turn > 0 else "anticlockwise"}')
    if abs(scale) > MAX_SCALE:
        reasons.append(f'the outline {"grew" if scale > 0 else "shrank"} by {abs(scale) * 100:.1f}%')
    if not reasons and (mean_e > MAX_EDGE_PX or iou < MIN_IOU):
        reasons.append(f'the outline changed shape: on average {mean_e:.1f} px from the model\'s, up to {far_e:.0f} px '
                       f'({iou * 100:.1f}% overlap)')
    # the large shapes inside: blurred until only shapes larger than a sixtieth of the picture are left
    s = w / 60.0
    inner = binary_erosion(M & R, iterations=int(math.ceil(2.5 * s)))
    if inner.sum() > 100:
        both = M & R

        def flat_out(img):               # the background takes the inside's mean, so the outline itself makes no shape
            lum = luminance(img)
            lum[~both] = lum[both].mean()
            return gaussian_filter(lum, s)
        la, lb = flat_out(mine), flat_out(got)
        def ncc(x, y):
            x, y = x - x.mean(), y - y.mean()
            return float((x * y).sum() / max(math.sqrt((x * x).sum() * (y * y).sum()), 1e-12))
        k = max(1, int(s // 4))              # the blurred pictures hold no detail finer than s: search them at a quarter of it
        la_, lb_, in_ = la[::k, ::k], lb[::k, ::k], inner[::k, ::k]
        va = la_[in_]
        best, sx, sy = -2.0, 0, 0
        r = int(math.ceil(1.5 * s / k))
        for dy in range(-r, r + 1):          # where the returned shapes match best: a search a few blur widths wide
            for dx in range(-r, r + 1):
                c = ncc(va, np.roll(lb_, (-dy, -dx), axis=(0, 1))[in_])
                if c > best:
                    best, sx, sy = c, dx * k, dy * k
        if k > 1:                            # then to the pixel, round the best place found
            va_full, cx, cy, best = la[inner], sx, sy, -2.0
            for dy in range(cy - k, cy + k + 1):
                for dx in range(cx - k, cx + k + 1):
                    c = ncc(va_full, np.roll(lb, (-dy, -dx), axis=(0, 1))[inner])
                    if c > best:
                        best, sx, sy = c, dx, dy
        match = ncc(la[inner], lb[inner])
        flat = la[inner].std() < 1e-3
        num.update(inner_moved_px=[round(sx, 2), round(sy, 2)], inner_match=round(match, 3))
        if math.hypot(sx, sy) > MAX_INNER_SHIFT_PX and not flat:
            reasons.append(f'the large shapes inside moved {math.hypot(sx, sy):.0f} px')
        elif match < MIN_INNER_MATCH and not flat:
            reasons.append(f'the large shapes inside changed (they match {match:.2f}; at least {MIN_INNER_MATCH} is needed)')
    ok = not reasons
    log(('ACCEPTED' if ok else 'REFUSED') + f' {d.name}: ' + ('; '.join(reasons) if reasons else
                                                             f'outline within {mean_e:.1f} px, large shapes in place'))
    return ok, reasons, num


# ---------------------------------------------------------------- step 2: accepted close-ups into the texture layout

DEPTH_MM = 0.4            # how deep a step of e (2.7 times) in the fine light goes into the surface, in millimetres
FINE = 1 / 100.0          # finer than this share of the close-up counts as fine detail


def fine_relief(view_dir, returned):
    """from a returned close-up: the colour with our light taken out (linear RGB), and the fine relief as a height in metres
    for every pixel (0 outside the outline). No neural network: the light we drew is known from colour.png over albedo.png;
    whatever light is finer than a hundredth of the picture is taken as relief (darker = deeper), as a normal-from-picture
    tool does."""
    from PIL import Image
    from scipy.ndimage import gaussian_filter
    import material3d as M3
    d = Path(view_dir)
    cam = json.loads((d / 'camera.json').read_text(encoding='utf-8'))
    w, h = cam['width'], cam['height']
    im = Image.open(returned).convert('RGB')
    if im.size != (w, h):
        im = im.resize((w, h), Image.LANCZOS)
    got = M3.to_lin(np.asarray(im, np.float32) / 255)
    ours = M3.to_lin(np.asarray(Image.open(d / 'colour.png').convert('RGB'), np.float32) / 255)
    alb = M3.to_lin(np.asarray(Image.open(d / 'albedo.png').convert('RGB'), np.float32) / 255)
    mask = np.asarray(Image.open(d / 'outline.png')) > 127
    lum = lambda c: c @ np.array([0.2126, 0.7152, 0.0722], np.float32)   # noqa: E731
    light = np.clip(lum(ours) / np.maximum(lum(alb), 1e-4), 0.05, 4.0)
    delit = got / light[..., None]
    L = np.log(np.maximum(lum(got), 1e-4))
    sg = w * FINE
    m = mask.astype(np.float32)
    smooth = gaussian_filter(L * m, sg) / np.maximum(gaussian_filter(m, sg), 1e-6)   # only the inside counts
    height = np.where(mask, (L - smooth) * DEPTH_MM / 1000.0, 0.0)
    return delit, height.astype(np.float32), mask, cam


def apply(model, view_dirs, returned, out, colour=True, log=print):
    """put the fine relief (and the colour without light) of accepted close-ups into each part's texture layout.
    model: a GLB laid out by material3d.py; view_dirs: close-up folders made from it; returned: {view name: picture}.
    A picture the check refuses is left out. Where close-ups overlap, each texel takes their weighted mean: more weight
    where the camera sees the surface head on, and none near a close-up's outline or edge, so no seam shows."""
    from PIL import Image
    from scipy.ndimage import distance_transform_edt
    import material3d as M3
    from layers import read_glb as rg, write_glb, compact
    doc, binc = rg(model)
    used = []
    views_ = []
    for vd in view_dirs:
        vd = Path(vd)
        if vd.name not in returned:
            continue
        ok, why, _ = check(vd, returned[vd.name], log=lambda *_: None)
        if not ok:
            log(f'APPLY {vd.name}: left out, the check refused it: {"; ".join(why)}')
            continue
        delit, height, mask, cam = fine_relief(vd, returned[vd.name])
        dep = np.load(vd / 'depth.npy')
        edge = np.minimum(distance_transform_edt(mask), np.minimum.reduce(np.meshgrid(
            np.minimum(np.arange(cam['width']), cam['width'] - 1 - np.arange(cam['width'])),
            np.minimum(np.arange(cam['height']), cam['height'] - 1 - np.arange(cam['height'])))))
        feather = np.clip(edge / (cam['width'] / 40.0), 0, 1) ** 2
        views_.append((vd.name, cam, delit, height, dep, feather))
        used.append(vd.name)
    report = {}
    for node, mi, i, pr in M3.parts(doc):
        lay = (doc['meshes'][mi].get('extras') or {}).get('material3d_layout', {}).get(str(i))
        name = M3.part_name(doc, node, mi, i)
        if not lay or not views_:
            continue
        side, ppm = lay['side'], lay['px_per_m']
        a = pr['attributes']
        pos = acc_read(doc, binc, a['POSITION']).astype(np.float64)
        tris = acc_read(doc, binc, pr['indices'], as_float=False).reshape(-1, 3).astype(np.int64)
        uv = acc_read(doc, binc, a['TEXCOORD_0']).astype(np.float64) * side
        nrm = acc_read(doc, binc, a['NORMAL']).astype(np.float64) if 'NORMAL' in a else None
        tex, ti, bc = M3.raster(uv, tris, side)
        if not len(tex):
            continue
        wp = np.einsum('nk,nkc->nc', bc, pos[tris[ti]])
        if nrm is not None:
            wn = np.einsum('nk,nkc->nc', bc, nrm[tris[ti]])
        else:
            p = pos[tris[ti]]
            wn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        wn /= np.maximum(np.linalg.norm(wn, axis=1), 1e-9)[:, None]
        hsum = np.zeros(len(tex))
        csum = np.zeros((len(tex), 3))
        wsum = np.zeros(len(tex))
        for vname, cam, delit, height, dep, feather in views_:
            pc = to_camera(cam, wp)
            px = to_pixels(cam, pc)
            x, y = np.floor(px[:, 0]).astype(int), np.floor(px[:, 1]).astype(int)
            ins = (x >= 0) & (y >= 0) & (x < cam['width']) & (y < cam['height']) & (pc[:, 2] > 0)
            xs, ys = np.clip(x, 0, cam['width'] - 1), np.clip(y, 0, cam['height'] - 1)
            seen = ins & np.isfinite(dep[ys, xs]) & (np.abs(np.nan_to_num(dep[ys, xs], nan=1e9) - pc[:, 2]) < np.maximum(0.004, 0.01 * pc[:, 2]))
            to_cam = np.asarray(cam['position'])[None, :] - wp
            to_cam /= np.maximum(np.linalg.norm(to_cam, axis=1), 1e-9)[:, None]
            facing = np.clip(np.einsum('ij,ij->i', wn, to_cam), 0, 1) ** 2
            wgt = np.where(seen, facing * feather[ys, xs], 0.0)
            hsum += wgt * M3.bilinear(height[..., None], (px + 0) / [cam['width'], cam['height']])[:, 0]
            csum += wgt[:, None] * M3.bilinear(delit, px / [cam['width'], cam['height']])
            wsum += wgt
        hit = wsum > 1e-6
        if not hit.any():
            continue
        H = np.zeros(side * side, np.float32)
        H[tex[hit]] = hsum[hit] / wsum[hit]
        # where two triangles share a texel the last one written wins; the texels nobody saw keep height 0
        Himg = H.reshape(side, side)
        # normals from the height, inside each chart only (a chart's neighbour in the picture is not its neighbour on the body)
        chart = -np.ones((side, side), np.int64)
        for c, (x0, y0, x1, y1, _, _) in enumerate(lay['rects']):
            chart[int(y0):int(math.ceil(y1)), int(x0):int(math.ceil(x1))] = c
        gx = np.zeros_like(Himg)
        gy = np.zeros_like(Himg)
        same_x = chart[:, 2:] == chart[:, :-2]
        same_y = chart[2:, :] == chart[:-2, :]
        gx[:, 1:-1] = np.where(same_x, (Himg[:, 2:] - Himg[:, :-2]) * ppm / 2, 0)
        gy[1:-1, :] = np.where(same_y, (Himg[2:, :] - Himg[:-2, :]) * ppm / 2, 0)
        # glTF normal maps: +X right, +Y up in the picture; a chart's picture has the world's up as up
        n = np.stack([-gx, gy, np.ones_like(Himg)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        mat = json.loads(json.dumps(doc['materials'][pr['material']]))
        old_n = mat.get('normalTexture')
        if old_n:
            data = _img_bytes(doc, binc, old_n['index'])
            on = np.asarray(Image.open(__import__('io').BytesIO(data)).convert('RGB'), np.float32) / 127.5 - 1
            if on.shape[:2] == n.shape[:2]:      # the swatch's normals and the relief together (their slopes add up)
                n = np.concatenate([n[..., :2] + on[..., :2], (n[..., 2] * on[..., 2])[..., None]], -1)
                n /= np.linalg.norm(n, axis=-1, keepdims=True)
        nimg = np.round((n * 0.5 + 0.5) * 255).astype(np.uint8)
        mat['normalTexture'] = {'index': M3._add_image(doc, binc, nimg, f'{name}_detail_normal')}
        hv = np.clip(0.5 + Himg / (2 * max(DEPTH_MM / 1000.0, 1e-9)), 0, 1)
        himg = np.round(hv * 65535).astype(np.uint16)
        if colour and 'baseColorTexture' in mat.get('pbrMetallicRoughness', {}):
            data = _img_bytes(doc, binc, mat['pbrMetallicRoughness']['baseColorTexture']['index'])
            base = M3.to_lin(np.asarray(Image.open(__import__('io').BytesIO(data)).convert('RGB'), np.float32) / 255).reshape(-1, 3)
            if len(base) == side * side:
                alpha = np.zeros(side * side)
                alpha[tex[hit]] = np.clip(wsum[hit] * 4, 0, 1)
                new = np.zeros((side * side, 3))
                new[tex[hit]] = csum[hit] / wsum[hit][:, None]
                base = base * (1 - alpha[:, None]) + new * alpha[:, None]
                rgb = np.round(M3.to_srgb(base.reshape(side, side, 3)) * 255).astype(np.uint8)
                mat['pbrMetallicRoughness']['baseColorTexture'] = {'index': M3._add_image(doc, binc, rgb, f'{name}_detail_colour')}
        mat['name'] = mat.get('name', name) + ('' if mat.get('name', '').endswith('_detail') else '_detail')
        # glTF has no height map: it rides in the material's extras, 16-bit, 0.5 = the surface, 0 and 1 = DEPTH_MM in and out
        mat.setdefault('extras', {})['detail3d'] = {'views': used, 'heightTexture': {'index': M3._add_image(doc, binc, himg, f'{name}_detail_height')},
                                                   'height_mm_from_0_to_1': [-DEPTH_MM, DEPTH_MM]}
        doc['materials'].append(mat)
        pr['material'] = len(doc['materials']) - 1
        report[name] = {'texels': int(hit.sum()), 'height_mm_p1_p99': [round(float(np.percentile(Himg.reshape(-1)[tex[hit]], q)) * 1000, 3)
                                                                       for q in (1, 99)], 'heights': himg}
        log(f'APPLY {name}: fine relief on {int(hit.sum())} texels from {", ".join(used)}; heights '
            f'{report[name]["height_mm_p1_p99"][0]:.2f} to {report[name]["height_mm_p1_p99"][1]:.2f} mm')
    M3.drop_unused_images(doc)
    binc = compact(doc, binc)
    write_glb(out, doc, binc)
    return report


def _img_bytes(doc, binc, tex):
    import material3d as M3
    return M3._image_bytes(doc, binc, tex)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    v = sub.add_parser('views'); v.add_argument('model'); v.add_argument('--out', required=True)
    v.add_argument('--parts', default=','.join(PARTS)); v.add_argument('--size', type=int, default=768)
    v.add_argument('--turns', default='0', help='degrees about the up axis, one view each, e.g. 0,30')
    c = sub.add_parser('check'); c.add_argument('view'); c.add_argument('returned')
    a = sub.add_parser('apply'); a.add_argument('model', help='a GLB laid out by material3d.py')
    a.add_argument('--views', required=True, help='the folder of close-ups made by views')
    a.add_argument('--returned', required=True, help='a folder with one picture per close-up, named <view>.png')
    a.add_argument('--out', required=True); a.add_argument('--heights', help='also save each part\'s height picture (16-bit) here')
    a.add_argument('--no-colour', action='store_true', help='only the relief; keep the part\'s colour')
    x = ap.parse_args(argv)
    if x.cmd == 'views':
        views(x.model, x.out, [p for p in x.parts.split(',') if p], x.size, [float(t) for t in x.turns.split(',') if t])
        return 0
    if x.cmd == 'apply':
        vds = sorted(p for p in Path(x.views).iterdir() if (p / 'camera.json').exists())
        ret = {p.stem: p for p in Path(x.returned).glob('*.png')}
        rep = apply(x.model, vds, ret, x.out, colour=not x.no_colour)
        if x.heights:
            from PIL import Image
            Path(x.heights).mkdir(parents=True, exist_ok=True)
            for k, r in rep.items():
                Image.fromarray(r['heights']).save(Path(x.heights) / f'{k}_height.png')
        return 0
    ok, _, num = check(x.view, x.returned)
    print(json.dumps(num))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
