extends Node
## Swappable shading layer for scenes built by previz2godot (an autoload; the scene itself carries no lights).
## Chosen on the command line: -- --look plain|pretty|outdoor|anime|ids  [--exposure F] [--sun F] [--no-dof] [--pass beauty|alpha]
##   plain  : flat key + fill, cream background, no post effects (fast drafts)
##   pretty : the studio look from STYLE.md: AgX, exposure 1.1, warm sun with soft PCSS shadows, SSAO, glow,
##            a shadow-catcher floor that melts into the background, depth of field on the shot's target
##   outdoor: daylight for scenes built from a video script (tools/script3d.py): a procedural sky, a sun and fog whose
##            colours and direction come from the root's palette meta ("outdoor": sun_dir, sun_color, sun_energy,
##            sky_top, sky_horizon, ground, ambient_energy, fill, fog_color, fog_density, exposure), long shadows, no floor
##   anime  : the outdoor (or pretty) light with characters drawn as cel animation: three flat tones and an ink line
##            (anime_look.gd)
##   ids    : every stand-in shape unshaded in its previz group colour on black, labels and floor hidden.
##            It matches cpp-motion-guide's ID pass, so compare.py can measure how well the two renders agree.
## A look reads only what every built shot has: ShotCamera, ShotTarget, the Floor group and previz_group metas.

const MATTE := {0: Color8(0, 0, 0), 11: Color8(0, 0, 0), 1: Color8(26, 38, 51), 2: Color8(219, 71, 43), 3: Color8(219, 71, 43),
	4: Color8(255, 203, 108), 5: Color8(255, 203, 108), 6: Color8(255, 203, 108), 7: Color8(255, 203, 108),
	8: Color8(41, 217, 212), 9: Color8(46, 120, 189), 10: Color8(130, 76, 163), 14: Color8(130, 76, 163), 12: Color8(82, 148, 171)}

var args := {}
var look := "plain"
var _cam: Camera3D
var _target: Node3D
var _attr: CameraAttributesPractical


func _ready() -> void:
	process_priority = 100        # after shot_driver.gd has posed the frame
	var raw := OS.get_cmdline_user_args()
	var i := 0
	while i < raw.size():
		var k := raw[i].trim_prefix("--")
		if i + 1 < raw.size() and not raw[i + 1].begins_with("--"):
			args[k] = raw[i + 1]; i += 2
		else:
			args[k] = "1"; i += 1
	look = args.get("look", "plain")


## The Compatibility renderer (OpenGL) has no SSAO, SSIL or depth of field and tone-maps in a different space, so the
## same exposure looks brighter and flatter than Forward+. A gain of 0.68 matches the mean brightness of the How it
## travelled well shot, frame 150 (2026-12-20). Distant tree shadows still come out lighter.
## --renderer-gain F overrides it.
func _renderer_gain() -> float:
	if args.has("renderer-gain"):
		return float(args["renderer-gain"])
	return 0.68 if RenderingServer.get_current_rendering_method() == "gl_compatibility" else 1.0


## Called by shot_driver.gd from its _ready, so the very first rendered frame already has the look.
func apply(scene: Node) -> void:
	if scene.get_node_or_null("ShotCamera") == null:
		return
	_cam = scene.get_node("ShotCamera")
	_target = scene.get_node_or_null("ShotTarget")
	call("_look_" + look, scene)


func _env(bg: Color) -> Environment:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = bg
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(1, 0.98, 0.95)
	env.ambient_light_energy = 0.6
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	return env


func _add(scene: Node, n: Node) -> void:
	scene.add_child(n)


func _sun(scene: Node, energy: float, color: Color, from: Vector3, soft: float) -> DirectionalLight3D:
	var s := DirectionalLight3D.new()
	s.name = "LookSun"
	s.light_energy = float(args.get("sun", energy))
	s.light_color = color
	s.shadow_enabled = true
	s.light_angular_distance = soft
	s.shadow_blur = 1.2
	s.directional_shadow_max_distance = 12.0
	s.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	_add(scene, s)
	s.look_at_from_position(from, Vector3.ZERO, Vector3.UP)
	return s


