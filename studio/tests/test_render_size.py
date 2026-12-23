"""previz2godot/render.py: the size that is asked for is the size of the pictures, whatever the project was made with."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
RENDER = STUDIO / 'tools' / 'previz2godot' / 'render.py'
PROJECT = 'config_version=5\n\n[display]\n\nwindow/size/viewport_width=1920\nwindow/size/viewport_height=1080\nwindow/stretch/mode="viewport"\n'


class RenderSize(unittest.TestCase):
    def render(self, res):
        """render.py up to the start of Godot, which is not there: it stops then, with the project already set"""
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / 'shots').mkdir()
            (tmp / 'shots' / 's1.godot.json').write_text(json.dumps({'fps': 24, 'frames': 2}), encoding='utf-8')
            (tmp / 'project.godot').write_bytes(PROJECT.encode())
            r = subprocess.run([sys.executable, '-I', str(RENDER), '--project', str(tmp), '--shot', 's1', '--res', res, '--out', str(tmp / 'out')],
                               capture_output=True, text=True, env={**os.environ, 'GODOT': str(tmp / 'no_godot_here')}, timeout=60)
            self.assertNotEqual(r.returncode, 0)
            self.assertEqual(sorted(p.name for p in tmp.glob('project.godot*')), ['project.godot'], 'nothing is left over')
            return (tmp / 'project.godot').read_bytes().decode(), r.stdout + r.stderr

    def test_the_project_gets_the_size_that_is_asked_for(self):
        now, _ = self.render('960x540')
        self.assertEqual(now, PROJECT.replace('1920', '960').replace('1080', '540'))
        self.assertEqual(self.render('1920x1080')[0], PROJECT)

    def test_a_size_that_is_none_is_refused(self):
        now, said = self.render('960')
        self.assertEqual(now, PROJECT); self.assertIn('like 1920x1080', said)


if __name__ == '__main__':
    unittest.main()
