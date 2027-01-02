"""Spec desk-script (spec/desk-script/SPEC.md), batch 88: into the next scene, the camera, and one check for the form and the step.

S6   choosing a transition sets a length that works (0.5 s) and shows the field: a "dissolve" passes "check" and "validate"
S7   the fields that only some kinds use come with that kind: for each of the 21 kinds, what the form saves passes validate_scenes.py
S8   the check refuses a length that the two scenes cannot hold, with a sentence, before the run
S9   whose shoulder, lens, side, push, focus on, aperture and motion blur can be set in the desk, each with its usual value beside it
S10  over_shoulder needs "whose shoulder" and keys needs a list of keys, or the check refuses it (fault 22)
S11  one function says what a later step would refuse, for the form and for "check": faults 1, 10, 19 and 22 are refused at "check"
S12  a transition changed in Shotcut (a marker's text) comes back into script.json, so the form shows it and a run from the start keeps it

The pages run in headless Chrome (tests/desk_safe_page.mjs); those cases are skipped without Chrome, node and puppeteer-core.
Run: <venv python> -m unittest tests.test_desk_joins
"""
import copy
import json
import subprocess as sp
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(STUDIO / 'tools'))
from test_desk_safe import run_pages  # noqa: E402
from test_pages import have_browser  # noqa: E402
import new_project as NP  # noqa: E402
import review_desk as D  # noqa: E402
import script3d as S3  # noqa: E402
import script_check as SC  # noqa: E402
import validate_scenes as V  # noqa: E402


def project(folder, n=2, words='One two three four five six seven.'):
    """a project with hero in every scene, n scenes of the same words"""
    here = Path(folder) / 'joins'
    assert NP.main([str(here), '--title', 'Joins']) == 0
    job = json.loads((here / 'job.json').read_text()); job['out'] = (here / 'out').as_posix(); NP.write_job(here / 'job.json', job)
    d = json.loads((here / 'script.json').read_text())
    s = d['scenes'][0]
    d['scenes'] = [dict(copy.deepcopy(s), id=f's{i + 1:02d}', vo=words) for i in range(n)]
    (here / 'script.json').write_text(json.dumps(d, indent=1) + '\n', encoding='utf-8')
    D.Desk(here / 'job.json').script_save(d)
    return here, json.loads((here / 'script.json').read_text())


def problems(here, d):
    """what "check" says, and what the form says, of the script d"""
    (here / 'script.json').write_text(json.dumps(d, indent=1), encoding='utf-8')
    r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'script3d.py'), 'check', str(here / 'script.json')],
               capture_output=True, text=True, cwd=STUDIO)
    said = [x.strip() for x in r.stdout.splitlines() if x.startswith('  ')]
    return r.returncode, said, D.Desk(here / 'job.json').script_check(d)['problems']


def scenes_doc(d):
    """the scene list the run makes from the script, with each scene as long as "shots" reckons it before the voice"""
    return {'format': 'scenes.v1', 'fps': 24, 'scenes': [{'id': sc['id'], 'duration_s': SC.scene_seconds(d, i), 'transition': S3.join_of(sc),
                                                          'handles_s': {'head_s': 1, 'tail_s': 1}} for i, sc in enumerate(d['scenes'])]}


