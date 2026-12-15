"""Write the shot spec for scene e01-01 (cold open: a reader finds "quokka" in a dictionary).

    python -I round3/e01-01/make_spec.py [--models lo|hi] [--timing VOICE.timing.json] [--out round3/e01-01/shotspec.json]

--models lo (default) is the low-poly cut of round 3 part E (sculta models, the sculta body rigged in Mesh2Motion).
--models hi is the high-poly pass (part I): the same staging, camera, timing and reader clips, with the Blender-built
models from round3/e01-01/hipoly/ (same object names and pivots) and the CC0 Mesh2Motion base human (66 joints, the same
five Mesh2Motion clips), scaled to the low-poly reader's height. The cover and spine titles are embossed in the
high-poly model, so their labels are left out. make_spec_lowpoly.py and shotspec_lowpoly.json are the untouched copies.

Inputs : scripts/ep01.scenes.json (scene e01-01: duration, camera draft keys, palette, SFX), the Kokoro word timing
         of the scene's voice-over (so every action lands on its word), the sculta models' sizes (dictionary.sculta).
Output : shotspec.json (format: tools/previz2godot/FORMAT.md), read by spec2cmg.py (previz) and previz2godot.py (Godot).
Everything scene-specific lives here as data; the two converters know nothing about books or dictionaries.
"""
import argparse, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parents[1]
ap = argparse.ArgumentParser()
ap.add_argument('--timing', default='D:/video-studio-out/round3/audio/voice/e01-01.timing.json')
ap.add_argument('--out', default=str(HERE / 'shotspec.json'))
ap.add_argument('--models', choices=['lo', 'hi'], default='lo')
a = ap.parse_args()

scene = next(s for s in json.loads((STUDIO / 'scripts/ep01.scenes.json').read_text(encoding='utf-8'))['scenes'] if s['id'] == 'e01-01')
tim = json.loads(Path(a.timing).read_text(encoding='utf-8'))
words = [w for s in tim['sentences'] for w in s['words']]


def word(w, n=1):
    """start time of the n-th occurrence of a word (punctuation ignored)"""
    k = 0
    for x in words:
        if x['w'].strip('.,;:!?').lower() == w:
            k += 1
            if k == n:
                return round(x['start'], 3)
    raise KeyError(w)


W = {w: word(w) for w in ['quokka', 'picture', 'start', 'opened', 'middle', 'glanced', 'jumped', 'today', 'exactly', 'nothing',
                          'end', 'algorithm', 'famous', 'nine', 'correctly']}
W['hands2'] = word('hands', 2)
P = scene['palette']
DUR = scene['duration_s']
FPS = 24

# ------------------------------------------------------------------ set layout (Z up, metres; desk.sculta origin)
TOP = 0.92                                  # desk top height (desk.sculta)
BOOK = [-0.13, -0.04, TOP]                  # dictionary origin: the spine (hinge line) at the bottom cover
T, c, g, s = 0.072, 0.004, 0.0005, 0.0006   # dictionary.sculta: thickness, board, gap, sheet
READER = [0.42, -0.50, 0.0]                 # where the reader stands (feet): front right of the desk, clear of the camera's line to the book
READER_TURN = 205                           # the body faces -y; 180 turns it to the desk, 25 more toward the book
OPEN = [W['opened'] - 0.55, W['opened'] + 0.45]          # cover and left block swing over
FLIP0, FLIP_GAP, FLIP_LEN = W['glanced'] + 0.35, 0.16, 0.55   # six sheets riffle over on "and jumped"

objects, tracks, labels = [], [], []


def obj(name, parent=None, pos=(0, 0, 0), rot=(0, 0, 0), group='prop', shapes=(), model=None, **kw):
    o = {'name': name, 'parent': parent, 'pos': list(pos), 'rot': list(rot), 'group': group, 'shapes': list(shapes)}
    if model:
        o['model'] = model
    o.update(kw)
    objects.append(o)
    return o


def box(size, at, color, rot=(0, 0, 0)):
    return {'prim': 'box', 'size': list(size), 'at': list(at), 'rot': list(rot), 'color': color}


