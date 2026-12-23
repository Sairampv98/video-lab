extends SceneTree
## Physical facts the nodes must show, on this computer's GPU. Prints one line of JSON.
##   godot --path PROJECT --script res://addons/godot_tinynedo/selftest.gd -- sheet|ball|drop|hair|comb|bone|touch|skin|flag|pull|crowd [plain]
## plain: with the shaders for a GPU without subgroups.

@warning_ignore_start("integer_division")      # meant: counts and indices

const Solver := preload("solver.gd")

var _here: String = get_script().resource_path.get_base_dir()


func _initialize() -> void:
	await process_frame                # nodes are in the tree from the first frame on
	var world := Node3D.new()
	root.add_child(world)
	var out := {}
	Solver.no_subgroups = OS.get_cmdline_user_args().has("plain")
	match OS.get_cmdline_user_args()[0]:
		"sheet": out = _sheet(world)
		"ball": out = _ball(world)
		"hair": out = _hair(world)
		"bone": out = _bone(world)
		"drop": out = _drop(world)
		"comb": out = _comb(world)
		"touch": out = _touch(world)
		"skin": out = await _skin(world)
		"flag": out = _flag(world)
		"pull": out = _pull(world)
		"crowd": out = _crowd(world)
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


## A cloth falls on a ball that is the last of 41 colliders; the solver takes only 32.
func _crowd(world: Node3D) -> Dictionary:
	var s = load(_here + "/cloth.gd").new()
	s.mesh = PlaneMesh.new()
	s.mesh.size = Vector2(0.8, 0.8)
	s.mesh.subdivide_width = 15
	s.mesh.subdivide_depth = 15
	s.position = Vector3(0, 1, 0)
	var list: Array[NodePath] = []
	for i in 41:
		var ball := _ball_shape(world, 0.25, Vector3(0, 0.6, 0) if i == 40 else Vector3(3.0 + i, 0.6, 0))
		ball.name = "Crowd%d" % i
		list.append(NodePath("../" + ball.name))
	s.colliders = list
	world.add_child(s)
	for f in 15:
		s.shot_time = f / 24.0
	var gap := INF
	var high := -INF
	for p: Vector3 in s.points_now():
		gap = minf(gap, p.distance_to(Vector3(0, 0.6, 0)) - 0.25)
		high = maxf(high, p.y)
	return {"error": s.error, "gap_m": gap, "highest_m": high}


## A cloth on a body that is pulled down at 3 g for a third of a second and stops: how high its lower edge gets over the held
## one, left to gravity and with `pull_limit`.
func _pull(world: Node3D) -> Dictionary:
	var out := {"error": ""}
	for limit: float in [0.0, 4.0]:
		var on := Node3D.new()
		on.position = Vector3(0, 6, 0)
		world.add_child(on)
		var s = load(_here + "/cloth.gd").new()
		s.mesh = PlaneMesh.new()
		s.mesh.orientation = PlaneMesh.FACE_Z
		s.mesh.size = Vector2(0.4, 0.6)
		s.mesh.subdivide_width = 9
		s.mesh.subdivide_depth = 14
		s.position = Vector3(0, -0.3, 0)
		s.pull_limit = limit
		s.held = [AABB(Vector3(-1, 0.29, -1), Vector3(2, 0.1, 2))] as Array[AABB]
		on.add_child(s)
		var over := -INF
		var off := 0.0
		for f in 21:
			var t := clampf((f - 4) / 24.0, 0.0, 8.0 / 24.0)
			on.position.y = 6.0 - 0.5 * 29.4 * t * t
			s.shot_time = f / 24.0
			var now: PackedVector3Array = s.points_now()
			var low := 0.0
			var high := 0.0
			var n := 0
			for i in now.size():
				if s._data.pinned[i] > 0.5:
					high += now[i].y
					off = maxf(off, absf(now[i].y - on.position.y))
					n += 1
				else:
					low += now[i].y
			over = maxf(over, low / (now.size() - n) - high / n)
		out["free" if limit == 0.0 else "limited"] = {"middle_over_held_m": over, "held_off_m": off}
		out.error += s.error
	return out


