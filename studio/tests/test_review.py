"""Review stops: pipeline.py run --review stop/end, approve, note, notes, fix, resolve, and the contact sheets."""
import json, os, shutil, struct, subprocess as sp, sys, tempfile, time, unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent / 'tools'
sys.path.insert(0, str(TOOLS))
import review as RV  # noqa: E402

PIPE = TOOLS / 'pipeline.py'
FF = shutil.which('ffmpeg') or 'ffmpeg'


def cube_glb(path, color=(0.8, 0.2, 0.2, 1)):
    v = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], '<f4')
    f = np.array([0, 1, 3, 0, 3, 2, 4, 6, 7, 4, 7, 5, 0, 4, 5, 0, 5, 1, 2, 3, 7, 2, 7, 6, 0, 2, 6, 0, 6, 4, 1, 5, 7, 1, 7, 3], '<u2')
    binc = v.tobytes() + f.tobytes()
    doc = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}],
           'nodes': [{'mesh': 0, 'rotation': [0, 0.3826834, 0, 0.9238795]}],
           'meshes': [{'primitives': [{'attributes': {'POSITION': 0}, 'indices': 1, 'material': 0}]}],
           'materials': [{'pbrMetallicRoughness': {'baseColorFactor': list(color)}}],
           'buffers': [{'byteLength': len(binc)}],
           'bufferViews': [{'buffer': 0, 'byteLength': v.nbytes}, {'buffer': 0, 'byteOffset': v.nbytes, 'byteLength': f.nbytes}],
           'accessors': [{'bufferView': 0, 'componentType': 5126, 'count': 8, 'type': 'VEC3', 'min': [-1] * 3, 'max': [1] * 3},
                         {'bufferView': 1, 'componentType': 5123, 'count': 36, 'type': 'SCALAR'}]}
    j = json.dumps(doc).encode()
    j += b' ' * (-len(j) % 4)
    binc += b'\0' * (-len(binc) % 4)
    body = struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(binc), b'BIN\0') + binc
    Path(path).write_bytes(struct.pack('<4sII', b'glTF', 2, 12 + len(body)) + body)


def py(code):
    return ['{py}', '-c', code]


def make_job(d):
    d = Path(d)
    (d / 'src').mkdir()
    (d / 'src' / 'script.txt').write_text('v1\n')
    cube_glb(d / 'src' / 'cube.glb')
    ff = FF.replace('\\', '/')
    job = {'format': 'pipeline_job.v1', 'name': 'tiny', 'title': 'Tiny review job', 'out': (d / 'out').as_posix(),
           'stages': [
               {'id': 'check', 'tool': 'python', 'cmd': py('print("ok")'), 'outputs': []},
               {'id': 'model', 'tool': 'python', 'inputs': ['{here}/src/cube.glb'],
                'cmd': py(f'import shutil,os;os.makedirs("{{out}}/models",exist_ok=True);shutil.copy("{{here}}/src/cube.glb","{{out}}/models/cube.glb")'),
                'outputs': ['{out}/models/cube.glb']},
               {'id': 'clip', 'tool': 'ffmpeg', 'inputs': ['{here}/src/script.txt', '{out}/models/cube.glb'],
                'cmd': [ff, '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc=size=320x180:rate=10:duration=2',
                        '-pix_fmt', 'yuv420p', '{out}/clip.mp4'],
                'outputs': ['{out}/clip.mp4']},
               {'id': 'sound', 'tool': 'ffmpeg', 'inputs': ['{out}/clip.mp4'],
                'cmd': [ff, '-v', 'error', '-y', '-f', 'lavfi', '-i', 'sine=frequency=440:duration=2', '{out}/tone.wav'],
                'outputs': ['{out}/tone.wav']},
               {'id': 'report', 'tool': 'python', 'inputs': ['{out}/tone.wav'], 'review': False,
                'cmd': py('import json;json.dump({"ok":True,"n":3},open("{out}/report.json","w"))'),
                'outputs': ['{out}/report.json']}]}
    (d / 'job.json').write_text(json.dumps(job, indent=1))
    return d / 'job.json', d / 'out'


