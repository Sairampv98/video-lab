extends SceneTree
## A soft body that starts inside something solid: how high and how fast does it come out?
const Take := preload("res://addons/godot_tinynedo/fast/takeover.gd")
func _initialize() -> void:
	_go.call_deferred()
func _solid(s: Shape3D, at: Vector3) -> void:
	var f := StaticBody3D.new()
	var c := CollisionShape3D.new()
	c.shape = s
	f.add_child(c)
	f.position = at
	root.add_child(f)
func _go() -> void:
	var gpu := "gpu" in OS.get_cmdline_user_args()
	if gpu:
		root.add_child(Take.new())
	var cam := Camera3D.new()
	root.add_child(cam)
	cam.look_at_from_position(Vector3(6, 3, 14), Vector3(6, 0, 0))
	var slab := BoxShape3D.new()
	slab.size = Vector3(4, 1, 4)
	var ball := SphereShape3D.new()
	ball.radius = 0.4
	var made := {}
	for w in [["slab_half", slab, -0.5, 0.0], ["slab_little", slab, -0.5, 0.45], ["plane", WorldBoundaryShape3D.new(), 0.0, 0.0], ["ball_inside", ball, 0.0, 0.0]]:
		var x := made.size() * 6.0
		if w[0] == "plane":
			x = 100.0
		else:
			_solid(w[1], Vector3(x, w[2], 0))
		for fine in [0, 6]:
			var b := SoftBody3D.new()
			var m := BoxMesh.new()
			m.subdivide_width = fine
			m.subdivide_height = fine
			m.subdivide_depth = fine
			b.mesh = m
			b.position = Vector3(x + (1.2 if fine > 0 and w[0] != "ball_inside" else 0.0), w[3], 3.0 if fine > 0 and w[0] == "ball_inside" else 0.0)
			b.collision_layer = 0
			if w[0] == "plane":
				continue
			root.add_child(b)
			made["%s_%d" % [w[0], fine]] = [b, -1e9, 0.0, 0.0]
	for i in 120:
		await physics_frame
		for k in made:
			var b: SoftBody3D = made[k][0]
			var d: Variant = Take.driver(b)
			var p := PackedVector3Array()
			if d != null and d.soft != null:
				p = d.world.points_of(d.soft)
			else:
				for v in b.get_point_count():
					p.append(PhysicsServer3D.soft_body_get_point_global_position(b.get_physics_rid(), v))
			if p.is_empty():
				continue
			var y := 0.0
			for q in p:
				y += q.y / p.size()
			made[k][1] = maxf(made[k][1], y)
			made[k][3] = maxf(made[k][3], absf(y - made[k][2]) * 60.0 if i > 0 else 0.0)
			made[k][2] = y
	for k in made:
		print("BORN %s %s %-14s highest %.2f fastest %.1f m/s end %.2f" % [ProjectSettings.get_setting("physics/3d/physics_engine"), "gpu" if gpu else "godot", k, made[k][1], made[k][3], made[k][2]])
	quit()
