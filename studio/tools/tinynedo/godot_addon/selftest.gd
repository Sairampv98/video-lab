extends SceneTree
## Physical facts the nodes must show, on this computer's GPU. Prints one line per part; tests/test_tinynedo.py reads them.
##   godot --path PROJECT --script res://addons/tinynedo/selftest.gd -- sheet|ball|hair|bone

var _here: String = get_script().resource_path.get_base_dir()


func _initialize() -> void:
	await process_frame                # nodes are in the tree from the first frame on
	var world := Node3D.new()
	root.add_child(world)
	var out := {}
	match OS.get_cmdline_user_args()[0]:
		"sheet": out = _sheet(world)
		"ball": out = _ball(world)
		"hair": out = _hair(world)
		"bone": out = _bone(world)
	print("SELFTEST ", JSON.stringify(out))
	quit()


func _ball_shape(parent: Node3D, radius: float, at: Vector3) -> CollisionShape3D:
	var c := CollisionShape3D.new()
	c.shape = SphereShape3D.new()
	c.shape.radius = radius
	c.position = at
	parent.add_child(c)
	return c


## A sheet held along one edge falls over a ball; the same again must give the same places.
func _sheet(world: Node3D) -> Dictionary:
	var ball := _ball_shape(world, 0.25, Vector3(0, 0.6, 0))
	var runs := []
	for k in 2:
		var s = load(_here + "/cloth.gd").new()
		s.mesh = PlaneMesh.new()
		s.mesh.size = Vector2(1.0, 1.0)
		s.mesh.subdivide_width = 23
		s.mesh.subdivide_depth = 23
		s.position = Vector3(0, 1.0, 0)
		s.held = [AABB(Vector3(-1, -0.1, -0.51), Vector3(2, 0.2, 0.02))] as Array[AABB]
		s.colliders = [NodePath("../" + ball.name)] as Array[NodePath]
		world.add_child(s)
		for f in 25:
			s.shot_time = f / 24.0
		var now: PackedVector3Array = s.points_now()
		var gap := INF
		var low := INF
		var moved := 0.0
		for p in now:
			gap = minf(gap, p.distance_to(ball.position) - 0.25)
			low = minf(low, p.y)
			if absf(p.z + 0.5) < 0.005 and absf(p.y - 1.0) < 0.005:
				moved += 1.0
		runs.append({"now": now, "gap": gap, "low": low, "held": moved, "error": s.error})
		s.free()
	var apart := 0.0
	for i in runs[0].now.size():
		apart = maxf(apart, runs[0].now[i].distance_to(runs[1].now[i]))
	return {"error": runs[0].error, "points": runs[0].now.size(), "gap_m": runs[0].gap, "lowest_m": runs[0].low, "held": runs[0].held, "twice_apart_m": apart}


## A soft ball falls 0.85 m and comes back up.
func _ball(world: Node3D) -> Dictionary:
	var b = load(_here + "/cloth.gd").new()
	b.kind = 1
	b.cells = 4
	b.damping = 0.0
	b.mesh = SphereMesh.new()
	b.mesh.radius = 0.15
	b.mesh.height = 0.3
	b.mesh.radial_segments = 16
	b.mesh.rings = 8
	b.position = Vector3(0, 1.0, 0)
	world.add_child(b)
	var lows := []
	var flat := INF
	for f in 25:
		b.shot_time = f / 24.0
		var lo := INF
		var hi := -INF
		for p in b.points_now():
			lo = minf(lo, p.y)
			hi = maxf(hi, p.y)
		lows.append(lo)
		flat = minf(flat, hi - lo)
	return {"error": b.error, "fell_in_8_frames_m": lows[0] - lows[8], "flattest_m": flat, "rebound_m": lows.slice(12).max(), "lowest_m": lows.min()}


## A cloth on a bone, all in one engine frame as in a shot's pre-roll: it starts where the bone is, and follows it.
func _bone(world: Node3D) -> Dictionary:
	var sk := Skeleton3D.new()
	sk.add_bone("chest")
	sk.position = Vector3(3, 0, 0)
	world.add_child(sk)
	sk.set_bone_pose_position(0, Vector3(2, 1.5, 0))
	var on := BoneAttachment3D.new()
	on.bone_name = "chest"
	on.set_use_external_skeleton(true)
	world.add_child(on)
	on.set_external_skeleton(on.get_path_to(sk))
	var s = load(_here + "/cloth.gd").new()
	s.mesh = PlaneMesh.new()
	s.mesh.orientation = PlaneMesh.FACE_Z
	s.mesh.size = Vector2(0.4, 0.6)
	s.mesh.subdivide_width = 9
	s.mesh.subdivide_depth = 14
	s.position = Vector3(0, -0.3, 0)
	s.held = [AABB(Vector3(-1, 0.29, -1), Vector3(2, 0.1, 2))] as Array[AABB]
	on.add_child(s)
	var off := 0.0
	var fast := 0.0
	for f in 13:
		var bone := Vector3(2 + f / 24.0, 1.5, 0)            # 1 m/s
		sk.set_bone_pose_position(0, bone)
		s.shot_time = f / 24.0
		var high := Vector3(0, -INF, 0)
		for p in s.points_now():
			high = p if p.y > high.y else high
		off = maxf(off, maxf(absf(high.y - 1.5), absf(high.x - 3 - bone.x) - 0.2))
		fast = maxf(fast, s._solver.fastest())
	return {"error": s.error, "held_off_m": off, "fastest": fast}


## A full head of hair that shakes for two and a half seconds: held at the roots, outside the head, not drawn out, and not
## standing on end.
func _hair(world: Node3D) -> Dictionary:
	var head := MeshInstance3D.new()
	head.mesh = SphereMesh.new()
	head.mesh.radius = 0.17
	head.mesh.height = 0.34
	head.position.y = 1.15
	world.add_child(head)
	var shape := _ball_shape(head, 0.17, Vector3.ZERO)
	var h = load(_here + "/hair.gd").new()
	h.grow_on = NodePath("../" + head.name)
	h.colliders = [NodePath("../%s/%s" % [head.name, shape.name])] as Array[NodePath]
	h.part = AABB(Vector3(-1, 0.02, -1), Vector3(2, 2, 2))
	h.strands = 500
	h.length = 0.42
	world.add_child(h)
	var longest := 0.0
	var inside := INF
	var roots := 0.0
	var on_end := 0
	for f in 60:
		head.position.x = 0.22 * sin(maxf(0.0, f - 12) / 24.0 * TAU * 0.8)
		h.shot_time = f / 24.0
		var x: PackedFloat32Array = h._solver.positions()
		for i in x.size() / 4:
			var p := Vector3(x[i * 4], x[i * 4 + 1], x[i * 4 + 2])
			inside = minf(inside, p.distance_to(head.position) - 0.17)
			if i % 16 == 0:
				roots = maxf(roots, absf(p.distance_to(head.position) - 0.172))
			else:
				longest = maxf(longest, p.distance_to(Vector3(x[i * 4 - 4], x[i * 4 - 3], x[i * 4 - 2])) / 0.028)
				on_end += int(i % 16 == 15 and p.y > head.position.y + 0.2)
	return {"error": h.error, "outside_head_m": inside, "roots_off_m": roots, "longest": longest, "on_end": on_end, "limited": h.limited}
