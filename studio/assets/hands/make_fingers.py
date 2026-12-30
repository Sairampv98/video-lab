"""The kit hands of other numbers of fingers (batch 79), made once from hand_kit.npz: whole fingers left out or doubled, with a clean palm.

    python -I make_fingers.py [--gltfpack PATH]      writes hand_kit_f3.npz, hand_kit_f4.npz and hand_kit_f6.npz beside this script

Fingers are counted with the thumb, as people count them:
  4  thumb, index, middle, little: the ring finger is left out and the little finger moves into its place; the palm narrows
  3  thumb, index, middle: ring and little finger are left out; the palm narrows to the middle finger
  6  a sixth finger beside the little one (bones extra_01_r .. extra_03_r): the hand widens between ring and little finger, the
     little finger moves out, and a copy of it (1.02 of its size) grows where it was
How: the left-out finger's skin is taken away from where it starts (the points its own bones carry), the hole is closed with a cap,
and the cap and the skin round it are faired (the smoothest surface that meets the rest); then the palm is narrowed or widened
across, most at the knuckles and less towards the wrist, while the fingers beyond move as they are. A sixth finger's base is
closed and set 4 mm into the widened palm (the copy and the palm overlap there, so no seam shows). The relief (tendons, creases) fades out over the faired skin. Every bone name stays:
a left-out finger keeps its bones (listed in "missing", without skin; hand_mesh.py leaves them out of the movements).
The smaller meshes are made again with gltfpack, with UVs in charts as make_kit.py makes them.
"""
import argparse, sys, tempfile
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'tools')]
import make_kit as MK  # noqa: E402

CHAIN = {f: [f'{f}_0{i}_r' for i in (1, 2, 3)] for f in ('thumb', 'index', 'middle', 'ring', 'pinky')}


def smooth(x0, x1, x):
    t = np.clip((x - x0) / (x1 - x0), 0, 1)
    return t * t * (3 - 2 * t)


def frame(y, x):
    y = y / np.linalg.norm(y)
    x = x - y * (x @ y)
    x /= np.linalg.norm(x)
    return np.stack([x, y, np.cross(x, y)], 1)


def boundary_loops(T):
    """the loops of edges that only one triangle uses, each in the direction its triangle runs (a point where two loops touch is
    passed through once by each)"""
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    have = {(a, b) for a, b in e}
    out = {}
    for a, b in e:
        if (b, a) not in have:
            out.setdefault(a, []).append(b)
    loops = []
    while out:
        s = next(iter(out))
        loop, v = [], s
        while v in out:
            loop.append(v)
            nx = out[v].pop()
            if not out[v]:
                del out[v]
            v = nx
            if v == s:
                break
        loops.append(np.array(loop))
    return loops


def laplacian(T, n):
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    e = np.unique(np.sort(e, 1), axis=0)
    A = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr()
    d = np.asarray(A.sum(1)).ravel()
    return (diags(d) - A).tocsr()


def fair(P, T, free):
    """the free points moved to the smoothest surface (bi-harmonic) that meets the others"""
    n = len(P)
    L = laplacian(T, n)
    L2 = (L @ L).tocsr()
    fi, fx = np.flatnonzero(free), np.flatnonzero(~free)
    A = L2[fi][:, fi].tocsc()
    out = P.copy()
    for k in range(3):
        b = -L2[fi][:, fx] @ P[fx, k]
        out[fi, k] = spsolve(A, b)
    return out


