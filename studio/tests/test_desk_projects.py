"""Spec desk-projects (spec/desk-projects/SPEC.md), batch 92: more than one film in one desk.

P1  the first page lists all projects: title, a picture, date, length, state. Every folder with a job file under
    studio/projects and in the user's project folder is listed, a broken one with its reason
P2  "Open" changes the project without starting the desk again: open A, then B: every page shows B, nothing of A is saved
    into B (a page still drawn for A, in a second window, saves nothing)
P3  a run that is going keeps going, or is stopped, as you choose, and is never lost from sight: start a run in A, open B:
    the list shows A as running, with "Stop"

Tested on Linux here; on Windows on SAI's computer. The page case runs in headless Chrome
(tests/desk_projects_page.mjs); skipped without Chrome, node and puppeteer-core.
Run: <venv python> -m unittest tests.test_desk_projects
"""
import json
import os
import subprocess as sp
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(STUDIO / 'tools'))
from test_desk_run import job_in, wait_for  # noqa: E402
from test_pages import have_browser  # noqa: E402
import new_project as NP  # noqa: E402
import pipeline as PL  # noqa: E402
import review_desk as D  # noqa: E402
import start_desk as SD  # noqa: E402

PY = sys.executable


def film(folder, title):
    """a project made as New video makes one, its out folder inside it"""
    here = Path(folder)
    assert NP.main([str(here), '--title', title]) == 0
    job = json.loads((here / 'job.json').read_text())
    job['out'] = (here / 'out').as_posix()
    NP.write_job(here / 'job.json', job)
    return here


def slow_film(folder, title):
    """a project whose run works slowly (tests/test_desk_run.py), with a script so that its pages open"""
    job_path, out = job_in(folder)
    job = json.loads(job_path.read_text()); job['title'] = title
    job_path.write_text(json.dumps(job, indent=1))
    return Path(folder)


class Folder:
    """a user's project folder with two good films, one that ran and left a thumbnail, and two broken ones"""
    def __init__(self):
        self.keep = tempfile.TemporaryDirectory()
        root = Path(self.keep.name)
        self.mine = root / 'my_projects'
        self.a = film(self.mine / 'alpha', 'Alpha film')
        self.b = film(self.mine / 'beta', 'Beta film')
        out = self.a / 'out'; out.mkdir(exist_ok=True)
        try:
            from PIL import Image
            Image.new('RGB', (320, 180), (40, 110, 160)).save(out / 'thumbnail.jpg')
        except ImportError:
            (out / 'thumbnail.jpg').write_bytes(b'\xff\xd8\xff\xe0 not really a picture')
        job, _, o, ctx = PL.load_job(self.a / 'job.json')
        PL.write_status(job, o, ctx, {})
        (self.mine / 'gamma').mkdir()
        (self.mine / 'gamma' / 'job.json').write_text('{"stages": [ this is not json')
        (self.mine / 'delta').mkdir()
        (self.mine / 'delta' / 'job.json').write_text('{"name": "delta", "out": "{here}/out", "stages": []}')
        (self.mine / 'no_job').mkdir()                      # a folder without a job file is no project
        (self.mine / 'no_job' / 'notes.txt').write_text('x')
        self.home = root / 'home'
        self.was = {k: os.environ.get(k) for k in ('VIDEO_LAB_PROJECTS', 'VIDEO_LAB_HOME')}
        os.environ['VIDEO_LAB_PROJECTS'] = str(self.mine); os.environ['VIDEO_LAB_HOME'] = str(self.home)

    def close(self):
        for k, v in self.was.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self.keep.cleanup()


