"""studio/tools/colab_godot: what can be checked without Colab."""
import importlib.util
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / 'tools' / 'colab_godot'


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f'{name}.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class ColabGodot(unittest.TestCase):
    def test_the_notebook_holds_the_module_as_it_is(self):
        there = json.loads((HERE / 'godot_on_colab.ipynb').read_text(encoding='utf-8'))
        self.assertEqual(there, load('make_notebook').notebook(), 'run make_notebook.py')

    def test_pack_leaves_out_the_cache(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'p'
            for f in ('project.godot', 'a/b.gd', '.godot/x.bin', '.git/config'):
                (p / f).parent.mkdir(parents=True, exist_ok=True)
                (p / f).write_text('x')
            load('colab_godot').pack(p, p / 'project.zip')
            with zipfile.ZipFile(p / 'project.zip') as z:
                self.assertEqual(sorted(z.namelist()), ['a/b.gd', 'project.godot'])

    def test_pack_wants_a_project(self):
        with tempfile.TemporaryDirectory() as d, self.assertRaises(SystemExit):
            load('colab_godot').pack(d, Path(d) / 'x.zip')


if __name__ == '__main__':
    unittest.main()
