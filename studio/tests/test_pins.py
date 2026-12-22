"""tools/check_pins.py: the Mesh2Motion clips are checked against their list of hashes, and a machine without them passes"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
import check_pins as CP  # noqa: E402


class Clips(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.old = os.environ.get('MESH2MOTION_CLIPS')
        lock = json.loads(CP.LOCK.read_text(encoding='utf-8'))
        self.lock = {'clips': lock['clips']}
        self.want = CP.read_list(STUDIO / lock['clips'][0]['list_file'])

    def tearDown(self):
        shutil.rmtree(self.tmp)
        if self.old is None:
            os.environ.pop('MESH2MOTION_CLIPS', None)
        else:
            os.environ['MESH2MOTION_CLIPS'] = self.old

    def run_on(self, folder):
        os.environ['MESH2MOTION_CLIPS'] = str(folder)
        return CP.verify_clips(self.lock)

    def test_the_list_is_pinned_and_covers_every_body(self):
        c = self.lock['clips'][0]
        self.assertEqual(c['files'], len(self.want))
        self.assertEqual(CP.sha256(STUDIO / c['list_file']), c['list_sha256'])
        bodies = {n.split('/')[0] for n in self.want if '/' in n}
        self.assertTrue({'human', 'fox', 'horse', 'bird', 'dragon', 'kaiju'} <= bodies)

    def test_a_machine_without_the_clips_still_matches(self):
        problems, rows = self.run_on(self.tmp / 'nowhere')
        self.assertEqual(problems, [])
        self.assertTrue(rows[0]['ok'] and rows[0]['skipped'])

    def test_a_changed_missing_or_extra_clip_is_named(self):
        real = Path(CP.P('MESH2MOTION_CLIPS', str(STUDIO.parent / 'dl' / 'anim' / 'cc0_clips')))
        if not real.is_dir():
            self.skipTest(f'no Mesh2Motion clips at {real}')
        here = self.tmp / 'clips'
        shutil.copytree(real, here)
        self.assertEqual(self.run_on(here)[0], [])
        (here / 'bird' / 'flap.glb').write_bytes(b'not the clip')
        (here / 'bird' / 'death.glb').unlink()
        (here / 'bird' / 'mine.glb').write_bytes(b'x')
        problems, rows = self.run_on(here)
        text = ' '.join(problems)
        self.assertFalse(rows[0]['ok'])
        for words in ('1 missing: bird/death.glb', '1 not pinned: bird/mine.glb', '1 changed: bird/flap.glb'):
            self.assertIn(words, text)


if __name__ == '__main__':
    unittest.main()
