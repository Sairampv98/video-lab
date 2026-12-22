"""Offline tests for tools/gen3d.py and tools/accel.py with a stand-in generator (no model weights needed).

Run: <venv python> -I tests/test_gen3d.py
"""
import json, os, struct, sys, tempfile, unittest
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
sys.path.insert(0, str(STUDIO / 'tests'))


def glb(path, scale=2.0):
    """a box from -1..1 (x, z) and 0..scale (y)"""
    import numpy as np
    v = np.array([[x, y, z] for x in (-1, 1) for y in (0, scale) for z in (-1, 1)], '<f4')
    f = np.array([0, 1, 3, 0, 3, 2, 4, 6, 7, 4, 7, 5], '<u2')
    binc = v.tobytes() + f.tobytes()
    doc = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0}],
           'meshes': [{'primitives': [{'attributes': {'POSITION': 0}, 'indices': 1}]}],
           'buffers': [{'byteLength': len(binc)}],
           'bufferViews': [{'buffer': 0, 'byteOffset': 0, 'byteLength': 96}, {'buffer': 0, 'byteOffset': 96, 'byteLength': 24}],
           'accessors': [{'bufferView': 0, 'componentType': 5126, 'count': 8, 'type': 'VEC3', 'min': [-1, 0, -1], 'max': [1, scale, 1]},
                         {'bufferView': 1, 'componentType': 5123, 'count': 12, 'type': 'SCALAR'}]}
    j = json.dumps(doc).encode(); j += b' ' * (-len(j) % 4)
    body = struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(binc), b'BIN\0') + binc
    Path(path).write_bytes(struct.pack('<4sII', b'glTF', 2, 12 + len(body)) + body)


FAKE = r'''import sys, os, shutil
args = sys.argv[1:]
out = args[args.index("--out-dir") + 1]
os.makedirs(os.path.join(out, "0"), exist_ok=True)
open(os.path.join(out, "0", "device.txt"), "w").write(args[args.index("--device") + 1])
shutil.copyfile(os.path.join(os.path.dirname(__file__), "weights", "box.glb"), os.path.join(out, "0", "mesh.glb"))
'''


