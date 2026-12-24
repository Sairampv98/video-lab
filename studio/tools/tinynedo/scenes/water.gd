extends SceneTree
# Moving water: GPU ms of a step, how much it keeps its volume, what floats, and pictures. -- cells [what: basin, dam, tap, float]
const Water := preload("res://addons/godot_tinynedo/water.gd")

func _initialize() -> void:
	var a := OS.get_cmdline_user_args(); var cells := int(a[0]) if a.size() > 0 else 48; var what: String = a[1] if a.size() > 1 else "dam"
	root.size = Vector2i(1280, 720)
	await process_frame
	var cam := Camera3D.new(); cam.position = Vector3(1.6, 1.5, 2.6); cam.fov = 50; root.add_child(cam); cam.look_at(Vector3(0, 0.3, 0))
	var env := WorldEnvironment.new(); env.environment = Environment.new(); env.environment.background_mode = Environment.BG_COLOR; env.environment.background_color = Color(0.55, 0.65, 0.75)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; env.environment.ambient_light_color = Color(0.6, 0.65, 0.7); env.environment.ambient_light_energy = 0.6; root.add_child(env)
	var sun := DirectionalLight3D.new(); sun.rotation = Vector3(-0.9, 0.7, 0); root.add_child(sun)
	var floor_ := MeshInstance3D.new(); floor_.mesh = PlaneMesh.new(); floor_.mesh.size = Vector2(8, 8); var m := StandardMaterial3D.new(); var tiles := GradientTexture2D.new(); var img := Image.create(64, 64, false, Image.FORMAT_RGB8)
	for y in 64: for x in 64: img.set_pixel(x, y, Color(0.75, 0.7, 0.62) if (x / 32 + y / 32) % 2 else Color(0.45, 0.4, 0.36))
	m.albedo_texture = ImageTexture.create_from_image(img); m.uv1_scale = Vector3(16, 16, 1); floor_.material_override = m; root.add_child(floor_)
	var w = Water.new(); w.cells = cells; w.profile = true
	if what == "dam": w.fill_to = Vector3(0.35, 0.8, 1)
	if what == "tap": w.fill_to = Vector3(1, 0.1, 1); w.tap = 60.0; w.tap_at = Vector3(-0.5, 0.8, 0); w.tap_speed = Vector3(1.5, -0.5, 0)
	root.add_child(w); var balls := {}
	for k in ([["cork", 200.0, -0.5], ["wood", 600.0, 0.0], ["stone", 2500.0, 0.5]] if what == "float" else [["post", 0.0, 0.2]] if what == "dam" else []):
		var b: PhysicsBody3D = RigidBody3D.new() if k[1] > 0.0 else StaticBody3D.new(); var c := CollisionShape3D.new(); c.shape = SphereShape3D.new(); c.shape.radius = 0.16; b.add_child(c); var see := MeshInstance3D.new(); see.mesh = SphereMesh.new(); see.mesh.radius = 0.16; see.mesh.height = 0.32
		var bm := StandardMaterial3D.new(); bm.albedo_color = Color(0.85, 0.35, 0.2); see.material_override = bm; b.add_child(see); b.position = Vector3(k[2], 0.75 if k[1] > 0.0 else 0.16, 0)
		if k[1] > 0.0: b.mass = k[1] * 4.18879 * pow(0.16, 3)
		root.add_child(b); balls[k[0]] = b
	for k in 4 if what == "float" else 0:
		var wall := StaticBody3D.new(); var wc := CollisionShape3D.new(); wc.shape = BoxShape3D.new(); wc.shape.size = Vector3(0.2, 3, 2.4); wall.add_child(wc); wall.rotation.y = k * PI / 2; wall.position = Vector3(1.12, 1, 0).rotated(Vector3.UP, k * PI / 2); root.add_child(wall)
	var ground := StaticBody3D.new(); var gc := CollisionShape3D.new(); gc.shape = WorldBoundaryShape3D.new(); ground.add_child(gc); root.add_child(ground)
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
	var ms := []; var draw := []; var shots := []; var at := [12, 30, 50, 80, 140, 299]
	for t in 300:
		await process_frame
		if t > 60: ms.append(w.cost); draw.append(RenderingServer.viewport_get_measured_render_time_gpu(root.get_viewport_rid()))
		if t in at: await RenderingServer.frame_post_draw; shots.append(root.get_texture().get_image())
	ms.sort(); draw.sort()
	if w._liquid == null or w.why_not != "": print("WATER nothing: ", w.why_not); quit(); return
	var p: PackedVector3Array = w._liquid.drops(); var hs := []; for q in p: hs.append(q.y * w.cell())
	hs.sort(); var mean := 0.0; for y in hs: mean += y / hs.size()
	var litres: float = p.size() / float(Water.DROPS) * pow(w.cell(), 3) * 1000.0; var should: float = litres * 0.001 / (w.size.x * w.size.z)
	var says := ""; for k in balls: says += " %s at %.2f" % [k, balls[k].position.y]
	print("WATER cells %d %s | grid %s drops %d | step %.2f ms | whole view %.2f ms | %.0f litres: level %.3f m should be %.3f, highest drop %.2f |%s" % [cells, what, w._liquid.n, p.size(), ms[ms.size() / 2], draw[draw.size() / 2], litres, 2.0 * mean, should, hs[-1], says])
	var out := Image.create(1280, 720, false, shots[0].get_format())
	for k in 6:
		var i: Image = shots[k]; i.resize(640, 360); out.blit_rect(i.get_region(Rect2i(107, 0, 426, 360)), Rect2i(0, 0, 426, 360), Vector2i(427 * (k % 3), 360 * (k / 3)))
	out.save_png("res://water_%s_%d.png" % [what, cells])
	quit()
