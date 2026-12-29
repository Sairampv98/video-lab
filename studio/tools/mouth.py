"""The mouth from the voice's timing (batch 74): a plain list of sounds with their times becomes ARKit's 52 face shapes over time.

    python -I tools/mouth.py curves SCENE.phonemes.json --out SCENE.mouth.json [--fps 60]
    python -I tools/mouth.py put --model head.glb --phonemes SCENE.phonemes.json --out talking.glb [--name lips] [--fps 60]
    python -I tools/mouth.py check SCENE.phonemes.json       how often the lips are shut on m, b, p and the jaw open on a

The lips read one list and nothing else: {"alphabet": "ipa", "sounds": [{"sound": "m", "start": 0.512, "end": 0.580}, ...]}.
tools/voice.py writes it for Kokoro (<scene>.phonemes.json); another voice (KittenTTS, a recording with its own aligner) takes
Kokoro's place by writing the same list, and nothing here changes. Sounds are IPA letters as espeak writes them; a sound this
table does not know keeps the mouth half way to rest, and time no sound covers is silence: the mouth rests there.

How a sound becomes a face. Each sound has a target (a few of the 52 shapes), and the mouth goes from one target to the next
with soft passages: every sound pulls with a weight that is full over its own time and fades over 60 ms on both sides, and the
pulls are shared out. Some sounds have to be reached, whatever is around them: the lips shut on m, b and p (mouthClose as wide
as the jaw opens, so the lips meet while the jaw stays a little open, as ARKit defines it), the lower lip goes to the upper
teeth on f and v; they pull 4 times as hard in their own time and are held over its middle, and a key sits at the middle
of each so that no frame rate skips them; a, short between two shut sounds as in "map", pulls 2.5 times as hard. Round on o, u, w; the jaw open on a; spread on i and e. In silence the mouth is still.

A head with ARKit's shapes (gnm_head.py makes one) gets them all; a head with only jawOpen, or with a jaw joint
(bones.py: node extras "face" kind "jaw"), gets the jaw alone, at the same times. The animation is added to the model's
own; nothing else in the model changes.
"""
import argparse, json, math, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rig_clips as rc  # noqa: E402

ARKIT = ['browDownLeft', 'browDownRight', 'browInnerUp', 'browOuterUpLeft', 'browOuterUpRight', 'cheekPuff', 'cheekSquintLeft',
         'cheekSquintRight', 'eyeBlinkLeft', 'eyeBlinkRight', 'eyeLookDownLeft', 'eyeLookDownRight', 'eyeLookInLeft', 'eyeLookInRight',
         'eyeLookOutLeft', 'eyeLookOutRight', 'eyeLookUpLeft', 'eyeLookUpRight', 'eyeSquintLeft', 'eyeSquintRight', 'eyeWideLeft',
         'eyeWideRight', 'jawForward', 'jawLeft', 'jawOpen', 'jawRight', 'mouthClose', 'mouthDimpleLeft', 'mouthDimpleRight',
         'mouthFrownLeft', 'mouthFrownRight', 'mouthFunnel', 'mouthLeft', 'mouthLowerDownLeft', 'mouthLowerDownRight',
         'mouthPressLeft', 'mouthPressRight', 'mouthPucker', 'mouthRight', 'mouthRollLower', 'mouthRollUpper', 'mouthShrugLower',
         'mouthShrugUpper', 'mouthSmileLeft', 'mouthSmileRight', 'mouthStretchLeft', 'mouthStretchRight', 'mouthUpperUpLeft',
         'mouthUpperUpRight', 'noseSneerLeft', 'noseSneerRight', 'tongueOut']
MOUTH = [n for n in ARKIT if n.startswith(('jaw', 'mouth', 'tongue', 'cheekPuff'))]


def both(name, v):
    return {f'{name}Left': v, f'{name}Right': v}