## Hair on a ball that looks to +X: how much of it hangs over the face, as it falls and combed back.
func _comb(world: Node3D) -> Dictionary:
	var out := {"error": ""}
	for combed: bool in [false, true]:
		var head := MeshInstance3D.new()
		head.mesh = SphereMesh.new()
		head.mesh.radius = 0.1
		head.mesh.height = 0.2
		head.position = Vector3(0, 1.5, 0)
		world.add_child(head)
		var shape := CollisionShape3D.new()
		shape.shape = SphereShape3D.new()
		shape.shape.radius = 0.1
		head.add_child(shape)
		var h = load(_here + "/hair.gd").new()
		h.grow_on = NodePath("../" + head.name)
		h.held_by = NodePath("../" + head.name)
		h.colliders = [NodePath("../%s/%s" % [head.name, shape.name])] as Array[NodePath]
		h.parts = [AABB(Vector3(-1, 0.05, -1), Vector3(2, 1, 2))] as Array[AABB]
		h.strands = 100
		h.length = 0.2
		if combed:
			h.comb = Vector3(-1, 0, 0)
		world.add_child(h)
		for f in 25:
			h.shot_time = f / 24.0
		var over := 0
		var x: PackedFloat32Array = h._solver.positions()
		for i in h._of_its_own():
			over += int(x[i * 4] > 0.05 and x[i * 4 + 1] < 1.53)
		out["combed" if combed else "loose"] = over
		out.error += h.error
	return out


## A soft ball and a sheet dropped on a mesh of 14,000 points. The ball's points are heavy and must not be pressed through, and
## the many held points must not disturb how both of them fall.
func _drop(world: Node3D) -> Dictionary:
	var ground := MeshInstance3D.new()
	ground.mesh = PlaneMesh.new()
	ground.mesh.size = Vector2(3, 3)
	ground.mesh.subdivide_width = 118
	ground.mesh.subdivide_depth = 118
	world.add_child(ground)
	var out := {"error": ""}
	for kind in 2:
		var s = load(_here + "/cloth.gd").new()
		s.kind = kind
		if kind == 1:
			s.mesh = SphereMesh.new()
			s.mesh.radius = 0.25
			s.mesh.height = 0.5
			s.mesh.radial_segments = 24
			s.mesh.rings = 12
		else:
			s.mesh = PlaneMesh.new()
			s.mesh.size = Vector2(0.6, 0.6)
			s.mesh.subdivide_width = 19
			s.mesh.subdivide_depth = 19
			s.damping = 0.0
			s.wind_drag = 0.0
		s.position = Vector3(0, 1.0 if kind == 1 else 0.8, 0)
		s.floor_y = -5.0
		s.touch = [NodePath("../" + ground.name)] as Array[NodePath]
		world.add_child(s)
		var lowest := INF
		var fell := 0.0
		for f in 21:
			s.shot_time = f / 24.0
			var x: PackedFloat32Array = s._solver.positions()
			var y := 0.0
			for i in s._of_its_own():
				lowest = minf(lowest, x[i * 4 + 1])
				y += x[i * 4 + 1] / s._of_its_own()
			if f == 8:
				fell = (1.0 if kind == 1 else 0.8) - y
		out["ball" if kind == 1 else "sheet"] = {"lowest_m": lowest, "fell_m": fell}
		out.error += s.error
	return out


