"""Batch 69: anim3d, step 1 (tools/anim3d.py): the check of bones and weights, --fix, and the foot rule.

A small skinned figure is made here with our joint names (spine_1, leg_1_l, leg_2_l, leg_3_l, toe_l ...): a box for the
body and a box for each thigh, shin and foot, each weighted to its own bone. Its clip "step" stands for recorded motion:
the body goes forward 6 cm while the feet stay on the floor without bending a knee, so both feet slide 6 cm; then the
body rises and the feet lift. Its clip "walk" has the same motion but carries one of our clip names (rig_clips.py).
Then:
- the check finds nothing wrong on the figure, and finds in plain words: a name we don't know, points without weight,
  more than four weights, a size in centimetres, a face toward +Z, a model without bones; --fix mends the weights, the size
  and the facing, and the check finds them gone;
- the foot rule holds the standing foot: it slides far less than as recorded, the leg never reaches further than 0.995
  of its length, the foot does not jump when it lets go, and the knees bend;
- our own clip "walk" stays as it was, sample by sample;
- bones, weights, names, clips and size stay;
- on a ground with a step 20 cm down under the right foot, only the left foot stands: the height is counted from the
  ground under each foot."""
import shutil, sys, tempfile, unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools'))
import anim3d as A  # noqa: E402
import rig_clips as RC  # noqa: E402
from layers import acc_read, acc_add, read_glb, write_glb  # noqa: E402

BOX_TRIS = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6],
                     [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])


def box_around(points, margin, floor=None):
    p = np.asarray(points, float)
    lo, hi = p.min(0) - margin, p.max(0) + margin
    if floor is not None:
        lo[1] = floor
    c = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], np.float32)
    return c, BOX_TRIS


