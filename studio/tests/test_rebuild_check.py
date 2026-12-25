"""rebuild_check.py: two runs compared by content, not bytes."""
import json, shutil, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = HERE.parent / 'tools' / 'rebuild_check.py'
FF = shutil.which('ffmpeg') or 'ffmpeg'


def run(*a):
    r = sp.run([sys.executable, '-I', str(TOOL), *map(str, a)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


class RebuildCheck(unittest.TestCase):
    def test_same_content_in_other_bytes_counts_as_same(self):
        with tempfile.TemporaryDirectory() as d:
            A, B = Path(d) / 'a', Path(d) / 'b'
            for o in (A, B):
                o.mkdir()
                (o / 'scene.tscn').write_text(f'[node name="s" unique_id={len(o.name) * 7 + (1 if o == A else 2)}]\npath="{o.as_posix()}/x.glb"\n')
                (o / 'plan.json').write_text(json.dumps({'clip': f'{o.as_posix()}/clips/s01.mp4', 'wall_s': 1.0 if o == A else 9.0}))
            sp.run([FF, '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc=size=160x90:rate=10:duration=1', '-c:v', 'ffv1', A / 'c.mkv'], check=True)
            sp.run([FF, '-v', 'error', '-y', '-i', A / 'c.mkv', '-c', 'copy', '-metadata', 'title=other', B / 'c.mkv'], check=True)
            rc, log = run(A, B)
            self.assertEqual(rc, 0, log)
            self.assertIn('3 of 3 files the same', log)
            sp.run([FF, '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc=size=160x90:rate=10:duration=1',
                    '-vf', 'drawbox=x=0:y=0:w=20:h=20:color=red:t=fill:enable=gte(n\\,5)', '-c:v', 'ffv1', B / 'c.mkv'], check=True)
            rc, log = run(A, B, '--report', Path(d) / 'r.json')
            self.assertEqual(rc, 1)
            row = next(r for r in json.loads((Path(d) / 'r.json').read_text())['rows'] if r['file'] == 'c.mkv')
            self.assertEqual((row['frames_differ'], row['first_differ']), (5, 5))

    def test_a_gait_cache_stamp_is_not_a_difference(self):
        """batch 30: models/<id>.gait.json keys its cache on the model's size and file time; only the clip speeds count"""
        with tempfile.TemporaryDirectory() as d:
            A, B = Path(d) / 'a', Path(d) / 'b'
            for o, t in ((A, 1798210172), (B, 1798210248)):
                (o / 'models').mkdir(parents=True)
                (o / 'models' / 'fox.gait.json').write_text(json.dumps({'model': f'224984:{t}', 'clips': {'walk': {'speeds': [1.0, 1.1]}}}))
            rc, log = run(A, B)
            self.assertEqual(rc, 0, log)
            (B / 'models' / 'fox.gait.json').write_text(json.dumps({'model': '224984:1', 'clips': {'walk': {'speeds': [1.0, 1.2]}}}))
            self.assertEqual(run(A, B)[0], 1, 'other clip speeds still count')

    def test_twice_needs_a_work_folder(self):
        rc, log = run('--twice', HERE.parent / 'samples' / 'anime' / 'rebuild_small.json')
        self.assertEqual(rc, 2)
        self.assertIn('--twice needs --work', log)

    def test_the_small_job_checks(self):
        """the job of the rebuild test with the newer steps (docs/REQUIREMENTS.md, R1) is a script that script3d accepts"""
        with tempfile.TemporaryDirectory() as d:
            r = sp.run([sys.executable, '-I', str(HERE.parent / 'tools' / 'script3d.py'), 'check',
                        str(HERE.parent / 'samples' / 'anime' / 'rebuild_small.json'), '--out', d], capture_output=True, text=True,
                       cwd=HERE.parent, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout[-600:])


if __name__ == '__main__':
    unittest.main()