## A sheet on a box that is lifted, a sheet on a soft ball, and hair on the first sheet: nothing goes through.
func _touch(world: Node3D) -> Dictionary:
	var box := MeshInstance3D.new()
	box.mesh = BoxMesh.new()
	box.mesh.size = Vector3(0.6, 0.4, 0.6)
	box.position = Vector3(0, 0.5, 0)
	world.add_child(box)
	var ball = load(_here + "/cloth.gd").new()
	ball.kind = 1
	ball.cells = 4
	ball.mesh = SphereMesh.new()
	ball.mesh.radius = 0.2
	ball.mesh.height = 0.4
	ball.mesh.radial_segments = 24
	ball.mesh.rings = 12
	ball.position = Vector3(2, 0.2, 0)
	world.add_child(ball)
	var sheets := []
	for on: Node3D in [box, ball]:
		var s = load(_here + "/cloth.gd").new()
		s.mesh = PlaneMesh.new()
		s.mesh.size = Vector2(0.9, 0.9)
		s.mesh.subdivide_width = 23
		s.mesh.subdivide_depth = 23
		s.position = on.position + Vector3(0, 0.3, 0)
		s.touch = [NodePath("../" + on.name)] as Array[NodePath]
		world.add_child(s)
		sheets.append(s)
	var in_box := 0.0
	var in_ball := 0.0
	for f in 31:
		box.position.y = 0.5 + 0.3 * smoothstep(12.0, 24.0, f)            # 0.9 m/s at the most
		sheets[0].shot_time = f / 24.0
		sheets[1].shot_time = f / 24.0                                     # takes the ball along
		for p in sheets[0].points_now():
			var d: Vector3 = Vector3(0.3, 0.2, 0.3) - (p - box.position).abs()
			in_box = maxf(in_box, d[d.min_axis_index()])
		var middle := Vector3.ZERO
		var skin: PackedVector3Array = ball.points_now()
		for p in skin:
			middle += p / skin.size()
		var least := INF
		for p in skin:
			least = minf(least, p.distance_to(middle))
		for p in sheets[1].points_now():
			in_ball = maxf(in_ball, least - p.distance_to(middle))
	var top := -INF
	for p in sheets[0].points_now():
		top = maxf(top, p.y)
	return {"error": sheets[0].error + sheets[1].error + ball.error, "in_box_m": in_box, "in_ball_m": in_ball, "rides_up_m": top - box.position.y - 0.2}


## A mesh on a skeleton that is bent before the first frame. The surface is where Godot itself puts it, a cloth starts in that
## pose and is held by it, and hair grows there.
func _skin(world: Node3D) -> Dictionary:
	var sk := Skeleton3D.new()
	for k in 2:
		sk.add_bone(["low", "high"][k])
		sk.set_bone_rest(k, Transform3D(Basis.IDENTITY, Vector3(0, 0.5 * k, 0)))
	sk.set_bone_parent(1, 0)
	sk.reset_bone_poses()
	sk.position = Vector3(0, 1, 0)
	world.add_child(sk)
	var plane := PlaneMesh.new()
	plane.orientation = PlaneMesh.FACE_Z
	plane.size = Vector2(0.4, 1.0)
	plane.center_offset = Vector3(0, 0.5, 0)
	plane.subdivide_width = 11
	plane.subdivide_depth = 29
	var arrays := plane.surface_get_arrays(0)
	var bones := PackedInt32Array()
	var weights := PackedFloat32Array()
	for v: Vector3 in arrays[Mesh.ARRAY_VERTEX]:
		var w := smoothstep(0.35, 0.65, v.y)
		bones.append_array([0, 1, 0, 0])
		weights.append_array([1.0 - w, w, 0.0, 0.0])
	arrays[Mesh.ARRAY_BONES] = bones
	arrays[Mesh.ARRAY_WEIGHTS] = weights
	var mesh := ArrayMesh.new()
	mesh.add_blend_shape("wide")
	mesh.blend_shape_mode = Mesh.BLEND_SHAPE_MODE_NORMALIZED
	var wide := arrays[Mesh.ARRAY_VERTEX].duplicate() as PackedVector3Array
	for i in wide.size():
		wide[i].x *= 1.5
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [[wide, arrays[Mesh.ARRAY_NORMAL], arrays[Mesh.ARRAY_TANGENT]]])
	var body := MeshInstance3D.new()
	body.mesh = mesh
	sk.add_child(body)
	body.skeleton = NodePath("..")
	var cloth = load(_here + "/cloth.gd").new()
	cloth.mesh = mesh
	cloth.held = [AABB(Vector3(-1, 0.99, -1), Vector3(2, 0.1, 2))] as Array[AABB]
	sk.add_child(cloth)
	cloth.skeleton = NodePath("..")
	var hair = load(_here + "/hair.gd").new()
	hair.grow_on = NodePath("../" + sk.name + "/" + body.name)
	hair.strands = 40
	world.add_child(hair)
	var Surface: Script = load(_here + "/surface.gd")
	var surface = Surface.new(body)
	var off := 0.0
	var roots := 0.0
	var tip := 0.0
	var longest := 0.0
	for f in 13:
		sk.set_bone_pose_rotation(1, Quaternion(Vector3.RIGHT, 1.2 + 0.05 * f))
		cloth.shot_time = f / 24.0
		hair.shot_time = f / 24.0
		var at: PackedVector3Array = surface.now()
		var now: PackedVector3Array = cloth.points_now()
		for i in now.size():
			if surface.points[i].y > 0.995:
				off = maxf(off, now[i].distance_to(at[i]))
			elif f == 0:
				tip = maxf(tip, now[i].distance_to(at[i]))
		var x: PackedFloat32Array = hair._solver.positions()
		for i in range(0, 40 * 16, 16):
			var p := Vector3(x[i * 4], x[i * 4 + 1], x[i * 4 + 2])
			var least := INF
			for q in at:
				least = minf(least, p.distance_to(q))
			roots = maxf(roots, least)
		for t in cloth.tris.size() / 3:
			longest = maxf(longest, now[cloth.tris[t * 3]].distance_to(now[cloth.tris[t * 3 + 1]]))
	await process_frame
	await process_frame
	var theirs := body.bake_mesh_from_current_skeleton_pose()
	var apart := 0.0
	var mine: PackedVector3Array = surface.now()
	var verts: PackedVector3Array = theirs.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	for i in verts.size():
		apart = maxf(apart, (sk.global_transform * verts[i]).distance_to(mine[surface.of[i]]))
	sk.reset_bone_poses()
	body.set_blend_shape_value(0, 0.6)
	await process_frame
	await process_frame
	theirs = body.bake_mesh_from_current_blend_shape_mix()
	mine = surface.now()
	verts = theirs.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var wider := 0.0
	for i in verts.size():
		apart = maxf(apart, (sk.global_transform * verts[i]).distance_to(mine[surface.of[i]]))
		wider = maxf(wider, absf(verts[i].x))
	return {"error": cloth.error + hair.error, "surface_off_m": apart, "wide_m": wider, "held_off_m": off, "start_off_m": tip, "roots_off_m": roots, "longest_edge_m": longest}


