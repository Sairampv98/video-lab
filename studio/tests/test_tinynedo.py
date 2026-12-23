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


SOFT = sys.platform == 'linux' and not list(Path('/dev/dri').glob('renderD*'))      # no GPU: Mesa works it out on the CPU, up to 3 minutes a part


@unittest.skipUnless(godot(), 'Godot is not installed (GODOT in studio.env)')
class OnTheGpu(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = Path(tempfile.mkdtemp(prefix='tinynedo_'))
        shutil.copytree(ADDON, cls.dir / 'addons' / 'godot_tinynedo')
        (cls.dir / 'project.godot').write_text(
            'config_version=5\n[application]\nconfig/name="tinynedo test"\n[display]\nwindow/size/viewport_width=160\n'
            'window/size/viewport_height=90\n', encoding='utf-8')

        def run(part):
            r = subprocess.run([str(godot()), '--path', str(cls.dir), '--script', 'res://addons/godot_tinynedo/selftest.gd', '--', *part.split()],
                               capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=900 if SOFT else 110)
            return part, r.stdout + r.stderr
        with ThreadPoolExecutor(3) as pool:
            cls.logs = dict(pool.map(run, ('touch', 'hair', 'flag', 'drop', 'sheet', 'ball', 'skin', 'comb', 'bone', 'pull', 'crowd', 'sheet plain', 'hair plain')))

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

    def test_the_shaders_for_a_gpu_without_subgroups_do_the_same(self):
        g = self.part('sheet plain')
        self.assertEqual(g['points'], 625)
        self.assertGreater(g['gap_m'], 0.0, 'it goes into the ball')
        self.assertGreaterEqual(g['held'], 25, 'the held edge stays')
        self.assertEqual(g['twice_apart_m'], 0.0)
        h = self.part('hair plain')
        self.assertLess(h['roots_off_m'], 0.001)
        self.assertLess(h['longest'], 1.06)
        self.assertEqual(h['on_end'], 0, 'it stands on end')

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

    def test_the_nearest_colliders_count_when_there_are_more_than_the_solver_takes(self):
        g = self.part('crowd')
        self.assertGreater(g['gap_m'], -0.01)
        self.assertGreater(g['highest_m'], 0.8, 'it fell past the ball, the last of 41')

    def test_cloth_goes_along_with_a_body_that_drops_faster_than_gravity(self):
        g = self.part('pull')
        self.assertGreater(g['free']['middle_over_held_m'], 0.0, 'the drop is too mild to show anything')
        self.assertLess(g['limited']['middle_over_held_m'], g['free']['middle_over_held_m'] - 0.15)
        self.assertLess(g['limited']['held_off_m'], 0.005)

    def test_hair_keeps_its_roots_and_its_length(self):
        g = self.part('hair')
        self.assertLess(g['roots_off_m'], 0.001)
        self.assertGreater(g['outside_head_m'], 0.0)
        self.assertLess(g['longest'], 1.06)
        self.assertEqual(g['on_end'], 0, 'it stands on end')

    def test_cloth_does_not_go_through_a_moving_mesh_or_a_soft_ball(self):
        g = self.part('touch')
        self.assertLess(g['in_box_m'], 0.002)
        self.assertLess(g['in_ball_m'], 0.005)
        self.assertGreater(g['rides_up_m'], 0.0, 'the box left it behind')

    def test_a_heavy_ball_and_a_sheet_fall_on_a_large_mesh_and_stay_on_it(self):
        g = self.part('drop')
        for k in ('ball', 'sheet'):
            self.assertGreater(g[k]['lowest_m'], -0.001, k + ' was pressed through')
            self.assertAlmostEqual(g[k]['fell_m'], 0.5 * 9.81 * (8 / 24) ** 2, delta=0.06, msg=k + ' does not fall freely')

    def test_cloth_and_hair_start_in_the_pose_of_a_skinned_mesh(self):
        g = self.part('skin')
        self.assertLess(g['surface_off_m'], 1e-4, 'not where Godot itself puts the skin and the blend shape')
        self.assertGreater(g['wide_m'], 0.25, 'the blend shape was not on')
        self.assertLess(g['start_off_m'], 1e-4)
        self.assertLess(g['held_off_m'], 1e-4)
        self.assertLess(g['roots_off_m'], 0.025, 'the points of that mesh are 0.035 m apart')

    def test_hair_that_is_combed_back_leaves_the_face_free(self):
        g = self.part('comb')
        self.assertGreater(g['loose'], 100)
        self.assertEqual(g['combed'], 0)

    def test_gusts_keep_a_flag_moving(self):
        g = self.part('flag')
        self.assertGreater(g['gusts']['way_m'], 5 * g['steady']['way_m'])


if __name__ == '__main__':
    unittest.main()
