"""How the hand kit in this folder was made (once, on the cloud machine). video-lab does not need this script or astra-hand to run.

    python -I make_kit.py WORK_DIR [--out hand_kit.npz] [--gltfpack PATH]

WORK_DIR holds what the research's driver wrote for astra-hand version 6 (commit 7be9bec, MIT): rest-v6-1.5.bin and poses-v6-a1..8.bin
(docs/research/2026-12-28-face-hand on branch research-face-hand: hand_build.py, then `driver-v6 rest rest-v6-1.5.bin 1.5` and
`driver-v6 poses poses-v6-aK.bin K` for K = 1..8). gltfpack (meshoptimizer, MIT) makes the smaller meshes; sheet3d's setup brings it.

astra_relief.jpg and astra_pigment.jpg are astra's own skin maps (tools/browser/textures.py of the clone, version 6, scale 8: two views of
the open hand in rest space, back on the left, palm on the right; relief: RG the slope, B the depth), halved: --maps DIR with relief-6.png
and pigment-6.png writes them. hand_mesh.py bakes their slopes into the normal map, as astra's viewer shades them (viewer/shading.js).

The kit is a right hand in astra's own frame, in metres, cut 45 mm above the wrist:
  full_*       the whole mesh: a smooth hand plus the relief along the normal for every point (what smoothing takes away: tendons,
               veins, creases, the fine part of the knuckles), dorsal (how much a point lies on the back of the hand: tendons and
               veins are scaled there), nail and ao per point, bone weights
  bone_*       the 17 bones (hand_r, index_01_r .. pinky_03_r, thumb_01_r .. thumb_03_r, lowerarm_r) at the open hand
  clip_*       the 8 movements (96 frames, 24 fps): each finger bone's turn relative to its parent, the first one relative to the hand
  lod<N>_*     the full mesh (lodfull_*) and smaller meshes of about N triangles: their points are points of the full mesh (edge collapse keeps them), with UVs
               in charts for the normal map that hand_mesh.py bakes from the full hand after the numbers are applied
"""
import argparse, json, struct, subprocess, sys, tempfile
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'docs' / 'research' / '2026-12-28-laptop'))
import hand_export as hx  # noqa: E402

LODS = (2000, 4000, 8000, 16000, 0)                      # 0: the full mesh, with UVs as well
CUT_MM = 45


def vertex_normals(P, T):
    n = np.zeros_like(P)
    f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    for k in range(3):
        np.add.at(n, T[:, k], f)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def taubin(P, T, it=30, lam=.5, mu=-.53):
    n = len(P)
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    e = np.unique(np.sort(e, 1), axis=0)
    A = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr()
    D = diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1))
    M = D @ A
    S = P.copy()
    for _ in range(it):
        S = S + lam * (M @ S - S)
        S = S + mu * (M @ S - S)
    return S


def write_plain_glb(path, P, T):
    P = P.astype(np.float32)
    idx = T.astype(np.uint32).ravel()
    b = P.tobytes() + idx.tobytes()
    doc = dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name='hand', mesh=0)],
               meshes=[dict(name='hand', primitives=[dict(attributes=dict(POSITION=0), indices=1)])],
               accessors=[dict(bufferView=0, componentType=5126, count=len(P), type='VEC3', min=P.min(0).tolist(), max=P.max(0).tolist()),
                          dict(bufferView=1, componentType=5125, count=len(idx), type='SCALAR')],
               bufferViews=[dict(buffer=0, byteOffset=0, byteLength=P.nbytes, target=34962),
                            dict(buffer=0, byteOffset=P.nbytes, byteLength=idx.nbytes, target=34963)], buffers=[dict(byteLength=len(b))])
    js = json.dumps(doc).encode()
    js += b' ' * (-len(js) % 4)
    path.write_bytes(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(b)) + struct.pack('<II', len(js), 0x4E4F534A) + js
                     + struct.pack('<II', len(b), 0x004E4942) + b)


def read_plain_glb(path):
    b = path.read_bytes()
    L = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + L])
    bin_ = b[28 + L:]
    pr = j['meshes'][0]['primitives'][0]

    def get(i, dt, nc):
        a = j['accessors'][i]
        v = j['bufferViews'][a['bufferView']]
        return np.frombuffer(bin_, dt, a['count'] * nc, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, nc)
    P = get(pr['attributes']['POSITION'], np.float32, 3)
    ia = j['accessors'][pr['indices']]
    T = get(pr['indices'], {5125: np.uint32, 5123: np.uint16}[ia['componentType']], 1).reshape(-1, 3).astype(np.int64)
    return P, T


