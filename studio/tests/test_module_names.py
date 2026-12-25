"""A test helper and a tool must not share a name: both folders are on the import path, so one would hide the other.

It happened on 25 Dec 2026: the new tools/synth.py hid tests/synth.py (now synth_clips.py), and two test modules broke.
Run: <venv python> -m unittest tests.test_module_names
"""
import unittest
from pathlib import Path

STUDIO = Path(__file__).resolve().parent.parent


def shared(tests, tools):
    return sorted({p.stem for p in Path(tests).glob('*.py')} & {p.stem for p in Path(tools).glob('*.py')} - {'__init__'})


class ModuleNames(unittest.TestCase):
    def test_no_name_in_both_folders(self):
        self.assertEqual(shared(STUDIO / 'tests', STUDIO / 'tools'), [], 'rename one of the two files')


if __name__ == '__main__':
    unittest.main()
