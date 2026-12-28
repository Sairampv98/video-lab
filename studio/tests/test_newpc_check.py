"""tools/newpc_check.py: the repo passes, and each thing a new computer would not have is found."""
import copy, json, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import newpc_check as n


class NewPc(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = n.tracked(); cls.known = json.loads(n.KNOWN.read_text(encoding='utf-8'))

    def test_repo_passes(self):
        self.assertEqual(n.check(self.files, self.known), [])

    def test_each_kind_is_found(self):
        k = copy.deepcopy(self.known); path = next(iter(k['paths']))
        k['paths'][path] -= 1; k['packages'].pop('numpy'); k['settings'].remove('GODOT'); k['node'] = 'x'
        bad = '\n'.join(n.check(self.files, k))
        for word in (path, 'imports numpy', 'GODOT is new', 'package-lock.json changed'): self.assertIn(word, bad)


if __name__ == '__main__': unittest.main()
