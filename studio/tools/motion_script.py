"""Movements of a person as text: read a clip off its rig, change it, keep it as a script, play it on any of our people.

    python -I tools/motion_script.py read --mesh2motion FOLDER [--jobs 4]      every clip in it -> studio/motions/human
    python -I tools/motion_script.py read --mixamo FOLDER [--jobs 4]           every .fbx in it -> <STUDIO_OUT>/motions/mixamo
    python -I tools/motion_script.py read --unimate "An object jogs forward." --name jog_uni [--seed 2] [--loop]
    python -I tools/motion_script.py find walk tired                           the scripts whose name or description has these words
    python -I tools/motion_script.py show walk_brisk                           where it comes from and what is changed in it
    python -I tools/motion_script.py play MODEL.glb --out X.glb --scripts walk_brisk,mixamo/jab_cross+tired
    python -I tools/motion_script.py styles                                    the styles that can be put on any of them

A style (studio/motions/styles.json) is a list of changes with a name. `jab_cross+tired` is jab_cross in that style, and
`walk+old+waving` has two, done in order. Nothing is written for it: it is made when it is played.

A script (schemas/motion_script.v1.json) holds the clip itself, or takes another script and changes it:
    {"format": "motion_script.v1", "name": "walk_tired", "from": "walk", "changes": [{"pace": 0.8}, {"turn": "back", "by": [-14, 0, 0]}]}
The clip: `hips` [[second, forward, up, right], ...] in hundredths of the hips' height; `joints` {joint: [[second, bend, turn, tilt], ...]}
in degrees from the rest pose, as seen from the bone it hangs on. Bend swings a hanging limb forward and leans an upright part back;
turn goes to the left; tilt leans an upright part to the right. Between two keys a joint turns evenly.

Changes, done in order:
    {"pace": 1.2}                         faster (or slower, under 1)
    {"stride": 1.15}                      longer or shorter steps, the feet at the same height ("walks": true: only if it is a walk or a run)
    {"size": "arms", "by": 1.4}           a part's movement larger or smaller around its middle pose
    {"turn": "head", "by": [b, t, t]}     turn a part further, for the whole clip or "during": [0.2, 0.8] of it; "times": 2 does it
                                          that often and comes back in between (a nod), "every": 0.6 once in so many
                                          seconds; "upright": true only as far as the chest is upright, so not lying down. `back` shares the turn over the spine; a
                                          part without a side (arm, thigh) is turned on both sides, the right one mirrored
    {"hips": [forward, up, right]}        shift the hips, in hundredths of their height
    {"repeat": 3}                         a clip that repeats, this many times over: room for a wave during a walk
    {"at_least": 4}                       a clip that repeats, as many times over as it takes to last so many seconds
    {"borrow": "upper", "from": "greeting", "during": [0.2, 0.8]}
                                          take a part's movement from another script of the same rig, stretched to fit
    {"mirror": true}                      left becomes right
    {"trim": [0.1, 0.6]}                  only this part of the clip

Licences. Scripts read from Mesh2Motion are CC0 and live in the repo. Mixamo's clips may be used in a video but their data may
not be passed on, and UniMate's weights are not for commercial use: scripts read from either stay out of every git folder.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import retarget_clips as R       # noqa: E402
import rig_clips as rc           # noqa: E402
from paths import P, STUDIO      # noqa: E402

FORMAT = 'motion_script.v1'
FPS = R.FPS
FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky')
LICENCE = {'mesh2motion': 'CC0 1.0 (Mesh2Motion)',
           'mixamo': 'Mixamo (Adobe): free to use in a video; the data may not be passed on',
           'unimate': 'made with UniMate weights, CC BY-NC 4.0: not for commercial use'}
SIDED = {'shoulder': ('clavicle_{s}', '{S}Shoulder', 'collar_{s}'), 'arm': ('upperarm_{s}', '{S}Arm', 'upper_{s}'),
         'forearm': ('lowerarm_{s}', '{S}ForeArm', 'fore_{s}'), 'hand': ('hand_{s}', '{S}Hand', 'hand_{s}'),
         'thigh': ('thigh_{s}', '{S}UpLeg', 'thigh_{s}'), 'shin': ('calf_{s}', '{S}Leg', 'calf_{s}'),
         'foot': ('foot_{s}', '{S}Foot', 'foot_{s}'), 'toe': ('ball_{s}', '{S}ToeBase', 'toe_{s}'), 'toe_tip': ('ball_leaf_{s}', '{S}Toe_End', None)}
MIDDLE = {'hips': ('pelvis', 'Hips', 'hips'), 'spine_1': ('spine_01', 'Spine', 'spine_a'), 'spine_2': ('spine_02', 'Spine1', 'spine_b'),
          'spine_3': ('spine_03', 'Spine2', 'chest'), 'neck': ('neck_01', 'Neck', 'neck'), 'head': ('head', 'Head', 'head')}
GROUPS = {'back': ['spine_1', 'spine_2', 'spine_3'], 'arms': ['arm', 'forearm'], 'legs': ['thigh', 'shin'], 'hands': ['hand'],
          'fingers': [f'{f}_{n}' for f in FINGERS for n in (1, 2, 3)]}
GROUPS['upper'] = [*GROUPS['back'], 'neck', 'head', 'shoulder', *GROUPS['arms'], 'hand', *GROUPS['fingers']]
BODY = {'hips': 'hips', 'chest': 'spine_3', 'neck': ['neck'], 'head': 'head', 'sides': 'lr', 'knees': True, 'collar': 'shoulder_{s}',
        'legs': R._legs(leg=['thigh_{s}', 'shin_{s}', 'foot_{s}', 'toe_{s}']), 'floor': {'leg': ['toe_{s}', 'toe_tip_{s}']},
        'arm': ['arm_{s}', 'forearm_{s}', 'hand_{s}', 'middle_1_{s}'], 'finger': '{f}_{k}_{s}'}


def joints(rig):
    """[(our name, the rig's name, the joint it hangs on)], the hips first"""
    k = ('mesh2motion', 'mixamo', 'unimate').index(rig)
    out, up = [], None
    for ours, names in MIDDLE.items():
        out.append((ours, names[k], up)); up = ours
    for s, word in (('l', 'Left'), ('r', 'Right')):
        for chain, up in ((('shoulder', 'arm', 'forearm', 'hand'), 'spine_3'), (('thigh', 'shin', 'foot', 'toe', 'toe_tip'), 'hips')):
            for j in chain:
                if SIDED[j][k]:
                    out.append((f'{j}_{s}', SIDED[j][k].format(s=s, S=word), up)); up = f'{j}_{s}'
        for f in FINGERS if rig != 'unimate' else ():
            up = f'hand_{s}'
            for n in (1, 2, 3):
                out.append((f'{f}_{n}_{s}', f'{f}_0{n}_{s}' if k == 0 else f'{word}Hand{f.title()}{n}', up)); up = f'{f}_{n}_{s}'
        if rig == 'unimate':                               # a point in the palm, for the hand to point at
            out.append((f'middle_1_{s}', f'tip_{s}', f'hand_{s}'))
    return out


# ---------------------------------------------------------------- where the scripts are
def repo_dir():
    return STUDIO / 'motions' / 'human'


def private_dir():
    """scripts that may not go into a public repo"""
    return Path(P('MOTION_SCRIPTS', str(Path(P('STUDIO_OUT')) / 'motions')))


def folders():
    return [repo_dir(), private_dir() / 'unimate', private_dir() / 'mixamo']


def plain(name):
    return re.sub(r'[^a-z0-9]+', '_', str(name).lower()).strip('_')


def path_of(name):
    """a script by name; `mixamo/walking` looks only in that folder"""
    where, _, n = str(name).rpartition('/')
    for d in folders():
        f = d / f'{plain(n)}.json'
        if (not where or d.name == where) and f.exists():
            return f
    raise ValueError(f'no motion script "{name}"')


def index(folder):
    f = Path(folder) / 'index' / 'index.json'
    return json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}


def write_index(folder):
    """what is in a folder, on one page: {name: [description, seconds, loops, from]}"""
    out = {}
    for f in sorted(Path(folder).glob('*.json')):
        d = json.loads(f.read_text(encoding='utf-8'))
        whole = resolve(d)[0] if d.get('from') and Path(folder) == repo_dir() else d
        out[f.stem] = [d.get('about', ''), whole.get('length_s'), whole.get('loops'), d.get('from') or whole.get('rig')]
    (Path(folder) / 'index').mkdir(exist_ok=True)
    (Path(folder) / 'index' / 'index.json').write_text('{\n' + ',\n'.join(f'{json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in out.items()) + '\n}\n',
                                                      encoding='utf-8', newline='\n')
    return out


def available():
    """{name: description} of every script that can be played, the repo's first"""
    out = {}
    for d in folders():
        for k, v in index(d).items():
            out.setdefault(k, v[0])
    return out


def styles():
    """{name: {about, changes}}"""
    return json.loads((STUDIO / 'motions' / 'styles.json').read_text(encoding='utf-8'))


def split(name):
    """`walk+tired` -> ('walk', ['tired'])"""
    base, *more = (x.strip() for x in str(name).split('+'))
    return base, [plain(x) for x in more]


def problem(name):
    """why this name, with its styles, can not be played, or None"""
    try:
        path_of(split(name)[0])
        if '+' in str(name):
            motion(name)
    except ValueError as err:
        return str(err)
    return None


def styled(name):
    """a script made of another one and the changes of its styles"""
    base, wanted = split(name)
    known, d = styles(), load(base)
    rig, changes = resolve(d)[0]['rig'], []
    for s in wanted:
        if s not in known:
            raise ValueError(f'no style "{s}" ({", ".join(known)})')
        for c in known[s]['changes']:
            if isinstance(c.get('from'), dict):            # one script for each rig
                if rig not in c['from']:
                    raise ValueError(f'the style {s} can not be put on a script read from {rig}')
                c = {**c, 'from': c['from'][rig]}
            changes.append(c)
    return {'format': FORMAT, 'name': '__'.join([d['name'], *wanted]), 'about': ', '.join([d.get('about', ''), *(known[s]['about'] for s in wanted)]),
            'from': base, 'changes': changes, **({'in_air': True} if d.get('in_air') else {})}


def load(name):
    if '+' in str(name):
        return styled(name)
    f = path_of(name)
    d = json.loads(f.read_text(encoding='utf-8'))
    if d.get('format') != FORMAT:
        raise ValueError(f'{f.name}: not a {FORMAT}')
    return d


def resolve(d, seen=()):
    """(the script that holds the clip, all changes in order)"""
    if d.get('name') in seen:
        raise ValueError(f'{d["name"]} is made from itself')
    if not d.get('from'):
        return d, list(d.get('changes', []))
    base, ch = resolve(load(d['from']), (*seen, d.get('name')))
    return base, ch + list(d.get('changes', []))


def in_git(folder):
    return any((p / '.git').exists() for p in (Path(folder).resolve(), *Path(folder).resolve().parents))


def rig_file(rig):
    return (STUDIO / 'motions' / 'rigs' if rig == 'mesh2motion' else private_dir() / 'rigs') / f'{rig}.json'


# ---------------------------------------------------------------- turns
def to_quat(vec):
    """rows of (bend, turn, tilt) in degrees -> quaternions x y z w"""
    v = np.radians(np.asarray(vec, float).reshape(-1, 3))[:, ::-1]
    a = np.linalg.norm(v, axis=1, keepdims=True)
    return np.concatenate([v * np.where(a > 1e-9, np.sin(a / 2) / np.maximum(a, 1e-9), 0.5), np.cos(a / 2)], 1)


def to_vec(m):
    q = np.array([rc.mat_quat(x) for x in m], float)
    q = np.where(q[:, 3:] < 0, -q, q)
    s = np.linalg.norm(q[:, :3], axis=1, keepdims=True)
    return np.degrees(q[:, :3] / np.maximum(s, 1e-12) * 2 * np.arctan2(s, q[:, 3:]))[:, ::-1]


def turn_by(vec):
    return R.quats_mats(to_quat(vec))


def between(t, q, ts):
    """the turns at times ts of a track with keys at t"""
    if len(t) == 1:
        return np.repeat(q, len(ts), 0)
    a = np.clip(np.searchsorted(t, ts, side='right') - 1, 0, len(t) - 2)
    f = np.clip((ts - t[a]) / np.maximum(t[a + 1] - t[a], 1e-9), 0, 1)[:, None]
    b = np.where((q[a] * q[a + 1]).sum(1, keepdims=True) < 0, -q[a + 1], q[a + 1])
    out = q[a] * (1 - f) + b * f
    return out / np.linalg.norm(out, axis=1, keepdims=True)


def thin(ts, far):
    """the few keys that keep a track within its limit: `far(keys)` says how many limits each frame is off"""
    keys = [0, len(ts) - 1] if len(ts) > 1 else [0]
    while len(keys) < len(ts):
        off = far(np.array(keys))
        add = [a + int(np.argmax(off[a:b + 1])) for a, b in zip(keys, keys[1:]) if off[a:b + 1].max() > 1]
        if not add:
            break
        keys = sorted(set(keys) | set(add))
    return np.array(keys)


# ---------------------------------------------------------------- clip <-> script
def frames_at(clip, seconds):
    """play_at(times) for a clip that is there as frames"""
    def play_at(times):
        out = {}
        for b, (r, p) in clip.items():
            t = np.linspace(0, seconds, len(p))
            q = np.array([rc.mat_quat(x) for x in r], float)
            out[b] = R.quats_mats(between(t, q, times)), np.stack([np.interp(times, t, p[:, k]) for k in range(3)], 1)
        return out
    return play_at


def to_script(play_at, rest, rig, name, seconds, about='', source='', turn_limit=0.8, place_limit=0.25):
    """read a clip (`play_at(times)` -> {bone: (turns, places)}) off its rig as a script; the way that a repeating clip goes is
    taken out and noted"""
    js = [(o, n, up) for o, n, up in joints(rig) if n in rest]
    still = {o: (np.eye(3)[None], rest[n][1]) for o, n, _ in js}

    def named(times):
        c = play_at(times)
        return {o: (c[n][0] @ rest[n][0][0].T, c[n][1]) for o, n, _ in js}
    clip, seconds, loops, go = R.whole(named, seconds, BODY, still, travels=True)
    since, hip, tall = {o: v[0] for o, v in clip.items()}, clip['hips'][1], still['hips'][1][0, 1]
    ts = np.linspace(0, seconds, len(hip))
    hip = (hip - still['hips'][1][0]) / tall * 100
    if not loops:
        hip = hip - hip[0] * [1, 0, 1]
    else:
        hip = hip - hip.mean(0) * [1, 0, 1]
    k = thin(ts, lambda k: np.max([np.abs(np.interp(ts, ts[k], hip[k, a]) - hip[:, a]) for a in range(3)], 0) / place_limit)
    num = lambda v, d: [0 if x == 0 else int(x) if x == int(x) else x for x in (round(float(x), d) for x in v)]
    d = {'format': FORMAT, 'name': name, 'about': about, 'rig': rig, 'source': source, 'licence': LICENCE[rig],
         'length_s': round(seconds, 4), 'loops': bool(loops)}
    if R.AFLOAT.search(name):
        d['in_air'] = True
    if np.any(go):
        d['travel'] = num(go[[0, 2]] / tall * 100, 1)
    d['hips'] = [num([ts[i]], 3) + num(hip[i], 2) for i in k]
    d['joints'] = {}
    for o, _, up in js:
        local = since[o] if up is None else np.swapaxes(since[up], 1, 2) @ since[o]
        vec = np.round(to_vec(local), 1)
        q = to_quat(vec)
        k = thin(ts, lambda k: np.degrees(2 * np.arccos(np.clip(np.abs((between(ts[k], q[k], ts) * q).sum(1)), 0, 1))) / turn_limit)
        if len(k) == 2 and np.abs(vec[0] - vec[-1]).max() < turn_limit / 2:
            k = k[:1]
        if len(k) > 1 or np.abs(vec[0]).max() >= 0.3:
            d['joints'][o] = [num([ts[i]], 3) + num(vec[i], 1) for i in k]
    return d


def dump(d):
    """one joint a line, so that a person can read it and git can show what changed"""
    lines = []
    for k, v in d.items():
        if k == 'joints':
            lines.append(' "joints": {\n' + ',\n'.join(f'  {json.dumps(j)}: {json.dumps(x)}' for j, x in v.items()) + '\n }')
        elif k == 'changes':
            lines.append(' "changes": [\n' + ',\n'.join(f'  {json.dumps(x)}' for x in v) + '\n ]')
        else:
            lines.append(f' {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}')
    return '{\n' + ',\n'.join(lines) + '\n}\n'


KINDS = ('pace', 'stride', 'size', 'turn', 'hips', 'mirror', 'trim', 'repeat', 'at_least', 'borrow')


def share(x, c, soft_ends=False):
    """how much of a change there is at each part x of the clip: all of it, or during [a, b] of it with soft ends"""
    a, b = c.get('during', (0, 1))
    if not 0 <= a < b <= 1:
        raise ValueError('during is [start, end], two parts of the clip between 0 and 1')
    if c.get('times'):
        return np.where((x >= a) & (x <= b), np.sin(np.pi * int(c['times']) * (x - a) / (b - a)) ** 2, 0)
    if 'during' not in c and not soft_ends:
        return np.ones(len(x))
    soft = 0.2 * (b - a)
    into = R.ease((x - a) / soft) if a > 0 or soft_ends else 1
    return np.minimum(into, R.ease((b - x) / soft) if b < 1 or soft_ends else 1) * np.ones(len(x))


class Motion:
    """a clip taken apart: every joint's turn on the one above it, and the path of the hips"""
    def __init__(self, d, rig=None):
        r = rig or json.loads(rig_file(d['rig']).read_text(encoding='utf-8'))
        self.up = {j: v[0] for j, v in r['joints'].items()}
        self.at = {j: np.array(v[1:], float) for j, v in r['joints'].items()}
        self.tall, self.loops, self.seconds = self.at['hips'][1], bool(d['loops']), float(d['length_s'])
        self.in_air = bool(d.get('in_air'))
        n = max(2, int(round(self.seconds * FPS)))
        ts = np.linspace(0, self.seconds, n + 1)
        h = np.array(d['hips'], float)
        self.hip = np.stack([np.interp(ts, h[:, 0], h[:, a]) for a in (1, 2, 3)], 1) * self.tall / 100
        self.turn = {}
        for j in self.up:
            k = np.array(d['joints'].get(j, [[0, 0, 0, 0]]), float)
            self.turn[j] = R.quats_mats(between(k[:, 0], to_quat(k[:, 1:]), ts))

    def frames(self):
        return len(self.hip)

    def world(self):
        """{joint: (how far it has turned from rest, where it is)}"""
        out = {}
        for j, up in self.up.items():
            if up is None:
                out[j] = self.turn[j], self.at[j] + self.hip
            else:
                r, p = out[up]
                out[j] = r @ self.turn[j], p + r @ (self.at[j] - self.at[up])
        return out

    def rest(self):
        return {j: (np.eye(3)[None], p[None]) for j, p in self.at.items()}

    def resample(self, where):
        """the clip at these fractional frames"""
        a = np.clip(np.floor(where).astype(int), 0, self.frames() - 2)
        f = (where - a)[:, None]
        self.hip = self.hip[a] * (1 - f) + self.hip[a + 1] * f
        for j, m in self.turn.items():
            q = np.array([rc.mat_quat(x) for x in m], float)
            self.turn[j] = R.quats_mats(between(np.arange(len(m), dtype=float), q, where))

    def parts(self, word):
        """[(joint, share of the turn, mirrored)] a word stands for"""
        if word in self.up:
            return [(word, 1.0, False)]
        out = []
        side = word[-2:] if word[-2:] in ('_l', '_r') else ''              # arms_l: the left arm's part of the group
        names = GROUPS.get(word[:-2] if side else word, [word])
        for n in names:
            if n in self.up:
                out.append((n, 1 / 3 if word == 'back' else 1.0, False))
            else:
                out += [(f'{n}_{s}', 1.0, s == 'r') for s in (side[1:] or 'lr') if f'{n}_{s}' in self.up]
        if not out:
            raise ValueError(f'no joint or part "{word}" (joints: {", ".join(j for j in self.up if not j.startswith(FINGERS))}; parts: {", ".join(GROUPS)})')
        return out

    # -------- the changes
    def change(self, c):
        kinds = [k for k in KINDS if k in c]
        if len(kinds) != 1 or set(c) - {kinds[0], 'by', 'during', 'times', 'every', 'upright', 'walks', 'from'}:
            raise ValueError(f'a change is one of {", ".join(KINDS)}: {json.dumps(c)}')
        getattr(self, 'do_' + kinds[0])(c)

    def do_pace(self, c):
        x = float(c['pace'])
        if not 0.2 <= x <= 5:
            raise ValueError('pace is 0.2 to 5')
        self.seconds /= x
        self.resample(np.linspace(0, self.frames() - 1, max(2, int(round(self.seconds * FPS))) + 1))

    def do_trim(self, c):
        a, b = c['trim']
        if not 0 <= a < b <= 1:
            raise ValueError('trim is [start, end], two parts of the clip between 0 and 1')
        n = self.frames() - 1
        self.seconds *= b - a
        self.resample(np.linspace(a * n, b * n, max(2, int(round(self.seconds * FPS))) + 1))
        self.loops = self.loops and (a, b) == (0, 1)

    def do_mirror(self, c):
        if not c['mirror']:
            return
        M = np.diag([1.0, 1, -1])
        other = lambda j: j[:-1] + {'l': 'r', 'r': 'l'}[j[-1]] if j[-2:] in ('_l', '_r') else j
        self.turn = {j: M @ self.turn[other(j)] @ M for j in self.up}
        self.hip = self.hip * [1, 1, -1]

    def do_hips(self, c):
        self.hip = self.hip + np.array(c['hips'], float) * self.tall / 100

    def do_size(self, c):
        x = float(c['by'])
        for j, _, _ in self.parts(c['size']):
            q = np.array([rc.mat_quat(m) for m in self.turn[j]], float)
            q *= np.where((q * q[0]).sum(1, keepdims=True) < 0, -1, 1)
            mid = R.quats_mats((q.mean(0) / np.linalg.norm(q.mean(0)))[None])[0]
            self.turn[j] = mid @ turn_by(to_vec(mid.T @ self.turn[j]) * x)

    def do_turn(self, c):
        if c.get('every'):
            a, b = c.get('during', (0, 1))
            c = {**c, 'times': max(1, round((b - a) * self.seconds / float(c['every'])))}
        much = share(np.linspace(0, 1, self.frames()), c)
        if c.get('upright'):
            much = much * self.upright()
        word = {'arms': 'arm', 'legs': 'thigh', 'hands': 'hand'}.get(c['turn'], c['turn'])
        for j, part, other in self.parts(word):
            by = np.array(c['by'], float) * part * ([1, -1, -1] if other else [1, 1, 1])
            self.turn[j] = turn_by(much[:, None] * by) @ self.turn[j]

    def upright(self):
        """for each frame: 1 with the chest upright, 0 from about 65 degrees off it"""
        return np.clip((self.world()['spine_3'][0][:, 1, 1] - 0.4) / 0.4, 0, 1)

    def do_repeat(self, c):
        n = int(c['repeat'])
        if not self.loops or not 1 <= n <= 20:
            raise ValueError('repeat is 1 to 20, for a clip that repeats')
        self.again(n)

    def do_at_least(self, c):
        s = float(c['at_least'])
        if not 0 < s <= 30:
            raise ValueError('at_least is up to 30 seconds')
        if self.seconds < s and self.loops:
            self.again(int(np.ceil(s / self.seconds - 1e-6)))
        elif self.seconds < 0.6 * s:
            raise ValueError(f'too short for this: it plays once, in {self.seconds:.1f} s, and {s:g} s are needed')

    def again(self, n):
        again = lambda v: np.concatenate([v[:-1]] * n + [v[-1:]])
        self.hip, self.seconds = again(self.hip), self.seconds * n
        self.turn = {j: again(m) for j, m in self.turn.items()}

    def do_borrow(self, c):
        other = motion(c['from'])
        if other.rig != self.rig:
            raise ValueError(f'{c["from"]} was read from {other.rig}, this one from {self.rig}: their bones rest differently')
        x = np.linspace(0, 1, self.frames())
        a, b = c.get('during', (0, 1))
        much = share(x, c, soft_ends=self.loops and not other.loops) * (self.upright() if c.get('upright') else 1)
        times = max(1, round((b - a) * self.seconds / other.seconds)) if other.loops else 1
        at = np.clip((x - a) / (b - a), 0, 1) * times
        at = np.where(at >= times, 1.0, at % 1.0) * (other.frames() - 1)
        t = np.arange(other.frames(), dtype=float)
        for j, _, _ in self.parts(c['borrow']):
            q = np.array([rc.mat_quat(m) for m in self.turn[j]], float)
            p = between(t, np.array([rc.mat_quat(m) for m in other.turn[j]], float), at)
            p = np.where((q * p).sum(1, keepdims=True) < 0, -p, p)
            q = q * (1 - much[:, None]) + p * much[:, None]
            self.turn[j] = R.quats_mats(q / np.linalg.norm(q, axis=1, keepdims=True))

    def steps(self):
        """is it a walk or a run: on its feet, and one foot goes forward while the other goes back"""
        W = self.world()
        a, b = (W[f'foot_{s}'][1][:, 0] - W['hips'][1][:, 0] for s in 'lr')
        up = W['hips'][1][:, 1].min() > 0.55 * self.tall and W['spine_3'][0][:, 1, 1].min() > 0.4
        return bool(self.loops and up and min(np.ptp(a), np.ptp(b)) > 0.2 * self.tall and np.corrcoef(a, b)[0, 1] < -0.3)

    def do_stride(self, c):
        """the feet go further before and behind the hips; the hips come down where the legs would be too short"""
        if c.get('walks') and not self.steps():
            return
        x, W, goal = float(c['stride']), self.world(), {}
        drop = np.zeros(self.frames())
        for s in 'lr':
            h, f = W[f'thigh_{s}'][1], W[f'foot_{s}'][1]
            goal[s] = h + (f - h) * [x, 1, 1]
            leg = sum(np.linalg.norm(self.at[f'{b}_{s}'] - self.at[f'{a}_{s}']) for a, b in (('thigh', 'shin'), ('shin', 'foot'))) * 0.998
            v = goal[s] - h
            drop = np.maximum(drop, -v[:, 1] - np.sqrt(np.maximum(leg ** 2 - v[:, 0] ** 2 - v[:, 2] ** 2, 0)))
        if drop.max() > 0:
            drop, n = np.maximum(drop, 0), len(drop) - 1
            drop = R.smooth_max(np.concatenate([drop[:-1], drop[:-1], drop]), 3)[n:2 * n + 1] if self.loops else R.smooth_max(drop, 3)
        self.hip[:, 1] -= drop
        unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)
        dot = lambda a, b: (a * b).sum(1, keepdims=True)
        for s in 'lr':
            hip, knee, foot = (W[f'{j}_{s}'][1] - [0, 1, 0] * drop[:, None] for j in ('thigh', 'shin', 'foot'))
            l1, l2 = np.linalg.norm(knee - hip, axis=1, keepdims=True), np.linalg.norm(foot - knee, axis=1, keepdims=True)
            way = goal[s] - hip
            far = np.clip(np.linalg.norm(way, axis=1, keepdims=True), np.abs(l1 - l2) * 1.001, (l1 + l2) * 0.9995)
            way, was = unit(way), unit(foot - hip)
            side = knee - hip - dot(knee - hip, was) * was                # the way the knee points now
            side = unit(side - dot(side, way) * way)
            along = (l1 ** 2 + far ** 2 - l2 ** 2) / (2 * far)
            new = hip + way * along + side * np.sqrt(np.maximum(l1 ** 2 - along ** 2, 0))
            end = hip + way * far
            thigh = swing(knee - hip, new - hip) @ W[f'thigh_{s}'][0]
            shin = swing(foot - knee, end - new) @ W[f'shin_{s}'][0]
            up = self.up[f'thigh_{s}']
            self.turn[f'thigh_{s}'] = np.swapaxes(W[up][0], 1, 2) @ thigh
            self.turn[f'shin_{s}'] = np.swapaxes(thigh, 1, 2) @ shin
            self.turn[f'foot_{s}'] = np.swapaxes(shin, 1, 2) @ W[f'foot_{s}'][0]