def pipe(*args):
    r = sp.run([sys.executable, '-I', str(PIPE), *map(str, args)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def recs(out):
    return json.loads((out / 'pipeline_status.json').read_text())['stages']


class Draft(unittest.TestCase):
    def test_draft_skips_the_slow_part_and_the_next_run_redoes_it(self):
        with tempfile.TemporaryDirectory() as d:
            job, out = make_job(d)
            j = json.loads(job.read_text())
            j['stages'][-1]['cmd'] = py('import json,sys;json.dump({"draft":"--draft" in sys.argv},open("{out}/report.json","w"))')
            j['stages'][-1]['draft_args'] = ['--draft']
            job.write_text(json.dumps(j))
            rc, log = pipe('run', job, '--draft')
            self.assertEqual(rc, 0, log)
            self.assertIn('DRAFT', log)
            self.assertTrue(json.loads((out / 'report.json').read_text())['draft'])
            self.assertTrue(recs(out)['report']['draft'])
            rc, log = pipe('run', job, '--draft')                       # a draft run keeps the draft
            self.assertIn('report: skipped', log)
            rc, log = pipe('run', job)                                  # the real run redoes it
            self.assertEqual(rc, 0, log)
            self.assertIn('report: done', log)
            self.assertFalse(json.loads((out / 'report.json').read_text())['draft'])
            self.assertNotIn('draft', recs(out)['report'])
            self.assertIn('clip: skipped', log)                         # stages without draft_args are not redone


class ReadByCmd(unittest.TestCase):
    def test_a_project_file_named_in_a_command_is_an_input(self):
        """a stage that reads the script is redone when the script changes, even if its "inputs" leave the script out;
        what it writes into the project folder itself does not make it run again and again"""
        with tempfile.TemporaryDirectory() as d:
            job, out = make_job(d)
            j = json.loads(job.read_text())
            j['stages'][-1]['cmd'] = py('import json;open("{here}/src/made.txt","w").write("x");'
                                        'json.dump({"read":open("{here}/src/script.txt").read()},open("{out}/report.json","w"))') + ['{here}/src/script.txt', '{here}/src/made.txt']
            j['stages'][-1]['outputs'] = ['{out}/report.json', '{here}/src/made.txt']
            j['stages'][2]['inputs'] = ['{out}/models/cube.glb']          # so that nothing before it reads the script
            job.write_text(json.dumps(j))
            rc, log = pipe('run', job)
            self.assertEqual(rc, 0, log)
            rc, log = pipe('run', job)
            self.assertIn('report: skipped', log, 'what it writes itself is no reason to run again')
            time.sleep(1.2)
            (Path(d) / 'src' / 'script.txt').write_text('v2\n')
            later = time.time() + 5
            os.utime(Path(d) / 'src' / 'script.txt', (later, later))
            rc, log = pipe('run', job)
            self.assertEqual(rc, 0, log)
            self.assertIn('report: done', log)
            self.assertEqual(json.loads((out / 'report.json').read_text())['read'], 'v2\n')


class Sheets(unittest.TestCase):
    def test_clay_render_shows_the_model(self):
        with tempfile.TemporaryDirectory() as d:
            cube_glb(Path(d) / 'c.glb')
            tris, cols, info = RV.glb_triangles(Path(d) / 'c.glb')
            self.assertEqual(info['triangles'], 12)
            self.assertAlmostEqual(info['size_m'][1], 2.0, places=3)
            self.assertAlmostEqual(info['size_m'][0], 2 * 2 ** 0.5, places=2)     # the node's 45 degree turn is applied
            im = np.asarray(RV.clay(tris, cols, 0, 128))
            centre = im[54:74, 54:74].reshape(-1, 3)
            self.assertTrue((centre[:, 0] > centre[:, 2] + 40).all(), 'the red cube fills the middle')
            self.assertTrue((im[:6, :6] == (52, 58, 68)).all(), 'the corner stays background')

    def test_notes_file_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            RV.write_notes(d, {'render': [{'done': False, 'text': 'lion too dark in s02'}],
                               'mix': [{'done': True, 'text': 'music too loud'}]}, 'x', ['mix', 'render'])
            p = RV.notes_path(d)
            txt = p.read_text()
            self.assertLess(txt.index('## mix'), txt.index('## render'))
            p.write_text(txt + '- [ ] hare floats above the ground\n')       # a hand edit lands in the last section
            n = RV.read_notes(d)
            self.assertEqual([x['text'] for x in n['render']], ['lion too dark in s02', 'hare floats above the ground'])
            self.assertEqual(list(RV.open_notes(d)), ['render'])


class Stops(unittest.TestCase):
    def test_stop_after_each_stage(self):
        with tempfile.TemporaryDirectory() as d:
            job, out = make_job(d)
            rc, log = pipe('run', job, '--review', 'stop')
            self.assertEqual(rc, 3, log)                              # 'check' has nothing to show, 'model' stops
            self.assertIn("REVIEW STOP after 'model'", log)
            self.assertTrue((out / 'review' / 'model' / 'sheet.jpg').exists())
            r = recs(out)
            self.assertEqual(r['check']['review']['state'], 'approved')
            self.assertEqual(r['model']['review']['state'], 'waiting')
            self.assertNotIn('clip', r)
            st = json.loads((out / 'pipeline_status.json').read_text())['status']
            self.assertIn("waiting for your review of 'model'", st['headline'])
            self.assertIn('review/index.html', (out / 'status.html').read_text())
            rc, log = pipe('run', job, '--review', 'stop')            # no answer yet: it holds
            self.assertEqual(rc, 3)
            self.assertNotIn('clip', recs(out))
            self.assertEqual(pipe('approve', job)[0], 0)              # the one waiting
            rc, log = pipe('run', job, '--review', 'stop')
            self.assertEqual(rc, 3)
            self.assertIn("after 'clip'", log)
            summ = json.loads((out / 'review' / 'clip' / 'summary.json').read_text())
            self.assertEqual(summ['facts']['clip.mp4']['width'], 320)
            self.assertEqual(pipe('approve', job, 'clip')[0], 0)
            rc, log = pipe('run', job, '--review', 'stop')
            self.assertIn("after 'sound'", log)
            summ = json.loads((out / 'review' / 'sound' / 'summary.json').read_text())
            self.assertAlmostEqual(summ['facts']['tone.wav']['duration_s'], 2.0, places=1)
            self.assertIn('lufs', summ['facts']['tone.wav'])
            pipe('approve', job, 'sound')
            rc, log = pipe('run', job, '--review', 'stop')            # 'report' says review: false
            self.assertEqual(rc, 0, log)
            self.assertTrue(recs(out)['report']['review']['auto'])

    def test_run_through_then_fix_notes(self):
        with tempfile.TemporaryDirectory() as d:
            job, out = make_job(d)
            rc, log = pipe('run', job, '--review', 'end')
            self.assertEqual(rc, 0, log)
            for s in ('model', 'clip', 'sound'):
                self.assertTrue((out / 'review' / s / 'sheet.jpg').exists(), s)
                self.assertEqual(recs(out)[s]['review']['state'], 'waiting')
            self.assertFalse((out / 'review' / 'report').exists())
            page = (out / 'review' / 'index.html').read_text()
            self.assertIn('id="clip"', page)
            before = recs(out)
            time.sleep(1.2)                                            # resume allows 1 s of clock slack
            rc, log = pipe('note', job, 'clip', 'make it', 'longer')
            self.assertEqual(rc, 0, log)
            self.assertIn('- [ ] make it longer', RV.notes_path(out).read_text())
            self.assertEqual(recs(out)['clip']['review']['state'], 'notes')
            rc, log = pipe('notes', job, '--json')
            rows = json.loads(log)['open']
            self.assertEqual([(r['stage'], r['note']) for r in rows], [('clip', 'make it longer')])
            self.assertTrue(rows[0]['sheet'].endswith('review/clip/sheet.jpg'))
            self.assertEqual(pipe('note', job, 'nope', 'x')[0], 2)

            rc, log = pipe('fix', job)
            self.assertEqual(rc, 0, log)
            after = recs(out)
            self.assertEqual(after['model']['started_ts'], before['model']['started_ts'])     # earlier stage untouched
            self.assertGreater(after['clip']['started_ts'], before['clip']['started_ts'])      # forced
            self.assertGreater(after['sound']['started_ts'], before['sound']['started_ts'])    # its input changed
            self.assertTrue((out / 'review' / 'clip' / 'prev.jpg').exists())
            self.assertIn('make it longer', after['clip']['review']['tried'])
            self.assertNotIn('rerun', after['clip']['review'])
            rc, log = pipe('fix', job)                                 # the note was tried: nothing to do
            self.assertIn('nothing to fix', log)
            self.assertEqual(pipe('resolve', job, 'clip')[0], 0)
            self.assertIn('- [x] make it longer', RV.notes_path(out).read_text())
            self.assertEqual(pipe('approve', job, '--all')[0], 0)
            self.assertTrue(all(r['review']['state'] == 'approved' for r in recs(out).values() if r.get('review')))

    def test_a_rerun_after_approval_needs_a_new_look(self):
        with tempfile.TemporaryDirectory() as d:
            job, out = make_job(d)
            pipe('run', job, '--review', 'end')
            pipe('approve', job, '--all')
            time.sleep(1.2)
            (Path(d) / 'src' / 'script.txt').write_text('v2\n')         # an edit upstream of 'clip'
            rc, log = pipe('run', job)                                  # a plain run, no review
            self.assertEqual(rc, 0, log)
            self.assertEqual(recs(out)['clip']['review']['state'], 'stale')
            rc, log = pipe('run', job, '--review', 'stop')               # stop mode asks for a new look at it
            self.assertEqual(rc, 3)
            self.assertIn("after 'clip'", log)
            self.assertTrue((out / 'review' / 'clip' / 'prev.jpg').exists())


class Desk(unittest.TestCase):
    def setUp(self):
        os.environ['REVIEW_DESK_DRYRUN'] = '1'
        os.environ['TEXT_EDITOR'] = sys.executable          # any program that exists: nothing is opened in a dry run
        import review_desk
        self.D = review_desk

    def test_edit_save_and_rerender(self):
        with tempfile.TemporaryDirectory() as d:
            job, out = make_job(d)
            self.assertEqual(pipe('run', job, '--review', 'end')[0], 0)
            desk = self.D.Desk(job)
            snap = desk.snapshot()
            rep = next(s for s in snap['stages'] if s['id'] == 'report')
            a = rep['assets'][0]
            self.assertEqual(a['name'], 'report.json')
            e = next(e for e in a['edits'] if e['editor'] == 'text')
            self.assertTrue(e['ready'])
            model = next(s for s in snap['stages'] if s['id'] == 'model')['assets'][0]
            self.assertEqual([x['editor'] for x in model['edits']], ['blender'])
            r = desk.open_edit(a['id'], e['file'])
            self.assertTrue(r['ok'] and r['dry'])
            self.assertEqual(desk.load()['launches'][-1]['cmd'], [sys.executable, e['file']])
            with self.assertRaises(KeyError):                            # only the files the desk offers
                desk.open_edit(a['id'], (Path(d) / 'job.json').as_posix())
            time.sleep(1.1)
            os.utime(e['file'])                                          # saved with no change: not an edit
            self.assertEqual(desk.snapshot()['edits'][e['file']]['status'], 'open')
            time.sleep(1.1)
            Path(e['file']).write_text('{"ok": false, "n": 4}')          # "saved in the program"
            snap = desk.snapshot()
            self.assertEqual(snap['edits'][e['file']]['status'], 'saved')
            plan = desk.run_plan()                                      # what Run on / re-render will run, before it does
            self.assertEqual(plan['from'], 'report')
            self.assertEqual([x['id'] for x in plan['steps']], ['report'])
            self.assertEqual(plan['edits'], ['report.json'])
            r = desk.rerender('end')
            self.assertEqual(r['from'], 'report')
            self.assertTrue(recs(out)['report']['review']['rerun'])
            self.assertEqual(desk.load()['edits'][e['file']]['status'], 'sent')
            before = recs(out)['report']['started_ts']
            self.assertEqual(pipe('run', job, '--review', 'end')[0], 0)    # what the desk starts, run here in the foreground
            self.assertGreater(recs(out)['report']['started_ts'], before)
            self.assertNotIn('rerun', recs(out)['report']['review'])
            r = desk.rerender('stop')                                   # nothing saved: it just goes on
            self.assertTrue(r['ok']); self.assertIsNone(r['from'])

    def test_a_run_rewriting_an_open_file_is_not_a_save_and_stand_ins_are_not_edited(self):
        with tempfile.TemporaryDirectory() as d:
            job, out = make_job(d)
            self.assertEqual(pipe('run', job, '--review', 'end')[0], 0)
            (out / 'models.json').write_text(json.dumps({'cube': {'kind': 'prop', 'source': 'standin'}}))
            desk = self.D.Desk(job)
            model = next(s for s in desk.snapshot()['stages'] if s['id'] == 'model')['assets'][0]
            self.assertTrue(model['standin'])
            self.assertEqual([(x['editor'], x['ready'], 'stand-in' in x['blocked']) for x in model['edits']],
                             [('blender', False, True)])
            with self.assertRaises(RuntimeError):                     # "not installed": nothing is opened
                r = desk.open_edit(model['id'], model['edits'][0]['file'])
                if not r['ok']:
                    raise RuntimeError(r['error'])
            rep = next(s for s in desk.snapshot()['stages'] if s['id'] == 'report')['assets'][0]
            e = next(e for e in rep['edits'] if e['editor'] == 'text')
            desk.open_edit(rep['id'], e['file'])
            time.sleep(1.1)
            self.assertEqual(pipe('run', job, '--from', 'report', '--review', 'end')[0], 0)
            Path(e['file']).write_text('{"ok": true, "n": 5}')          # changed while the report step ran (the vfx step
            t = recs(out)['report']['started_ts'] + 0.05                 # rewrites its .ecproj files the same way)
            os.utime(e['file'], (t, t))
            self.assertEqual(desk.snapshot()['edits'][e['file']]['status'], 'open')

    def test_prompts_fields_and_pictures(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / 'script.json').write_text(json.dumps({'id': 'x', 'characters': [{'id': 'hare', 'name': 'Hare', 'look': 'grey'}],
                                                       'props': [], 'environments': [], 'scenes': []}, indent=1))
            (d / 'out' / 'pictures').mkdir(parents=True)
            (d / 'out' / 'pictures' / 'hare.md').write_text('Save the picture as `hare_front.png`.\n\n```\nDraw the FRONT view.\n```\n')
            png = b'\x89PNG\r\n\x1a\n' + b'0' * 20
            p1 = self.D.save_picture(d, 'hare', 'front', png)
            p2 = self.D.save_picture(d, 'hare', 'front', png)
            self.assertEqual(p1, p2)
            self.assertEqual(len(list((d / 'pictures' / 'hare' / '_old').rglob('front.png'))), 1)   # the old one is kept
            with self.assertRaises(ValueError):
                self.D.save_picture(d, 'hare', '../evil', png)
            with self.assertRaises(ValueError):
                self.D.save_picture(d, 'hare', 'front', b'not a picture')
            sets = self.D.prompt_sets(d, d / 'out')
            self.assertEqual(sets[0]['prompts'], [{'for': 'hare_front.png', 'text': 'Draw the FRONT view.'}])
            self.assertEqual(len(sets[0]['pictures']), 1)
            self.D.save_fields(d, 'characters', 'hare', {'look': 'grey with a white tail'})
            self.assertEqual(json.loads((d / 'script.json').read_text())['characters'][0]['look'], 'grey with a white tail')
            self.assertTrue((d / 'script.json.bak').exists())

    def test_choices_voices_and_pacing(self):
        with tempfile.TemporaryDirectory() as d:
            job, out = make_job(d)
            sc = {'id': 'x', 'voice': 'am_michael', 'voices': {'Hare': 'af_heart'}, 'scenes': [
                {'id': 's01', 'vo': 'An old scholar told stories. Then more.'},
                {'id': 's02', 'hold_s': 3, 'vo': [{'who': 'Hare', 'text': 'Down there, my king.'}, {'who': 'Lion', 'text': 'I will fight!'}]}]}
            (Path(d) / 'script.json').write_text(json.dumps(sc, indent=1))
            self.D.kokoro_voices.v = ['af_heart', 'am_michael', 'bm_george']
            desk = self.D.Desk(job)
            c = desk.choices_data()
            self.assertIsNone(c['thumbnail'])
            self.assertEqual([(x['who'], x['voice'], x['line']) for x in c['voices']['speakers']],
                             [('Narrator', 'am_michael', 'An old scholar told stories.'), ('Hare', 'af_heart', 'Down there, my king.'),
                              ('Lion', 'am_michael', 'I will fight!')])
            self.assertEqual(c['pacing'], {'hold_s': 1.0, 'own': ['s02'], 'scenes': 1})
            self.assertTrue(desk.voice_sample('Lion', 'bm_george')['sample'].endswith('voices/Lion__bm_george.wav'))
            with self.assertRaises(ValueError):
                desk.voice_sample('Lion', 'xx_nobody')
            desk.choice_save('voice', {'who': 'Lion', 'voice': 'bm_george'})
            desk.choice_save('voice', {'who': 'Narrator', 'voice': 'af_heart'})
            desk.choice_save('pacing', {'hold_s': 0.4})
            s2 = json.loads((Path(d) / 'script.json').read_text())
            self.assertEqual((s2['voices'], s2['voice'], s2['hold_s']),
                             ({'Hare': 'af_heart', 'Lion': 'bm_george', 'Narrator': 'af_heart'}, 'af_heart', 0.4))
            with self.assertRaises(ValueError):
                desk.choice_save('pacing', {'hold_s': 9})
            self.assertEqual(sorted(k.split('#')[1] for k in desk.load()['edits'] if '#' in k), ['pacing', 'voice'])

    def test_models_generators_and_uploads(self):
        sys.path.insert(0, str(HERE))
        from test_gen3d import glb
        with tempfile.TemporaryDirectory() as d:
            job, out = make_job(d)
            g = Path(d) / 'gen3d'
            for gid in ('fake', 'fixer'):
                (g / gid / 'weights').mkdir(parents=True)
                (g / gid / 'run.py').write_text('')
            reg = {'backends': {'fake': {'name': 'Fake', 'tasks': ['image_to_3d', 'text_to_3d'], 'licence': 'test', 'repo': '-',
                                         'devices': ['cpu'], 'needs': ['run.py'], 'cmd': ['{py}'], 'output': '{work}/x.glb'},
                                'fixer': {'name': 'Fixer', 'tasks': ['edit_3d'], 'licence': 'test', 'repo': '-',
                                          'devices': ['cpu'], 'needs': ['run.py'], 'cmd': ['{py}'], 'output': '{work}/x.glb'}}}
            (Path(d) / 'extra.json').write_text(json.dumps(reg))
            os.environ['GEN3D_DIR'], os.environ['GEN3D_EXTRA'] = str(g), str(Path(d) / 'extra.json')
            try:
                sc = {'id': 'x', 'characters': [{'id': 'hare', 'kind': 'biped', 'height_m': 0.6}],
                      'props': [{'id': 'pot', 'height_m': 0.3}], 'scenes': []}
                (Path(d) / 'script.json').write_text(json.dumps(sc, indent=1))
                desk = self.D.Desk(job)
                m = desk.models_data()
                st = {x['id']: x for x in m['generators']}
                self.assertTrue(st['fake']['ready'] and st['fixer']['ready'])
                self.assertEqual([(a['id'], a['model_from']) for a in m['assets']], [('hare', 'pictures'), ('pot', 'pictures')])
                desk.models_save('props', 'pot', {'model_from': 'fake', 'model_prompt': 'a clay pot',
                                                  'model_edit': {'with': 'fixer', 'prompt': 'smooth the rim'}})
                pot = json.loads((Path(d) / 'script.json').read_text())['props'][0]
                self.assertEqual((pot['model_from'], pot['model_prompt'], pot['model_edit']['with']), ('fake', 'a clay pot', 'fixer'))
                with self.assertRaises(ValueError):
                    desk.models_save('props', 'pot', {'model_from': 'nobody'})
                with self.assertRaises(ValueError):
                    desk.models_save('props', 'pot', {'model_edit': {'with': 'fake', 'prompt': 'x'}})
                desk.models_save('props', 'pot', {'model_from': 'pictures'})
                desk.models_save('props', 'pot', {'materials': {'model': {'from': 'maps', 'folder': 'materials/clay', 'tile': '0.5'}}})
                self.assertEqual(json.loads((Path(d) / 'script.json').read_text())['props'][0]['materials'],
                                 {'model': {'from': 'maps', 'folder': 'materials/clay', 'tile': 0.5}})
                with self.assertRaises(ValueError):
                    desk.models_save('props', 'pot', {'materials': {'model': {'from': 'comfyui'}}})
                desk.models_save('props', 'pot', {'materials': {}})
                self.assertNotIn('materials', json.loads((Path(d) / 'script.json').read_text())['props'][0])
                self.assertIn('comfyui', desk.models_data()['materials'])
                desk.models_save('characters', 'hare', {'head': 'gnm'})
                self.assertEqual(json.loads((Path(d) / 'script.json').read_text())['characters'][0]['head'], 'gnm')
                self.assertEqual(desk.models_data()['assets'][0]['head'], 'gnm')
                with self.assertRaises(ValueError):
                    desk.models_save('characters', 'hare', {'head': 'round'})
                desk.models_save('characters', 'hare', {'head': 'carved'})
                self.assertNotIn('head', json.loads((Path(d) / 'script.json').read_text())['characters'][0])
                desk.models_save('characters', 'hare', {'layers': 'base'})
                self.assertEqual(json.loads((Path(d) / 'script.json').read_text())['characters'][0]['layers'], 'base')
                with self.assertRaises(ValueError):          # no build yet, so no colour parts to pick from
                    desk.models_save('characters', 'hare', {'layers': {'clothes': ['top']}})
                info = desk.models_data()['assets'][0]
                self.assertEqual((info['layers'], info['base_views'], info['parts']), ('base', [], []))
                self.assertNotIn('model_from', json.loads((Path(d) / 'script.json').read_text())['props'][0])
                with self.assertRaises(ValueError):
                    desk.model_upload('pot', b'not a model')
                glb(Path(d) / 'a.glb')
                desk.model_upload('pot', (Path(d) / 'a.glb').read_bytes())
                desk.model_upload('pot', (Path(d) / 'a.glb').read_bytes())
                self.assertTrue((Path(d) / 'models_edit' / 'pot.glb').exists())
                self.assertEqual(len(list((Path(d) / 'models_edit' / '_old').glob('*/pot.glb'))), 1)
                self.assertTrue(desk.models_data()['assets'][1]['uploaded'])
                self.assertTrue(any(k.endswith('#upload') for k in desk.load()['edits']))
                desk.model_unupload('pot')
                self.assertFalse((Path(d) / 'models_edit' / 'pot.glb').exists())
                self.assertIsNone(desk.models_data()['assets'][1]['uploaded'])
            finally:
                os.environ.pop('GEN3D_DIR', None); os.environ.pop('GEN3D_EXTRA', None)

    def test_the_server_needs_its_key(self):
        import threading, urllib.request, urllib.error
        from http.server import ThreadingHTTPServer
        with tempfile.TemporaryDirectory() as d:
            job, out = make_job(d)
            pipe('run', job)
            desk = self.D.Desk(job)
            srv = ThreadingHTTPServer(('127.0.0.1', 0), self.D.make_handler(desk, 'k123'))
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            base = f'http://127.0.0.1:{srv.server_address[1]}'
            try:
                def code(url, data=None, headers=None):
                    try:
                        return urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers or {}), timeout=10).status
                    except urllib.error.HTTPError as e:
                        return e.code
                self.assertEqual(code(base + '/'), 403)
                self.assertEqual(code(base + '/?k=k123'), 200)
                self.assertEqual(code(base + '/api/state?k=k123'), 200)
                self.assertEqual(code(base + '/f?k=k123&p=' + str(out / 'clip.mp4')), 200)
                self.assertEqual(code(base + '/f?k=k123&p=/etc/passwd'), 404)
                self.assertEqual(code(base + '/api/decide', b'{}'), 403)
                self.assertEqual(code(base + '/api/decide?k=k123', b'{}', {'Origin': 'http://evil.example'}), 403)
                self.assertEqual(code(base + '/three/build/three.module.js'), 200)
            finally:
                srv.shutdown(); srv.server_close()


if __name__ == '__main__':
    unittest.main()
