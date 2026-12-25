"""The shelf of ready characters (tools/shelf.py): Mesh2Motion's own CC0 models with bones, scaled to the script and
playing their own body's clips as they are (retarget_clips.native_body, copy_clips). Needs no download: the model and
the clips here are small ones made in the test with Mesh2Motion's bone names."""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
sys.path.insert(0, str(STUDIO / 'tests'))
import clip_source as CS          # noqa: E402
import retarget_clips as R        # noqa: E402
import rig_clips as RC            # noqa: E402
import shelf as SH                # noqa: E402
import test_clip_check as BODY    # noqa: E402
import test_retarget_clips as TR  # noqa: E402


def m2m_person(path):
    """a skinned person with Mesh2Motion's human bone names, facing +Z as its models do"""
    b = TR.skeleton()
    boxes = []
    for n, (p, at) in b.items():
        if p:
            lo, hi = np.minimum(b[p][1], at) - 0.04, np.maximum(b[p][1], at) + 0.04
            boxes.append((p, tuple(lo), tuple(hi)))
    boxes.append(('head', (-0.1, 1.6, -0.1), (0.1, 1.8, 0.1)))
    BODY.body_glb(path, b, boxes)


def script(shelf):
    return {'format': 'video_script.v1', 'id': 'p', 'title': 't', 'style': 'plain',
            'characters': [{'id': 'kim', 'name': 'Kim', 'kind': 'biped', 'height_m': 0.9, 'look': 'x', 'shelf': shelf}], 'props': [],
            'environments': [{'id': 'e', 'name': 'e', 'look': 'x', 'biome': 'temperate'}],
            'scenes': [{'id': 's1', 'vo': 'Hello there.', 'environment': 'e', 'cast': [{'id': 'kim', 'at': [0, 0]}], 'camera': {'shot': 'medium'}}]}


