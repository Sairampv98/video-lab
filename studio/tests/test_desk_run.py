"""Spec desk-run (spec/desk-run/SPEC.md), batches 89 and 90: a person controls the run.

R1  "Stop" ends the run and all the programs it started (one that put itself in a group of its own, like a browser, too),
    and no others: a program that was running before still runs. By the desk's Stop and by pipeline.py stop
R2  a stopped step, or one whose run was killed from outside, shows as "stopped", never "running", and runs again (fault 31)
R3  the half-made files of a stopped step are not used: after a stop and Run on, the film equals one made without a stop
R4  a failed step keeps one sentence with the reason, shown first on its page, then the last lines of its log (fault 1)
R5  the top line says what the film waits for: a failure, a stop, an open note, your look, or nothing (fault 23)
R6  "Run only this step" and "Run from here" work, and say which later steps are now out of date
R7  "Run again with this note" and "Close the note" do what pipeline.py fix --again and resolve do
R8  an approval can be taken back: the step waits again
R9  while it runs, the top line shows the step, the time so far and the newest log line, renewed at least every 2 s
R10 the plan before a run invents no time: "not known yet" (fault 11)
R11 pipeline.py run --only ends with 0 when the chosen steps worked (fault 28)

Linux here; the Windows side of R1 (taskkill /T) is tested on SAI's computer. The page case runs in headless Chrome.
Run: <venv python> -m unittest tests.test_desk_run
"""
import copy
import json
import os
import signal
import subprocess as sp
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(STUDIO / 'tools'))
from test_desk_safe import run_pages  # noqa: E402
from test_pages import have_browser  # noqa: E402
import pipeline as PL  # noqa: E402
import review_desk as D  # noqa: E402

PY = sys.executable
# the slow step: writes half of its output, starts a program in a group of its own (as a browser does) and a program that
# starts another, then works for SLOW_S seconds before it writes the whole output
SLOW = r'''
import json, os, subprocess as sp, sys, time, pathlib
out, slow = pathlib.Path(sys.argv[1]), float(os.environ.get('SLOW_S', '0'))
(out / 'slow.txt').write_text('half')
if slow:
    nap = f'import time; time.sleep({slow})'            # they live as long as the step works, and hold none of its output
    a = sp.Popen([sys.executable, '-c', nap], start_new_session=True, stdout=sp.DEVNULL, stderr=sp.DEVNULL)
    b = sp.Popen([sys.executable, '-c', f'import subprocess as s, sys, time; p = s.Popen([sys.executable, "-c", "{nap}"]); print(p.pid, flush=True); time.sleep({slow})'],
                 stdout=sp.PIPE, stderr=sp.DEVNULL, text=True)
    grand = int(b.stdout.readline())
    (out / 'pids.json').write_text(json.dumps([os.getpid(), a.pid, b.pid, grand]))
    t0 = time.time()
    while time.time() - t0 < slow:
        print(f'frame {int((time.time() - t0) * 4)}', flush=True)
        time.sleep(0.25)
(out / 'slow.txt').write_text('the whole film')
'''


def job_in(folder):
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    (folder / 'slow_step.py').write_text(SLOW)
    job = {'format': 'pipeline_job.v1', 'name': 'runs', 'title': 'Runs', 'out': (folder / 'out').as_posix(), 'stages': [
        {'id': 'first', 'tool': 'python', 'cmd': ['{py}', '-c', 'import sys, pathlib; pathlib.Path(sys.argv[1]).write_text("1")', '{out}/first.txt'],
         'outputs': ['{out}/first.txt'], 'review': False},
        {'id': 'render', 'tool': 'python', 'cmd': ['{py}', '{here}/slow_step.py', '{out}'], 'outputs': ['{out}/slow.txt'], 'review': False},
        {'id': 'join', 'tool': 'python', 'cmd': ['{py}', '-c', 'import sys, pathlib; pathlib.Path(sys.argv[2]).write_text(pathlib.Path(sys.argv[1]).read_text() + "!")',
                                                 '{out}/slow.txt', '{out}/film.txt'], 'inputs': ['{out}/slow.txt'], 'outputs': ['{out}/film.txt'], 'review': False}]}
    (folder / 'job.json').write_text(json.dumps(job, indent=1))
    return folder / 'job.json', folder / 'out'


