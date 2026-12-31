"""Lips and faces in the shots (batch 82): a character's spoken lines move its lips (mouth.py) and a face cue in the script moves
its face (expressions.py), on a head that has ARKit's face shapes (gnm_head.py and makehuman.py make such heads).

    python -I tools/face_cues.py curves --phonemes SCENE.phonemes.json [--face "happy; surprised, 0.6 @1.5"] [--seconds 10] --out FACE.json
    python -I tools/face_cues.py has MODEL.glb          how many of ARKit's 52 shapes the model's face has

In a video script, a face cue is a cast entry's "face": an expression as expressions.py reads it ("surprised, 0.6"), or several
with the second each starts in the scene ("happy; surprised, 0.6 @1.5; neutral @4"). A spoken line is a line of the scene's "vo"
list whose "who" is the character (as for the talk clip); its sounds come from the voice's <scene>.phonemes.json (voice.py writes
it for Kokoro), taken only inside that character's own sentences.

script3d.py calls this in two places:
- the models step (note): a character that has a face cue or speaks, on a head with no face shapes, gets one plain sentence; its
  head stays as it was (a jaw joint still opens at the words, as before); models.json keeps how many shapes it has ("face_shapes");
- the shots (for_shot): the face of the shot spec gets "curves", {"times", "names", "frames"}: the weights of the named shapes at
  those times, in shot time, the face cue's expression with the lips added on top (both kept within 0 to 1). The times are the
  lips' own keys (mouth.py puts one in the middle of every m, b, p, f and v, so no frame rate skips them), and face_player.gd
  sets the shapes from them on every frame. A scene with neither keeps its face exactly as before.
"""
import argparse, json, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mouth as M  # noqa: E402
import expressions as X  # noqa: E402

ARKIT = M.ARKIT
LEAST = 4                # a face with fewer of ARKit's shapes than this is taken as a head without face shapes
FPS = 30                 # the grid between the lips' own keys, and for a face cue without lips


# the shapes that open or shape the lips: while a character speaks, a face cue's share of them gives way to the lips (else a
# surprised face would hold the jaw open through every m, b and p); a smile, a frown and the dimples stay
SPEECH_OWNS = [j for j, n in enumerate(ARKIT) if (n.startswith('jaw') or n.startswith('mouth') or n == 'tongueOut')
               and not n.startswith(('mouthSmile', 'mouthFrown', 'mouthDimple'))]
EASE = .15               # seconds over which the face's mouth gives way before speech and comes back after it
JOIN = .35               # pauses shorter than this count as speech


def speaking(T, spans):
    """0..1 at times T: 1 while the character speaks (pauses shorter than JOIN joined), eased over EASE on both sides"""
    runs = []
    for s, e in sorted(spans):
        if runs and s - runs[-1][1] < JOIN:
            runs[-1][1] = max(runs[-1][1], e)
        else:
            runs.append([s, e])
    v = np.zeros(len(T))
    for s, e in runs:
        x = np.clip(np.minimum(T - (s - EASE), (e + EASE) - T) / EASE, 0, 1)
        v = np.maximum(v, x * x * (3 - 2 * x))
    return v


def face_shapes(glb):
    """ARKit's shapes that the model's meshes carry (by name)"""
    from layers import read_glb
    doc, _ = read_glb(glb)
    have = {x for m in doc.get('meshes', []) for x in ((m.get('extras') or {}).get('targetNames') or [])}
    return [n for n in ARKIT if n in have]


def has_face(glb):
    return len(face_shapes(glb)) >= LEAST


def cue_of(cast_entry):
    """the face cue of a scene's cast entry, or None"""
    f = cast_entry.get('face') if isinstance(cast_entry, dict) else None
    return f.strip() if isinstance(f, str) and f.strip() else None


def sounds_of(phonemes, timing, who_speaks):
    """the sounds of the lines one character speaks: [(sound, start, end)] in the voice's time"""
    sounds = M.read(phonemes)
    spans = [(float(s['start']), float(s['end'])) for s in timing.get('sentences', []) if who_speaks(s.get('who'))]
    return [x for x in sounds if any(a - 1e-3 <= x[1] and x[2] <= b + 1e-3 for a, b in spans)]