class T(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        os.environ['GEN3D_DIR'] = str(self.tmp / 'gen3d')
        reg = {'backends': {'fake': {'name': 'Fake', 'tasks': ['image_to_3d'], 'licence': 'test', 'repo': '-', 'devices': ['cuda', 'cpu'],
                                     'needs': ['run.py', 'weights/box.glb'],
                                     'cmd': ['{py}', '{dir}/run.py', '{image}', '--out-dir', '{work}', '--device', '{device}'],
                                     'output': '{work}/0/mesh.glb'},
                            'gpu_only': {'name': 'GPU only', 'tasks': ['text_to_3d'], 'licence': 'test', 'repo': '-', 'devices': ['cuda'],
                                         'needs': ['run.py'], 'cmd': ['{py}', '{dir}/run.py'], 'output': '{work}/x.glb'}}}
        (self.tmp / 'extra.json').write_text(json.dumps(reg))
        os.environ['GEN3D_EXTRA'] = str(self.tmp / 'extra.json')
        import gen3d
        self.G = gen3d

    def tearDown(self):
        for k in ('GEN3D_DIR', 'GEN3D_EXTRA'):
            os.environ.pop(k, None)

    def test_ready_only_when_its_files_are_there(self):
        st = {g['id']: g for g in self.G.list_all(probe=False)['generators']}
        self.assertFalse(st['fake']['ready'])
        self.assertIn('triposr', st)
        d = self.tmp / 'gen3d' / 'fake'
        (d / 'weights').mkdir(parents=True)
        (d / 'run.py').write_text(FAKE)
        self.assertEqual(self.G.status('fake', self.G.registry()['fake'])['missing'], ['weights/box.glb'])
        glb(d / 'weights' / 'box.glb')
        self.assertTrue(self.G.status('fake', self.G.registry()['fake'])['ready'])

    def test_run_picks_the_device_and_fits_the_height(self):
        d = self.tmp / 'gen3d' / 'fake'
        (d / 'weights').mkdir(parents=True)
        (d / 'run.py').write_text(FAKE)
        glb(d / 'weights' / 'box.glb', scale=2.0)
        img = self.tmp / 'front.png'
        img.write_bytes(b'x')
        out = self.tmp / 'out' / 'm.glb'
        info = self.G.run('fake', image=str(img), out=out, log=lambda *_: None)
        self.assertEqual(info['device'], 'cpu')          # no torch here: the CPU
        self.assertTrue(out.exists())
        self.assertTrue(json.loads(out.with_suffix('.gen3d.json').read_text())['generator'] == 'fake')
        k = self.G.fit_height(out, self.tmp / 'fit.glb', 1.2)
        self.assertAlmostEqual(k, 0.6)
        b = (self.tmp / 'fit.glb').read_bytes()
        doc = json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]])
        root = doc['nodes'][doc['scenes'][0]['nodes'][0]]
        self.assertEqual(root['name'], 'fit_height')
        self.assertEqual(root['translation'][1], 0.0)

    def test_refuses_what_it_cannot_do(self):
        with self.assertRaises(SystemExit):                       # not set up
            self.G.run('fake', image='x.png', out=self.tmp / 'm.glb')
        d = self.tmp / 'gen3d' / 'gpu_only'
        d.mkdir(parents=True)
        (d / 'run.py').write_text('')
        with self.assertRaises(SystemExit) as e:                  # needs a GPU that is not here
            self.G.run('gpu_only', prompt='a deer', out=self.tmp / 'm.glb', device='cpu')
        self.assertIn('needs cuda', str(e.exception))
        with self.assertRaises(SystemExit):                       # wrong input for the task
            self.G.run('gpu_only', image='x.png', out=self.tmp / 'm.glb')

    def test_several_pictures_reach_a_generator_that_takes_them(self):
        reg = json.loads((self.tmp / 'extra.json').read_text())
        reg['backends']['many'] = {'name': 'Many', 'tasks': ['image_to_3d'], 'licence': 'test', 'repo': '-', 'devices': ['cpu'], 'needs': ['run.py'],
                                   'cmd': ['{py}', '{dir}/run.py', '{work}/x.glb', '{images}'], 'output': '{work}/x.glb'}
        reg['backends']['one'] = {**reg['backends']['many'], 'cmd': ['{py}', '{dir}/run.py', '{work}/x.glb', '{image}']}
        (self.tmp / 'extra.json').write_text(json.dumps(reg))
        pics = [self.tmp / f'{n}.png' for n in ('front', 'left', 'back')]
        for i in ('many', 'one'):
            (self.tmp / 'gen3d' / i).mkdir(parents=True)
            (self.tmp / 'gen3d' / i / 'run.py').write_text('import sys; open(sys.argv[1], "w").write("|".join(sys.argv[2:]))')
        for i, want in (('many', pics), ('one', pics[:1])):
            info = self.G.run(i, image=pics, out=self.tmp / f'{i}.glb', device='cpu', log=lambda *_: None)
            self.assertEqual((self.tmp / f'{i}.glb').read_text(), '|'.join(str(p.resolve()) for p in want))
            self.assertEqual(info['image'], [str(p.resolve()) for p in want] if len(want) > 1 else str(want[0].resolve()))

    def test_best_device_order(self):
        import accel
        self.assertEqual(accel.best({'devices': [{'device': 'xpu'}, {'device': 'cuda'}]}), 'cuda')
        self.assertEqual(accel.best({'devices': [{'device': 'xpu'}]}, ['cuda', 'cpu']), 'cpu')
        self.assertEqual(accel.best({'devices': [], 'onnx_providers': ['OpenVINOExecutionProvider']}, ['npu', 'cpu']), 'npu')
        self.assertEqual(accel.best(None), 'cpu')
        self.assertEqual(accel.vendor_of('AMD Radeon(TM) Graphics'), 'amd')
        self.assertEqual(accel.vendor_of('NVIDIA GeForce RTX 4060'), 'nvidia')

    def test_skinned_or_not(self):
        import script3d
        glb(self.tmp / 'box.glb')
        self.assertFalse(script3d.glb_skinned(self.tmp / 'box.glb'))
        self.assertFalse(script3d.glb_skinned(self.tmp / 'missing.glb'))


if __name__ == '__main__':
    unittest.main(verbosity=1)
