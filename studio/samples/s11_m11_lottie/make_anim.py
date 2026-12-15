"""Sample s11 (M11 Lottie): writes anim.json, a Lottie (Bodymovin) file, from plain Python and this sample's
timeline.json (word times), for e01-09 + e01-10: the flat dictionary opens, the voice's "before or after?", half the
book is thrown away, then again; then the BINARY SEARCH reveal with "bi- = two". lottie-web plays it (page.html).
Layers listed first draw on top.   python -I make_anim.py <timeline.json> <out.json>
"""
import json, sys
tl = json.load(open(sys.argv[1], encoding='utf-8')); E = tl['events']; FPS = 30; OP = round(tl['duration'] * FPS); W, H = 1920, 1080
F = lambda t: max(0, round(t * FPS))
def rgb(h): h = h.lstrip('#'); return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)] + [1]
INK, INK2, CREAM, PAPER, RED, AMBER, TEAL, BLUE, PURPLE, OUT = (rgb(c) for c in ('#1B1F2A', '#4A5262', '#FFFBF2', '#F7F3EA', '#EF4444', '#F5B731', '#2EC4B6', '#3B82F6', '#8B5CF6', '#C9C1B1'))
EASE = {'o': {'x': [0.33], 'y': [0]}, 'i': {'x': [0.2], 'y': [1]}}
OVER = {'o': {'x': [0.3], 'y': [0]}, 'i': {'x': [0.3], 'y': [1.5]}}
IN = {'o': {'x': [0.5], 'y': [0]}, 'i': {'x': [0.9], 'y': [0.6]}}
def fixed(v): return {'a': 0, 'k': v}
def keys(*kf, ease=EASE):
    kf = sorted(kf, key=lambda x: x[0]); out = []
    for n, (t, v) in enumerate(kf):
        k = {'t': t, 's': v if isinstance(v, list) else [v]}
        if n < len(kf) - 1: k.update(ease)
        out.append(k)
    return {'a': 1, 'k': out}
def ks(p=(0, 0), a=(0, 0), s=None, r=None, o=None):
    return {'o': o or fixed(100), 'r': r or fixed(0), 'p': p if isinstance(p, dict) else fixed([*p, 0]), 'a': fixed([*a, 0]), 's': s or fixed([100, 100, 100])}
def tr(): return {'ty': 'tr', 'p': fixed([0, 0]), 'a': fixed([0, 0]), 's': fixed([100, 100]), 'r': fixed(0), 'o': fixed(100)}
def fill(c): return {'ty': 'fl', 'c': fixed(c), 'o': fixed(100), 'r': 1}
def stroke(c, w): return {'ty': 'st', 'c': fixed(c), 'o': fixed(100), 'w': fixed(w), 'lc': 2, 'lj': 2}
def rect(w, h, r, x=0, y=0): return {'ty': 'rc', 'd': 1, 'p': fixed([x, y]), 's': fixed([w, h]), 'r': fixed(r)}
def path(pts, closed=False): return {'ty': 'sh', 'ks': {'a': 0, 'k': {'i': [[0, 0]] * len(pts), 'o': [[0, 0]] * len(pts), 'v': pts, 'c': closed}}}
def trim(e): return {'ty': 'tm', 's': fixed(0), 'e': e, 'o': fixed(0), 'm': 1}
def group(*items): return {'ty': 'gr', 'it': [*items, tr()]}
layers = []
def layer(nm, shapes=None, text=None, **k):
    L = {'ddd': 0, 'ind': len(layers) + 1, 'ty': 5 if text else 4, 'nm': nm, 'sr': 1, 'ks': ks(**k), 'ao': 0, 'ip': 0, 'op': OP, 'st': 0, 'bm': 0}
    if text: L['t'] = text
    else: L['shapes'] = shapes
    layers.append(L)
def text(s, size, color, font='Inter-ExtraBold', j=2):
    return {'d': {'k': [{'s': {'s': size, 'f': font, 't': s, 'j': j, 'tr': 0, 'lh': size * 1.2, 'ls': 0, 'fc': color[:3]}, 't': 0}]}, 'p': {}, 'm': {'g': 1, 'a': fixed([0, 0])}, 'a': []}