def swing(a, b):
    """the shortest turns that point a's rows along b's"""
    a, b = (v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9) for v in (a, b))
    q = np.concatenate([np.cross(a, b), 1 + (a * b).sum(1, keepdims=True)], 1)
    q = np.where(np.linalg.norm(q, axis=1, keepdims=True) < 1e-6, [0, 0, 1, 0], q)
    return R.quats_mats(q / np.linalg.norm(q, axis=1, keepdims=True))


def motion(name_or_script):
    d = load(name_or_script) if isinstance(name_or_script, str) else name_or_script
    base, changes = resolve(d)
    m = Motion(base)
    m.rig, m.licence = base['rig'], base['licence']
    for c in changes:
        m.change(c)
    m.in_air = d.get('in_air', m.in_air)
    return m


def body_for(rig):
    b = dict(BODY)
    if rig == 'unimate':
        b.pop('finger'); b['floor'] = {'leg': ['toe_{s}']}
    return b


def clip_name(name, rig):
    """starts with the mark of where the movement was read from (clip_source.MARK), so that it is reported and credited like it"""
    return {'mesh2motion': 'm2m_scr_', 'unimate': 'uni_scr_', 'mixamo': 'mix_scr_'}[rig] \
        + '__'.join(plain(x) for x in str(name).rpartition('/')[2].split('+'))


