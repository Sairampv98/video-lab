"""tools/makehuman.py (people from words), what rig_clips.py and script3d.py do with a generated person that has bones, and the
refusal of tools/humanoit.py. No MakeHuman, no Blender and no download needed: a small body with MakeHuman's bone names stands in.

Run: <venv python> -I tests/test_makehuman.py
"""
import copy, json, os, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
import humanoit  # noqa: E402
import makehuman as mh  # noqa: E402
import rig_clips as rc  # noqa: E402
import script3d as s3  # noqa: E402

# name, the bone above it, where its joint is (metres, facing +X, the left side at -Z)
BONES = [('root', None, (0, 1.0, 0)), ('spine05', 'root', (0, 1.1, 0)), ('spine03', 'spine05', (0, 1.2, 0)), ('neck01', 'spine03', (0, 1.5, 0)),
         ('head', 'neck01', (0, 1.6, 0)), ('jaw', 'head', (.03, 1.62, 0))]
for _s, _z in (('L', -1), ('R', 1)):
    BONES += [(f'eye.{_s}', 'head', (.08, 1.7, .03 * _z)), (f'clavicle.{_s}', 'spine03', (0, 1.45, .05 * _z)),
              (f'upperarm01.{_s}', f'clavicle.{_s}', (0, 1.42, .18 * _z)), (f'upperarm02.{_s}', f'upperarm01.{_s}', (0, 1.3, .28 * _z)),
              (f'lowerarm01.{_s}', f'upperarm02.{_s}', (0, 1.2, .37 * _z)), (f'wrist.{_s}', f'lowerarm01.{_s}', (.18, 1.08, .5 * _z)),
              (f'finger3-1.{_s}', f'wrist.{_s}', (.25, 1.04, .54 * _z)),
              (f'upperleg01.{_s}', 'root', (0, .95, .1 * _z)), (f'lowerleg01.{_s}', f'upperleg01.{_s}', (.02, .5, .1 * _z)),
              (f'foot.{_s}', f'lowerleg01.{_s}', (0, .08, .1 * _z)), (f'toe1-1.{_s}', f'foot.{_s}', (.15, .02, .1 * _z))]
SHAPES = ['jawOpen', 'eyeBlinkLeft', 'eyeBlinkRight']


def spin(i):
    """some turned axes for bone i, as Blender's bones have them"""
    a, b = .7 * i, .4 * i
    return np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]])


