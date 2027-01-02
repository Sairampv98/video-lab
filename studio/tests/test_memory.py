"""Spec memory (spec/memory/SPEC.md), batch 86: a new session learns what exists from a few short files that stay true.

M1  docs/CAPABILITIES.md, at most 150 lines, names every file and folder of studio/tools once
M2  docs/NOW.md, at most 40 lines, with the day it was written
M3  AGENTS.md rule 6: read NOW.md, spec/INDEX.md and the part, then say what exists, why, and what it will not do
M4  newpc_check.py fails, and names the tool, when a tool's line is taken out; also on a missing file and a long file
M5  the batch rules say that NOW.md and CAPABILITIES.md change in the batch's commit
Run: python -m unittest tests.test_memory
"""
import re
import sys
import unittest
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
ROOT = STUDIO.parent
sys.path.insert(0, str(STUDIO / 'tools'))
import newpc_check as NC  # noqa: E402

FILES = NC.tracked()
READ = lambda d: (ROOT / d).read_text(encoding='utf-8')


class Memory(unittest.TestCase):
    def test_m1_m2_m4_the_files_are_there_short_and_true(self):
        self.assertEqual(NC.memory(FILES), [])
        self.assertLessEqual(len(READ('docs/CAPABILITIES.md').splitlines()), 150)
        self.assertLessEqual(len(READ('docs/NOW.md').splitlines()), 40)
        self.assertRegex(READ('docs/NOW.md'), r'Updated: \d{4}-\d\d-\d\d')

    def test_m4_a_tool_left_out_is_named(self):
        cap = READ('docs/CAPABILITIES.md')
        line = next(x for x in cap.splitlines() if '`accel.py`' in x)
        got = NC.memory(FILES, read=lambda d: cap.replace(line, line.replace('`accel.py`', 'accel')) if d == 'docs/CAPABILITIES.md' else READ(d))
        self.assertTrue(any('accel.py' in x and '0 times' in x for x in got), got)

    def test_m4_a_tool_named_twice_a_missing_file_and_a_long_file_fail(self):
        cap = READ('docs/CAPABILITIES.md') + '\nAgain: `voice.py`, and `tools/no_such_tool.py`.\n' + '\n' * 150
        got = NC.memory(FILES, read=lambda d: cap if d == 'docs/CAPABILITIES.md' else READ(d))
        self.assertTrue(any('voice.py 2 times' in x for x in got), got)
        self.assertTrue(any('no_such_tool.py' in x for x in got), got)
        self.assertTrue(any('lines, at most 150' in x for x in got), got)

    def test_m2_a_batch_that_ends_on_an_old_now_fails(self):
        old = re.sub(r'Updated: \S+', 'Updated: 2026-12-01', READ('docs/NOW.md'))
        read = lambda d: old if d == 'docs/NOW.md' else READ(d)
        got = NC.memory(FILES, ['spec/CLOUD_START.md'], '2027-01-01', read)
        self.assertTrue(any('NOW.md is older than a day' in x for x in got), got)
        self.assertEqual(NC.memory(FILES, ['studio/tools/voice.py'], '2027-01-01', read), [], 'only the end of a batch asks for it')

    def test_m3_m5_the_rules_are_written(self):
        agents = READ('AGENTS.md')
        self.assertRegex(agents, r'(?m)^6\. .*docs/NOW\.md.*spec/INDEX\.md')
        self.assertIn('docs/NOW.md', READ('spec/CLOUD_START.md'))
        self.assertIn('docs/CAPABILITIES.md', READ('spec/CLOUD_START.md'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