def make_figure(path, variant=None):
    """variant: None, 'unknown', 'noweight', 'many', 'cm', 'facing_z', 'nobones'"""
    doc = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [], 'meshes': [], 'accessors': [],
           'bufferViews': [], 'buffers': [{'byteLength': 0}]}
    binc = bytearray()
    toe = (0.0, -0.05, 0.12) if variant == 'facing_z' else (0.12, -0.05, 0.0)
    # name, parent, translation from the parent
    bones = [('spine_1', None, (0, 0.95, 0)), ('spine_2', 'spine_1', (0, 0.45, 0))]
    for s, z in (('l', 0.1), ('r', -0.1)):
        bones += [(f'leg_1_{s}', 'spine_1', (0, -0.05, z)), (f'leg_2_{s}', f'leg_1_{s}', (0.03 if variant == 'facing_z' else 0.08, -0.4, 0)),
                  (f'leg_3_{s}', f'leg_2_{s}', (-0.03 if variant == 'facing_z' else -0.08, -0.42, 0)), (f'toe_{s}', f'leg_3_{s}', toe)]
    if variant == 'facing_z':          # knees forward along +Z as well
        bones = [(n, p, (t[2], t[1], t[0]) if n.startswith(('leg_2', 'leg_3')) else t) for n, p, t in bones]
    names = [b[0] for b in bones]
    world = {}
    for n, p, t in bones:
        world[n] = np.asarray(t, float) + (world[p] if p else 0)
    J = {n: k for k, n in enumerate(names)}
    parts = [('torso', [(0, 0.85, 0), (0, 1.5, 0)], (0.1, 0.0, 0.18), 'spine_1', None)]
    for s in 'lr':
        parts += [(f'thigh_{s}', [world[f'leg_1_{s}'], world[f'leg_2_{s}']], 0.06, f'leg_1_{s}', None),
                  (f'shin_{s}', [world[f'leg_2_{s}'], world[f'leg_3_{s}']], 0.06, f'leg_2_{s}', None),
                  (f'foot_{s}', [world[f'leg_3_{s}'], world[f'toe_{s}']], 0.05, f'leg_3_{s}', 0.0)]
    prims = []
    for pname, pts, margin, bone, floor in parts:
        pos, tris = box_around(pts, np.asarray(margin, float), floor)
        a = {'POSITION': acc_add(doc, binc, pos, 'VEC3')}
        j = np.zeros((8, 4), np.uint8)
        w = np.zeros((8, 4), np.float32)
        j[:, 0], w[:, 0] = J[bone], 1
        if variant == 'noweight' and pname == 'thigh_l':
            w[:4] = 0
        if variant == 'many' and pname == 'torso':
            j[:] = [J['spine_1'], J['spine_2'], J['leg_1_l'], J['leg_1_r']]
            w[:] = [0.3, 0.2, 0.15, 0.05]
            a['JOINTS_1'] = acc_add(doc, binc, np.tile(np.array([[J['leg_2_l'], J['leg_2_r'], 0, 0]], np.uint8), (8, 1)), 'VEC4', 5121)
            a['WEIGHTS_1'] = acc_add(doc, binc, np.tile(np.array([[0.2, 0.05, 0, 0]], np.float32), (8, 1)), 'VEC4')
        if variant != 'nobones':
            a['JOINTS_0'] = acc_add(doc, binc, j, 'VEC4', 5121)
            a['WEIGHTS_0'] = acc_add(doc, binc, w, 'VEC4')
        prims.append({'attributes': a, 'indices': acc_add(doc, binc, tris.astype(np.uint32).reshape(-1, 1), 'SCALAR', 5125)})
    doc['meshes'] = [{'name': 'body', 'primitives': prims}]
    nodes = [{'name': 'figure', 'children': [1]}, {'name': 'body', 'mesh': 0}]
    if variant != 'nobones':
        nodes[0]['children'].append(2)
        nodes[1]['skin'] = 0
        for n, p, t in bones:
            nodes.append({'name': 'Bone.007' if variant == 'unknown' and n == 'spine_2' else n, 'translation': list(map(float, t))})
        for k, (n, p, t) in enumerate(bones):
            if p:
                nodes[2 + J[p]].setdefault('children', []).append(2 + k)
        ibm = np.tile(np.eye(4, dtype=np.float32), (len(bones), 1, 1))
        for k, n in enumerate(names):
            ibm[k][3, :3] = -world[n]          # column-major: the translation is the last row here
        doc['skins'] = [{'joints': list(range(2, 2 + len(bones))), 'skeleton': 2,
                         'inverseBindMatrices': acc_add(doc, binc, ibm.reshape(-1, 16), 'MAT4')}]
        # "step": recorded motion. 0 to 0.6 s the body goes 6 cm forward, the legs stiff, so the feet slide; then it rises 8 cm
        sp = 2 + J['spine_1']
        hip = world['spine_1']
        tt = np.array([0, 0.6, 0.75, 1.2], np.float32)
        tr = np.array([hip, hip + (0.06, 0, 0), hip + (0.06, 0.08, 0), hip + (0.06, 0.08, 0)], np.float32)
        doc['animations'] = []
        for clip in ('step', 'walk'):
            t = acc_add(doc, binc, tt.reshape(-1, 1), 'SCALAR')
            doc['accessors'][t].update(min=[0.0], max=[float(tt[-1])])
            o = acc_add(doc, binc, tr, 'VEC3')
            doc['animations'].append({'name': clip, 'samplers': [{'input': t, 'output': o, 'interpolation': 'LINEAR'}],
                                      'channels': [{'sampler': 0, 'target': {'node': sp, 'path': 'translation'}}]})
    doc['nodes'] = nodes
    write_glb(path, doc, binc)
    if variant == 'cm':
        d, b = read_glb(path)
        RC.scale(d, b, 100.0)
        write_glb(path, d, b)


def make_ground(path):
    """the floor at 0 on the left (z > 0), a step 20 cm down on the right (z < 0)"""
    doc = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0, 1]}], 'nodes': [], 'meshes': [], 'accessors': [],
           'bufferViews': [], 'buffers': [{'byteLength': 0}]}
    binc = bytearray()
    for k, (y, z0, z1) in enumerate(((0.0, 0.0, 1.0), (-0.2, -1.0, 0.0))):
        pos = np.array([[-2, y, z0], [2, y, z0], [2, y, z1], [-2, y, z1]], np.float32)
        tris = np.array([0, 1, 2, 0, 2, 3], np.uint32).reshape(-1, 1)
        doc['meshes'].append({'name': f'ground_{k}', 'primitives': [{'attributes': {'POSITION': acc_add(doc, binc, pos, 'VEC3')},
                                                                     'indices': acc_add(doc, binc, tris, 'SCALAR', 5125)}]})
        doc['nodes'].append({'name': f'ground_{k}', 'mesh': k})
    write_glb(path, doc, binc)


