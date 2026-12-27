extends SceneTree
## Water beside a character and a campfire, for the reflections of cloud batch 57.
## --script res://water_mirror_still.gd -- MODE [WxH] [WAVES]
## MODE: plain (the water as before), ssr (Godot's screen-space reflections on), probe (a reflection probe), angle (`reflect_scene`), mirror
## (`mirror`). WAVES 1: the water falls over first. TRIAL: full (the mirror's picture as big as the screen), every2.
## Pictures res://pics/mirror_MODE_WAVES_FRAME.png: frames 90 and 120 to 123, with waves 30 and 60 to 63. FRAME: the median time of a whole frame, ms.
const Water := preload("res://addons/godot_tinynedo/water.gd")
const Fire := preload("res://addons/godot_tinynedo/fire.gd")

func _mat(c: Color, rough := 0.8) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	return m

func _put(mesh: Mesh, at: Vector3, m: Material) -> MeshInstance3D:
	var n := MeshInstance3D.new()
	n.mesh = mesh
	n.material_override = m
	n.position = at
	root.add_child(n)
	return n

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var mode: String = args[0] if args.size() > 0 else "mirror"
	var wh: String = args[1] if args.size() > 1 else "960x540"
	var waves := args.size() > 2 and args[2] == "1"
	root.size = Vector2i(int(wh.get_slice("x", 0)), int(wh.get_slice("x", 1)))
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
	await process_frame
	var cam := Camera3D.new()
	root.add_child(cam)
	cam.fov = 50
	cam.look_at_from_position(Vector3(0, 1.0, 3.4), Vector3(0, 0.45, 0))
	var w := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.25, 0.35, 0.55)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.5, 0.55, 0.65)
	e.ambient_light_energy = 0.5
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	e.ssr_enabled = mode == "ssr"
	w.environment = e
	root.add_child(w)
	var sun := DirectionalLight3D.new()
	sun.light_energy = 0.8
	root.add_child(sun)
	sun.look_at_from_position(Vector3(1, 2, 1.5), Vector3.ZERO)
	var ground := PlaneMesh.new()
	ground.size = Vector2(12, 12)
	_put(ground, Vector3.ZERO, _mat(Color(0.35, 0.32, 0.28)))
	var bank := BoxMesh.new()                                  # the shore behind the water
	bank.size = Vector3(4.0, 0.3, 1.0)
	_put(bank, Vector3(0, 0.15, -1.4), _mat(Color(0.3, 0.45, 0.2)))
	var body := CapsuleMesh.new()                              # a character on the shore
	body.radius = 0.16
	body.height = 1.1
	_put(body, Vector3(-0.8, 0.85, -1.3), _mat(Color(0.7, 0.2, 0.2)))
	var head := SphereMesh.new()
	head.radius = 0.13
	head.height = 0.26
	_put(head, Vector3(-0.8, 1.55, -1.3), _mat(Color(0.85, 0.65, 0.5)))
	var f := Fire.new()                                        # a campfire on the shore
	f.campfire = true
	f.radius = 0.18
	f.cells = 48
	f.size = Vector3(1.0, 2.0, 1.0)
	f.position = Vector3(0.8, 0.3, -1.4)
	root.add_child(f)
	var water := Water.new()
	water.size = Vector3(4.0, 0.4, 1.8)
	water.cells = 48
	water.fill_to = Vector3(0.5, 1.0, 1.0) if waves else Vector3(1, 0.6, 1)
	water.position = Vector3(0, 0.0, 0.0)
	water.glitter = 0.0
	water.reflect_scene = mode in ["angle", "mirror"]
	water.mirror = mode == "mirror"
	var trial: String = args[3] if args.size() > 3 else ""
	if trial == "full":
		water.mirror_size = 1.0
	elif trial == "every2":
		water.mirror_every = 2
	root.add_child(water)
	if mode == "probe":
		var probe := ReflectionProbe.new()
		probe.size = Vector3(6, 3, 6)
		probe.position = Vector3(0, 1, 0)
		probe.update_mode = ReflectionProbe.UPDATE_ALWAYS
		root.add_child(probe)
	var times := []
	var last := Time.get_ticks_usec()
	for t in 124:
		await process_frame
		var now := Time.get_ticks_usec()
		if t >= 64 and t < 120 and t != 90 and t != 91 and not (waves and t >= 30 and t <= 64):
			times.append((now - last) / 1000.0)                # the whole frame on the clock, the mirror's picture with it
		last = now
		if t in ([30, 60, 61, 62, 63] if waves else [90, 120, 121, 122, 123]):
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png("res://pics/mirror_%s_%d_%d.png" % [mode, int(waves), t])
	times.sort()
	print("FRAME median ", times[times.size() / 2])
	quit()
