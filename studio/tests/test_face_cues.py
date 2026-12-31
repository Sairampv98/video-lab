"""tools/face_cues.py, script3d.py's shots and face_player.gd: lips and faces in the shots (batch 82).

The sounds are the 20 Kokoro sentences of tests/mouth_twenty.phonemes.json (no voice is needed). Two characters share them: the
first sentences are Ana's, the next Ben's. Checked:
- Ana's lips move in her own sentences only, and every m, b, p of hers shuts the lips (mouthClose as wide as jawOpen, ARKit's
  way of meeting lips), also under a surprised face cue, which opens the jaw on its own;
- the face cue holds where she is silent: its weights are those expressions.py gives the name, and it comes back after she speaks;
- a head without face shapes gets one plain sentence and no curves, and a scene without lines or cues gets nothing;
- in Godot, a head alone (no clips, no skeleton) moves its shape by the curves of the shot spec (face_player.gd): a quad that
  jawOpen lowers by 30 cm is drawn lower at 1 s than at 0 s. Skipped without Godot.

Run: <venv python> -m unittest tests.test_face_cues
"""
import json, os, shutil, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools'))
import face_cues as FC  # noqa: E402
import expressions as X  # noqa: E402
import mouth as M  # noqa: E402
import rig_clips as rc  # noqa: E402

TWENTY = HERE / 'mouth_twenty.phonemes.json'


def voice_folder(td):
    """a voice folder as voice.py leaves it: the sounds, and a timing whose first six sentences are Ana's and the rest Ben's"""
    sounds = M.read(TWENTY)
    runs, cur = [], [sounds[0]]
    for x in sounds[1:]:
        if x[1] - cur[-1][2] > .25:
            runs.append(cur)
            cur = []
        cur.append(x)
    runs.append(cur)
    sentences = [{'who': 'ana' if i < 6 else 'ben', 'start': r[0][1] - .05, 'end': r[-1][2] + .05, 'text': ''} for i, r in enumerate(runs)]
    v = Path(td) / 'voice'
    v.mkdir(parents=True)
    shutil.copyfile(TWENTY, v / 's1.phonemes.json')
    (v / 's1.timing.json').write_text(json.dumps({'sentences': sentences}), encoding='utf-8')
    return sounds, sentences


def at(cv, t):
    """the 52 weights of the curves at time t"""
    T, W = np.array(cv['times']), np.array(cv['frames'])
    w = np.zeros(len(M.ARKIT))
    for k, n in enumerate(cv['names']):
        w[M.ARKIT.index(n)] = np.interp(t, T, W[:, k])
    return w


class Curves(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.td = tempfile.mkdtemp()
        cls.sounds, cls.sentences = voice_folder(cls.td)
        cls.scene = {'id': 's1', 'vo': [{'who': 'ana', 'text': '...'}, {'who': 'ben', 'text': '...'}]}
        cls.ana_end = cls.sentences[5]['end']
        cls.cue = f'surprised, 0.6; happy @{cls.ana_end + 2:.2f}'
        cls.logs = []
        cls.cv = FC.for_shot(cls.scene, {'id': 'ana', 'face': cls.cue}, cls.td, 0.0, 0.0, cls.sounds[-1][2] + 4, 52,
                             lambda w: w == 'ana', log=cls.logs.append)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.td, ignore_errors=True)

    def test_lips_shut_on_her_m_b_p_under_a_surprised_face(self):
        mine = [x for x in self.sounds if x[2] <= self.ana_end and M.kind(x[0]) == 'shut']
        self.assertGreater(len(mine), 20)
        J, C = M.ARKIT.index('jawOpen'), M.ARKIT.index('mouthClose')
        for p, s, e in mine:
            w = at(self.cv, (s + e) / 2)
            self.assertGreater(w[C], w[J] - .05, f'{p} at {s:.2f} s: jawOpen {w[J]:.2f}, mouthClose {w[C]:.2f}')

    def test_her_lips_move_in_her_lines_only(self):
        J = M.ARKIT.index('jawOpen')
        opens = [x for x in self.sounds if M.kind(x[0]) == 'open']
        hers = [at(self.cv, (s + e) / 2)[J] for p, s, e in opens if e <= self.ana_end]
        his = [at(self.cv, (s + e) / 2)[J] for p, s, e in opens if s > self.ana_end + .5 and e < self.ana_end + 1.5]
        self.assertTrue(hers and min(hers) > .25, hers)
        surprised = X.weights('surprised, 0.6')[J]
        for v in his:                                   # while Ben speaks her face is the cue alone
            self.assertAlmostEqual(v, surprised, delta=.02)

    def test_the_cue_holds_where_she_is_silent(self):
        before = at(self.cv, max(0.0, self.sounds[0][1] - .4))
        np.testing.assert_allclose(before, X.weights('surprised, 0.6'), atol=.02)
        after = at(self.cv, self.ana_end + 3.0)
        np.testing.assert_allclose(after, X.weights('happy'), atol=.02)

    def test_without_face_shapes_or_without_cues(self):
        logs = []
        head = Path(self.td) / 'no_face.glb'
        quad_head(head, names=[])
        self.assertFalse(FC.note('ana', head, True, log=logs.append))     # the models step says it, once
        self.assertIsNone(FC.for_shot(self.scene, {'id': 'ana', 'face': 'happy'}, self.td, 0, 0, 5, 0, lambda w: w == 'ana', log=logs.append))
        self.assertEqual(len(logs), 1)
        self.assertIn('no face shapes', logs[0])
        self.assertTrue(FC.note('ana', Path(self.td) / 'no_face.glb', False, log=logs.append))   # it neither speaks nor has a cue
        self.assertIsNone(FC.for_shot({'id': 's1', 'vo': 'a narrator alone'}, {'id': 'ana'}, self.td, 0, 0, 5, 52, lambda w: False))


