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



PLACED = """[gd_scene format=3]
[ext_resource type="Script" path="res://placed.gd" id="1"]
[ext_resource type="Script" path="res://addons/godot_tinynedo/fast/takeover.gd" id="2"]
[ext_resource type="Script" path="res://addons/godot_tinynedo/soft_body.gd" id="3"]
[ext_resource type="Script" path="res://addons/godot_tinynedo/garment_mesh.gd" id="4"]
[sub_resource type="PrimitiveMesh" id="5"]
script = ExtResource("4")
[node name="Main" type="Node3D"]
script = ExtResource("1")
[node name="Takeover" type="Node" parent="."]
script = ExtResource("2")
[node name="Cape" type="SoftBody3D" parent="."]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 3, 5, 0)
mesh = SubResource("5")
script = ExtResource("3")
"""
PLACED_GD = """extends Node3D
var ticks := 0
func _physics_process(_delta: float) -> void:
	ticks += 1
	if ticks != 5:
		return
	var cape: SoftBody3D = $Cape
	var d = load("res://addons/godot_tinynedo/fast/takeover.gd").driver(cape)
	var got := {"error": "", "on_gpu": d != null}
	if d != null:
		# a mesh of its own: the one of the node holds the moved points by now
		var p: PackedVector3Array = load("res://addons/godot_tinynedo/garment_mesh.gd").new().get_mesh_arrays()[Mesh.ARRAY_VERTEX]
		got.off_mm = 1000.0 * d.world.points_of(d.soft)[d.soft.topo.of[12]].distance_to(p[12] + Vector3(3, 5, 0))
		got.edge_m = p[0].length()
		got.back_m = p[12].z
	print("SELFTEST ", JSON.stringify(got))
	get_tree().quit()
"""


