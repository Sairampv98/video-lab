"""char_edit.py: one small edit file per character (docs/CHARACTER_EDIT_FILE.md), kept with the project and applied after
every build: its bones after the project's bone spec, its face over what was found, its grips over the props' own, its
moves for the clips. Uses the small skinned model of test_bones, so it needs no sheet3d build.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
sys.path.insert(0, str(HERE))
import char_edit as CE     # noqa: E402
import script3d as S       # noqa: E402
import test_bones as TB    # noqa: E402

JAW = {'op': 'add', 'name': 'jaw', 'parent': 'head', 'at': [0, 1.65, 0], 'face': {'kind': 'jaw', 'open_deg': 10},
       'region': {'shape': 'box', 'min': [0.05, 1.6, -0.1], 'max': [0.2, 1.65, 0.1]}, 'soft': 0.0, 'take_from': ['head']}
TAIL = {'op': 'add', 'name': 'tail_1', 'parent': 'spine_1', 'at': [-0.1, 0.9, 0],
        'region': {'shape': 'sphere', 'center': [-0.1, 0.85, 0], 'radius': 0.05}, 'soft': 0.0, 'take_from': ['spine_1']}


def script():
    return {'characters': [{'id': 'sam', 'kind': 'biped'}, {'id': 'mia', 'kind': 'biped'}],
            'props': [{'id': 'ball', 'grip': {}}, {'id': 'rock'}]}


class EditFile(unittest.TestCase):
    def setUp(self):
        self.keep = tempfile.TemporaryDirectory(); self.project = Path(self.keep.name)

    def tearDown(self):
        self.keep.cleanup()

    def write(self, cid, x):
        p = CE.path(self.project, cid); p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(x), encoding='utf-8')

    def test_mistakes_are_named_and_a_good_file_passes(self):
        d = script()
        self.write('sam', {'format': CE.FORMAT, 'character': 'sam', 'bones': [TAIL], 'face': {'jaw': {'open_deg': 18}},
                           'grips': {'ball': {'hands': 1, 'side': 'l'}}, 'log': [{'when': '2026-12-23T19:40', 'by': 'llm', 'what': 'a tail'}]})
        self.assertEqual(CE.problems(d, self.project), [])
        bad = {'no section "shape"': {'shape': []}, 'needs "op"': {'bones': [{'op': 'grow', 'name': 'x'}]},
               'open_deg': {'face': {'jaw': {'open_deg': 90}}}, 'no prop with a grip': {'grips': {'rock': {'hands': 1}}},
               'grips: ball': {'grips': {'ball': {'hands': 3}}}, '"format" must be': {'format': 'x'}}
        for words, part in bad.items():
            self.write('mia', {'format': CE.FORMAT, **part})
            self.assertTrue(any(words in e and 'mia' in e for e in CE.problems(d, self.project)), f'{words}: {CE.problems(d, self.project)}')
        self.write('nobody', {'format': CE.FORMAT})
        self.assertTrue(any('no character "nobody"' in e for e in CE.problems(d, self.project)))

    def test_script3d_check_reports_them(self):
        d = script(); d['characters'][0]['look'] = 'a man'
        sp = self.project / 'script.json'; sp.write_text(json.dumps(d))
        self.write('sam', {'format': CE.FORMAT, 'face': {'eyes': {'closed_scale': 3}}})
        self.assertTrue(any('edits/sam.json: face: eyes' in e for e in S.Script(sp).errors))

    def test_bones_go_after_the_project_spec_and_the_face_and_grips_over_what_was_found(self):
        spec = self.project / 'bones' / 'sam.json'; spec.parent.mkdir()
        spec.write_text(json.dumps({'format': 'bones.v1', 'ops': [JAW], 'moves': {'jaw': 'x'}}))
        work = self.project / 'work'
        self.assertEqual(CE.bone_spec(self.project, 'sam', spec, work), spec, 'no edit file: the project spec as it is')
        self.write('sam', {'format': CE.FORMAT, 'bones': [TAIL], 'moves': {'tail_1': 'y'}, 'face': {'jaw': {'open_deg': 18}, 'eyes': {'closed_scale': 0.3}},
                           'grips': {'ball': {'hands': 1}}, 'log': [{'by': 'llm', 'what': 'x'}]})
        got = json.loads(CE.bone_spec(self.project, 'sam', spec, work).read_text())
        self.assertEqual([o['name'] for o in got['ops']], ['jaw', 'tail_1']); self.assertEqual(got['moves'], {'jaw': 'x', 'tail_1': 'y'})
        self.assertEqual(json.loads(spec.read_text())['ops'], [JAW], 'the project spec itself is not changed')
        found = {'jaw': {'bone': 'jaw', 'open_deg': 10.0}, 'eyes': [{'bone': 'eye_l', 'closed_scale': 0.12}]}
        self.assertEqual(CE.face(found, self.project, 'sam'), {'jaw': {'bone': 'jaw', 'open_deg': 18.0}, 'eyes': [{'bone': 'eye_l', 'closed_scale': 0.3}]})
        self.assertEqual(found['jaw']['open_deg'], 10.0)
        d = script()
        self.assertEqual(CE.script_for(d, self.project, 'sam')['props'][0]['grip'], {'hands': 1})
        self.assertIs(CE.script_for(d, self.project, 'mia'), d, 'only this character holds it so')
        k = CE.key(self.project, 'sam')
        self.write('sam', {**json.loads(CE.path(self.project, 'sam').read_text()), 'log': [{'by': 'llm', 'what': 'y'}]})
        self.assertEqual(CE.key(self.project, 'sam'), k, 'a new log line builds nothing again')

    def test_a_build_keeps_the_edit_file_bones(self):
        """the models step's bone_edits on a fresh model: the project's jaw and the edit file's tail are both there"""
        glb = self.project / 'work' / 'man.glb'; glb.parent.mkdir(parents=True)
        TB.make_model(glb)
        spec = self.project / 'bones' / 'sam.json'; spec.parent.mkdir()
        spec.write_text(json.dumps({'format': 'bones.v1', 'ops': [JAW]}))
        self.write('sam', {'format': CE.FORMAT, 'bones': [TAIL], 'face': {'jaw': {'open_deg': 18}}})
        face = CE.face(S.bone_edits({'id': 'sam'}, glb, spec, self.project / 'work' / 'models', self.project), self.project, 'sam')
        names = [n.get('name') for n in TB.R.read_glb(glb)[0]['nodes']]
        self.assertIn('jaw', names); self.assertIn('tail_1', names)
        self.assertEqual(face['jaw']['open_deg'], 18.0)

    def test_the_command_line(self):
        sp = self.project / 'script.json'; sp.write_text(json.dumps(script()))
        self.assertEqual(CE.main(['new', str(sp), 'sam']), 0)
        self.assertEqual(json.loads(CE.path(self.project, 'sam').read_text())['format'], CE.FORMAT)
        self.assertEqual(CE.main(['new', str(sp), 'sam']), 1, 'an edit file is never written over')
        self.assertEqual(CE.main(['check', str(sp)]), 0)
        self.write('mia', {'format': 'x'})
        self.assertEqual(CE.main(['check', str(sp)]), 2)
        self.assertEqual(CE.main(['show', str(sp), 'sam']), 0)


if __name__ == '__main__':
    unittest.main()