SHUT = {'jawOpen': .06, 'mouthClose': .06, **both('mouthPress', .35), 'mouthRollLower': .08, 'mouthRollUpper': .05}
TEETH = {'jawOpen': .1, 'mouthRollLower': .55, **both('mouthUpperUp', .18), 'mouthShrugLower': .15}
# targets by kind of sound; the jaw opens most on a, the lips round on o, u, w and spread on i, e
KINDS = {
    'shut': ('mbp', SHUT),
    'teeth': ('fv', TEETH),
    'open': ('aɑæ', {'jawOpen': .45, **both('mouthLowerDown', .15)}),
    'mid_open': ('ɐʌɔɒ', {'jawOpen': .38, **both('mouthLowerDown', .12), 'mouthFunnel': .08}),
    'mid': ('ɛeəɜɚᵊɘ', {'jawOpen': .26, **both('mouthStretch', .12)}),
    'close_front': ('iɪy', {'jawOpen': .14, **both('mouthStretch', .25), **both('mouthSmile', .18)}),
    'round': ('oɵø', {'jawOpen': .28, 'mouthFunnel': .5, 'mouthPucker': .3}),
    'close_round': ('uʊw', {'jawOpen': .12, 'mouthFunnel': .3, 'mouthPucker': .7}),
    'r': ('ɹrɻ', {'jawOpen': .12, 'mouthFunnel': .25, 'mouthPucker': .2}),
    'sh': ('ʃʒʧʤ', {'jawOpen': .1, 'mouthFunnel': .45, 'mouthPucker': .25, 'mouthShrugUpper': .2}),
    'tongue': ('θð', {'jawOpen': .12, 'tongueOut': .35}),
    'teeth_close': ('szʦ', {'jawOpen': .07, **both('mouthStretch', .18)}),
    'tip': ('tdnlɾɫ', {'jawOpen': .15}),
    'back': ('kɡŋxhɦjʔç', {'jawOpen': .18}),
}
TARGET = {ch: tgt for _, (chars, tgt) in KINDS.items() for ch in chars}
KIND = {ch: k for k, (chars, _) in KINDS.items() for ch in chars}
HALF = {'jawOpen': .12}                          # a sound the table does not know
MUST = {'shut': 4.0, 'teeth': 4.0, 'open': 2.5}   # these sounds win over their neighbours in their own time
RAMP = .06                                        # seconds a sound's pull fades in and out
GAP = .14                                         # a pause longer than this lets the mouth rest
HOLD_IN = .03                                     # seconds before and after a held sound the mouth starts to go to it


def read(path):
    """the sounds of a phonemes file: [(sound, start, end)], in time order"""
    d = json.loads(Path(path).read_text(encoding='utf-8'))
    s = d['sounds'] if isinstance(d, dict) else d
    return sorted(((x['sound'], float(x['start']), float(x['end'])) for x in s), key=lambda x: x[1])


def kind(sound):
    return KIND.get(sound[:1], 'other')


def vector(tgt):
    v = np.zeros(len(ARKIT))
    for k, x in tgt.items():
        v[ARKIT.index(k)] = x
    return v


def times(sounds, fps):
    """the key times: a grid of fps from before the first sound to after the last, and the middle of every sound that must be
    reached, so that no frame rate skips it"""
    if not sounds:
        return np.zeros(1)
    t0, t1 = max(0., sounds[0][1] - .2), sounds[-1][2] + .2
    grid = np.arange(t0, t1 + 1e-9, 1 / fps)
    must = [(s + e) / 2 for p, s, e in sounds if kind(p) in ('shut', 'teeth', 'open')]
    return np.unique(np.round(np.r_[grid, must], 5))