def cyl(d, h, at, color, rot=(0, 0, 0)):
    return {'prim': 'cyl', 'size': [d, d, h], 'at': list(at), 'rot': list(rot), 'color': color}


def ball(size, at, color):
    return {'prim': 'ball', 'size': list(size), 'at': list(at), 'color': color}


OAK, OAK_D, LEATHER, PAPER, EDGE = '#A37850', '#6B4A2E', '#80211F', '#FAF5E6', '#F2EBD4'
obj('Set', group='set')
MD = 'models-hi' if a.models == 'hi' else 'models'
obj('Desk', 'Set', group='set', model={'glb': f'{MD}/desk.glb'}, shapes=[
    box([1.10, 0.62, 0.035], [0, 0, 0.9025], OAK), box([0.98, 0.5, 0.02], [0, 0, 0.17], OAK)]
    + [box([0.045, 0.045, 0.885], [x, y, 0.4425], OAK_D) for x in (-0.5, 0.5) for y in (-0.26, 0.26)])
obj('Props', 'Set', group='set', model={'glb': f'{MD}/props.glb'}, shapes=[
    cyl(0.15, 0.022, [-0.40, 0.17, TOP + 0.011], P['low']), cyl(0.018, 0.40, [-0.37, 0.17, TOP + 0.21], '#B8BCC6'),
    cyl(0.12, 0.10, [-0.22, 0.11, TOP + 0.37], P['low']), cyl(0.084, 0.10, [0.40, 0.18, TOP + 0.05], P['found']),
    cyl(0.072, 0.10, [0.47, 0.02, TOP + 0.05], P['ink']), box([0.17, 0.24, 0.10], [0.10, 0.22, TOP + 0.05], '#33507F'),
    box([0.08, 0.08, 0.004], [0.34, -0.165, TOP + 0.002], '#FFDB5C')])

# the dictionary: object names = the sculta part names, so the final models drop in by name
obj('Dictionary', 'Desk', pos=BOOK, group='lead')
tracks.append({'object': 'Dictionary', 'prop': 'pos', 'keys': [[0, [BOOK[0], BOOK[1], TOP + 0.16], 'in_cubic'], [0.40, BOOK]]})
m = lambda n: {'glb': f'{MD}/dictionary.glb', 'node': n}
obj('Book_Cover_Back', 'Dictionary', group='lead', model=m('Book_Cover_Back'), shapes=[box([0.2, 0.27, c], [0.1, 0, c / 2], LEATHER)])
obj('Book_Spine', 'Dictionary', group='lead', model=m('Book_Spine'), shapes=[box([0.0126, 0.27, T], [-0.0063, 0, T / 2], LEATHER)])
obj('Book_Cover_Front', 'Dictionary', pos=[0, 0, T / 2], group='lead', model=m('Book_Cover_Front'),
    shapes=[box([0.2, 0.27, c], [0.1, 0, T / 2 - c / 2], LEATHER)])
obj('Book_Pages_Left', 'Dictionary', pos=[0, 0, T / 2], group='lead', model=m('Book_Pages_Left'),
    shapes=[box([0.192, 0.262, T / 2 - c - g], [0.1, 0, (T / 2 - c - g) / 2 + g], EDGE)])
right_h = T / 2 - c - g - 6 * s
obj('Book_Pages_Right', 'Dictionary', group='lead', model=m('Book_Pages_Right'),
    shapes=[box([0.192, 0.262, right_h], [0.1, 0, c + right_h / 2], EDGE)])
