extends Node3D
# Round 5 FX bench (Godot side): one base scene (ground, sphere, box, emissive torus, sun, sky, AgX)
# with effect switches, rendered frame by frame by Movie Maker at a fixed clock.
#
# Run:
#   godot --path godot --rendering-method forward_plus --write-movie out.avi --fixed-fps 24 \
#         --resolution 1920x1080 --quit-after 60 -- --fx clouds,fog --frames 12
# Effects (comma list): clouds, fog, water, grade, bloom, ssr, dof  (motion blur is not built in)
# The driver (../run_bench.py) times it with tools/measure.py.

var fx := {}
var frame := 0
var frames := 12
var fps := 24.0
var cam: Camera3D
var env: Environment
var sun: DirectionalLight3D
var floor_mi: MeshInstance3D
var group: Node3D
var water_mi: MeshInstance3D

func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	var i := 0
	while i < a.size():
		if a[i] == "--fx" and i + 1 < a.size():
			for n in a[i + 1].split(","):
				fx[n.strip_edges()] = true
			i += 2
		elif a[i] == "--frames" and i + 1 < a.size():
			frames = int(a[i + 1])
			i += 2
		else:
			i += 1
	_build()
	_apply(0)
	print("BENCH godot fx=%s frames=%d renderer=%s" % [",".join(fx.keys()), frames, RenderingServer.get_current_rendering_method()])

func _process(_d: float) -> void:
	frame += 1
	if frame >= frames:
		get_tree().quit()
		return
	_apply(frame)