def wait_for(path, s=60):
    t = time.time() + s
    while time.time() < t:
        if Path(path).exists():
            try:
                return json.loads(Path(path).read_text())
            except ValueError:
                pass
        time.sleep(0.1)
    raise AssertionError(f'{path} did not come')


def status(job_path):
    job, _, out, ctx = PL.load_job(str(job_path))
    return PL.build_status(job, out, ctx, PL.load_recs(out))


def state(job_path, sid):
    return next(v for v in status(job_path)['stages'] if v['id'] == sid)


def run(job_path, *more, slow=0):
    return sp.run([PY, '-I', str(STUDIO / 'tools' / 'pipeline.py'), 'run', str(job_path), *more], capture_output=True, text=True,
                  env=dict(os.environ, SLOW_S=str(slow)), cwd=STUDIO)


@unittest.skipUnless(sys.platform.startswith('linux'), 'Linux: the Windows side of R1 is tested on Windows')
class Stop(unittest.TestCase):
    def setUp(self):
        self.keep = tempfile.TemporaryDirectory()
        self.before = sp.Popen([PY, '-c', 'import time; time.sleep(300)'])         # open before the run: it must stay
        os.environ['SLOW_S'] = '300'

    def tearDown(self):
        os.environ.pop('SLOW_S', None)
        self.before.kill(); self.before.wait()
        self.keep.cleanup()

    def all_gone(self, pids):
        t = time.time() + 10
        while time.time() < t and any(PL.alive(p) for p in pids):
            time.sleep(0.1)
        self.assertEqual([p for p in pids if PL.alive(p)], [], 'programs of the run are left')
        self.assertTrue(PL.alive(self.before.pid), 'a program that was open before was ended')

    def after_stop(self, job_path, out):
        v = state(job_path, 'render')
        self.assertEqual(v['state'], 'stopped')
        self.assertIn("stopped at 'render'", status(job_path)['headline'])
        self.assertFalse((out / 'slow.txt').exists(), 'the half-made output is taken away (R3)')
        self.assertFalse((out / PL.RUN_JSON).exists())
        # Run on: the stopped step runs again, and the film is the one a run without a stop makes
        r = run(job_path, slow=0)
        self.assertEqual(r.returncode, 0, r.stdout[-1500:])
        self.assertEqual(state(job_path, 'render')['state'], 'done')
        other, o2 = job_in(Path(self.keep.name) / 'clean')
        self.assertEqual(run(other, slow=0).returncode, 0)
        self.assertEqual((out / 'film.txt').read_text(), (o2 / 'film.txt').read_text())
        self.assertEqual((out / 'film.txt').read_text(), 'the whole film!')

    def test_r1_r2_r3_stop_in_the_desk(self):
        job_path, out = job_in(Path(self.keep.name) / 'desk')
        desk = D.Desk(job_path); desk.dry = False
        self.assertTrue(desk.rerender()['ok'])
        pids = wait_for(out / 'pids.json')
        self.assertTrue(desk.snapshot()['running'])
        self.assertEqual(state(job_path, 'render')['state'], 'running')
        run_pid = desk.proc.pid
        r = desk.stop()
        self.assertEqual(r['out'], "Stopped the run at 'render'. Run on starts that step again.")
        self.all_gone(pids + [run_pid])
        self.assertFalse(desk.snapshot()['running'])
        self.after_stop(job_path, out)

    def test_r1_stop_by_command(self):
        job_path, out = job_in(Path(self.keep.name) / 'cmd')
        p = sp.Popen([PY, '-I', str(STUDIO / 'tools' / 'pipeline.py'), 'run', str(job_path)], stdout=sp.DEVNULL, stderr=sp.DEVNULL, cwd=STUDIO)
        pids = wait_for(out / 'pids.json')
        r = sp.run([PY, '-I', str(STUDIO / 'tools' / 'pipeline.py'), 'stop', str(job_path)], capture_output=True, text=True, cwd=STUDIO)
        self.assertEqual(r.returncode, 0); self.assertIn("stopped the run at 'render'", r.stdout)
        self.assertEqual(p.wait(20), 130)
        self.all_gone(pids)
        self.after_stop(job_path, out)
        r = sp.run([PY, '-I', str(STUDIO / 'tools' / 'pipeline.py'), 'stop', str(job_path)], capture_output=True, text=True, cwd=STUDIO)
        self.assertIn('nothing was running', r.stdout)

    def test_r2_killed_from_outside(self):
        job_path, out = job_in(Path(self.keep.name) / 'killed')
        p = sp.Popen([PY, '-I', str(STUDIO / 'tools' / 'pipeline.py'), 'run', str(job_path)], stdout=sp.DEVNULL, stderr=sp.DEVNULL, cwd=STUDIO)
        pids = wait_for(out / 'pids.json')
        for q in [p.pid] + pids:                           # as a closed window or a crash would: no chance to say anything
            try:
                os.kill(q, signal.SIGKILL)
            except OSError:
                pass
        p.wait()
        self.assertEqual(json.loads((out / PL.STATUS_JSON).read_text())['stages']['render']['state'], 'running', 'what the file says')
        self.assertEqual(state(job_path, 'render')['state'], 'stopped', 'what the board and the desk show')
        self.assertIn("stopped at 'render'", D.Desk(job_path).snapshot()['headline'])
        self.after_stop_killed(job_path, out)

    def after_stop_killed(self, job_path, out):
        r = run(job_path, slow=0)                          # the next run takes the half-made file away first, then makes it again
        self.assertEqual(r.returncode, 0, r.stdout[-1500:])
        self.assertEqual((out / 'film.txt').read_text(), 'the whole film!')