class List(unittest.TestCase):
    def setUp(self):
        self.f = Folder()

    def tearDown(self):
        self.f.close()

    def test_p1_every_project_with_title_picture_date_length_state(self):
        cards = SD.list_projects()
        by = {Path(c['folder']).name: c for c in cards}
        examples = sorted(p.parent.name for p in (STUDIO / 'projects').glob('*/job.json'))
        self.assertTrue(examples, 'studio/projects has example projects')
        for name in examples + ['alpha', 'beta', 'gamma', 'delta']:
            self.assertIn(name, by, f'{name} is not listed')
        self.assertNotIn('no_job', by)
        self.assertEqual(len(cards), len({c['folder'] for c in cards}), 'a project is listed once')
        a, b = by['alpha'], by['beta']
        self.assertEqual(a['title'], 'Alpha film')
        self.assertEqual(Path(a['picture']).name, 'thumbnail.jpg')
        self.assertRegex(a['date'], r'^\d{4}-\d\d-\d\d \d\d:\d\d$')
        self.assertGreater(a['seconds'], 0); self.assertEqual(a['length_from'], 'words')
        self.assertTrue(a['state']) ; self.assertNotEqual(a['state'], 'not run yet')
        self.assertEqual(b['state'], 'not run yet')
        self.assertFalse(b['running']); self.assertEqual(b['broken'], '')
        self.assertFalse((self.f.b / 'out').exists(), 'listing makes no out folder')
        self.assertIn('cannot be read', by['gamma']['broken'])
        self.assertIn('no steps', by['delta']['broken'])
        last = by['last_ferry']
        self.assertEqual(last['title'], json.loads((STUDIO / 'projects' / 'last_ferry' / 'job.json').read_text()).get('title') or
                         json.loads((STUDIO / 'projects' / 'last_ferry' / 'script.json').read_text())['title'])
        self.assertGreater(last['seconds'], 0)

    def test_p1_a_finished_film_gives_its_own_length(self):
        out = self.f.b / 'out'; out.mkdir()
        name = json.loads((self.f.b / 'job.json').read_text())['name']
        (out / f'{name}.manifest.json').write_text(json.dumps({'outputs': [{'path': 'x.mp4', 'probe': {'duration_s': 83.4}}]}))
        c = SD.project_card(self.f.b)
        self.assertEqual((c['seconds'], c['length_from']), (83.4, 'film'))

    def test_p1_the_desk_serves_the_listed_pictures_only(self):
        desk = D.Desk(self.f.b / 'job.json')
        pic = self.f.a / 'out' / 'thumbnail.jpg'
        self.assertFalse(desk.allowed(pic))
        got = desk.projects_data()
        self.assertTrue(got['ok'])
        self.assertTrue(desk.allowed(pic), 'the Projects page shows the thumbnail of another project')
        self.assertFalse(desk.allowed(self.f.a / 'script.json'))
        self.assertEqual([c['open'] for c in got['projects'] if c['folder'] == self.f.b.as_posix()], [True])


class Open(unittest.TestCase):
    def setUp(self):
        self.f = Folder()

    def tearDown(self):
        self.f.close()

    def test_p2_open_a_then_b(self):
        desk = D.Desk(self.f.a / 'job.json')
        self.assertEqual(desk.snapshot()['title'], 'Alpha film')
        r = desk.open_project(self.f.b.as_posix())
        self.assertTrue(r['ok'], r)
        self.assertEqual(r['out'], 'Opened "Beta film".')
        snap = desk.snapshot()
        self.assertEqual((snap['title'], snap['project']), ('Beta film', self.f.b.as_posix()))
        self.assertEqual(desk.here, self.f.b)
        self.assertEqual(desk.script()['title'], json.loads((self.f.b / 'script.json').read_text())['title'])
        self.assertEqual((self.f.home / 'last_project').read_text().strip(), str(self.f.b), 'B opens next time')
        a_before = (self.f.a / 'script.json').read_text()
        s = desk.script(); s['title'] = 'Saved in B'
        self.assertTrue(desk.script_save(s)['ok'])
        self.assertEqual(json.loads((self.f.b / 'script.json').read_text())['title'], 'Saved in B')
        self.assertEqual((self.f.a / 'script.json').read_text(), a_before, 'nothing of A changed')

    def test_p2_broken_or_unlisted_projects_do_not_open(self):
        desk = D.Desk(self.f.a / 'job.json')
        r = desk.open_project((self.f.mine / 'gamma').as_posix())
        self.assertFalse(r['ok']); self.assertIn('cannot be opened', r['error'])
        with self.assertRaises(ValueError):
            desk.open_project((self.f.mine / 'no_job').as_posix())
        with self.assertRaises(ValueError):
            desk.open_project('/tmp')
        self.assertEqual(desk.here, self.f.a)

    def test_p2_a_page_drawn_for_a_saves_nothing_into_b(self):
        env = dict(os.environ, REVIEW_DESK_DRYRUN='1')
        srv = sp.Popen([PY, '-I', str(STUDIO / 'tools' / 'review_desk.py'), str(self.f.a / 'job.json'), '--port', '0', '--no-window'],
                       stdout=sp.PIPE, stderr=sp.STDOUT, text=True, env=env)
        try:
            url = srv.stdout.readline().split(': ', 1)[1].strip()
            base, key = url.split('/?k=')

            def post(path, body, drawn):
                rq = urllib.request.Request(base + path, data=json.dumps(body).encode(), method='POST', headers={
                    'Content-Type': 'application/json', 'X-Desk-Key': key, 'X-Desk-Project': urllib.request.quote(drawn)})
                try:
                    with urllib.request.urlopen(rq, timeout=120) as r:
                        return r.status, json.loads(r.read())
                except urllib.error.HTTPError as e:
                    return e.code, json.loads(e.read())
            a, b = self.f.a.as_posix(), self.f.b.as_posix()
            s_a = json.loads((self.f.a / 'script.json').read_text())
            code, r = post('/api/open_project', {'folder': b}, a)
            self.assertEqual(code, 200); self.assertTrue(r['ok'], r)
            b_before, a_before = (self.f.b / 'script.json').read_text(), (self.f.a / 'script.json').read_text()
            s_a['title'] = 'written on a page of A'
            code, r = post('/api/script_save', {'script': s_a}, a)          # the page still drawn for A
            self.assertEqual(code, 409); self.assertFalse(r['ok'])
            self.assertIn('Nothing was saved', r['error']); self.assertEqual(r['project'], b)
            self.assertEqual((self.f.b / 'script.json').read_text(), b_before)
            self.assertEqual((self.f.a / 'script.json').read_text(), a_before)
            s_b = json.loads(b_before); s_b['title'] = 'written on a page of B'
            code, r = post('/api/script_save', {'script': s_b}, b)
            self.assertEqual(code, 200, r); self.assertTrue(r['ok'], r)
            self.assertEqual(json.loads((self.f.b / 'script.json').read_text())['title'], 'written on a page of B')
        finally:
            srv.terminate(); srv.wait(20)


