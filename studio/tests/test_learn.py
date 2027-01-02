"""Spec learning (spec/learning/SPEC.md), batch 96: video-lab records good work, so that a small model can learn from it.

T1  one line per decision in decisions.jsonl: a new video from a story outline, then its first step: the template, every
    voice, model, clip source, landscape, camera, transition and program has its line, with time, request, choices, choice,
    who and version
T2  the outcome comes later: a camera changed in the desk (the real Save, with a reason) gives the old line the new choice;
    a change by hand outside the desk is found at the next step; a removed scene is thrown away; a delivered film keeps the rest
T5  off, nothing is written; a pretend key, a home path, a recording and a picture put in a line are not in the file; the
    Set up page switches it on in this computer's settings file, and the header then has the box for the reason
T6  each line names its source and licence; a change the driver's closed model made, and a script written by one, are
    marked and left out of the export unless asked
Batch 97:
T3  after a render that made the finished film the desk asks good, usable or bad: one click marks the film, with a reason;
    Not now hides it until the next render; learn.py mark does the same by command
T4  only lines with a person's mark, a person's change or a passed verify step are exported; failures (bad, changed, thrown
    away) are kept and marked; the export says how many of each and how many it left out
T7  one film in five is set aside by film: no film is on both sides, and a film always falls on the same side

The Set up and Choices pages are opened in headless Chrome (tests/desk_learn_page.mjs); skipped without Chrome.
Run: <venv python> -m unittest tests.test_learn
"""
import json
import os
import subprocess as sp
import sys
import tempfile
import unittest
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(STUDIO / 'tools'))
from test_pages import have_browser  # noqa: E402
import learn as LR  # noqa: E402
import new_project as NP  # noqa: E402
import paths  # noqa: E402

FAKE_KEY = 'sk-ant-api03-pretendPRETENDpretend1234567890abcdef'
# the home folders of other people, written in two parts so that the new-computer check does not take them for paths of this repo
OTHER_HOMES = '/' + 'home/alice/films, C:' + '\\Users\\Alice\\Videos\\x.json'


