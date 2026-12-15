"""Plan each episode's pictures from the narration timing: which card or 3D shot shows when,
and the keyframes for every 3D shot (synced to the sentence where something happens)."""
import os as _os
_HERE = _os.path.dirname(_os.path.abspath(__file__))
KIT = _os.environ.get('DSA_KIT', _os.path.dirname(_HERE))          # the youtube-dsa folder
WORK = _os.environ.get('DSA_WORK', _os.path.join(KIT, 'work'))     # in-between files
MODELS = _os.environ.get('DSA_MODELS', _os.path.join(KIT, 'models'))  # Kokoro model files
import json, sys
EPS = {'01': 'ep01_binary_search', '02': 'ep02_hash_table', '03': 'ep03_stack'}
ep = sys.argv[1]
T = json.load(open(f'{WORK}/audio/timing_ep{ep}.json'))
OBJ = json.load(open(f'{WORK}/objs_{EPS[ep]}.json'))
CARDS = WORK + '/cards/'
beats = T['beats']; S = T['sentences']
def seg(b, s): return beats[b - 1]['segments'][s]
def sstart(b, s, prefix, nth=0):
    hits = [x for x in S if x['beat'] == b - 1 and x['seg'] == s and x['show'].startswith(prefix)]
    return hits[nth]['start']
def pstart(b, s, p):
    return min(x['start'] for x in S if x['beat'] == b - 1 and x['seg'] == s and x['para'] == p)
def W(name): return OBJ[name]['loc']
visuals = []; shots = []
def card(t, name): visuals.append({'t': t, 'kind': 'card', 'file': CARDS + name})
def clip(t, sid): visuals.append({'t': t, 'kind': 'clip', 'shot': sid})

class Shot:
    def __init__(s, sid, secs, fps=24, hide=(), still=False):
        s.d = {'id': sid, 'fps': fps, 'frames': max(2, int(round(secs * fps))), 'hide': list(hide), 'keys': [], 'mat': [], 'cam': [], 'still': still}
        s.fps = fps; s.cur = {}
        shots.append(s.d)
    def f(s, t): return max(1, int(round(t * s.fps)) + 1)
    def cam(s, t, loc, target, lens=40): s.d['cam'].append([s.f(t), loc, target, lens])
    def put(s, obj, delta, t=0.0):
        s.d['keys'].append([obj, 'dloc', list(delta), s.f(t)]); s.cur[obj] = list(delta)
    def move(s, obj, delta, t, dur=0.5):
        start = s.cur.get(obj, [0, 0, 0])
        s.d['keys'].append([obj, 'dloc', start, s.f(t)])
        s.d['keys'].append([obj, 'dloc', list(delta), s.f(t + dur)]); s.cur[obj] = list(delta)
    def to_world(s, obj, world, t, dur=0.5):
        b = W(obj); s.move(obj, [world[i] - b[i] for i in range(3)], t, dur)
    def at_world(s, obj, world, t=0.0):
        b = W(obj); s.put(obj, [world[i] - b[i] for i in range(3)], t)
    def scale(s, obj, v0, v1, t, dur=0.3):
        s.d['keys'].append([obj, 'scale', [v0] * 3, s.f(t)]); s.d['keys'].append([obj, 'scale', [v1] * 3, s.f(t + dur)])
    def rot(s, obj, r0, r1, t0, t1):
        s.d['keys'].append([obj, 'drot', r0, s.f(t0)]); s.d['keys'].append([obj, 'drot', r1, s.f(t1)])
    def color(s, mat, rgba, t, dur=0.4, frm=None):
        if frm is not None: s.d['mat'].append([mat, frm, s.f(t)])
        s.d['mat'].append([mat, rgba, s.f(t + dur)])

DIM = [0.86, 0.86, 0.84, 1]; HOT = [1.0, 0.78, 0.45, 1]; GOOD = [0.45, 0.8, 0.72, 1]
def seg_len(b, s, pad=1.0): g = seg(b, s); return g['end'] - g['start'] + pad