def curves(sounds=(), face=None, seconds=None, shift=0.0, start=0.0):
    """{"times", "names", "frames"} or None: the lips of `sounds` (moved by `shift` seconds) on top of the face cue `face`
    (its times counted from `start`), over 0..seconds"""
    if not sounds and not face:
        return None
    if sounds:
        lt, lw = M.curves([(p, s + shift, e + shift) for p, s, e in sounds])
    else:
        lt, lw = np.zeros(0), np.zeros((0, len(ARKIT)))
    end = float(seconds) if seconds else (float(lt[-1]) + .5 if len(lt) else 4.0)
    T = np.unique(np.round(np.r_[np.arange(0, end + 1e-9, 1 / FPS), lt[(lt >= 0) & (lt <= end)]], 5))
    W = np.zeros((len(T), len(ARKIT)))
    if face:
        steps = [(t + start, txt) for t, txt in X.timeline(face)]
        et, ew = X.curves(steps)
        E = np.stack([np.interp(T, et, ew[:, j]) for j in range(len(ARKIT))], 1)     # held at its last face after the last step
        if len(lt):                       # while it speaks the lips own the mouth: the face's jaw and lip shapes give way
            E[:, SPEECH_OWNS] *= (1 - speaking(T, [(s + shift, e + shift) for _, s, e in sounds]))[:, None]
        W += E
    if len(lt):
        W += np.stack([np.interp(T, lt, lw[:, j], left=0.0, right=0.0) for j in range(len(ARKIT))], 1)
    W = np.clip(W, 0, 1)
    used = [j for j in range(len(ARKIT)) if W[:, j].max() > 1e-4]
    return {'times': [round(float(t), 4) for t in T], 'names': [ARKIT[j] for j in used],
            'frames': [[round(float(v), 4) for v in row] for row in W[:, used]]}


def note(cid, glb, wants, log=print):
    """the models step: one plain sentence when a character that has a face cue or speaks has a head without face shapes"""
    if wants and not has_face(glb):
        log(f'MODEL {cid}: its head has no face shapes, so its lips and face cues are left out and the head stays as it was '
            f'(gnm_head.py puts the 52 shapes on a realistic person)')
        return False
    return True


def wants(scenes, cid, who_speaks):
    """does a character have a face cue, or speak a line, in any of the scenes"""
    for sc in scenes:
        if any(isinstance(x, dict) and x.get('id') == cid and cue_of(x) for x in sc.get('cast', [])):
            return True
        if isinstance(sc.get('vo'), list) and any(isinstance(x, dict) and who_speaks(x.get('who')) for x in sc['vo']):
            return True
    return False


def for_shot(sc, c, out, head, lead, total, shapes, who_speaks, log=print):
    """the shot's face curves of one character of a scene, or None. head, lead: the scene's handle and the voice's lead (shot
    time of the voice's 0 is head - lead); total: the shot's length; shapes: how many of ARKit's shapes its head has (the
    models step writes it); who_speaks(who): is a line's "who" this character"""
    face = cue_of(c)
    tj = Path(out) / 'voice' / f'{sc["id"]}.timing.json'
    ph = Path(out) / 'voice' / f'{sc["id"]}.phonemes.json'
    speaks = isinstance(sc.get('vo'), list) and any(isinstance(x, dict) and who_speaks(x.get('who')) for x in sc['vo'])
    if not face and not speaks:
        return None
    if (shapes or 0) < LEAST:
        if shapes is None:                # the models step did not say it (models.json from before batch 82): say it here, once
            log(f'SHOT {sc["id"]}: {c["id"]}\'s head has no face shapes; its lips and face cue are left out and its head stays as it was')
        return None
    sounds = []
    if speaks and tj.exists() and ph.exists():
        sounds = sounds_of(ph, json.loads(tj.read_text(encoding='utf-8')), who_speaks)
    elif speaks:
        log(f'SHOT {sc["id"]}: no {ph.name} from the voice, so {c["id"]}\'s lips stay still')
    try:
        return curves(sounds, face, total, shift=head - lead, start=head)
    except ValueError as e:
        log(f'SHOT {sc["id"]}: {c["id"]}\'s face cue is left out: {e}')
        return curves(sounds, None, total, shift=head - lead) if sounds else None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('curves'); c.add_argument('--phonemes'); c.add_argument('--face'); c.add_argument('--seconds', type=float)
    c.add_argument('--out', required=True)
    h = sub.add_parser('has'); h.add_argument('model')
    a = ap.parse_args(argv)
    if a.cmd == 'has':
        n = face_shapes(a.model)
        print(f'{a.model}: {len(n)} of ARKit\'s 52 face shapes' + ('' if len(n) >= LEAST else ' (no face for lips or cues)'))
        return 0 if len(n) >= LEAST else 1
    cv = curves(M.read(a.phonemes) if a.phonemes else (), a.face, a.seconds)
    if cv is None:
        ap.error('give --phonemes, --face or both')
    Path(a.out).write_text(json.dumps(cv), encoding='utf-8')
    print(f'{a.out}: {len(cv["times"])} keys, {len(cv["names"])} shapes, {cv["times"][-1]:.2f} s')
    return 0


if __name__ == '__main__':
    sys.exit(main())
