"""The hand kit (batch 78): the hands of tools/hand_mesh.py stay editable after they are on a character. The numbers live in the
"hands" section of the character's edit file (tools/char_edit.py), the models step makes the hands again from the untouched kit
and that section after every build, taking an entry out goes back to the state before, byte for byte, and a fist and a point stay
whole at both ends of every slider. Uses the made-up person of test_hand_mesh, so it needs neither sheet3d nor Godot.

Run: <venv python> -I tests/test_hand_kit.py
"""
import copy, json, os, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools'))
sys.path.insert(0, str(HERE))
import hand_mesh as hm  # noqa: E402
import rig_clips as rc  # noqa: E402
import char_edit as CE  # noqa: E402
import test_hand_mesh as TH  # noqa: E402
from test_pages import have_browser  # noqa: E402

QUIET = dict(log=lambda *a: None)


def winding(P, T, q):
    """how many times the closed-enough surface P, T goes round the point q (1 inside, 0 outside)"""
    a, b, c = P[T[:, 0]] - q, P[T[:, 1]] - q, P[T[:, 2]] - q
    la, lb, lc = (np.linalg.norm(x, axis=1) for x in (a, b, c))
    det = (a * np.cross(b, c)).sum(1)
    den = la * lb * lc + (a * b).sum(1) * lc + (b * c).sum(1) * la + (c * a).sum(1) * lb
    return np.arctan2(det, den).sum() / (2 * np.pi)


def whole(num):
    """for rest, fist and point: (99th percentile of how much the edges stretch, the joints that lie outside the skin)"""
    H = hm.kit_hand(num, 2000)
    T, names = H['T'], list(hm.kit()['bone_names'])
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    L0 = np.linalg.norm(H['P'][e[:, 0]] - H['P'][e[:, 1]], axis=1)
    out = {}
    for p in ('rest', 'fist', 'point'):
        P, W = hm.pose(H['P'], H['F'], H['AB'], p)
        L = np.linalg.norm(P[e[:, 0]] - P[e[:, 1]], axis=1)
        if not np.isfinite(P).all():
            out[p] = (np.inf, ['not finite'])
            continue
        out[p] = (float(np.percentile(L / L0, 99)), sorted(names[i] for i in hm.finger_bones(names)
                                                         if names[i] not in hm.kit()['missing'] and winding(P, T, W[i][:3, 3]) < .5))
    return out


def made(num, size='game', **kw):
    doc, binc = TH.person()
    hm.put(doc, binc, num, size, **QUIET, **kw)
    return doc, binc


def hand_points(doc, binc, s):
    m = next(m for m in doc['meshes'] if m['name'] == f'hand_{s}')
    return rc.accessor(doc, binc, m['primitives'][0]['attributes']['POSITION']).astype(float)


def thumb_folds(num, pose):
    """the folds of the skin around the thumb's ball (within 40 mm of the middle of its metacarpal), on the full hand: (the sharpest
    angle between two neighbouring triangles, how many are sharper than 45 degrees)"""
    K = hm.kit()
    T, names = K['full_tris'], list(K['bone_names'])
    F = hm.smooth_web(K['full_joints'], K['full_weights'], T, len(K['full_smooth']))
    P, AB, _ = hm.proportions(hm.shape(num), F, K['bone_rest'].astype(float), names, num)
    P, AB = hm.thumb_rest(P, F, AB, names, num)
    if pose != 'rest':
        P, _ = hm.pose(P, F, AB, pose)
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    f = np.tile(np.arange(len(T)), 3)
    es = np.sort(e, 1)
    o = np.lexsort((es[:, 1], es[:, 0]))
    es, f = es[o], f[o]
    same = np.all(es[1:] == es[:-1], 1)
    a, b = f[:-1][same], f[1:][same]
    o3 = K['bone_rest'][:, :3, 3]
    near = np.linalg.norm(K['full_smooth'] - (o3[13] + o3[14]) / 2, axis=1) < .04
    sel = near[T[a]].all(1)
    n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-15
    ang = np.degrees(np.arccos(np.clip((n[a[sel]] * n[b[sel]]).sum(1), -1, 1)))
    return float(ang.max()), int((ang > 45).sum())


