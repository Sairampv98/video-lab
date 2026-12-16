"""plan_timeline tests, with the regression for the old overlap bug (D:/Generate_Videos/scripts/studio/project.py:243).

The old numbers come from the owner's own render (out/final/factory_floor_vertical_1080x1350.render.json): shots on a 120 BPM bar grid
(a bar is 2 s), each with its own transition. The test re-runs the OLD algorithm (copied below) to show the bug, then the new planner.
"""
import sys, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
import plan_timeline as PT   # noqa: E402

# (id, bars, transition into this shot, its seconds). The first shot's transition is never used.
FACTORY = [('s01_open', 2, 'fade', 0.0), ('s02_assets', 2, 'whip', 0.5), ('s03_manifesto', 1, 'flash', 0.4), ('s04_motion', 2, 'glitch', 0.45),
           ('s05_hit', 1, 'flash', 0.3), ('s06_assemble', 2, 'whip', 0.5), ('s07_sheet', 1, 'zoomblur', 0.45), ('s08_proof', 2, 'luma', 0.55),
           ('s09_outro', 2, 'fade', 0.6)]
BAR = 2.0


def old_timeline(shots):
    """project.py:225-263 as it stands (bar-locked branch): the bug is `dur = grid + overlap` on the shot's own overlap."""
    items, grid_cursor = [], 0.0
    for i, (sid, bars, kind, ov) in enumerate(shots):
        overlap = 0.0 if kind == 'cut' else ov
        grid = bars * BAR
        start = 0.0 if i == 0 else grid_cursor
        dur = grid + (overlap if i > 0 else 0.0)
        overlap = min(max(overlap, 0.0), dur * 0.8)
        items.append({'id': sid, 'start': start, 'end': start + dur, 'overlap': overlap})
        grid_cursor = start + grid
    return items


def new_doc():
    """The same edit as scene format v1: scene k's transition is the join INTO scene k+1."""
    sc = []
    for k, (sid, bars, _, _) in enumerate(FACTORY):
        nxt = FACTORY[k + 1] if k + 1 < len(FACTORY) else None
        t = {'type': nxt[2], 'length_s': nxt[3]} if nxt else {'type': 'cut', 'length_s': 0.0}
        sc.append({'id': sid, 'duration_s': bars * BAR, 'transition': t})
    return {'format': 'scenes.v1', 'scenes': sc}


class OldBug(unittest.TestCase):
    def test_old_windows_do_not_match_the_requested_overlaps(self):
        it = old_timeline(FACTORY)
        win = {b['id']: round(a['end'] - b['start'], 3) for a, b in zip(it, it[1:])}
        self.assertEqual(win['s02_assets'], 0.0)          # asked 0.5: the whip is silently a hard cut
        self.assertEqual(win['s06_assemble'], 0.3)        # asked 0.5: A vanishes early and the picture pops
        wrong = [s for s, _, _, ov in FACTORY[1:] if abs(win[s] - dict((x[0], x[3]) for x in FACTORY)[s]) > 1e-6]
        self.assertEqual(len(wrong), 8, 'every one of the 8 boundaries was wrong in the old code')


class NewPlanner(unittest.TestCase):
    def setUp(self):
        self.tl = PT.plan(new_doc(), fps=20, bar_lock={'bpm': 120, 'beats_per_bar': 4, 'snap': 'bar'})

    def test_window_is_exactly_the_incoming_transition(self):
        want = {s: ov for s, _, _, ov in FACTORY[1:]}
        for b in self.tl['boundaries']:
            self.assertAlmostEqual(b['overlap_s'], want[b['to']], places=6, msg=b['to'])
            self.assertEqual(b['win_end_f'] - b['win_start_f'], b['overlap_f'])
            self.assertFalse(b['clamped'])
        for k, s in enumerate(self.tl['scenes'][1:], 1):   # the overlap is stored on the incoming scene
            self.assertEqual(s['overlap_in_f'], self.tl['boundaries'][k - 1]['overlap_f'])

    def test_cuts_stay_on_the_bar_grid_and_length_is_unchanged(self):
        for t in self.tl['cut_times_s']:
            self.assertAlmostEqual(t / BAR, round(t / BAR), places=6, msg=f'cut at {t} s is off the bar grid')
        self.assertAlmostEqual(self.tl['total_s'], sum(b for _, b, _, _ in FACTORY) * BAR, places=6)

    def test_segments_tile_the_timeline(self):
        # solo ranges and windows must cover [0, total) with no gap and no overlap
        spans = [tuple(s['solo_f']) for s in self.tl['scenes']] + [(b['win_start_f'], b['win_end_f']) for b in self.tl['boundaries'] if not b['hard']]
        spans = sorted(x for x in spans if x[1] > x[0])
        pos = 0
        for a, b in spans:
            self.assertEqual(a, pos); pos = b
        self.assertEqual(pos, self.tl['total_f'])


