"""Batch 71: the asset editor, step 1, "See the parts" (tools/asset_parts.py, and the Parts page of the review desk).

A small job folder is made here with four models: a man as MakeHuman hands him over (test_makehuman's small body with
MakeHuman's bone names, folded to ours, with a hat as the node clothes_fedora01, the face shapes eyeBlinkLeft and
eyeBlinkRight, and rig_clips' walk and blink), a crate (a prop), a meadow (a place, 30 m of ground), and a model that is
not a GLB at all; Godot's import copy of the man in .godot is left out. Then:
- asset_parts.py lists them with their kind, parts, face shapes and clips, characters first, and reads only the JSON;
- the desk's Parts page (headless Chrome) lists the same, opens the man, and as the batch's "done when" asks: he loses his
  hat (the picture changes, and comes back when the hat is ticked again), blinks (the lids move with the two sliders) and
  walks (the walk moves the bones; Stop puts them back).
MakeHuman itself needs Blender and MPFB, which this cloud machine doesn't have, so the man is the small stand-in body;
the page and the steps are the same for a real one. The desk part needs Chrome, node and puppeteer-core (skipped without).
"""
import json, os, shutil, subprocess as sp, sys, tempfile, unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(STUDIO / 'tools'))
import asset_parts as AP  # noqa: E402
import makehuman as mh  # noqa: E402
import rig_clips as rc  # noqa: E402
import test_makehuman as TM  # noqa: E402
from test_pages import have_browser  # noqa: E402

BOX = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]],
               np.uint16)


def box(lo, hi):
    return np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], np.float32)


def add_mesh(doc, binc, name, pts, colour, joint=None):
    pos = rc.add_accessor(doc, binc, pts, 'VEC3')
    doc['accessors'][pos].update(min=pts.min(0).tolist(), max=pts.max(0).tolist())
    nor = rc.add_accessor(doc, binc, pts - pts.mean(0), 'VEC3')
    doc['accessors'].append({'bufferView': mh.add_view(doc, binc, BOX.tobytes()), 'componentType': 5123, 'count': BOX.size, 'type': 'SCALAR'})
    att = {'POSITION': pos, 'NORMAL': nor}
    if joint is not None:
        j = np.zeros((len(pts), 4), np.uint8)
        j[:, 0] = joint
        doc['accessors'].append({'bufferView': mh.add_view(doc, binc, j.tobytes()), 'componentType': 5121, 'count': len(pts), 'type': 'VEC4'})
        att['JOINTS_0'] = len(doc['accessors']) - 1
        w = np.zeros((len(pts), 4), np.float32)
        w[:, 0] = 1
        att['WEIGHTS_0'] = rc.add_accessor(doc, binc, w, 'VEC4')
    doc.setdefault('materials', []).append({'name': name, 'pbrMetallicRoughness': {'baseColorFactor': colour, 'metallicFactor': 0}})
    doc['meshes'].append({'name': name, 'primitives': [{'attributes': att, 'indices': len(doc['accessors']) - 3 if joint is not None else
                                                        len(doc['accessors']) - 1, 'material': len(doc['materials']) - 1}]})
    node = {'name': name, 'mesh': len(doc['meshes']) - 1}
    if joint is not None:
        node['skin'] = 0
    doc['nodes'].append(node)
    doc['scenes'][0]['nodes'].append(len(doc['nodes']) - 1)


def man(path):
    """the small MakeHuman-like body with a hat, the blink shapes, a walk and a blink"""
    doc, binc = TM.person()
    head = [b[0] for b in TM.BONES].index('head')
    add_mesh(doc, binc, 'clothes_fedora01', box((-.14, 1.78, -.14), (.14, 1.95, .14)), [.55, .12, .1, 1], joint=head)
    mh.fold_bones(doc, binc)
    raw = Path(path).with_name('raw_' + Path(path).name)
    rc.write_glb(raw, doc, binc)
    r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'rig_clips.py'), str(raw), '--out', str(path), '--clips', 'walk,blink'],
               capture_output=True, text=True, timeout=300)
    raw.unlink()
    if r.returncode:
        raise AssertionError(r.stdout[-600:] + r.stderr[-600:])


def still(path, name, lo, hi, colour, ground=False):
    doc = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': []}], 'nodes': [], 'meshes': [], 'accessors': [], 'bufferViews': []}
    binc = bytearray()
    add_mesh(doc, binc, 'ground' if ground else name, box(lo, hi), colour)
    rc.write_glb(path, doc, binc)


def folder(d):
    d = Path(d)
    (d / 'models').mkdir(parents=True)
    man(d / 'models' / 'man.glb')
    (d / 'models' / '.godot' / 'imported').mkdir(parents=True)
    shutil.copy(d / 'models' / 'man.glb', d / 'models' / '.godot' / 'imported' / 'man.glb-1234.glb')
    (d / 'out' / 'props').mkdir(parents=True)
    still(d / 'out' / 'props' / 'crate.glb', 'part_box', (-.3, 0, -.3), (.3, .6, .3), [.5, .35, .2, 1])
    (d / 'out' / 'places').mkdir(parents=True)
    still(d / 'out' / 'places' / 'meadow.glb', 'meadow', (-15, -.1, -15), (15, 0, 15), [.3, .5, .2, 1], ground=True)
    (d / 'out' / 'broken.glb').write_text('not a model')
    return d