open_keys = [[0, [0, 0, 0], 'in_out_cubic'], [OPEN[0], [0, 0, 0], 'in_out_cubic'], [OPEN[1], [0, -180, 0]]]
tracks += [{'object': n, 'prop': 'rot', 'keys': open_keys} for n in ('Book_Cover_Front', 'Book_Pages_Left')]
# an open book's spine curls under the gutter: squash it to the page height as the cover swings over (origin = its base)
tracks.append({'object': 'Book_Spine', 'prop': 'scale', 'keys': [[0, [1, 1, 1], 'in_out_cubic'], [OPEN[0], [1, 1, 1], 'in_out_cubic'], [OPEN[1], [1, 1, 0.42]]]})
for k in range(1, 7):
    n = f'Book_Page_{k:02d}'
    obj(n, 'Dictionary', pos=[0, 0, T / 2 - g], group='second', model=m(n),
        shapes=[box([0.192, 0.262, s], [0.1, 0, -(k - 0.5) * s], PAPER)],
        meta={'sim': 'paper', 'hinge_axis': [0, 1, 0], 'flip_deg': -180})
    t0 = FLIP0 + (k - 1) * FLIP_GAP
    tracks.append({'object': n, 'prop': 'rot', 'keys': [[0, [0, 0, 0], 'in_out_quad'], [t0, [0, 0, 0], 'in_out_quad'], [t0 + FLIP_LEN, [0, -180, 0]]]})
obj('Book_Ribbon', 'Dictionary', group='lead', model=m('Book_Ribbon'), shapes=[box([0.007, 0.055, 0.0006], [0.11, -0.157, 0.0003], P['mid'])])

# the found entry: a highlighter stroke grows under "quokka" on the right page when the VO says "nine out of ten"
page_top = c + right_h
obj('Quokka_Highlight', 'Book_Pages_Right', pos=[0.032, 0.006, page_top + 0.0004], group='fx',
    shapes=[box([0.066, 0.013, 0.0006], [0.033, 0, 0], P['mid'])], scale=[0.001, 1, 1])
tracks.append({'object': 'Quokka_Highlight', 'prop': 'scale', 'keys': [[0, [0.001, 1, 1], 'out_cubic'], [W['nine'], [0.001, 1, 1], 'out_cubic'], [W['nine'] + 0.6, [1, 1, 1]]]})

# text, added in Godot as Label3D (sculta text is capitals only); 'height' is the cap height in metres
FONT, BOLD, SERIF = 'fonts/Inter-Regular.otf', 'fonts/Inter-Bold.otf', 'fonts/Inter-SemiBold.otf'
labels += [
    {'object': 'Book_Cover_Front', 'name': 'Cover_Title', 'text': 'DICTIONARY', 'at': [0.1, 0.035, T / 2 + 0.0008], 'rot': [0, 0, 0],
     'height': 0.016, 'font': BOLD, 'color': '#E8C66A', 'width': 0.14, 'shaded': True},
    {'object': 'Book_Cover_Front', 'name': 'Cover_Sub', 'text': 'of the English language', 'at': [0.1, 0.005, T / 2 + 0.0008],
     'height': 0.0065, 'font': FONT, 'color': '#E8C66A', 'width': 0.11, 'shaded': True},
    {'object': 'Book_Spine', 'name': 'Spine_Title', 'text': 'DICTIONARY', 'at': [-0.0128, 0, T / 2], 'rot': [90, 0, -90],
     'height': 0.0075, 'font': BOLD, 'color': '#E8C66A', 'width': 0.08, 'shaded': True},
    {'object': 'Book_Pages_Right', 'name': 'Page_Header', 'text': 'quod – quoth', 'at': [0.1, 0.112, page_top + 0.0003],
     'height': 0.0055, 'font': SERIF, 'color': P['ink'], 'width': 0.06},
    {'object': 'Book_Pages_Right', 'name': 'Entry_Quoit', 'text': 'quoit  n.  a ring thrown at a peg in a game', 'at': [0.1, 0.040, page_top + 0.0003],
     'height': 0.0042, 'font': FONT, 'color': '#2A2F3A', 'width': 0.16},
    {'object': 'Book_Pages_Right', 'name': 'Entry_Quokka_Word', 'text': 'quokka', 'at': [0.065, 0.007, page_top + 0.0012],
     'height': 0.0072, 'font': BOLD, 'color': P['ink'], 'width': 0.06},
    {'object': 'Book_Pages_Right', 'name': 'Entry_Quokka_Def', 'text': 'n.  a small wallaby of south-west Australia', 'at': [0.1, -0.010, page_top + 0.0003],
     'height': 0.0042, 'font': FONT, 'color': '#2A2F3A', 'width': 0.16},
    {'object': 'Book_Pages_Right', 'name': 'Entry_Quorum', 'text': 'quorum  n.  the least number needed to vote', 'at': [0.1, -0.045, page_top + 0.0003],
     'height': 0.0042, 'font': FONT, 'color': '#2A2F3A', 'width': 0.16},
    {'object': 'Book_Pages_Right', 'name': 'Entry_Quota', 'text': 'quota  n.  a fixed share', 'at': [0.1, -0.075, page_top + 0.0003],
     'height': 0.0042, 'font': FONT, 'color': '#2A2F3A', 'width': 0.16},
    {'object': 'Book_Pages_Left', 'name': 'Left_Header', 'text': 'quire – quiz', 'at': [0.1, -0.112, -0.0003], 'rot': [180, 0, 0],
     'height': 0.0055, 'font': SERIF, 'color': P['ink'], 'width': 0.06},
]