class Shelf(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hold = tempfile.TemporaryDirectory(); cls.tmp = Path(cls.hold.name)
        human = cls.tmp / 'clips' / 'human'; human.mkdir(parents=True)
        TR.write_clip(human / 'rest-pose.glb')
        TR.write_walk(human / 'walk.glb')
        TR.write_clip(human / 'idle-subtle.glb', {'spine_03': 2 * np.sin(np.linspace(0, 2 * np.pi, 31))}, 31)
        TR.write_clip(human / 'idle-talking.glb', {'head': 5 * np.sin(np.linspace(0, 2 * np.pi, 31))}, 31)
        cls.model = cls.tmp / 'shelf' / 'tester.glb'; cls.model.parent.mkdir()
        m2m_person(cls.model)
        cls.pins = cls.tmp / 'pins.json'
        cls.pins.write_text(json.dumps({'source': 'x', 'commit': 'x', 'characters': {'tester': {
            'name': 'Tester', 'rig': 'human', 'file': 'x', 'by': 'nobody', 'sha256': hashlib.sha256(cls.model.read_bytes()).hexdigest()}},
            'left_out': {'carrot': 'CC-BY, not CC0'}}))
        cls.env = {'MESH2MOTION_CLIPS': str(cls.tmp / 'clips'), 'SHELF_DIR': str(cls.model.parent), 'SHELF_PINS': str(cls.pins)}

    @classmethod
    def tearDownClass(cls):
        cls.hold.cleanup()

    def test_the_shelf_holds_only_cc0_models_that_can_walk(self):
        cat = json.loads(SH.PINS.read_text(encoding='utf-8'))
        self.assertGreaterEqual(len(cat['characters']), 30)
        for k, v in cat['characters'].items():
            self.assertRegex(k, r'^[a-z0-9_]+$'); self.assertRegex(v['sha256'], r'^[0-9a-f]{64}$')
            self.assertTrue(v['file'].startswith('static/assets/'), k)
            self.assertIn(v['rig'], R.BODIES, k); self.assertIn(v['rig'], CS.STAND, k)
            self.assertNotIn(k, cat['left_out'])
        for k in ('carrot', 'bunny', 'jay', 'sintel', 'sophia'):          # marked CC-BY or CC-SA in Mesh2Motion's RigConfig.ts
            self.assertIn('not CC0', cat['left_out'][k])
        self.assertIn('fox', cat['characters'])

    def test_a_wrong_name_is_told_with_the_near_ones(self):
        self.assertIsNone(SH.problem('fox'))
        self.assertIn('near it: fox', SH.problem('foxx'))
        self.assertIn('not CC0', SH.problem('carrot'))
        d = {'characters': [{'id': 'a', 'shelf': 'foxx'}, {'id': 'b', 'shelf': 'dog'}], 'props': [{'id': 'p', 'shelf': 'fox'}]}
        got = SH.problems(d)
        self.assertEqual(len(got), 2); self.assertIn('character a: shelf:', got[0]); self.assertIn('prop p: shelf is for characters', got[1])

    def test_only_mesh2motion_skeletons_are_its_own(self):
        with mock.patch.dict(os.environ, self.env):
            self.assertEqual(CS.native(self.model), 'human')
            sheet = self.tmp / 'sheet3d_person.glb'; TR.person_glb(sheet)
            self.assertIsNone(CS.native(sheet), 'a sheet3d skeleton has its clips carried over, not copied')

    def test_clips_are_copied_as_they_are_and_the_hips_path_scaled(self):
        folder = self.tmp / 'clips' / 'human'
        small = self.tmp / 'small.glb'
        doc, binc = RC.read_glb(self.model); RC.scale(doc, binc, 0.5); RC.write_glb(small, doc, binc)
        big = R.copy_clips(self.model, folder, 'human', self.tmp / 'a.glb', ['walk'], prefix='m2m_')
        half = R.copy_clips(small, folder, 'human', self.tmp / 'b.glb', ['walk'], prefix='m2m_')
        self.assertGreater(big['walk']['speed_mps'], 0.1)
        self.assertAlmostEqual(half['walk']['speed_mps'], big['walk']['speed_mps'] / 2, 2, 'half as tall, half as fast')
        src, sbin = RC.read_glb(folder / 'walk.glb')
        out, obin = RC.read_glb(self.tmp / 'b.glb')
        an = next(a for a in out['animations'] if a['name'] == 'm2m_walk')
        name = lambda d, i: d['nodes'][i]['name']
        theirs = {name(src, c['target']['node']): RC.accessor(src, sbin, src['animations'][0]['samplers'][c['sampler']]['output'])
                  for c in src['animations'][0]['channels'] if c['target']['path'] == 'rotation'}
        ours = {name(out, c['target']['node']): RC.accessor(out, obin, an['samplers'][c['sampler']]['output'])
                for c in an['channels'] if c['target']['path'] == 'rotation'}
        self.assertEqual(set(ours), set(theirs))
        for k in theirs:
            self.assertTrue(np.allclose(ours[k], theirs[k], atol=1e-6), k)
        moved = {name(out, c['target']['node']) for c in an['channels'] if c['target']['path'] != 'rotation'}
        self.assertLessEqual(moved, {'pelvis'}, 'only the hips move; every other bone keeps its length')

    def test_the_models_step_scales_turns_and_moves_a_shelf_character(self):
        proj = self.tmp / 'proj'; proj.mkdir(exist_ok=True)
        d = script('tester')
        (proj / 'script.json').write_text(json.dumps(d))
        out = self.tmp / 'out'
        r = subprocess.run([sys.executable, '-I', str(STUDIO / 'tools' / 'script3d.py'), 'models', str(proj / 'script.json'), '--out', str(out)],
                           capture_output=True, text=True, env={**os.environ, **self.env})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('from the shelf', r.stdout)
        m = json.loads((out / 'models.json').read_text())['kim']
        self.assertEqual((m['source'], m['shelf']), ('shelf', 'tester'))
        self.assertIn('Tester by nobody', m['credit'])
        self.assertEqual(m['clips']['names'], {'idle': 'm2m_idle_subtle', 'talk': 'm2m_idle_talking', 'walk': 'm2m_walk'})
        self.assertGreater(m['clips']['walk_speeds_mps']['walk'], 0)
        doc, binc = RC.read_glb(out / 'models' / 'kim.glb')
        rig = RC.Rig(doc)
        self.assertAlmostEqual(rig.height, 0.9, 2)
        toe, heel = rig.pos(rig.idx('ball_leaf_l')), rig.pos(rig.idx('foot_l'))
        self.assertGreater(toe[0] - heel[0], 0.05, 'it faces +X like every character')
        self.assertLess(abs(toe[2] - heel[2]), 0.01)
        self.assertEqual({a['name'] for a in doc['animations']}, {'m2m_idle_subtle', 'm2m_idle_talking', 'm2m_walk'})
        r2 = subprocess.run([sys.executable, '-I', str(STUDIO / 'tools' / 'script3d.py'), 'models', str(proj / 'script.json'), '--out', str(out)],
                            capture_output=True, text=True, env={**os.environ, **self.env})
        self.assertIn('unchanged (shelf tester)', r2.stdout)

    def test_check_names_a_wrong_shelf(self):
        import script3d as S3
        proj = self.tmp / 'chk'; proj.mkdir(exist_ok=True)
        d = script('pandda')
        (proj / 'script.json').write_text(json.dumps(d))
        errs = S3.Script(proj / 'script.json').errors
        self.assertTrue(any('shelf' in e and 'near it: panda' in e for e in errs), errs)

    def test_the_desk_offers_the_shelf_and_saves_a_pick(self):
        import review_desk as D
        here = self.tmp / 'job'; (here / 'out').mkdir(parents=True, exist_ok=True)
        (here / 'job.json').write_text(json.dumps({'format': 'pipeline_job.v1', 'name': 't', 'out': (here / 'out').as_posix(),
                                                   'stages': [{'id': 'models', 'cmd': ['x'], 'outputs': []}]}))
        d = script(None); d['characters'][0].pop('shelf')
        (here / 'script.json').write_text(json.dumps(d, indent=1))
        with mock.patch.dict(os.environ, self.env):
            desk = D.Desk(here / 'job.json')
            got = desk.models_data()
            self.assertEqual([x['id'] for x in got['shelf']], ['tester'])
            self.assertTrue(got['shelf'][0]['here'])
            self.assertIsNone(got['assets'][0]['shelf'])
            desk.models_save('characters', 'kim', {'model_from': 'pictures', 'shelf': 'tester'})
            self.assertEqual(json.loads((here / 'script.json').read_text())['characters'][0]['shelf'], 'tester')
            with self.assertRaises(ValueError):
                desk.models_save('characters', 'kim', {'model_from': 'pictures', 'shelf': 'carrot'})
            desk.models_save('characters', 'kim', {'model_from': 'pictures', 'shelf': ''})
            self.assertNotIn('shelf', json.loads((here / 'script.json').read_text())['characters'][0])


if __name__ == '__main__':
    unittest.main()
