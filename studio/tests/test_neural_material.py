"""A material drawn by a small neural network (tools/neural_material, cloud batch 72): the Godot shader that make_shader.py writes
does the same sums as decode.py, within 2 of 255, on a made-up material (random_net.py: no training needed)."""
import json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

import numpy as np
from PIL import Image

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
from paths import P

HERE = STUDIO / 'tools' / 'neural_material'
ADDON = STUDIO / 'tools' / 'tinynedo' / 'godot_addon'


def godot():
    try:
        g = P('GODOT')
    except (KeyError, SystemExit, Exception):
        return None
    return g if g and Path(g).is_file() else None


class MadeUp(unittest.TestCase):
    def test_a_made_up_material_has_the_shape_of_a_trained_one(self):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run([sys.executable, str(HERE / 'random_net.py'), d, '64', '16'], check=True)
            net = json.loads((Path(d) / 'net.json').read_text())
            self.assertEqual([np.array(l['w']).shape for l in net['layers']], [(32, 20), (32, 32), (7, 32)])
            self.assertEqual(Image.open(Path(d) / 'a0.png').size, (64, 64))
            self.assertEqual(Image.open(Path(d) / 'b1.png').mode, 'RGBA')
            subprocess.run([sys.executable, str(HERE / 'decode.py'), d, '64'], check=True)
            c = np.asarray(Image.open(Path(d) / 'decoded_color.png'), np.float32)
            self.assertGreater(c.std(), 5, 'not one flat colour')


@unittest.skipUnless(godot(), 'Godot is not installed (GODOT in studio.env)')
class InGodot(unittest.TestCase):
    def test_the_shader_draws_what_decode_py_draws(self):
        work = Path(tempfile.mkdtemp(prefix='neural_'))
        try:
            m = work / 'material'
            subprocess.run([sys.executable, str(HERE / 'random_net.py'), str(m), '256', '64', '3'], check=True)
            subprocess.run([sys.executable, str(HERE / 'decode.py'), str(m), '256'], check=True)
            subprocess.run([sys.executable, str(HERE / 'make_shader.py'), str(m), str(m / 'neural_raw.gdshader'), '--raw'], check=True)
            subprocess.run([sys.executable, str(HERE / 'make_shader.py'), str(m), str(m / 'neural.gdshader')], check=True)
            self.assertIn('NORMAL_MAP', (m / 'neural.gdshader').read_text())
            p = work / 'project'
            shutil.copytree(ADDON, p / 'addons' / 'godot_tinynedo')
            (p / 'project.godot').write_text('config_version=5\n[application]\nconfig/name="neural material test"\n', encoding='utf-8')
            r = subprocess.run([str(godot()), '--path', str(p), '--script', 'res://addons/godot_tinynedo/fast/selftest.gd', '--', 'neural', str(m), '256'],
                               capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=300)
            log = r.stdout + r.stderr
            self.assertIn('"error":""', log, log[-1500:])
            self.assertNotIn('SHADER ERROR', log)
            for n in ('color', 'normal', 'rough'):
                want = np.asarray(Image.open(m / f'decoded_{n}.png').convert('RGB'), np.int16)
                got = np.asarray(Image.open(m / f'godot_{n}.png').convert('RGB'), np.int16)
                self.assertLessEqual(int(np.abs(want - got).max()), 2, f'{n}: the shader and decode.py differ by more than 2 of 255')
                self.assertGreater(float(want.std()), 5)
        finally:
            shutil.rmtree(work, ignore_errors=True)


if __name__ == '__main__':
    unittest.main()
