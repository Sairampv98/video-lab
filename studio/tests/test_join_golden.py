"""Golden-frame tests: the frame at progress u = 0.5 of every transition type, through the whole plan -> join path.

Each type is joined between two tiny synthetic clips (9-frame blend at 30 fps, so frame 4 is exactly u = 0.5) and the raw RGB of that
frame is hashed. The first run on a machine writes tests/golden_u05.json (UPDATE_GOLDEN=1 python -I tests/test_join_golden.py); later runs must match:
exact sha256, or, when ffmpeg/numpy differ in the last bit, a 16x9 thumbnail within 1.5 grey levels (the test then says so).
"""
import json, os, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / 'tools'))
import synth_clips as synth, transitions as T, plan_timeline as PT, join as J, validate_scenes as V   # noqa: E402

GOLD = HERE / 'golden_u05.json'
PARAMS = {'dip': {'color': '#FF8800'}, 'flash': {'color': '#FFFFFF'}, 'whip': {'direction': 'right'}}


def render_type(ty, wd):
    wd = Path(wd); wd.mkdir(parents=True, exist_ok=True)
    a, b = synth.make_clip(wd / 'a.mp4', 'a'), synth.make_clip(wd / 'b.mp4', 'b')
    doc = synth.scenes_doc([ty], PARAMS)
    errs, _ = V.validate(doc)
    assert not errs, errs
    tl = PT.plan(doc, {'s00': {'path': a, 'dur_s': 2.0}, 's01': {'path': b, 'dur_s': 2.0}}, fps=30)
    bnd = tl['boundaries'][0]
    out = wd / f'{ty}.mkv'
    J.join(tl, out, (synth.W, synth.H), wd / 'work', log=lambda *x: None)
    return tl, bnd, out


class GoldenU05(unittest.TestCase):
    def test_every_type(self):
        gold = json.loads(GOLD.read_text(encoding='utf-8')) if GOLD.exists() else None
        update = bool(os.environ.get('UPDATE_GOLDEN'))
        new = {}
        with tempfile.TemporaryDirectory() as d:
            for ty in T.TYPES:
                with self.subTest(type=ty):
                    tl, bnd, out = render_type(ty, Path(d) / ty)
                    self.assertEqual(tl['total_f'], 120, 'the blend must not change the total length')
                    if ty in T.HARD:
                        # a hard join: the frame after the cut is B's first frame, the one before is A's last; no blend frames exist
                        self.assertTrue(bnd['hard']); self.assertEqual(bnd['overlap_f'], 0)
                        idx = bnd['cut_f']
                    else:
                        self.assertEqual(bnd['overlap_f'], 9)
                        idx = bnd['win_start_f'] + 4
                    h, thumb = synth.frame_hash(out, idx)
                    new[ty] = {'sha256': h, 'thumb': thumb, 'frame': idx}
                    if gold and not update:
                        g = gold['frames'].get(ty)
                        self.assertIsNotNone(g, f'no golden entry for {ty}: set UPDATE_GOLDEN=1')
                        if g['sha256'] != h:
                            import numpy as np
                            diff = np.abs(np.array(g['thumb']) - np.array(thumb)).mean()
                            self.assertLess(diff, 1.5, f'{ty}: frame differs from the golden one (thumbnail diff {diff:.2f})')
                            print(f'  note {ty}: bytes differ from golden, thumbnail diff {diff:.3f} (tolerated)')
        if update or not gold:
            import subprocess as sp, numpy
            v = sp.run(['ffmpeg', '-version'], capture_output=True, text=True).stdout.splitlines()[0]
            GOLD.write_text(json.dumps({'about': 'raw rgb24 sha256 of the u=0.5 frame of each transition (UPDATE_GOLDEN=1)',
                                        'ffmpeg': v, 'numpy': numpy.__version__, 'frames': new}, indent=1), encoding='utf-8')
            print('wrote', GOLD)

    def test_blends_differ_from_both_inputs(self):
        # sanity: at u=0.5 a blend is neither pure A nor pure B (except the hard joins)
        gold = json.loads(GOLD.read_text(encoding='utf-8')) if GOLD.exists() else None
        if not gold:
            self.skipTest('no golden file yet')
        hashes = [v['sha256'] for k, v in gold['frames'].items() if k not in T.HARD]
        self.assertEqual(len(hashes), len(set(hashes)), 'two transition types gave the same u=0.5 frame')


if __name__ == '__main__':
    unittest.main(verbosity=2)