def person():
    """a body as MPFB hands it over: turned bones, and face shapes that store only the points that move"""
    names = [b[0] for b in BONES]
    W = []
    for i, (_, _, at) in enumerate(BONES):
        m = np.eye(4)
        m[:3, :3], m[:3, 3] = spin(i), at
        W.append(m)
    doc = {'asset': {'version': '2.0'}, 'scene': 0, 'nodes': [], 'accessors': [], 'bufferViews': [], 'materials': [{'name': 'skin', 'alphaMode': 'BLEND', 'pbrMetallicRoughness': {}}]}
    binc = bytearray()
    for i, (n, up, _) in enumerate(BONES):
        m = W[i] if up is None else np.linalg.inv(W[names.index(up)]) @ W[i]
        doc['nodes'].append({'name': n, 'matrix': [float(x) for x in m.T.reshape(-1)], 'children': [k for k, b in enumerate(BONES) if b[1] == n]})
    pts = np.concatenate([np.array(at) + .03 * np.array([[1, 0, 0], [-1, 0, .5], [0, 1, 0], [0, -1, -.5]]) for _, _, at in BONES] + [[[0, 1.8, 0], [.1, 0, .1], [.1, 0, -.1], [0, 1.8, .01]]])
    j = np.zeros((len(pts), 4), np.uint8)
    j[:, 0] = [i for i in range(len(BONES)) for _ in range(4)] + [names.index('head'), names.index('foot.R'), names.index('foot.L'), names.index('head')]
    w = np.zeros((len(pts), 4), np.float32)
    w[:, 0] = 1
    pos, nor, wei = (rc.add_accessor(doc, binc, x, t) for x, t in ((pts, 'VEC3'), (np.tile([1., 0, 0], (len(pts), 1)), 'VEC3'), (w, 'VEC4')))
    doc['accessors'][pos].update(min=pts.min(0).tolist(), max=pts.max(0).tolist())
    doc['accessors'].append({'bufferView': mh.add_view(doc, binc, j.tobytes()), 'componentType': 5121, 'count': len(pts), 'type': 'VEC4'})
    joi = len(doc['accessors']) - 1
    tri = np.array([[4 * i + a for a in t] for i in range(len(BONES) + 1) for t in ((0, 1, 2), (0, 1, 3), (1, 2, 3))], np.uint16)
    doc['accessors'].append({'bufferView': mh.add_view(doc, binc, tri.tobytes()), 'componentType': 5123, 'count': tri.size, 'type': 'SCALAR'})
    ind, targets = len(doc['accessors']) - 1, []
    for k, bone in enumerate(('jaw', 'eye.L', 'eye.R')):
        at = np.arange(4, dtype=np.uint16) + 4 * names.index(bone)
        doc['accessors'].append({'componentType': 5126, 'count': len(pts), 'type': 'VEC3', 'min': [0, -.02, 0], 'max': [0, 0, 0], 'sparse': {
            'count': 4, 'indices': {'bufferView': mh.add_view(doc, binc, at.tobytes()), 'componentType': 5123},
            'values': {'bufferView': mh.add_view(doc, binc, np.tile(np.float32([0, -.02, 0]), (4, 1)).tobytes())}}})
        targets.append({'POSITION': len(doc['accessors']) - 1})
    ib = np.array([np.linalg.inv(m).T.reshape(-1) for m in W])
    doc['skins'] = [{'joints': list(range(len(BONES))), 'inverseBindMatrices': rc.add_accessor(doc, binc, ib, 'MAT4')}]
    doc['meshes'] = [{'primitives': [{'attributes': {'POSITION': pos, 'NORMAL': nor, 'JOINTS_0': joi, 'WEIGHTS_0': wei}, 'indices': ind, 'material': 0, 'targets': targets}],
                      'weights': [0, 0, 0], 'extras': {'targetNames': SHAPES}}]
    doc['nodes'].append({'name': 'body', 'mesh': 0, 'skin': 0})
    doc['scenes'] = [{'nodes': [0, len(doc['nodes']) - 1]}]
    return doc, binc


