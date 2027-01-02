"""Spec desk-projects (spec/desk-projects/SPEC.md), batch 92: more than one film in one desk.

P1  the first page lists all projects: title, a picture, date, length, state. Every folder with a job file under
    studio/projects and in the user's project folder is listed, a broken one with its reason
P2  "Open" changes the project without starting the desk again: open A, then B: every page shows B, nothing of A is saved
    into B (a page still drawn for A, in a second window, saves nothing)
P3  a run that is going keeps going, or is stopped, as you choose, and is never lost from sight: start a run in A, open B:
    the list shows A as running, with "Stop"
Batch 93:
P4  "Copy" makes a new project with its own name and its own out folder: the copy runs to the end, step "deliver" too
    (the audit's copy failed there, its script kept the old id)
P5  "Rename" changes the title and the folder, and the film still runs without new renders: every step is skipped
P6  "Put away" moves a project to an archive folder that the page can bring back, with the same files; the desk has no
    button that deletes for good
P7  the list shows each project's disk space, and "Free space" removes only files that a run can make again: the script,
    pictures, own sounds and edits are untouched, and a run brings the film back
P8  the examples that came with video-lab open as a copy with every picture, model and sound: opening last_ferry and
    saving leaves git status clean, and the copy passes its check (the full render is looked at by hand)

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
        self.was = {k: os.environ.get(k) for k in ('VIDEO_LAB_PROJECTS', 'VIDEO_LAB_HOME', 'STUDIO_OUT')}
        os.environ['VIDEO_LAB_PROJECTS'] = str(self.mine); os.environ['VIDEO_LAB_HOME'] = str(self.home)
        os.environ['STUDIO_OUT'] = str(root / 'studio_out')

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
        cls.fox = small_film(cls.f.mine / 'fox_film', 'fox_film', 'Fox film')
        assert run_job(cls.fox).returncode == 0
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
        # batch 93
        self.assertIn('Fox film (copy)', g['copied'])
        self.assertIn('Fox again', g['renamed']); self.assertNotIn('Fox film (copy)', g['renamed'])
        self.assertTrue((self.f.mine / 'fox_again' / 'job.json').exists())
        self.assertIn('can be made again', g['size_before'])
        self.assertIn('Free', g['free_asks']); self.assertIn('script, pictures', g['free_asks'])
        self.assertNotIn('can be made again', g['size_after'])
        self.assertIn('Fox again', g['put_away']); self.assertIn('Bring back', g['put_away'])
        self.assertIn('Fox again', g['back']); self.assertEqual(g['put_away_after'], '')
        self.assertEqual(g['example_title'], 'Review: The Last Ferry')
        ferry = [r for r in g['example_rows'] if r[0] == 'The Last Ferry']
        self.assertEqual(sorted((r[1], r[2]) for r in ferry), [(False, True), (True, False)], 'the example, and the open copy')
        self.assertIn('Open a copy', [r[3] for r in ferry if r[1]])
        self.assertTrue((self.f.mine / 'my_last_ferry' / 'job.json').exists())


# a small film whose file names come from its id, as a real job's do: "check" writes {out}/<script id>.scenes.v1.json, and
# "deliver" (with --name <id>) refuses a script whose id is not its name, as the audit's copy failed
STEPS = r"""
import json, pathlib, sys, time
what, args = sys.argv[1], sys.argv[2:]
if what == 'check':
    script, out = pathlib.Path(args[0]), pathlib.Path(args[1]); d = json.loads(script.read_text())
    out.mkdir(parents=True, exist_ok=True); (out / f"{d['id']}.scenes.v1.json").write_text(json.dumps(d['scenes']))
elif what == 'render':
    out = pathlib.Path(args[0]); (out / 'clips').mkdir(parents=True, exist_ok=True); (out / 'work').mkdir(exist_ok=True)
    (out / 'work' / 'frames.bin').write_bytes(b'f' * 300000); (out / 'clips' / 's01.mp4').write_bytes(b'c' * 200000)
    (out / 'godot').mkdir(exist_ok=True); (out / 'godot' / 's01.tscn').write_text('scene as the step made it')
