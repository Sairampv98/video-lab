"""CONTACT VERSION (round 3 part H, set aside 2026-12-16): the reader faces the book and touches it (follow anchors,
HandRig3D). Kept as the starting point for the hand-animation handoff. The current e01-01 spec is round3/e01-01/make_spec.py.
Write the shot spec for scene e01-01 (cold open: a reader finds "quokka" in a dictionary) - contact version.

    python -I round3/e01-01/make_spec.py [--models lo|hi] [--timing VOICE.timing.json] [--out round3/e01-01/shotspec.json]

Round 3 part H (owner feedback on the low-poly cut: "the human never touches the dictionary"):
  * the reader stands at the front of the desk FACING the book; the book lies still until the hand takes it;
  * the right hand rests on the desk, reaches, takes the cover's edge, lifts it, opens the book, turns pages (one,
    three together, one, one), runs the index finger down the entries and stops on "quokka"; the left hand rests on
    the desk the whole time;
  * every contact is an ANCHOR: an empty object parented to the part it touches (the cover, a page, the page block,
    the desk) whose frame says how the hand meets it (+Y = finger direction, -Z = palm side). The hand target
    'HandTarget_R' is a 'follow' object: a weighted blend of those anchors (weights in 'set:w_<anchor>' tracks), so
    in Godot the hand is driven by the cover and page nodes themselves (follow_anchors.gd);
  * the 'rig' block asks previz2godot for TwoBoneIK3D arms with HandRig3D finger/orientation stages, a
    BoneAttachment3D contact node per hand and a LookAtModifier3D on the head; finger poses are 'set:curl_*' and
    'set:pinch' tracks on the hand targets;
  * the simulated pages carry 'grab_with': 'Contact_R' and 'grab_t' in their meta: bake_shot.gd makes the grabbed
    strip of each sheet follow the hand's contact node, so the physics is driven by the hand;
  * the previz shows the arms as stand-in boxes from each shoulder to its hand target (dense tracks from the same
    evaluator), so previz and Godot still agree frame for frame (compare.py).
Camera: a three-quarter front view from the right (the hand works toward the camera, the reader's face is seen),
then a cut to a point-of-view insert over the page for the finger run and the end of the shot.
--models hi swaps in the high-poly dictionary, desk and props (part I); object names and pivots are the same.
The low-poly version of this script (round 3 part E) is kept as make_spec_lowpoly.py.
"""
import argparse, json, math, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parents[1]
E01 = STUDIO / 'round3' / 'e01-01'
sys.path.insert(0, str(STUDIO / 'tools' / 'previz2godot'))
import shotspec as ss  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('--timing', default='D:/video-studio-out/round3/audio/voice/e01-01.timing.json')
ap.add_argument('--out', default=str(HERE / 'shotspec.json'))
ap.add_argument('--models', default='lo', choices=['lo', 'hi'])
ap.add_argument('--handoff', action='store_true',
                help="shot 'e01-01-hands' for the hand-animation handoff: the reader plays the owner's Blender action "
                     "(models-anim/e01-01_reader.glb, action e01-01_reader), pinch-point attachments (Pinch_R/L on hand_r/l), no Godot IK")
a = ap.parse_args()
MD = 'models' if a.models == 'lo' else 'models-hi'
SID = 'e01-01-hands' if a.handoff else 'e01-01'
GRAB_WITH = 'Pinch_R' if a.handoff else 'Contact_R'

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
W['hands'] = word('hands', 1)
P = scene['palette']
DUR = scene['duration_s']
FPS = 24

# ------------------------------------------------------------------ set layout (Z up, metres; desk.sculta origin)
TOP = 0.92                                  # desk top height (desk.sculta)
BOOK = [-0.10, -0.13, TOP]                  # dictionary origin: the spine (hinge line) at the bottom cover; near the front edge
T, c, g, s = 0.072, 0.004, 0.0005, 0.0006   # dictionary.sculta: thickness, board, gap, sheet
READER = [-0.08, -0.49, 0.0]                # the reader's feet: in front of the desk, facing the book (+y)
READER_TURN = 180                           # the body faces -y; 180 turns it to the desk