def drawn(doc, binc):
    """where the skeleton puts every point of the body now"""
    rig, skin = rc.Rig(doc), doc['skins'][0]
    p = doc['meshes'][0]['primitives'][0]['attributes']
    v, j, w = (rc.accessor(doc, binc, p[k]) for k in ('POSITION', 'JOINTS_0', 'WEIGHTS_0'))
    ib = rc.accessor(doc, binc, skin['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
    M = np.array([np.array(rig.world[n]) @ ib[k] for k, n in enumerate(skin['joints'])])
    return np.einsum('vk,vkab,vb->va', w, M[j.astype(int)], np.c_[v, np.ones(len(v))])[:, :3], v


class Words(unittest.TestCase):
    def test_words_become_sliders_and_parts(self):
        wish, unknown = mh.plan('an old heavy man with short hair in a work suit and a hat, blue eyes, purple', seed=5)
        self.assertEqual((wish['macro']['gender'], wish['macro']['age'], wish['macro']['weight']), (1.0, .92, .85))
        self.assertEqual(wish['macro']['height'], .5)                            # "short hair" is not a short man
        names = [n for _, _, n in wish['parts']]
        self.assertIn('clothes_male_worksuit01', names)                          # "work suit" is not "suit"
        self.assertIn('clothes_fedora01', names)
        self.assertEqual((wish['eye_picture'], unknown), ('blue', ['purple']))

    def test_everybody_is_dressed(self):
        for words in ('a woman', 'a man barefoot', 'a woman; clothes=shoes01', 'a child', 'a bald man; clothes=fedora01'):
            for seed in range(4):
                parts = [n for _, _, n in mh.plan(words, seed)[0]['parts']]
                self.assertTrue(any('suit' in n for n in parts), (words, parts))
        self.assertFalse(any('shoes' in n for _, _, n in mh.plan('a man barefoot')[0]['parts']))

    def test_values_by_hand_win_and_bad_ones_are_named(self):
        self.assertEqual(mh.plan('a tall woman; height=0.4')[0]['macro']['height'], .4)
        for bad in ('height=2', 'height=big', 'nose=1', 'race=elf', 'wear=armour'):
            with self.assertRaises(SystemExit) as e:
                mh.plan('a man ' + bad)
            self.assertIn(bad.split('=')[0], str(e.exception))


class Body(unittest.TestCase):
    def test_bones_get_our_names_and_nothing_moves(self):
        doc, binc = person()
        before = drawn(doc, binc)[0]
        mh.fold_bones(doc, binc)
        names = [n['name'] for n in doc['nodes']]
        for n in ('spine_1', 'spine_2', 'neck', 'head', 'jaw', 'eye_l', 'arm_1_l', 'arm_2_r', 'hand_l', 'grip_r', 'leg_3_l', 'toe1_1_r', 'armature', 'body'):
            self.assertIn(n, names)
        self.assertFalse([n for n in names if '.' in n or n in ('spine05', 'root')])
        self.assertFalse([n['name'] for n in doc['nodes'] if 'rotation' in n or 'matrix' in n])       # axes along the world's, as the clips expect
        np.testing.assert_allclose(drawn(doc, binc)[0], before, atol=1e-5)

    def test_forearms_come_in_line_with_the_arms(self):
        doc, binc = person()
        mh.fold_bones(doc, binc)
        before = drawn(doc, binc)[0]
        mh.straighten_arms(doc, binc)
        rig = rc.Rig(doc)
        for s in 'lr':
            a, e, h = (np.array(rig.pos(rig.idx(f'{n}_{s}'))) for n in ('arm_1', 'arm_2', 'hand'))
            self.assertGreater((h - e) @ (e - a) / np.linalg.norm(h - e) / np.linalg.norm(e - a), .97)
            self.assertAlmostEqual(np.linalg.norm(h - e), np.linalg.norm([.18, .12, .13]), 5)          # as long as before
        after, stored = drawn(doc, binc)
        np.testing.assert_allclose(after, stored, atol=1e-5)                                           # it is the rest pose
        arm = np.array([b[0].split('.')[0] in ('lowerarm01', 'wrist', 'finger3-1') for b in BONES for _ in range(4)] + [False] * 4)
        np.testing.assert_allclose(after[~arm], before[~arm], atol=1e-5)
        self.assertGreater(np.linalg.norm(after[arm] - before[arm], axis=1).max(), .1)

    def test_solid_skin_and_cut_out_hair(self):
        doc = {'nodes': [{'name': n, 'mesh': i} for i, n in enumerate(('body', 'hair', 'eye_l', 'clothes_x'))],
               'meshes': [{'primitives': [{'material': i}]} for i in range(4)],
               'materials': [{'alphaMode': 'BLEND', 'pbrMetallicRoughness': {'roughnessFactor': 1}} for _ in range(4)]}
        mh.materials(doc)
        self.assertEqual([m.get('alphaMode', 'OPAQUE') for m in doc['materials']], ['OPAQUE', 'MASK', 'OPAQUE', 'MASK'])
        self.assertLess(doc['materials'][2]['pbrMetallicRoughness']['roughnessFactor'], .2)

    def test_shapes_that_store_only_what_moves(self):
        doc, binc = person()
        jaw = lambda d, b: rc.accessor(d, b, d['meshes'][0]['primitives'][0]['targets'][0]['POSITION'])
        a = jaw(doc, binc)
        self.assertEqual((np.abs(a).max(1) > 0).sum(), 4)
        d2 = copy.deepcopy(doc)
        rc.add_accessor(d2, b2 := bytearray(binc), np.zeros((500, 3)), 'VEC3')                          # something nobody uses
        small = rc.compact(d2, b2)
        self.assertLess(len(small), len(b2))
        np.testing.assert_array_equal(jaw(d2, small), a)
        rc.scale(doc, binc, .5)
        np.testing.assert_allclose(jaw(doc, binc), a / 2)

    def test_eyes_shut_with_the_lids(self):
        with tempfile.TemporaryDirectory() as t:
            doc, binc = person()
            mh.fold_bones(doc, binc)
            rc.write_glb(t + '/a.glb', doc, binc)
            r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'rig_clips.py'), t + '/a.glb', '--out', t + '/b.glb', '--clips', 'walk,talk,blink'], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            doc, binc = rc.read_glb(t + '/b.glb')
        for a in doc['animations']:
            c = [c for c in a['channels'] if c['target']['path'] == 'weights']
            self.assertEqual(len(c), 1, a['name'])                                                     # in every clip, or an eye could stay shut
            s = a['samplers'][c[0]['sampler']]
            w = rc.accessor(doc, binc, s['output']).reshape(-1, len(SHAPES))
            self.assertEqual(len(w), doc['accessors'][s['input']]['count'])
            self.assertEqual(w[:, 0].max(), 0)                                                         # the jaw has its bone
            self.assertAlmostEqual(w[:, 1:].max(), 0 if a['name'] == 'walk' else 1, delta=.15)
            self.assertAlmostEqual(w[-1].max(), 0, 5)
            self.assertFalse([1 for x in a['channels'] if x['target']['path'] == 'scale'], a['name'])  # no squeezed eyeballs


