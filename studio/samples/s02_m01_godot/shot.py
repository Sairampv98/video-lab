"""Sample s02 (M01 Godot 3D plate, stage look, HUD drawn by Godot): e01-13 "run it by hand", find 63 in four checks.
Pointers drop in and slide on the spoken words, ruled-out cells go grey, the checked cell goes amber, the found cell
teal with a spark ring; the state card (low / mid / high) and titles are Godot Labels on a CanvasLayer (--hud).

    python -I samples/s02_m01_godot/shot.py   -> shots.json + hud.json next to this file
"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; STUDIO = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
from godot_shot import Shot  # noqa: E402
tl = json.loads((HERE / 'timeline.json').read_text(encoding='utf-8')); E = tl['events']; END = tl['duration']
# the 3D pointer labels ride above the arrows and leave the frame in close-ups: the HUD card names them by colour
s = Shot(tl, 's02', ['Dictionary', 'NumberLine', 'Tablet', 'Cell_Ghost', 'Val_Ghost', 'GuessMarker', 'Ptr_Low_Label', 'Ptr_Mid_Label', 'Ptr_High_Label'])
X = lambda i: -7.5 + i
s.cam(0.0, [-12.5, -12.0, 6.2], [-2.0, 0, 0.4], 32)
s.cam(E['sixteen'] - 0.2, [-9.0, -10.4, 4.4], [-1.5, 0, 0.45], 34)
s.cam(E['looking'] + 0.4, [-5.5, -9.6, 3.9], [-0.5, 0, 0.45], 36)
s.cam(E['m7'] + 0.6, [-2.8, -9.2, 3.7], [0.5, 0, 0.45], 38)
s.cam(E['m11'] + 0.2, [0.8, -8.8, 3.5], [2.6, 0, 0.45], 40)
s.cam(E['m13'] + 0.2, [3.0, -8.2, 3.3], [4.3, 0, 0.45], 42)
s.cam(E['both'] - 0.3, [4.0, -6.9, 2.7], [4.5, 0, 0.42], 44)
s.cam(END, [4.2, -6.3, 2.45], [4.5, 0, 0.38], 45)
CREAM, AMBER, OUT, TEAL = [1.0, 0.97, 0.92, 1], [0.91, 0.47, 0.03, 1], [0.26, 0.24, 0.2, 1], [0.03, 0.56, 0.48, 1]   # linear rgb
def cell(i, t, c, d=0.3):
    s.mat(f'Mat_Cell_{i:02d}', t - 0.01, 'base' if c is None else c) if False else None
    s.mat(f'Mat_Cell_{i:02d}', t + d, c)
# pointers: low/high drop in on "low starts", mid drops on the first "middle"; then slide on the words
for n in ('Ptr_Low', 'Ptr_High'):
    s.key(n, 'dloc', 0.0, [0, 0, 6]); s.key(n, 'dloc', E['lowstarts'] - 0.25, [0, 0, 6]); s.key(n, 'dloc', E['lowstarts'] + 0.25, [0, 0, 0])
s.key('Ptr_Mid', 'dloc', 0.0, [0, 0, 6]); s.key('Ptr_Mid', 'dloc', E['m7'] - 0.3, [0, 0, 6]); s.key('Ptr_Mid', 'dloc', E['m7'] + 0.2, [0, 0, 0])
def slide(n, t, dx_from, dx_to, d=0.5):
    s.key(n, 'dloc', t - 0.05, [dx_from, 0, 0]); s.key(n, 'dloc', t + d, [dx_to, 0, 0])
for i in range(16): s.mat(f'Mat_Cell_{i:02d}', 0.0, 'base')
def check(i, t):               # the checked cell lights amber, and emits a little
    s.mat(f'Mat_Cell_{i:02d}', t - 0.05, 'base'); s.mat(f'Mat_Cell_{i:02d}', t + 0.25, AMBER)
    s.emit(f'Mat_Cell_{i:02d}', t - 0.05, 0.0); s.emit(f'Mat_Cell_{i:02d}', t + 0.2, 0.9)
def drop(cells, t, prev=None):
    for i in cells:
        s.mat(f'Mat_Cell_{i:02d}', t - 0.05, prev.get(i, 'base') if prev else 'base'); s.mat(f'Mat_Cell_{i:02d}', t + 0.4, OUT)
        s.emit(f'Mat_Cell_{i:02d}', t - 0.05, 0.9 if prev and i in prev else 0.0); s.emit(f'Mat_Cell_{i:02d}', t + 0.4, 0.0)
        s.key(f'Cell_{i:02d}', 'dloc', t - 0.05, [0, 0, 0]); s.key(f'Cell_{i:02d}', 'dloc', t + 0.4, [0, 0, -0.25])
check(7, E['m7']); drop(range(0, 8), E['low8'], {7: AMBER}); slide('Ptr_Low', E['low8'], 0, 8)
slide('Ptr_Mid', E['m11'] - 0.3, 0, 4); check(11, E['m11']); drop(range(8, 12), E['low12'], {11: AMBER}); slide('Ptr_Low', E['low12'], 8, 12)
slide('Ptr_Mid', E['m13'] - 0.3, 4, 6); check(13, E['m13']); drop(range(13, 16), E['high12'], {13: AMBER}); slide('Ptr_High', E['high12'], 0, -3)
slide('Ptr_Mid', E['both'] - 0.2, 6, 5)
s.mat('Mat_Cell_12', E['found63'] - 0.05, 'base'); s.mat('Mat_Cell_12', E['found63'] + 0.3, TEAL)
s.emit('Mat_Cell_12', E['found63'] - 0.05, 0.0); s.emit('Mat_Cell_12', E['found63'] + 0.3, 1.6)
s.key('Cell_12', 'dloc', E['found63'], [0, 0, 0]); s.key('Cell_12', 'dloc', E['found63'] + 0.35, [0, 0, 0.35]); s.key('Cell_12', 'dloc', E['found63'] + 0.8, [0, 0, 0.25])
f = s.f
s.save(HERE / 'shots.json',
       focus_keys=[[1, [8.0, 13.0]], [f(E['both']), [6.0, 10.0]], [f(END), [5.5, 9.0]]], dof_amount=[[1, 0.03], [f(END), 0.04]],
       fx={'sparks': {'center': [X(12), 0, 1.0], 'radius': 0.75, 'color': '#2EC4B6', 'amount': 220, 'energy': 2.0, 'from': f(E['found63']), 'to': f(E['found63']) + 75},
           'dust': {'center': [0, -2, 1.8], 'extent': [12, 7, 3], 'amount': 500, 'size': 0.012, 'energy': 0.8},
           'grid_floor': {'accent': '#3fb8ff', 'base': '#06070b', 'cell': 1.0, 'glow': 0.5, 'fade': 0.06, 'roughness': 0.42, 'y': 0.0, 'center': [0, 0]}})
# HUD (drawn by Godot): title, target, state card per step, verdict
F = {'bold': (STUDIO / 'fonts' / 'Inter-ExtraBold.otf').as_posix(), 'semi': (STUDIO / 'fonts' / 'Inter-SemiBold.otf').as_posix(), 'mono': (STUDIO / 'fonts' / 'JetBrainsMono-Bold.ttf').as_posix()}
H = [{'text': 'Run it by hand', 'x': 96, 'y': 70, 'size': 64, 'font': 'bold', 'color': '#F7F3EA', 'from': E['run'] - 0.2, 'to': E['looking'] - 0.3},
     {'text': '16 sorted numbers · indexes 0 to 15', 'x': 98, 'y': 150, 'size': 38, 'font': 'semi', 'color': '#C9D3E6', 'from': E['sixteen'], 'to': E['looking'] - 0.3},
     {'text': 'find 63', 'x': 96, 'y': 70, 'size': 64, 'font': 'bold', 'color': '#F5B731', 'from': E['looking'] + 0.2, 'to': END + 1}]
state = [(E['lowstarts'], E['m7'] - 0.1, 'low 0    mid –    high 15'), (E['m7'] - 0.1, E['low8'], 'low 0    mid 7    high 15'),
         (E['low8'], E['m11'] - 0.3, 'low 8    mid –    high 15'), (E['m11'] - 0.3, E['low12'], 'low 8    mid 11   high 15'),
         (E['low12'], E['m13'] - 0.3, 'low 12   mid –    high 15'), (E['m13'] - 0.3, E['high12'], 'low 12   mid 13   high 15'),
         (E['high12'], E['both'] - 0.2, 'low 12   mid –    high 12'), (E['both'] - 0.2, END + 1, 'low 12   mid 12   high 12')]
# one card, three coloured fields (low blue, mid amber, high red, as the arrows)
H.append({'text': '', 'x': 1180, 'y': 64, 'w': 650, 'h': 86, 'bg': '#141A28E6', 'border': '#3B82F6', 'border_w': 3, 'radius': 18,
          'from': state[0][0], 'to': END + 1})
for a, b, txt in state:
    for k, (word, col) in enumerate(zip(txt.split()[0::2], ('#7FB0FF', '#F5B731', '#FF7A7A'))):
        val = txt.split()[2 * k + 1]
        H.append({'text': f'{word} {val}', 'x': 1210 + k * 205, 'y': 80, 'size': 40, 'font': 'mono', 'color': col, 'from': a, 'to': b})
cmp_ = [(E['m7'], E['low8'] + 0.6, 'a[7] = 35  <  63  → go right'), (E['m11'], E['low12'] + 0.6, 'a[11] = 58  <  63  → go right'),
        (E['m13'], E['high12'] + 0.6, 'a[13] = 70  >  63  → go left')]
for a, b, txt in cmp_:
    H.append({'text': txt, 'x': 1180, 'y': 162, 'w': 650, 'h': 60, 'bg': '#141A28CC', 'radius': 12, 'pad': [24, 8],
              'size': 36, 'font': 'semi', 'color': '#F5B731', 'from': a + 0.3, 'to': b})
H.append({'text': 'Found in 4 checks', 'x': 1180, 'y': 166, 'size': 52, 'font': 'bold', 'color': '#2EC4B6', 'from': E['found'] - 0.1, 'to': END + 1})
(HERE / 'hud.json').write_text(json.dumps({'fonts': F, 'items': H}, indent=1), encoding='utf-8')
print('shots.json + hud.json', len(H), 'hud items')
