"""tools/kit_fist.py: the fist of the film clips closes on astra's kit hands (batch 80).

rig_clips.py's fist (the hand of its point clip, the fist of hand_views.py) left the kit hands loose: the fingertips 1.5 to 4 cm off
the palm and the thumb out to the side. Measured here on the mesh itself, posed by the clip that rig_clips.py writes:
- the gap from each fingertip (the point of the last finger bone farthest from its joint) to the skin of the palm;
- that the end of the thumb lies on the index or middle finger, not off to the side of the hand.
The CC0 walker is built with sheet3d and the kit hands (about a minute; skipped without sheet3d). A model without the kit hand
gets the same clips, byte for byte, as without kit_fist.py.

Run: <venv python> -m unittest tests.test_kit_fist
"""
import json, shutil, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(STUDIO / 'tools'))
import script3d as S      # noqa: E402
import rig_clips as rc    # noqa: E402
import kit_fist           # noqa: E402

SAMPLE = STUDIO / 'projects' / 'cc0_sample'
GAP_MM = 6.0             # a closed fist: every fingertip on the palm (the loose one: 16 to 37 mm)
THUMB_MM = 4.0           # the thumb's last bone on the index or middle finger (the loose one: 17 mm off)


def worlds(doc, local):
    """world matrices of every node with the local rotations `local` ({node: quaternion}) in place of the rest"""
    rig = rc.Rig(doc)
    out = {}

    def w(i):
        if i not in out:
            m = rc.local_matrix(doc['nodes'][i]).copy()
            if i in local:
                m[:3, :3] = rc.q_mat(local[i]) * np.linalg.norm(m[:3, :3], axis=0)
            p = rig.parent.get(i)
            out[i] = m if p is None else w(p) @ m
        return out[i]
    for i in range(len(doc['nodes'])):
        w(i)
    return out