def edits_for(name, extra):
    """the changes an edit file's "clips" makes on a played name: those for its script (walk) first, then those for exactly
    this name (walk+tired), so an edit of the walk also goes on every styled walk"""
    extra = extra or {}
    base = split(name)[0]
    return list(extra.get(base) or []) + (list(extra.get(name) or []) if name != base else [])


def play_on(model, out, names, stands=(), extra=None):
    """add scripts to a character as clips; returns {name: {clip, length_s, loops, speed_mps, licence}}. `stands`: those in
    which it only stands, on straighter legs than the clip's own. `extra`: {name: [changes]} made on top of a script for this
    character only (its edit file's "clips", tools/char_edit.py); the clip keeps its name"""
    got = {n: motion(n) for n in names}
    mine = {n: edits_for(n, extra) for n in names}
    for n, ch in mine.items():
        for c in ch:
            got[n].change(c)
    doc, binc = rc.read_glb(model)
    new = {n: clip_name(n, m.rig) for n, m in got.items()}
    if any(a.get('name') in new.values() for a in doc.get('animations', [])):
        doc['animations'] = [a for a in doc['animations'] if a.get('name') not in new.values()]
        binc = rc.compact(doc, binc)
    doc.setdefault('animations', [])
    tg, report = R.Target(doc, binc), {}
    info = doc.setdefault('extras', {}).setdefault('clips', {})
    for n, m in got.items():
        body, W = body_for(m.rig), m.world()
        if n in stands:
            W = R.stand_tall(W, body, m.rest())
        turn, move, _, speed = R.carry(tg, body, m.rest(), W, m.loops, not m.in_air)
        R.add_clip(doc, binc, tg, new[n], turn, move)
        report[n] = {'clip': new[n], 'length_s': round((len(move) - 1) / FPS, 3), 'loops': m.loops, 'speed_mps': round(float(speed), 3), 'licence': m.licence, 'rig': m.rig}
        if mine[n]:
            report[n]['edited'] = mine[n]
        info.setdefault('lengths_s', {})[new[n]] = report[n]['length_s']
        info.setdefault('retargeted', {})[new[n]] = {k: report[n][k] for k in ('length_s', 'loops', 'speed_mps')} | {'source': f'motion script {n}', 'credit': m.licence}
    rc.write_glb(out, doc, binc)
    return report