func _look_plain(scene: Node) -> void:
	var we := WorldEnvironment.new()
	we.environment = _env(Color("#E9E2D4"))
	_add(scene, we)
	_sun(scene, 1.4, Color("#fff4e6"), Vector3(-3, 6, 4), 0.0)


func _look_pretty(scene: Node) -> void:
	# AgX greys a light background: a lighter, warmer input at energy 1.4 comes out near STYLE.md's #E9E2D4
	var env := _env(Color(0.968, 0.953, 0.918))
	env.background_energy_multiplier = float(args.get("bg-energy", 1.4))
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = float(args.get("exposure", 1.1)) * _renderer_gain()
	env.ambient_light_energy = 0.55
	env.ssao_enabled = true
	env.ssao_radius = 0.35
	env.ssao_intensity = 1.6
	env.ssao_power = 1.5
	# glow only on real highlights (the lamp bulb): a low threshold hazes thin dark text on white paper
	env.glow_enabled = float(args.get("glow", 0.3)) > 0.0
	env.glow_intensity = float(args.get("glow", 0.3))
	env.glow_hdr_threshold = float(args.get("glow-threshold", 2.5))
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.05
	env.adjustment_saturation = 1.2
	var we := WorldEnvironment.new()
	we.environment = env
	_add(scene, we)
	# angular_distance 0 with a wide PCF blur: soft edges without the speckle PCSS gives at low sample counts
	var sun := _sun(scene, 2.2, Color("#ffe9cf"), Vector3(-2.5, 5.0, 3.0), 0.0)
	sun.shadow_blur = 2.5
	var fill := DirectionalLight3D.new()
	fill.light_energy = 0.35
	fill.light_color = Color("#dfe8ff")
	_add(scene, fill)
	fill.look_at_from_position(Vector3(3, 2, -2), Vector3.ZERO, Vector3.UP)
	# shadow catcher: the floor shows only where shadows fall, so it melts into the cream background
	for f in get_tree().get_nodes_in_group("shotspec_floor"):
		var m := StandardMaterial3D.new()
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.shadow_to_opacity = true
		m.albedo_color = Color(0.2, 0.18, 0.16, 0.75)
		m.roughness = 1.0
		(f as MeshInstance3D).material_override = m
		(f as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if not args.has("no-dof"):
		_attr = CameraAttributesPractical.new()
		_attr.dof_blur_far_enabled = true
		_attr.dof_blur_near_enabled = true
		_attr.dof_blur_amount = float(args.get("dof", 0.06))
		_cam.attributes = _attr
	if args.get("pass", "beauty") == "alpha":
		env.background_mode = Environment.BG_CLEAR_COLOR
		get_viewport().transparent_bg = true


func _col(v, fallback: Color) -> Color:
	if typeof(v) == TYPE_STRING:
		return Color(v)
	if typeof(v) == TYPE_ARRAY and v.size() >= 3:
		return Color(float(v[0]), float(v[1]), float(v[2]))
	return fallback


func _look_outdoor(scene: Node) -> void:
	var pal: Dictionary = scene.get_meta("palette", {})
	var o: Dictionary = pal.get("outdoor", {})
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = _col(o.get("sky_top"), Color(0.32, 0.5, 0.78))
	sky_mat.sky_horizon_color = _col(o.get("sky_horizon"), Color(0.7, 0.78, 0.86))
	sky_mat.ground_horizon_color = sky_mat.sky_horizon_color
	sky_mat.ground_bottom_color = _col(o.get("ground"), Color(0.25, 0.3, 0.18))
	sky_mat.sun_angle_max = 20.0
	var sky := Sky.new()
	sky.sky_material = sky_mat
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = float(o.get("ambient_energy", 0.8))
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = float(args.get("exposure", o.get("exposure", 1.0))) * _renderer_gain()
	env.ssao_enabled = true
	env.ssao_radius = 0.6
	env.ssao_intensity = 1.2
	env.fog_enabled = float(o.get("fog_density", 0.004)) > 0.0
	env.fog_light_color = _col(o.get("fog_color"), sky_mat.sky_horizon_color)
	env.fog_density = float(o.get("fog_density", 0.004))
	env.fog_aerial_perspective = 0.6
	env.fog_sky_affect = 0.0
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.04
	env.adjustment_saturation = float(o.get("saturation", 1.12))
	var we := WorldEnvironment.new()
	we.environment = env
	_add(scene, we)
	var sun := DirectionalLight3D.new()
	sun.name = "LookSun"
	sun.light_energy = float(args.get("sun", o.get("sun_energy", 1.6)))
	sun.light_color = _col(o.get("sun_color"), Color("#fff1dc"))
	sun.shadow_enabled = true
	sun.shadow_blur = 1.5
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance = float(o.get("shadow_distance", 60.0))
	_add(scene, sun)
	var d := Vector3(0.37, -0.82, 0.44)        # the direction sunlight travels, Godot axes
	var sd = o.get("sun_dir")
	if typeof(sd) == TYPE_ARRAY and sd.size() == 3:
		d = Vector3(float(sd[0]), float(sd[1]), float(sd[2]))
	d = d.normalized()
	var up := Vector3.UP if absf(d.y) < 0.99 else Vector3.FORWARD
	sun.look_at_from_position(-d * 50.0, Vector3.ZERO, up)
	# a soft light from beside the camera, so that a face in the shade can still be read; it goes with the camera
	if float(o.get("fill", 0.0)) > 0.0 and _cam != null:
		var fill := DirectionalLight3D.new()
		fill.name = "LookFill"
		fill.light_energy = float(o["fill"])
		fill.light_color = sky_mat.sky_horizon_color.lerp(Color.WHITE, 0.6)
		fill.light_specular = 0.0
		fill.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY
		fill.rotation_degrees = Vector3(-12.0, 25.0, 0.0)
		_cam.add_child(fill)
	for f in get_tree().get_nodes_in_group("shotspec_floor"):
		(f as Node3D).visible = false
	# land marked {"surface": "land"} in the spec gets a grass colour from the palette, with world-space noise for variation
	var ground := _col(o.get("ground"), Color(0.22, 0.28, 0.14))
	var grass: StandardMaterial3D = null
	for n in scene.find_children("*", "Node3D", true, false):
		var meta = n.get_meta("shotspec", {})
		if typeof(meta) == TYPE_DICTIONARY and meta.get("surface", "") == "land":
			if grass == null:
				grass = StandardMaterial3D.new()
				var noise := FastNoiseLite.new()
				noise.frequency = 0.08
				noise.fractal_octaves = 4
				var ramp := Gradient.new()
				ramp.set_color(0, ground.darkened(0.25))
				ramp.set_color(1, ground.lightened(0.18))
				var tex := NoiseTexture2D.new()
				tex.noise = noise
				tex.seamless = true
				tex.width = 512
				tex.height = 512
				tex.color_ramp = ramp
				grass.albedo_texture = tex
				grass.uv1_triplanar = true
				grass.uv1_world_triplanar = true
				grass.uv1_scale = Vector3(0.12, 0.12, 0.12)
				grass.roughness = 0.95
			for mi in n.find_children("*", "MeshInstance3D", true, false):
				(mi as MeshInstance3D).material_override = grass
	if args.has("dof"):
		_attr = CameraAttributesPractical.new()
		_attr.dof_blur_far_enabled = true
		_attr.dof_blur_amount = float(args.get("dof", 0.04))
		_cam.attributes = _attr
	var mist = o.get("mist")
	if typeof(mist) == TYPE_DICTIONARY:
		_mist(scene, env, sun, mist, _col(mist.get("color"), sky_mat.sky_horizon_color))
	_glow(scene)
	_cam.far = 2000.0


## A prop that shines (script3d.py: "light") glows itself too: its own colours give light, so pale glass is bright and dark metal stays dark.
func _glow(scene: Node) -> void:
	for n in scene.find_children("*", "Node3D", true, false):
		var spec = n.get_meta("shotspec", {})
		if typeof(spec) != TYPE_DICTIONARY or not (spec as Dictionary).has("lamp"):
			continue
		for mi in n.find_children("*", "MeshInstance3D", true, false):
			for i in (mi as MeshInstance3D).get_surface_override_material_count():
				var m := (mi as MeshInstance3D).get_active_material(i) as BaseMaterial3D
				if m == null:
					continue
				m = m.duplicate()
				m.emission_enabled = true
				m.emission_texture = m.albedo_texture
				m.emission = Color.WHITE if m.albedo_texture == null else Color.BLACK
				m.emission_operator = BaseMaterial3D.EMISSION_OP_ADD
				m.emission_energy_multiplier = 1.2
				(mi as MeshInstance3D).set_surface_override_material(i, m)


## Mist with shafts of sun (tools/mist.py): Godot's volumetric fog, lit by the sun through its shadows, thick at the ground and
## thinning out upwards (a FogVolume with a height falloff). Worked out again every frame (no temporal reprojection), so a frame
## looks the same however it is reached. Forward+ only.
func _mist(scene: Node, env: Environment, sun: DirectionalLight3D, m: Dictionary, colour: Color) -> void:
	env.volumetric_fog_enabled = true
	env.volumetric_fog_density = 0.0                         # only the volume below has mist in it
	env.volumetric_fog_albedo = colour
	env.volumetric_fog_anisotropy = 0.6                      # light scatters forward: shafts toward the sun are brightest
	env.volumetric_fog_length = float(m.get("length_m", 80.0))
	env.volumetric_fog_detail_spread = 2.0
	env.volumetric_fog_ambient_inject = 0.08                  # little light from the sky: the sun's shafts and the shade stand apart
	env.volumetric_fog_sky_affect = 0.15
	env.volumetric_fog_temporal_reprojection_enabled = false
	sun.light_volumetric_fog_energy = float(m.get("shafts", 1.5))
	var fv := FogVolume.new()
	fv.name = "Mist"
	fv.shape = RenderingServer.FOG_VOLUME_SHAPE_BOX
	var h := maxf(float(m.get("height_m", 3.0)), 0.1)
	fv.size = Vector3(400.0, h * 8.0, 400.0)
	var mat := FogMaterial.new()
	mat.density = float(m.get("density", 0.04))
	mat.albedo = colour
	mat.height_falloff = 1.0 / h
	mat.edge_fade = 0.05
	fv.material = mat
	_add(scene, fv)
	var foot := float(m.get("foot", 0.0))                    # the land under what the camera looks at (script3d.py)
	fv.position = Vector3(0.0, foot + h * 4.0, 0.0)          # the box stands on it, 8 heights tall: the mist thins out upwards


func _look_anime(scene: Node) -> void:
	load(get_script().resource_path.get_base_dir().path_join("anime_look.gd")).apply(self, scene)


func _look_ids(scene: Node) -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color.BLACK
	env.ambient_light_source = Environment.AMBIENT_SOURCE_DISABLED
	var we := WorldEnvironment.new()
	we.environment = env
	_add(scene, we)
	for f in get_tree().get_nodes_in_group("shotspec_floor"):
		(f as Node3D).visible = false
	for l in scene.find_children("*", "Label3D", true, false):
		(l as Node3D).visible = false
	for mi in scene.find_children("*", "MeshInstance3D", true, false):
		if mi.has_meta("previz_group"):
			var m := StandardMaterial3D.new()
			m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			m.albedo_color = MATTE.get(int(mi.get_meta("previz_group")), Color8(240, 117, 33))
			(mi as MeshInstance3D).material_override = m
	# compare against stand-ins only: show every StandIn, hide every model
	for n in scene.find_children("StandIn", "Node3D", true, false):
		(n as Node3D).visible = true
	for n in scene.find_children("Model", "", true, false):
		if n is Node3D:
			(n as Node3D).visible = false
	for n in scene.find_children("*", "Node3D", true, false):
		if n.has_meta("stand_in_only"):
			(n as Node3D).visible = true
	get_viewport().msaa_3d = Viewport.MSAA_DISABLED
	get_viewport().screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED


## A real lens (tools/lens.py does the same sums): when the shot names a focus, the camera carries focus_m and f_stop each frame
## and what is sharp runs from the near to the far limit of a thin lens on a 36 mm sensor; the blur past them grows to the
## blur disc of a point far away. Keep it the same as lens.py (tests/test_macro_camera.py).
const COC_MM := 36.0 / 1500.0
const PX_PER_AMOUNT := 140.0               # Godot's blur disc is about 140 px wide at dof_blur_amount 1, whatever the picture's size
                                           # (measured 24 Dec on llvmpipe at 640 and 1280 wide: 136 to 157 px for amounts 0.1 to 0.4)


static func lens_limits(lens_mm: float, f_stop: float, focus_m: float) -> Vector2:
	var f := lens_mm / 1000.0
	var s := maxf(focus_m, f * 1.001)
	var h := (lens_mm * lens_mm / (f_stop * COC_MM) + lens_mm) / 1000.0
	var near := s * (h - f) / (h + s - 2.0 * f)
	var far := s * (h - f) / (h - s) if s < h else INF
	return Vector2(near, far)


static func lens_disc(lens_mm: float, f_stop: float, focus_m: float, at_m: float) -> float:
	var f := lens_mm / 1000.0
	var s := maxf(focus_m, f * 1.001)
	var d := maxf(at_m, f * 1.001)
	return (f * f / f_stop) * absf(d - s) / (d * (s - f)) * 1000.0 / 36.0


## Godot's depth of field for a thin lens: lens.py godot() (the same two points a side; keep them the same)
static func lens_godot(lens_mm: float, f_stop: float, focus_m: float, width_px: float) -> Dictionary:
	var lim := lens_limits(lens_mm, f_stop, focus_m)
	var full := lens_disc(lens_mm, f_stop, focus_m, focus_m / 4.0)
	var out := {"near": maxf(lim.x, 0.0005), "near_transition": maxf(lim.x - focus_m / 4.0, 0.0005),
		"amount": minf(full * width_px / PX_PER_AMOUNT, 1.0), "far": -1.0, "far_transition": 0.0}
	if is_finite(lim.y):
		out["far"] = lim.y
		out["far_transition"] = maxf(2.0 * (2.0 * focus_m - lim.y), 0.0005)
	return out


func _real_lens() -> void:
	if _attr == null:
		_attr = CameraAttributesPractical.new()
		_cam.attributes = _attr
	var lens := 18.0 / tan(deg_to_rad(_cam.fov) / 2.0)
	var width := float(_cam.get_viewport().get_visible_rect().size.x)
	var g := lens_godot(lens, float(_cam.get_meta("f_stop", 2.8)), float(_cam.get_meta("focus_m")), width)
	_attr.dof_blur_near_enabled = true
	_attr.dof_blur_near_distance = g["near"]
	_attr.dof_blur_near_transition = g["near_transition"]
	_attr.dof_blur_far_enabled = g["far"] > 0.0
	if g["far"] > 0.0:
		_attr.dof_blur_far_distance = g["far"]
		_attr.dof_blur_far_transition = g["far_transition"]
	_attr.dof_blur_amount = g["amount"]


func _process(_delta: float) -> void:
	if _cam and _cam.has_meta("focus_m"):
		_real_lens()
		return
	if _attr and _target and _cam:
		var d := _cam.global_position.distance_to(_target.global_position)
		_attr.dof_blur_far_distance = d * 1.6
		_attr.dof_blur_far_transition = d * 1.2
		_attr.dof_blur_near_distance = d * 0.55
		_attr.dof_blur_near_transition = d * 0.35