class Runs(unittest.TestCase):
    def setUp(self):
        self.f = Folder()
        self.slow = slow_film(self.f.mine / 'slow', 'Slow film')
        os.environ['SLOW_S'] = '300'

    def tearDown(self):
        os.environ.pop('SLOW_S', None)
        self.f.close()

    def start(self):
        desk = D.Desk(self.slow / 'job.json'); desk.dry = False
        self.assertTrue(desk.rerender()['ok'])
        pids = wait_for(self.slow / 'out' / 'pids.json')
        return desk, pids + [desk.proc.pid]

    def gone(self, pids):
        t = time.time() + 15
        while time.time() < t and any(PL.alive(p) for p in pids):
            time.sleep(0.1)
        self.assertEqual([p for p in pids if PL.alive(p)], [])

    def test_p3_keep_it_going_then_stop_from_the_list(self):
        desk, pids = self.start()
        r = desk.open_project(self.f.b.as_posix())
        self.assertFalse(r['ok']); self.assertEqual(r['ask'], 'run')
        self.assertEqual(r['error'], 'A run is going in "Slow film". Keep it going, or stop it, before "Beta film" opens.')
        self.assertEqual(desk.here, self.slow, 'without a choice nothing changes')
        r = desk.open_project(self.f.b.as_posix(), 'keep')
        self.assertTrue(r['ok'], r); self.assertIn('keeps going', r['out'])
        self.assertEqual(desk.here, self.f.b)
        self.assertTrue(all(PL.alive(p) for p in pids), 'the run of Slow film goes on')
        snap = desk.snapshot()
        self.assertFalse(snap['running'], 'nothing runs in Beta film')
        self.assertEqual(snap['others_running'], ['Slow film'])
        slow = next(c for c in desk.projects_data()['projects'] if c['folder'] == self.slow.as_posix())
        self.assertTrue(slow['running'])
        r = desk.stop_project(self.slow.as_posix())
        self.assertTrue(r['ok']); self.assertIn('Slow film', r['out'])
        self.gone(pids)
        self.assertEqual(desk.here, self.f.b, 'Stop in the list leaves Beta film open')
        slow = next(c for c in desk.projects_data()['projects'] if c['folder'] == self.slow.as_posix())
        self.assertFalse(slow['running'])
        self.assertIn("stopped at 'render'", slow['state'])
        self.assertEqual(desk.snapshot()['others_running'], [])

    def test_p3_stop_it_when_another_opens(self):
        desk, pids = self.start()
        r = desk.open_project(self.f.b.as_posix(), 'stop')
        self.assertTrue(r['ok'], r); self.assertIn('is stopped', r['out'])
        self.gone(pids)
        self.assertEqual(desk.here, self.f.b)
        slow = next(c for c in desk.projects_data()['projects'] if c['folder'] == self.slow.as_posix())
        self.assertFalse(slow['running']); self.assertIn("stopped at 'render'", slow['state'])

    def test_p3_a_run_started_by_command_is_seen_too(self):
        p = sp.Popen([PY, '-I', str(STUDIO / 'tools' / 'pipeline.py'), 'run', str(self.slow / 'job.json')], stdout=sp.DEVNULL, stderr=sp.DEVNULL, cwd=STUDIO)
        try:
            pids = wait_for(self.slow / 'out' / 'pids.json')
            desk = D.Desk(self.f.b / 'job.json')
            slow = next(c for c in desk.projects_data()['projects'] if c['folder'] == self.slow.as_posix())
            self.assertTrue(slow['running'])
            self.assertTrue(desk.stop_project(self.slow.as_posix())['ok'])
            p.wait(30)
            self.gone(pids)
        finally:
            if p.poll() is None:
                p.kill()


