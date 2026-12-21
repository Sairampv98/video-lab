"""A floor plan picture to a room's walls (tools/floorplan.py, decision 15): walls where the lines are dark, a door where
a line has a gap, a window (a sill and a lintel) where it is grey, and a floor under the walls.

Run: <venv python> -m unittest tests.test_floorplan
"""
import sys, tempfile, unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools'))
import floorplan as F  # noqa: E402
from rig_clips import read_glb  # noqa: E402
from layers import acc_read  # noqa: E402


def plan(path):
    from PIL import Image, ImageDraw
    im = Image.new('L', (800, 600), 255)
    d = ImageDraw.Draw(im)
    d.rectangle([50, 50, 750, 550], outline=0, width=14)
    d.rectangle([380, 544, 470, 556], fill=255)          # a door in the front wall
    d.rectangle([150, 44, 300, 57], fill=150)            # a window in the back wall
    im.save(path)


class T(unittest.TestCase):
    def test_room(self):
        with tempfile.TemporaryDirectory() as d:
            plan(Path(d) / 'plan.png')
            rep = F.build(Path(d) / 'plan.png', Path(d) / 'room.glb', width_m=8.0, height_m=2.8)
            self.assertEqual(rep['window_boxes'], 1)
            self.assertLessEqual(rep['wall_boxes'], 14, 'straight walls stay a few boxes')
            doc, binc = read_glb(Path(d) / 'room.glb')
            pos = {m['name']: acc_read(doc, binc, m['primitives'][0]['attributes']['POSITION']) for m in doc['meshes']}
            w, fl = pos['walls'], pos['floor']
            self.assertAlmostEqual(w[:, 1].max(), 2.8, places=3)
            self.assertAlmostEqual(w[:, 0].max() - w[:, 0].min(), 7.0, delta=0.1)       # 700 px of 800 at 8 m
            self.assertAlmostEqual(fl[:, 0].max() - fl[:, 0].min(), 7.0, delta=0.1)     # the floor stops at the walls
            # the door: no wall at its middle on the front wall (+Z side), full height either side
            front = w[w[:, 2] > 2.4]
            door_x = (425 - 400) / 800 * 8.0
            self.assertFalse(np.any((np.abs(front[:, 0] - door_x) < 0.3)), 'the door gap is open')

    def test_empty_plan(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            Image.new('L', (100, 100), 255).save(Path(d) / 'p.png')
            with self.assertRaises(SystemExit):
                F.build(Path(d) / 'p.png', Path(d) / 'r.glb', width_m=4)


if __name__ == '__main__':
    unittest.main()
