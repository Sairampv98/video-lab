"""A clip that goes in pushes and pauses (a crawl) moves its character by its own travel: what rests on the floor stays put,
where an even speed along the path slid it (step 5). A clip that goes evenly (a walk) keeps its even path."""
import math
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools')); sys.path.insert(0, str(HERE))
import clip_check as CC              # noqa: E402
import rig_clips as RC               # noqa: E402
import script3d as S3                # noqa: E402
import test_retarget_clips as RT     # noqa: E402

FPS = 24


def lurch(glb, src='walk', name='lurch', a=0.9):
    """add a copy of clip `src` played at a pace that swings between 1 - a and 1 + a once round its loop: it goes in pushes and
    pauses, made in place like every clip"""
    d, b = RC.read_glb(glb)
    b = bytearray(b)
    an = next(x for x in d['animations'] if x['name'] == src)
    L = max(float(RC.accessor(d, b, s['input'])[-1, 0]) for s in an['samplers'])
    t = np.arange(int(round(L * FPS)) + 1) / FPS * (L / (round(L * FPS) / FPS))
    u = t - a * L / (2 * math.pi) * np.sin(2 * math.pi * t / L)          # where in the old clip each new frame is
    tin = RC.add_accessor(d, b, t, 'SCALAR')
    new = {'name': name, 'samplers': [], 'channels': []}
    for ch in an['channels']:
        sm = an['samplers'][ch['sampler']]
        x, v = RC.accessor(d, b, sm['input'])[:, 0], RC.accessor(d, b, sm['output'])
        w = np.stack([np.interp(u, x, v[:, k]) for k in range(v.shape[1])], 1)
        if ch['target']['path'] == 'rotation':
            w /= np.linalg.norm(w, axis=1, keepdims=True)
        new['samplers'].append({'input': tin, 'output': RC.add_accessor(d, b, w, 'VEC4' if v.shape[1] == 4 else 'VEC3'), 'interpolation': 'LINEAR'})
        new['channels'].append({'sampler': len(new['samplers']) - 1, 'target': dict(ch['target'])})
    d['animations'].append(new)
    RC.write_glb(glb, d, b)
    return L


class Gait(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.keep = tempfile.TemporaryDirectory(); cls.tmp = Path(cls.keep.name)
        (cls.tmp / 'models').mkdir()
        RT.person_glb(cls.tmp / 'plain.glb')
        r = sp.run([sys.executable, '-I', str(HERE.parent / 'tools' / 'rig_clips.py'), str(cls.tmp / 'plain.glb'), '--out', str(cls.tmp / 'models' / 'sam.glb')],
                   capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        cls.L = lurch(cls.tmp / 'models' / 'sam.glb')
        cls.body = CC.Body(cls.tmp / 'models' / 'sam.glb')
        cls.info = {'glb': 'models/sam.glb', 'height_m': 1.8}

    @classmethod
    def tearDownClass(cls):
        cls.keep.cleanup()

    def anim(self, name):
        return next(a for a in self.body.doc['animations'] if a['name'] == name)

    def test_the_gait_of_a_walk_is_even_and_of_a_lurch_follows_its_pace(self):
        cache = {}
        self.assertIsNone(S3.clip_gait(self.tmp, self.info, 'walk', cache), 'a walk goes evenly')
        got = S3.clip_gait(self.tmp, self.info, 'lurch', cache)
        self.assertIsNotNone(got, 'pushes and pauses')
        L, v = got
        v = np.array(v)
        t = np.arange(len(v)) * L / len(v)
        pace = 1 - 0.9 * np.cos(2 * math.pi * t / L)                  # the slope of the warp: the old walk's speed times this
        self.assertGreater(np.corrcoef(v, pace)[0, 1], 0.9, np.round(v, 2))
        self.assertTrue((self.tmp / 'models' / 'sam.gait.json').exists(), 'kept beside the model')

    def slide(self, pos_k, clip, t0, t1):
        """how far the part on the floor moves over the floor while the clip plays on this path, in metres"""
        an = self.anim(clip)
        ts = np.arange(t0, t1, 1 / FPS)
        x = np.interp(ts, [k[0] for k in pos_k], [k[1][0] for k in pos_k])
        V = self.body.skin(self.body.worlds(an, (ts - t0) % self.L))
        d = 0.0
        for k in range(len(ts) - 1):
            low = V[k, :, 1].min()
            c = np.nonzero(V[k, :, 1] <= low + 0.004 * self.body.H)[0]
            if low - self.body.floor > CC.GROUNDED * self.body.H:
                continue
            d += abs((V[k + 1, c, 0] - V[k, c, 0]).mean() + x[k + 1] - x[k])      # the body faces +X and walks along +X
        return d

    def test_a_lurching_body_goes_as_fast_as_its_clip_and_what_rests_stays(self):
        L = self.L
        speed = float(np.mean(S3.clip_gait(self.tmp, self.info, 'lurch', {})[1]))
        head, dur = 0.0, 4 * L / 0.6
        m0, m1 = 0.2, 0.8
        t0, t1 = head + m0 * dur, head + m1 * dur
        far = speed * (t1 - t0 - 0.5)                                # as far as the clip goes in that time, less its half-second start and stop
        c = {'id': 'sam', 'at': [0.0, 0.0], 'move_to': [far, 0.0], 'move': [m0, m1], 'face_deg': -90}
        g = type('Flat', (), {'at': staticmethod(lambda x, y: 0.0)})
        even, _ = S3.char_track(c, self.info, g, dur, head)
        ck = [[0.0, 'idle'], [round(t0, 3), 'lurch'], [round(t1, 3), 'idle']]
        cache = {}
        own = S3.by_clips(even, c, ck, {'lurch': 'lurch', 'idle': 'idle'}, lambda n: S3.clip_gait(self.tmp, self.info, n, cache), g, dur, head, FPS)
        self.assertNotEqual(own, even)
        self.assertAlmostEqual(own[-1][1][0], far, places=3, msg='it still ends where the script says')
        self.assertAlmostEqual(own[-1][0], round(t1, 3), places=3, msg='and when')
        mid = (t0 + 0.25 * (t1 - t0), t0 + 0.75 * (t1 - t0))          # away from the ease in and out
        a, b = self.slide(even, 'lurch', *mid), self.slide(own, 'lurch', *mid)
        # what is left is the 7% by which the script's distance and the clip's own travel differ, as with any walk
        self.assertLess(b, 0.3 * a, f'what rests on the floor slides {b:.2f} m, against {a:.2f} m at an even speed')
        walk = S3.by_clips(even, c, [[0.0, 'idle'], [round(t0, 3), 'walk'], [round(t1, 3), 'idle']], {'walk': 'walk'},
                           lambda n: S3.clip_gait(self.tmp, self.info, n, cache), g, dur, head, FPS)
        self.assertEqual(walk, even, 'a walk keeps its even path')


if __name__ == '__main__':
    unittest.main()