class Reasons(unittest.TestCase):
    """R4: the reason first, in one sentence"""
    def test_fault_1_on_the_page_of_the_step(self):
        import new_project as NP
        with tempfile.TemporaryDirectory() as t:
            here = Path(t) / 'f1'
            NP.main([str(here), '--title', 'Fault one'])
            job = json.loads((here / 'job.json').read_text()); job['out'] = (here / 'out').as_posix(); NP.write_job(here / 'job.json', job)
            d = json.loads((here / 'script.json').read_text())
            d['scenes'].append(dict(copy.deepcopy(d['scenes'][0]), id='s02'))
            d['scenes'][0]['transition'] = {'type': 'dissolve'}          # fault 1, made by hand
            (here / 'script.json').write_text(json.dumps(d, indent=1))
            r = run(here / 'job.json', '--only', 'check')
            self.assertEqual(r.returncode, 1)
            said = 'scene s01: the dissolve into the next scene needs a length; 0.5 s is usual (transition.length_s)'
            self.assertIn(said, r.stdout)
            s = next(x for x in D.Desk(here / 'job.json').snapshot()['stages'] if x['id'] == 'check')
            self.assertEqual((s['state'], s['reason']), ('failed', said))
            self.assertTrue(s['tail'])
            self.assertEqual(status(here / 'job.json')['headline'], f"failed at 'check': {said[:87]}...")

    def test_the_sentence_from_each_kind_of_log(self):
        E = PL.reason_of
        self.assertEqual(E('x.json: 1 error(s), 0 warning(s)\n  ERROR scenes[0] (s01): dissolve needs length_s > 0\n', 1),
                         'scenes[0] (s01): dissolve needs length_s > 0')
        self.assertEqual(E('Traceback (most recent call last):\n  File "a.py", line 1\nValueError: the model has no skeleton\n', 1),
                         'ValueError: the model has no skeleton')
        self.assertEqual(E('RENDER s01: FAILED\nlast words\n', 1), 'RENDER s01: FAILED')
        self.assertEqual(E('', 0, ['/o/clips/*.mp4']), 'it ended without making *.mp4')
        self.assertEqual(E('', 3), 'it ended with exit code 3 and said nothing')


class TopLine(unittest.TestCase):
    """R5: what the film waits for"""
    def test_each_case(self):
        with tempfile.TemporaryDirectory() as t:
            job_path, out = job_in(t)
            self.assertEqual(status(job_path)['headline'], "next: 'first'")
            self.assertEqual(run(job_path).returncode, 0)
            self.assertEqual(status(job_path)['headline'], 'complete: nothing waits')
            r = sp.run([PY, '-I', str(STUDIO / 'tools' / 'pipeline.py'), 'note', str(job_path), 'render', 'the light is too dark'],
                       capture_output=True, text=True, cwd=STUDIO)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertEqual(status(job_path)['headline'], "waits for the note on 'render': \"the light is too dark\"", 'fault 23')
            sp.run([PY, '-I', str(STUDIO / 'tools' / 'pipeline.py'), 'resolve', str(job_path), 'render', '--all'], capture_output=True, cwd=STUDIO)
            recs = PL.load_recs(out)
            self.assertEqual(recs['render']['review']['state'], 'waiting', 'a note answered: the step waits for a look again')
            recs['render']['review'] = {'state': 'approved'}
            recs['join']['review'] = {'state': 'waiting'}
            job, _, _, ctx = PL.load_job(str(job_path))
            self.assertEqual(PL.build_status(job, out, ctx, recs)['headline'], "waits for your look at 'join'")
            recs['join']['review']['pause'] = True
            self.assertEqual(PL.build_status(job, out, ctx, recs)['headline'], "waiting for your review of 'join'")
            recs['join'] = dict(recs['join'], state='failed', reason='the disk is full')
            self.assertEqual(PL.build_status(job, out, ctx, recs)['headline'], "failed at 'join': the disk is full")