def charts(P, T, part, scale_m=1.0):
    """UVs in charts: triangles grouped by their bone and by the main direction of their normal, each group's connected pieces
    projected flat along that direction and packed in rows into the unit square. Returns (corner vertex ids, uv, triangles into them)."""
    fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    area = np.linalg.norm(fn, axis=1) / 2
    fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    ax = np.argmax(np.abs(fn), 1) * 2 + (np.take_along_axis(fn, np.argmax(np.abs(fn), 1)[:, None], 1)[:, 0] < 0)
    key = part[T].max(1) * 8 + ax                               # the face's bone: the highest bone index of its points' owners
    # connected pieces of faces with the same key (sharing an edge)
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    f = np.tile(np.arange(len(T)), 3)
    es = np.sort(e, 1)
    order = np.lexsort((es[:, 1], es[:, 0]))
    es, f = es[order], f[order]
    same = np.all(es[1:] == es[:-1], 1)
    a, b = f[:-1][same], f[1:][same]
    keep = key[a] == key[b]
    from scipy.sparse.csgraph import connected_components
    G = coo_matrix((np.ones(keep.sum()), (a[keep], b[keep])), shape=(len(T), len(T)))
    _, comp = connected_components(G, directed=False)
    islands = []
    for c in np.unique(comp):
        tf = np.flatnonzero(comp == c)
        d = ax[tf[0]] // 2
        u, v = [(1, 2), (0, 2), (0, 1)][d]
        vid = np.unique(T[tf])
        uv = P[vid][:, [u, v]]
        if ax[tf[0]] % 2:
            uv[:, 0] = -uv[:, 0]                               # seen from the other side: keep the triangles' winding
        uv -= uv.min(0)
        islands.append((tf, vid, uv, uv.max(0)))
    # pack in rows: tallest first; the texel size is chosen so that about 70 % of the square is used
    total = sum(area)
    s = np.sqrt(.62 / total)
    pad = 4 / 1024
    for _ in range(40):
        x = y = rowh = 0.
        place = []
        for tf, vid, uv, ext in sorted(islands, key=lambda i: -i[3][1]):
            w, h = ext * s
            if x + w + pad > 1:
                x, y, rowh = 0., y + rowh + pad, 0.
            place.append((tf, vid, uv * s + [x + pad / 2, y + pad / 2]))
            x += w + pad
            rowh = max(rowh, h)
        if y + rowh + pad <= 1:
            break
        s *= .97
    cv, cuv, ct = [], [], np.zeros_like(T)
    n = 0
    for tf, vid, uv in place:
        loc = {v: n + i for i, v in enumerate(vid)}
        cv.append(vid)
        cuv.append(uv)
        ct[tf] = np.vectorize(loc.get)(T[tf])
        n += len(vid)
    return np.concatenate(cv), np.concatenate(cuv).astype(np.float32), ct


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('work')
    ap.add_argument('--out', default=str(HERE / 'hand_kit.npz'))
    ap.add_argument('--maps', help='a folder with relief-6.png and pigment-6.png from textures.py')
    ap.add_argument('--gltfpack', default=str(HERE.parents[2] / 'dl' / 'sheet3d_tests' / 'tools' / 'newbin' / 'gltfpack'))
    o = ap.parse_args()
    work = Path(o.work)
    if o.maps:
        from PIL import Image
        for name in ('relief', 'pigment'):
            im = Image.open(Path(o.maps) / f'{name}-6.png')
            im.resize((im.width // 2, im.height // 2), Image.LANCZOS).save(Path(o.out).parent / f'astra_{name}.jpg', quality=92, subsampling=0)
    buf = (work / 'rest-v6-1.5.bin').read_bytes()
    n, ni = struct.unpack('<ii', buf[:8])
    pts = np.frombuffer(buf, np.float32, 7 * n, 8).reshape(n, 7)
    off = 8 + 28 * n
    T = np.frombuffer(buf, np.uint32, ni, off).reshape(-1, 3).astype(np.int64)
    off += 4 * ni
    owner = np.frombuffer(buf, np.uint8, n, off).astype(int)
    base, objs, _ = hx.read_pose(buf, off + n)
    G0 = hx.bones(base, objs)
    J, W = hx.weights(pts[:, :3], T, owner, objs)
    part = np.zeros(n, int)                                    # which bone owns each point (0 hand, 1..15 links, 16 forearm)
    for i, ob in enumerate(objs):
        sel = owner == i
        part[sel] = 1 + int(ob[1]) if 0 <= ob[1] < 15 else (16 if ob[0] == 0 and ob[15] > 200 else 0)
    P = pts[:, :3] / 1000.
    G0[:, :3, 3] /= 1000.
    # cut 45 mm above the wrist (the hand bone's origin, along the forearm)
    wrist, up = G0[0, :3, 3], G0[16, :3, 1]
    along = (P - wrist) @ up
    T = T[(along[T] > -CUT_MM / 1000).all(1)]
    used = np.unique(T)
    remap = -np.ones(n, int)
    remap[used] = np.arange(len(used))
    T, P, J, W, part, mat, along = remap[T], P[used], J[used], W[used], part[used], pts[used, 6], along[used]
    N = vertex_normals(P, T)
    # relief: what 20 steps of plain smoothing take away along the normal, less its own slow part (the shrinking of the whole hand)
    L = taubin(P, T, 20, .5, -1e-9)
    NS = vertex_normals(L, T)
    r = ((P - L) * NS).sum(1)
    r -= taubin(r[:, None], T, 40, .5, -1e-9)[:, 0]
    S = P - NS * r[:, None]
    relief = r
    # the back of the hand and the forearm: a palm normal from the hand bone (the side away from the thumb's curl)
    palm = G0[0, :3, 2]
    dorsal = np.clip(.5 - 2.5 * (NS @ palm), 0, 1)
    dorsal = np.clip(dorsal * 1.3, 0, 1)
    print(f'full: {len(P)} points, {len(T)} triangles; relief half / 90 % {np.percentile(abs(relief), 50) * 1000:.2f} / '
          f'{np.percentile(abs(relief), 90) * 1000:.2f} mm')
    kit = dict(full_smooth=S.astype(np.float32), full_relief=relief.astype(np.float32), full_dorsal=dorsal.astype(np.float16),
               full_tris=T.astype(np.int32), full_joints=J.astype(np.uint8), full_weights=W.astype(np.float16),
               full_nail=(mat >= 2), full_ao=np.clip(mat - np.floor(mat), .5, 1).astype(np.float16), full_part=part.astype(np.uint8),
               bone_rest=G0.astype(np.float32), bone_names=np.array(hx.NAMES), bone_parent=np.array(hx.PARENT))
    tree = cKDTree(P)
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / 'full.glb'
        write_plain_glb(src, P, T)
        for lod in LODS:
            dst = Path(td) / f'lod{lod}.glb'
            if lod:
                subprocess.run([o.gltfpack, '-i', str(src), '-o', str(dst), '-si', f'{lod / len(T):.5f}', '-noq', '-kn'], check=True, capture_output=True)
            LP, LT = read_plain_glb(dst if lod else src)
            d, vid = tree.query(LP)
            assert d.max() < 1e-7, f'gltfpack moved points ({d.max()})'
            LT = vid[LT]
            LT = LT[(LT[:, 0] != LT[:, 1]) & (LT[:, 1] != LT[:, 2]) & (LT[:, 0] != LT[:, 2])]
            cv, uv, ct = charts(P, LT, part)
            lod = lod or 'full'
            kit[f'lod{lod}_vid'], kit[f'lod{lod}_uv'], kit[f'lod{lod}_tris'] = cv.astype(np.int32), uv, ct.astype(np.int32)
            print(f'lod {lod}: {len(LT)} triangles, {len(np.unique(LT))} points, {len(cv)} with UV seams')
    # the 8 movements: each finger bone's turn relative to its parent, the first ones relative to the hand
    clips = np.zeros((len(hx.ACTIONS), 96, 15, 3, 3), np.float32)
    for a in range(len(hx.ACTIONS)):
        pb = (work / f'poses-v6-a{a + 1}.bin').read_bytes()
        po = 0
        for t in range(96):
            b, ob, po = hx.read_pose(pb, po)
            g = hx.bones(b, ob)
            for k in range(1, 16):
                clips[a, t, k - 1] = g[hx.PARENT[k], :3, :3].T @ g[k, :3, :3]
    kit['clip_names'] = np.array(hx.ACTIONS)
    kit['clip_local'] = clips
    np.savez_compressed(o.out, **kit)
    print(o.out, f'{Path(o.out).stat().st_size / 1e6:.1f} MB')


if __name__ == '__main__':
    main()