class Learn(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.d = Path(self.t.name)
        self.saved = {k: os.environ.get(k) for k in ('STUDIO_LEARN', 'STUDIO_LEARN_DIR', 'PRETEND_API_KEY')}
        os.environ.update(STUDIO_LEARN='on', STUDIO_LEARN_DIR=str(self.d / 'learning'))
        if hasattr(LR._secret_values, 'v'):
            del LR._secret_values.v

    def tearDown(self):
        for k, v in self.saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        if hasattr(LR._secret_values, 'v'):
            del LR._secret_values.v
        self.t.cleanup()

    def env(self):
        return dict(os.environ, STUDIO_LEARN='on', STUDIO_LEARN_DIR=str(self.d / 'learning'))

    def project(self, seed='chase'):
        here = self.d / 'chase_test'
        self.assertEqual(NP.main([str(here), '--seed', seed, '--title', 'Chase test']), 0)
        job = json.loads((here / 'job.json').read_text(encoding='utf-8'))
        job['out'] = (self.d / 'out').as_posix()
        NP.write_job(here / 'job.json', job)
        return here, job

    def lines(self):
        return LR.read()

    def open_line(self, key):
        return next(x for x in reversed(self.lines()) if x['key'] == key)

    # ---------------------------------------------------------------- T5
    def test_off_writes_nothing(self):
        os.environ['STUDIO_LEARN'] = 'off'
        self.assertIsNone(LR.record('f', 'voice', 'voice Narrator', 'a voice', ['a', 'b'], 'a', 'person'))
        self.project()
        self.assertFalse(LR.log_path().exists())

    def test_no_key_no_home_path_no_media(self):
        os.environ['PRETEND_API_KEY'] = 'pretend-value-that-is-a-key-42'
        home = str(Path.home())
        ask = (f'use {FAKE_KEY} and pretend-value-that-is-a-key-42 and api_key=abc123 from {home}/films/secret.json, '
               + OTHER_HOMES + ', speak line.wav over face_front.png, data:image/png;base64,iVBORw0KGgo')
        LR.record('film1', 'voice', 'voice Narrator', ask, ['am_michael', 'bm_george'], 'am_michael', 'person',
                  source=f'{home}/notes.txt')
        text = LR.log_path().read_text(encoding='utf-8')
        for bad in (FAKE_KEY, 'pretend-value-that-is-a-key-42', 'abc123', home, 'alice', 'Alice', 'line.wav', 'face_front.png', 'iVBORw0KGgo'):
            self.assertNotIn(bad, text, bad)
        self.assertIn('~/films/secret.json', text)
        self.assertIn('[key]', text)
        self.assertIn('[media]', text)
        self.assertNotIn(str(self.d), json.dumps(LR.status()) if str(self.d).startswith(home) else '')

    def test_switch_writes_this_computers_settings(self):
        settings = self.d / 'computer.env'
        settings.write_text('STUDIO_OUT=/somewhere\n', encoding='utf-8')
        os.environ.pop('STUDIO_LEARN')
        r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'learn.py'), 'on'], capture_output=True, text=True,
                   env={k: v for k, v in dict(os.environ, STUDIO_ENV=str(settings)).items() if k != 'STUDIO_LEARN'})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('STUDIO_LEARN=on', settings.read_text(encoding='utf-8'))
        self.assertIn('STUDIO_OUT=/somewhere', settings.read_text(encoding='utf-8'))
        r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'learn.py'), 'off'], capture_output=True, text=True,
                   env={k: v for k, v in dict(os.environ, STUDIO_ENV=str(settings)).items() if k != 'STUDIO_LEARN'})
        self.assertEqual(settings.read_text(encoding='utf-8').count('STUDIO_LEARN='), 1)
        self.assertIn('STUDIO_LEARN=off', settings.read_text(encoding='utf-8'))
        self.assertFalse((STUDIO / 'studio.env').read_text(encoding='utf-8').count('STUDIO_LEARN'), 'never in the committed settings')

    # ---------------------------------------------------------------- T1
    def test_one_film_has_a_line_for_every_choice(self):
        here, job = self.project()
        r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'pipeline.py'), 'run', str(here / 'job.json'), '--only', 'check'],
                   capture_output=True, text=True, env=self.env(), cwd=STUDIO, timeout=600)
        self.assertEqual(r.returncode, 0, r.stdout[-1500:] + r.stderr[-1500:])
        d = json.loads((here / 'script.json').read_text(encoding='utf-8'))
        lines = self.lines()
        keys = {x['key'] for x in lines}
        wanted = {k for _, k, *_ in LR.film_choices(here, self.d / 'out', d, job)}
        self.assertEqual(wanted - keys, set(), 'every choice of the film has its line')
        kinds = {x['kind'] for x in lines}
        self.assertEqual(kinds, {'template', 'voice', 'asset', 'camera', 'transition', 'tool'})
        self.assertTrue(any(k.startswith('landscape ') for k in keys) and any(k.startswith('model ') for k in keys)
                        and any(k.startswith('clips ') for k in keys) and 'tool vo' in keys)
        t = next(x for x in lines if x['kind'] == 'template')
        self.assertEqual((t['choice'], t['who']), ('chase', 'person'))
        self.assertIn('starter', t['choices'])
        for x in lines:
            for k in ('id', 'time', 'film', 'request', 'choices', 'choice', 'who', 'video_lab', 'source', 'licence'):
                self.assertTrue(x.get(k), f'{x["key"]} has no {k}')
            self.assertIn(x['choice'], x['choices'], x['key'])
            self.assertIsNone(x['outcome'])
        cam = self.open_line('camera s01')
        self.assertEqual(cam['choices'][:3], ['establishing', 'wide', 'two_shot'])
        n = len(lines)
        sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'pipeline.py'), 'run', str(here / 'job.json'), '--only', 'check', '--force'],
               capture_output=True, text=True, env=self.env(), cwd=STUDIO, timeout=600)
        self.assertEqual(len(self.lines()), n, 'a step run again adds no line for the same choices')

    # ---------------------------------------------------------------- T2
    def test_camera_changed_in_the_desk(self):
        here, job = self.project()
        LR.note_film(here, self.d / 'out', job)
        first = self.open_line('camera s01')
        d = json.loads((here / 'script.json').read_text(encoding='utf-8'))
        new = 'close' if d['scenes'][0]['camera']['shot'] != 'close' else 'wide'
        d['scenes'][0]['camera']['shot'] = new
        gone_id = d['scenes'][-1]['id']
        d['scenes'] = d['scenes'][:-1]                                     # and one scene removed
        env = dict(self.env(), REVIEW_DESK_DRYRUN='1')
        srv = sp.Popen([sys.executable, '-I', str(STUDIO / 'tools' / 'review_desk.py'), str(here / 'job.json'), '--port', '0', '--no-window'],
                       stdout=sp.PIPE, stderr=sp.STDOUT, text=True, env=env)
        try:
            line = srv.stdout.readline()
            self.assertIn('http://127.0.0.1:', line, line)
            url = line.split(': ', 1)[1].strip()
            base, key = url.split('/?')[0], url.split('k=')[1].split('&')[0]
            req = urllib.request.Request(base + '/api/script_save', data=json.dumps({'script': d, 'why': 'too far away to see her face'}).encode(),
                                         headers={'Content-Type': 'application/json', 'X-Desk-Key': key}, method='POST')
            res = json.loads(urllib.request.urlopen(req, timeout=60).read())
            self.assertTrue(res['ok'], res)
        finally:
            srv.terminate(); srv.wait(20)
        old = next(x for x in self.lines() if x['id'] == first['id'])
        self.assertEqual(old['outcome']['state'], 'changed')
        self.assertEqual(old['outcome']['to'], new)
        self.assertEqual(old['outcome']['why'], 'too far away to see her face')
        self.assertEqual(old['outcome']['who'], 'person (desk)')
        now = self.open_line('camera s01')
        self.assertEqual((now['choice'], now['who'], now['outcome']), (new, 'person (desk)', None))
        thrown = [x for x in self.lines() if x['key'].endswith(' ' + gone_id)]
        self.assertTrue(thrown and all(x['outcome']['state'] == 'thrown_away' for x in thrown))
        # a change by hand, outside the desk, is found at the next step
        d['scenes'][0]['camera']['shot'] = 'medium' if new != 'medium' else 'wide'
        (here / 'script.json').write_text(json.dumps(d, indent=1), encoding='utf-8')
        LR.note_film(here, self.d / 'out', job)
        self.assertEqual(next(x for x in self.lines() if x['id'] == now['id'])['outcome']['who'], 'person, by hand outside the desk')
        # what the models step made of a wish is the program's choice, not a change by the person
        cid = d['characters'][0]['id']
        (self.d / 'out').mkdir(exist_ok=True)
        (self.d / 'out' / 'models.json').write_text(json.dumps({cid: {'source': 'stand-in'}}), encoding='utf-8')
        LR.note_film(here, self.d / 'out', job)
        made = self.open_line(f'made {cid}')
        self.assertEqual((made['choice'], made['who'], made['kind']), ('stand-in', 'program', 'tool'))
        self.assertIsNone(self.open_line(f'model {cid}')['outcome'])
        # a delivered film keeps its open lines; the template stays as it was chosen
        self.assertGreater(LR.keep_all(LR.film_id(d, job)), 3)
        self.assertFalse([x for x in self.lines() if x['kind'] != 'template' and not x['outcome']])

    # ---------------------------------------------------------------- T6
    def test_closed_ai_is_marked_and_left_out(self):
        here, job = self.project()
        LR.note_film(here, self.d / 'out', job)
        self.assertTrue(all(x['source'] and x['licence'] and not x['closed_ai'] for x in self.lines()))
        import driver as DR
        raw = (here / 'script.json').read_text(encoding='utf-8')
        d = json.loads(raw)
        d['scenes'][0]['transition'] = {'type': 'dissolve', 'length_s': 0.5}
        DR.learned(here / 'job.json', self.d / 'out', job, raw, json.dumps(d), 'app:anthropic:claude-opus-5-6')
        by_model = self.open_line('transition s01')
        self.assertEqual(by_model['choice'], 'dissolve')
        self.assertTrue(by_model['closed_ai'] and not by_model['train'])
        self.assertEqual(by_model['who'], 'model: app:anthropic:claude-opus-5-6')
        # a script that a closed model wrote: its lines are marked too
        d['written_by'] = 'Claude (a chat)'
        d['scenes'][1]['camera']['shot'] = 'orbit'
        (here / 'script.json').write_text(json.dumps(d, indent=1), encoding='utf-8')
        LR.note_film(here, self.d / 'out', job)
        self.assertTrue(self.open_line('camera s02')['closed_ai'])
        LR.mark(LR.film_id(d, job), 'usable')
        out = self.d / 'export'
        r = LR.export(out)
        got = [json.loads(x) for f in ('train', 'test') for x in (out / f'{f}.jsonl').read_text(encoding='utf-8').splitlines()]
        self.assertEqual(r['left_out_closed_ai'], 2)
        self.assertFalse([x for x in got if x['closed_ai']])
        decisions = [x for x in self.lines() if x['kind'] != 'mark']
        self.assertEqual(len(got) + 2, len(decisions))
        r = LR.export(out, with_closed=True)
        self.assertEqual(r['train'] + r['test'], len(decisions))

    # ---------------------------------------------------------------- T3, T4, T7
    def test_mark_by_command(self):
        here, job = self.project()
        r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'learn.py'), 'mark', str(here / 'job.json'), 'bad', '--why', 'the fox floats'],
                   capture_output=True, text=True, env=self.env(), cwd=STUDIO)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        m = LR.last_mark('chase_test')
        self.assertEqual((m['choice'], m['why'], m['who'], m['choices']), ('bad', 'the fox floats', 'person', ['good', 'usable', 'bad']))
        LR.mark('chase_test', 'usable')
        self.assertEqual(LR.last_mark('chase_test')['choice'], 'usable')
        self.assertEqual(next(x for x in self.lines() if x['id'] == m['id'])['outcome']['state'], 'changed')

    def test_export_counts_and_split_by_film(self):
        films = [f'film{i:02d}' for i in range(30)]
        for f in films:
            for k in ('camera s01', 'camera s02', 'voice Narrator'):
                LR.record(f, 'camera', k, 'a shot', ['wide', 'close'], 'wide', 'person', 'script.json', 'own work')
        marks = {'film00': 'good', 'film01': 'usable', 'film02': 'bad', 'film03': 'good'}
        for f, m in marks.items():
            LR.mark(f, m)
        LR.checked('film04', 'verify')
        LR.record('film05', 'camera', 'camera s01', 'a shot', ['wide', 'close'], 'close', 'person (desk)', 'script.json', 'own work')
        LR.record('film06', 'camera', 'camera s01', 'a shot', ['wide', 'close'], 'close', 'model: app:anthropic:claude', 'script.json', 'x')
        for f in films[7:]:
            LR.mark(f, 'good')
        out = self.d / 'export'
        c = LR.export(out)
        self.assertEqual((c['good'], c['usable'], c['bad'], c['passed check']), (3 * (2 + 23), 3, 3, 3))
        self.assertEqual(c['changed by a person'], 1)              # film05's first camera; film06's was changed by a model
        self.assertEqual(c['failures'], 3 + 1)
        self.assertEqual(c['left_out_closed_ai'], 1)
        self.assertEqual(c['left_out_unmarked'], 3 + 3)             # film05 and film06: the lines of films nobody marked
        train = [json.loads(x) for x in (out / 'train.jsonl').read_text(encoding='utf-8').splitlines()]
        test = [json.loads(x) for x in (out / 'test.jsonl').read_text(encoding='utf-8').splitlines()]
        self.assertFalse({x['film'] for x in train} & {x['film'] for x in test}, 'no film is on both sides')
        self.assertTrue(test, 'some films are set aside')
        self.assertTrue(all(LR.side(x['film']) == 'test' for x in test) and all(LR.side(x['film']) == 'train' for x in train))
        n = len({x['film'] for x in test}) / len({x['film'] for x in train + test})
        self.assertTrue(0.05 < n < 0.4, n)
        self.assertTrue(all(x['failure'] for x in train + test if x['quality'] in ('bad', 'changed by a person')))
        self.assertEqual(json.loads((out / 'counts.json').read_text(encoding='utf-8'))['train'], len(train))
        self.assertIn('1 changed', LR.said(c))

    # ---------------------------------------------------------------- the desk's pages (T5 switch, T2 reason box)
    @unittest.skipUnless(have_browser(), 'needs Chrome, node and npm packages')
    def test_setup_page_switch_and_reason(self):
        here, job = self.project()
        settings = self.d / 'computer.env'
        src = Path(os.environ.get('STUDIO_ENV') or STUDIO / 'studio.env')
        settings.write_text(''.join(ln + '\n' for ln in src.read_text(encoding='utf-8').splitlines() if not ln.startswith('STUDIO_LEARN=')),
                            encoding='utf-8')
        env = {k: v for k, v in dict(self.env(), REVIEW_DESK_DRYRUN='1', STUDIO_ENV=str(settings)).items() if k != 'STUDIO_LEARN'}
        (self.d / 'out').mkdir(exist_ok=True)              # a render that made the finished film (T3)
        (self.d / 'out' / 'pipeline_status.json').write_text(json.dumps({'stages': {'deliver': {
            'state': 'done', 'exit': 0, 'started': '2027-01-02 01:00:00', 'ended': '2027-01-02 01:01:00'}}}), encoding='utf-8')
        srv = sp.Popen([sys.executable, '-I', str(STUDIO / 'tools' / 'review_desk.py'), str(here / 'job.json'), '--port', '0', '--no-window'],
                       stdout=sp.PIPE, stderr=sp.STDOUT, text=True, env=env)
        try:
            line = srv.stdout.readline()
            self.assertIn('http://127.0.0.1:', line, line)
            url = line.split(': ', 1)[1].strip()
            shots = os.environ.get('LEARN_PICTURES') or str(self.d)
            r = sp.run(['node', str(HERE / 'desk_learn_page.mjs'), url, shots], capture_output=True, text=True, cwd=STUDIO, timeout=600, env=env)
        finally:
            srv.terminate(); srv.wait(20)
        got = next((json.loads(x[5:]) for x in r.stdout.splitlines() if x.startswith('DESK ')), None)
        self.assertIsNotNone(got, r.stdout[-800:] + r.stderr[-800:])
        self.assertEqual(got['errors'], [])
        self.assertIn('not recorded', got['before'])
        self.assertFalse(got['why_before'], 'no reason box while nothing is recorded')
        self.assertIn('are recorded', got['after'])
        self.assertTrue(got['why_after'])
        self.assertIn('STUDIO_LEARN=on', settings.read_text(encoding='utf-8'))
        self.assertEqual(got['why_left'], '', 'the reason box is emptied once the save kept it')
        os.environ['STUDIO_LEARN'] = 'on'
        v = self.open_line('voice Narrator')
        old = next(x for x in self.lines() if x['key'] == 'voice Narrator' and x['outcome'])
        self.assertEqual((old['outcome']['state'], old['outcome']['why']), ('changed', 'warmer for a children\'s story'))
        self.assertEqual((v['choice'], v['who']), (got['voice'], 'person (desk)'))
        self.assertIn('How is "Chase test"?', got['bar'])
        self.assertFalse(got['bar_after'], 'the question goes once answered')
        m = LR.last_mark('chase_test')
        self.assertEqual((m['choice'], m['why'], m['who']), ('good', 'the chase reads well', 'person (desk)'))
        self.assertIn('lines to train on', got['counts'])
        self.assertTrue((self.d / 'learning' / 'export' / 'train.jsonl').exists())


if __name__ == '__main__':
    unittest.main()
