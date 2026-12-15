"""Flagship sample (s01): the Godot shot for e01-01 (cold open) + e01-02 (title), timed to the voice.

    python -I samples/s01_m02_flagship/shot.py  -> samples/s01_m02_flagship/shots.json
Camera keys are the script's draft keys moved to the dictionary (x = -14 in the GLB) and framed for the overlay plan:
book on the left third while callouts use the right third; for the title the camera drops and looks down past the book,
so the book sits in the upper half, softly out of focus, and the title owns the lower third.
"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from godot_shot import Shot  # noqa: E402

tl = json.loads((HERE / 'timeline.json').read_text(encoding='utf-8'))
s = Shot(tl, 's01', ['NumberLine', 'ArrayRow', 'Pointers', 'Cell_Ghost', 'Tablet'])
E = tl['events']; END = tl['duration']
s.cam(0.0, [-19.0, -9.2, 3.9], [-12.6, 0, 0.5], 45)
s.cam(E['opened'] - 0.6, [-17.6, -7.9, 3.6], [-12.8, 0, 0.5], 45)
s.cam(E['today'] + 1.0, [-16.8, -7.3, 3.9], [-13.0, 0, 0.45], 45)
s.cam(E['nine'] - 0.5, [-16.0, -7.7, 3.1], [-12.7, 0, 0.55], 45)
s.cam(E['episode'] - 0.3, [-14.0, -7.4, 1.75], [-14.0, 0, -0.15], 45)
s.cam(END, [-14.0, -6.6, 1.55], [-14.0, 0, -0.2], 45)
# the cover opens on "opened", the right half of the pages jumps on "jumped", the cover shuts after "correctly"
s.hinge('Book_Cover_Front', E['opened'] - 0.25, E['opened'] + 0.75, 0, 168)
s.key('Book_Pages_Right', 'dloc', E['jumped'] - 0.15, [0, 0, 0])
s.key('Book_Pages_Right', 'dloc', E['jumped'] + 0.12, [0, 0, 0.22])
s.key('Book_Pages_Right', 'dloc', E['jumped'] + 0.45, [0, 0, 0])
s.hinge('Book_Cover_Front', E['correctly'] + 0.45, E['correctly'] + 1.15, 168, 0)
# a glance: the pages light up for a moment
s.emit('Mat_Paper', E['glanced'] - 0.1, 0.0); s.emit('Mat_Paper', E['glanced'] + 0.1, 0.55); s.emit('Mat_Paper', E['glanced'] + 0.6, 0.0)
f_ep = s.f(E['episode'])
s.save(HERE / 'shots.json',
       focus_keys=[[1, [6.0, 9.0]], [f_ep - 6, [6.0, 9.0]], [f_ep + 18, [-1.5, 40.0]]],
       dof_amount=[[1, 0.05], [f_ep - 6, 0.05], [f_ep + 18, 0.085]],
       fx={'spots': [{'pos': [-19.5, 5.0, 11], 'target': [-16.5, 3.0, 0], 'color': '#53b6ff', 'energy': 10, 'angle': 20, 'range': 24, 'fog': 3.6},
                     {'pos': [-8.5, 5.0, 11], 'target': [-11.5, 3.0, 0], 'color': '#ffb46a', 'energy': 10, 'angle': 20, 'range': 24, 'fog': 3.6}],
           'dust': {'center': [-14, -1, 1.8], 'extent': [9, 7, 3], 'amount': 650, 'size': 0.013, 'energy': 0.85},
           'rim': {'pos': [-14, 5, 3], 'color': '#4aa8ff', 'energy': 2.5, 'range': 14},
           'grid_floor': {'accent': '#3fb8ff', 'base': '#06070b', 'cell': 1.0, 'glow': 0.55, 'fade': 0.07, 'roughness': 0.42, 'y': 0.0, 'center': [-14, 0]},
           'fog': {'density': 0.024, 'albedo': '#dfe2f5', 'anisotropy': 0.6, 'length': 60, 'ambient_inject': 0.2, 'sky_affect': 0.35}})
print('shots.json', len(s.s['keys']), 'keys', len(s.s['cam']), 'camera keys')

# the Natron comp's keyframes come from the same timeline: light leak across the title, fade in and out
f = lambda x: int(round(x * tl['fps']))
last = tl['frames'] - 1
extra = {'leak': {'from': f(E['title']) - 6, 'to': f(E['title']) + 66, 'strength': 0.38, 'y': 300, 'size': [1500, 800]},
         'fade': [[0, 0.0], [14, 1.0], [last - 20, 1.0], [last, 0.0]]}
(HERE / 'comp_extra.json').write_text(json.dumps(extra), encoding='utf-8')
