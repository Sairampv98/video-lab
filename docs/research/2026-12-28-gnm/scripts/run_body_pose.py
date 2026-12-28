import sys, time, json, numpy as np
sys.path.insert(0, sys.argv[1]); import gnmlite as G
from gnm.shape import gnm_numpy
from PIL import Image
M, OUT = sys.argv[2], sys.argv[3]
t = time.time(); g = gnm_numpy.GNM.from_custom_file(f'{M}/gnm_body.npz'); load = time.time() - t
S = G.Shape(f'{M}/gnm_body.npz'); hide = (S.groups['eye_exteriors'][S.tris] > .5).all(1); col = S.colours()
J = list(g.joint_names); ix = J.index
def pose(t):
    r = np.zeros((len(J), 3), np.float32)        # world-aligned axis-angle, then converted
    s = np.sin(t)
    for side, sg in (('left', 1), ('right', -1)):
        r[ix(f'{side}_shoulder')] = [0, 0, -sg * .15]; r[ix(f'{side}_arm')] = [.45 * s * sg * -1, 0, -sg * .95]
        r[ix(f'{side}_elbow')] = [-.5 - .25 * (1 + s * sg), 0, 0]
        r[ix(f'{side}_leg')] = [-.45 * s * sg, 0, 0]; r[ix(f'{side}_knee')] = [.15 + .5 * max(0, s * sg), 0, 0]
    r[ix('spine_2')] = [.05, .12 * s, 0]; r[ix('head')] = [0, -.1 * s, 0]
    return g.world_aligned_to_bone_aligned_rotations(r)
rng = np.random.default_rng(3); idn = np.zeros(g.identity_dim, np.float32)
names = list(g.identity_names); sk = [i for i, n in enumerate(names) if n.startswith('skel_')]
idn[sk] = rng.standard_normal(len(sk)) @ S.skel; idn[[i for i, n in enumerate(names) if n.startswith('body_')]] = rng.standard_normal(100) * 1.2
flat = g.without_helper_joints()
res = {}
for name, model in (('rig88', g), ('lbs64', flat)):
    t = time.time()
    for k in range(10): v = model(identity=idn, rotations=pose(k * .6))
    res[name + '_ms_per_frame'] = round(100 * (time.time() - t), 1)
ims = []
for k, tt in enumerate((0, 1.2, 2.4, 3.6)):
    v = g(identity=idn, rotations=pose(tt)); im, _, _ = G.render(np.asarray(v), S.tris, col, 360, hide=hide, fit=(np.array([0, .9, 0]), 1.0), yaw=.5); ims.append(im)
# candy-wrapper check: forearm twisted 120 degrees, with and without the twist rig
r = np.zeros((len(J), 3), np.float32); r[ix('left_hand')] = [0, 0, 0]
wr = np.zeros((len(J), 3), np.float32); wr[ix('left_arm')] = [0, 0, -.95]; wr[ix('right_arm')] = [0, 0, .95]
bw = g.world_aligned_to_bone_aligned_rotations(wr); bw[ix('left_hand')] = [2.1, 0, 0]          # bone-aligned x: along the bone, a twist
for model in (g, flat):
    v = np.asarray(model(identity=idn, rotations=bw)); c = v[S.groups['left_forearm'] > .5].mean(0)
    im, _, _ = G.render(v, S.tris, col, 360, hide=hide, fit=(c, .18)); ims.append(im)
w, h = ims[0].size; s = Image.new('RGB', (w * len(ims), h), 'white')
for i, im in enumerate(ims): s.paste(im, (i * w, 0))
s.save(f'{OUT}/body_posed_and_twist.png')
res['load_s'] = round(load, 2); print(json.dumps(res))
