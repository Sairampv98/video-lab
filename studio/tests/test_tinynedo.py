"""Our Godot plugin for tinyNeDO (tools/tinynedo): the vendored files are unmodified, and cloth, a soft ball and hair do
what they must on this computer's GPU. Godot needs a window for that, so a small one shows for a few seconds."""
import hashlib, json, os, re, shutil, subprocess, sys, tempfile, unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
from paths import P

ADDON = STUDIO / 'tools' / 'tinynedo' / 'godot_addon'


def godot():
    try:
        g = P('GODOT')
    except (KeyError, SystemExit, Exception):
        return None
    return g if g and Path(g).is_file() else None


class Vendored(unittest.TestCase):
    def test_the_files_of_tinynedo_are_unmodified(self):
        up = ADDON / 'upstream'
        rows = [l.split(None, 1) for l in (up / 'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines()]
        self.assertGreater(len(rows), 20)
        for want, name in rows:
            data = (up / name.strip()).read_bytes()
            if not name.strip().endswith('.bin'):
                data = data.replace(b'\r\n', b'\n')          # git may write the text files with Windows line ends
            self.assertEqual(hashlib.sha256(data).hexdigest(), want, name)
        for name in ('LICENSE', 'NOTICE'):
            self.assertTrue((up / name).is_file(), f'{name} has to go with the files')


@unittest.skipUnless(godot(), 'Godot is not installed (GODOT in studio.env)')
class OnTheGpu(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = Path(tempfile.mkdtemp(prefix='tinynedo_'))
        shutil.copytree(ADDON, cls.dir / 'addons' / 'tinynedo')
        (cls.dir / 'project.godot').write_text(
            'config_version=5\n[application]\nconfig/name="tinynedo test"\n[display]\nwindow/size/viewport_width=160\n'
            'window/size/viewport_height=90\n', encoding='utf-8')

        def run(part):
            r = subprocess.run([str(godot()), '--path', str(cls.dir), '--script', 'res://addons/tinynedo/selftest.gd', '--', part],
                               capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=110)
            return part, r.stdout + r.stderr
        with ThreadPoolExecutor(3) as pool:
            cls.logs = dict(pool.map(run, ('sheet', 'ball', 'hair', 'bone')))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def part(self, name):
        log = self.logs[name]
        if re.search(r'no GPU device|Unable to create|no display|Can.t open display', log, re.I):
            self.skipTest('no GPU or no window here')
        self.assertNotIn('SCRIPT ERROR', log, log[-1500:])
        m = re.search(r'^SELFTEST (\{.*\})', log, re.M)
        self.assertTrue(m, log[-1500:])
        got = json.loads(m.group(1))
        self.assertEqual(got['error'], '')
        return got

    def test_a_sheet_lies_on_the_ball_and_is_the_same_every_time(self):
        g = self.part('sheet')
        self.assertEqual(g['points'], 625)
        self.assertGreater(g['gap_m'], 0.0, 'it goes into the ball')
        self.assertGreater(g['lowest_m'], -0.002, 'it goes into the floor')
        self.assertGreaterEqual(g['held'], 25, 'the held edge stays')
        self.assertEqual(g['twice_apart_m'], 0.0)

    def test_a_soft_ball_falls_flattens_and_comes_back(self):
        g = self.part('ball')
        self.assertAlmostEqual(g['fell_in_8_frames_m'], 0.5 * 9.81 * (8 / 24) ** 2, delta=0.03)
        self.assertLess(g['flattest_m'], 0.27)
        self.assertGreater(g['flattest_m'], 0.1)
        self.assertGreater(g['rebound_m'], 0.2)
        self.assertGreater(g['lowest_m'], -0.01)

    def test_cloth_on_a_bone_starts_and_stays_there_in_a_preroll(self):
        g = self.part('bone')
        self.assertLess(g['held_off_m'], 0.005)
        self.assertLess(g['fastest'], 5.0)

    def test_hair_keeps_its_roots_and_its_length(self):
        g = self.part('hair')
        self.assertLess(g['roots_off_m'], 0.001)
        self.assertGreater(g['outside_head_m'], 0.0)
        self.assertLess(g['longest'], 1.06)
        self.assertEqual(g['on_end'], 0, 'it stands on end')


if __name__ == '__main__':
    unittest.main()
