"""Writes hash_machine.json, a Lottie (Bodymovin) animation for Episode 2, from plain Python: no After Effects.

A Lottie file is JSON: a list of layers; each layer has a transform (ks: anchor a, position p, scale s, rotation r,
opacity o) whose values are either fixed ({"a":0,"k":v}) or keyframed ({"a":1,"k":[{t, s, i, o}, ...]}), where
i/o are the bezier handles of the easing curve. Shape layers (ty 4) hold groups of shapes, fills, strokes and
repeaters; text layers (ty 5) hold text documents. lottie-web reads this and redraws any frame on request.

  python -I make_lottie.py [out.json]
"""
import json, sys

FPS, OP, W, H = 30, 210, 1920, 1080
def rgb(h): h = h.lstrip('#'); return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)] + [1]
INK, CREAM, HASH, LOW, FOUND, INK2 = (rgb(c) for c in ('#1B1F2A', '#FFFBF2', '#F97316', '#3B82F6', '#2EC4B6', '#4A5262'))
EASE = {'o': {'x': [0.33], 'y': [0]}, 'i': {'x': [0.2], 'y': [1]}}          # ease in-out, like cubic-bezier(.33,0,.2,1)
OVER = {'o': {'x': [0.3], 'y': [0]}, 'i': {'x': [0.3], 'y': [1.6]}}         # overshoot: y handle above 1

def fixed(v): return {'a': 0, 'k': v}
def keys(*kf, ease=EASE):
    """kf = (frame, value), ... -> animated property; values become lists."""
    out = []
    for n, (t, v) in enumerate(kf):
        k = {'t': t, 's': v if isinstance(v, list) else [v]}
        if n < len(kf) - 1: k.update(ease)
        out.append(k)
    return {'a': 1, 'k': out}
def ks(p=(0, 0), a=(0, 0), s=None, r=None, o=None):
    return {'o': o or fixed(100), 'r': r or fixed(0), 'p': p if isinstance(p, dict) else fixed([*p, 0]),
            'a': fixed([*a, 0]), 's': s or fixed([100, 100, 100])}
def tr(): return {'ty': 'tr', 'p': fixed([0, 0]), 'a': fixed([0, 0]), 's': fixed([100, 100]), 'r': fixed(0), 'o': fixed(100)}
def fill(c): return {'ty': 'fl', 'c': fixed(c), 'o': fixed(100), 'r': 1}
def stroke(c, w): return {'ty': 'st', 'c': fixed(c), 'o': fixed(100), 'w': fixed(w), 'lc': 2, 'lj': 2}
def rect(w, h, r, x=0, y=0): return {'ty': 'rc', 'd': 1, 'p': fixed([x, y]), 's': fixed([w, h]), 'r': fixed(r)}
def ellipse(d, x=0, y=0): return {'ty': 'el', 'd': 1, 'p': fixed([x, y]), 's': fixed([d, d])}
def group(*items): return {'ty': 'gr', 'it': [*items, tr()]}
def repeater(n, deg): return {'ty': 'rp', 'c': fixed(n), 'o': fixed(0), 'm': 1,
    'tr': {'ty': 'tr', 'p': fixed([0, 0]), 'a': fixed([0, 0]), 's': fixed([100, 100]), 'r': fixed(deg), 'so': fixed(100), 'eo': fixed(100)}}
layers = []
def layer(nm, shapes=None, text=None, parent=None, **k):
    ind = len(layers) + 1
    L = {'ddd': 0, 'ind': ind, 'ty': 5 if text else 4, 'nm': nm, 'sr': 1, 'ks': ks(**k), 'ao': 0, 'ip': 0, 'op': OP, 'st': 0, 'bm': 0}
    if text: L['t'] = text
    else: L['shapes'] = shapes
    if parent: L['parent'] = parent
    layers.append(L); return ind
def text(s, size, color, font='Inter-ExtraBold'):
    return {'d': {'k': [{'s': {'s': size, 'f': font, 't': s, 'j': 2, 'tr': 0, 'lh': size * 1.2, 'ls': 0, 'fc': color[:3]}, 't': 0}]},
            'p': {}, 'm': {'g': 1, 'a': fixed([0, 0])}, 'a': []}
def gear(teeth, r):     # a disc, a hub hole, and `teeth` small blocks copied around the centre by a repeater
    tooth = group(rect(r * 0.42, r * 0.5, 6, 0, -r), fill(CREAM), stroke(INK, 6), repeater(teeth, 360 / teeth))
    return [tooth, group(ellipse(r * 2), fill(CREAM), stroke(INK, 6)), group(ellipse(r * 0.5), fill(HASH), stroke(INK, 6))]

# Layers are listed top first: a text layer must come BEFORE the shape it sits on, or the shape hides it.
# Text sits in its own layers so it stays crisp; a parented layer follows its parent's transform.
# Layer indices are assigned in order, so we reserve the parent index first and fill it after the child.
layer('tag text', text=text('RAVI', 48, CREAM), parent=2, p=(0, 17))
layer('tag', [group(rect(230, 96, 20), fill(LOW), stroke(INK, 7))],
      p=keys((0, [260, 470, 0]), (45, [770, 470, 0]), (60, [870, 470, 0])),
      s=keys((0, [100, 100, 100]), (45, [100, 100, 100]), (60, [0, 0, 100])))
layer('token text', text=text('0', 84, CREAM), parent=4, p=(0, 30))
layer('token', [group(ellipse(150), fill(FOUND), stroke(INK, 7))],
      p=keys((120, [1150, 560, 0]), (150, [1520, 560, 0])),
      s=keys((118, [0, 0, 100]), (140, [100, 100, 100]), ease=OVER))
layer('sum', text=text('R 18 + A 1 + V 22 + I 9 = 50', 40, INK2, 'Inter-Bold'), p=(960, 890),
      o=keys((60, 0), (75, 100)))
layer('mod', text=text('50 mod 10 = 0  ->  hook 0', 40, INK, 'Inter-Bold'), p=(960, 950), o=keys((95, 0), (110, 100)))
spin = lambda d: keys((0, 0), (OP, d), ease={'o': {'x': [0], 'y': [0]}, 'i': {'x': [1], 'y': [1]}})   # linear
layer('gear a', gear(10, 70), p=(905, 505), r=spin(360))
layer('gear b', gear(8, 52), p=(1030, 610), r=spin(-450))
layer('label', text=text('hash', 56, CREAM), p=(960, 380))
layer('machine', [group(rect(430, 430, 40), fill(HASH), stroke(INK, 10)),
                  group(rect(40, 140, 10, -215, -70), fill(INK)), group(rect(40, 140, 10, 215, 20), fill(INK))], p=(960, 540))
doc = {'v': '5.7.4', 'fr': FPS, 'ip': 0, 'op': OP, 'w': W, 'h': H, 'nm': 'hash machine', 'ddd': 0, 'assets': [],
       'fonts': {'list': [{'fName': 'Inter-ExtraBold', 'fFamily': 'Inter', 'fStyle': 'Bold', 'fWeight': '800', 'ascent': 72},
                          {'fName': 'Inter-Bold', 'fFamily': 'Inter', 'fStyle': 'Bold', 'ascent': 72}]},
       'layers': layers}
path = sys.argv[1] if len(sys.argv) > 1 else 'hash_machine.json'
open(path, 'w', encoding='utf-8').write(json.dumps(doc, separators=(',', ':')))
print(f'wrote {path}: {len(layers)} layers, {OP} frames at {FPS} fps')
