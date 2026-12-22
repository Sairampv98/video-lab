"""Specks of mesh beside the body (the engine's `mesh(crumbs=)`, used by every character sheet3d builds).

A person had four specks of about 25 points beside the hands, tied to the upper arms, so they floated off in every clip.

Run: <venv python> -m unittest tests.test_crumbs
"""
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
import bones as B  # noqa: E402
import script3d as S  # noqa: E402

SCRIPT = '''body = blend(0, sphere(0.3, (0, 0, 0.5)), sphere(0.15, (1, 0, 0.5)), sphere(0.02, (0, 0.6, 0.5)))
  | mesh(voxel=0.012{})
'''


class Crumbs(unittest.TestCase):
    def build(self, td, extra):
        exe = Path(S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')).parent / f'sculpta{S.EXE}'
        if not exe.exists():
            self.skipTest('no sculpta engine')
        (td / 'model.sculpta').write_text(SCRIPT.format(extra), encoding='utf-8')
        r = sp.run([str(exe), 'eval', '--no-strict', '--out', 'model.glb', 'model.sculpta'], cwd=td, capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        doc, binc = B.read_glb(td / 'model.glb')
        return np.concatenate([np.asarray(B.read_acc(doc, binc, p['attributes']['POSITION'])) for m in doc['meshes'] for p in m['primitives']])

    def test_a_speck_goes_and_a_real_piece_stays(self):
        with tempfile.TemporaryDirectory() as t:
            before, after = self.build(Path(t), ''), self.build(Path(t), ', crumbs=0.01')
        self.assertGreater(np.abs(before[:, 2]).max(), 0.5)             # the speck, 0.6 to the side
        self.assertLess(np.abs(after[:, 2]).max(), 0.35)
        self.assertGreater(after[:, 0].max(), 1.1)                      # the second ball is a real piece


if __name__ == '__main__':
    unittest.main()