class Hand:
    def __init__(self, K):
        self.S = K['full_smooth'].astype(float)
        self.r = K['full_relief'].astype(float)
        self.T = K['full_tris'].astype(np.int64)
        self.names = list(K['bone_names'])
        self.parent = list(K['bone_parent'])
        self.AB = K['bone_rest'].astype(float)
        n = len(self.S)
        self.F = np.zeros((n, len(self.names)))
        np.put_along_axis(self.F, K['full_joints'].astype(int), K['full_weights'].astype(float), 1)
        self.F /= self.F.sum(1, keepdims=True)
        self.dorsal = K['full_dorsal'].astype(float)
        self.nail = K['full_nail'].astype(bool)
        self.ao = K['full_ao'].astype(float)
        self.part = K['full_part'].astype(int)
        self.clips = K['clip_local'].astype(float)
        self.clip_names = K['clip_names']
        self.missing = []
        self.cap = np.zeros(n, bool)                       # the caps' middle points
        o = self.AB[:, :3, 3]
        self.h = o[0]
        self.X = frame(o[self.idx('middle_01_r')] - self.h, o[self.idx('pinky_01_r')] - o[self.idx('index_01_r')])

    def idx(self, n):
        return self.names.index(n)

    def lat(self, P):
        return (P - self.h) @ self.X[:, 0]

    def along(self, P):
        return (P - self.h) @ self.X[:, 1]

    def keep(self, mask):
        """keep the points of mask and the triangles among them"""
        T = self.T[mask[self.T].all(1)]
        re = -np.ones(len(mask), int)
        re[mask] = np.arange(mask.sum())
        self.T = re[T]
        for a in ('S', 'r', 'F', 'dorsal', 'nail', 'ao', 'part', 'cap'):
            setattr(self, a, getattr(self, a)[mask])

    def add_points(self, P, F, part=0):
        k = len(P)
        self.S = np.r_[self.S, P]
        self.r = np.r_[self.r, np.zeros(k)]
        self.F = np.r_[self.F, F]
        self.dorsal = np.r_[self.dorsal, self.dorsal[cKDTree(self.S[:-k]).query(P)[1]]]
        self.nail = np.r_[self.nail, np.zeros(k, bool)]
        self.ao = np.r_[self.ao, np.ones(k)]
        self.part = np.r_[self.part, np.full(k, part)]
        self.cap = np.r_[self.cap, np.zeros(k, bool)]
        return np.arange(len(self.S) - k, len(self.S))

    def leave_out(self, finger):
        """take the finger's skin away and close the hole with a cap; returns the cap's points"""
        ids = [self.idx(b) for b in CHAIN[finger]]
        old_loops = set()
        self.keep(~(np.isin(self.part, ids) & (self.along(self.S) > 0)))       # its own skin, not stray points near the wrist
        from scipy.sparse.csgraph import connected_components
        e = np.concatenate([self.T[:, [0, 1]], self.T[:, [1, 2]]])
        _, comp = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(self.S),) * 2), directed=False)
        used = np.zeros(len(self.S), bool)
        used[self.T.ravel()] = True
        big = np.bincount(comp[used]).argmax()
        self.keep(used & (comp == big))                    # bits of its skin owned by other bones go with it
        # what its bones carried of the skin that stays (the web) is carried by the hand now
        self.F[:, 0] += self.F[:, ids].sum(1)
        self.F[:, ids] = 0
        new = [l for l in boundary_loops(self.T) if len(l) > 8 and self.along(self.S[l]).mean() > 0]   # not the wrist's cut
        caps = []
        for loop in new:
            c = self.S[loop].mean(0)
            hand = np.zeros((1, len(self.names)))
            hand[0, 0] = 1
            ci = self.add_points(c[None], hand)[0]
            self.cap[ci] = True
            self.T = np.r_[self.T, np.c_[np.roll(loop, -1), loop, np.full(len(loop), ci)]]
            caps.append(ci)
        self.missing += CHAIN[finger]
        return np.array(caps)

    def squeeze(self, xs, ys, carry, wrist_share=.45):
        """across the hand, the lateral places xs go to ys (piecewise straight between them; before the first nothing moves, after
        the last all move as the last), fully at the knuckles and by wrist_share at the wrist; every finger moves as it is, by
        what its first knuckle moves (carry: the fingers that are meant to move)"""
        def f(x):
            return np.where(x <= xs[0], x, np.where(x >= xs[-1], x - xs[-1] + ys[-1], np.interp(x, xs, ys)))
        a = smooth(-.01, .05, self.along(self.S))
        share = wrist_share + (1 - wrist_share) * a
        x = self.lat(self.S)
        dx = (f(x) - x) * share
        o = self.AB[:, :3, 3]
        for fg in [f for f in CHAIN if CHAIN[f][0] not in self.missing]:   # every finger moves as it is, by its knuckle
            ids = [self.idx(b) for b in CHAIN[fg]]
            k0 = o[ids[0]]
            d = float(f(self.lat(k0[None]))[0] - self.lat(k0[None])[0])
            w = self.F[:, ids].sum(1)
            dx = dx * (1 - w) + d * w
            for i in ids:
                self.AB[i][:3, 3] += self.X[:, 0] * d
        self.S = self.S + dx[:, None] * self.X[:, 0]

    def fair_round(self, centres, radius):
        """fair the skin within radius of the centres; the relief fades out over it"""
        d = np.min([np.linalg.norm(self.S - c, axis=1) for c in centres], 0)
        free = d < radius
        self.S = fair(self.S, self.T, free)
        self.r *= smooth(radius * .6, radius * 1.4, d)
        return free.sum()

    def kit(self, gltfpack):
        n = len(self.S)
        J = np.argsort(-self.F, 1)[:, :4]
        W = np.take_along_axis(self.F, J, 1)
        W /= W.sum(1, keepdims=True)
        N = MK.vertex_normals(self.S, self.T)
        kit = dict(full_smooth=self.S.astype(np.float32), full_relief=self.r.astype(np.float32), full_dorsal=self.dorsal.astype(np.float16),
                   full_tris=self.T.astype(np.int32), full_joints=J.astype(np.uint8), full_weights=W.astype(np.float16),
                   full_nail=self.nail, full_ao=self.ao.astype(np.float16), full_part=self.part.astype(np.uint8),
                   bone_rest=self.AB.astype(np.float32), bone_names=np.array(self.names), bone_parent=np.array(self.parent),
                   clip_names=self.clip_names, clip_local=self.clips.astype(np.float32), missing=np.array(self.missing, '<U11'))
        P = self.S + N * self.r[:, None]
        tree = cKDTree(P)
        import subprocess
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / 'full.glb'
            MK.write_plain_glb(src, P, self.T)
            for lod in MK.LODS:
                dst = Path(td) / f'lod{lod}.glb'
                if lod:
                    subprocess.run([gltfpack, '-i', str(src), '-o', str(dst), '-si', f'{lod / len(self.T):.5f}', '-noq', '-kn'], check=True,
                                   capture_output=True)
                LP, LT = MK.read_plain_glb(dst if lod else src)
                d, vid = tree.query(LP)
                assert d.max() < 1e-6, f'gltfpack moved points ({d.max()})'
                LT = vid[LT]
                LT = LT[(LT[:, 0] != LT[:, 1]) & (LT[:, 1] != LT[:, 2]) & (LT[:, 0] != LT[:, 2])]
                cv, uv, ct = MK.charts(P, LT, self.part)
                name = lod or 'full'
                kit[f'lod{name}_vid'], kit[f'lod{name}_uv'], kit[f'lod{name}_tris'] = cv.astype(np.int32), uv, ct.astype(np.int32)
        return kit


