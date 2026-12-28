"""How close is the head that face-3d-skill rebuilt from our films to the made-up head we filmed? In mm.

    ~/.cache/face-3d/venv/bin/python -I face_measure.py TRUTH.npz PROJECT_DIR [--json OUT.json]

TRUTH.npz is what face_testhead.py wrote (for our GNM head: what gnm_testhead.py wrote, compared as surfaces, see gnm_mode); PROJECT_DIR is the skill's project after `build`. Both heads have ICT's topology (26,719 points),
so points can be compared one to one, and also as surfaces (nearest point, both ways).
1. The rebuilt head is moved onto the truth by one similarity over the front of the face (turn, shift, one scale). The scale it needed says
   how well the skill measured absolute size. Then the distances: front of the face, whole outer skin, the part we warped away from ICT.
2. The floor: the best that ICT's 100 identity shapes can do on the truth at all (least squares), the same way measured.
3. Each mood: rebuilt offsets from calm (turned and scaled the same way) against the true offsets, on the front of the face.
4. Eyes: centre and radius of the eyeballs.
"""
import argparse, json, os
import numpy as np
from scipy.spatial import cKDTree

FRONT, SKIN = slice(0, 6706), slice(0, 11248)
EYE_L, EYE_R = slice(21451, 23021), slice(23021, 24591)


def umeyama(A, B, scale=True):
    """s, R, t with s R A + t ~ B"""
    ma, mb = A.mean(0), B.mean(0)
    a, b = A - ma, B - mb
    U, S, Vt = np.linalg.svd(b.T @ a / len(A))
    d = np.sign(np.linalg.det(U @ Vt))
    D = np.diag([1, 1, d])
    R = U @ D @ Vt
    s = (S * np.diag(D)).sum() / (a ** 2).sum(1).mean() if scale else 1.0
    return s, R, mb - s * R @ ma


def stats(d):
    return [round(float(np.percentile(d, 50)), 2), round(float(np.percentile(d, 90)), 2), round(float(d.max()), 2)]


def surface(V, F, n=400000, seed=0):
    """points spread over the triangles, for nearest-surface distances"""
    T = V[F]
    area = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
    k = np.random.default_rng(seed).choice(len(F), n, p=area / area.sum())
    u, v = np.random.default_rng(seed + 1).random((2, n))
    flip = u + v > 1
    u[flip], v[flip] = 1 - u[flip], 1 - v[flip]
    t = T[k]
    return t[:, 0] + u[:, None] * (t[:, 1] - t[:, 0]) + v[:, None] * (t[:, 2] - t[:, 0])


def tris_of(ict, keep):
    f = ict['f'][ict['mat'] <= 1]
    tri = np.concatenate([f[:, [0, 1, 2]], f[f[:, 3] >= 0][:, [0, 2, 3]]])
    return tri[np.all(keep[tri], 1)]


def icp(src, dst_pts, iters=40, trim=.9):
    """similarity that lays src points onto a cloud of dst points (nearest neighbours, the closest 90 % each round)"""
    tree = cKDTree(dst_pts)
    s, R, t = 1.0, np.eye(3), np.zeros(3)
    for _ in range(iters):
        X = s * src @ R.T + t
        d, j = tree.query(X)
        keep = d <= np.quantile(d, trim)
        s, R, t = umeyama(src[keep], dst_pts[j[keep]])
    return s, R, t