def fade(a, b=None, d=0.3, d2=0.3):
    k = [(F(a - d), 0), (F(a), 100)]
    if b is not None: k += [(F(b - d2), 100), (F(b), 0)]
    return keys(*k)
def lines(n, w, x0, y0, gap=34):   # text lines printed on a page
    return [group(rect(w * (0.95 if i % 4 else 0.6), 8, 4, x0 + (w * (0.95 if i % 4 else 0.6)) / 2 - w / 2, y0 + i * gap), fill(OUT)) for i in range(n)]
e = lambda k: E[k]
SPINE, CY, PW, PH = 960, 560, 360, 470
tB = e('name') - 0.6                                         # part B starts: the book clears
# ---------- part B (on top)
layer('two underline', [group(path([[-70, 0], [70, 0]]), stroke(AMBER, 10), trim(keys((F(e('two')), 0), (F(e('two') + 0.4), 100))))], p=(1046, 806))
layer('bi- = two', text=text('bi-  =  two', 64, INK, 'Inter-ExtraBold'), p=(960, 780), o=fade(e('binary2') + 0.1))
layer('split L', [group(rect(380, 70, 14, -190, 0), fill(BLUE))], p=keys((F(e('splits')), [960, 930, 0]), (F(e('splits') + 0.5), [880, 930, 0]), ease=OVER), o=fade(e('binary2') + 0.5))
layer('split R', [group(rect(380, 70, 14, 190, 0), fill(RED))], p=keys((F(e('splits')), [960, 930, 0]), (F(e('splits') + 0.5), [1040, 930, 0]), ease=OVER), o=fade(e('binary2') + 0.5))
layer('title', text=text('BINARY SEARCH', 150, INK), p=(960, 560),
      s=keys((F(e('binary') - 0.2), [70, 70, 100]), (F(e('binary') + 0.4), [100, 100, 100]), ease=OVER), o=fade(e('binary') + 0.05, d=0.25))
layer('title bar', [group(path([[-560, 0], [560, 0]]), stroke(AMBER, 26), trim(keys((F(e('binary') + 0.1), 0), (F(e('binary') + 0.6), 100))))], p=(960, 600), o=fade(e('binary') + 0.1, d=0.05))
layer('kicker', text=text('this idea has a name', 46, INK2, 'Inter-Bold'), p=(960, 380), o=fade(e('name') - 0.1))
# ---------- part A
layer('after txt', text=text('after →', 44, CREAM), p=(1290, 271), o=fade(e('after'), tB))
layer('after chip', [group(rect(250, 84, 42), fill(TEAL)), ], p=(1290, 255), o=keys((F(e('after') - 0.2), 0), (F(e('after')), 100), (F(tB - 0.3), 100), (F(tB), 0)),
      s=keys((F(e('after') - 0.2), [60, 60, 100]), (F(e('after') + 0.3), [100, 100, 100]), ease=OVER))
layer('before txt', text=text('← before', 44, INK2), p=(630, 271), o=fade(e('before'), e('after') + 0.6))
layer('before chip', [group(rect(270, 84, 42), stroke(INK2, 5), fill(PAPER))], p=(630, 255), o=fade(e('before'), e('after') + 0.6))
layer('quokka txt', text=text('quokka', 52, INK), p=keys((F(e('quokka') - 0.3), [960, 128, 0]), (F(e('quokka') + 0.2), [960, 158, 0]), ease=OVER), o=fade(e('quokka'), tB))
layer('quokka card', [group(rect(300, 90, 16), fill(CREAM), stroke(INK, 5))], p=keys((F(e('quokka') - 0.3), [960, 110, 0]), (F(e('quokka') + 0.2), [960, 140, 0]), ease=OVER),
      o=keys((F(e('quokka') - 0.3), 0), (F(e('quokka')), 100), (F(tB - 0.3), 100), (F(tB), 0)))
layer('middle pin', [group(path([[-26, -40], [26, -40], [0, 0]], True), fill(AMBER), stroke(INK, 4))],
      p=keys((F(e('middle') - 0.3), [SPINE, 240, 0]), (F(e('middle') + 0.2), [SPINE, 318, 0]), ease=OVER), o=fade(e('middle'), e('threw') + 0.2))
