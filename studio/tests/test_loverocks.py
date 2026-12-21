"""loverocks hero rocks in the place step (tools/loverocks_export.mjs, script3d.loverocks_rock): the fallback and the sizing.
The export itself needs a loverocks build and Chrome: GET_EVERYTHING.md says how; this test runs it only when
LOVEROCKS_SITE is set.

Run: <venv python> -m unittest tests.test_loverocks
"""
import os, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools')); sys.path.insert(0, str(HERE))
import script3d as S  # noqa: E402
from test_gen3d import glb  # noqa: E402


class T(unittest.TestCase):
    def test_without_loverocks_a_rootcause_rock_is_used(self):
        old = os.environ.pop('LOVEROCKS_SITE', None)
        os.environ['LOVEROCKS_SITE'] = '/nowhere'
        try:
            with tempfile.TemporaryDirectory() as d:
                self.assertFalse(S.loverocks_rock({'id': 'r', 'loverocks': {'form': 1}}, Path(d) / 'r.glb', Path(d) / 'w'))
        finally:
            os.environ.pop('LOVEROCKS_SITE')
            if old:
                os.environ['LOVEROCKS_SITE'] = old

    def test_bounds(self):
        with tempfile.TemporaryDirectory() as d:
            glb(Path(d) / 'b.glb', scale=3.0)
            lo, hi = S.glb_bounds(Path(d) / 'b.glb')
            self.assertEqual((lo[1], hi[1], hi[0]), (0, 3.0, 1))

    @unittest.skipUnless(os.environ.get('LOVEROCKS_SITE') or S.P('LOVEROCKS_SITE', ''), 'no loverocks build here')
    def test_a_real_rock_is_sized(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertTrue(S.loverocks_rock({'id': 'r', 'loverocks': {'form': 1, 'seed': 't'}, 'size_m': 1.5},
                                             Path(d) / 'r.glb', Path(d) / 'w'))
            lo, hi = S.glb_bounds(Path(d) / 'r.glb')
            self.assertLess(max(h - l for l, h in zip(lo, hi)), 3.5)


if __name__ == '__main__':
    unittest.main()