def gnm_mode(o, T, ict, head):
    """truth is our GNM head (other points than ICT): compare as surfaces over the front of the face"""
    Vt, front, skin = T['V'], T['front'] & T['skin'], T['skin']
    Vr = head['V'].astype(float)
    eyes_t = (Vt[T['left_eye']].mean(0) + Vt[T['right_eye']].mean(0)) / 2
    eyes_r = (Vr[EYE_L].mean(0) + Vr[EYE_R].mean(0)) / 2
    k = np.linalg.norm(Vt[T['left_eye']].mean(0) - Vt[T['right_eye']].mean(0)) / np.linalg.norm(Vr[EYE_L].mean(0) - Vr[EYE_R].mean(0))
    V0 = (Vr - eyes_r) * k + eyes_t
    keep = np.zeros(len(Vr), bool)
    keep[FRONT] = True
    F = tris_of(ict, keep)
    tri_t = T['tri']
    tri_front = tri_t[np.all(front[tri_t], 1)]
    St = surface(Vt, tri_front, 300000)
    s, R, t = icp(V0[FRONT], St)
    s_all = s * k
    A = s * V0 @ R.T + t
    Sr = surface(A, F, 300000)
    # only the part of the rebuilt face that lies over the true front of the face counts in that direction
    near = cKDTree(St).query(Sr)[0] < 1.0
    out = dict(mode='GNM truth, surfaces', scale_needed=round(float(s_all), 4),
               surface_mm_half_90_max=dict(true_to_rebuilt=stats(cKDTree(Sr).query(St[::3])[0] * 10),
                                           rebuilt_to_true=stats(cKDTree(St).query(Sr[near][::3])[0] * 10)))
    ifront = np.where(front)[0]
    reg = {'nose': 'nose', 'lips': 'lips'}
    d_pts = cKDTree(Sr).query(Vt[ifront])[0] * 10
    out['true_front_points_mm_half_90'] = stats(d_pts)[:2]
    if 'lips' in T.files:
        out['lips_mm_half_90'] = stats(cKDTree(Sr).query(Vt[T['lips']])[0] * 10)[:2]
    # eyes
    out['eyes'] = {side: dict(centre_off_mm=round(float(np.linalg.norm(Vt[T[f'{side}_eye']].mean(0) - A[sl].mean(0)) * 10), 2))
                   for side, sl in (('left', EYE_L), ('right', EYE_R))}
    # moods: offsets at the nearest rebuilt point of each true front point
    names_t = [str(x) for x in T['names']]
    moods = {}
    mp = os.path.join(o.project, 'work', 'moods.npz')
    if os.path.exists(mp):
        M = np.load(mp)
        names_r = [str(x) for x in M['names']]
        src = [str(x) for x in M['source']] if 'source' in M.files else [''] * len(names_r)
        _, j = cKDTree(A[FRONT]).query(Vt[ifront])
        for kk, n in enumerate(names_r):
            if n not in names_t:
                continue
            Dt = T['D'][names_t.index(n)][ifront]
            Dr = s_all * M['D'][kk][FRONT][j] @ R.T
            moving = np.linalg.norm(Dt, axis=1) * 10 > .5
            if not moving.any():
                continue
            e = np.linalg.norm(Dr[moving] - Dt[moving], axis=1) * 10
            gain = float((Dr[moving] * Dt[moving]).sum() / (Dt[moving] ** 2).sum())
            moods[n] = dict(source=src[kk], moving_points=int(moving.sum()),
                            true_move_mm_90=round(float(np.percentile(np.linalg.norm(Dt[moving], axis=1) * 10, 90)), 1),
                            error_mm_half_90=stats(e)[:2], gain=round(gain, 2))
    out['moods'] = moods
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('truth')
    ap.add_argument('project')
    ap.add_argument('--ict', default=os.path.join(os.environ.get('FACE3D_CACHE') or os.path.expanduser('~/.cache/face-3d'), 'ict.npz'))
    ap.add_argument('--json')
    o = ap.parse_args()
    T = np.load(o.truth)
    ict = dict(np.load(o.ict))
    head = np.load(os.path.join(o.project, 'work', 'head.npz'))
    if 'front' in T.files:
        out = gnm_mode(o, T, ict, head)
        print(json.dumps(out, indent=1))
        if o.json:
            with open(o.json, 'w') as f:
                json.dump(out, f, indent=1)
        return
    Vt, warp = T['V'], T['warp']
    Vr = head['V'].astype(float)
    out = {}
    s, R, t = umeyama(Vr[FRONT], Vt[FRONT])
    A = s * Vr @ R.T + t
    out['scale_needed'] = round(float(s), 4)
    s1, R1, t1 = umeyama(Vr[FRONT], Vt[FRONT], scale=False)
    A1 = Vr @ R1.T + t1
    mm = lambda X, Y: np.linalg.norm(X - Y, axis=1) * 10
    warped = np.linalg.norm(warp, axis=1) * 10 > 1
    warped[11248:] = False
    out['points_mm_half_90_max'] = dict(front=stats(mm(A[FRONT], Vt[FRONT])), skin=stats(mm(A[SKIN], Vt[SKIN])),
                                        warped_part=stats(mm(A[warped], Vt[warped])),
                                        front_without_scale=stats(mm(A1[FRONT], Vt[FRONT])))
    keep = np.zeros(len(Vt), bool)
    keep[FRONT] = True
    F = tris_of(ict, keep)
    St, Sr = surface(Vt, F), surface(A, F)
    out['surface_mm_half_90_max'] = dict(rebuilt_to_true=stats(cKDTree(St).query(Sr[::4])[0] * 10),
                                         true_to_rebuilt=stats(cKDTree(Sr).query(St[::4])[0] * 10))
    # the floor: ICT's identity shapes fitted straight to the truth, by least squares on the outer skin
    I = ict['I'].astype(float)
    best = None
    G = ict['v'].astype(float)
    for _ in range(3):
        B = I[:, SKIN].reshape(len(I), -1).T
        if best is None:
            sb, Rb, tb = 1.0, np.eye(3), np.zeros(3)
        target = ((Vt[SKIN] - tb) @ Rb) / sb - G[SKIN]
        a = np.linalg.lstsq(B, target.ravel(), rcond=None)[0]
        best = G + np.einsum('k,kvc->vc', a, I)
        sb, Rb, tb = umeyama(best[FRONT], Vt[FRONT])
    Bf = sb * best @ Rb.T + tb
    out['ict_floor_points_mm'] = dict(front=stats(mm(Bf[FRONT], Vt[FRONT])), warped_part=stats(mm(Bf[warped], Vt[warped])))
    # moods
    names_t = [str(x) for x in T['names']]
    moods = {}
    mp = os.path.join(o.project, 'work', 'moods.npz')
    if os.path.exists(mp):
        M = np.load(mp)
        names_r = [str(x) for x in M['names']]
        src = [str(x) for x in M['source']] if 'source' in M.files else [''] * len(names_r)
        for k, n in enumerate(names_r):
            if n not in names_t:
                continue
            Dt = T['D'][names_t.index(n)][FRONT]
            Dr = s * M['D'][k][FRONT] @ R.T
            moving = np.linalg.norm(Dt, axis=1) * 10 > .5
            if not moving.any():
                continue
            e = np.linalg.norm(Dr[moving] - Dt[moving], axis=1) * 10
            gain = float((Dr[moving] * Dt[moving]).sum() / (Dt[moving] ** 2).sum())
            moods[n] = dict(source=src[k], moving_points=int(moving.sum()), true_move_mm_90=round(float(np.percentile(np.linalg.norm(Dt[moving], axis=1) * 10, 90)), 1),
                            error_mm_half_90=stats(e)[:2], gain=round(gain, 2))
    out['moods'] = moods
    # eyes
    eyes = {}
    for side, sl in (('L', EYE_L), ('R', EYE_R)):
        ct = Vt[sl].mean(0)
        cr = A[sl].mean(0)
        eyes[side] = dict(centre_off_mm=round(float(np.linalg.norm(ct - cr) * 10), 2))
    if 'eye_r' in head.files:
        eyes['rebuilt_radius_mm'] = [round(float(x) * 10 * s, 2) for x in np.ravel(head['eye_r'])]
    out['eyes'] = eyes
    print(json.dumps(out, indent=1))
    if o.json:
        with open(o.json, 'w') as f:
            json.dump(out, f, indent=1)


if __name__ == '__main__':
    main()
