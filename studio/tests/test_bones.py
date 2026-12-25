"""bones.py: add, move, reweight, remove and rename joints of a skinned GLB from a bones.v1 spec; rig_clips.py then
moves the new face joints and the fingers.

Built on a small skinned model made here (a column of vertices with a spine, neck, head and one hand with fingers), so
it needs no sheet3d build. Checks: the rest pose stays put after every edit (inverse bind matrices match the joints);
weights stay normalised; a jaw takes only the mesh in its region; mirror makes the other side; move keeps children
where they were; remove hands the mesh to the parent and renumbers; the face joints and fingers get clips.
"""
import json
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools'))
import bones as B          # noqa: E402
import rig_clips as R      # noqa: E402

PY = sys.executable
TOOL = STUDIO / 'tools' / 'bones.py'

JOINTS = [  # name, parent, world position
    ('spine_1', None, (0, 0.9, 0)), ('spine_2', 'spine_1', (0, 1.2, 0)), ('neck', 'spine_2', (0, 1.45, 0)),
    ('head', 'neck', (0, 1.6, 0)), ('leg_1_l', 'spine_1', (0, 0.9, -0.1)), ('leg_2_l', 'leg_1_l', (0, 0.08, -0.1)),
    ('leg_1_r', 'spine_1', (0, 0.9, 0.1)), ('leg_2_r', 'leg_1_r', (0, 0.08, 0.1)),
    ('arm_1_l', 'spine_2', (0, 1.4, -0.2)), ('hand_l', 'arm_1_l', (0, 1.0, -0.3)),
    ('index_1_l', 'hand_l', (0.02, 0.92, -0.32)), ('index_2_l', 'index_1_l', (0.02, 0.88, -0.33)), ('index_3_l', 'index_2_l', (0.02, 0.85, -0.335)),
    ('pinky_1_l', 'hand_l', (-0.02, 0.93, -0.32)), ('pinky_2_l', 'pinky_1_l', (-0.02, 0.9, -0.33)), ('pinky_3_l', 'pinky_2_l', (-0.02, 0.88, -0.335)),
    ('thumb_1_l', 'hand_l', (0.02, 0.98, -0.29)), ('thumb_2_l', 'thumb_1_l', (0.03, 0.95, -0.28)), ('thumb_3_l', 'thumb_2_l', (0.035, 0.93, -0.275)),
]


def make_model(path):
    """a column of points from the floor to 1.8 m, each skinned to the nearest joint below it on the spine"""
    ys = np.linspace(0.0, 1.8, 37)
    pts, jts = [], []
    names = [j[0] for j in JOINTS]
    for y in ys:
        for x in (-0.1, 0.0, 0.1):
            for z in (-0.08, 0.0, 0.08):
                pts.append((x, y, z))
                spine = 'head' if y >= 1.6 else 'neck' if y >= 1.45 else 'spine_2' if y >= 1.2 else 'spine_1'
                jts.append(names.index(spine))
    pts = np.array(pts, np.float32)
    J = np.zeros((len(pts), 4), np.uint16); J[:, 0] = jts
    W = np.zeros((len(pts), 4), np.float32); W[:, 0] = 1
    tri = np.array([(i, i + 1, i + 3) for i in range(0, len(pts) - 4, 3)], np.uint32)
    doc = {'asset': {'version': '2.0'}, 'scene': 0, 'nodes': [], 'meshes': [], 'accessors': [], 'bufferViews': [], 'skins': []}
    binc = bytearray()
    for i, (n, par, at) in enumerate(JOINTS):
        p = np.array(at) - (np.array(JOINTS[names.index(par)][2]) if par else 0)
        doc['nodes'].append({'name': n, 'translation': [float(v) for v in p]})
    for i, (n, par, at) in enumerate(JOINTS):
        if par:
            doc['nodes'][names.index(par)].setdefault('children', []).append(i)
    ibm = np.array([np.linalg.inv(np.block([[np.eye(3), np.array(at)[:, None]], [np.zeros((1, 3)), np.ones((1, 1))]])).T.reshape(16)
                    for _, _, at in JOINTS], np.float32)
    a_pos = B.add_acc(doc, binc, pts, 'VEC3')
    doc['accessors'][a_pos]['min'] = pts.min(0).tolist(); doc['accessors'][a_pos]['max'] = pts.max(0).tolist()
    prim = {'attributes': {'POSITION': a_pos, 'JOINTS_0': B.add_acc(doc, binc, J, 'VEC4', 5123),
                           'WEIGHTS_0': B.add_acc(doc, binc, W, 'VEC4')},
            'indices': B.add_acc(doc, binc, tri.reshape(-1, 1), 'SCALAR', 5125)}
    doc['accessors'][prim['indices']]['type'] = 'SCALAR'
    doc['meshes'].append({'primitives': [prim]})
    doc['skins'].append({'joints': list(range(len(JOINTS))), 'inverseBindMatrices': B.add_acc(doc, binc, ibm, 'MAT4')})
    doc['nodes'].append({'name': 'body', 'mesh': 0, 'skin': 0})
    doc['scenes'] = [{'nodes': [0, len(doc['nodes']) - 1]}]
    R.write_glb(path, doc, binc)