def four(K):
    """thumb, index, middle, little"""
    H = Hand(K)
    o = H.AB[:, :3, 3]
    xm, xr, xp = (H.lat(o[H.idx(f'{f}_01_r')][None])[0] for f in ('middle', 'ring', 'pinky'))
    edge = np.percentile(H.lat(H.S), 99.5)
    H.leave_out('ring')
    H.squeeze([xm, xp, edge], [xm, xr, edge - (xp - xr)], ['pinky'])
    H.fair_round(H.S[H.cap], .014)
    return H


def three(K):
    """thumb, index, middle"""
    H = Hand(K)
    o = H.AB[:, :3, 3]
    xi, xm = (H.lat(o[H.idx(f'{f}_01_r')][None])[0] for f in ('index', 'middle'))
    edge = np.percentile(H.lat(H.S), 99.5)
    H.leave_out('ring')
    H.leave_out('pinky')
    H.squeeze([xm, edge], [xm, xm + .7 * (xm - xi) + .009], [])
    H.fair_round(H.S[H.cap], .016)
    return H


def six(K):
    """a sixth finger beside the little one: the hand widens between ring and little finger, the little finger moves out, and a copy
    of it (1.02 of its size) grows where it was"""
    H = Hand(K)
    o = H.AB[:, :3, 3]
    ids = [H.idx(b) for b in CHAIN['pinky']]
    xr, xp = (H.lat(o[H.idx(f'{f}_01_r')][None])[0] for f in ('ring', 'pinky'))
    gap = xp - xr
    # the copy, taken before anything moves: the little finger's skin and its base ring
    fin = np.isin(H.part, ids) & (H.along(H.S) > 0)
    T0 = H.T
    inside = fin[T0].all(1)
    base = max(boundary_loops(T0[inside]), key=len)
    sub = np.unique(T0[inside])
    c0 = H.S[base].mean(0)
    scale = 1.02
    keep = dict(P=(H.S[sub] - c0) * scale + c0, F=H.F[sub].copy(), part=H.part[sub].copy(), nail=H.nail[sub].copy(), ao=H.ao[sub].copy(),
                r=H.r[sub] * scale, dorsal=H.dorsal[sub].copy(), tris=T0[inside], AB=H.AB[ids].copy())
    # the hand widens between ring and little finger; the little finger moves out by one finger's spacing
    H.squeeze([xr + .004, xp], [xr + .004, xp + gap], ['pinky'])
    # the copy goes where the little finger was, a little nearer the wrist (as the little finger is to the ring)
    move = H.X[:, 0] * (.5 * gap - (xp - xr) * .5 + .002) - H.X[:, 1] * .002
    nF = np.zeros((len(sub), len(H.names) + 3))
    nF[:, :len(H.names)] = keep['F']
    for k, i in enumerate(ids):
        nF[:, len(H.names) + k] = keep['F'][:, i]
        nF[:, i] = 0
    H.F = np.c_[H.F, np.zeros((len(H.F), 3))]
    for k, i in enumerate(ids):
        H.names.append(f'extra_0{k + 1}_r')
        H.parent.append(0 if k == 0 else len(H.names) - 2)
        M = keep['AB'][k].copy()
        M[:3, 3] = (M[:3, 3] - c0) * scale + c0 + move
        H.AB = np.r_[H.AB, M[None]]
    first = H.add_points(keep['P'] + move, nF, part=0)
    H.part[first], H.nail[first], H.ao[first] = keep['part'], keep['nail'], keep['ao']
    H.r[first], H.dorsal[first] = keep['r'], keep['dorsal']
    re = -np.ones(len(H.S), int)
    re[sub] = first
    H.T = np.r_[H.T, re[keep['tris']]]
    Lc = re[base]
    # its base is closed with a cap a little inside the palm, and set 4 mm into the widened palm, so that no seam shows: the copy
    # and the palm overlap there (a cut and a sewn ring gave two holes, back and front, that did not meet)
    axis = H.AB[len(H.names) - 3][:3, 1]
    cc = H.S[Lc].mean(0) - axis * .004
    hand = np.zeros((1, len(H.names)))
    hand[0, 0], hand[0, len(H.names) - 3] = .5, .5
    ci = H.add_points(cc[None], hand)[0]
    sub_new = np.r_[first, ci]
    tri = np.c_[np.roll(Lc, -1), Lc, np.full(len(Lc), ci)]
    n = np.cross(H.S[tri[:, 1]] - H.S[tri[:, 0]], H.S[tri[:, 2]] - H.S[tri[:, 0]])
    if (n @ -axis).mean() < 0:
        tri = tri[:, ::-1]
    H.T = np.r_[H.T, tri]
    H.S[sub_new] -= axis * .004
    H.clips = np.concatenate([H.clips, H.clips[:, :, [i - 1 for i in ids]]], 2)   # the copy curls as the little finger does
    return H


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--gltfpack', default=str(HERE.parents[2] / 'dl' / 'sheet3d_tests' / 'tools' / 'newbin' / 'gltfpack'))
    ap.add_argument('--only', choices=('3', '4', '6'))
    o = ap.parse_args()
    z = np.load(HERE / 'hand_kit.npz')
    K = {k: z[k] for k in z.files}
    for n, make in (('4', four), ('3', three), ('6', six)):
        if o.only and o.only != n:
            continue
        H = make(K)
        kit = H.kit(o.gltfpack)
        np.savez_compressed(HERE / f'hand_kit_f{n}.npz', **kit)
        print(f'f{n}: {len(H.S)} points, {len(H.T)} triangles, missing {H.missing}, bones {len(H.names)}, '
              f'{(HERE / f"hand_kit_f{n}.npz").stat().st_size / 1e6:.1f} MB')


if __name__ == '__main__':
    main()
