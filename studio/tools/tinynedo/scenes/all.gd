extends SceneTree
# Everything at once: cloth on a ball, fur, fire, moving water with a floating ball, a pane that a ball breaks. Whole frames by the clock, one physics
# tick in each. -- [without: cloth, fur, fire, water, glass]
const A := "res://addons/godot_tinynedo/"

func _mat(c: Color, both := false) -> StandardMaterial3D:
	var m := StandardMaterial3D.new(); m.albedo_color = c; m.roughness = 0.7
	if both: m.cull_mode = BaseMaterial3D.CULL_DISABLED
	if c.a < 1.0: m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	return m

func _ball(b: PhysicsBody3D, r: float, at: Vector3, c: Color) -> PhysicsBody3D:
	var s := CollisionShape3D.new(); s.shape = SphereShape3D.new(); s.shape.radius = r; b.add_child(s); var m := MeshInstance3D.new(); m.mesh = SphereMesh.new(); m.mesh.radius = r; m.mesh.height = 2 * r; m.material_override = _mat(c); b.add_child(m); b.position = at; root.add_child(b); return b

func _initialize() -> void:
	var no := OS.get_cmdline_user_args(); root.size = Vector2i(1280, 720)
	await process_frame
	var cam := Camera3D.new(); cam.position = Vector3(0, 2.0, 5.6); cam.fov = 50; root.add_child(cam); cam.look_at(Vector3(0, 0.7, 0))
	var env := WorldEnvironment.new(); env.environment = Environment.new(); env.environment.background_mode = Environment.BG_COLOR; env.environment.background_color = Color(0.16, 0.19, 0.26); env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; env.environment.ambient_light_color = Color(0.6, 0.65, 0.75); env.environment.ambient_light_energy = 0.4; root.add_child(env)
	var sun := DirectionalLight3D.new(); sun.rotation = Vector3(-0.9, 0.7, 0); sun.shadow_enabled = true; root.add_child(sun)
	var ground := StaticBody3D.new(); var gc := CollisionShape3D.new(); gc.shape = WorldBoundaryShape3D.new(); ground.add_child(gc); var see := MeshInstance3D.new(); see.mesh = PlaneMesh.new(); see.mesh.size = Vector2(14, 14); see.material_override = _mat(Color(0.45, 0.43, 0.4)); ground.add_child(see); root.add_child(ground)
	if not "cloth" in no:
		_ball(StaticBody3D.new(), 0.35, Vector3(-2.2, 0.6, 0), Color(0.7, 0.7, 0.7)); var s = load(A + "soft_body.gd").new(); var p := PlaneMesh.new(); p.size = Vector2.ONE * 1.2; p.subdivide_width = 46; p.subdivide_depth = 46; s.mesh = p; s.total_mass = 0.3; s.position = Vector3(-2.2, 1.3, 0); s.material_override = _mat(Color(0.75, 0.2, 0.25), true); root.add_child(s)
	if not "fur" in no:
		var m: Node3D = _ball(StaticBody3D.new(), 0.3, Vector3(-1.1, 0.35, 0.6), Color(0.45, 0.3, 0.2)); var f = load(A + "strands.gd").new(); f.strands = 10000; f.length = 0.08; m.get_child(1).add_child(f)
	if not "fire" in no:
		var f = load(A + "fire.gd").new(); f.position = Vector3(0, 0, -0.4); root.add_child(f)
	if not "water" in no:
		var w = load(A + "water.gd").new(); w.size = Vector3(1.4, 0.8, 1.4); w.cells = 32; w.fill_to = Vector3(0.45, 0.9, 1); w.position = Vector3(1.4, 0, 0.3); root.add_child(w); var b: RigidBody3D = _ball(RigidBody3D.new(), 0.12, Vector3(1.6, 0.7, 0.3), Color(0.9, 0.5, 0.15)); b.mass = 2.5
	if not "glass" in no:
		var g = load(A + "breakable.gd").new(); var box := BoxMesh.new(); box.size = Vector3(0.9, 1.1, 0.03); g.mesh = box; g.kind = 1; g.strength = 150.0; g.mass = 70.0; g.reach = 0.6; g.pieces = 30; g.freeze = true; g.material = _mat(Color(0.6, 0.85, 0.85, 0.45)); g.position = Vector3(2.9, 0.55, -0.3); root.add_child(g)
		var b: RigidBody3D = _ball(RigidBody3D.new(), 0.12, Vector3(2.9, 0.7, 4.5), Color(0.8, 0.8, 0.8)); b.mass = 4.0; b.continuous_cd = true; b.linear_velocity = Vector3(0, 2.0, -9)
	var ms := []; var shots := []; var at := [20, 40, 60, 100, 180, 299]; var t0 := 0
	for t in 300:
		t0 = Time.get_ticks_usec(); await process_frame
		if t > 20 and not t - 1 in at: ms.append((Time.get_ticks_usec() - t0) / 1000.0)
		if t in at: await RenderingServer.frame_post_draw; shots.append(root.get_texture().get_image())
	ms.sort()
	print("ALL without %s | whole frame median %.2f ms, 19 of 20 under %.2f, worst %.2f" % [no, ms[ms.size() / 2], ms[int(ms.size() * 0.95)], ms[-1]])
	var out := Image.create(1280, 720, false, shots[0].get_format())
	for k in 6:
		var i: Image = shots[k]; i.resize(426, 240); out.blit_rect(i, Rect2i(0, 0, 426, 240), Vector2i(427 * (k % 3), 240 * (k / 3)))
	if no.is_empty(): out.get_region(Rect2i(0, 0, 1280, 480)).save_png("res://all.png"); shots[2].save_png("res://all_big.png")
	quit()
