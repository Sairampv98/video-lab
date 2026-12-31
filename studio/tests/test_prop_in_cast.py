"""A prop may stand in a scene's cast ({"id": "lantern", "at": [0, 0]}); it has no voice, no face and no lips.

Found by the full run of 31 December 2026: the script check allowed it, the shots step stopped with KeyError."""
import json, sys, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'tools'))
import script3d as S  # noqa: E402


class PropInCast(unittest.TestCase):
    def test_a_prop_says_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'voice').mkdir()
            (Path(d) / 'voice' / 's05.timing.json').write_text(json.dumps({'words': []}))
            s = SimpleNamespace(characters={'idris': {'id': 'idris', 'who': 'Idris'}})
            sc = {'id': 's05', 'vo': [{'who': 'Narrator', 'text': 'Only the lantern showed the way.'}]}
            self.assertEqual(S.voice_windows(s, sc, {'id': 'lantern', 'at': [0, 0]}, Path(d), 0.5, 0.2), [])


if __name__ == '__main__':
    unittest.main()
