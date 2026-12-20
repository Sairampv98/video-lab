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


if __name__ == '__main__':
    unittest.main()