class Rules(unittest.TestCase):
    def doc(self, ty='fade', length=0.5, dur=(4.0, 4.0), **extra):
        a = {'id': 'a', 'duration_s': dur[0], 'transition': {'type': ty, 'length_s': length}}
        a.update(extra)
        return {'scenes': [a, {'id': 'b', 'duration_s': dur[1], 'transition': {'type': 'fadeblack', 'length_s': 1.0}}]}

    def test_clamp_to_80_percent_of_the_shorter_clip(self):
        tl = PT.plan(self.doc(length=3.0, dur=(2.0, 10.0)), fps=30)
        b = tl['boundaries'][0]
        self.assertTrue(b['clamped']); self.assertEqual(b['overlap_f'], int(0.8 * 2.0 * 30))
        self.assertTrue(any('clamped' in w for w in tl['warnings']))

    def test_continues_into_next_is_a_hard_join(self):
        tl = PT.plan(self.doc(ty='slide-left', continues_into_next=True), fps=30)
        b = tl['boundaries'][0]
        self.assertTrue(b['hard']); self.assertEqual(b['type'], 'match'); self.assertEqual(b['forced_by'], 'continues_into_next')

    def test_anchors(self):
        for anchor, w0 in (('before', 120 - 15), ('center', 120 - 7), ('after', 120)):
            tl = PT.plan(self.doc(), fps=30, anchor=anchor)
            self.assertEqual(tl['boundaries'][0]['win_start_f'], w0, anchor)
            self.assertEqual(tl['total_f'], 240)

    def test_voice_j_and_l_cut(self):
        d = self.doc(vo_trail_s=0.7)
        d['scenes'][1]['vo_lead_s'] = 0.4
        tl = PT.plan(d, fps=30)
        self.assertAlmostEqual(tl['scenes'][1]['voice']['start_s'], 4.0 - 0.4)      # J cut: the voice starts before the picture
        self.assertAlmostEqual(tl['scenes'][0]['voice']['limit_end_s'], 4.0 + 0.7)  # L cut: the voice may run past the picture end

    def test_outro_on_last_scene(self):
        tl = PT.plan(self.doc(), fps=30)
        self.assertEqual(tl['outro']['type'], 'fadeblack'); self.assertEqual(tl['outro']['length_f'], 30)
        self.assertEqual(tl['outro']['start_f'] + tl['outro']['length_f'], tl['total_f'])

    def test_handles_decide_what_is_held(self):
        d = self.doc(length=0.5)
        d['scenes'][1]['handles_s'] = {'head_s': 0.5}
        tl = PT.plan(d, {'a': {'dur_s': 4.0}, 'b': {'dur_s': 4.0, 'in_s': 0.5, 'media_dur_s': 4.5}}, fps=30)
        self.assertEqual(tl['boundaries'][0]['hold_head_f'], 0)          # the head handle covers the 'before' blend
        tl = PT.plan(self.doc(length=0.5), fps=30)
        self.assertEqual(tl['boundaries'][0]['hold_head_f'], 15)         # no handle: the first frame is held for 15 frames


if __name__ == '__main__':
    unittest.main(verbosity=2)
