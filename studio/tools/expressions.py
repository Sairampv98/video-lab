"""Expressions by name (batch 76): "happy" or "surprised, 0.6" in a script becomes ARKit's 52 face weights, on any head that has them.

    python -I tools/expressions.py names                                   the 20 names, and the words a script may use for them
    python -I tools/expressions.py weights "surprised, 0.6" [--variant 2]  the 52 weights (those above 0)
    python -I tools/expressions.py put --model head.glb --say "happy; surprise 0.6 @1.5; neutral @3" --out face.glb [--name face]

The numbers are in studio/assets/faces/expressions.json, made once from GNM's expression sampler (20 named expressions, 5 of each,
fitted to the 52 shapes that gnm_head.py puts on a head: docs/research/2026-12-29-expressions). video-lab needs neither GNM nor any
package for them. A name may carry an amount from 0 to 1 ("surprised, 0.6" or "surprise 0.6"), which scales its weights, and a
variant (each name has several, all of the same kind; "happy#3"). "neutral" is every weight at 0.

`put` adds an animation to the model: each expression is held from its time to the next one's, with a passage of --passage seconds
(0.3) in which one face goes over into the next, eased in and out. Only meshes with ARKit's shapes move; nothing else changes.
"""
import argparse, json, re, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rig_clips as rc  # noqa: E402
from mouth import ARKIT  # noqa: E402

DATA = HERE.parent / 'assets' / 'faces' / 'expressions.json'
# words a script may write for the 20 names (their own names work too, with spaces or underscores)
WORDS = {'surprised': 'surprise', 'astonished': 'surprise', 'shocked': 'surprise', 'disgusted': 'disgust', 'smile': 'happy',
         'smiling': 'happy', 'glad': 'happy', 'joy': 'happy', 'grin': 'smile_wide', 'big smile': 'smile_wide', 'laugh': 'smile_wide',
         'sad': 'corners_down', 'unhappy': 'corners_down', 'frown': 'corners_down', 'angry': 'snarl', 'anger': 'snarl', 'snarling': 'snarl',
         'kiss': 'pucker', 'pout': 'pucker', 'wink': 'wink_left', 'squinting': 'squint', 'puff': 'blow', 'cheeks puffed': 'blow',
         'oh': 'funneler', 'tongue out': 'tongue_center', 'tongue': 'tongue_center', 'tense': 'platysma', 'scrunch': 'compress_face',
         'stretch': 'stretch_face', 'lips in': 'lips_roll_in', 'suck in': 'suck', 'rest': 'neutral', 'calm': 'neutral', 'none': 'neutral'}

_data = None


def data():
    global _data
    if _data is None:
        _data = json.loads(DATA.read_text(encoding='utf-8'))
    return _data


def names():
    return list(data()['names']) + ['neutral']


def parse(text):
    """'surprised, 0.6' / 'surprise 0.6' / 'happy#3' / 'happy' -> (name, amount, variant)"""
    m = re.fullmatch(r'\s*([A-Za-z_ ]+?)\s*(?:#\s*(\d+))?\s*(?:[, ]\s*([0-9]*\.?[0-9]+))?\s*', text)
    if not m:
        raise ValueError(f'"{text}" is not an expression: write a name, then an amount from 0 to 1 if you like ("surprised, 0.6")')
    word = m.group(1).strip().lower()
    name = WORDS.get(word, word.replace(' ', '_'))
    if name not in names():
        raise ValueError(f'no expression "{m.group(1).strip()}"; the names are {", ".join(names())}')
    amount = float(m.group(3)) if m.group(3) else 1.
    if not 0 <= amount <= 1:
        raise ValueError(f'the amount of "{text}" is from 0 to 1')
    return name, amount, int(m.group(2) or 0)


def weights(text, variant=None):
    """the 52 weights (in ARKIT's order) of an expression written as a script may write it"""
    name, amount, v = parse(text)
    v = v if variant is None else variant
    w = np.zeros(len(ARKIT))
    if name != 'neutral':
        sets = data()['expressions'][name]
        for k, x in sets[v % len(sets)].items():
            w[ARKIT.index(k)] = x * amount
    return w


def timeline(say):
    """'happy; surprise 0.6 @1.5; neutral @3' -> [(time, text)]: each part is an expression and the second it starts (the first at 0)"""
    out = []
    for part in [p for p in say.split(';') if p.strip()]:
        text, _, at = part.partition('@')
        out.append((float(at) if at.strip() else (out[-1][0] + 1.5 if out else 0.), text.strip()))
    return sorted(out)


def curves(steps, passage=.3, fps=30):
    """(times, weights) for [(time, text)]: each face held until the next begins, the passage eased (smoothstep) over `passage`
    seconds before it, and the last held for a second"""
    W = [weights(t) for _, t in steps]
    starts = [s for s, _ in steps]
    T = np.arange(0, starts[-1] + passage + 1 + 1e-9, 1 / fps)
    out = np.tile(W[0], (len(T), 1))
    for i in range(1, len(steps)):
        x = np.clip((T - (starts[i] - passage)) / passage, 0, 1)
        x = x * x * (3 - 2 * x)
        out = out * (1 - x[:, None]) + W[i] * x[:, None]
    return T, out


def put(doc, binc, T, W, name='face'):
    """the weights as an animation of every mesh with ARKit's shapes; returns the names of the meshes it moved"""
    tin = rc.add_accessor(doc, binc, T.astype(np.float32)[:, None], 'SCALAR')
    doc['accessors'][tin]['min'], doc['accessors'][tin]['max'] = [float(T.min())], [float(T.max())]
    samplers, channels, moved = [], [], []
    for i, n in enumerate(doc['nodes']):
        tn = ((doc['meshes'][n['mesh']].get('extras') or {}).get('targetNames') or []) if 'mesh' in n else []
        if sum(x in ARKIT for x in tn) < 4:
            continue
        w = np.zeros((len(T), len(tn)))
        for k, x in enumerate(tn):
            if x in ARKIT:
                w[:, k] = W[:, ARKIT.index(x)]
        samplers.append({'input': tin, 'output': rc.add_accessor(doc, binc, w.reshape(-1), 'SCALAR'), 'interpolation': 'LINEAR'})
        channels.append({'sampler': len(samplers) - 1, 'target': {'node': i, 'path': 'weights'}})
        moved.append(n.get('name', str(i)))
    if channels:
        doc['animations'] = [a for a in doc.get('animations', []) if a.get('name') != name] + [{'name': name, 'samplers': samplers, 'channels': channels}]
    return moved


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('names')
    w = sub.add_parser('weights')
    w.add_argument('text')
    w.add_argument('--variant', type=int)
    p = sub.add_parser('put')
    p.add_argument('--model', required=True)
    p.add_argument('--say', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--name', default='face')
    p.add_argument('--passage', type=float, default=.3)
    o = ap.parse_args()
    if o.cmd == 'names':
        print(json.dumps({'names': names(), 'words': WORDS}, indent=1))
    elif o.cmd == 'weights':
        v = weights(o.text, o.variant)
        print(json.dumps({ARKIT[k]: round(float(v[k]), 3) for k in np.flatnonzero(v)}, indent=1))
    else:
        T, W = curves(timeline(o.say), o.passage)
        doc, binc = rc.read_glb(o.model)
        moved = put(doc, binc, T, W, o.name)
        if not moved:
            sys.exit(f'{o.model} has no face with ARKit\'s shapes (gnm_head.py puts them on a realistic person)')
        rc.write_glb(o.out, doc, binc)
        print(o.out, f'{T[-1]:.1f} s on', ', '.join(moved))


if __name__ == '__main__':
    main()
