import sys, json, time, resource, numpy as np
from PIL import Image
sys.path.insert(0, sys.argv[1]); import gnmlite as G
from gnm.prediction.predictors import gmr
M, SET = sys.argv[2], sys.argv[3]
H = G.Shape(f'{M}/gnm_head.npz'); face = H.groups['hockey_mask'] > .5
def align(a, b):   # similarity transform of a onto b, then mean distance in mm
    ca, cb = a.mean(0), b.mean(0); A, B = a - ca, b - cb
    U, S, Vt = np.linalg.svd(A.T @ B); d = np.sign(np.linalg.det(U @ Vt)); D = np.diag([1, 1, d])
    R = U @ D @ Vt; s = (S * np.diag(D)).sum() / (A ** 2).sum()
    return 1000 * np.linalg.norm(s * A @ R + cb - b, axis=1).mean()
t = time.time(); m = gmr.GMRModel.from_custom_dir(f'{M}/gmr_head'); load = time.time() - t
out = []
for r in json.load(open(f'{SET}/set.json')):
    n = r['name']; img = np.asarray(Image.open(f'{SET}/{n}.png').convert('RGB')); gt = np.load(f'{SET}/{n}.npz')
    roi = m.roi_from_points(np.load(f'{SET}/../res/glr_small_{n}.npy')[:663])
    t = time.time(); p = m.predict_from_rois([img], [roi]); dt = time.time() - t
    idn, ex = np.asarray(p.identity)[0], np.asarray(p.expression)[0]
    vg, vp = gt['verts'], H.verts(idn, ex)
    full = align(vp[face], vg[face]); neutral_pred = H.verts(idn); neutral_gt = H.verts(gt['identity'])
    ident = align(neutral_pred[face], neutral_gt[face])
    de_gt, de_p = H.verts(None, gt['expression']) - H.T, H.verts(None, ex) - H.T
    expr = 1000 * np.linalg.norm((de_p - de_gt)[face], axis=1).mean(); expr_size = 1000 * np.linalg.norm(de_gt[face], axis=1).mean()
    mean_face = align(H.T[face], vg[face])
    out.append(dict(name=n, yaw=r['yaw'], expr=r['expr'], s=round(dt, 2), full_mm=float(full), identity_mm=float(ident), expression_mm=float(expr), expression_size_mm=float(expr_size),
                    mean_head_mm=float(mean_face)))
    np.savez(f'{SET}/../res/gmr_{n}.npz', identity=idn, expression=ex, rotations=np.asarray(p.rotations)[0], translation=np.asarray(p.translation)[0])
    print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in out[-1].items()}, flush=True)
json.dump(dict(load_s=load, peak_rss_MB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, per_picture=out), open(f'{SET}/../res/gmr.json', 'w'), indent=1)
for k in ('s', 'full_mm', 'identity_mm', 'expression_mm', 'expression_size_mm', 'mean_head_mm'):
    print(k, round(float(np.mean([o[k] for o in out])), 2))
print('load', round(load, 1), 'peak MB', round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024))
