"""tools/chain3d.py: one character through the whole chain, as one shot (batch 81).

The CC0 walker is built with sheet3d and the kit hands (about a minute), then taken through asset_parts, material3d, detail3d
(with drawn stand-in close-ups: no image model runs here), anim3d and scene_builder's alley, drawn by Godot and checked by
shot_check (about two minutes). Checked on the files themselves:
- the film is 10 seconds at 24 pictures a second, and the walker moves in it;
- the shot's model has every part of the built walker, its texture layout, the fine relief of detail3d and our clips;
- run again with nothing changed, no step runs: every result file is the one of the first run;
- a longer or shorter shot runs only the scene, the film and the check again;
- a step switched off leaves no folder, and what it adds is not in the model.
Skipped without sheet3d or Godot.

Run: <venv python> -m unittest tests.test_chain3d
"""
import json, os, shutil, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools'))
import script3d as S      # noqa: E402
from layers import read_glb  # noqa: E402

SAMPLE = STUDIO / 'projects' / 'cc0_sample'
ALLEY = STUDIO / 'samples' / 'scene_builder' / 'alley.layout.json'
RESULTS = {'2_material3d': 'laid.glb', '3_detail3d': 'detailed.glb', '4_anim3d': 'animated.glb', '5_scene': 'shot.shotspec.json',
           '6_film': 'shot.mp4', '7_check': 'summary.json'}


def chain(person, out, *more):
    r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'chain3d.py'), 'shot', str(person), '--layout', str(ALLEY), '--out', str(out),
                '--res', '480x270'] + list(more), capture_output=True, text=True, timeout=3600)
    if r.returncode not in (0, 1):                       # 1: shot_check found something; that is a finding, not a failure
        raise AssertionError(r.stdout[-1500:] + r.stderr[-800:])
    return r.stdout


def frames(video):
    import shot_check as SC
    return SC.read_frames(str(video))


def stamps(out):
    return {k: os.stat(Path(out) / k / v).st_mtime_ns for k, v in RESULTS.items() if (Path(out) / k / v).exists()}


class Chain(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        exe = S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')
        if not Path(exe).exists():
            raise unittest.SkipTest('no sheet3d')
        from paths import P
        if not shutil.which(P('GODOT', 'godot')) and not Path(P('GODOT', 'godot')).exists():
            raise unittest.SkipTest('no Godot')
        cls.tmp = Path(tempfile.mkdtemp())
        proj = cls.tmp / 'proj'
        (proj / 'edits').mkdir(parents=True)
        shutil.copytree(SAMPLE / 'bones', proj / 'bones')
        walker = [c for c in json.loads((SAMPLE / 'script.json').read_text(encoding='utf-8'))['characters'] if c['id'] == 'walker']
        (proj / 'script.json').write_text(json.dumps(dict(format='video_script.v1', id='chain', title='chain', props=[], scenes=[],
                                                          characters=walker)), encoding='utf-8')
        (proj / 'edits' / 'walker.json').write_text(json.dumps({'format': 'character_edit.v1', 'hands': {'preset': 'man', 'mesh': 'film'}}),
                                                    encoding='utf-8')
        r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'script3d.py'), 'models', str(proj / 'script.json'),
                    '--pictures', str(SAMPLE / 'sample_pictures'), '--out', str(cls.tmp / 'built')], capture_output=True, text=True, timeout=1800)
        cls.person = cls.tmp / 'built' / 'models' / 'walker.glb'
        if r.returncode or not cls.person.exists():
            raise AssertionError(r.stdout[-1500:] + r.stderr[-800:])
        cls.out = cls.tmp / 'run'
        chain(cls.person, cls.out, '--standin')
        cls.first = stamps(cls.out)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(getattr(cls, 'tmp', ''), ignore_errors=True)

    def test_1_the_shot(self):
        fr = frames(self.out / '6_film' / 'shot.mp4')
        self.assertEqual(len(fr), 240, 'ten seconds at 24 pictures a second')
        h, w = fr.shape[1:3]
        mid = slice(h // 4, 3 * h // 4), slice(w // 3, 2 * w // 3)
        walking = np.abs(fr[0][mid].astype(float) - fr[100][mid].astype(float)).mean()
        standing = np.abs(fr[200][mid].astype(float) - fr[239][mid].astype(float)).mean()
        self.assertGreater(walking, 3 * standing + 1.0, f'the picture changes {walking:.1f} while it walks, {standing:.1f} while it stands')
        self.assertTrue((self.out / '7_check' / 'shot_check.html').exists())

    def test_2_the_model_has_every_step(self):
        built, _ = read_glb(self.person)
        doc, _ = read_glb(self.out / '4_anim3d' / 'animated.glb')
        parts = lambda d: {n['name'] for n in d['nodes'] if 'mesh' in n}
        self.assertEqual(parts(built), parts(doc))
        clips = {a['name'] for a in doc['animations']}
        self.assertTrue({'idle', 'walk_slow', 'fingers_rps'} <= clips, clips)
        prims = [p for m in doc['meshes'] for p in m['primitives']]
        self.assertTrue(all('TEXCOORD_0' in p['attributes'] for p in prims))
        relief = [m for m in doc['materials'] if 'heightTexture' in ((m.get('extras') or {}).get('detail3d') or {})]
        self.assertTrue(relief, 'no material has detail3d\'s height picture')

    def test_3_kept_then_only_the_shot_again(self):
        chain(self.person, self.out, '--standin')
        self.assertEqual(stamps(self.out), self.first, 'nothing changed, yet a step ran again')
        chain(self.person, self.out, '--standin', '--seconds', '8')
        now = stamps(self.out)
        for k in ('2_material3d', '3_detail3d', '4_anim3d'):
            self.assertEqual(now[k], self.first[k], f'{k} ran again for a shorter shot')
        for k in ('5_scene', '6_film'):
            self.assertNotEqual(now[k], self.first[k], f'{k} did not run again')
        self.assertEqual(len(frames(self.out / '6_film' / 'shot.mp4')), 192)

    def test_4_a_step_switched_off(self):
        out = self.tmp / 'off'
        chain(self.person, out, '--off', 'detail3d,film,check')
        self.assertFalse((out / '3_detail3d').exists())
        self.assertFalse((out / '6_film').exists())
        doc, _ = read_glb(out / '4_anim3d' / 'animated.glb')
        self.assertFalse([m for m in doc['materials'] if 'detail3d' in (m.get('extras') or {})])
        self.assertTrue((out / '5_scene' / 'shot.shotspec.json').exists())


if __name__ == '__main__':
    unittest.main()