class Thumb(unittest.TestCase):
    """batch 73 fix (29 Dec): astra gives thumb_01 no skin, so the ball of the thumb stayed with the hand: the fist folded the skin
    between thumb and palm into a flat sharp flap, and the thumb turned in at rest left a corner on the back. Measured before the
    fix: rest 112 degrees (156 at palm_width 1.25), the fist 246 folds sharper than 45 degrees (305); after: rest 65 at
    palm_width 0.8, 42 at 1, 32 at 1.25, and 19, 12, 13 folds in the fist"""

    def test_the_ball_of_the_thumb_has_a_bone(self):
        K = hm.kit()
        F = hm.smooth_web(K['full_joints'], K['full_weights'], K['full_tris'], len(K['full_smooth']))
        self.assertGreater((F[:, 13] > .5).sum(), 1000)
        np.testing.assert_allclose(F.sum(1), 1, atol=1e-9)

    def test_no_corner_at_rest_and_a_softer_fist(self):
        for pw in (1., .8, 1.25):
            num = hm.numbers(palm_width=pw)
            sharpest, _ = thumb_folds(num, 'rest')
            self.assertLess(sharpest, 80, f'palm_width {pw}')
            _, folds = thumb_folds(num, 'fist')
            self.assertLess(folds, 60, f'palm_width {pw}')


class Sliders(unittest.TestCase):
    def test_the_section_is_checked(self):
        self.assertEqual(hm.problems({'preset': 'woman', 'size': 1.1, 'l': {'index_length': 1.2}, 'colour': '#c99a82'}), [])
        bad = hm.problems({'size': 3, 'tendon': 1, 'preset': 'robot_crab', 'l': {'size': 'big'}, 'nail_colour': 'pink'})
        text = ' | '.join(bad)
        for want in ('size is a number from 0.8 to 1.25', 'no slider "tendon"', 'preset is one of android, beast', 'hands: l: size',
                     'nail_colour is a colour'):
            self.assertIn(want, text)

    def test_one_side_only(self):
        n = hm.sides({'preset': 'woman', 'size': 1.1, 'r': {'index_length': 1.2}})
        self.assertEqual(n['l']['index_length'], 1.0)
        self.assertEqual(n['r']['index_length'], 1.2)
        self.assertEqual(n['l']['size'], n['r']['size'])
        self.assertEqual(n['l']['tendons'], .45)
        both, _ = made(hm.sides({'preset': 'woman'}))
        one, ob = made(hm.sides({'preset': 'woman', 'r': {'finger_length': 1.2}}))
        bb = made(hm.sides({'preset': 'woman'}))[1]
        np.testing.assert_array_equal(hand_points(one, ob, 'l'), hand_points(both, bb, 'l'))
        self.assertFalse(np.array_equal(hand_points(one, ob, 'r'), hand_points(both, bb, 'r')))

    def test_bones_move_with_the_proportions(self):
        """longer fingers move the finger joints out along the finger; the joints stay inside the skin"""
        a = hm.kit_hand(hm.numbers(), 2000)
        b = hm.kit_hand(hm.numbers(finger_length=1.25), 2000)
        names = list(hm.kit()['bone_names'])
        i2, i3 = names.index('middle_02_r'), names.index('middle_03_r')
        la = np.linalg.norm(a['AB'][i3][:3, 3] - a['AB'][i2][:3, 3])
        lb = np.linalg.norm(b['AB'][i3][:3, 3] - b['AB'][i2][:3, 3])
        self.assertAlmostEqual(lb / la, 1.25, 3)
        np.testing.assert_allclose(a['AB'][0], b['AB'][0])                 # the hand bone stays
        tip = lambda H: H['P'][H['F'][:, i3] > .5][:, 1].max()
        self.assertGreater(tip(b) - tip(a), .005)

    def test_a_fist_and_a_point_stay_whole_at_both_ends_of_every_slider(self):
        base = whole(hm.numbers())
        for k, (lo, hi, _, _) in hm.SLIDERS.items():
            if k == 'fingers':                                              # other meshes: test_hand_kinds.py
                continue
            for v in (lo, hi):
                got = whole(hm.numbers(**{k: v}))
                for p in ('rest', 'fist', 'point'):
                    with self.subTest(slider=k, value=v, pose=p):
                        self.assertLessEqual(got[p][0], base[p][0] * 1.3 + .05)
                        self.assertLessEqual(set(got[p][1]), set(base[p][1]), 'a joint came out of the skin')

    def test_nails_grow_to_a_claw_and_take_their_colour(self):
        a = hm.kit_hand(hm.numbers(), 2000)
        b = hm.kit_hand(hm.numbers(nail_length=1, nail_shape=1), 2000)
        self.assertGreater(b['P'][:, 1].max() - a['P'][:, 1].max(), .006)
        self.assertGreater((b['nail'] > .5).sum(), (a['nail'] > .5).sum())
        doc, binc = made({'l': hm.numbers(colour='#806050', nail_colour='#101010'), 'r': hm.numbers()})
        m = next(m for m in doc['meshes'] if m['name'] == 'hand_l')
        col = rc.accessor(doc, binc, m['primitives'][0]['attributes']['COLOR_0'])[:, :3]
        self.assertLess(col.min(), .01)                                     # the dark nails
        self.assertAlmostEqual(float(np.max(col)), (128 / 255) ** 2.2, 2)   # nothing lighter than the skin