def rest_error(path):
    m = B.Model(path)
    return max(float(np.abs(p - q).max()) for p, q in zip(B.posed(m, {}), m.P))


class Bones(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.src = cls.tmp / 'man.glb'
        make_model(cls.src)

    def run_tool(self, *args):
        r = sp.run([PY, '-I', TOOL, *map(str, args)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def spec(self, name, ops):
        p = self.tmp / f'{name}.json'
        p.write_text(json.dumps({'format': 'bones.v1', 'ops': ops}))
        return p

    def test_eyes_are_looked_for_on_the_face_not_at_a_band_under_the_chin(self):
        """sheet3d starts the head bone at the chin, close above the neck joint; a black choker there is darker than eyes"""
        y, z = np.meshgrid(np.linspace(1.3, 1.8, 251), np.linspace(-0.1, 0.1, 101), indexing='ij')
        x = 0.1 - 2 * z ** 2
        c = np.ones((*y.shape, 4), np.float32); c[..., :3] = (0.8, 0.6, 0.5)
        c[(abs(y - 1.68) < 0.006) & (abs(abs(z) - 0.033) < 0.012), :3] = 0.35                     # the eyes
        c[(abs(y - 1.553) < 0.006) & (abs(z) > 0.01), :3] = 0.02                                  # the band
        i = np.arange(y.size).reshape(y.shape); a, b, d, e = i[:-1, :-1], i[1:, :-1], i[:-1, 1:], i[1:, 1:]
        tri = np.concatenate([np.stack([a, b, d], -1).reshape(-1, 3), np.stack([b, e, d], -1).reshape(-1, 3)]).astype(np.uint32)
        doc, binc = R.read_glb(self.src); binc = bytearray(binc)
        J = np.zeros((y.size, 4), np.uint16); W = np.zeros((y.size, 4), np.float32); W[:, 0] = 1
        J[:, 0] = [n[0] for n in JOINTS].index('head')
        doc['meshes'][0]['primitives'] = [{'attributes': {
            'POSITION': B.add_acc(doc, binc, np.stack([x, y, z], -1).reshape(-1, 3).astype(np.float32), 'VEC3'),
            'COLOR_0': B.add_acc(doc, binc, c.reshape(-1, 4), 'VEC4'),
            'JOINTS_0': B.add_acc(doc, binc, J, 'VEC4', 5123), 'WEIGHTS_0': B.add_acc(doc, binc, W, 'VEC4')},
            'indices': B.add_acc(doc, binc, tri.reshape(-1, 1), 'SCALAR', 5125)}]
        out = self.tmp / 'plate.glb'; R.write_glb(out, doc, binc)
        m = B.Model(out)
        m.move_joint(m.need('neck'), np.array([0, 1.53, 0])); m.move_joint(m.need('head'), np.array([0, 1.565, 0]))
        face, _ = B.find_face(m)
        self.assertAlmostEqual(face['eye_y'], 1.68, delta=0.01)
        self.assertAlmostEqual(abs(face['eyes'][0]['at'][2]), 0.033, delta=0.01)

    def test_add_jaw_and_mirrored_eyes(self):
        sp_ = self.spec('face', [
            {'op': 'add', 'name': 'jaw', 'parent': 'head', 'at': [0, 1.65, 0], 'face': {'kind': 'jaw', 'open_deg': 10},
             'region': {'shape': 'box', 'min': [0.05, 1.6, -0.1], 'max': [0.2, 1.65, 0.1]}, 'soft': 0.0, 'take_from': ['head']},
            {'op': 'add', 'name': 'eye_l', 'parent': 'head', 'at': [0.1, 1.72, -0.08], 'mirror': True, 'face': {'kind': 'eye'},
             'region': {'shape': 'sphere', 'center': [0.1, 1.75, -0.08], 'radius': 0.03}, 'soft': 0.0, 'take_from': ['head']}])
        out = self.tmp / 'face.glb'
        self.run_tool('apply', self.src, sp_, '--out', out)
        m = B.Model(out)
        self.assertEqual(m.names()[-3:], ['jaw', 'eye_l', 'eye_r'])
        self.assertAlmostEqual(float(m.pos(m.need('eye_r'))[2]), 0.08, places=5)
        self.assertLess(rest_error(out), 1e-5)
        for w in m.Wt:
            self.assertTrue(np.allclose(w.sum(1), 1.0, atol=1e-5))
        P = m.all_points()
        jw = m.weight_of(m.need('jaw'))
        inside = (P[:, 0] >= 0.05) & (P[:, 1] >= 1.6) & (P[:, 1] <= 1.65)
        self.assertTrue(np.all(jw[inside] > 0.99))
        self.assertTrue(np.all(jw[~inside] < 1e-6))
        # opening the jaw moves only the jaw's mesh, and the eyes squash
        moved = np.abs(np.concatenate(B.posed(m, B.face_deltas(m, jaw=1, blink=1))) - P).max(1) > 1e-6
        ew = m.weight_of(m.need('eye_l')) + m.weight_of(m.need('eye_r'))
        self.assertTrue(np.array_equal(moved, (jw > 0) | ((ew > 0) & (np.abs(P[:, 1] - 1.72) > 1e-6))))
        # the clips move the new face joints and the fingers
        anim = self.tmp / 'face_anim.glb'
        self.run_tool_clips(out, anim)
        doc, binc = R.read_glb(anim)
        talk = next(a for a in doc['animations'] if a['name'] == 'talk')
        idle = next(a for a in doc['animations'] if a['name'] == 'idle')
        tg = {(doc['nodes'][c['target']['node']]['name'], c['target']['path']) for c in talk['channels']}
        self.assertIn(('jaw', 'rotation'), tg)
        self.assertIn(('index_2_l', 'rotation'), tg)
        ig = {(doc['nodes'][c['target']['node']]['name'], c['target']['path']) for c in idle['channels']}
        self.assertIn(('eye_l', 'scale'), ig)

    def run_tool_clips(self, src, out):
        r = sp.run([PY, '-I', STUDIO / 'tools' / 'rig_clips.py', src, '--out', out], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('jaw yes, eyes 2', r.stdout)
        self.assertIn('fingers l', r.stdout)

    def test_mouth_parts_the_lips_and_adds_a_dark_inside(self):
        sp_ = self.spec('mouth', [
            {'op': 'add', 'name': 'jaw', 'parent': 'head', 'at': [0, 1.7, 0], 'face': {'kind': 'jaw', 'open_deg': 12},
             'region': {'shape': 'box', 'min': [-0.05, 1.6, -0.1], 'max': [0.2, 1.7, 0.1]}, 'soft': 0.0, 'take_from': ['head']},
            {'op': 'mouth', 'jaw': 'jaw', 'y': 1.7, 'half_width': 0.09, 'lip_depth': 0.06}])
        out = self.tmp / 'mouth.glb'
        self.run_tool('apply', self.src, sp_, '--out', out)
        m = B.Model(out)
        self.assertEqual(len(m.prims), 2)
        self.assertEqual(m.doc['materials'][m.prims[1][1]['material']]['name'], 'mouth_inside')
        self.assertLess(rest_error(out), 1e-5)
        for w in m.Wt:
            self.assertTrue(np.allclose(w.sum(1), 1.0, atol=1e-5))
        # at the front, below the line goes with the jaw and above it stays with the head
        P = m.P[0]
        jw = (m.Wt[0] * (m.Jt[0] == m.joints.index(m.need('jaw')))).sum(1)
        front = (P[:, 0] > 0.05) & (np.abs(P[:, 2]) < 0.01)
        self.assertTrue(np.all(jw[front & (P[:, 1] < 1.7) & (P[:, 1] > 1.68)] > 0.99))
        self.assertTrue(np.all(jw[front & (P[:, 1] >= 1.7) & (P[:, 1] < 1.72)] < 0.01))
        # the inside's lower half drops with the jaw, its upper half stays
        inside = B.posed(m, B.face_deltas(m, jaw=1))[1] - m.P[1]
        lowv = m.P[1][:, 1] < 1.7 - 0.005
        self.assertGreater(float(np.abs(inside[lowv]).max()), 1e-3)
        self.assertLess(float(np.abs(inside[m.P[1][:, 1] > 1.7 + 0.01]).max()), 1e-6)

    def test_moves_swing_an_added_bone_and_names_find_the_face(self):
        sp_ = self.spec('tail', [{'op': 'add', 'name': 'tail_1', 'parent': 'spine_1', 'at': [-0.1, 0.9, 0],
                                  'region': {'shape': 'sphere', 'center': [-0.1, 0.8, 0], 'radius': 0.12}, 'take_from': ['spine_1']},
                                 {'op': 'add', 'name': 'jaw', 'parent': 'head', 'at': [0, 1.65, 0]}])
        out = self.tmp / 'tail.glb'
        self.run_tool('apply', self.src, sp_, '--out', out)
        moves = self.tmp / 'moves.json'
        moves.write_text(json.dumps({'moves': [{'bone': 'tail_1', 'clips': ['idle'], 'axis': [0, 1, 0], 'deg': 20, 'cycles': 2}]}))
        anim = self.tmp / 'tail_anim.glb'
        r = sp.run([PY, '-I', STUDIO / 'tools' / 'rig_clips.py', out, '--out', anim, '--moves', moves], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('jaw yes', r.stdout)                    # no "face" extras: found by its name
        doc, binc = R.read_glb(anim)
        names = {a['name']: {doc['nodes'][c['target']['node']]['name'] for c in a['channels']} for a in doc['animations']}
        self.assertIn('tail_1', names['idle'])
        self.assertNotIn('tail_1', names['walk'])
        sys.path.insert(0, str(STUDIO / 'tools'))
        import script3d as S3
        self.assertEqual(S3.face_of(anim)['jaw']['bone'], 'jaw')

    def test_move_axis_names(self):
        sys.path.insert(0, str(STUDIO / 'tools'))
        import rig_clips as RC
        self.assertEqual(list(RC.move_axis('side')), [0.0, 0.0, 1.0])
        self.assertEqual(list(RC.move_axis('Up')), [0.0, 1.0, 0.0])
        self.assertEqual(list(RC.move_axis([1, 0, 0])), [1.0, 0.0, 0.0])
        with self.assertRaises(ValueError):
            RC.move_axis('sideways')

    def test_export_cmd_uses_bpy_when_no_blender(self):
        import model_edit as ME
        fake = self.tmp / 'python_with_bpy'
        fake.write_text('')
        old = ME.blender, ME.blender_py
        try:
            ME.blender, ME.blender_py = (lambda: None), (lambda: str(fake))
            cmd = ME.export_cmd(Path('a.blend'), Path('a.glb'))
            self.assertEqual(cmd[0], str(fake))
            self.assertIn('open_mainfile', cmd[2])
            self.assertEqual(cmd[-2:], ['a.glb', 'a.blend'])
            ME.blender_py = lambda: None
            self.assertIsNone(ME.export_cmd(Path('a.blend'), Path('a.glb')))
        finally:
            ME.blender, ME.blender_py = old

    def test_blender_round_trip(self):
        """The two-way path for real, with no window: open (a new .blend), an edit, a save writes the .glb back, and a
        .blend newer than the .glb is written again. Runs where BLENDER_PY names a Python with bpy (pip install bpy)."""
        import os
        import time
        import model_edit as ME
        py = os.environ.get('BLENDER_PY') or ME.blender_py()
        if not py or not Path(py).is_file():
            self.skipTest('no BLENDER_PY (a Python with bpy)')
        proj = self.tmp / 'rt'
        (proj / 'models_edit').mkdir(parents=True)
        script = proj / 'script.json'
        script.write_text('{}')
        glb, blend = proj / 'models_edit' / 'man.glb', proj / 'models_edit' / 'man.blend'
        glb.write_bytes(self.src.read_bytes())
        edit = ('import sys\nsys.argv = ["x", "--", sys.argv[1], sys.argv[2], "1"]\n' + ME.BLENDER_OPEN +
                '\narm = next(o for o in bpy.data.objects if o.type == "ARMATURE")\n'
                'bpy.context.view_layer.objects.active = arm\nbpy.ops.object.mode_set(mode="EDIT")\n'
                'b = arm.data.edit_bones.new("ear_l"); b.head = (0, 0, 1.7); b.tail = (0, 0, 1.8)\n'
                'b.parent = arm.data.edit_bones[0]\nbpy.ops.object.mode_set(mode="OBJECT")\n'
                'bpy.ops.wm.save_mainfile(filepath=sys.argv[3])\n')
        r = sp.run([py, '-c', edit, str(glb), str(blend)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr[-2000:])
        self.assertIn('video-lab: wrote', r.stdout)

        def joints():
            b = glb.read_bytes()
            n = int.from_bytes(b[12:16], 'little')
            j = json.loads(b[20:20 + n])
            return [j['nodes'][i]['name'] for i in j['skins'][0]['joints']]
        self.assertIn('ear_l', joints())
        glb.unlink()
        time.sleep(1.1)
        old = ME.blender, ME.blender_py
        try:
            ME.blender, ME.blender_py = (lambda: None), (lambda: py)
            self.assertEqual(ME.edited_model(script, 'man'), glb)
        finally:
            ME.blender, ME.blender_py = old
        self.assertIn('ear_l', joints())

    def test_hand_edit_files(self):
        import model_edit as ME
        proj = self.tmp / 'proj'
        (proj / 'models_edit').mkdir(parents=True)
        script = proj / 'script.json'
        script.write_text('{}')
        self.assertIsNone(ME.edited_model(script, 'man', export=False))
        (proj / 'models_edit' / 'man.glb').write_bytes(self.src.read_bytes())
        self.assertEqual(ME.edited_model(script, 'man', export=False).name, 'man.glb')
        ME.main(['drop', str(script), 'man'])
        self.assertIsNone(ME.edited_model(script, 'man', export=False))
        self.assertEqual(len(list((proj / 'models_edit' / '_old').rglob('man.glb'))), 1)

    def test_fingers_curl_toward_the_palm(self):
        doc, binc = R.read_glb(self.src)
        rig = R.Rig(doc)
        hands = R.find_hands(rig)
        self.assertEqual(sorted(hands), ['l'])
        j, ax = hands['l']['chains']['index'][1]
        tip = rig.pos(rig.idx('index_3_l')) - rig.pos(j)
        bent = R.q_mat(R.q_axis(ax, 40)) @ tip
        self.assertGreater(float((bent - tip) @ hands['l']['palm']), 0.0)

    def test_move_keeps_children_and_rest_pose(self):
        out = self.tmp / 'moved.glb'
        self.run_tool('apply', self.src, self.spec('mv', [{'op': 'move', 'name': 'neck', 'at': [0, 1.4, 0]}]), '--out', out)
        m = B.Model(out)
        self.assertAlmostEqual(float(m.pos(m.need('neck'))[1]), 1.4, places=5)
        self.assertAlmostEqual(float(m.pos(m.need('head'))[1]), 1.6, places=5)
        self.assertLess(rest_error(out), 1e-5)

    def test_remove_and_rename(self):
        out = self.tmp / 'cut.glb'
        self.run_tool('apply', self.src, self.spec('rm', [{'op': 'remove', 'name': 'neck'},
                                                          {'op': 'rename', 'name': 'head', 'to': 'skull'}]), '--out', out)
        m = B.Model(out)
        self.assertIsNone(m.node('neck'))
        self.assertEqual(m.doc['nodes'][m.parent[m.need('skull')]]['name'], 'spine_2')
        self.assertLess(rest_error(out), 1e-5)
        P = m.all_points()
        sw = m.weight_of(m.need('spine_2'))
        self.assertTrue(np.all(sw[(P[:, 1] >= 1.45) & (P[:, 1] < 1.6)] > 0.99))     # the neck's mesh went to its parent

    def test_bad_spec_is_refused_and_list_works(self):
        r = sp.run([PY, '-I', TOOL, 'check', self.src, self.spec('bad', [{'op': 'add', 'name': 'x', 'parent': 'nope', 'at': [0, 0, 0]}])],
                   capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn('no bone named "nope"', r.stdout)
        L = json.loads(self.run_tool('list', self.src, '--json'))
        self.assertEqual(len(L['bones']), len(JOINTS))
        self.assertTrue(all(b['vertices'] >= b['mostly'] for b in L['bones']))

    def test_a_face_op_that_finds_no_mesh_says_so(self):
        # a jaw whose region is in the air moves nothing: the model is still written, but the exit code is 3
        sp_ = self.spec('miss', [{'op': 'add', 'name': 'jaw', 'parent': 'head', 'at': [0, 1.65, 0], 'face': {'kind': 'jaw'},
                                  'region': {'shape': 'sphere', 'center': [3, 5, 0], 'radius': 0.05}}])
        out = self.tmp / 'miss.glb'
        r = sp.run([PY, '-I', TOOL, 'apply', self.src, sp_, '--out', out], capture_output=True, text=True)
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
        self.assertIn('moved no vertices', r.stdout)
        self.assertTrue(out.exists())
        r = sp.run([PY, '-I', TOOL, 'check', self.src, sp_], capture_output=True, text=True)
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)


if __name__ == '__main__':
    unittest.main(verbosity=2)
