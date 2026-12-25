"""Cloud batch 13: what the computer needs, in sentences (tools/setup_check.py), and the pipeline asking it first (R6, R7).

- With settings that point to nothing (an empty studio.env, no programs on PATH, wrong program paths), every item gets a
  sentence: found, or missing with a next step. No Python error; the exit code says something needed is missing.
- --json gives the same items, the computer (disk, memory, graphics card) and ok.
- --job lists only what a job's stages use: a render stage names Godot and ffmpeg, not Blender.
- `pipeline.py run` stops before its first stage when a stage needs something missing, runs nothing, and prints the next
  step; a job that needs only Python runs as before, on the same empty settings.

Run: <venv python> -m unittest tests.test_setup_check
"""
import json, os, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
TOOLS = STUDIO / 'tools'
sys.path.insert(0, str(TOOLS))
import setup_check as SC  # noqa: E402

SETTINGS = {it['env'] for it in SC.ITEMS if it['env']} | {'SHEET3D', 'SCULTA', 'ROOTCAUSE', 'FFMPEG', 'FFPROBE', 'NODE',
                                                          'SA_SFX_DIR', 'STUDIO_OUT', 'GODOT_BIN'}


def empty_env(d):
    """Settings that point to nothing: an empty studio.env, an empty PATH folder and program paths that don't exist."""
    env = {k: v for k, v in os.environ.items() if k not in SETTINGS}
    (d / 'empty.env').write_text('# nothing set\n', encoding='utf-8')
    (d / 'bin').mkdir(exist_ok=True)
    nowhere = (d / 'nowhere').as_posix()
    env.update(STUDIO_ENV=str(d / 'empty.env'), PATH=str(d / 'bin'), STUDIO_OUT=str(d / 'out'), VENV_BIN=nowhere,
               SHEET3D=nowhere + '/sheet3d', SCULTA=nowhere + '/sculta', ROOTCAUSE=nowhere + '/rootcause',
               NODE=nowhere + '/node', CHROME_PATH=nowhere + '/chrome', FFMPEG=nowhere + '/ffmpeg', FFPROBE=nowhere + '/ffprobe',
               PYTHONUTF8='1')
    return env


def run(args, env, tool='setup_check.py'):
    return sp.run([sys.executable, '-I', str(TOOLS / tool), *args], capture_output=True, text=True, env=env, timeout=300)


def render_job(d, extra_stage=None):
    stages = [{'id': 'render', 'tool': 'Godot 4.8', 'title': 'Render',
               'cmd': ['{py}', '-I', '-c', "open(r'{out}/rendered.txt','w').write('x')"], 'outputs': ['{out}/rendered.txt']}]
    job = {'format': 'pipeline_job.v1', 'name': 'needs_godot', 'title': 't', 'out': (d / 'run').as_posix(), 'stages': stages}
    p = d / 'job.json'
    p.write_text(json.dumps(job), encoding='utf-8')
    return p


class SetupCheck(unittest.TestCase):
    def test_nothing_set_gives_a_next_step_for_each_item(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            r = run([], empty_env(d))
            self.assertNotIn('Traceback', r.stderr + r.stdout)
            self.assertEqual(r.returncode, 1, r.stdout)
            lines = [ln for ln in r.stdout.splitlines() if ln.split(' ')[0] in ('found', 'MISSING', 'missing', 'not')]
            self.assertEqual(len(lines), len(SC.ITEMS))
            for name in ('Godot 4.8', 'ffmpeg', 'Chrome', 'Node', 'Kokoro voice', 'sheet3d programs'):
                line = next(ln for ln in lines if f' {name}: ' in ln)
                self.assertTrue(line.startswith('MISSING'), line)
                self.assertRegex(line, r'Next: \S.{10,}')
            for ln in lines:
                self.assertTrue(ln.startswith('found') or 'Next: ' in ln, ln)
            self.assertIn('Free disk space', r.stdout)
            self.assertIn('Memory:', r.stdout)
            self.assertIn('Graphics card:', r.stdout)
            self.assertIn('needed thing(s) missing', r.stdout)

    def test_json(self):
        with tempfile.TemporaryDirectory() as t:
            r = run(['--json'], empty_env(Path(t)))
            data = json.loads(r.stdout)
            self.assertFalse(data['ok'])
            self.assertEqual({x['id'] for x in data['computer']}, {'disk', 'memory', 'graphics'})
            godot = next(x for x in data['items'] if x['id'] == 'godot')
            self.assertEqual((godot['found'], godot['need']), (False, 'needed'))
            self.assertTrue(godot['next'])
            needs = [x['need'] for x in data['items']]
            self.assertEqual(needs, sorted(needs, key=['needed', 'some steps', 'optional'].index))   # needed first

    def test_job_names_only_what_its_stages_use(self):
        job = {'stages': [{'id': 'render', 'cmd': ['{py}', '-I', '{studio}/tools/script3d.py', 'render', 's.json']},
                          {'id': 'voice', 'cmd': ['{py}', '-I', '{studio}/tools/voice.py', 'scenes']}]}
        used = SC.job_items(job)
        self.assertTrue({'godot', 'ffmpeg', 'kokoro', 'python'} <= used, used)
        self.assertNotIn('blender', used)
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            p = d / 'j.json'; p.write_text(json.dumps(job), encoding='utf-8')
            r = run(['--job', str(p)], empty_env(d))
            self.assertIn(' Godot 4.8: ', r.stdout)
            self.assertNotIn('Blender', r.stdout)
            self.assertEqual(r.returncode, 1)

    def test_pipeline_stops_before_the_first_stage(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            env = empty_env(d)
            r = run(['run', str(render_job(d))], env, tool='pipeline.py')
            self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
            self.assertIn('Godot 4.8', r.stdout)
            self.assertIn('Next: ', r.stdout)
            self.assertFalse((d / 'run' / 'rendered.txt').exists())
            # the same job with only Python in the stage's tool runs as before
            job = json.loads((d / 'job.json').read_text(encoding='utf-8'))
            job['stages'][0]['tool'] = 'python'
            (d / 'job.json').write_text(json.dumps(job), encoding='utf-8')
            r = run(['run', str(d / 'job.json')], env, tool='pipeline.py')
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertTrue((d / 'run' / 'rendered.txt').exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