objects, tracks, labels = [], [], []


def obj(name, parent=None, pos=(0, 0, 0), rot=(0, 0, 0), group='prop', shapes=(), model=None, **kw):
    o = {'name': name, 'parent': parent, 'pos': [round(v, 6) for v in pos], 'rot': [round(v, 4) for v in rot], 'group': group,
         'shapes': list(shapes)}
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


def norm(v):
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


def cross(a_, b_):
    return [a_[1] * b_[2] - a_[2] * b_[1], a_[2] * b_[0] - a_[0] * b_[2], a_[0] * b_[1] - a_[1] * b_[0]]


def euler_of(m):
    """rotation matrix -> Euler degrees for R = Rz Ry Rx (shotspec's convention)"""
    ry = math.asin(max(-1.0, min(1.0, -m[2][0])))
    rx = math.atan2(m[2][1], m[2][2])
    rz = math.atan2(m[1][0], m[0][0])
    return [math.degrees(rx), math.degrees(ry), math.degrees(rz)]


def hand_frame(f, palm=(0, 0, -1)):
    """anchor rotation: local +Y along the fingers f, local -Z toward the palm side"""
    y = norm(f)
    z = [-v for v in palm]
    z = norm([z[i] - y[i] * sum(y[j] * z[j] for j in range(3)) for i in range(3)])
    x = cross(y, z)
    return euler_of([[x[i], y[i], z[i]] for i in range(3)])


OAK, OAK_D, LEATHER, PAPER, EDGE = '#A37850', '#6B4A2E', '#80211F', '#FAF5E6', '#F2EBD4'
obj('Set', group='set')
obj('Desk', 'Set', group='set', model={'glb': f'{MD}/desk.glb'}, shapes=[
    box([1.10, 0.62, 0.035], [0, 0, 0.9025], OAK), box([0.98, 0.5, 0.02], [0, 0, 0.17], OAK)]
    + [box([0.045, 0.045, 0.885], [x, y, 0.4425], OAK_D) for x in (-0.5, 0.5) for y in (-0.26, 0.26)])
obj('Props', 'Set', group='set', model={'glb': f'{MD}/props.glb'}, shapes=[
    cyl(0.15, 0.022, [-0.40, 0.17, TOP + 0.011], P['low']), cyl(0.018, 0.40, [-0.37, 0.17, TOP + 0.21], '#B8BCC6'),
    cyl(0.12, 0.10, [-0.22, 0.11, TOP + 0.37], P['low']), cyl(0.084, 0.10, [0.40, 0.18, TOP + 0.05], P['found']),
    cyl(0.072, 0.10, [0.47, 0.02, TOP + 0.05], P['ink']), box([0.17, 0.24, 0.10], [0.10, 0.22, TOP + 0.05], '#33507F'),
    box([0.08, 0.08, 0.004], [0.34, -0.165, TOP + 0.002], '#FFDB5C')])

# ------------------------------------------------------------------ the dictionary (still until the hand takes it)
obj('Dictionary', 'Desk', pos=BOOK, group='lead')
m = lambda n: {'glb': f'{MD}/dictionary.glb', 'node': n}
obj('Book_Cover_Back', 'Dictionary', group='lead', model=m('Book_Cover_Back'), shapes=[box([0.2, 0.27, c], [0.1, 0, c / 2], LEATHER)])
obj('Book_Spine', 'Dictionary', group='lead', model=m('Book_Spine'), shapes=[box([0.0126, 0.27, T], [-0.0063, 0, T / 2], LEATHER)])
obj('Book_Cover_Front', 'Dictionary', pos=[0, 0, T / 2], group='lead', model=m('Book_Cover_Front'),
    shapes=[box([0.2, 0.27, c], [0.1, 0, T / 2 - c / 2], LEATHER)])