func _build() -> void:
	# ---------------- world
	env = Environment.new()
	env.background_mode = Environment.BG_SKY
	env.tonemap_mode = 4                     # AgX (same value as looks/stage/environment.tres)
	env.tonemap_exposure = 1.05
	env.ambient_light_source = 2             # colour
	env.ambient_light_color = Color(0.62, 0.66, 0.82)
	env.ambient_light_energy = 0.35
	env.reflected_light_source = 2           # sky
	env.ssao_enabled = true
	env.ssao_radius = 1.0
	env.ssao_intensity = 1.8
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.04
	env.adjustment_saturation = 1.04
	var sky := Sky.new()
	if fx.has("clouds"):
		var cm := ShaderMaterial.new()
		cm.shader = load("res://clouds.gdshader")
		cm.set_shader_parameter("sun_dir", Vector3(-6.0, 9.0, 6.0).normalized())
		sky.sky_material = cm
	else:
		var sm := ProceduralSkyMaterial.new()
		sm.sky_top_color = Color("#12203c")
		sm.sky_horizon_color = Color("#d7a274")
		sm.ground_horizon_color = Color("#2a2119")
		sm.ground_bottom_color = Color("#05070c")
		sm.sky_energy_multiplier = 1.0
		sm.ground_energy_multiplier = 1.0
		sky.sky_material = sm
	env.sky = sky
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)

	# ---------------- sun
	sun = DirectionalLight3D.new()
	sun.light_color = Color("#ffe9cf")
	sun.light_energy = 2.2
	sun.shadow_enabled = true
	sun.shadow_blur = 1.5
	sun.light_angular_distance = 1.5
	sun.directional_shadow_max_distance = 60.0
	sun.light_volumetric_fog_energy = 0.6
	add_child(sun)
	sun.look_at_from_position(Vector3(-6, 9, 6), Vector3.ZERO, Vector3.UP)

	# ---------------- ground
	floor_mi = MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(80, 80)
	floor_mi.mesh = pm
	var fm := StandardMaterial3D.new()
	fm.albedo_color = Color("#1a1d24")
	fm.roughness = 0.78
	fm.metallic = 0.0
	fm.metallic_specular = 0.5
	floor_mi.material_override = fm
	add_child(floor_mi)

	# ---------------- objects (one rotating group: motion blur / animation target)
	group = Node3D.new()
	add_child(group)

	var sph := MeshInstance3D.new()
	var sm2 := SphereMesh.new()
	sm2.radius = 1.0
	sm2.height = 2.0
	sph.mesh = sm2
	sph.position = Vector3(-2.6, 1.0, 0.2)
	var m1 := StandardMaterial3D.new()
	m1.albedo_color = Color("#d9894a")
	m1.roughness = 0.35
	m1.metallic = 0.6
	sph.material_override = m1
	group.add_child(sph)

	var bx := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(1.4, 1.4, 1.4)
	bx.mesh = bm
	bx.position = Vector3(-0.2, 0.75, -0.3)
	bx.rotation = Vector3(0.45, 0.65, 0.2)
	var m2 := StandardMaterial3D.new()
	m2.albedo_color = Color("#5a7dff")
	m2.roughness = 0.4
	bx.material_override = m2
	group.add_child(bx)

	var tor := MeshInstance3D.new()
	var tm := TorusMesh.new()
	tm.inner_radius = 0.5
	tm.outer_radius = 0.8
	tm.rings = 64
	tm.ring_segments = 32
	tor.mesh = tm
	tor.position = Vector3(2.4, 1.3, 0.0)
	tor.rotation = Vector3(0.4, 0.3, 0.0)
	var m3 := StandardMaterial3D.new()
	m3.albedo_color = Color("#18c9ff")
	m3.emission_enabled = true
	m3.emission = Color("#18c9ff")
	m3.emission_energy_multiplier = 3.0
	tor.material_override = m3
	group.add_child(tor)

	# ---------------- camera
	cam = Camera3D.new()
	cam.fov = 40.0
	cam.near = 0.05
	cam.far = 400.0
	add_child(cam)
	cam.look_at_from_position(Vector3(0, 2.2, 7.5), Vector3(0, 1.0, -0.5), Vector3.UP)

	# ---------------- effect switches
	if fx.has("bloom"):
		env.glow_enabled = true
		env.glow_intensity = 0.9
		env.glow_strength = 1.1
		env.glow_bloom = 0.12
		env.glow_hdr_threshold = 0.85
		env.glow_blend_mode = 1
	if fx.has("grade"):
		env.adjustment_enabled = true
		env.adjustment_contrast = 1.22
		env.adjustment_saturation = 1.28
		env.adjustment_brightness = 1.0
		env.tonemap_exposure = 1.15
	if fx.has("ssr"):
		env.ssr_enabled = true
		env.ssr_max_steps = 64
		env.ssr_fade_in = 0.15
		env.ssr_fade_out = 2.0
		fm.roughness = 0.12
		fm.metallic_specular = 0.6
	if fx.has("fog"):
		env.volumetric_fog_enabled = true
		env.volumetric_fog_density = 0.022
		env.volumetric_fog_albedo = Color("#dfe2f5")
		env.volumetric_fog_anisotropy = 0.6
		env.volumetric_fog_length = 80.0
		env.volumetric_fog_ambient_inject = 0.2
		env.volumetric_fog_sky_affect = 0.25
		sun.light_volumetric_fog_energy = 1.0
		var sp := SpotLight3D.new()
		sp.light_color = Color("#9fd0ff")
		sp.light_energy = 60.0
		sp.spot_range = 40.0
		sp.spot_angle = 18.0
		sp.spot_attenuation = 0.9
		sp.shadow_enabled = true
		sp.light_volumetric_fog_energy = 14.0
		add_child(sp)
		sp.look_at_from_position(Vector3(-5.5, 6.5, 4.0), Vector3(0.0, 0.4, 0.0), Vector3.UP)
	if fx.has("water"):
		env.ssr_enabled = true
		env.ssr_max_steps = 64
		env.ssr_fade_in = 0.15
		env.ssr_fade_out = 2.0
		water_mi = MeshInstance3D.new()
		var wpm := PlaneMesh.new()
		wpm.size = Vector2(80, 80)
		water_mi.mesh = wpm
		water_mi.position = Vector3(0, 0.02, 0)
		var wm := ShaderMaterial.new()
		wm.shader = load("res://water.gdshader")
		water_mi.material_override = wm
		add_child(water_mi)
	if fx.has("dof"):
		var attr := CameraAttributesPractical.new()
		attr.dof_blur_far_enabled = true
		attr.dof_blur_far_distance = 6.5
		attr.dof_blur_far_transition = 4.0
		attr.dof_blur_near_enabled = true
		attr.dof_blur_near_distance = 1.2
		attr.dof_blur_near_transition = 1.0
		attr.dof_blur_amount = 0.08
		cam.attributes = attr

func _apply(f: int) -> void:
	var t := f / fps
	if group:
		group.rotation.y = t * 0.8
		var tor := group.get_child(2) as Node3D
		if tor:
			tor.rotation.y = t * 2.0