elif what == 'deliver':
    name, script, out = args[1], json.loads(pathlib.Path(args[2]).read_text()), pathlib.Path(args[3])
    if script['id'] != name or not (out / f'{name}.scenes.v1.json').exists():
        sys.exit(f"deliver: the script is {script['id']}, the job says {name}")
    (out / f'{name}_1080p.mp4').write_bytes((out / 'clips' / 's01.mp4').read_bytes() + b'!')
    (out / f'{name}.manifest.json').write_text(json.dumps({'outputs': []}))
"""


def small_film(folder, pid, title, out=None):
    here = Path(folder); here.mkdir(parents=True)
    (here / 'steps.py').write_text(STEPS)
    (here / 'script.json').write_text(json.dumps({'format': 'video_script.v1', 'id': pid, 'title': title, 'scenes': [{'id': 's01', 'vo': 'One two three.'}]}))
    for f, b in (('pictures/hero/front.png', b'png'), ('sound_edits/voice_s01.wav', b'wav'), ('vfx/s01.ecproj', b'ec'),
                 ('models_edit/hero.glb', b'glTF'), ('bones/hero.json', b'{}')):
        (here / f).parent.mkdir(parents=True, exist_ok=True); (here / f).write_bytes(b)
    try:                                           # a real picture, so that the Projects page shows one
        from PIL import Image
        Image.new('RGB', (160, 90), (200, 120, 40)).save(here / 'pictures' / 'hero' / 'front.png')
    except ImportError:
        pass
    st = lambda i, cmd, outs, ins=(): {'id': i, 'tool': 'python', 'cmd': ['{py}', '{here}/steps.py', *cmd], 'inputs': list(ins), 'outputs': outs, 'review': False}
    job = {'format': 'pipeline_job.v1', 'name': pid, 'title': title, 'out': out or '{env:STUDIO_OUT}/projects/' + pid, 'stages': [
        st('check', ['check', '{here}/script.json', '{out}'], [f'{{out}}/{pid}.scenes.v1.json'], ['{here}/script.json']),
        st('render', ['render', '{out}'], ['{out}/clips/*.mp4', '{out}/godot/*.tscn'], [f'{{out}}/{pid}.scenes.v1.json']),
        st('deliver', ['deliver', '--name', pid, '{here}/script.json', '{out}'], [f'{{out}}/{pid}_1080p.mp4', f'{{out}}/{pid}.manifest.json'],
           ['{out}/clips/s01.mp4'])]}
    (here / 'job.json').write_text(json.dumps(job, indent=1))
    return here


def run_job(folder):
    return sp.run([PY, '-I', str(STUDIO / 'tools' / 'pipeline.py'), 'run', str(Path(folder) / 'job.json')], capture_output=True, text=True, cwd=STUDIO)


def tree(folder, but=()):
    """every file under a folder with its sha-like content, links followed"""
    import hashlib
    root = Path(folder)
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob('*')) if p.is_file() and not any(p.relative_to(root).as_posix().startswith(b) for b in but)}


def out_of(folder):
    job, _, out, _ = PL.load_job(Path(folder) / 'job.json')
    return out


class Manage(unittest.TestCase):
    def setUp(self):
        self.f = Folder()
        self.film = small_film(self.f.mine / 'fox_film', 'fox_film', 'Fox film')

    def tearDown(self):
        self.f.close()

    def test_p4_copy_has_its_own_id_and_out_and_runs_to_deliver(self):
        r = run_job(self.film); self.assertEqual(r.returncode, 0, r.stdout[-800:])
        before = tree(self.film)
        desk = D.Desk(self.f.b / 'job.json')
        got = desk.copy_project(self.film.as_posix())
        self.assertTrue(got['ok'], got)
        cp = Path(got['folder'])
        self.assertEqual(cp, self.f.mine / 'fox_film_copy')
        self.assertEqual(got['out'], f'Copied "Fox film" as "Fox film (copy)" in {cp.as_posix()}. Open runs it.')
        job = json.loads((cp / 'job.json').read_text()); script = json.loads((cp / 'script.json').read_text())
        self.assertEqual((job['name'], script['id'], job['title'], script['title']), ('fox_film_copy',) * 2 + ('Fox film (copy)',) * 2)
        self.assertEqual(job['out'], '{env:STUDIO_OUT}/projects/fox_film_copy')
        self.assertIn('{out}/fox_film_copy_1080p.mp4', job['stages'][2]['outputs'])
        self.assertEqual(job['stages'][2]['cmd'][3:5], ['--name', 'fox_film_copy'])
        for f in ('pictures/hero/front.png', 'sound_edits/voice_s01.wav', 'vfx/s01.ecproj', 'models_edit/hero.glb', 'bones/hero.json', 'steps.py'):
            self.assertTrue((cp / f).is_file(), f)
        self.assertNotEqual(out_of(cp), out_of(self.film))
        self.assertFalse((out_of(cp) / PL.STATUS_JSON).exists(), 'no run records come along')
        r = run_job(cp); self.assertEqual(r.returncode, 0, r.stdout[-800:])
        self.assertTrue((out_of(cp) / 'fox_film_copy_1080p.mp4').exists(), 'the copy delivers')
        self.assertEqual(tree(self.film), before, 'the project copied is as it was')
        self.assertTrue(desk.copy_project(self.film.as_posix())['folder'].endswith('fox_film_copy_2'))
        self.assertEqual(desk.here, self.f.b, 'the desk stays where it is')

    def test_p4_a_copy_of_a_project_with_its_out_folder_inside(self):
        film = small_film(self.f.mine / 'inside', 'inside', 'Inside', out='{here}/out')
        self.assertEqual(run_job(film).returncode, 0)
        cp = SD.copy_project(film)
        self.assertEqual(json.loads((cp / 'job.json').read_text())['out'], '{here}/out')
        self.assertFalse((cp / 'out').exists(), 'the out folder of the old one is not copied')
        r = run_job(cp); self.assertEqual(r.returncode, 0, r.stdout[-800:])
        self.assertTrue((cp / 'out' / 'inside_copy_1080p.mp4').exists())

    def test_p5_rename_keeps_every_step_done(self):
        for out in (None, '{here}/out'):
            film = small_film(self.f.mine / 'plain', 'plain', 'Plain', out=out) if out else self.film
            r = run_job(film); self.assertEqual(r.returncode, 0, r.stdout[-800:])
            desk = D.Desk(film / 'job.json')
            s = desk.load(); s['edits'][(out_of(film) / 'godot' / 's01.tscn').as_posix()] = {'status': 'saved', 'rerun': 'render'}; desk.save(s)
            times = {k: v['started_ts'] for k, v in PL.load_recs(out_of(film)).items()}
            got = desk.rename_project(film.as_posix(), 'The sly fox')
            self.assertTrue(got['ok'], got); self.assertTrue(got['reload'])
            new = Path(got['folder'])
            self.assertEqual(new.name, 'the_sly_fox')
            self.assertFalse(film.exists()); self.assertEqual(desk.here, new, 'the open project is followed')
            self.assertEqual(json.loads((new / 'job.json').read_text())['title'], 'The sly fox')
            self.assertEqual(SD.project_card(new)['title'], 'The sly fox')
            r = run_job(new); self.assertEqual(r.returncode, 0, r.stdout[-800:])
            self.assertEqual(r.stdout.count('skipped (outputs up to date)'), 3, r.stdout[-1500:])
            self.assertEqual({k: v['started_ts'] for k, v in PL.load_recs(out_of(new)).items()}, times, 'no step ran again')
            self.assertIn((out_of(new) / 'godot' / 's01.tscn').as_posix(), desk.load()['edits'], 'the record of edits follows')
            self.assertEqual((self.f.home / 'last_project').read_text().strip(), str(new))
            SD.rename_project(new, 'Done ' + new.name)          # out of the way for the second round

    def test_p6_put_away_and_bring_back_the_same_files(self):
        run_job(self.film)
        before = tree(self.film)
        desk = D.Desk(self.f.b / 'job.json')
        self.assertFalse(desk.put_away(self.f.b.as_posix())['ok'], 'not the open project')
        got = desk.put_away(self.film.as_posix())
        self.assertTrue(got['ok'], got)
        self.assertFalse(self.film.exists())
        data = desk.projects_data()
        self.assertNotIn(self.film.as_posix(), [c['folder'] for c in data['projects']])
        self.assertEqual([x['name'] for x in data['put_away']], ['fox_film'])
        self.assertEqual(data['put_away'][0]['title'], 'Fox film')
        self.assertEqual(tree(self.f.mine / 'put_away' / 'fox_film'), before)
        got = desk.bring_back('fox_film')
        self.assertTrue(got['ok']); self.assertEqual(Path(got['folder']), self.film)
        self.assertEqual(tree(self.film), before)
        self.assertEqual(desk.projects_data()['put_away'], [])
        self.assertIn(self.film.as_posix(), [c['folder'] for c in desk.projects_data()['projects']])
        self.assertEqual(run_job(self.film).stdout.count('skipped'), 3, 'its run records are still right')

    def test_p6_nothing_deletes_a_project(self):
        page = (STUDIO / 'tools' / 'review_desk' / 'desk.html').read_text(encoding='utf-8')
        code = (STUDIO / 'tools' / 'review_desk.py').read_text(encoding='utf-8')
        import re
        paths = set(re.findall(r"'/api/[a-z_]+'", code)) | set(re.findall(r"'/api/[a-z_]+'", page))
        self.assertTrue(paths)
        self.assertEqual([p for p in paths if re.search(r'delet|remove_project|trash|erase', p)], [])
        self.assertNotRegex(page, r'>\s*Delete')

    def test_p7_disk_space_and_free_space(self):
        self.assertEqual(run_job(self.film).returncode, 0)
        out = out_of(self.film)
        (out / 'review').mkdir(exist_ok=True); (out / 'review' / 'notes.md').write_text('## render\n- [ ] warmer light\n')
        (out / 'shotcut').mkdir(exist_ok=True); (out / 'shotcut' / 'fox_film.mlt').write_text('<mlt/>')
        desk = D.Desk(self.film / 'job.json')
        tscn = (out / 'godot' / 's01.tscn').as_posix()
        s = desk.load(); s['edits'][tscn] = {'status': 'saved', 'rerun': 'render'}; desk.save(s)
        (out / 'godot' / 's01.tscn').write_text('my own edit in Godot')
        card = next(c for c in desk.projects_data()['projects'] if c['folder'] == self.film.as_posix())
        self.assertGreater(card['bytes'], 500000); self.assertGreater(card['free_bytes'], 500000)
        self.assertLess(card['free_bytes'], card['bytes'])
        mine = tree(self.film) | {f'out/{k}': v for k, v in tree(out).items() if k.startswith(('review/notes', 'shotcut/', 'godot/'))}
        got = desk.free_space(self.film.as_posix())
        self.assertTrue(got['ok'], got); self.assertIn('Freed 700 KB in 8 files', got['out'])
        self.assertEqual(tree(self.film) | {f'out/{k}': v for k, v in tree(out).items() if k.startswith(('review/notes', 'shotcut/', 'godot/'))}, mine,
                         'script, pictures, own sounds, edits and notes are untouched')
        for f in ('clips/s01.mp4', 'work/frames.bin', 'fox_film_1080p.mp4', 'fox_film.scenes.v1.json'):
            self.assertFalse((out / f).exists(), f)
        card = next(c for c in desk.projects_data()['projects'] if c['folder'] == self.film.as_posix())
        self.assertEqual(card['free_bytes'], 0)
        self.assertNotIn('failed', card['state'])
        r = run_job(self.film); self.assertEqual(r.returncode, 0, r.stdout[-800:])
        self.assertTrue((out / 'fox_film_1080p.mp4').exists(), 'a run brings the film back')

    def test_p4_to_p7_by_command(self):
        sd = lambda *a: sp.run([PY, '-I', str(STUDIO / 'tools' / 'start_desk.py'), *a], capture_output=True, text=True, cwd=STUDIO)
        r = sd('--copy', str(self.film), '--title', 'By command'); self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        cp = Path(r.stdout.split('COPY ', 1)[1].strip()); self.assertEqual(SD.project_card(cp)['title'], 'By command')
        r = sd('--rename', str(cp), 'Named again'); self.assertIn('RENAMED', r.stdout)
        r = sd('--put-away', str(self.f.mine / 'named_again')); self.assertIn('PUT AWAY', r.stdout)
        r = sd('--list'); self.assertIn('put away: named_again', r.stdout)
        r = sd('--bring-back', 'named_again'); self.assertIn('BROUGHT BACK', r.stdout)
        run_job(self.film)
        r = sd('--free', str(self.film)); self.assertIn('FREED', r.stdout)
        r = sd('--rename', str(STUDIO / 'projects' / 'last_ferry'), 'Mine now'); self.assertEqual(r.returncode, 2)
        self.assertIn('is an example', r.stdout)


class Examples(unittest.TestCase):
    def setUp(self):
        self.f = Folder()

    def tearDown(self):
        self.f.close()

    def git_status(self):
        return sp.run(['git', 'status', '--porcelain', '--', '.'], capture_output=True, text=True, cwd=STUDIO).stdout

    def test_p8_an_example_opens_as_a_copy_with_everything(self):
        ex = (STUDIO / 'projects' / 'last_ferry').resolve()
        self.assertIn(ex, SD.examples())
        self.assertNotIn(self.f.a, SD.examples())
        card = SD.project_card(ex); self.assertTrue(card['example'])
        clean = self.git_status()
        desk = D.Desk(self.f.b / 'job.json')
        got = desk.open_project(ex.as_posix())
        self.assertTrue(got['ok'], got)
        cp = Path(got['folder'])
        self.assertEqual(cp, self.f.mine / 'my_last_ferry')
        self.assertIn('a copy of the example', got['out'])
        self.assertEqual(desk.here, cp)
        self.assertEqual(set(tree(cp)), set(tree(ex)), 'every file of the example is in the copy')
        job = json.loads((cp / 'job.json').read_text())
        self.assertEqual((job['name'], job['title']), ('my_last_ferry', json.loads((ex / 'job.json').read_text())['title']))
        self.assertEqual(json.loads((cp / 'script.json').read_text())['id'], 'my_last_ferry')
        s = desk.script(); s['title'] = 'My own last ferry'
        self.assertTrue(desk.script_save(s)['ok'])
        self.assertEqual(self.git_status(), clean, 'opening and saving leave git status as it was')
        for what in (desk.rename_project, desk.put_away, desk.free_space):
            with self.assertRaises(ValueError):
                what(ex.as_posix(), *(['x'] if what == desk.rename_project else []))
        r = sp.run([PY, '-I', str(STUDIO / 'tools' / 'pipeline.py'), 'run', str(cp / 'job.json'), '--only', 'check'], capture_output=True, text=True, cwd=STUDIO)
        self.assertEqual(r.returncode, 0, r.stdout[-1500:] + r.stderr[-500:])

    def test_p8_new_projects_go_outside_the_repo(self):
        os.environ.pop('VIDEO_LAB_PROJECTS')
        try:
            self.assertEqual(SD.projects(), Path.home() / 'video-lab-projects')
            self.assertNotIn(STUDIO.parent.resolve(), SD.projects().resolve().parents)
        finally:
            os.environ['VIDEO_LAB_PROJECTS'] = str(self.f.mine)


if __name__ == '__main__':
    unittest.main()
