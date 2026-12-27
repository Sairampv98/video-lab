extends SceneTree
## Smooth metal and glass beside the campfire, for cloud batch 58 (M1, M2).
## --script res://shine_still.gd -- MODE [WxH] [CELLS]
## MODE: old (a metal ball and a pane of glass as Godot draws them with nothing set up), probe (a reflection probe drawn once), always
## (a probe drawn every frame), ssr (screen-space reflections), shine (the presets of shine.gd), shine_always (the same with the probe
## drawn every frame), shine_mask (only the ball and the pane take the probe).
## Pictures res://pics/shine_MODE_FRAME.png: frames 150 and 200 to 203. FRAME: the median time of a whole frame, ms.
const Fire := preload("res://addons/godot_tinynedo/fire.gd")
const Shine := preload("res://addons/godot_tinynedo/shine.gd")

func _mat(c: Color, rough := 0.8, metal := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	m.metallic = metal
	return m

func _put(mesh: Mesh, at: Vector3, m: Material, turn := Vector3.ZERO) -> MeshInstance3D:
	var n := MeshInstance3D.new()
	n.mesh = mesh
	n.material_override = m
	n.position = at
	n.rotation = turn
	root.add_child(n)
	return n

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var mode: String = args[0] if args.size() > 0 else "shine"
	var wh: String = args[1] if args.size() > 1 else "960x540"
	root.size = Vector2i(int(wh.get_slice("x", 0)), int(wh.get_slice("x", 1)))
	await process_frame
	var cam := Camera3D.new()
	root.add_child(cam)
	cam.fov = 40
	cam.look_at_from_position(Vector3(0, 1.1, 4.0), Vector3(0, 0.6, 0))
	var w := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.01, 0.012, 0.02)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.3, 0.38, 0.55)
	e.ambient_light_energy = 0.12
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	e.glow_enabled = true
	e.glow_intensity = 0.5
	e.glow_bloom = 0.05
	e.ssr_enabled = mode == "ssr"
	w.environment = e
	root.add_child(w)
	var floor_mesh := PlaneMesh.new()
	floor_mesh.size = Vector2(12, 12)
	_put(floor_mesh, Vector3.ZERO, _mat(Color(0.35, 0.33, 0.3)))
	for i in 24:                                      # a plank wall behind the fire
		var plank := BoxMesh.new()
		plank.size = Vector3(0.28, 3.2, 0.05)
		_put(plank, Vector3(-3.45 + i * 0.3, 1.6, -1.3), _mat(Color(0.36, 0.25, 0.17)))
	var log_mesh := CylinderMesh.new()
	log_mesh.top_radius = 0.06
	log_mesh.bottom_radius = 0.07
	log_mesh.height = 0.8
	var f := Fire.new()
	f.campfire = true
	f.cells = int(args[2]) if args.size() > 2 else 64
	f.cooling = 3.2
	f.burn_rate = 4.0
	f.whirls = 9.0
	f.speed = 0.9
	f.position.y = 0.08
	for i in 3:
		_put(log_mesh, Vector3(0, 0.07, 0), _mat(Color(0.12, 0.08, 0.05)), Vector3(PI / 2, i * PI / 3, 0))
	root.add_child(f)
	var ball := SphereMesh.new()
	ball.radius = 0.28
	ball.height = 0.56
	var pane := BoxMesh.new()
	pane.size = Vector3(1.4, 1.1, 0.02)
	var metal: Material = _mat(Color(0.8, 0.8, 0.8), 0.15, 1.0)
	var glass: Material
	if mode.begins_with("shine"):
		metal = Shine.metal(Color(0.8, 0.8, 0.8), 0.15)
		glass = Shine.glass()
	else:
		glass = _mat(Color(0.9, 0.95, 1.0, 0.15), 0.05)
		glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	var shiny := [_put(ball, Vector3(1.0, 0.28, 0.3), metal), _put(pane, Vector3(-1.0, 0.56, 0.6), glass, Vector3(0, 1.2, 0))]   # the pane beside the fire, turned to mirror it
	if mode in ["probe", "always"]:
		var probe := ReflectionProbe.new()
		probe.size = Vector3(7, 3.4, 6)
		probe.position = Vector3(0, 1.0, 0.4)
		probe.box_projection = true
		probe.interior = true
		probe.update_mode = ReflectionProbe.UPDATE_ALWAYS if mode == "always" else ReflectionProbe.UPDATE_ONCE
		root.add_child(probe)
	elif mode.begins_with("shine"):
		var room := Shine.room(root, Vector3(0, 1.0, 0.4), Vector3(7, 3.4, 6), [f], shiny if mode == "shine_mask" else [])
		if mode == "shine_always":                     # the same, but the probe drawn every frame: what the cheap way stands in for
			room.set_process(false)
			room.update_mode = ReflectionProbe.UPDATE_ALWAYS
	var times := []
	var last := Time.get_ticks_usec()
	for t in 204:
		await process_frame
		var now := Time.get_ticks_usec()
		if t >= 120 and t < 200 and t != 150 and t != 151:
			times.append((now - last) / 1000.0)
		last = now
		if t in [150, 200, 201, 202, 203]:
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png("res://pics/shine_%s_%d.png" % [mode, t])
	times.sort()
	print("FRAME median ", times[times.size() / 2])
	quit()