obj('Book_Pages_Left', 'Dictionary', pos=[0, 0, T / 2], group='lead', model=m('Book_Pages_Left'),
    shapes=[box([0.192, 0.262, T / 2 - c - g], [0.1, 0, (T / 2 - c - g) / 2 + g], EDGE)])
right_h = T / 2 - c - g - 6 * s
page_top = c + right_h
obj('Book_Pages_Right', 'Dictionary', group='lead', model=m('Book_Pages_Right'),
    shapes=[box([0.192, 0.262, right_h], [0.1, 0, c + right_h / 2], EDGE)])

# timing (seconds), anchored on the voice-over
REACH = (1.90, 3.35)                         # rest -> the cover's edge ("Picture your hands doing it")
PEEK = (5.85, 6.30, 7.30, 7.80)              # the cover lifts a little at "page one" and drops back at "Nobody does"
OPEN = (8.55, 9.75)                          # cover + left half of the pages swing over ("You opened it near the middle")
COVER_LET_GO = 9.17                          # the hand lets go past vertical (about 100 degrees); the cover falls the rest
TURNS = [([1], 10.40, 10.48, 0.60), ([2, 3, 4], 11.22, 11.30, 0.65), ([5], 12.15, 12.22, 0.60), ([6], 13.00, 13.07, 0.60)]
REL = 0.6127                                 # in_out_quad time fraction at which a page reaches 70 % of its turn (126 deg)
FINGER = (13.55, 14.05, 14.15, 14.65, 14.85, 15.35)   # to the top of the column, down to "quoit", pause, on to "quokka"

lift = -7.0
cov_keys = [[0, [0, 0, 0], 'in_out_sine'], [PEEK[0], [0, 0, 0], 'in_out_sine'], [PEEK[1], [0, lift, 0], 'in_out_sine'],
            [PEEK[2], [0, lift, 0], 'in_out_sine'], [PEEK[3], [0, 0, 0], 'in_out_cubic'], [OPEN[0], [0, 0, 0], 'in_out_cubic'], [OPEN[1], [0, -180, 0]]]
tracks.append({'object': 'Book_Cover_Front', 'prop': 'rot', 'keys': cov_keys})
if a.handoff:
    # between the grab_cover and release_cover markers the cover turns about its hinge with the pinch point (bake_shot.gd);
    # Book_Pages_Left turns with it
    next(o for o in objects if o['name'] == 'Book_Cover_Front')['meta'] = {
        'hinge_follow': GRAB_WITH, 'grab_marker': 'cover', 'grab_t': [REACH[1], COVER_LET_GO], 'hinge_axis': [0, 1, 0],
        'with': ['Book_Pages_Left']}
tracks.append({'object': 'Book_Pages_Left', 'prop': 'rot', 'keys': [[0, [0, 0, 0], 'in_out_cubic'], [OPEN[0], [0, 0, 0], 'in_out_cubic'], [OPEN[1], [0, -180, 0]]]})
tracks.append({'object': 'Book_Spine', 'prop': 'scale', 'keys': [[0, [1, 1, 1], 'in_out_cubic'], [OPEN[0], [1, 1, 1], 'in_out_cubic'], [OPEN[1], [1, 1, 0.42]]]})

page_turn = {}
for pages, t_grab, t0, ln in TURNS:
    for k in pages:
        page_turn[k] = (t_grab, t0, ln)
for k in range(1, 7):
    n = f'Book_Page_{k:02d}'
    t_grab, t0, ln = page_turn[k]
    t_rel = round(t0 + REL * ln, 3)
    obj(n, 'Dictionary', pos=[0, 0, T / 2 - g], group='second', model=m(n),
        shapes=[box([0.192, 0.262, s], [0.1, 0, -(k - 0.5) * s], PAPER)],
        meta={'sim': 'paper', 'hinge_axis': [0, 1, 0], 'flip_deg': -180, 'grab_with': GRAB_WITH, 'grab_t': [t_grab, t_rel],
              'grab_marker': f'page_{k:02d}'})
    tracks.append({'object': n, 'prop': 'rot', 'keys': [[0, [0, 0, 0], 'in_out_quad'], [t0, [0, 0, 0], 'in_out_quad'], [t0 + ln, [0, -180, 0]]]})
