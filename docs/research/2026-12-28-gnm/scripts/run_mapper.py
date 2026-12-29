import sys, time, json, numpy as np
sys.path.insert(0, sys.argv[1]); import gnmlite as G
from gnm import gnm_specs
from gnm.shape.conversion.openxr.pca_to_openxr import expression_mapper
M, GNM = sys.argv[2], sys.argv[3]
t = time.time(); mp = expression_mapper.ExpressionMapper.from_path(f'{M}/gnm-expression-mapper-v4', gnm_version=gnm_specs.GNMMajorVersion.V4); load = time.time() - t
H, X = G.Shape(f'{M}/gnm_head.npz'), G.Shape(f'{M}/gnm_openxr_head.npz')
print('same template', float(np.abs(H.T - X.T).max()))
face = H.groups['hockey_mask'] > .5
z = np.load(f'{GNM}/gnm/shape/data/semantic_sampler/expression_decoder_model.npz')
def dec(x):
    for i in range(len(z['activations'])):
        x = x @ z[f'kernel_{i}'] + z[f'bias_{i}']
        if z['activations'][i] == 'relu': x = np.maximum(x, 0)
    return x
rng = np.random.default_rng(5); errs, sizes, ts, ls = [], [], [], []
names = list(mp.output_expression_names) if hasattr(mp, 'output_expression_names') else None
for c in range(20):
    for _ in range(5):
        e = dec(np.concatenate([rng.normal(size=(1, 64)), np.eye(20)[[c]]], 1).astype(np.float32))[0]
        t = time.time(); w = np.asarray(mp(e[None]))[0]; ts.append(time.time() - t)
        d_gt = np.tensordot(e, H.E, 1); d_x = np.tensordot(w, X.E, 1)
        # least squares on the OpenXR shapes, the way video-lab's gnm_fit does it today (unbounded, for comparison)
        A = X.E[:, face].reshape(len(X.E), -1).T; wl = np.clip(np.linalg.lstsq(A, d_gt[face].reshape(-1), rcond=None)[0], 0, 1)
        errs.append(1000 * np.linalg.norm((d_x - d_gt)[face], axis=1).mean()); ls.append(1000 * np.linalg.norm((np.tensordot(wl, X.E, 1) - d_gt)[face], axis=1).mean())
        sizes.append(1000 * np.linalg.norm(d_gt[face], axis=1).mean())
print(json.dumps(dict(load_s=round(load, 2), ms_per_call=round(1000 * float(np.median(ts)), 2), mapper_err_mm=round(float(np.mean(errs)), 3), lstsq_clip_err_mm=round(float(np.mean(ls)), 3),
                      expression_size_mm=round(float(np.mean(sizes)), 3), n=len(errs), outputs=len(w), range=[float(w.min()), float(w.max())])))
