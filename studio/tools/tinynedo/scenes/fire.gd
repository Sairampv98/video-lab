extends SceneTree
# Fire and smoke: GPU ms of a step by size, and pictures. -- cells [steps] [what: plain, ball, burst, smoke]
const Fire := preload("res://addons/godot_tinynedo/fire.gd")

func _initialize() -> void:
	var a := OS.get_cmdline_user_args(); var cells := int(a[0]) if a.size() > 0 else 64; var steps := int(a[1]) if a.size() > 1 else 40; var what: String = a[2] if a.size() > 2 else "plain"
	root.size = Vector2i(1280, 720)
	await process_frame
	var cam := Camera3D.new(); cam.position = Vector3(0, 1.5, 4.2); cam.fov = 50; root.add_child(cam)
	var env := WorldEnvironment.new(); env.environment = Environment.new(); env.environment.background_mode = Environment.BG_COLOR; env.environment.background_color = Color(0.05, 0.06, 0.09)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; env.environment.ambient_light_color = Color(0.3, 0.35, 0.45); env.environment.ambient_light_energy = 0.4; env.environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC; root.add_child(env)
	var sun := DirectionalLight3D.new(); sun.rotation = Vector3(-0.9, 0.7, 0); sun.light_energy = 0.7; root.add_child(sun)
	var floor_ := MeshInstance3D.new(); floor_.mesh = PlaneMesh.new(); floor_.mesh.size = Vector2(12, 12); var m := StandardMaterial3D.new(); m.albedo_color = Color(0.35, 0.33, 0.3); floor_.material_override = m; root.add_child(floor_)
	var f = Fire.new(); f.cells = cells; f.steps = steps; f.profile = true
	if what == "smoke": f.fuel = 0.0; f.smoke = 6.0; f.heat = 0.35; f.light_energy = 0.0
	if what == "burst": f.emitting = false; f.size = Vector3(3, 3, 3)
	root.add_child(f)
	var ball: AnimatableBody3D = null
	if what == "ball":
		ball = AnimatableBody3D.new(); var c := CollisionShape3D.new(); c.shape = SphereShape3D.new(); c.shape.radius = 0.3; ball.add_child(c); var see := MeshInstance3D.new(); see.mesh = SphereMesh.new(); see.mesh.radius = 0.3; see.mesh.height = 0.6; ball.add_child(see); ball.position = Vector3(0, 1.1, 0); root.add_child(ball)
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
	var ms := []; var draw := []; var shots := []; var at := [20, 40, 70, 110, 170, 239]
	for t in 240:
		if what == "burst" and t == 8: f.burst(Vector3(0, 0.3, 0), 0.4, 1.0)
		if ball: ball.position.x = 0.5 * sin(t * 0.05)
		await process_frame
		if t > 60: ms.append(f.cost); draw.append(RenderingServer.viewport_get_measured_render_time_gpu(root.get_viewport_rid()))
		if t in at: await RenderingServer.frame_post_draw; shots.append(root.get_texture().get_image())
	ms.sort(); draw.sort()
	print("FIRE cells %d steps %d %s | grid %s | step %.2f ms | whole view %.2f ms | why_not '%s'" % [cells, steps, what, f._gas.n if f._gas else "-", ms[ms.size() / 2], draw[draw.size() / 2], f.why_not])
	var out := Image.create(1280, 720, false, shots[0].get_format())
	for k in 6:
		var i: Image = shots[k]; i.resize(640, 360); out.blit_rect(i.get_region(Rect2i(107, 0, 426, 360)), Rect2i(0, 0, 426, 360), Vector2i(427 * (k % 3), 360 * (k / 3)))
	out.save_png("res://fire_%s_%d.png" % [what, cells])
	quit()
