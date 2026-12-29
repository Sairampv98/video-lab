import sys, time, json, numpy as np
sys.path.insert(0, sys.argv[1]); import gnmlite as G
from PIL import Image
M, OUT = sys.argv[2], sys.argv[3]
t = time.time(); B = G.Shape(f'{M}/gnm_body.npz'); load = time.time() - t
hide = (B.groups['eye_exteriors'][B.tris] > .5).all(1); col = B.colours()
idx = {r: [i for i, n in enumerate(B.idn) if n.startswith(r + '_')] for r in ('skel', 'body', 'face', 'teeth', 'hand', 'eyes')}
print({k: len(v) for k, v in idx.items()})
rng = np.random.default_rng(3); ims = []; heights = []; evs = []
for k in range(6):
    idn = np.zeros(len(B.idn), np.float32)
    if k:
        idn[idx['skel']] = rng.standard_normal(len(idx['skel'])) @ B.skel * 1.5
        for r in ('body', 'face', 'hand'): idn[idx[r]] = rng.standard_normal(len(idx[r])) * 1.2
    t = time.time(); v = B.verts(idn); evs.append(time.time() - t)
    heights.append(float(v[:, 1].max() - v[:, 1].min()))
    im, _, _ = G.render(v, B.tris, col, 420, hide=hide, fit=(np.array([0, .95, 0]), 1.05)); ims.append(im)
w, h = ims[0].size; s = Image.new('RGB', (w * 6, h), 'white')
for i, im in enumerate(ims): s.paste(im, (i * w, 0))
s.save(f'{OUT}/body_made_up.png')
J = B.joints(None); print('template joints y range', J[:, 1].min(), J[:, 1].max())
print(json.dumps({'load_s': round(load, 2), 'eval_ms': round(1000 * float(np.mean(evs[1:])), 1), 'heights_m': [round(x, 3) for x in heights]}))