## A flag in a wind that is always the same: with `gusts` it still moves after five seconds.
func _flag(world: Node3D) -> Dictionary:
	var out := {"error": ""}
	for gusts: float in [0.0, 0.4]:
		var s = load(_here + "/cloth.gd").new()
		s.mesh = PlaneMesh.new()
		s.mesh.orientation = PlaneMesh.FACE_Z
		s.mesh.size = Vector2(0.8, 0.5)
		s.mesh.subdivide_width = 19
		s.mesh.subdivide_depth = 11
		s.position = Vector3(0, 2, 0)
		s.weight = 0.08
		s.bend = 3.0e-5
		s.careful_folds = false
		s.wind = Vector3(7, 0, 0.5)
		s.gusts = gusts
		s.held = [AABB(Vector3(-0.41, -1, -1), Vector3(0.02, 2, 2))] as Array[AABB]
		world.add_child(s)
		var far := 0.0
		var lowest := INF
		var highest := -INF
		var before := PackedVector3Array()
		for f in 121:
			s.shot_time = f / 24.0
			if f < 72:
				continue
			var now: PackedVector3Array = s.points_now()
			var end := -INF
			var way := 0.0
			for i in now.size():
				end = maxf(end, now[i].x)
				way += now[i].distance_to(before[i]) / now.size() if not before.is_empty() else 0.0
			before = now
			far += way
			lowest = minf(lowest, end)
			highest = maxf(highest, end)
		out["steady" if gusts == 0.0 else "gusts"] = {"way_m": far, "reach_least_m": lowest + 0.4, "reach_most_m": highest + 0.4}
		out.error += s.error
	return out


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
	h.parts = [AABB(Vector3(-1, 0.02, -1), Vector3(2, 2, 2))] as Array[AABB]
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