obj('Book_Ribbon', 'Dictionary', group='lead', model=m('Book_Ribbon'), shapes=[box([0.007, 0.055, 0.0006], [0.11, -0.157, 0.0003], P['mid'])])

# the found entry: a highlighter stroke grows under "quokka" on the right page when the VO says "nine out of ten"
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

# ------------------------------------------------------------------ contact anchors (empty objects on what the hand touches)
PAGE_F = [-1.0, 0.45, 0.0]                   # a page corner is pinched from the right, fingers toward the spine
anchors = {}


def anchor(name, parent, pos, f, palm=(0, 0, -1)):
    obj(name, parent, pos=pos, rot=hand_frame(f, palm), group='fx')
    anchors[name] = parent


anchor('Rest_R', 'Desk', [BOOK[0] + 0.29, BOOK[1] - 0.05, TOP], [-0.35, 1, 0])
anchor('Rest_L', 'Desk', [BOOK[0] - 0.30, BOOK[1] - 0.03, TOP], [0.35, 1, 0])
anchor('Grip_Cover', 'Book_Cover_Front', [0.196, -0.085, T / 2], [-1.0, 0.35, 0.0])
anchor('Block_Edge', 'Book_Pages_Right', [0.186, -0.10, page_top + 6 * s + 0.004], PAGE_F)
for k in range(1, 7):
    anchor(f'Grip_Page_{k:02d}', f'Book_Page_{k:02d}', [0.186, -0.105, -(k - 1) * s], PAGE_F)
ENTRY_F = [-0.45, 0.80, -0.40]               # the index finger points up the page, tilted down onto it
anchor('Entry_Top', 'Book_Pages_Right', [0.026, 0.088, page_top], ENTRY_F)
anchor('Entry_Quoit', 'Book_Pages_Right', [0.026, 0.0425, page_top], ENTRY_F)
anchor('Entry_Quokka', 'Book_Pages_Right', [0.026, 0.0075, page_top], ENTRY_F)

HAND_R = ['Rest_R', 'Grip_Cover', 'Block_Edge'] + [f'Grip_Page_{k:02d}' for k in range(1, 7)] + ['Entry_Top', 'Entry_Quoit', 'Entry_Quokka']
POSES = {   # finger curl on top of the idle clip's hand (1 = closed), pinch 0..1 (contact between index and thumb tips)
    'rest':  {'curl_thumb': 0.05, 'curl_index': 0.05, 'curl_middle': 0.10, 'curl_ring': 0.12, 'curl_pinky': 0.15, 'pinch': 0.0},
    'hold':  {'curl_thumb': 0.30, 'curl_index': 0.35, 'curl_middle': 0.45, 'curl_ring': 0.50, 'curl_pinky': 0.55, 'pinch': 0.6},
    'open':  {'curl_thumb': 0.15, 'curl_index': 0.20, 'curl_middle': 0.30, 'curl_ring': 0.35, 'curl_pinky': 0.40, 'pinch': 0.2},
    'pinch': {'curl_thumb': 0.40, 'curl_index': 0.45, 'curl_middle': 0.55, 'curl_ring': 0.60, 'curl_pinky': 0.65, 'pinch': 1.0},
    'point': {'curl_thumb': 0.55, 'curl_index': -0.05, 'curl_middle': 0.95, 'curl_ring': 1.00, 'curl_pinky': 1.00, 'pinch': 0.0},
}

# the right hand's schedule: (start of the move, end of the move, anchor it ends on, pose at the end, lift on the way)
seq = [(REACH[0], REACH[1], 'Grip_Cover', 'hold', 0.06), (COVER_LET_GO, 9.75, 'Block_Edge', 'open', 0.07)]
prev_end = 9.75
for pages, t_grab, t0, ln in TURNS:
    grip = f'Grip_Page_{pages[len(pages) // 2]:02d}'
    seq.append((max(prev_end + 0.12, t_grab - 0.30), t_grab, grip, 'pinch', 0.015))
    prev_end = t0 + REL * ln                 # let go at 70 % of the turn
    seq.append((prev_end, prev_end + 0.001, grip, 'open', 0.0))      # (pose change only: fingers open on release)
