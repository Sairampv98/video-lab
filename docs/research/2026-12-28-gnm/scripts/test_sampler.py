import sys, time, numpy as np
sys.path.insert(0, sys.argv[1]); import gnmlite as G
from PIL import Image, ImageDraw
M, GNM, OUT = sys.argv[2], sys.argv[3], sys.argv[4]
def decoder(p):
    z = np.load(p); n = len(z['activations'])
    def f(x):
        for i in range(n):
            x = x @ z[f'kernel_{i}'] + z[f'bias_{i}']
            if z['activations'][i] == 'relu': x = np.maximum(x, 0)
        return x
    return f, int(z['latent_dim']), int(z['condition_dim'])
dec, L, C = decoder(f'{GNM}/gnm/shape/data/semantic_sampler/expression_decoder_model.npz')
H = G.Shape(f'{M}/gnm_head.npz'); hide = (H.groups['eye_exteriors'][H.tris] > .5).all(1); col = H.colours()
names = ['SURPRISE', 'DISGUST', 'SUCK', 'COMPRESS_FACE', 'STRETCH_FACE', 'HAPPY', 'SQUINT', 'PLATYSMA', 'BLOW', 'FUNNELER', 'SMILE_WIDE', 'CORNERS_DOWN', 'PUCKER', 'WINK_LEFT', 'WINK_RIGHT', 'MOUTH_LEFT', 'MOUTH_RIGHT', 'LIPS_ROLL_IN', 'SNARL', 'TONGUE_CENTER']
rng = np.random.default_rng(1); show = [0, 1, 5, 10, 11, 13, 18, 19]; ims = []
t = time.time()
for c in range(C):
    x = np.concatenate([rng.normal(size=(1, L)).astype(np.float32), np.eye(C, dtype=np.float32)[[c]]], 1); e = dec(x)[0]
    if c in show:
        im, _, _ = G.render(H.verts(None, e), H.tris, col, 260, hide=hide, fit=(np.array([0, 1.58, .02]) if False else None))
        ImageDraw.Draw(im).text((6, 6), names[c].lower(), fill=(0, 0, 0)); ims.append(im)
print('20 decodes + 8 renders', round(time.time() - t, 1), 's')
w, h = ims[0].size; s = Image.new('RGB', (w * 4, h * 2), 'white')
for i, im in enumerate(ims): s.paste(im, ((i % 4) * w, (i // 4) * h))
s.save(f'{OUT}/sampler_expressions.png')
t = time.time()
for _ in range(1000): dec(np.zeros((1, L + C), np.float32))
print('one decode ms', round((time.time() - t), 3))