if ep == '01':
    cells = [f'Cell_{i:02d}' for i in range(16)]
    cx = lambda i: -7.5 + i
    side = ['NumberLine', 'Tablet', 'Dictionary', 'Cell_Ghost']
    # 1 hook
    sh = Shot('dict_orbit', 7, hide=['NumberLine', 'ArrayRow', 'Pointers', 'Cell_Ghost'])
    sh.cam(0, [-9.5, -5.5, 4.2], [-14, 0, 0.5], 40); sh.cam(7, [-15.5, -5.8, 3.4], [-14, 0, 0.45], 46)
    clip(seg(1, 0)['start'], 'dict_orbit')
    sh = Shot('array_dolly', 8, hide=['NumberLine', 'Pointers', 'Cell_Ghost', 'Tablet'])
    sh.cam(0, [-11, -6, 2.6], [-6.5, 0, 0.4], 38); sh.cam(8, [3, -6.5, 2.6], [7, 0, 0.4], 38)
    clip(seg(2, 0)['start'], 'array_dolly')
    # 3 linear walk
    sh = Shot('linear_walk', 11, fps=12, hide=['NumberLine', 'Ptr_Low', 'Ptr_High', 'Cell_Ghost', 'Tablet', 'Dictionary'])
    sh.cam(0, [0, -14, 7], [0, 0, 0.6], 33)
    sh.at_world('Ptr_Mid', [cx(0), 0, 0.95])
    for i in range(16):
        t = 0.6 + i * 0.6
        if i: sh.to_world('Ptr_Mid', [cx(i), 0, 0.95], t - 0.3, 0.3)
        sh.color(f'Mat_Cell_{i:02d}', HOT, t, 0.2, frm='base')
    clip(seg(3, 0)['start'], 'linear_walk')
    card(seg(3, 1)['start'], 'ep01_jump_ten.png')
    # 4 guess game
    nl_hide = ['ArrayRow', 'Pointers', 'Cell_Ghost', 'Dictionary', 'Tablet']
    sh = Shot('numberline', 6, hide=nl_hide)
    sh.cam(0, [0, -2.5, 3.2], [0, 6, 1.1], 30); sh.cam(6, [0, -1.6, 3.0], [0, 6, 1.1], 30)
    clip(seg(4, 0)['start'], 'numberline')
    sh = Shot('halving', 8, hide=nl_hide)
    sh.cam(0, [0, -1.6, 3.0], [0, 6, 1.1], 30)
    X = lambda v: -5 + (v - 1) / 99 * 10
    ranges = [(1, 100), (1, 49), (26, 49), (26, 37), (32, 37), (35, 37), (36, 37), (37, 37)]
    rb = W('RangeBar')
    for k, (lo, hi) in enumerate(ranges):
        t = 0.4 + k * 0.9; mid = (lo + hi) / 2; width = max(0.4, (hi - lo + 1) / 100 * 10) / 10
        sh.d['keys'].append(['RangeBar', 'scale', [width, 1, 1], sh.f(t + 0.4)])
        sh.d['keys'].append(['RangeBar', 'dloc', [X(mid) - rb[0], 0, 0], sh.f(t + 0.4)])
        if k == 0:
            sh.d['keys'].append(['RangeBar', 'scale', [1, 1, 1], 1]); sh.d['keys'].append(['RangeBar', 'dloc', [0, 0, 0], 1])
        g = (lo + hi) // 2 if lo != hi else lo
        sh.to_world('GuessMarker', [X(g), 6, W('GuessMarker')[2]], t, 0.35)
    clip(seg(4, 1)['start'], 'halving')
    card(pstart(4, 1, 1), 'ep01_halving.png')
    sh = Shot('pages_split', 6, hide=['NumberLine', 'ArrayRow', 'Pointers', 'Cell_Ghost', 'Book_Cover_Front', 'Book_Title'])
    sh.cam(0, [-11.5, -6.5, 6], [-13, 0, 0.4], 35)
    sh.put('Book_Pages_Right', [0, 0, 0], 1.0); sh.move('Book_Pages_Right', [3.5, -0.5, 0], 1.2, 1.6)
    sh.d['keys'].append(['Book_Pages_Right', 'scale', [1, 1, 1], sh.f(2.0)]); sh.d['keys'].append(['Book_Pages_Right', 'scale', [0.001] * 3, sh.f(3.0)])
    clip(seg(4, 2)['start'], 'pages_split')
    # 5 reveal
    card(seg(5, 0)['start'], 'ep01_title.png')
    sh = Shot('tablet', 9, hide=['ArrayRow', 'Pointers', 'Cell_Ghost', 'NumberLine'])
    sh.cam(0, [14, -9, 2.4], [14, 0, 1.6], 40); sh.cam(9, [14, -7.5, 2.3], [14, 0, 1.6], 40)
    sh.rot('Tablet', [0, 0, -45], [0, 0, 15], 0, 9)
    clip(seg(5, 1)['start'], 'tablet')
    card(seg(5, 2)['start'], 'ep01_timeline.png')
    # 6 worked example, synced to sentences
    arr_hide = ['NumberLine', 'Cell_Ghost', 'Tablet', 'Dictionary']
    t0 = seg(6, 0)['start']
    sh = Shot('find63', seg_len(6, 0), fps=12, hide=arr_hide)
    sh.cam(0, [0, -14, 7], [0, 0, 0.6], 33)
    def ptr(shot, name, i, t, dur=0.45): shot.to_world(name, [cx(i), 0, 0.95], t, dur)
    sh.at_world('Ptr_Low', [cx(0), 0, 0.95]); sh.at_world('Ptr_High', [cx(15), 0, 0.95]); sh.at_world('Ptr_Mid', [cx(7), 0, 0.95])
    sh.scale('Ptr_Mid', 0.001, 0.001, 0, 0.01)
    rel = lambda t: t - t0
    def dim(shot, rng, t):
        for i in rng: shot.color(f'Mat_Cell_{i:02d}', DIM, t, 0.4, frm='base')
    p1 = rel(pstart(6, 0, 1)); sh.scale('Ptr_Mid', 0.001, 1, p1, 0.3)
    ptr(sh, 'Ptr_Low', 8, rel(sstart(6, 0, 'Low moves to 8')) if any(x['show'].startswith('Low moves to 8') for x in S) else p1 + 3); dim(sh, range(0, 8), p1 + 3)
    p2 = rel(pstart(6, 0, 2)); ptr(sh, 'Ptr_Mid', 11, p2); ptr(sh, 'Ptr_Low', 12, rel(sstart(6, 0, 'Low moves to 12'))); dim(sh, range(8, 12), rel(sstart(6, 0, 'Low moves to 12')))
    p3 = rel(pstart(6, 0, 3)); ptr(sh, 'Ptr_Mid', 13, p3); ptr(sh, 'Ptr_High', 12, rel(sstart(6, 0, 'High moves to 12'))); dim(sh, range(13, 16), rel(sstart(6, 0, 'High moves to 12')))
    p4 = rel(pstart(6, 0, 4)); ptr(sh, 'Ptr_Mid', 12, p4); sh.color('Mat_Cell_12', GOOD, rel(sstart(6, 0, 'Index 12 holds 63')), 0.4, frm='base')
    clip(t0, 'find63')
    t1 = seg(6, 1)['start']; rel1 = lambda t: t - t1
    sh = Shot('search50', seg_len(6, 1), fps=12, hide=['NumberLine', 'Tablet', 'Dictionary'])
    sh.cam(0, [0, -14, 7], [0, 0, 0.6], 33); sh.cam(seg_len(6, 1), [1.5, -12, 6], [1.5, 0, 0.2], 33)
    sh.at_world('Ptr_Low', [cx(0), 0, 0.95]); sh.at_world('Ptr_High', [cx(15), 0, 0.95]); sh.at_world('Ptr_Mid', [cx(7), 0, 0.95])
    sh.scale('Ptr_Mid', 0.001, 0.001, 0, 0.01); sh.scale('Cell_Ghost', 0.001, 0.001, 0, 0.01)
    steps = [(1, 7, 'Low becomes 8', 'Ptr_Low', 8, range(0, 8)), (2, 11, 'High becomes 10', 'Ptr_High', 10, range(11, 16)),
             (3, 9, 'Low becomes 10', 'Ptr_Low', 10, range(8, 10)), (4, 10, 'High becomes 9', 'Ptr_High', 9, range(10, 11))]
    for p, m, txt, who, to, dimr in steps:
        tp = rel1(pstart(6, 1, p))
        if p == 1: sh.scale('Ptr_Mid', 0.001, 1, tp, 0.3)
        ptr(sh, 'Ptr_Mid', m, tp); ts = rel1(sstart(6, 1, txt)); ptr(sh, who, to, ts); dim(sh, dimr, ts)
    sh.scale('Cell_Ghost', 0.001, 1, rel1(sstart(6, 1, "And here's a bonus")), 0.5)
    clip(t1, 'search50')
    # 7 code
    card(seg(7, 0)['start'], 'ep01_code.png')
    card(pstart(7, 0, 1), 'ep01_code_cond.png'); card(pstart(7, 0, 2), 'ep01_code_step.png'); card(pstart(7, 0, 3), 'ep01_code_mid.png')
    card(seg(8, 0)['start'], 'ep01_complexity.png')
    sh = Shot('hero', 9, hide=['Cell_Ghost'])
    sh.cam(0, [-4, -17, 8], [0, 3, 1], 32); sh.cam(9, [4, -16, 7.5], [0, 3, 1], 32)
    clip(seg(9, 0)['start'], 'hero')
    card(pstart(9, 0, 1), 'ep01_end.png')