def quad_head(path, names=('jawOpen',)):
    """a head alone: one quad 0.4 m wide facing the camera (-y in the shot), with ARKit's jawOpen lowering it 0.3 m"""
    doc = dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name='root', children=[1]), dict(name='head', mesh=0)],
               meshes=[], accessors=[], bufferViews=[], buffers=[dict(byteLength=0)],
               materials=[dict(name='skin', pbrMetallicRoughness=dict(baseColorFactor=[1, .1, .1, 1], metallicFactor=0, roughnessFactor=1))])
    binc = bytearray()
    P = np.array([[-.2, .6, 0], [.2, .6, 0], [.2, 1.0, 0], [-.2, 1.0, 0]], np.float32)       # glTF: y up, facing +z
    N = np.tile([0, 0, 1], (4, 1)).astype(np.float32)
    tg = [dict(POSITION=rc.add_accessor(doc, binc, np.tile([0, -.3, 0], (4, 1)).astype(np.float32), 'VEC3')) for _ in names]
    doc['meshes'].append(dict(name='head', primitives=[dict(attributes=dict(POSITION=rc.add_accessor(doc, binc, P, 'VEC3'),
                                                                            NORMAL=rc.add_accessor(doc, binc, N, 'VEC3')),
                                                            **({'targets': tg} if tg else {}), material=0,
                                                            indices=rc.add_accessor(doc, binc, np.array([0, 1, 2, 0, 2, 3], np.uint32), 'SCALAR'))],
                              weights=[0.] * len(names), extras=dict(targetNames=list(names))))
    doc['buffers'][0]['byteLength'] = len(binc)
    rc.write_glb(path, doc, binc)


class Godot(unittest.TestCase):
    def test_a_head_alone_follows_the_curves(self):
        from paths import P
        godot = P('GODOT', 'godot')
        if not (shutil.which(godot) or Path(godot).exists()):
            self.skipTest('no Godot')
        import scene_builder as SB
        td = Path(tempfile.mkdtemp())
        try:
            proj = td / 'proj'
            (proj / 'models').mkdir(parents=True)
            (proj / 'project.godot').write_text(SB.PROJECT, encoding='utf-8')
            quad_head(proj / 'models' / 'head.glb')
            cv = {'times': [0, .4, .9, 2], 'names': ['jawOpen'], 'frames': [[0], [0], [1], [1]]}
            spec = {'format': 'shotspec/1', 'id': 'face_test', 'fps': 24, 'duration_s': 1.5, 'up': 'z', 'units': 'm', 'floor': False,
                    'camera': {'sensor_mm': 36, 'keys': [{'t': 0, 'position': [0, -2.5, .6], 'target': [0, 0, .6], 'lens': 35}]},
                    'objects': [{'name': 'head', 'parent': None, 'pos': [0, 0, 0], 'rot': [0, 0, 0], 'group': 'lead',
                                 'shapes': [{'prim': 'box', 'size': [.4, .05, .4], 'at': [0, 0, .8], 'rot': [0, 0, 0], 'color': '#888888'}],
                                 'model': {'glb': 'models/head.glb'}, 'face': {'curves': cv}}],
                    'tracks': [], 'labels': [], 'events': []}
            sp_path = proj / 'face_test.shotspec.json'
            sp_path.write_text(json.dumps(spec), encoding='utf-8')
            sp.run([godot, '--headless', '--path', str(proj), '--import'], capture_output=True, text=True, timeout=600)
            r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'previz2godot' / 'previz2godot.py'), str(sp_path), '--project', str(proj),
                        '--models'], capture_output=True, text=True, timeout=600)
            self.assertEqual(r.returncode, 0, r.stdout[-600:] + r.stderr[-600:])
            r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'previz2godot' / 'render.py'), '--project', str(proj), '--shot', 'face_test',
                        '--look', 'plain', '--res', '320x240', '--out', str(td / 'fr'), '--name', 'f'], capture_output=True, text=True, timeout=1200)
            frames = sorted((td / 'fr' / 'f').glob('frame*.png'))
            self.assertGreaterEqual(len(frames), 25, r.stdout[-600:] + r.stderr[-600:])
            from PIL import Image

            def red_rows(p):
                a = np.asarray(Image.open(p).convert('RGB')).astype(int)
                red = (a[..., 0] > 120) & (a[..., 0] > a[..., 1] + 60)
                rows = np.flatnonzero(red.any(1))
                self.assertTrue(len(rows), f'no head in {p.name}')
                return rows.min(), rows.max()
            top0, bot0 = red_rows(frames[0])
            top1, bot1 = red_rows(frames[24])
            h = bot0 - top0
            self.assertGreater(top1 - top0, .5 * h, f'the head did not go down: rows {top0}-{bot0} at 0 s, {top1}-{bot1} at 1 s')
        finally:
            shutil.rmtree(td, ignore_errors=True)


if __name__ == '__main__':
    unittest.main()