def wait_run(desk, s=120):
    t = time.time() + s
    while time.time() < t and desk.proc is not None and desk.proc.poll() is None:
        time.sleep(0.2)
    return desk.proc.returncode


class Steps(unittest.TestCase):
    """R6, R7, R8, R10, R11"""
    def setUp(self):
        self.keep = tempfile.TemporaryDirectory()
        self.job, self.out = job_in(self.keep.name)

    def tearDown(self):
        self.keep.cleanup()

    def pl(self, *args):
        return sp.run([PY, '-I', str(STUDIO / 'tools' / 'pipeline.py'), args[0], str(self.job), *args[1:]], capture_output=True, text=True,
                      cwd=STUDIO, env=dict(os.environ, SLOW_S='0'))

    def test_r10_no_time_before_a_first_run(self):
        desk = D.Desk(self.job)
        p = desk.run_plan()
        self.assertEqual([x['last_s'] for x in p['steps']], [None, None, None])
        self.assertEqual(p['unknown'], ['first', 'render', 'join'])
        self.assertEqual(run(self.job).returncode, 0)
        p = desk.run_plan('first')
        self.assertTrue(all(isinstance(x['last_s'], float) for x in p['steps']) and p['unknown'] == [])

    def test_r11_only_ends_with_0_when_the_chosen_steps_worked(self):
        self.assertEqual(run(self.job).returncode, 0)
        r = self.pl('run', '--only', 'render', '--redo', 'render')
        self.assertEqual(r.returncode, 0, r.stdout[-800:])
        (self.job.parent / 'slow_step.py').write_text('import sys; print("ERROR the render broke"); sys.exit(3)')
        r = self.pl('run', '--only', 'render', '--redo', 'render')
        self.assertEqual(r.returncode, 1)
        self.assertEqual(state(self.job, 'render')['reason'], 'the render broke')

    def test_r6_run_only_this_step_and_from_here(self):
        self.assertEqual(run(self.job).returncode, 0)
        time.sleep(1.2)
        desk = D.Desk(self.job); desk.dry = False
        before = PL.load_recs(self.out)
        r = desk.run_step('render', 'only')
        self.assertTrue(r['ok']); self.assertIn('out of date', r['out'])
        self.assertEqual(wait_run(desk), 0)
        recs = PL.load_recs(self.out)
        self.assertGreater(recs['render']['started_ts'], before['render']['started_ts'], 'render was made again')
        self.assertEqual(recs['join']['started_ts'], before['join']['started_ts'], 'join was not')
        self.assertTrue(state(self.job, 'join')['out_of_date'])
        self.assertIn('now out of date (Run on makes them again): join', desk.log_path.read_text())
        s = next(x for x in desk.snapshot()['stages'] if x['id'] == 'join')
        self.assertTrue(s['out_of_date'])
        self.assertTrue(desk.run_step('render', 'from')['ok'])
        self.assertEqual(wait_run(desk), 0)
        recs2 = PL.load_recs(self.out)
        self.assertGreater(recs2['render']['started_ts'], recs['render']['started_ts'])
        self.assertGreater(recs2['join']['started_ts'], recs['join']['started_ts'], 'from here: the later step too')
        self.assertFalse(state(self.job, 'join')['out_of_date'])
        self.assertEqual((self.out / 'film.txt').read_text(), 'the whole film!')
        with self.assertRaises(ValueError):
            desk.run_step('nothing', 'only')

    def test_r7_run_again_with_the_note_and_close_it(self):
        self.assertEqual(run(self.job).returncode, 0)
        self.assertEqual(self.pl('note', 'render', 'more light').returncode, 0)
        before = PL.load_recs(self.out)['render']['started_ts']
        desk = D.Desk(self.job); desk.dry = False
        self.assertTrue(desk.fix_note('render')['ok'])
        self.assertEqual(wait_run(desk), 0)
        rec = PL.load_recs(self.out)['render']
        self.assertGreater(rec['started_ts'], before)
        # run again with the same note: fix --again makes it again, as many times as it is pressed
        t = rec['started_ts']
        self.assertTrue(desk.fix_note('render')['ok']); self.assertEqual(wait_run(desk), 0)
        self.assertGreater(PL.load_recs(self.out)['render']['started_ts'], t)
        # close the note: what the desk's button sends is pipeline.py resolve
        self.assertEqual(self.pl('resolve', 'render', '1').returncode, 0)
        import review as RV
        self.assertEqual(RV.open_notes(self.out), {})
        self.assertNotIn('note', status(self.job)['headline'])

    def test_r8_take_an_approval_back(self):
        self.assertEqual(run(self.job).returncode, 0)
        self.assertEqual(self.pl('approve', '--all').returncode, 0)
        self.assertEqual(state(self.job, 'render')['review']['state'], 'approved')
        r = self.pl('unapprove', 'render')
        self.assertEqual(r.returncode, 0); self.assertIn('waits for your look again', r.stdout)
        self.assertEqual(state(self.job, 'render')['review']['state'], 'waiting')
        self.assertEqual(status(self.job)['headline'], "waits for your look at 'render'")
        self.assertIn('is not approved', self.pl('unapprove', 'render').stdout)


