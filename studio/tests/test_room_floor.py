"""Cloud batch 37: feet on a room's floor, not in it (tools/room.py floors, floor_at and props_of; script3d's Ground).

The floor stands LIFT (3 cm) above the ground at the room's middle, and characters, furniture and props were set on the
ground, 3 cm down in the floor. Now a scene's ground knows the rooms: inside one the height is its floor's.
- A standing character inside the sample room (on sloping land, turned 30 degrees) has its soles within 5 mm of the
  floor's top as the room's GLB has it; outside the room, on the ground as before.
- Furniture that is a prop of the script stands on the floor.
Run: <venv python> -m unittest tests.test_room_floor
"""
import json, struct, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'tools')]
import room as RM  # noqa: E402
import script3d as S  # noqa: E402
from test_room import sample_room  # noqa: E402


def floor_top(glb):
    """the highest point of the room GLB's floor (its own up is Y)"""
    b = Path(glb).read_bytes()
    n = struct.unpack_from('<I', b, 12)[0]
    d = json.loads(b[20:20 + n])
    mesh = next(m for m in d['meshes'] if m['name'] == 'floor' or d['materials'][m['primitives'][0]['material']]['name'] == 'floor')
    return d['accessors'][mesh['primitives'][0]['attributes']['POSITION']]['max'][1]


def sloping():
    """land rising 10 cm a metre to +x"""
    z = [[0.1 * (-10 + i) for i in range(21)] for _ in range(21)]
    return S.Ground(-10, -10, 1.0, 21, 21, z)


class RoomFloor(unittest.TestCase):
    def setUp(self):
        _, self.r = sample_room()
        self.r = dict(self.r, furniture=self.r.get('furniture', []) + [{'name': 'lamp', 'prop': 'lamp', 'at': [-0.5, 0.4]}])
        self.g = sloping()
        self.at, self.turn = (2.0, 1.0), 30
        self.room_z = self.g.at(*self.at)
        objects = [{'id': 'study', 'kind': 'set_piece', 'pos': [*self.at, self.room_z], 'rot': [0, 0, self.turn]}]
        self.g.floors = RM.floors([{'id': 'study', 'room': self.r}], objects)
        with tempfile.TemporaryDirectory() as t:
            RM.build(self.r, Path(t) / 'room.glb')
            self.top = self.room_z + floor_top(Path(t) / 'room.glb')

    def stand(self, x, y):
        pos, _ = S.char_track({'at': [x, y]}, {'height_m': 1.7}, self.g, 2.0, 0.0)
        return pos[0][1][2]

    def test_a_character_inside_stands_on_the_floor(self):
        for x, y in ((2.0, 1.0), (2.8, 1.6), (1.3, 0.6)):
            self.assertLess(abs(self.stand(x, y) - self.top), 0.005, (x, y))

    def test_a_character_outside_stands_on_the_ground(self):
        for x, y in ((-4.0, 1.0), (7.0, -3.0)):
            self.assertAlmostEqual(self.stand(x, y), sloping().at(x, y), places=3)

    def test_props_stand_on_the_floor(self):
        (_, _, pos, _), = RM.props_of(self.r, self.at, self.turn, self.room_z)
        self.assertLess(abs(pos[2] - self.top), 0.005)


if __name__ == '__main__':
    unittest.main(verbosity=2)
