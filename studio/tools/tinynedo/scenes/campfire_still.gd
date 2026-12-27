extends SceneTree
## The campfire still: --script res://campfire_still.gd -- [plain|campfire|haze|body|blur|all|glow] [WxH] [CELLS]. Pictures res://pics/MODE_FRAME.png: frames 140,
## 180, 220 and four in a row, 252 to 255. Without arguments: campfire, 1920x1080, 128 cells.
const Fire := preload("res://addons/godot_tinynedo/fire.gd")
func _mat(c: Color, rough := 0.8, metal := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	m.metallic = metal
	return m
func _put(mesh: Mesh, at: Vector3, m: Material, turn := Vector3.ZERO) -> void:
	var n := MeshInstance3D.new()
	n.mesh = mesh
	n.material_override = m
	n.position = at
	n.rotation = turn
	root.add_child(n)
func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var mode: String = args[0] if args.size() > 0 else "campfire"
	var wh: String = args[1] if args.size() > 1 else "1920x1080"
	root.size = Vector2i(int(wh.get_slice("x", 0)), int(wh.get_slice("x", 1)))
	await process_frame
	var cam := Camera3D.new()
	root.add_child(cam)
	cam.fov = 40
	cam.look_at_from_position(Vector3(0, 1.1, 4.0), Vector3(0, 0.85, 0))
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
	w.environment = e
	root.add_child(w)
	var floor_mesh := PlaneMesh.new()
	floor_mesh.size = Vector2(12, 12)
	_put(floor_mesh, Vector3.ZERO, _mat(Color(0.35, 0.33, 0.3)))
	for i in 24:                                      # a plank wall: straight lines behind the flame
		var plank := BoxMesh.new()
		plank.size = Vector3(0.28, 3.2, 0.05)
		_put(plank, Vector3(-3.45 + i * 0.3, 1.6, -1.3), _mat(Color(0.36, 0.25, 0.17)))
	var log_mesh := CylinderMesh.new()
	log_mesh.top_radius = 0.06
	log_mesh.bottom_radius = 0.07
	log_mesh.height = 0.8
	var ball := SphereMesh.new()
	ball.radius = 0.28
	ball.height = 0.56
	_put(ball, Vector3(-1.05, 0.28, 0.1), _mat(Color(0.75, 0.58, 0.48), 0.6))
	_put(ball, Vector3(1.05, 0.28, 0.1), _mat(Color(0.8, 0.8, 0.8), 0.15, 1.0))
	var f := Fire.new()
	f.campfire = mode != "plain"
	f.heat_haze = mode in ["haze", "all"]                 # cloud batch 53: each alone on the campfire, or all three
	f.glowing_body = mode in ["body", "all"]
	f.motion_blur = mode in ["blur", "all"]
	f.embers = 600 if mode == "glow" else 0             # cloud batch 54: glowing logs and embers
	for i in 3:
		_put(log_mesh, Vector3(0, 0.07, 0), f.logs_look() if mode == "glow" else _mat(Color(0.12, 0.08, 0.05)), Vector3(PI / 2, i * PI / 3, 0))
	f.cells = int(args[2]) if args.size() > 2 else 128
	f.cooling = 3.2
	f.burn_rate = 4.0
	f.whirls = 9.0
	f.speed = 0.9
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
	f.position.y = 0.08
	root.add_child(f)
	for t in 260:
		await process_frame
		if t in [140, 180, 220, 252, 253, 254, 255]:
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png("res://pics/%s_%d.png" % [mode, t])
	print("DRAW ", RenderingServer.viewport_get_measured_render_time_gpu(root.get_viewport_rid()))
	print("CELLS ", f._gas.n if f._gas else "none", " WHY '", f.why_not, "'")
	quit()