seq += [(FINGER[0], FINGER[1], 'Entry_Top', 'point', 0.05), (FINGER[2], FINGER[3], 'Entry_Quoit', 'point', 0.0),
        (FINGER[4], FINGER[5], 'Entry_Quokka', 'point', 0.0)]

wkeys = {n: [[0, 1.0 if n == 'Rest_R' else 0.0, 'in_out_sine']] for n in HAND_R}
pkeys = {k: [[0, v, 'in_out_sine']] for k, v in POSES['rest'].items()}
okeys = [[0, [0, 0, 0], 'in_out_sine']]
cur = 'Rest_R'
for t_a, t_b, to, pose, up in seq:
    if to != cur:
        for n in HAND_R:
            w0 = 1.0 if n == cur else 0.0
            w1 = 1.0 if n == to else 0.0
            if w0 or w1:
                wkeys[n] += [[t_a, w0, 'in_out_sine'], [t_b, w1, 'in_out_sine']]
        if up > 0:
            okeys += [[t_a, [0, 0, 0], 'in_out_sine'], [(t_a + t_b) / 2, [0, 0, up], 'in_out_sine'], [t_b, [0, 0, 0], 'in_out_sine']]
        cur = to
    for k, v in POSES[pose].items():
        pkeys[k] += [[t_a, pkeys[k][-1][1], 'in_out_sine'], [t_b if t_b - t_a > 0.05 else t_a + 0.10, v, 'in_out_sine']]

obj('HandTarget_R', 'Set', group='fx', follow={'anchors': HAND_R}, props={**POSES['rest'], 'offset': [0, 0, 0]})
obj('HandTarget_L', 'Set', group='fx', follow={'anchors': ['Rest_L']}, props={**POSES['rest'], 'offset': [0, 0, 0], 'w_Rest_L': 1.0})
for n, ks in wkeys.items():
    tracks.append({'object': 'HandTarget_R', 'prop': 'set:w_' + n, 'keys': ks})
for k, ks in pkeys.items():
    tracks.append({'object': 'HandTarget_R', 'prop': 'set:' + k, 'keys': ks})
tracks.append({'object': 'HandTarget_R', 'prop': 'set:offset', 'keys': okeys})

# ------------------------------------------------------------------ the reader (Mesh2Motion human 'base', CC0, 66 bones)
SKIN = '#D9AE90'
READER_KW = dict(clips={'idle': 'Idle_Subtle', 'look': 'Idle_Listening'}, xfade=0.6,
                 rig={'arms': [{'side': 'r', 'target': 'HandTarget_R', 'pole': 'Pole_R', 'contact': 'Contact_R'},
                               {'side': 'l', 'target': 'HandTarget_L', 'pole': 'Pole_L', 'contact': 'Contact_L'}],
                      'look': {'bone': 'head', 'target': 'HandTarget_R', 'limit_deg': 55}})
READER_GLB = 'models-hi/reader_base_m2m.glb'
if a.handoff:
    # the owner's export (round3/anim/e01-01_anim.blend -> export_anim.py); one action played from shot time 0.
    # Pinch points (BoneAttachment3D on hand_r / hand_l) carry the page grab handles and turn the cover.
    READER_GLB = 'models-anim/e01-01_reader.glb'
    # The grab point is each hand's pinch point (between the thumb and index tips in the Hand_pinch shape), the same point
    # as the Blender control IK_Hand_R/L; make_handoff.py writes it to grip_points.json (Godot skeleton rest space).
    GP = json.loads((Path(__file__).parent / 'grip_points.json').read_text(encoding='utf-8'))
    READER_KW = dict(clips={'anim': 'e01-01_reader'}, xfade=0.0,
                     attach=[{'bone': 'hand_r', 'name': 'Pinch_R', 'at_rest': [round(v, 5) for v in GP['r']['godot_skeleton']]},
                             {'bone': 'hand_l', 'name': 'Pinch_L', 'at_rest': [round(v, 5) for v in GP['l']['godot_skeleton']]}])