if ep == '02':
    hookx = lambda i: -5.5 + 1.1 * i
    names = ['SAI', 'RAVI', 'ANU', 'MEERA', 'DEV', 'ASHA', 'ISA']
    hang = lambda i, low=0: [hookx(i), -0.32, 2.8 - low]
    sh = Shot('overview', 7, hide=['Bag_ISA'])
    sh.cam(0, [0, -14, 4.6], [0.5, -1, 2.0], 35); sh.cam(7, [0.5, -11, 4.1], [0.5, -1, 2.0], 35)
    clip(seg(1, 0)['start'], 'overview')
    sh = Shot('bags_arrive', 8, hide=['Bag_ISA', 'HashMachine', 'NameCard', 'ProbeArrow'])
    sh.cam(0, [0, -11, 4.0], [0, -1.2, 2.0], 35)
    for k, n in enumerate(names[:6]):
        sh.put(f'Bag_{n}', [12, 0, 0]); sh.move(f'Bag_{n}', [0, 0, 0], 0.4 + k * 0.9, 1.0)
    clip(seg(2, 0)['start'], 'bags_arrive')
    card(seg(3, 0)['start'], 'ep02_pile.png'); card(seg(3, 1)['start'], 'ep02_billion.png'); card(seg(3, 2)['start'], 'ep02_letters.png')
    sh = Shot('machine', 7, hide=['ProbeArrow', 'Bag_ISA'])
    sh.cam(0, [9.5, -6.5, 2.4], [9, -1, 1.4], 42)
    sh.scale('HashMachine_DisplayDigit', 0.001, 0.001, 0, 0.01)
    sh.put('NameCard', [0, 0, 0], 1.0); sh.move('NameCard', [0, 0, -1.1], 1.0, 1.4)
    sh.scale('NameCard', 1, 0.001, 2.3, 0.2); sh.scale('HashMachine_DisplayDigit', 0.001, 1, 3.0, 0.4)
    clip(seg(4, 0)['start'], 'machine')
    card(seg(4, 1)['start'], 'ep02_sums.png')
    sh = Shot('collision', 8, hide=['Bag_ISA', 'HashMachine', 'NameCard'])
    sh.cam(0, [2.2, -8.5, 3.8], [2.8, -0.8, 2.3], 40)
    sh.at_world('Bag_SAI', hang(9))
    sh.put('Bag_ASHA', [0, 0, 0], 0.6); sh.to_world('Bag_ASHA', [hookx(9) - 0.1, -1.0, 2.75], 0.6, 1.4)
    sh.to_world('Bag_ASHA', [hookx(9) - 0.35, -1.05, 2.7], 2.1, 0.15); sh.to_world('Bag_ASHA', [hookx(9) - 0.1, -1.0, 2.75], 2.25, 0.2)
    clip(seg(5, 0)['start'], 'collision')
    card(seg(6, 0)['start'], 'ep02_title.png'); card(seg(6, 1)['start'], 'ep02_memo.png')
    card(seg(6, 2)['start'], 'ep02_luhn.png'); card(seg(6, 3)['start'], 'ep02_people.png')
    t0 = seg(7, 0)['start']; rel = lambda t: t - t0
    sh = Shot('chain', seg_len(7, 0), fps=12, hide=['Bag_ISA', 'HashMachine', 'NameCard', 'ProbeArrow', 'Hook_10'])
    sh.cam(0, [-0.5, -11.5, 3.9], [-0.5, -0.6, 2.3], 35)
    order = [('SAI', 9, 'Sai goes to 9'), ('RAVI', 0, 'Ravi to 0'), ('ANU', 6, 'Anu to 6'), ('MEERA', 2, 'Meera to 2'), ('DEV', 1, 'Dev to 1')]
    for n, h, txt in order:
        ts = rel(sstart(7, 0, txt)); sh.put(f'Bag_{n}', [0, 0, 0], max(0, ts - 0.05)); sh.to_world(f'Bag_{n}', hang(h), ts, 0.7)
    ts = rel(sstart(7, 0, 'Asha computes 9')); sh.put('Bag_ASHA', [0, 0, 0], max(0, ts - 0.05)); sh.to_world('Bag_ASHA', [hookx(9) - 0.05, -1.0, 2.75], ts, 0.8)
    ts = rel(pstart(7, 0, 1)); sh.to_world('Bag_ASHA', [hookx(9), -0.4, 2.8 - 0.78], ts, 0.8)
    clip(t0, 'chain')
    t1 = seg(7, 1)['start']; rel1 = lambda t: t - t1
    sh = Shot('probe', seg_len(7, 1), fps=12, hide=['Bag_ISA', 'HashMachine', 'NameCard', 'Hook_10'])
    sh.cam(0, [-0.5, -11.5, 3.9], [-0.5, -0.6, 2.3], 35)
    for n, h, _ in order: sh.at_world(f'Bag_{n}', hang(h))
    pa = W('ProbeArrow')
    sh.at_world('ProbeArrow', [hookx(9), pa[1], pa[2] + 0.6])
    tp = rel1(pstart(7, 1, 0)) + 1.0
    for k, h in enumerate([0, 1, 2, 3]): sh.to_world('ProbeArrow', [hookx(h), pa[1], pa[2] + 0.6], tp + k * 1.0, 0.5)
    sh.put('Bag_ASHA', [0, 0, 0], 0); sh.to_world('Bag_ASHA', hang(3), tp + 4.4, 0.9)
    clip(t1, 'probe')
    card(seg(8, 0)['start'], 'ep02_code_hook.png'); card(pstart(8, 0, 1), 'ep02_code_size.png'); card(pstart(8, 0, 2), 'ep02_builtin.png')
    card(seg(9, 0)['start'], 'ep02_load.png')
    sh = Shot('wide_end', 9, hide=['Bag_ISA', 'NameCard', 'Hook_10'])
    for n, h, _ in order: sh.at_world(f'Bag_{n}', hang(h))
    sh.at_world('Bag_ASHA', hang(3))
    sh.cam(0, [-1, -9, 3.6], [0, -0.6, 2.2], 35); sh.cam(9, [2, -15, 5.2], [1.5, -0.6, 1.8], 35)
    clip(seg(10, 0)['start'], 'wide_end')
    card(pstart(10, 0, 1), 'ep02_end.png')