class EditFile(unittest.TestCase):
    def setUp(self):
        self.keep = tempfile.TemporaryDirectory()
        self.project = Path(self.keep.name)
        self.d = {'characters': [{'id': 'sam', 'kind': 'biped'}]}

    def tearDown(self):
        self.keep.cleanup()

    def test_add_merges_sides_and_null_takes_out(self):
        CE.add(self.project, self.d, 'sam', 'hands', {'preset': 'woman', 'l': {'index_length': 1.1}})
        CE.add(self.project, self.d, 'sam', 'hands', {'size': 1.1, 'l': {'ring_length': .9}})
        h = CE.read(self.project, 'sam')['hands']
        self.assertEqual(h, {'preset': 'woman', 'size': 1.1, 'l': {'index_length': 1.1, 'ring_length': .9}})
        with self.assertRaises(ValueError):
            CE.add(self.project, self.d, 'sam', 'hands', {'size': 9})
        self.assertEqual(CE.read(self.project, 'sam')['hands'], h)              # nothing written on a mistake
        words = [w for _, _, w in CE.items(CE.read(self.project, 'sam'))]
        self.assertIn('hands: size 1.1', words)
        CE.add(self.project, self.d, 'sam', 'hands', {'l': {'index_length': None, 'ring_length': None}, 'size': None})
        self.assertEqual(CE.read(self.project, 'sam')['hands'], {'preset': 'woman'})
        CE.drop(self.project, self.d, 'sam', 1)
        self.assertNotIn('hands', CE.read(self.project, 'sam'))
        self.assertEqual(CE.problems(self.d, self.project), [])

    def test_made_again_and_back_byte_for_byte(self):
        """the models step's real_hands on a saved model: the section's hands, other numbers, and back to the first numbers
        gives the same bytes; without the section the model is not touched"""
        import script3d as S
        doc, binc = TH.person()
        src = self.project / 'built.glb'
        rc.write_glb(src, doc, binc)
        bdir = self.project / 'work'
        bdir.mkdir()
        c = {'id': 'sam'}

        def build():
            glb = self.project / 'sam.glb'
            glb.write_bytes(src.read_bytes())
            S.real_hands(c, glb, bdir, self.project)
            return glb.read_bytes()
        self.assertEqual(build(), src.read_bytes())                            # no section: untouched
        CE.add(self.project, self.d, 'sam', 'hands', {'preset': 'woman', 'mesh': 'game'})
        first = build()
        self.assertNotEqual(first, src.read_bytes())
        CE.add(self.project, self.d, 'sam', 'hands', {'size': 1.15, 'palm_width': .9, 'tendons': .2, 'plump': .5})
        bigger = build()
        self.assertNotEqual(bigger, first)
        a, b = rc.read_glb(self.project / 'sam.glb')
        self.assertEqual(a['extras']['hand_mesh']['edit']['size'], 1.15)
        CE.add(self.project, self.d, 'sam', 'hands', {'size': None, 'palm_width': None, 'tendons': None, 'plump': None})
        self.assertEqual(build(), first)
        CE.add(self.project, self.d, 'sam', 'hands', {'preset': None, 'mesh': None})
        self.assertEqual(build(), src.read_bytes())
        self.assertTrue((bdir / 'before_hands.glb').is_file())

    def test_a_sculpt_is_kept_on_top_of_the_sliders(self):
        """a hand saved from Blender with the same points (in another order, as Blender may write them) is kept as a difference;
        one with other points is refused with one sentence and the hands are made without it"""
        over = {'preset': 'man', 'mesh': 'game'}
        doc, binc = TH.person()
        rc.write_glb(self.project / 'built.glb', doc, binc)
        d0, b0 = rc.read_glb(self.project / 'built.glb')
        hm.put(d0, b0, hm.sides(over), 'game', **QUIET)
        m = next(m for m in d0['meshes'] if m['name'] == 'hand_r')
        at = m['primitives'][0]['attributes']
        P = rc.accessor(d0, b0, at['POSITION']).astype(np.float32)
        UV = rc.accessor(d0, b0, at['TEXCOORD_0']).astype(np.float32)
        tip = int(np.argmin(P[:, 1]))                                          # the lowest point: a fingertip (arms hang)
        near = np.linalg.norm(P - P[tip], axis=1) < .008
        P2 = P.copy()
        P2[near] += [.003, 0, 0]                                               # a 3 mm sculpt
        order = np.random.default_rng(1).permutation(len(P))
        sd = {'asset': {'version': '2.0'}, 'meshes': [], 'accessors': [], 'bufferViews': [], 'nodes': [], 'scenes': [{'nodes': []}]}
        sb = bytearray()
        for name, pts, uv in (('hand_r', P2[order], UV[order]), ('hand_l', None, None)):
            if pts is None:
                ml = next(x for x in d0['meshes'] if x['name'] == 'hand_l')['primitives'][0]['attributes']
                pts, uv = rc.accessor(d0, b0, ml['POSITION']).astype(np.float32), rc.accessor(d0, b0, ml['TEXCOORD_0']).astype(np.float32)
            sd['meshes'].append({'name': name, 'primitives': [{'attributes': {'POSITION': hm._add(sd, sb, pts, 'VEC3'),
                                                                            'TEXCOORD_0': hm._add(sd, sb, uv, 'VEC2')}}]})
        (self.project / 'models_edit').mkdir()
        rc.write_glb(self.project / 'models_edit' / 'sam_hands.glb', sd, sb)
        h = {**over, 'size': 1.1, 'sculpt': {'file': 'models_edit/sam_hands.glb', 'over': over}}
        self.assertEqual(hm.problems(h), [])
        plain = self.project / 'plain.glb'
        hm.apply(self.project / 'built.glb', plain, {k: v for k, v in h.items() if k != 'sculpt'}, self.project, **QUIET)
        out = self.project / 'sculpted.glb'
        hm.apply(self.project / 'built.glb', out, h, self.project, **QUIET)
        a, ab = rc.read_glb(plain)
        b, bb = rc.read_glb(out)
        diff = np.linalg.norm(hand_points(b, bb, 'r') - hand_points(a, ab, 'r'), axis=1)
        self.assertAlmostEqual(float(diff.max()), .003 * 1.1, delta=.0006)    # the sculpt, grown with the hand
        self.assertGreater((diff > .002).sum(), 2)
        self.assertLess((diff > .0005).sum(), near.sum() + 5)                   # and nothing else moved
        np.testing.assert_allclose(hand_points(b, bb, 'l'), hand_points(a, ab, 'l'), atol=1e-6)
        # a hand with a point less is refused in one sentence, and the hands are made without the sculpt
        keep = sd['meshes'][0]['primitives'][0]['attributes']
        keep['POSITION'] = hm._add(sd, sb, P2[:-1], 'VEC3')
        keep['TEXCOORD_0'] = hm._add(sd, sb, UV[:-1], 'VEC2')
        rc.write_glb(self.project / 'models_edit' / 'sam_hands.glb', sd, sb)
        with self.assertRaises(hm.Refused) as e:
            hm.sculpt_delta(*rc.read_glb(self.project / 'built.glb'), h, self.project)
        self.assertIn('points', str(e.exception))
        lines = []
        hm.apply(self.project / 'built.glb', out, h, self.project, log=lines.append)
        self.assertTrue(any(x.startswith('WARN') and 'without the sculpt' in x for x in lines))
        self.assertEqual(out.read_bytes(), plain.read_bytes())