def blend(sounds, T):
    """the targets of the sounds shared out at times T: each pulls fully in its own time and fades over RAMP on both sides; in
    pauses the rest (all shapes 0) takes what they leave"""
    W = np.zeros((len(T), len(ARKIT)))
    pull = np.zeros(len(T))
    for p, s, e in sounds:
        k = kind(p)
        up = np.clip((T - (s - RAMP)) / RAMP, 0, 1)
        down = np.clip(((e + RAMP) - T) / RAMP, 0, 1)
        w = (.5 - .5 * np.cos(np.pi * np.minimum(up, down)))
        inner = np.clip(np.minimum(T - s + .015, e + .015 - T) / .03, 0, 1)
        w *= 1 + (MUST.get(k, 1.) - 1) * inner * inner * (3 - 2 * inner)     # it wins over its neighbours in its own time
        W += w[:, None] * vector(TARGET.get(p[:1], HALF))
        pull += w
    far = np.full(len(T), np.inf)                         # how far each time is from the nearest sound
    for p, s, e in sounds:
        far = np.minimum(far, np.maximum(0, np.maximum(s - T, T - e)))
    x = np.clip(far / (GAP / 2), 0, 1)
    rest = np.clip(1 - pull, 0, None) * x * x * (3 - 2 * x)   # fully only in pauses longer than GAP
    return W / np.maximum(pull + rest, 1e-9)[:, None]


def curves(sounds, fps=60):
    """(times, weights: len(times) x 52) for a list of (sound, start, end). The blend is made every 2.5 ms and smoothed over
    about 12 ms (lips and jaw do not jump), then the sounds that must be reached are held over the middle of their time, and
    the result is read at the key times"""
    T = times(sounds, fps)
    if not sounds:
        return T, np.zeros((len(T), len(ARKIT)))
    F = np.arange(T[0] - .05, T[-1] + .05, .0025)
    W = blend(sounds, F)
    k = np.exp(-.5 * (np.arange(-12, 13) * .0025 / .012) ** 2)
    k /= k.sum()
    pad = np.pad(W, ((12, 12), (0, 0)), mode='edge')
    W = np.stack([np.convolve(pad[:, j], k, 'valid') for j in range(W.shape[1])], 1)
    for p, s, e in sounds:
        if kind(p) not in ('shut', 'teeth'):
            continue
        a, b = s + .2 * (e - s), e - .2 * (e - s)              # held from a to b, reached from 30 ms before
        f = np.minimum(np.clip((F - (s - HOLD_IN)) / (a - s + HOLD_IN), 0, 1), np.clip(((e + HOLD_IN) - F) / (e - b + HOLD_IN), 0, 1))
        f = f * f * (3 - 2 * f)
        W = W * (1 - f[:, None]) + vector(TARGET[p[:1]]) * f[:, None]
    out = np.stack([np.interp(T, F, W[:, j]) for j in range(W.shape[1])], 1)
    for p, s, e in sounds:                                 # the key at the middle of a held sound is the target itself
        if kind(p) in ('shut', 'teeth'):
            out[np.isclose(T, (s + e) / 2)] = vector(TARGET[p[:1]])
    return T, out


def lips_shut(w):
    """the lips meet: mouthClose as wide as the jaw opens, and no rounding or rolling that would part them"""
    g = lambda n: w[..., ARKIT.index(n)]
    return (g('jawOpen') - g('mouthClose') <= .02) & (g('mouthFunnel') < .15) & (g('mouthPucker') < .3)


def check(sounds, fps=60):
    """{mbp: (shut, of), a: (open, of)}: the lips at the middle of every m, b, p, and the jaw at the middle of every a"""
    T, W = curves(sounds, fps)
    at = lambda t: W[np.argmin(np.abs(T - t))]
    mbp = [lips_shut(at((s + e) / 2)) for p, s, e in sounds if p in ('m', 'b', 'p')]
    a = [at((s + e) / 2)[ARKIT.index('jawOpen')] >= .3 for p, s, e in sounds if p[:1] in 'aɑæ']
    return {'mbp': (int(sum(mbp)), len(mbp)), 'a': (int(sum(a)), len(a))}