@unittest.skipUnless(have_browser(), 'needs Chrome, node and npm packages')
class Page(unittest.TestCase):
    """the real page in headless Chrome: the list, Open A then B with a run going in A, Stop from the list"""
    @classmethod
    def setUpClass(cls):
        cls.f = Folder()
        cls.slow = slow_film(cls.f.mine / 'slow', 'Slow film')
        # the slow project gets the pages of a film: a script made as New video makes one
        tmp = film(Path(cls.f.keep.name) / 'script_from', 'Slow film')
        for n in ('script.json', 'look.json'):
            (cls.slow / n).write_text((tmp / n).read_text())
        cls.b_before = (cls.f.b / 'script.json').read_text()
        cls.a_before = (cls.slow / 'script.json').read_text()
        env = dict(os.environ, SLOW_S='300')
        env.pop('REVIEW_DESK_DRYRUN', None)
        srv = sp.Popen([PY, '-I', str(STUDIO / 'tools' / 'review_desk.py'), str(cls.slow / 'job.json'), '--port', '0', '--no-window'],
                       stdout=sp.PIPE, stderr=sp.STDOUT, text=True, env=env)
        try:
            url = srv.stdout.readline().split(': ', 1)[1].strip()
            run = sp.Popen([PY, '-I', str(STUDIO / 'tools' / 'pipeline.py'), 'run', str(cls.slow / 'job.json')],
                           stdout=sp.DEVNULL, stderr=sp.DEVNULL, cwd=STUDIO, env=env)
            wait_for(cls.slow / 'out' / 'pids.json')
            cls.pics = Path(os.environ.get('DESK_PICTURES') or Path(cls.f.keep.name) / 'pics')     # DESK_PICTURES keeps them
            cls.pics.mkdir(parents=True, exist_ok=True)
            r = sp.run(['node', str(HERE / 'desk_projects_page.mjs'), url, str(cls.pics), 'Beta film', 'Slow film'],
                       capture_output=True, text=True, cwd=STUDIO, timeout=600)
            cls.alive = srv.poll() is None
            try:
                run.wait(30)
            except sp.TimeoutExpired:
                run.kill()
            cls.run_left = run.poll() is None
        finally:
            srv.terminate(); srv.wait(20)
        cls.got = next((json.loads(x[5:]) for x in r.stdout.splitlines() if x.startswith('DESK ')), None)
        assert cls.got is not None, r.stdout[-1500:] + r.stderr[-1500:]

    @classmethod
    def tearDownClass(cls):
        cls.f.close()

    def test_page(self):
        g = self.got
        self.assertEqual(g['errors'], [])
        self.assertTrue(self.alive, 'the desk still runs')
        self.assertIn('Projects', g['first_entry'])
        titles = g['list']['titles']
        for t in ('Alpha film', 'Beta film', 'Slow film'):
            self.assertIn(t, titles)
        self.assertGreaterEqual(g['list']['pictures'], 1)
        self.assertTrue(any('Cannot be opened' in x for x in g['list']['broken']))
        self.assertIn('Slow film', g['list']['running'])
        # P3: Open asks, Keep it going opens B, and the list shows the run of A with Stop
        self.assertIn('A run is going in "Slow film"', g['asked'])
        self.assertEqual(g['title_after'], 'Review: Beta film')
        self.assertIn('also running: Slow film', g['headline_after'])
        self.assertIn('Slow film', g['after_open']['running'])
        self.assertTrue(g['after_open']['stop_button'])
        self.assertIn('Beta film', g['after_open']['open'])
        # P2: every page shows B; the Script page's save goes into B only
        self.assertEqual(g['script_title_shown'], json.loads(self.b_before)['title'])
        self.assertEqual(json.loads((self.f.b / 'script.json').read_text())['title'], 'Saved on the page of B')
        self.assertEqual((self.slow / 'script.json').read_text(), self.a_before, 'nothing went into A')
        # P3: Stop from the list
        self.assertNotIn('Slow film', g['after_stop']['running'])
        self.assertFalse(self.run_left, 'the run of Slow film ended')


if __name__ == '__main__':
    unittest.main()