class OneCheck(unittest.TestCase):
    """S8, S10, S11: every known fault is refused at "check", in the same words as the form, before any later step"""
    @classmethod
    def setUpClass(cls):
        cls.keep = tempfile.TemporaryDirectory()
        cls.here, cls.d = project(cls.keep.name)

    @classmethod
    def tearDownClass(cls):
        cls.keep.cleanup()

    def bad(self, change, words):
        d = copy.deepcopy(self.d); change(d)
        rc, said, form = problems(self.here, d)
        self.assertNotEqual(rc, 0, f'"check" let it pass: {said}')
        self.assertTrue(any(words in x for x in said), f'{words!r} not in {said}')
        self.assertEqual(said, form, 'the form and the step say the same, from one function')
        return said

    def test_a_good_script_passes(self):
        rc, said, form = problems(self.here, self.d)
        self.assertEqual((rc, said, form), (0, [], []))

    def test_fault_1_a_dissolve_without_a_length(self):
        self.bad(lambda d: d['scenes'][0].update(transition={'type': 'dissolve'}), 'needs a length; 0.5 s is usual')

    def test_fault_10_values_no_step_can_use(self):
        cam = lambda d: d['scenes'][0]['camera']
        self.bad(lambda d: d.update(voice='bob'), '"bob" is not a voice')
        self.bad(lambda d: d.update(fps=-5), 'fps -5 cannot be used')
        self.bad(lambda d: d['characters'][0].update(height_m=900), 'height 900 m is too tall')
        self.bad(lambda d: cam(d).update(lens=900), 'a 900 mm lens cannot be used')
        self.bad(lambda d: cam(d).update(focus_on='nobody'), 'focus on "nobody" is not in this scene')
        self.bad(lambda d: d['scenes'][0]['cast'][0].update(actions=[{'do': 'fly_to_moon'}]), 'there is no preset clip "fly_to_moon"')
        self.bad(lambda d: d['scenes'][0].update(vo=[{'who': 'hero', 'text': 'Hi.', 'voice': 'bob'}]), 'vo line 1: "bob" is not a voice')

    def test_fault_19_a_cape_on_a_stand_in(self):
        self.bad(lambda d: d['characters'][0].update(bends={'cape': {}}), 'its cape needs a body with bones')
        # with its pictures it is built with bones, and the cape is fine
        pics = self.here / 'pictures' / 'hero'
        pics.mkdir(parents=True)
        for f in (STUDIO / 'projects' / 'cc0_sample' / 'sample_pictures' / 'walker').glob('walker_*.png'):
            (pics / f.name.replace('walker', 'hero')).write_bytes(f.read_bytes())
        try:
            d = copy.deepcopy(self.d); d['characters'][0]['bends'] = {'cape': {}}
            self.assertEqual(problems(self.here, d)[:2], (0, []))
        finally:
            for f in pics.iterdir():
                f.unlink()
            pics.rmdir(); pics.parent.rmdir()

    def test_fault_22_s10_shots_that_cannot_work(self):
        self.bad(lambda d: d['scenes'][0]['camera'].update(shot='over_shoulder'), 'needs whose shoulder (camera.from), one of hero')
        self.bad(lambda d: d['scenes'][0]['camera'].update(shot='keys'), 'a "keys" shot needs a list of keys')
        ok = copy.deepcopy(self.d)
        ok['scenes'][0]['camera'] = {'shot': 'over_shoulder', 'from': 'hero'}
        ok['scenes'][1]['camera'] = {'shot': 'keys', 'keys': [{'t': 0, 'position': [0, -4, 1.6], 'target': [0, 0, 1.2]},
                                                              {'t': 2, 'position': [1, -3, 1.6], 'target': [0, 0, 1.2], 'lens': 50}]}
        self.assertEqual(problems(self.here, ok)[:2], (0, []))

    def test_s8_a_length_the_scenes_cannot_hold(self):
        short = copy.deepcopy(self.d)
        for sc in short['scenes']:
            sc['vo'] = 'Three short words.'
        self.assertLess(SC.scene_seconds(short, 0), 3.5)
        d = copy.deepcopy(short); d['scenes'][0]['transition'] = {'type': 'dissolve', 'length_s': 5}
        rc, said, _ = problems(self.here, d)
        self.assertEqual(said, ['scene s01: the dissolve into the next scene is 5 s; a transition is at most 3 s'])
        d['scenes'][0]['transition']['length_s'] = 2.5
        said = self.bad(lambda x: x.update(scenes=d['scenes']), 'the two scenes can hold at most')
        self.assertIn('make it shorter', said[0])
        d['scenes'][0]['transition']['length_s'] = 0.5
        self.assertEqual(problems(self.here, d)[:2], (0, []))

    def test_a_cut_without_a_length_joins_at_0(self):
        d = copy.deepcopy(self.d); d['scenes'][0]['transition'] = {'type': 'cut'}
        self.assertEqual(problems(self.here, d)[:2], (0, []))
        self.assertEqual(V.validate(scenes_doc(d))[0], [])
        d['scenes'][0]['transition'] = {'type': 'cut', 'length_s': 0.4}
        self.bad(lambda x: x.update(scenes=d['scenes']), 'its length must be 0')


