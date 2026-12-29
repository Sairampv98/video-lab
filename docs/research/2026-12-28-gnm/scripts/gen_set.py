"""made-up heads with known answers: identity, expression, yaw, and where each landmark vertex falls in the picture"""
import sys, json, numpy as np
sys.path.insert(0, sys.argv[1]); import gnmlite as G
M, GNM, OUT = sys.argv[2], sys.argv[3], sys.argv[4]
H = G.Shape(f'{M}/gnm_head.npz'); hide = (H.groups['eye_exteriors'][H.tris] > .5).all(1); col = H.colours()
lm = np.array(json.load(open(f'{M}/glr_head_small/metadata.json'))['signatures'][0]['tasks'][0]['landmarks']['landmark_indices'])
z = np.load(f'{GNM}/gnm/shape/data/semantic_sampler/expression_decoder_model.npz')
def dec(x):
    for i in range(len(z['activations'])):
        x = x @ z[f'kernel_{i}'] + z[f'bias_{i}']
        if z['activations'][i] == 'relu': x = np.maximum(x, 0)
    return x
CLS = {'neutral': None, 'happy': 5, 'surprise': 0, 'wink_left': 13, 'snarl': 18, 'smile_wide': 10, 'corners_down': 11, 'pucker': 12}
rng = np.random.default_rng(11); recs = []
heads = [i for i, n in enumerate(H.idn) if n.startswith('head_')]
for k in range(8):
    idn = np.zeros(len(H.idn), np.float32); idn[heads] = rng.standard_normal(len(heads)) * .9
    cname = list(CLS)[k]; e = np.zeros(383, np.float32)
    if CLS[cname] is not None: e = dec(np.concatenate([rng.normal(size=(1, 64)), np.eye(20)[[CLS[cname]]]], 1).astype(np.float32))[0]
    v = H.verts(idn, e)
    c = v[lm[:663]].mean(0)
    for yaw in (0, 30, 60):
        im, (x, y, zz), zb = G.render(v, H.tris, col, 512, yaw=np.radians(yaw), fit=(c, .17), hide=hide, focal=5.0)
        xi, yi = np.clip(x.astype(int), 0, 511), np.clip(y.astype(int), 0, 511)
        vis = zz >= zb[yi, xi] - 2e-3
        name = f'h{k}_{cname}_y{yaw}'; im.save(f'{OUT}/{name}.png')
        recs.append(dict(name=name, k=k, expr=cname, yaw=yaw))
        np.savez(f'{OUT}/{name}.npz', identity=idn, expression=e, verts=v, xy=np.stack([x, y], 1)[lm].astype(np.float32), visible=vis[lm])
json.dump(recs, open(f'{OUT}/set.json', 'w'), indent=0)
print(len(recs), 'pictures')