@unittest.skipUnless((s3.BIN / f'sheet3d{s3.EXE}').exists() and (s3.BIN / f'sculta{s3.EXE}').exists(), 'sheet3d is not in sheet3d/bin')
class Film(unittest.TestCase):
    def test_a_generated_person_with_bones_walks_and_holds_a_prop(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            doc, binc = person()
            mh.fold_bones(doc, binc)
            gen = t / 'gen3d' / 'people'
            gen.mkdir(parents=True)
            rc.write_glb(gen / 'p.glb', doc, binc)
            (gen / 'run.py').write_text('import shutil, sys; shutil.copyfile(sys.argv[1], sys.argv[2])')
            (t / 'extra.json').write_text(json.dumps({'backends': {'people': {
                'name': 'People', 'tasks': ['text_to_3d'], 'licence': 'test', 'repo': '-', 'devices': ['cpu'], 'needs': ['run.py'],
                'cmd': ['{py}', '{dir}/run.py', '{dir}/p.glb', '{work}/mesh.glb'], 'output': '{work}/mesh.glb'}}}))
            d = json.loads((STUDIO / 'projects' / 'anim_check' / 'script.json').read_text(encoding='utf-8'))
            sam = {'id': 'sam', 'name': 'Sam', 'kind': 'biped', 'height_m': .9, 'look': 'a man', 'model_from': 'people', 'model_prompt': 'a man', 'holds': ['cup']}
            d.update(characters=[sam], props=[{'id': 'cup', 'name': 'Cup', 'height_m': .1, 'look': 'a red cup'}])
            d['scenes'] = d['scenes'][:1]
            d['scenes'][0].update(cast=[{'id': 'sam', 'at': [0, -3], 'face_deg': 0}], contacts=[])
            (t / 'script.json').write_text(json.dumps(d))
            r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'script3d.py'), 'models', str(t / 'script.json'), '--out', str(t / 'out')], capture_output=True, text=True,
                       env={**os.environ, 'GEN3D_DIR': str(t / 'gen3d'), 'GEN3D_EXTRA': str(t / 'extra.json')})
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertNotIn('no bones', r.stdout)
            sam = json.loads((t / 'out' / 'models.json').read_text(encoding='utf-8'))['sam']
            doc, _ = rc.read_glb(t / 'out' / 'models' / 'sam.glb')
        self.assertEqual((sam['source'], sam['clips']['legs'], sam['clips']['eyes']), ('generated:people', 2, 2))
        self.assertEqual([a['bone'] for a in sam['attached']], ['grip_r'], r.stdout)
        self.assertAlmostEqual(rc.Rig(doc).height, .9, 1)
        self.assertIn('walk', [a['name'] for a in doc['animations']])


class Humanoit(unittest.TestCase):
    def test_nothing_is_fetched_before_the_terms_are_accepted(self):
        with tempfile.TemporaryDirectory() as t:
            os.environ['HUMANOIT_DIR'] = t + '/h'
            try:
                said = []
                with self.assertRaises(SystemExit):
                    humanoit.setup(False, log=said.append)
                self.assertIn('Unreal Engine', said[0])
                self.assertFalse(Path(t, 'h').exists())
                with self.assertRaises(SystemExit):
                    humanoit.main(['open'])
            finally:
                os.environ.pop('HUMANOIT_DIR')


if __name__ == '__main__':
    unittest.main()