def quiet(*_):
    pass


class Check(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.td = Path(tempfile.mkdtemp())

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.td, ignore_errors=True)

    def figure(self, variant):
        p = self.td / f'{variant}.glb'
        make_figure(p, variant)
        return p

    def said(self, probs, words):
        return any(words in p for p in probs)

    def test_a_right_figure_has_nothing_wrong(self):
        probs, _ = A.check(self.figure(None), log=quiet)
        self.assertEqual(probs, [])

    def test_a_name_we_dont_know(self):
        probs, _ = A.check(self.figure('unknown'), log=quiet)
        self.assertTrue(self.said(probs, "names we don't know: Bone.007"), probs)

    def test_mixamo_and_mesh2motion_names_are_known(self):
        extra = A.known_names()
        for n in ('mixamorig:LeftUpLeg', 'thigh_l', 'calf_r', 'ball_l', 'index_01_l', 'root'):
            self.assertTrue(A.is_known(n, extra), n)

    def test_points_without_weight_are_found_and_mended(self):
        p = self.figure('noweight')
        probs, _ = A.check(p, log=quiet)
        self.assertTrue(self.said(probs, '4 points have no weight'), probs)
        out = self.td / 'noweight_fixed.glb'
        _, mended = A.check(p, out, log=quiet)
        self.assertTrue(any('nearest weighted point' in m for m in mended), mended)
        self.assertEqual(A.check(out, log=quiet)[0], [])

    def test_more_than_four_weights_are_found_and_mended(self):
        p = self.figure('many')
        probs, _ = A.check(p, log=quiet)
        self.assertTrue(self.said(probs, 'more than four weights'), probs)
        out = self.td / 'many_fixed.glb'
        A.check(p, out, log=quiet)
        self.assertEqual(A.check(out, log=quiet)[0], [])
        d, b = read_glb(out)
        for _, pr, _, J, W in A.skinned(d, b):
            self.assertEqual(J.shape[1], 4)
            np.testing.assert_allclose(W.sum(1), 1, atol=1e-5)
        torso = A.skinned(d, b)[0]
        self.assertEqual(sorted(torso[3][0].tolist()), [0, 1, 2, 3])       # spine_1, spine_2, leg_1_l, leg_2_l kept

    def test_centimetres_are_found_and_made_metres(self):
        p = self.figure('cm')
        probs, _ = A.check(p, log=quiet)
        self.assertTrue(self.said(probs, 'looks like centimetres'), probs)
        out = self.td / 'cm_fixed.glb'
        A.check(p, out, log=quiet)
        self.assertEqual(A.check(out, log=quiet)[0], [])
        self.assertAlmostEqual(RC.Rig(read_glb(out)[0]).height, 1.5, places=3)

    def test_facing_z_is_found_and_turned(self):
        p = self.figure('facing_z')
        probs, _ = A.check(p, log=quiet)
        self.assertTrue(self.said(probs, 'faces +Z'), probs)
        out = self.td / 'z_fixed.glb'
        A.check(p, out, log=quiet)
        self.assertEqual(A.check(out, log=quiet)[0], [])
        d, b = read_glb(out)
        rig = RC.Rig(d)
        f = rig.pos(rig.idx('toe_l')) - rig.pos(rig.idx('leg_3_l'))
        self.assertGreater(f[0], 0.1)                     # the toes now point along +X in the world

    def test_a_model_without_bones_is_reported_not_guessed(self):
        probs, _ = A.check(self.figure('nobones'), log=quiet)
        self.assertEqual(len(probs), 1)
        self.assertIn('has no bones', probs[0])