def speeds(model, names):
    """{name: m/s} of scripts on this character, without adding them to it"""
    tg, out = R.Target(*rc.read_glb(model)), {}
    for n in names:
        m = motion(n)
        out[n] = round(float(R.carry(tg, body_for(m.rig), m.rest(), m.world(), m.loops, not m.in_air)[3]), 3)
    return out


def is_gesture(name):
    """does one of its styles do something once in the clip (look around, wave), which a short action would cut off?"""
    known = styles()
    return any('at_least' in c for s in split(name)[1] for c in known[s]['changes'])


# ---------------------------------------------------------------- reading
def save_rig(rest, rig):
    f = rig_file(rig)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({'rig': rig, 'licence': LICENCE[rig], 'about': 'where each joint is at rest, in metres (forward, up, right), and the joint it hangs on',
                             'joints': {o: [up] + [round(float(x), 5) for x in rest[n][1][0]] for o, n, up in joints(rig) if n in rest}}, indent=1)
                 + '\n', encoding='utf-8', newline='\n')


def save(d, folder):
    folder = Path(folder)
    base = resolve(d)[0] if d.get('from') else d
    if base['rig'] != 'mesh2motion' and in_git(folder):
        raise ValueError(f'{d["name"]} may not go into a git folder ({base["licence"]})')
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f'{d["name"]}.json').write_text(dump(d), encoding='utf-8', newline='\n')