class Joins(unittest.TestCase):
    """S6, S7 on the Python side: the transition the form makes for each kind (script_check.transition_for, which the page's
    sfJoin follows) passes "check" and validate_scenes.py"""
    def test_every_kind(self):
        with tempfile.TemporaryDirectory() as t:
            here, d0 = project(t)
            for kind in SC.TRANSITION_KINDS:
                d = copy.deepcopy(d0)
                d['scenes'][0]['transition'] = SC.transition_for(kind, {'length_s': 0.7, 'direction': 'left', 'color': '#102030', 'amount': 0.3})
                t_ = d['scenes'][0]['transition']
                self.assertLessEqual(set(t_) - {'type', 'length_s'}, set(SC.transition_fields(kind)), kind)
                self.assertEqual(t_['length_s'], 0 if kind in SC.HARD else 0.7, kind)
                self.assertEqual(problems(here, d)[:2], (0, []), kind)
                self.assertEqual(V.validate(scenes_doc(d))[0], [], kind)
            self.assertEqual(SC.transition_for('dissolve'), {'type': 'dissolve', 'length_s': 0.5})
            self.assertEqual(SC.transition_fields('whip'), ['length_s', 'anchor', 'direction'])
            self.assertEqual(SC.transition_usual('dip')['color'], '#000000')


class FromTheEditor(unittest.TestCase):
    """S12: change a marker's text in the Shotcut project, save, press Run on: script.json has the new transition"""
    def test_marker_comes_back(self):
        import editor_bridge as B
        import test_editor_bridge as TB       # its marker surgery, as Shotcut saves it
        with tempfile.TemporaryDirectory() as t:
            here, d = project(t, 4)
            doc = {'format': 'scenes.v1', 'episode': 'joins', 'fps': 24, 'scenes': [{'id': sc['id'], 'duration_s': 2.0, 'vo': sc['vo'],
                   'transition': S3.join_of(sc)} for sc in d['scenes']]}            # the exported film has the script's dissolves
            clips = {sc['id']: {'path': (Path(t) / f'{sc["id"]}.mp4').as_posix(), 'in_s': 0.2, 'dur_s': 2.0, 'media_dur_s': 2.5} for sc in d['scenes']}
            root = ET.fromstring(B.to_mlt(B.build_from_join_finish(name='joins', scenes_doc=doc, clips=clips)))
            TB.set_marker_text(root, 0, 'transition fade 0.6s')
            desk = D.Desk(here / 'job.json'); desk.dry = True
            mlt = desk.out / 'edit' / 'joins.mlt'; mlt.parent.mkdir(parents=True, exist_ok=True)
            mlt.write_text(ET.tostring(root, encoding='unicode'), encoding='utf-8')
            mine = desk.load()
            mine['edits'][mlt.as_posix()] = {'status': 'saved', 'after': 'shotcut_import', 'rerun': 'validate'}
            desk.save(mine)
            versions = len(list((here / 'versions').glob('script.*.json')))
            self.assertTrue(desk.rerender()['ok'])                        # "Run on": the import, then the script
            got = json.loads((here / 'script.json').read_text())
            self.assertEqual(got['scenes'][0]['transition'], {'type': 'fade', 'length_s': 0.6})
            self.assertEqual([s.get('transition') for s in got['scenes'][1:]], [s.get('transition') for s in d['scenes'][1:]])
            self.assertEqual(len(list((here / 'versions').glob('script.*.json'))), versions + 1, 'the script before is kept')
            self.assertEqual(desk.script_form()['script']['scenes'][0]['transition'], {'type': 'fade', 'length_s': 0.6}, 'the form shows it')
            imported = json.loads(next(desk.out.glob('*.scenes.v1.json')).read_text())
            self.assertEqual(S3.join_of(got['scenes'][0]), imported['scenes'][0]['transition'], 'a run from the start joins the same way')
            self.assertIn('fade 0.6 s', (desk.out / 'review' / 'desk.log').read_text() if (desk.out / 'review' / 'desk.log').exists()
                          else Path(desk.log_path).read_text())
            self.assertEqual(desk.transitions_back(), [], 'a second time changes nothing')