# second throw ("again"): the left half of the right page
ag = e('again')
# inside a layer the first shape is on top too: print lines and marks first, the page sheet last
layer('right page L', [*lines(12, PW / 2 - 40, PW / 4, -PH / 2 + 50), group(rect(PW / 2, PH, 6, PW / 4, 0), fill(CREAM), stroke(INK, 5))],
      p=keys((F(ag), [SPINE, CY, 0]), (F(ag + 0.7), [SPINE - 380, CY + 220, 0]), ease=IN), r=keys((F(ag), 0), (F(ag + 0.7), -25), ease=IN),
      o=keys((F(e('opened')), 100), (F(ag + 0.4), 100), (F(ag + 0.7), 0)))
layer('right page R', [group(rect(PW / 2 - 20, 46, 8, PW * 3 / 4, 60), fill(AMBER)), *lines(12, PW / 2 - 40, PW * 3 / 4, -PH / 2 + 50),
                       group(rect(PW / 2, PH, 6, PW * 3 / 4, 0), fill(CREAM), stroke(INK, 5))],
      p=fixed([SPINE, CY, 0]) if False else (SPINE, CY), o=keys((F(tB - 0.4), 100), (F(tB), 0)),
      s=keys((F(ag + 0.6), [100, 100, 100]), (F(ag + 1.0), [104, 104, 100]), ease=OVER))
# first throw ("threw half the book away"): the left page and the opened cover fly off left
th = e('threw')
fly = dict(p=keys((F(th), [SPINE, CY, 0]), (F(th + 0.8), [SPINE - 900, CY + 300, 0]), ease=IN), r=keys((F(th), 0), (F(th + 0.8), -40), ease=IN))
layer('left page', [*lines(12, PW - 60, -PW / 2, -PH / 2 + 50), group(rect(PW, PH, 6, -PW / 2, 0), fill(CREAM), stroke(INK, 5))],
      o=keys((F(e('opened') + 0.25), 0), (F(e('opened') + 0.3), 100), (F(th + 0.5), 100), (F(th + 0.8), 0)), **fly)
op = e('opened')
layer('cover', [group(rect(200, 34, 6, PW / 2, -120), fill(AMBER)), group(rect(PW + 14, PH + 14, 12, PW / 2, 0), fill(RED), stroke(INK, 6))],
      p=keys((F(th), [SPINE, CY, 0]), (F(th + 0.8), [SPINE - 900, CY + 300, 0]), ease=IN), r=keys((F(th), 0), (F(th + 0.8), -40), ease=IN),
      s=keys((F(op - 0.1), [100, 100, 100]), (F(op + 0.5), [-100, 100, 100])), o=keys((0, 0), (F(0.4), 100), (F(th + 0.5), 100), (F(th + 0.8), 0)))
layer('headline', text=text('what your hands did', 64, INK), p=(960, 150), o=fade(e('hands') - 0.1, e('quokka') - 0.4))
layer('paper', [group(rect(W, H, 0, W / 2, H / 2), fill(PAPER))])
# the closed cover must sit above the right page; once flipped, the left page sits above the cover
names = [L['nm'] for L in layers]
for nm in ('right page L', 'right page R'):
    L = layers.pop(names.index(nm)); names.remove(nm); i = names.index('cover') + 1; layers.insert(i, L); names.insert(i, nm)
for i, L in enumerate(layers): L['ind'] = i + 1
doc = {'v': '5.7.4', 'fr': FPS, 'ip': 0, 'op': OP, 'w': W, 'h': H, 'nm': 's11 binary search reveal', 'ddd': 0, 'assets': [],
       'fonts': {'list': [{'fName': 'Inter-ExtraBold', 'fFamily': 'Inter', 'fStyle': 'Bold', 'fWeight': '800', 'ascent': 72},
                          {'fName': 'Inter-Bold', 'fFamily': 'Inter', 'fStyle': 'Bold', 'fWeight': '700', 'ascent': 72}]}, 'layers': layers}
open(sys.argv[2], 'w', encoding='utf-8').write(json.dumps(doc, separators=(',', ':')))
print(f'wrote {sys.argv[2]}: {len(layers)} layers, {OP} frames')