def read_some(job):
    folder, names, to = job
    files, rest = R.load_body(folder, R.BODIES['human'])
    for name in names:
        doc, binc = R.read_clip(files[name])
        an = doc['animations'][0]
        sec = max(float(rc.accessor(doc, binc, s['input'])[-1, 0]) for s in an['samplers'])
        save(to_script(lambda ts: R.play(doc, binc, an, ts), rest, 'mesh2motion', name, sec, name.replace('_', ' '), f'human/{files[name].name}'), to)


def read_mesh2motion(folder, to=None, jobs=1):
    from concurrent.futures import ProcessPoolExecutor
    files, rest = R.load_body(folder, R.BODIES['human'])
    save_rig(rest, 'mesh2motion')
    names, jobs = list(files), max(1, jobs)
    with ProcessPoolExecutor(jobs) as pool:
        list(pool.map(read_some, [(str(folder), names[k::jobs], str(to or repo_dir())) for k in range(jobs)]))
    return len(files)


def read_one_fbx(job):
    """for a pool of workers: returns the name, or what went wrong"""
    import fbx_clip
    path, about, to = job
    try:
        play_at, rest, sec = fbx_clip.open_clip(path)
        if not Path(rig_file('mixamo')).exists():
            save_rig(rest, 'mixamo')
        save(to_script(play_at, rest, 'mixamo', plain(Path(path).stem), sec, about, f'mixamo/{Path(path).name}'), to)
        return None
    except Exception as e:
        return f'{Path(path).name}: {type(e).__name__} {e}'


