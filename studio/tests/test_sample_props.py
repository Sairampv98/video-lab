"""Cloud batches 6 to 8: sample props in studio/samples/props/KIND/ (one sculta script and one small picture each).

Each script is built with sculta as a set piece is (script3d.sculta_glb). For every kind:
- the parts are the ones named, and each part is one piece (its triangles all hang together);
- it stands on the ground: its lowest point is at 0;
- its height is the one the script's first line gives, in metres;
- the picture is there and small.
Set one (batch 6): a sword, a hammer, a potion bottle, a stool. Set two (batch 7): a lantern (gadget), a crowned orb
(artifact), a round shield, a key (collectable). Set three (batch 8), with joint notes in KIND.joints.json: a cart
with two wheels, a door in its frame, a water wheel (machinery). Their notes are added with tools/joints.py: nothing
moves at rest, `check` finds no fault, a wheel turns about its own axle and the door swings about its hinge. Needs sculta (sheet3d/bin/<os>/); skipped without it.

Run: <venv python> -m unittest tests.test_sample_props
"""
import json, sys, tempfile, unittest
from pathlib import Path

import numpy as np

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
import joints as J  # noqa: E402
import rig_clips as rc  # noqa: E402
import script3d as S  # noqa: E402

PROPS = STUDIO / 'samples' / 'props'
# kind: (height in metres, the parts)
KINDS = {
    'sword': (1.006, ['blade', 'guard', 'grip', 'pommel']),
    'hammer': (0.337, ['handle', 'head']),
    'potion_bottle': (0.16, ['glass', 'potion', 'cork']),
    'stool': (0.45, ['seat', 'leg_1', 'leg_2', 'leg_3']),
    'lantern': (0.298, ['base', 'glass', 'roof', 'handle']),
    'crowned_orb': (0.181, ['orb', 'bands', 'cross']),
    'round_shield': (0.63, ['board', 'rim', 'boss']),
    'key': (0.012, ['bow', 'shaft', 'bit']),
    'cart': (0.70, ['body', 'wheel_l', 'wheel_r']),
    'door': (2.20, ['frame', 'door']),
    'water_wheel': (1.904, ['wheel', 'stand']),
}


def pieces(v, tri):
    """how many pieces a mesh is in: triangles that share a corner (by place, as seams split points) hang together"""
    _, key = np.unique(np.round(v, 6), axis=0, return_inverse=True)
    key = key.ravel()
    up = list(range(key.max() + 1))

    def top(a):
        while up[a] != a:
            up[a] = up[up[a]]
            a = up[a]
        return a
    for a, b, c in key[tri]:
        for x, y in ((a, b), (b, c)):
            rx, ry = top(x), top(y)
            if rx != ry:
                up[rx] = ry
    return len({top(k) for k in set(key[tri].ravel())})


def built(kind, td, doc=None, binc=None):
    if doc is None:
        glb = Path(td) / f'{kind}.glb'
        S.sculta_glb((PROPS / kind / f'{kind}.sculta').read_text(encoding='utf-8'), glb, Path(td) / 'work')
        doc, binc = rc.read_glb(glb)
    parts = {}
    for n in doc['nodes']:
        if 'mesh' not in n:
            continue
        w = J.world(doc, doc['nodes'].index(n))
        vs, ts, off = [], [], 0
        for p in doc['meshes'][n['mesh']]['primitives']:
            v = np.asarray(rc.accessor(doc, binc, p['attributes']['POSITION']), float)
            t = np.asarray(rc.accessor(doc, binc, p['indices']), int).reshape(-1, 3)
            vs.append((w @ np.c_[v, np.ones(len(v))].T).T[:, :3]); ts.append(t + off); off += len(v)
        parts[n['name']] = (np.vstack(vs), np.vstack(ts))
    return parts


@unittest.skipUnless((S.BIN / f'sculta{S.EXE}').exists(), 'sculta is not in sheet3d/bin')
class T(unittest.TestCase):
    def test_each_prop_builds_stands_and_has_its_size(self):
        for kind, (height, names) in KINDS.items():
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as td:
                parts = built(kind, td)
                self.assertEqual(sorted(parts), sorted(names))
                for name, (v, t) in parts.items():
                    self.assertEqual(pieces(v, t), 1, f'{kind}: {name} is in more than one piece')
                pts = np.vstack([v for v, _ in parts.values()])
                self.assertAlmostEqual(pts[:, 1].min(), 0.0, places=4, msg=f'{kind} does not stand on the ground')
                self.assertAlmostEqual(pts[:, 1].max(), height, delta=0.005, msg=f'{kind} height')
                first = (PROPS / kind / f'{kind}.sculta').read_text(encoding='utf-8').splitlines()[0]
                self.assertTrue(first.startswith('#'), f'{kind}: the first line says what it is and how big')
                pic = PROPS / kind / f'{kind}.png'
                self.assertTrue(pic.exists() and pic.stat().st_size < 60_000, f'{kind}: a small picture')

    def test_set_three_moves_on_its_joint_notes(self):
        for kind, moving in (('cart', ['wheel_l', 'wheel_r']), ('door', ['door']), ('water_wheel', ['wheel'])):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as td:
                glb = Path(td) / f'{kind}.glb'
                S.sculta_glb((PROPS / kind / f'{kind}.sculta').read_text(encoding='utf-8'), glb, Path(td) / 'work')
                doc, binc = rc.read_glb(glb)
                rest = built(kind, td, doc, binc)
                notes = json.loads((PROPS / kind / f'{kind}.joints.json').read_text(encoding='utf-8'))
                for n in notes:
                    J.from_note(doc, binc, n)
                self.assertEqual(J.check(doc), [])
                self.assertEqual(sorted(p for p, _ in J.notes(doc)), sorted(moving))
                now = built(kind, td, doc, binc)
                for name in rest:
                    np.testing.assert_allclose(now[name][0], rest[name][0], atol=1e-5, err_msg=f'{kind}: {name} moved at rest')
                for n in notes:
                    pivot = np.array(n['pivot'], float)
                    v0 = now[n['part']][0]
                    turned = built(kind, td, J.turn(doc, n['part'], 90), binc)[n['part']][0]
                    # every point keeps its distance from the axis through the pivot, and the part does move
                    axis = np.array(n['axis'], float) / np.linalg.norm(n['axis'])
                    off = lambda v: np.linalg.norm(np.cross(v - pivot, axis), axis=1)
                    np.testing.assert_allclose(off(turned), off(v0), atol=1e-5)
                    self.assertGreater(np.abs(turned - v0).max(), 0.1)
                    if kind == 'door':      # opened a quarter turn, the door stands across the doorway, out of the frame
                        self.assertAlmostEqual(turned[:, 2].min(), -0.88, delta=0.01)
                        self.assertLess(turned[:, 0].max(), -0.44 + 0.08)
                    else:                   # a wheel turned a quarter turn still touches the ground (or hangs as high)
                        self.assertAlmostEqual(turned[:, 1].min(), v0[:, 1].min(), delta=0.02)

    def test_one_piece_is_counted_right(self):
        v = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [5, 5, 5], [6, 5, 5], [5, 6, 5]], float)
        self.assertEqual(pieces(v, np.array([[0, 1, 2], [3, 4, 5]])), 2)
        self.assertEqual(pieces(v[:3], np.array([[0, 1, 2]])), 1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