obj('Reader', 'Set', pos=READER, rot=[0, 0, READER_TURN], group='crowd',
    model={'glb': READER_GLB, 'material': {'color': '#C9B49C', 'roughness': 0.62}},
    shapes=[box([0.30, 0.17, 0.16], [0, 0, 0.94], SKIN), box([0.36, 0.20, 0.46], [0, 0, 1.2], SKIN),
            cyl(0.13, 0.88, [-0.095, 0, 0.44], SKIN), cyl(0.13, 0.88, [0.095, 0, 0.44], SKIN),
            cyl(0.09, 0.12, [0, 0, 1.46], SKIN), ball([0.18, 0.2, 0.24], [0, 0, 1.63], SKIN)],
    **READER_KW)
if a.handoff:
    tracks.append({'object': 'Reader', 'prop': 'clip', 'keys': [[0, 'anim']]})
else:
    tracks.append({'object': 'Reader', 'prop': 'clip', 'keys': [[0, 'idle'], [W['exactly'] + 1.5, 'look']]})
    obj('Pole_R', 'Reader', pos=[-0.60, 0.35, 0.75], group='fx')       # elbows out, down and back (reader-local: faces -y)
    obj('Pole_L', 'Reader', pos=[0.60, 0.35, 0.75], group='fx')
SHOULDER = {'R': [-0.16, -0.02, 1.37], 'L': [0.16, -0.02, 1.37]}   # reader-local
ARM_LEN = 0.62
for side in ('R', 'L'):
    obj(f'Reader_Arm{side}', 'Reader', pos=SHOULDER[side], group='crowd', stand_in_for='Reader',
        shapes=[box([0.07, 0.07, ARM_LEN], [0, 0, -ARM_LEN / 2], SKIN)])

# ------------------------------------------------------------------ camera
cam = [
    {'t': 0.0, 'position': [0.80, 0.22, 1.50], 'target': [-0.05, -0.25, 1.22], 'lens': 24, 'easing': 'in_out_sine'},
    {'t': 8.4, 'position': [0.74, 0.18, 1.46], 'target': [-0.06, -0.24, 1.18], 'lens': 25, 'easing': 'in_out_sine'},
    {'t': 13.70, 'position': [0.72, 0.16, 1.44], 'target': [-0.06, -0.23, 1.16], 'lens': 26, 'easing': 'step'},
    # cut: point of view from the reader's eyes (inside the head: its faces are culled), for the finger run and the word
    {'t': 13.75, 'position': [-0.075, -0.37, 1.585], 'target': [-0.065, -0.115, 0.975], 'lens': 40, 'easing': 'in_out_sine'},
    {'t': 21.0, 'position': [-0.072, -0.32, 1.45], 'target': [-0.065, -0.118, 0.975], 'lens': 45, 'easing': 'in_out_sine'},
    {'t': DUR, 'position': [-0.070, -0.30, 1.39], 'target': [-0.065, -0.118, 0.975], 'lens': 48, 'easing': 'in_out_sine'},
]

events = [{'t': REACH[1], 'name': 'hand_on_cover', 'sfx': 'tick_soft'}, {'t': round(OPEN[0] + 0.25, 3), 'name': 'book_opens', 'sfx': 'page_riffle'}]
events += [{'t': t0, 'name': f'page_turn_{i + 1}', 'sfx': 'page_turn' if i in (0, 2) else ''} for i, (_, _, t0, _) in enumerate(TURNS)]
events += [{'t': FINGER[5], 'name': 'finger_on_quokka'}, {'t': W['quokka'], 'name': 'callout_quokka'}, {'t': W['nine'], 'name': 'highlight'},
           {'t': W['correctly'], 'name': 'cut_word'}]

