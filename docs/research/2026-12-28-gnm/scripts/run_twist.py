import sys, numpy as np
sys.path.insert(0, sys.argv[1]); import gnmlite as G
from gnm.shape import gnm_numpy
from PIL import Image
M, OUT = sys.argv[2], sys.argv[3]
g = gnm_numpy.GNM.from_custom_file(f'{M}/gnm_body.npz'); flat = g.without_helper_joints()
S = G.Shape(f'{M}/gnm_body.npz'); hide = (S.groups['eye_exteriors'][S.tris] > .5).all(1); col = S.colours()
J = list(g.joint_names); ix = J.index
JP = np.asarray(S.JT); e, h = JP[ix('left_elbow')], JP[ix('left_hand')]
ax = (h - e) / np.linalg.norm(h - e)
fa = np.nonzero(S.groups['left_forearm'] > .5)[0]; tpos = (S.T[fa] - e) @ ax / np.linalg.norm(h - e)
mid = fa[(tpos > .7) & (tpos < .9)]
def radius(v):
    p = v[mid] - e; return np.linalg.norm(p - np.outer(p @ ax, ax), axis=1).mean()
r0 = radius(S.T); ims = []
for ang in (0, 1.6, 2.6):
    r = np.zeros((len(J), 3), np.float32); r[ix('left_hand')] = [0, 0, ang]        # bone-aligned -z points along the bone
    for name, m in (('rig88', g), ('lbs64', flat)):
        v = np.asarray(m(rotations=r)); print(name, 'twist', round(np.degrees(ang)), 'deg: forearm radius', round(100 * radius(v) / r0, 1), '% of rest')
        if ang == 2.6:
            c = v[fa].mean(0); im, _, _ = G.render(v, S.tris, col, 320, fit=(c, .2), hide=hide, yaw=0, pitch=0); ims.append(im)
w, h_ = ims[0].size; s = Image.new('RGB', (w * 2, h_), 'white'); [s.paste(im, (i * w, 0)) for i, im in enumerate(ims)]; s.save(f'{OUT}/body_twist_rig_vs_plain.png')
