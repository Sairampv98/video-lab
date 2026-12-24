extends SceneTree
# Things that break: how long the cut takes, how many bodies, CPU ms of a physics tick before and after, and pictures. -- [pieces]
const Breakable := preload("res://addons/godot_tinynedo/breakable.gd")

func _initialize() -> void:
	var a := OS.get_cmdline_user_args(); var pieces := int(a[0]) if a.size() > 0 else 30
	root.size = Vector2i(1280, 720)
	await process_frame
	var cam := Camera3D.new(); cam.position = Vector3(0.4, 1.9, 5.2); cam.fov = 50; root.add_child(cam); cam.look_at(Vector3(0, 0.7, 0))
	var env := WorldEnvironment.new(); env.environment = Environment.new(); env.environment.background_mode = Environment.BG_COLOR; env.environment.background_color = Color(0.55, 0.65, 0.75)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; env.environment.ambient_light_color = Color(0.6, 0.65, 0.7); env.environment.ambient_light_energy = 0.5; root.add_child(env)
	var sun := DirectionalLight3D.new(); sun.rotation = Vector3(-0.9, 0.7, 0); sun.shadow_enabled = true; root.add_child(sun)
	var ground := StaticBody3D.new(); var gc := CollisionShape3D.new(); gc.shape = WorldBoundaryShape3D.new(); ground.add_child(gc); var see := MeshInstance3D.new(); see.mesh = PlaneMesh.new(); see.mesh.size = Vector2(14, 14); var gm := StandardMaterial3D.new(); gm.albedo_color = Color(0.5, 0.48, 0.45); see.material_override = gm; ground.add_child(see); root.add_child(ground)
	var made := []; var ms := []
	for k in 3:                                # a pane of glass and a wall that a ball hits, a beam that falls
		var b = Breakable.new(); var box := BoxMesh.new(); box.size = [Vector3(1.1, 1.3, 0.03), Vector3(1.4, 1.4, 0.2), Vector3(1.5, 0.14, 0.14)][k]; b.mesh = box; b.kind = [Breakable.Kind.GLASS, Breakable.Kind.STONE, Breakable.Kind.WOOD][k]; b.pieces = pieces
		b.strength = [150.0, 800.0, 2500.0][k]; b.mass = [100.0, 700.0, 18.0][k]; b.reach = [0.6, 0.45, 0.5][k]; b.freeze = k < 2; b.position = [Vector3(-1.5, 0.65, 0), Vector3(0.1, 0.7, 0), Vector3(1.9, 4.5, 0)][k]
		if k == 2: b.rotation.z = 0.5
		var m := StandardMaterial3D.new(); m.albedo_color = [Color(0.6, 0.85, 0.85, 0.45), Color(0.6, 0.35, 0.28), Color(0.5, 0.34, 0.2)][k]; if k == 0: m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.roughness = 0.1
		b.material = m; var i := m.duplicate(); if k: i.albedo_color = [0, Color(0.72, 0.5, 0.42), Color(0.8, 0.62, 0.4)][k]
		b.inside = i; var t0 := Time.get_ticks_usec(); root.add_child(b); ms.append((Time.get_ticks_usec() - t0) / 1000.0); made.append(b)
	for k in 2:
		var r := RigidBody3D.new(); var c := CollisionShape3D.new(); c.shape = SphereShape3D.new(); c.shape.radius = 0.15; r.add_child(c); var rs := MeshInstance3D.new(); rs.mesh = SphereMesh.new(); rs.mesh.radius = 0.15; rs.mesh.height = 0.3; r.add_child(rs); r.mass = [2.0, 60.0][k]; r.continuous_cd = true; r.position = Vector3([-1.5, 0.1][k], 0.9, 3.0); r.linear_velocity = Vector3(0, 1.0, -14); root.add_child(r)
	var before := []; var after := []; var tick := [0, 0]; physics_frame.connect(func() -> void: tick[0] = Time.get_ticks_usec()); process_frame.connect(func() -> void: tick[1] = Time.get_ticks_usec() - tick[0]); var shots := []; var at := [8, 16, 24, 45, 80, 199]
	for t in 200:
		await process_frame
		(before if t < 8 else after).append(tick[1] / 1000.0)
		if t in at: await RenderingServer.frame_post_draw; shots.append(root.get_texture().get_image())
	before.sort(); after.sort(); var bodies := 0
	for n in root.get_children(): bodies += int(n is RigidBody3D)
	print("BREAK pieces %d | start of glass, wall, beam %.1f %.1f %.1f ms | bodies 5 -> %d | from the start of a physics tick to the frame: %.2f -> %.2f ms, worst %.2f" % [pieces, ms[0], ms[1], ms[2], bodies, before[before.size() / 2], after[after.size() / 2], after[-1]])
	var out := Image.create(1280, 720, false, shots[0].get_format())
	for k in 6:
		var i: Image = shots[k]; i.resize(640, 360); out.blit_rect(i.get_region(Rect2i(107, 0, 426, 360)), Rect2i(0, 0, 426, 360), Vector2i(427 * (k % 3), 360 * (k / 3)))
	out.save_png("res://break_%d.png" % pieces)
	quit()
