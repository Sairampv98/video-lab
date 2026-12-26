"""Cloud batch 36: a room's ceiling in its own colour (tools/script3d.py, env_palette).

The light from below comes from the sky's ground colour (shot_look.gd, the outdoor look), and a ceiling sees nothing else:
under the green of the grass outside the sample room's nearly white ceiling came out dark green. A closed room now takes
the light from below from its own floor and walls.
- In Godot, lit as the outdoor look lights it, the sample room's ceiling has a hue within 10 degrees of its own colour under
  the window's (the sun's) light, or is nearly grey.
- A place without a room keeps its palette as before.
Run: <venv python> -m unittest tests.test_room_ceiling
"""
import colorsys, json, re, subprocess as sp, sys, tempfile, unittest
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'tools')]
import room as RM  # noqa: E402
import script3d as S  # noqa: E402
from test_room import sample_room  # noqa: E402
from test_tinynedo import godot  # noqa: E402

GD = '''extends SceneTree
const PAL = %s
func _initialize() -> void: go.call_deferred()
func c(a) -> Color: return Color(a[0], a[1], a[2])
func go() -> void:
	var view := SubViewport.new(); view.size = Vector2i(320, 240); view.own_world_3d = true; root.add_child(view)
	var w := Node3D.new(); view.add_child(w)
	var sm := ProceduralSkyMaterial.new(); sm.sky_top_color = c(PAL["sky_top"]); sm.sky_horizon_color = c(PAL["sky_horizon"])
	sm.ground_horizon_color = sm.sky_horizon_color; sm.ground_bottom_color = c(PAL["ground"])
	var sky := Sky.new(); sky.sky_material = sm
	var env := Environment.new(); env.background_mode = Environment.BG_SKY; env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; env.ambient_light_energy = float(PAL["ambient_energy"])
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY; env.tonemap_mode = Environment.TONE_MAPPER_AGX
	var we := WorldEnvironment.new(); we.environment = env; w.add_child(we)
	var doc := GLTFDocument.new(); var st := GLTFState.new()
	doc.append_from_file(ProjectSettings.globalize_path("res://room.glb"), st); w.add_child(doc.generate_scene(st))
	var sun := DirectionalLight3D.new(); sun.shadow_enabled = true; sun.light_color = c(PAL["sun_color"]); sun.light_energy = float(PAL["sun_energy"])
	w.add_child(sun); sun.look_at_from_position(Vector3(0, 6, -9), Vector3(0, 0, 1))      # behind the back wall, shining in
	var cam := Camera3D.new(); cam.fov = 50; w.add_child(cam); cam.look_at_from_position(Vector3(0, 1.2, 0.5), Vector3(0.01, 3.0, 0.3))
	view.render_target_update_mode = SubViewport.UPDATE_ONCE
	for k in 4: await RenderingServer.frame_post_draw
	view.get_texture().get_image().save_png("ceiling.png")
	print("CEILING done"); quit()
'''


def place(room=True):
    _, r = sample_room()
    return {'id': 'p', 'time_of_day': 'noon', 'set_pieces': [{'id': 'room', 'room': r}] if room else []}


def ceiling_colour(pal):
    """The middle of the sample room's ceiling as Godot draws it, in that palette's light."""
    _, r = sample_room()
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        RM.build(r, t / 'room.glb')
        (t / 'go.gd').write_text(GD % json.dumps({k: pal[k] for k in ('sky_top', 'sky_horizon', 'ground', 'ambient_energy', 'sun_color', 'sun_energy')}), encoding='utf-8')
        (t / 'project.godot').write_text('config_version=5\n[application]\nconfig/name="t"\n[rendering]\nrenderer/rendering_method="forward_plus"\n', encoding='utf-8')
        p = sp.run([str(godot()), '--path', str(t), '--script', 'res://go.gd'], capture_output=True, timeout=300, cwd=t)
        log = (p.stdout + p.stderr).decode('utf-8', 'replace')
        if re.search(r'no GPU device|Unable to create|no display', log, re.I):
            raise unittest.SkipTest('no GPU or no window here')
        assert 'CEILING done' in log, log[-2000:]
        from PIL import Image
        a = np.asarray(Image.open(t / 'ceiling.png').convert('RGB')).astype(float) / 255
    return a[80:160, 100:220].reshape(-1, 3).mean(0)


def hue_gap(a, b):
    d = abs(colorsys.rgb_to_hsv(*a)[0] - colorsys.rgb_to_hsv(*b)[0]) * 360
    return min(d, 360 - d)


class Palette(unittest.TestCase):
    def test_a_place_without_a_room_is_as_before(self):
        a, b = S.env_palette(place(False), {}, None), S.env_palette({'id': 'p', 'time_of_day': 'noon'}, {}, None)
        self.assertEqual(a, b)
        self.assertEqual(a['ground'], [0.34, 0.44, 0.2])        # the grass, as before batch 36
        self.assertNotIn('ground_from', a)

    def test_a_closed_room_takes_its_floor_and_walls(self):
        pal = S.env_palette(place(), {}, None)
        self.assertEqual(pal['ground_from'], 'room')
        _, r = sample_room()
        open_top = S.env_palette({'id': 'p', 'set_pieces': [{'id': 'room', 'room': dict(r, ceiling=False)}]}, {}, None)
        self.assertEqual(open_top['ground'], [0.34, 0.44, 0.2])


@unittest.skipUnless(godot(), 'Godot is not installed (GODOT in studio.env)')
class Ceiling(unittest.TestCase):
    def test_the_ceiling_keeps_its_colour(self):
        pal = S.env_palette(place(), {}, None)
        got = ceiling_colour(pal)
        own = [RM.COLOURS['ceiling'][i] * pal['sun_color'][i] for i in range(3)]
        h, s, v = colorsys.rgb_to_hsv(*got)
        self.assertGreater(v, 0.05, got)
        self.assertTrue(hue_gap(got, own) <= 10 or s < 0.08, f'ceiling {got.round(3)}: hue {360 * h:.0f}, saturation {s:.2f}; own {own}')


if __name__ == '__main__':
    unittest.main(verbosity=2)