@unittest.skipUnless(have_browser(), 'needs Chrome, node and npm packages')
class Form(unittest.TestCase):
    """S6, S7, S9, S10 on the page: the real menus and boxes, the real Save"""
    @classmethod
    def setUpClass(cls):
        cls.keep = tempfile.TemporaryDirectory()
        cls.here, cls.d = project(cls.keep.name)
        cases = [{'name': f'join_{k}', 'do': 'join_kind', 'kind': k, 'script': cls.d} for k in SC.TRANSITION_KINDS]
        cases += [{'name': 'camera_fields', 'script': cls.d}, {'name': 'camera_over_shoulder', 'script': cls.d},
                  {'name': 'camera_keys', 'script': cls.d}]
        cls.got = run_pages(cls.here, cases)

    @classmethod
    def tearDownClass(cls):
        cls.keep.cleanup()

    def case(self, name):
        c = self.got['cases'][name]
        self.assertNotIn('error', c, c.get('error'))
        self.assertEqual(c['answer']['status'], 200)
        return c

    def test_s6_s7_every_kind_shows_its_fields_and_saves_what_works(self):
        for kind in SC.TRANSITION_KINDS:
            c = self.case(f'join_{kind}')
            self.assertEqual(c['shown'], SC.transition_fields(kind), kind)
            t = c['after']['scenes'][0]['transition']
            self.assertEqual(t, SC.transition_for(kind), kind)
            if 'length_s' in c['shown']:
                self.assertEqual(c['length_box'], '0.5', kind)
                self.assertIn('usual: 0.5 s', c['usual'], kind)
            d = copy.deepcopy(c['after'])
            self.assertEqual(V.validate(scenes_doc(d))[0], [], kind)
            self.assertEqual(c['problems'], [], kind)

    def test_s9_every_camera_field_but_keys_is_set_in_the_desk(self):
        c = self.case('camera_fields')
        cam = c['after']['scenes'][0]['camera']
        self.assertEqual(cam, {'shot': 'close', 'on': ['hero'], 'lens': 85, 'side_deg': 30, 'push': -0.2, 'focus_on': 'hero', 'f_stop': 2, 'motion_blur': 4})
        self.assertEqual(c['usual']['camera.lens'], 'usual: 60 mm for close shots')
        self.assertTrue(all(c['usual'][k] for k in ('camera.side_deg', 'camera.push', 'camera.focus_on', 'camera.f_stop', 'camera.motion_blur')), c['usual'])
        self.assertEqual(c['problems'], [])

    def test_s10_over_shoulder_asks_whose_shoulder(self):
        c = self.case('camera_over_shoulder')
        self.assertEqual(c['first_problems'], ['scene s01: an over-the-shoulder shot needs whose shoulder (camera.from), one of hero'])
        self.assertEqual(c['after']['scenes'][0]['camera'], {'shot': 'over_shoulder', 'on': ['hero'], 'from': 'hero'})
        self.assertEqual(c['problems'], [])

    def test_s10_keys_asks_for_keys(self):
        c = self.case('camera_keys')
        self.assertEqual(c['first_problems'], ['scene s01: a "keys" shot needs a list of keys, each with a time, a camera position and what it looks at (camera.keys)'])
        self.assertEqual(c['after']['scenes'][0]['camera']['keys'], [{'t': 0, 'position': [0, -4, 1.6], 'target': [0, 0, 1.2]},
                                                                     {'t': 2.5, 'position': [1.5, -4, 1.6], 'target': [0, 0, 1.2], 'lens': 50}])
        self.assertEqual(c['problems'], [])

    def test_no_errors_on_the_pages(self):
        self.assertEqual(self.got['errors'], [])


if __name__ == '__main__':
    unittest.main(verbosity=2)