def read_mixamo(folder, to=None, jobs=1, limit=None, new=False):
    from concurrent.futures import ProcessPoolExecutor
    folder, to = Path(folder), Path(to or private_dir() / 'mixamo')
    if in_git(to):
        raise ValueError(f'{to} is in a git folder: {LICENCE["mixamo"]}')
    words = folder.with_name(folder.name + '_prompts.json')
    words = json.loads(words.read_text(encoding='utf-8')) if words.exists() else {}
    files = [f for f in sorted(folder.glob('*.fbx')) if not (new and (to / f'{plain(f.stem)}.json').exists())][:limit]
    todo = [(str(f), (words.get(f.name) or {}).get('description') or (words.get(f.name) or {}).get('prompt') or f.stem.replace('_', ' '), str(to)) for f in files]
    bad = [read_one_fbx(todo[0])] if todo else []         # the first one writes the rig
    with ProcessPoolExecutor(max(1, jobs)) as pool:
        bad += list(pool.map(read_one_fbx, todo[1:], chunksize=16))
    return len(files), [b for b in bad if b]


def read_unimate(words, name, seed=1, loop=False, to=None, um=None):
    import clip_source as CS
    import unimate_cpu as U
    um = um or U.UniMate(U.model_dir(), 0, 'human')
    man = um.w.m
    par, rest = man['parents'], np.array(man['rest'])
    sk = um.skeleton(rest, par, np.stack([um.text(x) for x in man['labels']]))
    noise = np.random.default_rng(seed).standard_normal((U.FRAMES, len(par), U.FEAT)).astype(np.float32)
    prompt = CS.caption(words)
    turn, root, pos = U.decode(um.sample(sk, prompt, noise), par, rest)
    local = np.stack([turn[:, j] if p < 0 else np.swapaxes(turn[:, p], 1, 2) @ turn[:, j] for j, p in enumerate(par)], 1)
    i, j = U.best_loop(local, root) if loop else (0, U.FRAMES - 1)
    still = U.human_clip(np.repeat(np.eye(3)[None, None], len(par), 1), rest[None], rest)
    save_rig(still, 'unimate')
    sec = (j - i) / U.FPS
    d = to_script(frames_at(U.human_clip(turn[i:j + 1], pos[i:j + 1], rest), sec), still, 'unimate', plain(name), sec, prompt, f'UniMate human model, seed {seed}')
    if loop and not d['loops']:
        print(f'MOTION {name}: WARN asked to repeat, but it does not come back to where it began')
    save(d, to or private_dir() / 'unimate')
    return d


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('what', choices=('read', 'find', 'show', 'play', 'styles', 'index')); ap.add_argument('words', nargs='*')
    ap.add_argument('--mesh2motion'); ap.add_argument('--mixamo'); ap.add_argument('--unimate'); ap.add_argument('--name'); ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--loop', action='store_true'); ap.add_argument('--jobs', type=int, default=1); ap.add_argument('--limit', type=int); ap.add_argument('--new', action='store_true', help='read --mixamo: only what is not there yet')
    ap.add_argument('--to', help='read: another folder'); ap.add_argument('--out'); ap.add_argument('--scripts')
    a = ap.parse_args()
    if a.what == 'read':
        if a.mesh2motion:
            n = read_mesh2motion(a.mesh2motion, a.to, a.jobs)
            write_index(a.to or repo_dir()); print(f'MOTION read {n} Mesh2Motion clips -> {a.to or repo_dir()}')
        if a.mixamo:
            n, bad = read_mixamo(a.mixamo, a.to, a.jobs, a.limit, a.new)
            to = a.to or private_dir() / 'mixamo'
            write_index(to); print(f'MOTION read {n - len(bad)} of {n} Mixamo clips -> {to}')
            for b in bad[:20]:
                print('  left out', b)
        if a.unimate:
            d = read_unimate(a.unimate, a.name or a.unimate, a.seed, a.loop, a.to)
            write_index(a.to or private_dir() / 'unimate'); print(f'MOTION {d["name"]}: {d["length_s"]} s, {LICENCE["unimate"]}')
    elif a.what == 'index':
        for d in folders():
            if d.is_dir():
                print(f'MOTION {len(write_index(d))} scripts in {d}')
    elif a.what == 'styles':
        for k, v in styles().items():
            print(f'{k:<16} {v["about"]}')
    elif a.what == 'find':
        for d in folders():
            for k, v in index(d).items():
                if all(w.lower() in f'{k} {v[0]}'.lower() for w in a.words):
                    print(f'{k:<34} {v[1] or 0:>6.2f} s {"loops" if v[2] else "once ":<6} {d.name:<8} {v[0]}')
    elif a.what == 'show':
        d = load(a.words[0]); base, ch = resolve(d); m = motion(d)
        print(f'{d["name"]}: {d.get("about", "")}\n  {m.seconds:.2f} s, {"loops" if m.loops else "plays once"}, from {base["source"]}; {base["licence"]}')
        print('\n'.join(f'  {json.dumps(c)}' for c in ch) or '  nothing changed')
    else:
        if not a.words or not a.out or not a.scripts:
            ap.error('play needs MODEL.glb, --out and --scripts')
        for n, r in play_on(a.words[0], a.out, [x.strip() for x in a.scripts.split(',')]).items():
            print(f'MOTION {n}: {r["length_s"]} s{", loops" if r["loops"] else ""}{", " + str(r["speed_mps"]) + " m/s" if r["speed_mps"] else ""} ({r["licence"]})')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