class Listing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.td = tempfile.mkdtemp()
        cls.d = folder(cls.td)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.td, ignore_errors=True)

    def test_every_model_with_its_parts_shapes_and_clips(self):
        got = AP.models([self.d, self.d / 'out'])
        self.assertEqual([(m['where'], m['kind']) for m in got],
                         [('models/man.glb', 'character'), ('out/props/crate.glb', 'prop'), ('out/places/meadow.glb', 'place'),
                          ('out/broken.glb', 'unreadable')])
        m = got[0]
        self.assertIn('body', m['parts'])
        self.assertIn('clothes_fedora01', m['parts'])
        self.assertEqual(m['shapes'], TM.SHAPES)
        self.assertEqual(m['clips'], ['walk', 'blink'])
        self.assertGreater(m['bones'], 20)
        self.assertEqual(got[1]['parts'], ['part_box'])
        self.assertEqual(got[1]['clips'], [])
        self.assertIn('not a GLB', got[3]['error'])

    def test_godot_copies_are_left_out(self):
        self.assertNotIn('.godot', json.dumps([m['where'] for m in AP.models([self.d])]))

    def test_the_command_line(self):
        r = sp.run([sys.executable, '-I', str(STUDIO / 'tools' / 'asset_parts.py'), 'list', str(self.d)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('models/man.glb: character', r.stdout)
        self.assertIn('clips: walk, blink', r.stdout)
        self.assertIn('PARTS: 4 models', r.stdout)


@unittest.skipUnless(have_browser(), 'needs Chrome, node and npm packages')
class DeskPage(unittest.TestCase):
    def test_the_man_loses_his_hat_blinks_and_walks(self):
        with tempfile.TemporaryDirectory() as t:
            d = folder(t)
            job = {'format': 'pipeline_job.v1', 'name': 'parts', 'title': 'Parts', 'out': (d / 'out').as_posix(),
                   'stages': [{'id': 'check', 'tool': 'python', 'cmd': ['{py}', '-c', 'print(1)'], 'outputs': []}]}
            (d / 'job.json').write_text(json.dumps(job), encoding='utf-8')
            srv = sp.Popen([sys.executable, '-I', str(STUDIO / 'tools' / 'review_desk.py'), str(d / 'job.json'), '--port', '0', '--no-window'],
                           stdout=sp.PIPE, stderr=sp.STDOUT, text=True, env=dict(os.environ, REVIEW_DESK_DRYRUN='1'))
            try:
                line = srv.stdout.readline()
                self.assertIn('http://127.0.0.1:', line, line)
                url = line.split(': ', 1)[1].strip()
                args = [url, 'models/man.glb', 'clothes_fedora01', 'walk', 'eyeBlinkLeft,eyeBlinkRight']
                if os.environ.get('PARTS_SHOTS'):
                    args += ['--shot', os.environ['PARTS_SHOTS']]
                r = sp.run(['node', str(HERE / 'desk_parts_page.mjs'), *args], capture_output=True, text=True, cwd=STUDIO, timeout=400)
            finally:
                srv.terminate(); srv.wait(20); srv.stdout.close()
        got = next((json.loads(x[5:]) for x in r.stdout.splitlines() if x.startswith('DESK ')), None)
        self.assertIsNotNone(got, r.stdout[-800:] + r.stderr[-800:])
        self.assertEqual(got['errors'], [])
        self.assertEqual(got['list'], ['models/man.glb', 'out/props/crate.glb', 'out/places/meadow.glb', 'out/broken.glb'])
        self.assertEqual(got['groups'], ['Characters', 'Props', 'Places', "Can't be read"])
        self.assertIn('clothes_fedora01', got['parts'])
        self.assertEqual(got['clips'], ['walk', 'blink'])
        self.assertEqual(got['shapes'], TM.SHAPES)
        h = got['hidden']
        self.assertFalse(h['box'])
        self.assertGreater(h['changed'], 300, 'the hat is gone from the picture')
        self.assertLess(h['back'], 20, 'ticked again, the picture is as before')
        s = got['shaped']
        self.assertEqual(s['moved'], 8, 'the four points of each eye, and nothing else')
        self.assertAlmostEqual(s['most'], 0.02, places=3)
        p = got['played']
        self.assertGreater(p['moved'], 0.05, 'the walk moves the bones (metres)')
        self.assertGreater(p['between'], 0.02, 'and keeps moving them')
        self.assertLess(p['after_stop'], 1e-4, 'Stop puts the man back in his rest pose')


if __name__ == '__main__':
    unittest.main()