def hand(doc, binc, local, side='r'):
    """the hand mesh of one side, posed and at rest, in the hand bone's own frame; and the bone each point follows most"""
    skin = doc['skins'][0]
    J = skin['joints']
    names = [doc['nodes'][j]['name'] for j in J]
    ibm = rc.accessor(doc, binc, skin['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
    W, W0 = worlds(doc, local), worlds(doc, {})
    node = next(i for i, n in enumerate(doc['nodes']) if n.get('name') == f'hand_{side}' and 'mesh' in n)
    pr = doc['meshes'][doc['nodes'][node]['mesh']]['primitives'][0]
    P = rc.accessor(doc, binc, pr['attributes']['POSITION']).astype(float)
    JJ = rc.accessor(doc, binc, pr['attributes']['JOINTS_0']).astype(int)
    WW = rc.accessor(doc, binc, pr['attributes']['WEIGHTS_0']).astype(float)
    M = np.stack([W[j] @ ibm[k] for k, j in enumerate(J)])
    Ph = np.c_[P, np.ones(len(P))]
    out = sum(WW[:, c:c + 1] * np.einsum('vij,vj->vi', M[JJ[:, c]], Ph)[:, :3] for c in range(4))
    h = J[names.index(f'hand_{side}')]
    to, to0 = np.linalg.inv(W[h]), np.linalg.inv(W0[h])
    posed = (np.c_[out, np.ones(len(out))] @ to.T)[:, :3]
    bind = np.linalg.inv(ibm[names.index(f'hand_{side}')])
    rest = (Ph @ bind.T @ to0.T)[:, :3]
    dom = np.array(names)[JJ[np.arange(len(JJ)), WW.argmax(1)]]
    joint = {n: (to0 @ W0[j][:, 3])[:3] for n, j in zip(names, J)}
    return posed, rest, dom, joint


def fist_measures(doc, binc, local, fingers, side='r'):
    """{finger: mm from its tip to the palm}, mm from the thumb's last bone to the index and middle fingers"""
    posed, rest, dom, joint = hand(doc, binc, local, side)
    palm_n = rc.find_hands(rc.Rig(doc))[side]['palm']
    rig = rc.Rig(doc)
    h = rig.world[rig.idx(f'hand_{side}')]
    palm_n = np.linalg.inv(h[:3, :3]) @ palm_n
    palm_n /= np.linalg.norm(palm_n)
    own = dom == f'hand_{side}'
    palm = own & (rest @ palm_n > np.median(rest[own] @ palm_n))        # the palm's half of the hand's own skin
    gaps = {}
    for f in fingers:
        m = np.flatnonzero(dom == f'{f}_3_{side}')
        tip = m[np.argmax(np.linalg.norm(rest[m] - joint[f'{f}_3_{side}'], axis=1))]
        gaps[f] = float(np.min(np.linalg.norm(posed[palm] - posed[tip], axis=1))) * 1000
    fing = np.isin(dom, [f'{f}_{k}_{side}' for f in ('index', 'middle') for k in (1, 2, 3)])
    thumb = dom == f'thumb_3_{side}'
    return gaps, float(cKDTree(posed[fing]).query(posed[thumb])[0].min()) * 1000


def clip_frame(path, clip, out):
    """the rotations of a clip of rig_clips.py, half way through, made from the model at `path`"""
    r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'rig_clips.py'), str(path), '--out', str(out), '--clips', clip],
               capture_output=True, text=True, timeout=600)
    if r.returncode:
        raise AssertionError(r.stdout[-800:] + r.stderr[-800:])
    doc, binc = rc.read_glb(out)
    an = next(a for a in doc['animations'] if a['name'] == clip)
    local = {}
    for ch in an['channels']:
        if ch['target']['path'] == 'rotation':
            v = rc.accessor(doc, binc, an['samplers'][ch['sampler']]['output'])
            local[ch['target']['node']] = v[len(v) // 2]
    return doc, binc, local


class KitFist(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        exe = S.prog('SHEET3D', S.BIN / f'sheet3d{S.EXE}')
        if not Path(exe).exists():
            raise unittest.SkipTest('no sheet3d')
        cls.tmp = Path(tempfile.mkdtemp())
        proj = cls.tmp / 'proj'
        (proj / 'edits').mkdir(parents=True)
        shutil.copytree(SAMPLE / 'bones', proj / 'bones')
        walker = [c for c in json.loads((SAMPLE / 'script.json').read_text(encoding='utf-8'))['characters'] if c['id'] == 'walker']
        (proj / 'script.json').write_text(json.dumps(dict(format='video_script.v1', id='kit_fist', title='kit fist', props=[], scenes=[],
                                                          characters=walker)), encoding='utf-8')
        (proj / 'edits' / 'walker.json').write_text(json.dumps({'format': 'character_edit.v1', 'hands': {'preset': 'man', 'mesh': 'film'}}),
                                                    encoding='utf-8')
        r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'script3d.py'), 'models', str(proj / 'script.json'),
                    '--pictures', str(SAMPLE / 'sample_pictures'), '--out', str(cls.tmp / 'out')], capture_output=True, text=True, timeout=1800)
        cls.built = cls.tmp / 'out' / 'work' / 'models' / 'walker'
        if r.returncode or not (cls.built / 'rigged.glb').exists():
            raise AssertionError(r.stdout[-1500:] + r.stderr[-800:])

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(getattr(cls, 'tmp', ''), ignore_errors=True)

    def test_the_point_clip_closes_the_fist(self):
        doc, binc, local = clip_frame(self.built / 'rigged.glb', 'point', self.tmp / 'point.glb')
        gaps, thumb = fist_measures(doc, binc, local, ('middle', 'ring', 'pinky'))
        for f, g in gaps.items():
            self.assertLess(g, GAP_MM, f'{f}: the tip is {g:.1f} mm from the palm')
        self.assertLess(thumb, THUMB_MM, f'the thumb is {thumb:.1f} mm from the index and middle fingers')

    def test_both_hands_close(self):
        doc, binc, local = clip_frame(self.built / 'rigged.glb', 'point', self.tmp / 'point_l.glb')
        rig = rc.Rig(doc)
        kit_fist.read(rig, doc, binc)
        fist = {}
        for f, chain in rc.find_hands(rig)['l']['chains'].items():         # the left hand is not in the point clip: pose it by the kit's fist
            for j, d in kit_fist.turns(rig, f, chain):
                fist[j] = rc.q_mul(rig.rest_rot(j), d)
        gaps, thumb = fist_measures(doc, binc, fist, ('index', 'middle', 'ring', 'pinky'), 'l')
        for f, g in gaps.items():
            self.assertLess(g, GAP_MM, f'left {f}: the tip is {g:.1f} mm from the palm')
        self.assertLess(thumb, THUMB_MM, f'left thumb {thumb:.1f} mm from the fingers')

    def test_without_the_kit_hand_byte_for_byte(self):
        src = self.built / 'before_hands.glb'
        doc, binc = rc.read_glb(src)
        self.assertNotIn('hand_mesh', doc.get('extras') or {})
        with_, without = self.tmp / 'with.glb', self.tmp / 'without.glb'
        clip_frame(src, 'point', with_)
        read, close = kit_fist.read, kit_fist.close
        kit_fist.read, kit_fist.close = (lambda rig, d, b: {}), (lambda *a: False)
        try:
            old = sys.argv
            sys.argv = ['rig_clips.py', str(src), '--out', str(without), '--clips', 'point']
            rc.main()
        finally:
            sys.argv, kit_fist.read, kit_fist.close = old, read, close
        self.assertEqual(with_.read_bytes(), without.read_bytes())


if __name__ == '__main__':
    unittest.main()