@unittest.skipUnless(have_browser() and sys.platform.startswith('linux'), 'needs Chrome, node and npm packages')
class LivePage(unittest.TestCase):
    """R9, R10, R6 to R8 on the page"""
    def test_the_buttons_and_the_live_line(self):
        with tempfile.TemporaryDirectory() as t:
            job_path, out = job_in(t)
            os.environ['SLOW_S'] = '12'
            try:
                got = run_pages(job_path.parent, [{'name': 'run_live', 'script': None}], SLOW_S='12', REVIEW_DESK_DRYRUN='')
            finally:
                os.environ.pop('SLOW_S', None)
            c = got['cases']['run_live']
            self.assertNotIn('error', c, c.get('error'))
            self.assertIn('not known yet', c['plan']); self.assertNotIn('about 1 s', c['plan'])
            self.assertTrue(c['lines'][0].startswith("running 'render' for"), c['lines'])
            self.assertRegex(c['lines'][0], r': frame \d+')
            self.assertNotEqual(c['lines'][0], c['lines'][1], 'renewed within 2 s')
            self.assertEqual(c['buttons'], ['Run only this step', 'Run from here', 'Run again with this note', 'Close the note', 'Take back'])
            self.assertEqual(got['errors'], [])


@unittest.skipUnless(have_browser(), 'needs Chrome, node and npm packages')
class Page(unittest.TestCase):
    """R4 on the page: the reason stands first on the failed step's page"""
    def test_reason_first(self):
        import new_project as NP
        with tempfile.TemporaryDirectory() as t:
            here = Path(t) / 'f1'
            NP.main([str(here), '--title', 'Fault one'])
            job = json.loads((here / 'job.json').read_text()); job['out'] = (here / 'out').as_posix(); NP.write_job(here / 'job.json', job)
            d = json.loads((here / 'script.json').read_text())
            d['scenes'].append(dict(copy.deepcopy(d['scenes'][0]), id='s02')); d['scenes'][0]['transition'] = {'type': 'dissolve'}
            (here / 'script.json').write_text(json.dumps(d, indent=1))
            run(here / 'job.json', '--only', 'check')
            got = run_pages(here, [{'name': 'failed_step', 'script': None}])
            c = got['cases']['failed_step']
            self.assertNotIn('error', c, c.get('error'))
            self.assertTrue(c['why'].startswith('Why it stopped: scene s01: the dissolve into the next scene needs a length'), c['why'])
            self.assertTrue(c['why_first'], 'the reason is the first thing under the title')
            self.assertIn("failed at 'check'", c['headline'])
            self.assertEqual(got['errors'], [])


if __name__ == '__main__':
    unittest.main(verbosity=2)