def put(doc, binc, T, W, name='lips'):
    """the curves as an animation of the model: every mesh with ARKit's shapes gets the 52 (those it has); else jawOpen, or
    the jaw joint turned by its own opening angle. Returns what it drove"""
    rig = rc.Rig(doc)
    samplers, channels, drove = [], [], []
    tin = rc.add_accessor(doc, binc, T.astype(np.float32)[:, None], 'SCALAR')
    doc['accessors'][tin]['min'], doc['accessors'][tin]['max'] = [float(T.min())], [float(T.max())]
    full = False
    for i, n in enumerate(doc['nodes']):
        names = ((doc['meshes'][n['mesh']].get('extras') or {}).get('targetNames') or []) if 'mesh' in n else []
        have = [x for x in names if x in ARKIT]
        many = sum(x in MOUTH for x in have) > 3
        if not many and 'jawOpen' not in have:
            continue
        w = np.zeros((len(T), len(names)))
        for k, x in enumerate(names):
            if x in ARKIT and (many or x == 'jawOpen'):
                w[:, k] = W[:, ARKIT.index(x)]
        samplers.append({'input': tin, 'output': rc.add_accessor(doc, binc, w.reshape(-1), 'SCALAR'), 'interpolation': 'LINEAR'})
        channels.append({'sampler': len(samplers) - 1, 'target': {'node': i, 'path': 'weights'}})
        drove.append((n.get('name', str(i)), 'shapes' if many else 'jawOpen'))
        full |= many
    jaw, _ = rc.face_joints(rig)
    if jaw and not full:
        j, deg = jaw
        axis = rc.local_axis(rig, j, rc.LATERAL)
        r0 = rig.rest_rot(j)
        o = W[:, ARKIT.index('jawOpen')] / rc.TALK_WIDE * .5          # jawOpen .35 is the widest talk opening of rig_clips
        vals = np.array([rc.q_mul(r0, rc.q_axis(axis, -deg * min(1., x))) for x in o])
        for k in range(1, len(vals)):
            if vals[k] @ vals[k - 1] < 0:
                vals[k] = -vals[k]
        samplers.append({'input': tin, 'output': rc.add_accessor(doc, binc, vals, 'VEC4'), 'interpolation': 'LINEAR'})
        channels.append({'sampler': len(samplers) - 1, 'target': {'node': j, 'path': 'rotation'}})
        drove.append((doc['nodes'][j].get('name', 'jaw'), 'jaw joint'))
    if channels:
        doc.setdefault('animations', [])
        doc['animations'] = [a for a in doc['animations'] if a.get('name') != name] + [{'name': name, 'samplers': samplers, 'channels': channels}]
    return drove


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('curves')
    c.add_argument('phonemes')
    c.add_argument('--out', required=True)
    c.add_argument('--fps', type=float, default=60)
    p = sub.add_parser('put')
    p.add_argument('--model', required=True)
    p.add_argument('--phonemes', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--name', default='lips')
    p.add_argument('--fps', type=float, default=60)
    k = sub.add_parser('check')
    k.add_argument('phonemes')
    o = ap.parse_args()
    if o.cmd == 'check':
        r = check(read(o.phonemes))
        (s, n), (a, m) = r['mbp'], r['a']
        print(f'lips shut on {s} of {n} m, b, p ({100 * s / max(n, 1):.1f} %); jaw open on {a} of {m} a ({100 * a / max(m, 1):.1f} %)')
        return
    T, W = curves(read(o.phonemes), o.fps)
    if o.cmd == 'curves':
        keep = [ARKIT.index(n) for n in MOUTH]
        Path(o.out).write_text(json.dumps({'names': MOUTH, 'times': np.round(T, 4).tolist(),
                                           'weights': np.round(W[:, keep], 4).tolist()}), encoding='utf-8')
        print(o.out, len(T), 'keys')
        return
    doc, binc = rc.read_glb(o.model)
    drove = put(doc, binc, T, W, o.name)
    if not drove:
        sys.exit(f'{o.model} has no face to move: no ARKit shapes, no jawOpen, no jaw joint')
    rc.write_glb(o.out, doc, binc)
    print(o.out, f'{T[-1]:.1f} s,', ', '.join(f'{a}: {b}' for a, b in drove))


if __name__ == '__main__':
    main()