@unittest.skipUnless(godot(), 'Godot is not installed (GODOT in studio.env)')
class DropIn(unittest.TestCase):
    """The plain GPU solver (godot_addon/fast): SoftBody3D nodes as they are, clothes, fur, water."""
    @classmethod
    def setUpClass(cls):
        cls.dir = Path(tempfile.mkdtemp(prefix='softgpu_'))
        shutil.copytree(ADDON, cls.dir / 'addons' / 'godot_tinynedo')
        (cls.dir / 'project.godot').write_text(
            'config_version=5\n[application]\nconfig/name="soft bodies test"\n[display]\nwindow/size/viewport_width=160\n'
            'window/size/viewport_height=90\n', encoding='utf-8')

        (cls.dir / 'placed.gd').write_text(PLACED_GD, encoding='utf-8')
        (cls.dir / 'placed.tscn').write_text(PLACED, encoding='utf-8')

        def run(part):
            what = ['res://placed.tscn'] if part == 'placed' else ['--script', 'res://addons/godot_tinynedo/fast/selftest.gd', '--', part]
            more = ['--rendering-method', 'gl_compatibility'] if part == 'fallback' else []
            r = subprocess.run([str(godot()), '--path', str(cls.dir), '--fixed-fps', '60', *more, *what],
                               capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=900 if SOFT else 110)
            return part, r.stdout + r.stderr
        with ThreadPoolExecutor(3) as pool:
            cls.logs = dict(pool.map(run, ('dropin', 'contact', 'seen', 'net', 'weight', 'wet', 'wear', 'outfit', 'fur', 'longhair', 'celhair', 'celwet', 'celmove', 'flesh', 'shapes', 'skin', 'quality', 'fire', 'firecheap', 'late', 'firecarry', 'fireblow', 'firefuel', 'campfire', 'firelook', 'fireglow', 'water', 'waterlight', 'waterglitter', 'waterlightmap', 'watermirror', 'shine', 'alleffects', 'firecompany', 'waiting', 'stripes', 'allfaults', 'variants', 'savings', 'break', 'replay', 'fallback', 'placed')))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def part(self, name):
        m = re.search(r'^SELFTEST (\{.*\})', self.logs[name], re.M)
        self.assertTrue(m, self.logs[name][-1500:])
        got = json.loads(m.group(1))
        self.assertEqual(got['error'], '')
        return got

    def test_a_plain_soft_body_is_taken_over_and_given_back(self):
        g = self.part('dropin')
        self.assertLess(g['blown_m'], -1)                      # an area's wind blows along -Z of its source, as in Godot
        self.assertLess(g['other_mesh_y'], 3)                  # born half inside a slab, it is not thrown out
        for k in ('on_gpu', 'left_alone', 'given_back'):
            self.assertTrue(g[k], k)
        self.assertLess(g['pin_mm'], 1)
        self.assertLess(g['hook_mm'], 1, 'a pinned point does not follow the node it is attached to')
        self.assertAlmostEqual(g['sent_m'], 30, delta=0.1)
        self.assertGreater(g['kicked_m'], 2)

    def test_it_lies_on_every_shape_and_on_other_cloth(self):
        g = self.part('contact')
        for k in ('box', 'sphere', 'cylinder', 'capsule', 'convex', 'level', 'hills'):
            self.assertGreater(g[k + '_top_mm'], 0, k)
            self.assertLess(g[k + '_top_mm'], 40, k)
        self.assertGreater(g['layers_mm'], 0, 'the upper sheet slid off or went through')
        self.assertGreater(g['weight_y'], 0.8, 'the ball fell through the net')

    def test_rays_and_areas_find_the_cloth(self):
        g = self.part('seen')
        for k in ('ray_finds_it', 'entered_once', 'gone'):
            self.assertTrue(g[k], k)
        self.assertLess(g['ray_y'], 0)
        self.assertAlmostEqual(g['ball_m'], 27.5, delta=1)          # 20 m/s for 1.5 s, less Godot's own damping

    def test_nets_hold_bodies_and_forces_arrive(self):
        g = self.part('net')
        self.assertEqual(g['held'], g['of'], 'a body fell through a net')
        self.assertAlmostEqual(g['forced_m'], 1.27, delta=0.1)          # 2 N on 0.2 kg for half a second

    def test_heavy_cloth_is_moved_less_by_wind_and_water(self):
        g = self.part('weight')
        for where in ('air', 'water'):
            self.assertLess(g[where + '_heavy_m'], 0.8 * g[where + '_light_m'])
            self.assertLess(g[where + '_half_heavy_m'], 0.8 * g[where + '_half_light_m'], 'two weights in one mesh')

    def test_wet_cloth_and_hair_are_moved_less_by_wind_until_dry(self):
        g = self.part('wet')
        for k in ('cloth', 'hair'):
            self.assertLess(g[k + '_wet_soon_mm'], 0.8 * g[k + '_dry_soon_mm'])
            self.assertAlmostEqual(g[k + '_wet_later_mm'], g[k + '_dry_later_mm'], delta=0.05 * g[k + '_dry_later_mm'])

    def test_wet_cloth_and_hair_are_darker_until_dry(self):
        g = self.part('wet')
        self.assertGreater(g['dark'], 0.8)
        self.assertEqual(g['dark_dry'], 0)
        self.assertLess(g['dark_later'], 0.12, 'where wet.gdshader begins to darken')
        self.assertGreater(g['hair_dark'], 0.8)
        self.assertGreater(g['led'], 0.6, 'strands that join the lock of another')

    def test_clothes_stay_outside_a_moving_body(self):
        g = self.part('wear')
        self.assertLess(g['inside_mm'], 2)
        self.assertLess(g['stretch'], 1.1)
        self.assertLess(g['stretch_after_jump'], 1.2)
        self.assertLess(g['stretch_after_bone_jump'], 1.2, 'a clip that has the place of the character in its bones')
        self.assertLess(g['hem_after_bone_jump_m'], 0.9 * g['hem_m'])

    def test_clothes_stand_still_while_a_drawing_is_held(self):
        new1, held1, new2, held2 = self.part('wear')['on_twos_mm']
        self.assertGreater(min(new1, new2), 5)
        self.assertEqual([held1, held2], [0, 0])

    def test_a_cape_stays_down(self):
        g = self.part('wear')                                   # 0.5 m long: -0.5 is hanging straight
        self.assertLess(g['cape_at_start_0_m'], -0.4, 'put on in a pose far from the rest pose')
        self.assertLess(g['cape_in_fall_4_m'], -0.4)
        self.assertGreater(g['cape_in_fall_0_m'], -0.3, 'without the limit the body falls out of it')
        self.assertEqual(g['wind_0_mps'], [4, 4])
        self.assertLess(g['wind_4_mps'][0], 3.5, 'gusts')
        self.assertGreater(g['wind_4_mps'][1], 4.5, 'gusts')
        for k in ('0', '4'):
            self.assertLess(g[f'cape_held_{k}_mm'], 1, 'another weight must not let go of the edge')
            self.assertGreater(g[f'cape_let_go_{k}_m'], 0.8, 'taken off while the game runs')

    def test_a_painted_character_is_dressed_undressed_and_dressed_again(self):
        g = self.part('outfit')
        self.assertEqual(g['garments'], ['skirt', 'collar', 'belt'])
        for k in ('on_gpu', 'painted_hidden', 'paint_kept', 'off', 'on_again', 'painted_back', 'belt', 'belt_off', 'belt_again'):
            self.assertTrue(g[k], k)
        self.assertLess(g['in_leg_mm'], 2)
        self.assertLess(g['in_leg_again_mm'], 2, 'put on while the leg is far out')
        self.assertLess(g['collar_jump_mm'], 10, 'the garment that stays on must not notice')

    def test_fur_stays_on(self):
        g = self.part('fur')
        self.assertEqual(g['bad'], 0)
        self.assertLess(g['farthest_m'], 0.65)

    def test_cloth_placed_in_the_editor_starts_where_it_was_placed(self):
        g = self.part('placed')                                 # from a scene file Godot has moved it before we see it
        self.assertTrue(g['on_gpu'])
        self.assertLess(g['off_mm'], 30)
        self.assertAlmostEqual(g['edge_m'], 0.2, places=4)       # GarmentMesh: the first points are its upper edge
        self.assertAlmostEqual(g['back_m'], 0.2, places=4)

    def test_fire_rises_drifts_and_goes_around_things(self):
        g = self.part('fire')
        self.assertGreater(g['still_top_m'], 1.5)
        self.assertLess(abs(g['still_aside_m']), 0.05)
        self.assertGreater(g['wind_aside_m'], 0.1)
        self.assertGreater(g['still_in_ball'], 0.2)            # where the ball would be there is flame
        self.assertEqual(g['ball_in_ball'], 0)
        self.assertEqual(g['off_all'], 0)
        self.assertLess(g['left_over'], 0.15)                  # what the pressure did not take away

    def test_water_keeps_its_volume_and_carries_what_is_light(self):
        g = self.part('water')
        for k in ('basin', 'dam', 'tap'):
            self.assertAlmostEqual(g[k + '_level_m'], g[k + '_litres'] / 1000, delta=0.02, msg=k)     # the box is 1 m x 1 m
        self.assertGreater(g['dam_went_to'], 0.9)
        self.assertGreater(g['light_ball_m'], 0.22)
        self.assertLess(g['heavy_ball_m'], 0.14)

    def test_long_hair_on_a_body_without_any_cloth(self):
        g = self.part('longhair')              # once this never ended and stopped the GPU
        self.assertEqual(g['points'], 3600)
        self.assertLess(g['inside'] / g['points'], 0.01)

    def test_strand_hair_in_the_anime_look(self):
        g = self.part('celhair')               # cloud batch 43: strands.gd cel(), computed and replayed hair
        self.assertEqual((g['live_why_not'], g['replayed_why_not']), ('', ''))
        self.assertTrue(g['live_took'] and g['replayed_took'], 'cel() takes computed and replayed hair')
        self.assertFalse(g['skull_cel'], 'a mesh that is no hair is left alone')
        for k in ('live', 'replayed'):
            own, cel = g[k + '_own'], g[k + '_cel']
            self.assertGreater(own['tones'], 5, k)             # its own look: many shades, no ink
            self.assertEqual(own['ink_px'], 0, k)
            self.assertIn(cel['tones'], (2, 3), k)              # the look: two or three flat tones
            self.assertGreater(cel['ink_px'], 100, k)           # and an ink line
            self.assertGreater(cel['ink_at_edge'], 0.7, k)      # round the hair as a whole, not round every hair
            self.assertGreater(cel['hair_px'], 0.8 * own['hair_px'], k)

    def test_wet_cloth_in_the_anime_look(self):
        g = self.part('celwet')                # cloud batch 44: wet.gd cel(), a cloth of two flat tones, half wet
        self.assertGreater(g['own_colours'], 8, 'its own look: a soft dark patch, many shades')
        self.assertEqual(g['cel_colours'], 4, 'the look: the two tones and their darker steps, nothing between')
        self.assertTrue(g['cel_meta'])

    def test_light_under_water_comes_from_its_waves(self):
        g = self.part('waterlight')            # cloud batch 45 (R15): bright lines on the bottom, shafts, the underside
        for t in (60, 72):
            for k in ('calm', 'wave'):
                self.assertEqual(g[f'{k}_dark_{t}_lines'], 0.0, 'without a sun the water looks as before')
        self.assertGreater(g['wave_sun_72_lines'], 0.005, 'a wave that passes draws bright lines on the bottom')
        self.assertGreater(g['wave_sun_72_lines'], 1.5 * g['calm_sun_72_lines'])
        self.assertGreater(g['wave_moved'], 2 * g['calm_moved'], 'the lines move with the wave')
        for t in (60, 72):
            self.assertEqual(g[f'side_dark_{t}_lines'], 0.0, 'no shafts without a sun')
        self.assertGreater(g['side_sun_72_lines'], 0.005, 'shafts in the water under a wave that falls over')
        self.assertGreater(g['side_moved'], 0.005, 'the shafts move with the wave')
        self.assertGreater(g['up_brightness'], 1.7 * g['grazing_brightness'],
                           'from below: bright inside the window overhead, a dark mirror beyond 49 degrees')

    def test_light_on_water_glitters_towards_the_sun_and_the_lamps(self):
        g = self.part('waterglitter')          # cloud batch 46 (R16)
        for i in (0, 1):                       # two places of the camera
            self.assertGreater(g[f'sun_{i}_flashes'], 50, 'a low sun makes many small flashes')
            self.assertAlmostEqual(g[f'sun_{i}_path_x'], g[f'sun_{i}_sun_x'], delta=0.08, msg='the path points to the sun')
        self.assertGreater(abs(g['sun_0_sun_x'] - g['sun_1_sun_x']), 0.2)
        self.assertGreater(g['reflection_px_long'], 3 * g['lamp_px_high'], "a lamp's reflection is much longer than the lamp")
        self.assertGreater(g['still_flash_px'], 30)
        self.assertLess(g['still_changed_px'], 0.25 * g['still_flash_px'], 'still water does not flicker')
        self.assertTrue(g['high_sun_same'], 'a high sun keeps its one highlight, as before')

    def test_shafts_from_a_light_map_and_stars_as_points_look_as_before(self):
        g = self.part('waterlightmap')         # cloud batch 55: the same moment, the old way and the new
        self.assertTrue(g['map_at_start'], 'the cheaper ways are the ones used')
        self.assertGreater(g['shafts_old'], 0.004)
        self.assertAlmostEqual(g['shafts_map'], g['shafts_old'], delta=0.3 * g['shafts_old'], msg='the shafts add as much light')
        self.assertLess(g['shafts_differ'], 0.5 * g['shafts_old'])
        self.assertGreater(g['stars_old_px'], 50)
        self.assertGreater(g['stars_points_px'], 0.5 * g['stars_old_px'], 'stars round the same flashes')
        self.assertLess(g['stars_points_px'], 2.0 * g['stars_old_px'])
        self.assertAlmostEqual(g['stars_points_x'], g['stars_old_x'], delta=0.05)

    def test_water_mirrors_the_scene_by_angle_and_as_a_mirror(self):
        g = self.part('watermirror')           # cloud batch 57: a red figure and a fire on the shore of a pond
        self.assertTrue(g['off_at_start'], 'the old way, one colour of the sky, unless asked')
        self.assertEqual((g['old_red_px'], g['old_fire_px']), (0, 0), 'the old way shows nothing of the scene')
        self.assertGreater(g['angle_red_px'], 50, 'by angle the figure shows in the water')
        self.assertGreater(g['angle_fire_px'], 20, 'and so does the fire')
        self.assertGreater(g['mirror_red_px'], 3 * g['angle_red_px'], 'a mirror shows it much more strongly')
        self.assertGreater(g['mirror_fire_px'], 2 * g['angle_fire_px'])
        for k in ('angle', 'mirror'):
            self.assertLess(abs(g[k + '_red_x']), 40, 'under the figure, not somewhere else')
        self.assertLess(g['mirror_frame_change'], 2 * g['old_frame_change'] + 0.002, 'the reflection does not flicker')
        self.assertGreater(g['every2_red_px'], 0.5 * g['mirror_red_px'], 'drawn every second frame, it still shows')

    def test_smooth_metal_and_glass_show_the_room_and_the_fire(self):
        g = self.part('shine')                 # cloud batch 58: a metal ball and a pane of glass beside a campfire
        self.assertTrue(g['drawn_once'], 'the room is drawn once, not every frame')
        self.assertLess(g['old_ball'], 0.08, 'the old way: the ball is black outside its highlight')
        self.assertGreater(g['new_ball'], 3 * g['old_ball'], 'the presets: the lit room shows in it')
        self.assertLess(g['new_blind'], 0.3 * g['old_blind'], 'the fire in the glass no longer a blinding white')
        self.assertGreater(g['new_glow'], 500, 'but a glow of the colour of the fire')
        self.assertAlmostEqual(g['strength_full'], 1.0, delta=0.05)
        self.assertAlmostEqual(g['strength_half'], 0.5, delta=0.05, msg='the room in the metal dims with the fire')

    def test_every_effect_in_one_scene_each_switchable(self):
        g = self.part('alleffects')            # cloud batch 59: the scene of bench_effects.gd all and few
        self.assertTrue(g['all_on'] and g['few_in_all'])
        self.assertTrue(g['hair_on_gpu'] and g['cape_on_gpu'], 'hair and cloth on the GPU')
        self.assertEqual(g['fire_why_not'], '')
        self.assertTrue(g['room_once'] and g['mirror_on'])
        self.assertTrue(g['mirror_leaves_out_hair'], 'the water does not draw the hair a second time')
        self.assertGreater(g['pieces'], 3, 'the pane broke')
        self.assertLess(g['same_again'], 0.001)
        for k in ('character', 'fire', 'water', 'reflections', 'glass'):
            self.assertTrue(g['hidden_' + k], k)
            self.assertGreater(g['without_' + k], 0.003, k + ' shows in the picture')

    def test_the_ponds_mirror_does_not_draw_the_fires_shadow_again(self):
        g = self.part('firecompany')           # cloud batch 61: the campfire in company; its shadow is drawn whenever something near it moves
        self.assertTrue(g['off_at_start'], 'the mirror leaves the lamps\' shadows out unless asked')
        self.assertEqual(g['mirror_atlas_new'], 0)
        self.assertLess(g['calls_new'], g['calls_old'] - 10, 'the shadow is no longer drawn a second time for the mirror')
        self.assertLess(g['picture_change'][0], 0.002, 'the picture stays the same')
        self.assertLess(g['mirror_change'][0], 0.002, 'and so does the picture in the water')
        self.assertGreater(g['glass_with_looks'], 3, 'the pane broke')
        self.assertEqual(g['glass_with_casting'], g['glass_with_looks'], 'pieces of glass cast shadows unless asked')
        self.assertEqual(g['glass_without_casting'], 0, 'FastBreakable3D.piece_shadows off: none of them')
        self.assertLess(g['calls_glass_without'], g['calls_glass_with'] - 20, 'the fire no longer draws its shadow again for them')

    def test_cloth_and_hair_that_are_hidden_or_stopped_cost_nothing(self):
        g = self.part('waiting')               # cloud batch 62: all with every effect off took 9.1 ms on the laptop, an empty scene 4.3
        self.assertTrue(g['world'])
        self.assertEqual(g['running'], 10, 'the solver ticks every frame while they are shown')
        self.assertEqual(g['all_off'], 0, 'hidden and stopped: the solver computes nothing')
        self.assertEqual(g['hidden_running'], 0, 'hidden but running: nothing either')
        self.assertEqual(g['stopped_shown'], 0, 'stopped but shown: nothing either')
        self.assertEqual(g['again'], 10, 'shown again, it goes on')
        self.assertTrue(g['cape_on_gpu'])
        self.assertEqual(g['old_way_off'], 10, 'with tinynedo/hidden_solvers_wait off, computed always, as before')

    def test_the_campfire_drawn_in_2x2_blocks_has_no_stripes(self):
        g = self.part('stripes')               # cloud batch 63: the blocks took their place in the pattern from every other pixel
        self.assertTrue(g['flame_seen'])
        self.assertGreater(g['single_lines'], 0.0)
        self.assertLess(g['shared_lines'], 3.5 * g['single_lines'], 'long stripes, beyond the grain of the blocks (0.57 before, 0.12 every pixel on its own)')
        self.assertFalse(g['shares_at_half'], 'FSR from half size: the fire leaves the shared way out')
        self.assertTrue(g['shares_again'], 'and takes it again at full size')
        self.assertLess(g['fsr_own_lines'], 0.4 * g['fsr_shared_lines'], 'the shared way scaled up runs in stripes twice as large')
        self.assertLess(g['fsr_own_lines'], 3.5 * g['single_lines'])

    def test_the_picture_of_all_has_no_confetti_no_rim_of_sky_and_a_flame_in_the_glass(self):
        g = self.part('allfaults')             # cloud batch 63, the four faults in `all`, at 960x540
        self.assertLess(g['white_flashes'], 120, 'the lamps\' flashes keep their colour (230 white pixels before, 64 after)')
        self.assertLess(g['sky_on_pond'], 300, 'no rim of sky round the pond (3,083 pixels before, 21 after)')
        self.assertGreater(g['flame_in_glass_tall'], 2.0, 'the flame in the glass is taller than wide, not a round blob (1.1 before, 8.2 after)')
        self.assertLess(g['caustic_lines'], 2.6 * g['plain_lines'], 'the bright lines on the bottom do not run along the grid\'s cells (5.5 times the plain water before, 1.9 after)')

    def test_water_and_fire_draw_with_variants_that_hold_only_the_parts_in_use(self):
        g = self.part('variants')              # cloud batch 60: compiled variants, and the same picture as the shader with every part
        self.assertEqual(g['water_parts_whole'], [], 'off: the one shader with every part, as before')
        self.assertEqual(g['fire_parts_whole'], [])
        water = set(g['water_parts_variant'])
        self.assertTrue({'WL_CAUSTICS', 'WL_SHAFTS', 'WL_SHAFTS_MAP', 'WL_GLITTER'} <= water, water)
        self.assertFalse({'WL_SHAFTS_TRACED', 'WL_STAR_SEARCH', 'WL_REFLECT'} & water, 'no code for the old ways and the mirror')
        old = set(g['water_old_parts_variant'])
        self.assertTrue({'WL_SHAFTS_TRACED', 'WL_STAR_SEARCH'} <= old and 'WL_SHAFTS_MAP' not in old, old)
        self.assertFalse({'WL_CAUSTICS', 'WL_SHAFTS'} & set(g['water_dark_parts']), 'without a sun no lines and no shafts')
        self.assertEqual(sorted(g['fire_parts_variant']), ['GAS_BLUR', 'GAS_BODY', 'GAS_CAMPFIRE', 'GAS_SHARED'])
        self.assertEqual(sorted(g['fire_old_parts_variant']), ['GAS_BLUR', 'GAS_BODY', 'GAS_CAMPFIRE', 'GAS_SINGLE'])
        for k in ('water_change', 'fire_change', 'water_old_change', 'fire_old_change'):
            mean, most = g[k]
            self.assertLess(mean, 0.001, k)
            self.assertLess(most, 0.05, k)
        self.assertGreater(g['water_ways_differ'][0], 0.0005, 'the old shafts and stars give another picture, which the check sees')
        self.assertGreater(g['fire_ways_differ'][0], 0.0)
        self.assertTrue(g['same_shader'], 'the same switches give the same compiled shader')
        self.assertLessEqual(g['made'], 12)

    def test_the_savings_for_all_in_16_7_ms_have_their_switches(self):
        g = self.part('savings')               # cloud batch 83, in the scene of all at one still moment
        self.assertEqual((g['soft_off'], g['soft_on']), (False, True), 'the water reads the evened-out level from its map when asked')
        mean, most = g['water_soft_change']
        self.assertLess(mean, 0.01, 'one look of the map gives the picture of four looks (in 255ths)')
        self.assertLess(most, 2.0)
        self.assertAlmostEqual(g['soft_shadow_size'], 0.15, places=3)
        self.assertEqual(g['shadow_size_hard_shadow'], 0.0, 'hard_shadow: the shadow lamp has no size')
        self.assertGreater(g['hard_shadow_change'][0], 0.0, 'and the shadows change, which the check sees')
        self.assertEqual(g['hard_shadow_back'], [0.0, 0.0], 'switched back, the picture is as before')
        four, two, none = g['lamps_4'], g['lamps_two_highlights'], g['lamps_no_highlights']
        self.assertEqual((four[0], two[0], none[0]), (4, 2, 0), 'highlight_lamps: as many highlight lamps lit as asked')
        self.assertAlmostEqual(two[1], four[1], delta=0.01 * four[1], msg='two lamps give the light of four')
        self.assertAlmostEqual(none[2], four[1] + four[2], delta=0.01 * (four[1] + four[2]), msg='none: the main lamp takes their light')
        self.assertGreater(g['two_highlights_change'][0], g['two_highlights_back'][0], 'fewer highlights change the picture')

    def test_hair_ink_does_not_crawl_and_can_come_from_a_few_hairs_of_each_lock(self):
        g = self.part('celmove')               # cloud batch 56: the camera goes round still hair by a quarter of a degree a frame
        self.assertEqual(g['why_not'], '')
        self.assertEqual((g['all_ink_from'], g['lock_ink_from']), (1, 12), 'every hair gives ink unless asked otherwise')
        self.assertGreater(g['all_ink_px'], 500)
        self.assertGreater(g['lock_ink_px'], 0.6 * g['all_ink_px'], 'one hair of twelve, widened by its lock, still draws the line')
        self.assertGreater(g['lock_look']['ink_at_edge'], 0.65, 'round the hair as a whole')
        self.assertIn(g['lock_look']['tones'], (2, 3))
        for k in ('all', 'lock'):
            self.assertLess(g[k + '_ink_changed'], 0.3, 'the line moves with the camera, it does not crawl')
        self.assertLessEqual(g['lock_ink_changed'], 1.1 * g['all_ink_changed'])

    def test_fire_drawn_with_the_places_shared_in_2x2_blocks_looks_the_same(self):
        g = self.part('firecheap')             # cloud batch 51: a quarter of the texture reads, nearly the same picture
        self.assertTrue(g['shared_at_start'], 'the cheaper way is the one used')
        self.assertLess(g['mean_difference'], 0.01)
        old, new = g['flame_px']
        self.assertGreater(old, 500)
        self.assertLess(abs(new - old), 0.1 * old)

    def test_a_fire_added_late_burns_at_once_without_errors(self):
        g = self.part('late')                  # cloud batch 49 (F9), and wet.gd cel() on cloth that was never wet
        self.assertGreater(g['flame_px'], 200, 'the flame is drawn')
        self.assertTrue(g['cel_meta'])
        lines = self.logs['late'].splitlines()
        errors = [l for k, l in enumerate(lines) if l.startswith('ERROR')
                  and not any(w in ' '.join(lines[k:k + 2]).lower() for w in ('alsa', 'audio'))]   # no sound card here
        self.assertEqual(errors, [])

    def test_a_carried_fire_trails_behind(self):
        g = self.part('firecarry')             # cloud batch 47 (R11): carried along x at 1.5 m/s
        self.assertAlmostEqual(g['carried_speed'], 1.5, delta=0.1)
        self.assertLess(g['carried_hot_x_m'], -0.15, 'the hot gas lies behind the source')
        self.assertLess(abs(g['still_hot_x_m']), 0.05)

    def test_a_jet_of_air_feeds_a_flame_or_puts_it_out(self):
        g = self.part('fireblow')              # cloud batch 47 (R12): the jets start after 40 frames of burning
        self.assertLess(g['gentle_at_source_mps'], 2.5)
        self.assertGreater(g['gentle_flame'], 1.3 * g['none_flame'], 'a gentle jet feeds the flame')
        self.assertTrue(g['gentle_lit'])
        self.assertGreater(g['gentle_hot_x_m'], 0.1, 'and blows it along')
        self.assertFalse(g['hard_lit'], 'a hard jet puts it out')
        self.assertLess(g['hard_flame'], 0.05 * g['none_flame'])
        self.assertTrue(g['none_lit'])

    def test_a_jet_of_fuel_burns_in_the_flame_and_only_there(self):
        g = self.part('firefuel')              # cloud batch 47 (R13): 6 units of fuel a second along +x
        self.assertGreater(g['fed_hot'], 2 * g['flame_hot'], 'blown into the flame, the fuel burns')
        self.assertGreater(g['fed_hot_x_m'], g['flame_hot_x_m'] + 0.1, 'along the jet')
        self.assertEqual(g['alone_hot'], 0.0, 'without a flame nothing burns')
        self.assertGreater(g['alone_fuel'], 100)
        self.assertGreater(g['alone_fuel_x_m'], g['slow_fuel_x_m'] + 0.03, 'a faster jet carries it further')

    def test_a_campfire_lights_from_the_heat_in_its_grid(self):
        g = self.part('campfire')              # cloud batch 52: the lamp from the glow read back without waiting
        self.assertGreaterEqual(g['glow_layers'], 3, 'the glow came back from the GPU, in several layers')
        self.assertTrue(g['lamp_shadow'], 'the campfire throws shadows')
        self.assertLess(g['shadow_moves_in_60'], 20, 'its lamp stands still most frames, so the shadow is seldom drawn again')
        self.assertLess(g['lamp_y'], g['plain_lamp_y'], 'it stands in the glow, not at a fixed height')
        self.assertEqual(g['highlight_lamps'], 4)
        self.assertGreater(g['highlight_tall_m'], 0.2, 'the highlight is as tall as the flame')
        self.assertLess(g['cool_green'], g['hot_green'] - 0.02, 'a cooler fire gives a redder lamp')
        self.assertGreater(g['lamp_energy'], 0.0)
        self.assertFalse(g['plain_shadow'], 'the plain fire is as it was')
        self.assertFalse(g['plain_reads_glow'])
        self.assertEqual(g['plain_lamps'], 0)
        self.assertFalse(g['off_shadow'], 'switched off, the campfire is the plain fire again')
        self.assertFalse(g['off_reads_glow'])

    def test_haze_body_and_blur_change_only_what_they_should(self):
        g = self.part('firelook')              # cloud batch 53: the same moment of a campfire, each look alone
        self.assertGreater(g['flame_px'], 500)
        self.assertGreater(g['haze_middle'], 0.003, 'haze bends the posts behind the hot gas')
        self.assertLess(g['haze_sides'], 0.0005, 'and nothing away from it')
        self.assertLess(g['haze_none'], 0.0005, 'with no strength it is the plain picture')
        self.assertLess(g['through_body'], g['through_plain'] - 0.08, 'glowing soot hides more of what is behind')
        self.assertGreater(g['blur_middle'], 0.0005, 'blur gives another picture of the flame')
        self.assertLess(g['blur_sides'], 0.0005, 'and leaves the rest alone')

    def test_logs_glow_with_the_fire_and_embers_rise_and_go_out(self):
        g = self.part('fireglow')              # cloud batch 54
        self.assertGreater(g['log_heat_lit'], 0.3, 'the logs take on the heat of the burning fire')
        self.assertLess(g['log_heat_out_1s'], g['log_heat_lit'], 'out, they cool')
        self.assertGreater(g['log_heat_out_1s'], 0.5 * g['log_heat_lit'], 'but slowly')
        self.assertGreater(g['cracks_px'], 10, 'their cracks glow')
        self.assertGreater(g['embers_px'], 10, 'embers above the flame')
        self.assertGreater(g['embers_up_px'], 30)
        self.assertLess(abs(g['embers_x_px']), 15, 'in still air straight up')
        self.assertGreater(g['windy_embers_x_px'], g['embers_x_px'] + 10, 'a jet of air carries them along')
        self.assertLess(g['embers_px_out_6s'], 3, 'once the fire is out they go out')

    def test_a_finger_glows_red_before_a_lamp_and_a_leg_does_not(self):
        g = self.part('skin')
        self.assertLess(g['bias'], 0.01, "Godot's own bias is thicker than a finger")
        finger, wrist, leg = g['on']
        for x, before in zip(g['on'], g['off']):
            self.assertGreaterEqual(x[0] + 0.02, before[0])
        self.assertGreater(finger[0], g['off'][0][0] + 0.2)
        self.assertGreater(finger[0], 2 * finger[2], 'red')
        self.assertLess(abs(leg[0] - g['off'][2][0]), 0.03)
        self.assertGreater(finger[0], leg[0] + 0.2)
        self.assertLess(abs(g['soft'][0][0] - finger[0]), 0.1, 'the glow must not depend on the softness')
        self.assertTrue(g['paint_untouched'])

    def test_one_slider_changes_what_every_node_computes(self):
        g = self.part('quality')
        low, full, high = g['at_25'], g['at_100'], g['at_200']
        for x in (low, full, high):
            self.assertEqual(x['errors'], '')
            self.assertEqual(x['own_steps'], 10, 'a node with its own quality goes by that')
        for k in ('steps', 'strands', 'skin_points', 'skin_steps', 'fire_cells'):
            self.assertLess(low[k], full[k], k)
            self.assertLess(full[k], high[k], k)
        self.assertGreater(low['water_mm'], full['water_mm'])
        self.assertGreater(low['hair_mm'], full['hair_mm'], 'fewer hairs have to be thicker')
        self.assertEqual((full['steps'], full['strands'], full['fire_cells']), (10, 1000, 64), '1 is what the nodes say')

    def test_automatic_quality_goes_down_and_comes_back_without_flapping(self):
        g = self.part('quality')
        first, down, between, up = g['automatic']
        self.assertAlmostEqual(first, 0.707, delta=0.01)
        self.assertAlmostEqual(down, 0.1)
        self.assertAlmostEqual(between, 0.1)
        self.assertAlmostEqual(up, 1.0)
        self.assertEqual(g['held'], up, 'it must not change while something is recorded')
        self.assertLessEqual(g['turns_at_the_edge'], 5)
        self.assertEqual(g['automatic_off'], 1.0)
        before, after, ms = g['fire_alone']
        self.assertGreater(ms, 0.0)
        self.assertLess(after, before, 'a fire alone has to be heard too')

    def test_flesh_gives_way_and_comes_back(self):
        g = self.part('flesh')
        self.assertTrue(g['material_kept'])
        self.assertAlmostEqual(g['pressed']['in_mm'], 20, delta=8, msg='the ball is 20 mm deep in it')
        self.assertLess(g['pressed']['in_ball_mm'], 0.5)
        self.assertGreater(g['pressed']['out_mm'], 0.3, 'nothing comes out around it')
        self.assertLess(g['too_deep']['in_mm'], 40.1, 'deeper than max_depth')
        self.assertGreater(g['too_deep']['in_mm'], 33)
        self.assertLess(g['after']['in_mm'] + g['after']['out_mm'], 0.1)
        self.assertTrue(g['given_back'])

    def test_a_face_that_moves_keeps_its_dents_and_its_beard(self):
        g = self.part('shapes')
        self.assertTrue(g['on_gpu'])
        self.assertAlmostEqual(*g['lifted_mm'], delta=0.5, msg='a lid has to arrive at once')
        self.assertLess(g['roots_off_mm'], 0.1)
        self.assertLess(g['dents_mm'][0], -10)
        for d in g['dents_mm'][1:]:
            self.assertAlmostEqual(d, g['dents_mm'][0], delta=0.3, msg='shapes that do nothing there')

    def test_a_heavy_ball_comes_to_rest_on_flesh(self):
        g = self.part('flesh')
        self.assertLess(g['rests_at_mm'], -5)
        self.assertGreater(g['rests_at_mm'], -40)
        self.assertLess(g['still_bobs_mm'], 1.0)
        self.assertLess(g['still_creeps_mm'], 5.0, 'in the last second')

    def test_a_tight_ring_presses_into_an_arm_but_a_hand_is_hard(self):
        g = self.part('flesh')
        self.assertGreater(g['soft_points'], 100)
        self.assertEqual(g['soft_in_hand'], 0)
        self.assertGreater(g['ring_in_mm'], 3)
        self.assertLess(g['ring_twitch_mm'], 1.0)

    def test_paws_and_the_legs_of_insects_are_hard(self):
        by = self.part('flesh')['by_name']
        for bone in ('fleg_4_l', 'hleg_4_r', 'hleg_3_r', 'leg_3_r', 'leg1_1_l', 'leg12_3_r'):
            self.assertEqual(by[bone], 0.0, bone)
        for bone in ('hleg_1_l', 'leg_1_l', 'thigh_l'):
            self.assertAlmostEqual(by[bone], 0.9, msg=bone)
        self.assertEqual(by['tail_1'], 1.0)

    def test_a_recording_shows_the_same_without_computing_it(self):
        g = self.part('replay')
        self.assertEqual(g['replay_why_not'], '')
        self.assertEqual(sorted(g['kinds']), ['body', 'hair', 'skin', 'soft', 'volume', 'volume'])
        self.assertEqual(g['shown'], 6)
        self.assertLess(g['skin_off_m'], 0.0002)
        self.assertGreater(g['skin_dent_m'], 0.005)            # the ball was in it, so that there was something to record
        self.assertFalse(g['skin_soft_again'])
        self.assertLess(g['cloth_off_m'], 0.001)
        self.assertLess(g['ball_off_m'], 0.001)
        self.assertFalse(g['computed_again'])
        self.assertEqual(g['ended'], 1)

    def test_what_breaks_keeps_its_volume_and_weight(self):
        g = self.part('break')
        self.assertAlmostEqual(g['volume'], 1, delta=0.001)
        self.assertEqual(g['one_sided_bonds'], 0)
        self.assertEqual(g['laid_bodies'], 1)                  # its own weight does not break it
        self.assertEqual(g['touched_bodies'], 1)
        self.assertTrue(g['ball_goes_on'])
        for k, kg in (('dropped', 200), ('shot', 200), ('wall', 200), ('hit', 25)):
            self.assertGreater(g[k + '_bodies'], 2, k)
            self.assertAlmostEqual(g[k + '_kg'], kg, delta=0.1, msg=k)
        self.assertTrue(g['wall_stands'])

    def test_without_compute_shaders_godot_moves_it(self):
        g = self.part('fallback')
        self.assertFalse(g['on_gpu'])
        self.assertTrue(g['godot_moves_it'])
        self.assertIn('compute shaders', g['fire_why_not'])


if __name__ == '__main__':
    unittest.main()