# ------------------------------------------------------------------ the reader (Mesh2Motion rig on the sculta body)
SKIN = '#D9AE90'
READER_MODEL = {'glb': 'models/reader_sculta_rigged.glb'}
if a.models == 'hi':
    # CC0 Mesh2Motion base human (Quaternius), 1.829 m tall, scaled to the sculta reader's 1.748 m; plain skin colour
    READER_MODEL = {'glb': 'models-hi/reader_base_m2m.glb', 'scale': round(1.7476 / 1.8292, 4), 'material': {'color': SKIN, 'roughness': 0.7}}
obj('Reader', 'Set', pos=READER, rot=[0, 0, READER_TURN], group='crowd', model=READER_MODEL,
    shapes=[box([0.30, 0.17, 0.16], [0, 0, 0.94], SKIN), box([0.36, 0.20, 0.46], [0, 0, 1.2], SKIN),
            cyl(0.13, 0.88, [-0.095, 0, 0.44], SKIN), cyl(0.13, 0.88, [0.095, 0, 0.44], SKIN),
            cyl(0.09, 0.12, [0, 0, 1.46], SKIN), ball([0.18, 0.2, 0.24], [0, 0, 1.63], SKIN)],
    clips={'idle': 'Idle_Subtle', 'reach': 'PickUp_Table', 'flip': 'Interact', 'nod': 'Head_Nod', 'look': 'Idle_Listening'},
    xfade=0.3)
for side, x in (('L', 0.2), ('R', -0.2)):    # the reader faces local -y, so its right arm is at local -x
    obj(f'Reader_Arm{side}', 'Reader', pos=[x, 0, 1.40], group='crowd', stand_in_for='Reader',
        shapes=[box([0.08, 0.08, 0.62], [0, 0, -0.31], SKIN)])
reach_t, flip_t = OPEN[0] - 0.7, FLIP0 - 0.5
tracks.append({'object': 'Reader_ArmR', 'prop': 'rot', 'keys': [
    [0, [0, 0, 0], 'in_out_cubic'], [reach_t, [0, 0, 0], 'in_out_cubic'], [OPEN[0], [-62, 0, -18], 'in_out_cubic'],
    [OPEN[1], [-75, 0, 25], 'in_out_cubic'], [flip_t, [-60, 0, -15], 'in_out_quad'], [FLIP0 + 0.5, [-70, 0, 20], 'in_out_quad'],
    [FLIP0 + 1.0, [-60, 0, -10], 'in_out_quad'], [FLIP0 + 1.6, [-70, 0, 20], 'in_out_cubic'], [FLIP0 + 2.4, [0, 0, 0]]]})
tracks.append({'object': 'Reader', 'prop': 'clip', 'keys': [
    [0, 'idle'], [reach_t, 'reach'], [OPEN[1] - 0.1, 'flip'], [FLIP0 + 2.2, 'look'], [W['exactly'], 'nod'], [W['exactly'] + 0.8, 'idle']]})

if a.models == 'hi':     # embossed in the high-poly model
    labels[:] = [lb for lb in labels if lb['name'] not in ('Cover_Title', 'Cover_Sub', 'Spine_Title')]

