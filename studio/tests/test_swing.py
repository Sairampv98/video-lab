"""Cloud batch 3: the list of bone chains that may swing (tools/swing.py).

Skeletons built in the test with sheet3d's bone names (spine_1.., neck_1.., arm_1_l.., leg_1_l.., index_1_l..):
- a body with a tail (tail_1 .. tail_4) gets one entry, tail_1 to tail_4;
- a plain person gets none, and nothing in its extras;
- running it twice gives the same file, byte for byte;
- wings swing only at their outer half, ears and tentacles whole; a gap in the tree splits a chain, one bone is no chain.

Run: <venv python> -m unittest tests.test_swing
"""
import subprocess as sp, sys, tempfile, unittest
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
import rig_clips as rc  # noqa: E402
import swing as SW  # noqa: E402


def skeleton(*more):
    """a person's bones as sheet3d names them, plus more chains: (name, parent, count)"""
    chains = [('spine', None, 3), ('neck', 'spine_3', 2), ('head', 'neck_2', 2)]
    for s in ('l', 'r'):
        chains += [(f'clavicle_{s}', 'spine_3', 2), (f'arm_{s}', f'clavicle_{s}_2', 3), (f'leg_{s}', 'spine_1', 4)]
        chains += [(f'{f}_{s}', f'arm_{s}_3', 3) for f in ('thumb', 'index', 'middle', 'ring', 'pinky')]
    chains += list(more)
    nodes, at = [], {}
    for name, parent, count in chains:
        for k in range(1, count + 1):
            at[f'{name}_{k}'] = len(nodes)
            nodes.append({'name': f'{name}_{k}', 'translation': [0, 0.1, 0], 'children': []})
            up = parent if k == 1 else f'{name}_{k - 1}'
            if up:
                nodes[at[up]]['children'].append(len(nodes) - 1)
    return {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': nodes}


class T(unittest.TestCase):
    def test_a_body_with_a_tail_gets_one_entry(self):
        doc = skeleton(('tail', 'spine_1', 4))
        self.assertEqual(SW.mark(doc), [{'first': 'tail_1', 'last': 'tail_4', 'stiffness': 0.5}])
        self.assertEqual(doc['extras']['swing'], [{'first': 'tail_1', 'last': 'tail_4', 'stiffness': 0.5}])

    def test_a_plain_person_gets_none(self):
        doc = skeleton()
        self.assertEqual(SW.mark(doc), [])
        self.assertNotIn('extras', doc)

    def test_running_twice_changes_nothing(self):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / 'm.glb'
            doc = skeleton(('tail', 'spine_1', 4))
            doc['extras'] = {'clips': {'lengths_s': {'walk': 1.0}}, 'swing': [{'first': 'old', 'last': 'old', 'stiffness': 0}]}
            rc.write_glb(f, doc, bytearray())
            run = lambda: sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'swing.py'), str(f)], capture_output=True, text=True)
            r = run(); self.assertEqual(r.returncode, 0, r.stderr)
            once = f.read_bytes()
            r = run(); self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(f.read_bytes(), once)
            d, _ = rc.read_glb(f)
        self.assertEqual(d['extras']['clips'], {'lengths_s': {'walk': 1.0}}, 'the other extras stay')
        self.assertEqual(d['extras']['swing'], [{'first': 'tail_1', 'last': 'tail_4', 'stiffness': 0.5}], 'the old list is replaced')

    def test_wing_tips_ears_and_tentacles(self):
        doc = skeleton(('wing_l', 'spine_2', 5), ('wing_r', 'spine_2', 5), ('ear_l', 'head_1', 3), ('tentacle_1', 'spine_1', 6), ('ear_r', 'head_1', 1))
        got = {e['first']: (e['last'], e['stiffness']) for e in SW.mark(doc)}
        self.assertEqual(got, {'wing_l_3': ('wing_l_5', 0.7), 'wing_r_3': ('wing_r_5', 0.7), 'ear_l_1': ('ear_l_3', 0.6),
                               'tentacle_1_1': ('tentacle_1_6', 0.3)}, 'one bone (ear_r) is no chain; no leg, arm, spine or finger')

    def test_a_gap_in_the_tree_ends_the_chain(self):
        doc = skeleton(('tail', 'spine_1', 6))
        i = next(k for k, n in enumerate(doc['nodes']) if n['name'] == 'tail_3')
        j = next(k for k, n in enumerate(doc['nodes']) if n['name'] == 'tail_4')
        doc['nodes'][i]['children'].remove(j)            # tail_4 .. tail_6 hang from nothing now
        self.assertEqual(SW.swing_list(doc), [{'first': 'tail_1', 'last': 'tail_3', 'stiffness': 0.5},
                                              {'first': 'tail_4', 'last': 'tail_6', 'stiffness': 0.5}])


if __name__ == '__main__':
    unittest.main(verbosity=2)
