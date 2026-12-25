"""Cloud batch 2: joint notes for props with moving parts (tools/joints.py).

A chest made in the test: a body 1 m wide (x), 0.6 m deep (z) and 0.5 m high, a lid 0.1 m thick on top of it, modelled
with its origin at the floor, and a latch on the lid's front. The lid is hinged along its back top edge:
- after `add`, the lid's origin is on the hinge and nothing has moved: the points of body, lid and latch are where they were;
- turned by its upper limit (110 degrees about -x), the front top edge of the lid is where the arithmetic says;
- a slide moves the part along its axis by metres;
- `check` writes a plain sentence for a wrong kind, limits the wrong way round and a parent that isn't there;
- the command line adds, lists and checks.

Run: <venv python> -m unittest tests.test_joints
"""
import math, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
import joints as J  # noqa: E402
import rig_clips as rc  # noqa: E402

HINGE = (0.0, 0.5, -0.3)          # the back top edge of the body, in the middle


def box(doc, binc, lo, hi):
    """a mesh of the eight corners of a box (enough for points; the faces don't matter here)"""
    v = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], float)
    a = rc.add_accessor(doc, binc, v, 'VEC3')
    doc['accessors'][a].update(min=v.min(0).tolist(), max=v.max(0).tolist())
    doc.setdefault('meshes', []).append({'primitives': [{'attributes': {'POSITION': a}}]})
    return len(doc['meshes']) - 1


def chest():
    doc, binc = {'asset': {'version': '2.0'}, 'scene': 0, 'nodes': []}, bytearray()
    body = box(doc, binc, (-.5, 0, -.3), (.5, .5, .3))
    lid = box(doc, binc, (-.5, .5, -.3), (.5, .6, .3))
    latch = box(doc, binc, (-.05, -.04, 0), (.05, 0, .02))
    doc['nodes'] = [{'name': 'body', 'mesh': body, 'children': [1]},
                    {'name': 'lid', 'mesh': lid, 'children': [2]},
                    {'name': 'latch', 'mesh': latch, 'translation': [0, .6, .3]}]
    doc['scenes'] = [{'nodes': [0]}]
    return doc, binc


def points(doc, binc, name):
    i = next(k for k, n in enumerate(doc['nodes']) if n['name'] == name)
    v = np.asarray(rc.accessor(doc, binc, doc['meshes'][doc['nodes'][i]['mesh']]['primitives'][0]['attributes']['POSITION']), float)
    w = J.world(doc, i)
    return (w @ np.c_[v, np.ones(len(v))].T).T[:, :3]


class T(unittest.TestCase):
    def test_nothing_moves_at_rest(self):
        doc, binc = chest()
        before = {n: points(doc, binc, n) for n in ('body', 'lid', 'latch')}
        note = J.add(doc, binc, 'lid', HINGE, 'hinge', (-1, 0, 0), (0, 110), 2.0)
        self.assertEqual(note, {'kind': 'hinge', 'axis': [-1.0, 0.0, 0.0], 'mass_kg': 2.0, 'parent': 'body', 'limits': [0.0, 110.0]})
        lid = doc['nodes'][1]
        self.assertEqual(lid['extras']['joint'], note)
        np.testing.assert_allclose(J.world(doc, 1)[:3, 3], HINGE, atol=1e-6, err_msg='the origin is on the hinge')
        for n, v in before.items():
            np.testing.assert_allclose(points(doc, binc, n), v, atol=1e-6, err_msg=f'{n} moved')
        self.assertEqual(J.check(doc), [])
        # a second add on the same pivot moves nothing more
        J.add(doc, binc, 'lid', HINGE, 'hinge', (-1, 0, 0), (0, 110), 2.0)
        np.testing.assert_allclose(points(doc, binc, 'lid'), before['lid'], atol=1e-6)

    def test_the_lid_opens_by_its_limit_where_the_arithmetic_says(self):
        doc, binc = chest()
        J.add(doc, binc, 'lid', HINGE, 'hinge', (-1, 0, 0), (0, 110), 2.0)
        opened = J.turn(doc, 'lid', 110)
        front = points(opened, binc, 'lid')
        # the front top edge starts 0.6 m in front of the hinge and 0.1 m above it; turning up and back by 110 degrees:
        a = math.radians(110)
        up, back = 0.1 * math.cos(a) + 0.6 * math.sin(a), 0.6 * math.cos(a) - 0.1 * math.sin(a)
        want = np.array([HINGE[1] + up, HINGE[2] + back])
        rest = points(doc, binc, 'lid')
        corner = np.argmax(rest[:, 1] * 10 + rest[:, 2])           # the point highest and furthest to the front
        np.testing.assert_allclose(front[corner, 1:], want, atol=1e-6)
        self.assertGreater(front[:, 1].max(), 1.0, 'the open lid stands above the chest')
        # the latch goes with the lid, the body stays
        np.testing.assert_allclose(points(opened, binc, 'body'), points(doc, binc, 'body'), atol=1e-9)
        self.assertGreater(points(opened, binc, 'latch')[:, 1].min(), 0.9)

    def test_a_drawer_slides_by_metres(self):
        doc, binc = chest()
        J.add(doc, binc, 'lid', (0, .5, .3), 'slide', (0, 0, 2), (0, .4), 1.0)
        moved = points(J.turn(doc, 'lid', .25), binc, 'lid') - points(doc, binc, 'lid')
        np.testing.assert_allclose(moved, np.tile([0, 0, .25], (8, 1)), atol=1e-6)

    def test_check_says_what_is_wrong(self):
        doc, binc = chest()
        J.add(doc, binc, 'lid', HINGE, 'hinge', (-1, 0, 0), (0, 110), 2.0)
        j = doc['nodes'][1]['extras']['joint']
        j.update(kind='door')
        self.assertIn('none of hinge, slide, ball, fixed', ' '.join(J.check(doc)))
        j.update(kind='hinge', limits=[110, 0])
        self.assertIn('the wrong way round', ' '.join(J.check(doc)))
        j.update(limits=[0, 110], parent='frame')
        self.assertIn('there is no node of that name', ' '.join(J.check(doc)))
        j.update(parent='body', kind='slide', limits=None)
        self.assertIn('without limits', ' '.join(J.check(doc)))

    def test_a_wheel_turns_freely(self):
        doc, binc = chest()
        J.add(doc, binc, 'lid', HINGE, 'hinge', (1, 0, 0), None, 3.0, free=True)
        self.assertEqual(J.check(doc), [])
        doc['nodes'][1]['extras']['joint']['limits'] = [0, 90]
        self.assertIn('without limits', ' '.join(J.check(doc)))

    def test_the_command_line(self):
        doc, binc = chest()
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / 'chest.glb'
            rc.write_glb(f, doc, binc)
            run = lambda *a: sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'joints.py'), *a], capture_output=True, text=True)
            r = run('add', str(f), '--part', 'lid', '--pivot', '0,0.5,-0.3', '--kind', 'hinge', '--axis=-1,0,0', '--limits', '0,110', '--mass', '2')
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("'parent': 'body'", run('list', str(f)).stdout)
            self.assertEqual(run('check', str(f)).returncode, 0)
            d2, b2 = rc.read_glb(f)
            np.testing.assert_allclose(points(d2, b2, 'lid'), points(doc, binc, 'lid'), atol=1e-6)
            d2['nodes'][1]['extras']['joint']['limits'] = [110, 0]
            rc.write_glb(f, d2, b2)
            r = run('check', str(f))
            self.assertEqual(r.returncode, 1)
            self.assertIn('the wrong way round', r.stdout)


if __name__ == '__main__':
    unittest.main(verbosity=2)