class Feet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.td = Path(tempfile.mkdtemp())
        cls.src = cls.td / 'figure.glb'
        make_figure(cls.src)
        cls.out = cls.td / 'feet.glb'
        cls.rep = A.feet(cls.src, cls.out, log=quiet)
        cls.d0, cls.b0 = read_glb(cls.src)
        cls.d1, cls.b1 = read_glb(cls.out)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.td, ignore_errors=True)

    def test_only_the_recorded_clip_is_touched(self):
        self.assertEqual(list(self.rep), ['step'])

    def test_the_standing_foot_stays_put(self):
        r = self.rep['step']
        self.assertGreater(r['stand_frames'], 30)                         # both feet, about 18 frames each
        self.assertGreater(r['slide_mm_per_frame_before'], 2.5)           # 6 cm over 0.6 s: 3.3 mm a frame
        self.assertLess(r['slide_mm_per_frame_after'], 0.2)
        self.assertEqual(r['reach_clamped_frames'], 0)

    def test_letting_go_does_not_jump(self):
        r = self.rep['step']
        # the foot is let go of 6 cm of hold over 8 frames: about 11 mm a frame at the steepest, never the whole 6 cm
        self.assertLess(r['let_go_jump_mm'], 15)
        self.assertGreater(r['let_go_jump_mm'], 0)

    def test_the_knees_bend_to_hold_the_feet(self):
        self.assertGreater(self.rep['step']['knee_change_deg'], 0.2)        # an average over the whole clip

    def test_the_foot_really_stays_in_the_written_clip(self):
        legs = A.find_legs(self.d1)
        anim = [a for a in self.d1['animations'] if a['name'] == 'step'][0]
        clip = A.Clip(self.d1, self.b1, anim)
        for leg in legs:
            toe = clip.world(leg['toe'])[:, :3, 3]
            standing = clip.times < 0.55
            self.assertLess(np.abs(toe[standing] - toe[0]).max(), 0.002, leg['side'])

    def test_our_own_clip_stays_as_it_was(self):
        a0 = [a for a in self.d0['animations'] if a['name'] == 'walk'][0]
        a1 = [a for a in self.d1['animations'] if a['name'] == 'walk'][0]
        self.assertEqual(len(a0['channels']), len(a1['channels']))
        for c0, c1 in zip(a0['channels'], a1['channels']):
            self.assertEqual(c0['target'], c1['target'])
            for k in ('input', 'output'):
                np.testing.assert_array_equal(acc_read(self.d0, self.b0, a0['samplers'][c0['sampler']][k]),
                                              acc_read(self.d1, self.b1, a1['samplers'][c1['sampler']][k]))

    def test_bones_weights_names_clips_and_size_stay(self):
        d0, b0, d1, b1 = self.d0, self.b0, self.d1, self.b1
        self.assertEqual([n.get('name') for n in d0['nodes']], [n.get('name') for n in d1['nodes']])
        self.assertEqual(d0['skins'][0]['joints'], d1['skins'][0]['joints'])
        np.testing.assert_array_equal(acc_read(d0, b0, d0['skins'][0]['inverseBindMatrices']),
                                      acc_read(d1, b1, d1['skins'][0]['inverseBindMatrices']))
        for (_, _, p0, j0, w0), (_, _, p1, j1, w1) in zip(A.skinned(d0, b0), A.skinned(d1, b1)):
            np.testing.assert_array_equal(p0, p1)
            np.testing.assert_array_equal(j0, j1)
            np.testing.assert_array_equal(w0, w1)
        self.assertEqual([a['name'] for a in d0['animations']], [a['name'] for a in d1['animations']])
        self.assertAlmostEqual(RC.Rig(d0).height, RC.Rig(d1).height, places=6)
        self.assertIn('step', d1['extras']['anim3d']['feet']['clips'])

    def test_the_ground_under_each_foot_counts(self):
        ground = self.td / 'ground.glb'
        make_ground(ground)
        rep = A.feet(self.src, self.td / 'feet_step.glb', ground=ground, log=quiet)
        # the right foot is 20 cm above the lower step under it: it does not stand, the left still does
        self.assertEqual(rep['step']['stand_frames'] * 2, self.rep['step']['stand_frames'])
        self.assertLess(rep['step']['slide_mm_per_frame_after'], 0.2)


if __name__ == '__main__':
    unittest.main()