spec = {
    'format': 'shotspec/1', 'id': SID, 'title': scene['beat'], 'fps': FPS, 'duration_s': DUR, 'up': 'z', 'units': 'm',
    'source': {'scenes': 'scripts/ep01.scenes.json', 'scene': 'e01-01', 'voice_timing': Path(a.timing).name, 'anchors': W,
               'models': a.models},
    'floor': True, 'floor_color': P['bg'],
    'camera': {'sensor_mm': 36, 'keys': cam},
    'objects': objects, 'tracks': tracks, 'labels': labels, 'events': sorted(events, key=lambda e: e['t']),
    'palette': P,
}

# ------------------------------------------------------------------ previz arms: a box from each shoulder to its hand target
tmp = Path(a.out).with_suffix('.tmp.json')
tmp.write_text(json.dumps(spec), encoding='utf-8')
sp = ss.Spec(tmp)
arm_keys = {'R': ([], []), 'L': ([], [])}
for f in range(sp.frames):
    t = f / FPS
    wa = sp.world_all(t)
    rb, ro = wa['Reader'][0]
    for side in ('R', 'L'):
        tb, to_ = wa[f'HandTarget_{side}'][0]
        sh = [ro[i] + sum(rb[i][j] * SHOULDER[side][j] for j in range(3)) for i in range(3)]
        d = [to_[i] - sh[i] for i in range(3)]
        dl = [sum(rb[j][i] * d[j] for j in range(3)) for i in range(3)]       # into reader-local axes (rb is a rotation)
        L = math.sqrt(sum(v * v for v in dl))
        u = norm(dl)
        v0 = [0, 0, -1]
        ax = cross(v0, u)
        sa, ca = math.sqrt(sum(x * x for x in ax)), sum(v0[i] * u[i] for i in range(3))
        if sa < 1e-9:
            R = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
        else:
            k = [x / sa for x in ax]
            K = [[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]
            K2 = ss.mat_mul(K, K)
            R = [[(1 if i == j else 0) + sa * K[i][j] + (1 - ca) * K2[i][j] for j in range(3)] for i in range(3)]
        arm_keys[side][0].append([round(t, 5), [round(x, 3) for x in euler_of(R)]])
        arm_keys[side][1].append([round(t, 5), [1, 1, round(L / ARM_LEN, 4)]])
tmp.unlink()
for side in ('R', 'L'):
    tracks.append({'object': f'Reader_Arm{side}', 'prop': 'rot', 'keys': arm_keys[side][0]})
    tracks.append({'object': f'Reader_Arm{side}', 'prop': 'scale', 'keys': arm_keys[side][1]})

Path(a.out).write_text(json.dumps(spec, indent=1), encoding='utf-8')
print('wrote', a.out, len(objects), 'objects', len(tracks), 'tracks', len(labels), 'labels', len(cam), 'camera keys', 'models', a.models)

# timeline.json for the overlay page (samples/kit/kit.js loadTimeline): events by name, every spoken word, sentences
tl = {'id': SID, 'duration': DUR, 'fps': FPS, 'frames': int(round(DUR * FPS)),
      'events': {**{k: v for k, v in W.items()}, **{e['name']: e['t'] for e in events}},
      'words': [{'w': x['w'], 'start': x['start'], 'end': x['end'], 'scene': 'e01-01'} for s_ in tim['sentences'] for x in s_['words']],
      'sentences': [{'text': s_['text'], 'start': s_['start'], 'end': s_['end']} for s_ in tim['sentences']],
      'sfx': [{'name': e['sfx'], 't': e['t']} for e in sorted(events, key=lambda e: e['t']) if e.get('sfx')],
      'music': [{'cue': scene.get('music', {}).get('cue', 'C1') if isinstance(scene.get('music'), dict) else 'C1', 'from': 0.0, 'to': DUR}]}
(Path(a.out).parent / 'timeline.json').write_text(json.dumps(tl, indent=1), encoding='utf-8')
print('wrote timeline.json', len(tl['words']), 'words', len(tl['sfx']), 'sfx')