# ------------------------------------------------------------------ camera: the script's draft keys, scaled to the set
# The script's keys frame the episode GLB, whose dictionary is about four times life size. Here everything is life
# size, so each key keeps its direction and lens and moves toward the target by SCALE; the target sits right of the
# book so the book holds the left third (composition in ep01.scenes.json).
SCALE = 0.30
TGT = [BOOK[0] + 0.16, BOOK[1] + 0.02, TOP + 0.16]
cam = []
for k in scene['camera']:
    d = [p - q for p, q in zip(k['position'], [0, 0, k['target'][2]])]
    tz = TGT[2] + (k['target'][2] - 0.6) * SCALE
    cam.append({'t': k['t'], 'position': [TGT[0] + d[0] * SCALE, TGT[1] + d[1] * SCALE, tz + d[2] * SCALE],
                'target': [TGT[0], TGT[1], tz], 'lens': k['lens'], 'easing': k['easing']})
# a fourth key (new, a draft like the others): push in on the found entry for the last line
entry = [BOOK[0] + 0.10, BOOK[1] + 0.0, TOP + 0.04]
cam.append({'t': min(DUR - 2.5, W['nine'] + 1.0), 'position': [entry[0] + 0.10, entry[1] - 0.42, entry[2] + 0.34], 'target': entry,
            'lens': 50, 'easing': 'in_out_sine'})

events = [{'t': 0.40, 'name': 'book_lands', 'sfx': 'book_thud'}, {'t': round(OPEN[0] + 0.25, 3), 'name': 'book_opens', 'sfx': 'page_riffle'},
          {'t': W['glanced'], 'name': 'glance', 'sfx': 'tick_soft'}]
events += [{'t': round(FLIP0 + i * FLIP_GAP, 3), 'name': f'page_flip_{i + 1:02d}', 'sfx': 'page_turn' if i == 0 else ''} for i in range(6)]
events += [{'t': W['quokka'], 'name': 'callout_quokka'}, {'t': W['nine'], 'name': 'highlight'}, {'t': W['correctly'], 'name': 'cut_word'}]

spec = {
    'format': 'shotspec/1', 'id': 'e01-01', 'title': scene['beat'], 'fps': FPS, 'duration_s': DUR, 'up': 'z', 'units': 'm',
    'source': {'scenes': 'scripts/ep01.scenes.json', 'scene': 'e01-01', 'voice_timing': Path(a.timing).name, 'anchors': W},
    'floor': True, 'floor_color': P['bg'],
    'camera': {'sensor_mm': 36, 'keys': cam},
    'objects': objects, 'tracks': tracks, 'labels': labels, 'events': sorted(events, key=lambda e: e['t']),
    'palette': P,
}
Path(a.out).write_text(json.dumps(spec, indent=1), encoding='utf-8')
print('wrote', a.out, len(objects), 'objects', len(tracks), 'tracks', len(labels), 'labels', len(cam), 'camera keys')

# timeline.json for the overlay page (samples/kit/kit.js loadTimeline): events by name, every spoken word, sentences
tl = {'id': 'e01-01', 'duration': DUR, 'fps': FPS, 'frames': int(round(DUR * FPS)),
      'events': {**{k: v for k, v in W.items()}, **{e['name']: e['t'] for e in events}},
      'words': [{'w': x['w'], 'start': x['start'], 'end': x['end'], 'scene': 'e01-01'} for s_ in tim['sentences'] for x in s_['words']],
      'sentences': [{'text': s_['text'], 'start': s_['start'], 'end': s_['end']} for s_ in tim['sentences']],
      'sfx': [{'name': e['sfx'], 't': e['t']} for e in sorted(events, key=lambda e: e['t']) if e.get('sfx')],
      'music': [{'cue': scene.get('music', {}).get('cue', 'C1') if isinstance(scene.get('music'), dict) else 'C1', 'from': 0.0, 'to': DUR}]}
(Path(a.out).parent / 'timeline.json').write_text(json.dumps(tl, indent=1), encoding='utf-8')
print('wrote timeline.json', len(tl['words']), 'words', len(tl['sfx']), 'sfx')
