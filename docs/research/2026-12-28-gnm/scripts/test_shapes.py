import sys, time, json, numpy as np
sys.path.insert(0, sys.argv[1]); import gnmlite as G
from PIL import Image
M, OUT = sys.argv[2], sys.argv[3]
res = {}
def hide_for(S):
    w = S.groups.get('eye_exteriors'); return (w[S.tris] > .5).all(1) if w is not None else None
def sheet(ims, path, cols=4):
    w, h = ims[0].size; rows = (len(ims) + cols - 1) // cols
    s = Image.new('RGB', (w * cols, h * rows), 'white')
    for i, im in enumerate(ims): s.paste(im, ((i % cols) * w, (i // cols) * h))
    s.save(path)
rng = np.random.default_rng(7)
# 1 GNM head: made-up identities
t = time.time(); H = G.Shape(f'{M}/gnm_head.npz'); res['head_load_s'] = time.time() - t
hide = hide_for(H); col = H.colours(); ims = []; ts = []
for k in range(4):
    idn = np.zeros(len(H.idn), np.float32); idn[:] = rng.standard_normal(len(idn)) * .9
    t = time.time(); v = H.verts(idn); ts.append(time.time() - t)
    for yaw in (0, .7):
        t2 = time.time(); im, _, _ = G.render(v, H.tris, col, 384, yaw=yaw, hide=hide); res.setdefault('render_s', []).append(time.time() - t2); ims.append(im)
res['head_eval_ms'] = 1000 * np.mean(ts)
sheet(ims, f'{OUT}/head_made_up.png')
# 2 OpenXR head: named expressions on the mean face
X = G.Shape(f'{M}/gnm_openxr_head.npz'); hide = hide_for(X); col = X.colours(); ims = []
for names in ([], ['jaw_drop'], ['lip_corner_puller_l', 'lip_corner_puller_r', 'cheek_raiser_l', 'cheek_raiser_r'], ['eyes_closed_l', 'eyes_closed_r'],
              ['brow_lowerer_l', 'brow_lowerer_r', 'lip_corner_depressor_l', 'lip_corner_depressor_r'], ['lip_pucker_l', 'lip_pucker_r'], ['jaw_drop', 'tongue_out'], ['inner_brow_raiser_l', 'inner_brow_raiser_r', 'upper_lid_raiser_l', 'upper_lid_raiser_r', 'jaw_drop']):
    e = np.zeros(len(X.exn), np.float32)
    for n in names: e[X.exn.index(n)] = 1.0
    im, _, _ = G.render(X.verts(None, e), X.tris, col, 320, hide=hide); ims.append(im)
sheet(ims, f'{OUT}/openxr_named_expressions.png')
print(json.dumps({k: (np.round(v, 3).tolist() if isinstance(v, (list, np.ndarray)) else round(v, 3)) for k, v in res.items()}))
