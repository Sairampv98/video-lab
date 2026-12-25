"""Cloud batch 1: the review desk shows a model's parts, face shapes and clips beside the 3D view (desk.html, modelView).

The desk only turned a model round. Now a panel beside the view lists the mesh nodes with a tick each to show or hide them,
the clips with Play and Stop, and one slider per face shape, matched by name over all meshes. A model without clips or
shapes shows no empty boxes. tests/desk_model_page.mjs runs the desk's own modelView in headless Chrome and uses the panel:
- a sheet3d character with long hair (the drawn person of test_hair) and rig_clips' walk: unticking "hair" hides the hair,
  ticking it again brings back the same picture, the walk moves the bones, and Stop puts them back;
- the small MakeHuman-like body of test_makehuman (person()): the two blink sliders shut both eyes, and it has no clips box.
Needs Chrome, node and puppeteer-core; the character also needs sheet3d with its engines (about 10 s; skipped without).

Run: <venv python> -m unittest tests.test_desk_model
"""
import json, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(STUDIO / 'tools'))
import rig_clips as rc  # noqa: E402
from test_pages import have_browser  # noqa: E402


def desk(glb, *args):
    r = sp.run(['node', str(HERE / 'desk_model_page.mjs'), str(glb), *args], capture_output=True, text=True, cwd=STUDIO, timeout=240)
    line = next((x for x in r.stdout.splitlines() if x.startswith('DESK ')), None)
    if line is None:
        raise AssertionError(r.stdout[-800:] + r.stderr[-800:])
    out = json.loads(line[5:])
    if out['errors']:
        raise AssertionError('; '.join(out['errors']))
    return out


@unittest.skipUnless(have_browser(), 'needs Chrome, node and npm packages')
class T(unittest.TestCase):
    def test_a_character_hides_its_hair_and_walks(self):
        import test_armpit as A
        import test_hair as H
        with tempfile.TemporaryDirectory() as t:
            td = Path(t); A.pictures(td, 90); H.person(td, True)
            A.build(td, '--detail', '1')
            r = sp.run([sys.executable, str(STUDIO / 'tools' / 'rig_clips.py'), str(td / 'out' / 'model.glb'), '--out', str(td / 'walk.glb'),
                        '--clips', 'idle,walk'], capture_output=True, text=True, timeout=300)
            self.assertEqual(r.returncode, 0, r.stdout[-600:] + r.stderr[-600:])
            got = desk(td / 'walk.glb', '--hide', 'hair', '--clip', 'walk')
        self.assertIn('hair', got['parts'], 'this sheet3d made no hair node: rebuild it with sheet3d/devtools/mk.sh')
        self.assertIn('body', got['parts'])
        self.assertEqual(got['clips'], ['idle', 'walk'])
        self.assertEqual(got['boxes'], ['Parts', 'Clips'], 'no face shapes, so no empty box for them')
        h = got['hidden']
        self.assertFalse(h['visible'])
        self.assertGreater(h['changed'], 200, 'the hair is gone from the picture')
        self.assertLess(h['back'], 20, 'ticked again, the picture is as before')
        p = got['played']
        self.assertGreater(p['moved'], 0.05, 'the walk moves the bones (metres)')
        self.assertGreater(p['between'], 0.02, 'and keeps moving them')
        self.assertLess(p['after_stop'], 1e-4, 'Stop puts the model back in its rest pose')

    def test_the_small_body_shuts_its_eyes_with_the_sliders(self):
        import test_makehuman as M
        with tempfile.TemporaryDirectory() as t:
            glb = Path(t) / 'person.glb'
            rc.write_glb(glb, *M.person())
            got = desk(glb, '--shapes', 'eyeBlinkLeft,eyeBlinkRight')
        self.assertEqual(got['shapes'], M.SHAPES)
        self.assertEqual(got['clips'], [])
        self.assertEqual(got['boxes'], ['Parts', 'Face shapes'], 'no clips, so no empty clips box')
        s = got['shaped']
        self.assertEqual(s['moved'], 8, 'the four points of each eye, and nothing else')
        self.assertAlmostEqual(s['most'], 0.02, places=4)
        self.assertAlmostEqual(s['down'], -0.02, places=4)


if __name__ == '__main__':
    unittest.main(verbosity=2)