class Desk(unittest.TestCase):
    def test_the_desk_changes_the_hands_through_char_edit(self):
        import review_desk as D
        with tempfile.TemporaryDirectory() as t:
            here = Path(t)
            (here / 'out').mkdir()
            (here / 'job.json').write_text(json.dumps({'format': 'pipeline_job.v1', 'name': 't', 'out': (here / 'out').as_posix(),
                                                       'stages': [{'id': 'models', 'cmd': ['x'], 'outputs': []}]}))
            (here / 'script.json').write_text(json.dumps({'characters': [{'id': 'sam', 'kind': 'biped'}]}))
            desk = D.Desk(here / 'job.json')
            self.assertEqual(desk.hands_info('sam'), {'hands': None})
            got = desk.hands_set('sam', {'preset': 'woman', 'size': 1.2})
            self.assertEqual(got['hands'], {'preset': 'woman', 'size': 1.2})
            self.assertEqual(got['hands_now']['tendons'], .45)
            self.assertTrue(Path(got['picture']).is_file())
            self.assertEqual(CE.read(here, 'sam')['log'][-1]['by'], 'desk')
            self.assertEqual(desk.hands_set('sam', {'off': True})['hands'], None)
            self.assertNotIn('hands', CE.read(here, 'sam'))
        part = (STUDIO / 'tools' / 'review_desk.py').read_text(encoding='utf-8').split('def hands_info(')[1].split('def layer_info')[0]
        self.assertNotIn('write_text', part, 'the desk writes no edit file itself')

    @unittest.skipUnless(have_browser(), 'needs Chrome, node and npm packages')
    def test_the_models_page_in_chrome(self):
        with tempfile.TemporaryDirectory() as t:
            here = Path(t)
            (here / 'job.json').write_text(json.dumps({'format': 'pipeline_job.v1', 'name': 't', 'title': 'T', 'out': (here / 'out').as_posix(),
                                                       'stages': [{'id': 'models', 'tool': 'python', 'cmd': ['{py}', '-c', 'print(1)'], 'outputs': []}]}))
            (here / 'script.json').write_text(json.dumps({'characters': [{'id': 'sam', 'kind': 'biped'}]}))
            srv = sp.Popen([sys.executable, '-I', str(STUDIO / 'tools' / 'review_desk.py'), str(here / 'job.json'), '--port', '0', '--no-window'],
                           stdout=sp.PIPE, stderr=sp.STDOUT, text=True, env=dict(os.environ, REVIEW_DESK_DRYRUN='1'))
            try:
                line = srv.stdout.readline()
                self.assertIn('http://127.0.0.1:', line, line)
                r = sp.run(['node', str(HERE / 'desk_hands_page.mjs'), line.split(': ', 1)[1].strip()], capture_output=True, text=True,
                           cwd=STUDIO, timeout=400)
            finally:
                srv.terminate()
                srv.wait(20)
                srv.stdout.close()
            got = next((json.loads(x[5:]) for x in r.stdout.splitlines() if x.startswith('DESK ')), None)
            self.assertIsNotNone(got, r.stdout[-800:] + r.stderr[-800:])
            self.assertEqual(got['errors'], [])
            self.assertEqual(got['sliders'], len(hm.SLIDERS) - 1)          # fingers come with a preset
            self.assertEqual(got['picture'][0], 4 * got['picture'][1])
            self.assertEqual(CE.read(here, 'sam')['hands'], {'preset': 'man', 'size': 1.2, 'palm_width': .85})
            self.assertIn('hands: size 1.2', got['edits'])


if __name__ == '__main__':
    unittest.main()