if ep == '03':
    card(seg(1, 0)['start'], 'ep03_calcs.png')
    expr = ['Tile_2', 'Tile_Plus', 'Tile_3', 'Tile_Times', 'Tile_4']
    others = ['Tile_LParen', 'Tile_RParen', 'Tile_5', 'Tile_12', 'Tile_14', 'Tile_20']
    sh = Shot('tiles_in', 7, hide=others + ['PlateDispenser', 'Plates', 'BracketTokens', 'Cellar', 'Tray_Numbers', 'Tray_Ops'])
    sh.cam(0, [0, -8.5, 2.7], [0, 0, 2.4], 50)
    for k, n in enumerate(expr):
        sh.at_world(n, [12, 0, 2.4]); sh.to_world(n, [-2 + k, 0, 2.4], 0.5 + k * 1.0, 0.8)
    clip(seg(2, 0)['start'], 'tiles_in')
    card(seg(3, 0)['start'], 'ep03_naive.png'); card(seg(3, 1)['start'], 'ep03_circle.png')
    sh = Shot('brackets', 6, hide=['Tiles', 'PlateDispenser', 'Plates', 'Cellar', 'Tray_Numbers', 'Tray_Ops'])
    sh.cam(0, [0, -8, 3.8], [0, 0, 3.6], 38); sh.cam(6, [0, -6.8, 3.7], [0, 0, 3.6], 38)
    clip(seg(4, 0)['start'], 'brackets')
    sh = Shot('plates_drop', 8, hide=['Tiles', 'BracketTokens', 'Cellar', 'Tray_Numbers', 'Tray_Ops'] + [f'Plate_{i}' for i in range(1, 7)])
    sh.cam(0, [-3.5, -7.5, 3.2], [-5, -0.5, 1.3], 38)
    tube_plates = []
    for k, n in enumerate(['Plate_Curly', 'Plate_Square', 'Plate_Round']):
        t = 0.6 + k * 2.0
        land_z = 1.57
        sh.to_world(n, [-6, 0, 3.4], t, 0.7); sh.to_world(n, [-6, 0, land_z], t + 0.7, 0.4)
        sink = 0.12 * (k + 1)
        for m in tube_plates + [n]:
            cur = sh.cur[m]; sh.move(m, [cur[0], cur[1], cur[2] - 0.12], t + 1.2, 0.4)
        sh.move('Dispenser_Platform', [0, 0, -sink], t + 1.2, 0.4)
        sh.d['keys'].append(['Dispenser_Spring', 'scale', [1, 1, 1 - 0.12 * k / 1.42], sh.f(t + 1.2)])
        sh.d['keys'].append(['Dispenser_Spring', 'scale', [1, 1, 1 - sink / 1.42], sh.f(t + 1.6)])
        tube_plates.append(n)
    clip(seg(4, 1)['start'], 'plates_drop')
    card(seg(4, 2)['start'], 'ep03_wait.png')
    card(seg(5, 0)['start'], 'ep03_title.png'); card(seg(5, 1)['start'], 'ep03_timeline.png')
    sh = Shot('cellar', 8, hide=['Tiles', 'BracketTokens', 'PlateDispenser', 'Tray_Numbers', 'Tray_Ops', 'Plate_Curly', 'Plate_Square', 'Plate_Round', 'Plate_4', 'Plate_5', 'Plate_6'])
    sh.cam(0, [11, -8.5, 5], [9, 0, 0], 38)
    sh.rot('Cellar_Door', [0, 0, 0], [0, 0, 0], 0, 0.6); sh.rot('Cellar_Door', [0, 0, 0], [-105, 0, 0], 0.6, 2.0)
    for k, n in enumerate(['Plate_1', 'Plate_2', 'Plate_3']):
        t = 2.4 + k * 1.3
        sh.at_world(n, [9, 0, 3.5]); sh.put(n, sh.cur[n], t)
        sh.to_world(n, [9, 0, -2.05 + 0.1 * k], t, 0.9)
    clip(seg(5, 2)['start'], 'cellar')
    # 6 the two-stack walk-through, synced to sentences
    t0 = seg(6, 0)['start']; rel = lambda t: t - t0
    tiles = ['Tile_LParen', 'Tile_2', 'Tile_Plus', 'Tile_3', 'Tile_RParen', 'Tile_Times', 'Tile_4', 'Tile_5', 'Tile_12', 'Tile_14', 'Tile_20']
    sh = Shot('trays', seg_len(6, 0), fps=12, hide=['PlateDispenser', 'Plates', 'BracketTokens', 'Cellar'])
    sh.cam(0, [-1.2, -10, 2.6], [-1.2, 0, 1.3], 40)
    NX, OX, Z0 = 2.5, 4.0, 0.06 + 0.4
    row = lambda k: [-5.6 + 0.9 * k, 0, 0.45]
    shown = {n: False for n in tiles}
    def place(state, t):
        # state: name -> world position or None (hidden)
        for n in tiles:
            pos = state.get(n)
            if pos is None:
                if shown[n]: sh.scale(n, 1, 0.001, t, 0.3); shown[n] = False
            else:
                if not shown[n]:
                    sh.at_world(n, pos, t); sh.scale(n, 0.001, 1, t, 0.3); shown[n] = True
                else: sh.to_world(n, pos, t, 0.5)
    def st(nums, ops, rowtiles):
        s = {}
        for k, n in enumerate(rowtiles): s[n] = row(k)
        for k, n in enumerate(nums): s[n] = [NX, 0, Z0 + 0.8 * k]
        for k, n in enumerate(ops): s[n] = [OX, 0, Z0 + 0.8 * k]
        return s
    for n in tiles: sh.scale(n, 0.001, 0.001, 0, 0.01)
    ex1 = ['Tile_2', 'Tile_Plus', 'Tile_3', 'Tile_Times', 'Tile_4']
    plan1 = [('2 + 3 × 4:', [], [], ex1), ('Read 2.', ['Tile_2'], [], ex1[1:]), ('Read +.', ['Tile_2'], ['Tile_Plus'], ex1[2:]),
             ('Read 3.', ['Tile_2', 'Tile_3'], ['Tile_Plus'], ex1[3:]), ('Read ×.', ['Tile_2', 'Tile_3'], ['Tile_Plus', 'Tile_Times'], ex1[4:]),
             ('Read 4.', ['Tile_2', 'Tile_3', 'Tile_4'], ['Tile_Plus', 'Tile_Times'], []),
             ('Pop ×', ['Tile_2', 'Tile_12'], ['Tile_Plus'], []), ('Pop +', ['Tile_14'], [], [])]
    ex2 = ['Tile_LParen', 'Tile_2', 'Tile_Plus', 'Tile_3', 'Tile_RParen', 'Tile_Times', 'Tile_4']
    plan2 = [('Now (2 + 3)', [], [], ex2), ('Read (.', [], ['Tile_LParen'], ex2[1:]),
             ('Read 2, +, 3.', ['Tile_2', 'Tile_3'], ['Tile_LParen', 'Tile_Plus'], ex2[4:]),
             ('Read ).', ['Tile_5'], [], ex2[5:]), ('Read ×, then 4.', ['Tile_5', 'Tile_4'], ['Tile_Times'], []),
             ('5 × 4 is 20', ['Tile_20'], [], [])]
    for txt, nums, ops, rest in plan1 + plan2:
        place(st(nums, ops, rest), rel(sstart(6, 0, txt)) + 0.2)
    clip(t0, 'trays')
    card(seg(7, 0)['start'], 'ep03_code.png'); card(pstart(7, 0, 0) + 0.01, 'ep03_code.png'); card(pstart(7, 0, 1), 'ep03_builtin.png')
    card(seg(8, 0)['start'], 'ep03_cost.png')
    card(seg(9, 0)['start'], 'ep03_everywhere.png'); card(pstart(9, 0, 1), 'ep03_end.png')

visuals.sort(key=lambda v: v['t'])
json.dump({'glb': f'{KIT}/assets/{EPS[ep]}.glb', 'res': [1280, 720], 'out_dir': f'{WORK}/shots/ep{ep}', 'shots': shots},
          open(f'{WORK}/shots_ep{ep}.json', 'w'), indent=0)
json.dump({'duration': T['duration'], 'visuals': visuals}, open(f'{WORK}/visuals_ep{ep}.json', 'w'), indent=1)
print('ep', ep, 'shots', len(shots), 'frames', sum(s['frames'] for s in shots), 'visuals', len(visuals))
