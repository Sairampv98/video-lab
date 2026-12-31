extends SceneTree
## What the plain solver promises, one part at a time:
##   godot --path PROJECT --script res://addons/godot_tinynedo/fast/selftest.gd -- PART
## prints SELFTEST {...}. Parts: dropin, contact, seen, net, weight, wet, wear, fur, longhair, celhair, celwet, celmove (a folder after any keeps its pictures), flesh, shapes, skin, quality, fire, firecheap, late (a folder after either keeps its pictures), firecarry, fireblow, firefuel, campfire, firelook (a folder after it keeps its pictures), fireglow (a folder after it keeps its pictures), water, waterlight, waterglitter (a folder after either keeps its pictures), waterlightmap, watermirror, shine, alleffects, firecompany (a folder after it keeps its pictures), waiting, stripes (a folder after it keeps its pictures), allfaults (a folder after it keeps its picture), neural DIR [SIZE], variants (a folder after any keeps its pictures), break, replay, fallback (with --rendering-method gl_compatibility).

const Takeover := preload("takeover.gd")
const Parts := preload("parts.gd")
const Hair := preload("../strands.gd")
const SoftNode := preload("../soft_body.gd")
const Fire := preload("../fire.gd")
const Water := preload("../water.gd")
const Breakable := preload("../breakable.gd")
const Replay := preload("../replay.gd")
const Flesh := preload("../flesh.gd")
const SkinLight := preload("../skin.gd")
const Quality := preload("../quality.gd")
const Outfit := preload("../outfit.gd")
const Shine := preload("../shine.gd")
const AllEffects := preload("all_effects.gd")
const Variants := preload("variants.gd")

var got := {"error": ""}
var stage := Node3D.new()


func _initialize() -> void:
	await process_frame
	var part: String = OS.get_cmdline_user_args()[0] if OS.get_cmdline_user_args().size() > 0 else "dropin"
	root.add_child(Takeover.new())
	root.add_child(stage)
	var cam := Camera3D.new()
	cam.position = Vector3(0, 1.5, 4)
	stage.add_child(cam)
	await call("_" + part)
	got["part"] = part
	print("SELFTEST ", JSON.stringify(got))
	quit()


func _sheet(at: Vector3, points := 16, size := 1.0, kind: Variant = null) -> SoftBody3D:
	var s: SoftBody3D = SoftBody3D.new() if kind == null else kind.new()
	var m := PlaneMesh.new()
	m.size = Vector2.ONE * size
	m.subdivide_width = points - 2
	m.subdivide_depth = points - 2
	s.mesh = m
	s.position = at
	return s


func _solid(kind: PhysicsBody3D, shape: Shape3D, at: Vector3) -> PhysicsBody3D:
	var c := CollisionShape3D.new()
	c.shape = shape
	kind.add_child(c)
	kind.position = at
	stage.add_child(kind)
	return kind


func _points(s: SoftBody3D) -> PackedVector3Array:
	var d := Takeover.driver(s)
	return d.world.points_of(d.soft) if d != null else PackedVector3Array()


func _low(s: SoftBody3D) -> float:
	var y := INF
	for p in _points(s):
		y = minf(y, p.y)
	return y


func _middle(s: SoftBody3D) -> Vector3:
	var sum := Vector3.ZERO
	var all := _points(s)
	for p in all:
		sum += p / all.size()
	return sum


## The longest any edge is, times its length at rest.
func _stretch(s: SoftBody3D) -> float:
	var d := Takeover.driver(s)
	var p := _points(s)
	var worst := 0.0
	for t in d.soft.topo.tris.size() / 3:
		var a: int = d.soft.topo.tris[t * 3]
		var b: int = d.soft.topo.tris[t * 3 + 1]
		worst = maxf(worst, p[a].distance_to(p[b]) / d.soft.rest[a].distance_to(d.soft.rest[b]))
	return worst


func _ticks(n: int) -> void:
	for t in n:
		await physics_frame


## An ordinary SoftBody3D: its pins, attachments, layers, transform, areas and methods do what they do in Godot.
func _dropin() -> void:
	var hook := Node3D.new()
	hook.position = Vector3(-0.5, 3, -0.5)
	stage.add_child(hook)
	var flag := _sheet(Vector3(0, 3, 0))
	stage.add_child(flag)
	flag.set_point_pinned(0, true, flag.get_path_to(hook))
	flag.set_point_pinned(15, true)
	_solid(StaticBody3D.new(), WorldBoundaryShape3D.new(), Vector3.ZERO)
	var lies := _sheet(Vector3(3, 0.5, 0))
	var through := _sheet(Vector3(6, 0.5, 0))
	through.collision_mask = 0
	through.collision_layer = 0
	var sent := _sheet(Vector3(9, 5, 0))
	var kicked := _sheet(Vector3(12, 5, 0), 16, 1.0, SoftNode)
	var own := _sheet(Vector3(15, 5, 0))
	own.set_meta("godot_physics", true)
	var back := _sheet(Vector3(18, 5, 0), 16, 1.0, SoftNode)
	var blown := _sheet(Vector3(21, 5, 0))
	blown.rotation.x = PI / 2
	var gone := _sheet(Vector3(24, 5, 0))
	for s in [lies, through, sent, kicked, own, back, blown, gone]:
		stage.add_child(s)
	var area := Area3D.new()
	var c := CollisionShape3D.new()
	c.shape = BoxShape3D.new()
	c.shape.size = Vector3(3, 20, 60)
	area.add_child(c)
	area.position = Vector3(21, 5, 0)
	var from := Node3D.new()
	area.add_child(from)
	area.wind_force_magnitude = 5.0
	stage.add_child(area)
	area.wind_source_path = area.get_path_to(from)
	await _ticks(10)
	got["on_gpu"] = [flag, lies, through, sent, kicked, back, blown, gone].all(func(s: SoftBody3D) -> bool: return Takeover.driver(s) != null)
	got["left_alone"] = Takeover.driver(own) == null
	hook.position += Vector3(0, 0.3, 0.2)
	var sent_from := _middle(sent)
	sent.global_position += Vector3(0, 0, 30)
	var any: Node = kicked                     # through a variable of the type SoftBody3D it would be Godot's own method
	any.apply_central_impulse(Vector3(0, 0, 3))
	gone.queue_free()
	await _ticks(2)
	got["sent_m"] = (_middle(sent) - sent_from).z
	back.solver = 1
	await _ticks(58)
	got["kicked_m"] = _middle(kicked).z
	got["blown_m"] = _middle(blown).z
	var p := _points(flag)
	var start: PackedVector3Array = Takeover.driver(flag).soft.points
	got["hook_mm"] = 1000.0 * p[0].distance_to(start[0] + Vector3(0, 0.3, 0.2))
	got["pin_mm"] = 1000.0 * p[15].distance_to(start[15])
	got["flag_low"] = _low(flag)
	got["given_back"] = Takeover.driver(back) == null
	any = back
	got["back_y"] = any.get_point_transform(0).y
	var tall := BoxMesh.new()
	lies.mesh = tall
	await _ticks(90)
	got["other_mesh_points"] = _points(lies).size()
	var about := AABB(_points(lies)[0], Vector3.ZERO)
	for q in _points(lies):
		about = about.expand(q)
	got["other_mesh_size"] = about.size.length()
	got["other_mesh_y"] = about.get_center().y
	got["through_y"] = _low(through)
	got["stretch"] = _stretch(flag)


## What it lies on, whatever its shape, and what lies on it.
func _contact() -> void:
	var shapes := {}
	var x := 0.0
	var convex := ConvexPolygonShape3D.new()
	convex.points = BoxMesh.new().get_faces()
	var level := ConcavePolygonShape3D.new()
	level.set_faces(Transform3D(Basis.from_scale(Vector3(3, 1, 3))) * PlaneMesh.new().get_faces())
	var hills := HeightMapShape3D.new()
	hills.map_width = 5
	hills.map_depth = 5
	hills.map_data = PackedFloat32Array(range(25).map(func(_i: int) -> float: return 0.0))
	var ball := SphereShape3D.new()
	var can := CylinderShape3D.new()
	var pill := CapsuleShape3D.new()
	var on := {"box": [BoxShape3D.new(), 0.5], "sphere": [ball, 0.5], "cylinder": [can, 1.0], "capsule": [pill, 1.0], "convex": [convex, 0.5], "level": [level, 0.0], "hills": [hills, 0.0]}
	for k in on:
		x += 5.0
		_solid(StaticBody3D.new(), on[k][0], Vector3(x, 0, 0))
		var s := _sheet(Vector3(x, on[k][1] + 0.2, 0), 24, 1.2)
		stage.add_child(s)
		shapes[k] = [s, on[k][1]]
	var net := _sheet(Vector3(0, 1, 0), 20, 1.5)
	stage.add_child(net)
	for i in 20:
		for e in [i, 380 + i, i * 20, i * 20 + 19]:
			net.set_point_pinned(e, true)
	var weight := RigidBody3D.new()
	weight.mass = 0.3
	var small := SphereShape3D.new()
	small.radius = 0.15
	_solid(weight, small, Vector3(0, 1.4, 0))
	var low := _sheet(Vector3(-5, 1.0, 0), 24, 1.2)
	var high := _sheet(Vector3(-5, 1.12, 0), 24, 1.2)
	stage.add_child(low)
	stage.add_child(high)
	var post := SphereShape3D.new()
	post.radius = 0.4
	_solid(StaticBody3D.new(), post, Vector3(-5, 0.3, 0))
	await _ticks(150)
	for k in shapes:
		var top := -INF
		for p in _points(shapes[k][0]):
			top = maxf(top, p.y)
		got[k + "_top_mm"] = 1000.0 * (top - shapes[k][1])
	got["weight_y"] = weight.position.y
	got["layers_mm"] = 1000.0 * (_middle(high).y - _middle(low).y)
	got["stretch"] = _stretch(high)


## The rest of the game finds the cloth: a ray, an Area3D, and only while it is there. A fast ball on a layer the cloth does
## not touch flies through where it hangs.
func _seen() -> void:
	var s := _sheet(Vector3.ZERO, 14, 1.0, SoftNode)
	s.collision_layer = 1
	s.collision_mask = 0
	var signals := []
	var area := Area3D.new()
	var c := CollisionShape3D.new()
	c.shape = BoxShape3D.new()
	c.shape.size = Vector3(3, 3, 3)
	area.add_child(c)
	area.body_entered.connect(func(b: Node) -> void: signals.append(["in", b]))
	area.body_exited.connect(func(b: Node) -> void: signals.append(["out", b]))
	stage.add_child(area)
	stage.add_child(s)
	for i in 14:
		s.set_point_pinned(i, true)
		s.set_point_pinned(14 * 13 + i, true)
	var ball := RigidBody3D.new()
	var round_ := CollisionShape3D.new()
	round_.shape = SphereShape3D.new()
	round_.shape.radius = 0.1
	ball.add_child(round_)
	ball.collision_layer = 0
	ball.collision_mask = 0
	ball.gravity_scale = 0.0
	ball.position = Vector3(0, 8, 0.2)
	ball.linear_velocity = Vector3(0, -20, 0)
	stage.add_child(ball)
	await _ticks(90)
	var ray := PhysicsRayQueryParameters3D.create(Vector3(0.1, 1, 0.1), Vector3(0.1, -1, 0.1))
	var hit := stage.get_world_3d().direct_space_state.intersect_ray(ray)
	got["ray_finds_it"] = hit.get("collider") == s
	got["ray_y"] = hit.get("position", Vector3.INF).y
	got["entered_once"] = signals.filter(func(e: Array) -> bool: return e == ["in", s]).size() == 1 and signals.filter(func(e: Array) -> bool: return e == ["out", s]).is_empty()
	got["ball_m"] = 8.0 - ball.position.y
	s.queue_free()
	await _ticks(5)
	got["gone"] = stage.get_world_3d().direct_space_state.intersect_ray(ray).is_empty()


## Bodies of three weights fall on nets of three finenesses, held all round, and stay there; and a force moves a sheet as it should.
func _net() -> void:
	var balls := []
	var x := 0.0
	for n in [4, 16, 32]:
		for kg in [0.1, 0.5, 5.0]:
			x += 4.0
			var s := _sheet(Vector3(x, 0, 0), n, 1.2, SoftNode)
			s.linear_stiffness = 1.0
			s.total_mass = 0.5
			stage.add_child(s)
			for i in n * n:
				if i % n in [0, n - 1] or i < n or i >= n * n - n:
					s.set_point_pinned(i, true)
			var b := RigidBody3D.new()
			var c := CollisionShape3D.new()
			c.shape = SphereShape3D.new()
			c.shape.radius = 0.1
			b.add_child(c)
			b.mass = kg
			b.position = Vector3(x, 0.45, 0)
			stage.add_child(b)
			balls.append(b)
	x += 4.0
	var free_ = _sheet(Vector3(x, 0, 0), 13, 0.6, SoftNode)
	free_.gravity_scale = 0.0
	free_.damping_coefficient = 0.0
	free_.total_mass = 0.2
	free_.air_drag = 0.0
	stage.add_child(free_)
	await _ticks(3)
	var from := _middle(free_).x
	for t in 30:
		free_.apply_force(84, Vector3(1, 0, 0))
		free_.apply_central_force(Vector3(1, 0, 0))
		await physics_frame
	got["forced_m"] = snappedf(_middle(free_).x - from, 0.001)
	await _ticks(120)
	var held := 0
	for b: RigidBody3D in balls:
		held += int(b.position.y > -1.0)
	got["held"] = held
	got["of"] = balls.size()


## Hanging strips in a side wind or a stream: heavy cloth is blown aside less than light cloth, also piece by piece in one mesh.
func _weight() -> void:
	var x := 0.0
	for wet: bool in [false, true]:
		var strips := {}
		for k in ["light", "heavy", "half"]:
			x += 4.0
			var s := _sheet(Vector3(x, 5, 0), 21, 1.0, SoftNode)
			s.rotation.x = PI / 2
			s.linear_stiffness = 1.0
			s.simulation_precision = 8
			s.damping_coefficient = 0.5
			s.bend_give = 5.0
			s.air_drag = 1.0
			s.total_mass = {"light": 0.1, "heavy": 0.5, "half": 0.3}[k]
			if k == "half":                    # one side five times as heavy as the other: 0.1 and 0.5 kg/m2
				var arrays: Array = s.mesh.get_mesh_arrays()
				var c := PackedColorArray()
				for p: Vector3 in arrays[Mesh.ARRAY_VERTEX]:
					c.append(Color(1, 1 if p.x > 0.0 else 0, 1))
				arrays[Mesh.ARRAY_COLOR] = c
				s.mesh = ArrayMesh.new()
				s.mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
				s.heaviest = 5.0
			if not wet:
				s.wind = Vector3(0, 0, 1.5)
			stage.add_child(s)
			var top := -INF
			for p: Vector3 in s.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
				top = maxf(top, -p.z)
			var at := 0
			for p: Vector3 in s.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
				if -p.z > top - 0.001:
					s.set_point_pinned(at, true)
				at += 1
			strips[k] = s
		if wet:
			var f: Area3D = load((get_script() as Script).resource_path.get_base_dir().path_join("../fluid_area.gd").simplify_path()).new()
			var c := CollisionShape3D.new()
			c.shape = BoxShape3D.new()
			c.shape.size = Vector3(12, 6, 12)
			f.add_child(c)
			f.flow = Vector3(0, 0, 0.05)
			f.position = Vector3(x - 4.0, 5, 0)
			stage.add_child(f)
		await _ticks(900 if wet else 240)          # in so slow a stream it takes its time
		var sum := {}
		for t in 60:                           # the mean over a second, as it flutters
			await physics_frame
			if t % 10 == 0:
				for k in strips:
					var d := Takeover.driver(strips[k])
					var p := _points(strips[k])
					for i in p.size():
						var local: Vector3 = d.soft.topo.points[i]
						if local.z > 0.45 and absf(local.x) > 0.2:
							var name_: String = k if k != "half" else ("half_heavy" if local.x > 0.0 else "half_light")
							sum[name_] = sum.get(name_, Vector2.ZERO) + Vector2(p[i].z, 1.0)
		for k in sum:
			got[("water_" if wet else "air_") + k + "_m"] = snappedf(sum[k].x / sum[k].y, 0.001)


## How wet the drawn vertices are, in the mean: what wet.gdshader sees.
func _shown_wet(s: SoftBody3D) -> float:
	var d := Takeover.driver(s)
	var one: Array = d.soft.surfaces[0]
	if not one[3].is_valid() or not d._damp:
		return 0.0
	var all := RenderingServer.get_rendering_device().buffer_get_data(one[3]).to_float32_array()
	var sum := 0.0
	for v in one[1]:
		sum += all[(one[4] & 0xffff) + v * (one[4] >> 16)]
	return snappedf(sum / one[1], 0.001)


## Dipped in water and taken out: the wind moves wet cloth and wet hair less than dry, until they have dried.
func _wet() -> void:
	var strips := {}
	var hairs := {}
	var x := 0.0
	for k in ["dry", "wet"]:
		x += 4.0
		var s := _sheet(Vector3(x, 5, 0), 21, 1.0, SoftNode)
		s.rotation.x = PI / 2
		s.linear_stiffness = 1.0
		s.simulation_precision = 8
		s.damping_coefficient = 0.5
		s.bend_give = 5.0
		s.air_drag = 1.0
		s.total_mass = 0.2
		s.dry_seconds = 3.0
		s.wind = Vector3(0, 0, 1.5)
		stage.add_child(s)
		var at := 0
		for p: Vector3 in s.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
			if p.z < -0.499:
				s.set_point_pinned(at, true)
			at += 1
		strips[k] = s
		for blown: bool in [false, true]:
			x += 4.0
			var ground := MeshInstance3D.new()
			ground.mesh = SphereMesh.new()
			ground.position = Vector3(x, 5, 0)
			stage.add_child(ground)
			var h := Hair.new()
			h.strands = 2000
			h.length = 0.2
			h.dry_seconds = 3.0
			h.wind = Vector3(0, 0, 4.0 if blown else 0.0)
			ground.add_child(h)
			hairs[k + ("_blown" if blown else "_still")] = h
	var pool: Area3D = load((get_script() as Script).resource_path.get_base_dir().path_join("../fluid_area.gd").simplify_path()).new()
	var c := CollisionShape3D.new()
	c.shape = BoxShape3D.new()
	c.shape.size = Vector3(12, 6, 12)              # around the wet three only, which hang at 16, 20 and 24 m
	pool.add_child(c)
	pool.position = Vector3(20, 5, 0)
	stage.add_child(pool)
	await _ticks(30)
	pool.free()
	await _ticks(5)
	got["dark"] = _shown_wet(strips.wet)       # as the vertices have it that are drawn
	got["dark_dry"] = _shown_wet(strips.dry)
	var h0: MeshInstance3D = hairs.wet_still
	var rd := RenderingServer.get_rendering_device()
	var pos := rd.buffer_get_data(h0._hair._buf.pos).to_float32_array()
	got["hair_dark"] = snappedf(pos[(h0._hair.points - 1) * 4 + 3], 0.01)
	var led := 0
	for s in h0._hair.strands:
		led += int(int(h0._hair.root[s * 8 + 7]) != s)
	got["led"] = snappedf(float(led) / h0._hair.strands, 0.01)
	for when in ["soon", "later"]:
		await _ticks(90 if when == "soon" else 900)
		var sum := {}
		for t in 60:                               # the mean over a second, as it flutters
			await physics_frame
			if t % 10 == 0:
				for k in strips:
					sum["cloth_" + k] = sum.get("cloth_" + k, 0.0) + _middle(strips[k]).z / 6.0
				for k in hairs:
					var p := RenderingServer.get_rendering_device().buffer_get_data(hairs[k]._hair._buf.pos).to_float32_array()
					var n: int = hairs[k]._hair.points
					var z := 0.0
					for i in range(n - 1, p.size() / 4, n):
						z += p[i * 4 + 2] * n * 4.0 / p.size()
					sum[k] = sum.get(k, 0.0) + z / 6.0
		if when == "later":
			got["dark_later"] = _shown_wet(strips.wet)
		for k in strips:
			got["cloth_%s_%s_mm" % [k, when]] = snappedf(sum["cloth_" + k] * 1000.0, 0.1)
			got["hair_%s_%s_mm" % [k, when]] = snappedf((sum[k + "_blown"] - sum[k + "_still"]) * 1000.0, 0.1)


## A tube with two bones, a skirt round it, and one that jumps far away.
func _wear() -> void:
	var skeleton := Skeleton3D.new()
	skeleton.add_bone("low")
	skeleton.add_bone("high")
	skeleton.set_bone_parent(1, 0)
	skeleton.set_bone_rest(1, Transform3D(Basis(), Vector3(0, 0.5, 0)))
	skeleton.reset_bone_poses()
	stage.add_child(skeleton)
	var body := MeshInstance3D.new()
	body.mesh = _tube(24, 21, 0.1, 0.1, 1.0, 0.0)
	skeleton.add_child(body)
	body.skeleton = body.get_path_to(skeleton)
	var skirt := SoftNode.new()
	skirt.mesh = _tube(32, 13, 0.12, 0.25, 0.4, 0.3)
	skirt.linear_stiffness = 1.0
	skirt.simulation_precision = 8
	skeleton.add_child(skirt)
	skirt.skeleton = skirt.get_path_to(skeleton)
	for i in 32:
		skirt.set_point_pinned(12 * 32 + i, true)
	for t in 90:
		skeleton.set_bone_pose_rotation(1, Quaternion(Vector3.RIGHT, 0.5 * sin(t * 0.12)))
		skeleton.rotation.y = t * 0.08
		await process_frame
	got["on_gpu"] = Takeover.driver(skirt) != null
	got["stretch"] = _stretch(skirt)
	got["inside_mm"] = _inside(skirt, skeleton)
	skeleton.position += Vector3(50, 3, 0)
	for t in 3:
		await process_frame
	got["stretch_after_jump"] = _stretch(skirt)
	got["away_m"] = _middle(skirt).distance_to(skeleton.global_position)
	var hem := _hem(skirt)
	skeleton.set_bone_pose_position(0, Vector3(3, 0.5, 2))      # a clip that has the place of the character in its bones
	skeleton.set_bone_pose_rotation(0, Quaternion(Vector3.UP, 2.0))
	await process_frame
	await process_frame
	got["hem_m"] = hem
	got["hem_after_bone_jump_m"] = _hem(skirt)
	got["stretch_after_bone_jump"] = _stretch(skirt)
	got["on_twos_mm"] = []                                      # a new pose, held, a new pose, held
	var driver = Takeover.driver(skirt)
	for t in 4:
		var was: PackedVector3Array = driver.world.points_of(driver.soft)
		if t % 2 == 0:
			skeleton.rotation.y += 0.16
		set_meta("tinynedo_hold", t % 2 == 1)
		await process_frame
		var most := 0.0
		var now: PackedVector3Array = driver.world.points_of(driver.soft)
		for i in now.size():
			most = maxf(most, now[i].distance_to(was[i]))
		got.on_twos_mm.append(1000.0 * most)
	remove_meta("tinynedo_hold")
	skirt.queue_free()
	await process_frame
	for limit: float in [0.0, 4.0]:                             # a cape: put on far from the rest pose, then a fall of 0.6 m at 3 g
		var cape := SoftNode.new()
		cape.mesh = _strip()
		cape.settle = 1.0
		cape.pull_limit = limit
		skeleton.add_child(cape)
		cape.skeleton = cape.get_path_to(skeleton)
		for i in 9:
			cape.set_point_pinned(i, true)
		var most := -INF
		for t in 60:
			await process_frame
			if Takeover.driver(cape) != null and t < 20:
				most = maxf(most, _rise(cape))
		got["cape_at_start_%d_m" % int(limit)] = most
		var from := skeleton.position
		most = -INF
		for t in 30:
			skeleton.position = from - Vector3(0, minf(0.5 * 29.4 * pow(t / 60.0, 2), 0.6), 0)
			await process_frame
			most = maxf(most, _rise(cape))
		got["cape_in_fall_%d_m" % int(limit)] = most
		cape.wind = Vector3(0, 0, -4)
		cape.gusts = 0.1 * limit                                 # 0, then 0.4
		var low := INF
		var high := 0.0
		for t in 90:
			await process_frame
			low = minf(low, Takeover.driver(cape).soft.wind.length())
			high = maxf(high, Takeover.driver(cape).soft.wind.length())
		got["wind_%d_mps" % int(limit)] = [low, high]
		cape.wind = Vector3.ZERO
		cape.total_mass *= 2.0                                   # must not let go of the edge
		for t in 30:
			await process_frame
		var hook := skeleton.global_transform * skeleton.get_bone_global_pose(1) * Vector3(0, 0.5, -0.13)
		got["cape_held_%d_mm" % int(limit)] = 1000.0 * _edge(cape).distance_to(hook)
		for i in 9:                                              # taken off
			cape.set_point_pinned(i, false)
		for t in 30:
			await process_frame
		got["cape_let_go_%d_m" % int(limit)] = hook.y - _edge(cape).y
		cape.queue_free()
		await process_frame


## A painted character with two light sheets of cloth: dressed, a skirt taken off and put on again while the leg in it swings.
func _outfit() -> void:
	var skeleton := Skeleton3D.new()
	skeleton.add_bone("leg")                                    # swings from its upper end, the trunk stands still
	skeleton.add_bone("trunk")
	skeleton.set_bone_parent(1, 0)
	skeleton.set_bone_rest(0, Transform3D(Basis(), Vector3(0, 0.5, 0)))
	skeleton.reset_bone_poses()
	stage.add_child(skeleton)
	var skin := Skin.new()
	skin.add_bind(0, Transform3D(Basis(), Vector3(0, -0.5, 0)))
	skin.add_bind(1, Transform3D(Basis(), Vector3(0, -0.5, 0)))
	var paint := StandardMaterial3D.new()
	paint.vertex_color_use_as_albedo = true                     # as Godot imports it
	var parts := {}
	for one: Array in [["body", _tube(24, 21, 0.1, 0.1, 1.0, 0.0)], ["clothes_skirt", _tube(32, 13, 0.12, 0.25, 0.4, 0.3)],
			["sheet_skirt", _red(_tube(32, 13, 0.12, 0.25, 0.4, 0.3))], ["sheet_collar", _red(_tube(32, 7, 0.12, 0.2, 0.15, 0.8))],
			["clothes_belt", _tube(32, 3, 0.15, 0.15, 0.04, 0.58)]]:       # no sheet: it stays solid
		var m := MeshInstance3D.new()
		m.name = one[0]
		m.mesh = one[1]
		m.skin = skin
		m.material_override = paint
		skeleton.add_child(m)
		m.skeleton = m.get_path_to(skeleton)
		parts[one[0]] = m
	var outfit := Outfit.new()
	skeleton.add_child(outfit)
	await outfit.dressed
	got["garments"] = outfit.garments()
	got["painted_hidden"] = not parts.clothes_skirt.visible and not parts.sheet_skirt.visible and not parts.sheet_collar.visible
	got["paint_kept"] = paint.vertex_color_use_as_albedo and not outfit.cloth("skirt").material_override.vertex_color_use_as_albedo
	var deep := {"first": 0.0, "again": 0.0}
	var jump := 0.0
	var before := PackedVector3Array()
	for t in 150:
		var q := Quaternion(Vector3.RIGHT, 0.6 * sin(t * 0.12))
		skeleton.set_bone_pose_rotation(0, q)
		skeleton.set_bone_pose_rotation(1, q.inverse())
		if t == 60:
			outfit.take_off("skirt")
		if t == 92:                                              # the leg is far out: sin(11.04) = -1
			outfit.put_on("skirt")
		await process_frame
		if t == 5:
			got["on_gpu"] = Takeover.driver(outfit.cloth("skirt")) != null and Takeover.driver(outfit.cloth("collar")) != null
		if t == 70:
			got["off"] = not outfit.is_on("skirt") and Takeover.driver(outfit.cloth("skirt")) == null and outfit.is_on("collar")
		if t > 5 and t < 60 or t > 96:
			var k := "first" if t < 60 else "again"
			deep[k] = maxf(deep[k], _in_leg(outfit.cloth("skirt"), skeleton))
		var now := _points(outfit.cloth("collar")) if t > 5 else PackedVector3Array()
		if t > 88 and t < 100 and before.size() == now.size():   # the other garment must not notice
			for i in now.size():
				jump = maxf(jump, 1000.0 * now[i].distance_to(before[i]))
		before = now
	got["belt"] = outfit.is_on("belt") and parts.clothes_belt.visible and outfit.cloth("belt") == null
	outfit.take_off("belt")
	got["belt_off"] = not outfit.is_on("belt") and not parts.clothes_belt.visible
	outfit.put_on("belt")
	got["belt_again"] = outfit.is_on("belt") and parts.clothes_belt.visible
	got["on_again"] = outfit.is_on("skirt") and Takeover.driver(outfit.cloth("skirt")) != null
	got["in_leg_mm"] = deep.first
	got["in_leg_again_mm"] = deep.again
	got["collar_jump_mm"] = jump
	outfit.queue_free()
	await process_frame
	await process_frame
	got["painted_back"] = parts.clothes_skirt.visible and skeleton.find_children("*", "SoftBody3D", true, false).is_empty()


## The red of its vertex colour says how far a point may swing: 0 at the upper edge, 1 at the lower one.
func _red(mesh: ArrayMesh) -> ArrayMesh:
	var arrays := mesh.surface_get_arrays(0)
	var p: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var box := mesh.get_aabb()
	var c := PackedColorArray()
	for q in p:
		c.append(Color(clampf(1.05 * (box.end.y - q.y) / box.size.y - 0.05, 0.0, 1.0), 0, 0))
	arrays[Mesh.ARRAY_COLOR] = c
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return m


## How deep a point is in the leg, below the place where it bends.
func _in_leg(s: SoftBody3D, skeleton: Skeleton3D) -> float:
	var deep := 0.0
	var to := (skeleton.global_transform * skeleton.get_bone_global_pose(0)).affine_inverse()
	for p in _points(s):
		var q := to * p
		if q.y < -0.1 and q.y > -0.5:
			deep = maxf(deep, 0.1 - Vector2(q.x, q.z).length())
	return 1000.0 * deep


## A cape of 0.4 x 0.5 m behind the tube, held by its upper edge: the first 9 points.
func _strip() -> ArrayMesh:
	var sheet := PlaneMesh.new()
	sheet.size = Vector2(0.4, 0.5)
	sheet.subdivide_width = 7
	sheet.subdivide_depth = 9
	sheet.orientation = PlaneMesh.FACE_Z
	var arrays := sheet.get_mesh_arrays()
	var p: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var bones := PackedInt32Array()
	var weights := PackedFloat32Array()
	for i in p.size():
		p[i] = Vector3(p[i].x, 0.75 - p[i].y, -0.13)             # PlaneMesh begins with the lower row
		bones.append_array([1, 0, 0, 0])
		weights.append_array([1.0, 0.0, 0.0, 0.0])
	arrays[Mesh.ARRAY_VERTEX] = p
	arrays[Mesh.ARRAY_BONES] = bones
	arrays[Mesh.ARRAY_WEIGHTS] = weights
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return m


func _edge(s: SoftBody3D) -> Vector3:
	var p := _points(s)
	var sum := Vector3.ZERO
	for i in 9:
		sum += p[i] / 9.0
	return sum


## How far the lower edge of such a cape is above the upper one: hanging, -0.5.
func _rise(s: SoftBody3D) -> float:
	var p := _points(s)
	var sum := 0.0
	for i in 9:
		sum += (p[p.size() - 9 + i].y - p[i].y) / 9.0
	return sum


## How far the middle of its lower edge is above that of its upper one: hanging, it is less than 0.
func _hem(s: SoftBody3D) -> float:
	var p := _points(s)
	var low := 0.0
	var high := 0.0
	for i in 32:
		low += p[i].y / 32.0
		high += p[12 * 32 + i].y / 32.0
	return low - high


## How deep a point is in the lower half of the tube, which does not bend.
func _inside(s: SoftBody3D, skeleton: Skeleton3D) -> float:
	var deep := 0.0
	for p in _points(s):
		var q := skeleton.global_transform.affine_inverse() * p
		if q.y < 0.4 and q.y > 0.0:
			deep = maxf(deep, 0.1 - Vector2(q.x, q.z).length())
	return 1000.0 * deep


func _tube(wide: int, high: int, r_top: float, r_low: float, tall: float, from: float) -> ArrayMesh:
	var p := PackedVector3Array()
	var index := PackedInt32Array()
	var bones := PackedInt32Array()
	var weights := PackedFloat32Array()
	for h in high:
		var u := h / float(high - 1)
		for w in wide:
			var y := from + tall * u
			p.append(Vector3(cos(TAU * w / wide), 0, sin(TAU * w / wide)) * lerpf(r_low, r_top, u) + Vector3(0, y, 0))
			var up := smoothstep(0.4, 0.6, y)
			bones.append_array([0, 1, 0, 0])
			weights.append_array([1.0 - up, up, 0.0, 0.0])
			if h < high - 1:
				var a := h * wide + w
				var b := h * wide + (w + 1) % wide
				index.append_array([a, b, a + wide, b, b + wide, a + wide])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = p
	arrays[Mesh.ARRAY_INDEX] = index
	arrays[Mesh.ARRAY_BONES] = bones
	arrays[Mesh.ARRAY_WEIGHTS] = weights
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return m


func _fur() -> void:
	var ground := MeshInstance3D.new()
	ground.mesh = SphereMesh.new()
	stage.add_child(ground)
	var fur := Hair.new()
	fur.strands = 2000
	fur.length = 0.1
	ground.add_child(fur)
	for t in 60:
		ground.position.x = 0.5 * sin(t * 0.3)
		await process_frame
	got["on_gpu"] = fur.on_gpu()
	if fur.on_gpu():
		var p := RenderingServer.get_rendering_device().buffer_get_data(fur._hair._buf.pos).to_float32_array()
		var far := 0.0
		var bad := 0
		for i in p.size() / 4:
			var q := Vector3(p[i * 4], p[i * 4 + 1], p[i * 4 + 2])
			bad += int(not q.is_finite())
			far = maxf(far, q.distance_to(ground.position))
		got["bad"] = bad
		got["farthest_m"] = far


## Light in the skin: a finger, a wrist and a leg of the same skin before a lamp, seen from the other side.
func _skin() -> void:
	var cam := Camera3D.new()
	stage.add_child(cam)
	cam.position = Vector3(0, 0, 0.6)
	cam.near = 0.02
	cam.make_current()
	var paint := StandardMaterial3D.new()
	paint.albedo_color = Color(0.85, 0.62, 0.52)
	var skins := []
	for k in 3:
		var m := MeshInstance3D.new()
		m.mesh = CapsuleMesh.new()
		m.mesh.radius = [0.008, 0.03, 0.07][k]
		m.mesh.height = 0.3
		m.mesh.material = paint
		m.position.x = [-0.16, -0.08, 0.08][k]
		stage.add_child(m)
		skins.append(SkinLight.new())
		m.add_child(skins[k])
	var lamp := OmniLight3D.new()              # comes after the skin and has Godot's own bias
	lamp.shadow_enabled = true
	lamp.light_energy = 4.0
	lamp.omni_range = 2.0
	lamp.position = Vector3(-0.05, 0, -0.5)
	stage.add_child(lamp)
	got["bias"] = lamp.shadow_transmittance_bias
	for how: String in ["on", "soft", "off"]:
		for s: Node in skins:
			if how == "soft":
				s.softness = 0.6
			elif how == "off":
				s.free()
		for t in 8:
			await process_frame
		await RenderingServer.frame_post_draw
		var seen := root.get_texture().get_image()
		var row := []
		for k in 3:
			var at := cam.unproject_position(Vector3([-0.16, -0.08, 0.08][k], 0, 0))
			var c := seen.get_pixelv(Vector2i(at))
			row.append([c.r, c.g, c.b])
		got[how] = row
	got["paint_untouched"] = not paint.subsurf_scatter_enabled
	got["error"] = ""


## Long hair that lies on a body, and no cloth anywhere.
func _longhair() -> void:
	var skull := MeshInstance3D.new()
	skull.mesh = SphereMesh.new()
	skull.mesh.radius = 0.1
	skull.mesh.height = 0.2
	stage.add_child(skull)
	var hair := Hair.new()
	hair.strands = 300
	hair.length = 0.3
	hair.points_each = 12
	hair.touch_body = true
	hair.lie = 0.8
	skull.add_child(hair)
	var from := Time.get_ticks_msec()
	for t in 90:
		await physics_frame
		await process_frame
	got["on_gpu"] = hair.on_gpu()
	got["points"] = 0
	got["inside"] = 0
	var pos := RenderingServer.get_rendering_device().buffer_get_data(hair._hair._buf.pos).to_float32_array()
	for k in pos.size() / 4:
		got["points"] += 1
		got["inside"] += int(k % 12 > 1 and Vector3(pos[k * 4], pos[k * 4 + 1], pos[k * 4 + 2]).length() < 0.095)
	got["seconds"] = (Time.get_ticks_msec() - from) / 1000.0


## The anime look for hair (cloud batch 43, Hair.cel()): long brown hair, computed and then replayed, drawn in its own look
## and in the anime look. Counts the tones (shades that hold at least 3 % of the hair) and the ink, and how much of the ink
## touches the background: an outline round the whole hair, not round every hair.
func _celhair() -> void:
	var keep: String = OS.get_cmdline_user_args()[1] if OS.get_cmdline_user_args().size() > 1 else ""
	var file := "user://selftest_celhair_%d.res" % OS.get_process_id()
	var view := SubViewport.new()
	view.size = Vector2i(256, 256)
	view.world_3d = root.world_3d
	root.add_child(view)
	var cam := Camera3D.new()
	view.add_child(cam)
	cam.look_at_from_position(Vector3(0.25, 1.0, 0.65), Vector3(0, 0.9, 0))
	var sky := WorldEnvironment.new()
	sky.environment = Environment.new()
	sky.environment.background_mode = Environment.BG_COLOR
	sky.environment.background_color = Color(0.6, 0.8, 1.0)
	sky.environment.ambient_light_color = Color(0.3, 0.3, 0.3)
	sky.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	stage.add_child(sky)
	var sun := DirectionalLight3D.new()
	stage.add_child(sun)
	sun.look_at_from_position(Vector3(3, 1, -1), Vector3.ZERO)       # from the side: one side lit, the other in shade
	for round_ in 2:
		var all := Node3D.new()
		var skull := MeshInstance3D.new()
		skull.name = "Skull"
		skull.mesh = SphereMesh.new()
		skull.mesh.radius = 0.1
		skull.mesh.height = 0.2
		var grey := StandardMaterial3D.new()              # a flat grey head, told apart from the hair by its colour; it hides the
		grey.albedo_color = Color(0.9, 0.9, 0.9)          # ink behind it as a head does
		grey.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		skull.mesh.material = grey
		skull.position = Vector3(0, 1, 0)
		all.add_child(skull)
		var h := Hair.new()
		h.name = "Hair"
		h.strands = 1200
		h.hairs_each = 12
		h.root_tint = Color(0.6, 0.33, 0.15)              # brown on the grey head
		h.tip_tint = Color(0.6, 0.33, 0.15)
		h.length = 0.3
		h.points_each = 12
		h.touch_body = true
		h.lie = 0.8
		skull.add_child(h)
		var r := Replay.new()
		r.name = "Replay"
		r.mode = Replay.Mode.RECORD if round_ == 0 else Replay.Mode.PLAY
		r.file = file
		r.seconds = 1.0
		all.add_child(r)
		stage.add_child(all)
		var node: MeshInstance3D = h
		var name_ := "live"
		if round_ == 0:
			while r.why_not == "" and (r.recording == null or r.recording.count < 30):
				await RenderingServer.frame_post_draw
		else:
			name_ = "replayed"
			r.playing = false
			r.time = 25.5 / 30.0
			await _ticks(6)
			for k in r.recording.tracks.size():
				if r.recording.tracks[k].kind == "hair":
					node = r._shown[k].node
		got[name_ + "_why_not"] = r.why_not
		for look in ["own", "cel"]:
			if look == "cel":
				got[name_ + "_took"] = Hair.cel(node, {"tones": 3, "ink_px": 2.0})
			for t in 4:
				await process_frame
			view.render_target_update_mode = SubViewport.UPDATE_ONCE
			await RenderingServer.frame_post_draw
			var seen := view.get_texture().get_image()
			if keep != "":
				seen.save_png(keep.path_join("%s_%s.png" % [name_, look]))
			got[name_ + "_" + look] = _tones(seen, sky.environment.background_color)
		all.queue_free()
		await process_frame
	got["skull_cel"] = Hair.cel(MeshInstance3D.new(), {})
	DirAccess.remove_absolute(file)


## The anime look of hair with its ink in one pass against two passes (cloud batch 56): replayed hair held still, the camera going
## round it by a quarter of a degree a frame. How much ink there is, and how much of it comes and goes from one frame to the next:
## a line that crawls changes far more pixels than the slow camera moves it.
func _celmove() -> void:
	var keep: String = OS.get_cmdline_user_args()[1] if OS.get_cmdline_user_args().size() > 1 else ""
	var file := "user://selftest_celmove_%d.res" % OS.get_process_id()
	var view := SubViewport.new()
	view.size = Vector2i(256, 256)
	view.world_3d = root.world_3d
	view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	root.add_child(view)
	var cam := Camera3D.new()
	view.add_child(cam)
	var sky := WorldEnvironment.new()
	sky.environment = Environment.new()
	sky.environment.background_mode = Environment.BG_COLOR
	sky.environment.background_color = Color(0.6, 0.8, 1.0)
	sky.environment.ambient_light_color = Color(0.3, 0.3, 0.3)
	sky.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	stage.add_child(sky)
	var sun := DirectionalLight3D.new()
	stage.add_child(sun)
	sun.look_at_from_position(Vector3(3, 1, -1), Vector3.ZERO)
	var node: MeshInstance3D
	for round_ in 2:
		var all := Node3D.new()
		all.name = "Head"
		var skull := MeshInstance3D.new()
		skull.name = "Skull"                             # the replay finds what it stands for by these names
		skull.mesh = SphereMesh.new()
		skull.mesh.radius = 0.1
		skull.mesh.height = 0.2
		var grey := StandardMaterial3D.new()
		grey.albedo_color = Color(0.9, 0.9, 0.9)
		grey.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		skull.mesh.material = grey
		skull.position = Vector3(0, 1, 0)
		all.add_child(skull)
		var h := Hair.new()
		h.name = "Hair"
		h.strands = 1200
		h.hairs_each = 12
		h.root_tint = Color(0.6, 0.33, 0.15)
		h.tip_tint = Color(0.6, 0.33, 0.15)
		h.length = 0.3
		h.points_each = 12
		h.touch_body = true
		h.lie = 0.8
		skull.add_child(h)
		var r := Replay.new()
		r.name = "Replay"
		r.mode = Replay.Mode.RECORD if round_ == 0 else Replay.Mode.PLAY
		r.file = file
		r.seconds = 1.0
		all.add_child(r)
		stage.add_child(all)
		if round_ == 0:
			while r.why_not == "" and (r.recording == null or r.recording.count < 30):
				await RenderingServer.frame_post_draw
			for t in 8:
				await process_frame
			all.queue_free()
			for t in 4:
				await process_frame
		else:
			r.playing = false
			r.time = 25.5 / 30.0
			await _ticks(6)
			got.why_not = r.why_not
			for k in r.recording.tracks.size():
				if r.recording.tracks[k].kind == "hair":
					node = r._shown[k].node
	var shots := {}
	for way in ["all", "lock"]:                        # ink from every hair, as it is unless asked; from one hair in twelve of each lock
		var opts := {"tones": 3, "ink_px": 2.0}
		if way == "lock":
			opts.ink_from = 12
		got["%s_took" % way] = Hair.cel(node, opts)
		got["%s_ink_from" % way] = node.material_override.next_pass.get_shader_parameter("ink_from")
		for t in 4:
			await process_frame
		var list := []
		for f in 4:
			var turn := deg_to_rad(0.25 * f)
			cam.look_at_from_position(Vector3(0, 0.9, 0) + Vector3(0.25, 0.1, 0.65).rotated(Vector3.UP, turn), Vector3(0, 0.9, 0))
			await process_frame
			view.render_target_update_mode = SubViewport.UPDATE_ONCE
			await RenderingServer.frame_post_draw
			list.append(view.get_texture().get_image())
		shots[way] = list
		var ink := 0
		var toggled := 0
		for f in 4:
			for y in 256:
				for x in 256:
					var a: Color = list[f].get_pixel(x, y)
					var dark := maxf(a.r, maxf(a.g, a.b)) < 0.13
					ink += int(dark)
					if f > 0:
						var b: Color = list[f - 1].get_pixel(x, y)
						toggled += int(dark != (maxf(b.r, maxf(b.g, b.b)) < 0.13))
		got["%s_ink_px" % way] = ink / 4
		got["%s_ink_changed" % way] = snappedf(toggled / 3.0 / maxf(ink / 4.0, 1.0), 0.001)   # of the ink, a frame
		got["%s_look" % way] = _tones(list[0], sky.environment.background_color)
	if keep != "":
		var side := Image.create(512, 256, false, shots.lock[0].get_format())
		side.blit_rect(shots.all[0], Rect2i(0, 0, 256, 256), Vector2i(0, 0))
		side.blit_rect(shots.lock[0], Rect2i(0, 0, 256, 256), Vector2i(256, 0))
		side.save_png(keep.path_join("hair_ink_all_lock.png"))
		var row := Image.create(1024, 256, false, shots.lock[0].get_format())
		for f in 4:
			row.blit_rect(shots.lock[f], Rect2i(0, 0, 256, 256), Vector2i(256 * f, 0))
		row.save_png(keep.path_join("hair_ink_four_frames.png"))
	DirAccess.remove_absolute(file)


## Wet cloth in the anime look (cloud batch 44, wet.gd cel()): a cloth of two flat tones, wet on the left and dry on the
## right with a soft change between, under the dark the plugin lays over wet cloth. Counts the colours that hold at least
## 0.3 % of the picture: in the look the two tones and their darker steps, four, with a clear edge.
func _celwet() -> void:
	var keep: String = OS.get_cmdline_user_args()[1] if OS.get_cmdline_user_args().size() > 1 else ""
	const Wet := preload("wet.gd")
	var view := SubViewport.new()
	view.size = Vector2i(256, 256)
	view.world_3d = root.world_3d
	root.add_child(view)
	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = 1.8
	view.add_child(cam)
	cam.look_at_from_position(Vector3(0, 0, 3), Vector3.ZERO)
	var sun := DirectionalLight3D.new()
	stage.add_child(sun)
	sun.look_at_from_position(Vector3(1, 1, 3), Vector3.ZERO)
	var at := PackedVector3Array()
	var colours := PackedColorArray()
	var wet := PackedFloat32Array()
	var index := PackedInt32Array()
	var n := 33
	for half in 2:                                    # two strips, each its own flat tone
		var first := at.size()
		for i in n:
			for row in 2:
				var x := -1.2 + 2.4 * i / float(n - 1)
				at.append(Vector3(x, -1.2 + 1.2 * (half + row), 0))
				colours.append([Color(0.85, 0.55, 0.3), Color(0.3, 0.45, 0.8)][half])
				wet.append(clampf(0.5 - x * 0.6, 0.0, 1.0))      # wet on the left, dry on the right, softly between
		for i in n - 1:
			var k := first + i * 2
			index.append_array([k, k + 2, k + 1, k + 1, k + 2, k + 3])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = at
	arrays[Mesh.ARRAY_COLOR] = colours
	arrays[Mesh.ARRAY_CUSTOM3] = wet
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_CUSTOM_R_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM3_SHIFT)
	var flat := StandardMaterial3D.new()               # stands in for a look's flat tone
	flat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	flat.vertex_color_use_as_albedo = true
	flat.cull_mode = BaseMaterial3D.CULL_DISABLED
	var cloth := MeshInstance3D.new()
	cloth.mesh = mesh
	cloth.material_override = flat
	cloth.material_overlay = Wet.over(flat, 0.45)
	stage.add_child(cloth)
	for look in ["own", "cel"]:
		if look == "cel":
			Wet.cel(cloth)
		for t in 3:
			await process_frame
		view.render_target_update_mode = SubViewport.UPDATE_ONCE
		await RenderingServer.frame_post_draw
		var seen := view.get_texture().get_image()
		if keep != "":
			seen.save_png(keep.path_join("wet_%s.png" % look))
		var count := {}
		for y in seen.get_height():
			for x in seen.get_width():
				var c := seen.get_pixel(x, y)
				var key := Vector3i(int(c.r * 64.0), int(c.g * 64.0), int(c.b * 64.0))
				count[key] = count.get(key, 0) + 1
		var colours_ := 0
		for k in count:
			colours_ += int(count[k] >= 0.003 * seen.get_width() * seen.get_height())
		got[look + "_colours"] = colours_
	got["cel_meta"] = cloth.get_meta(Wet.CEL, false)


func _tones(seen: Image, bg: Color) -> Dictionary:
	var w := seen.get_width()
	var h := seen.get_height()
	var kind := PackedByteArray()                      # 0 background, 1 ink, 2 hair, 3 head
	kind.resize(w * h)
	var bins := {}
	var hair := 0
	for y in h:
		for x in w:
			var c := seen.get_pixel(x, y)
			if absf(c.r - bg.r) + absf(c.g - bg.g) + absf(c.b - bg.b) < 0.12:
				continue
			if maxf(c.r, maxf(c.g, c.b)) < 0.13:
				kind[y * w + x] = 1
				continue
			if c.s < 0.12 and c.v > 0.6:
				kind[y * w + x] = 3
				continue
			kind[y * w + x] = 2
			hair += 1
			var b := int(c.get_luminance() * 32.0)
			bins[b] = bins.get(b, 0) + 1
	var tones := 0
	for b in bins:
		tones += int(bins[b] >= 0.03 * hair)
	var ink := 0
	var edge := 0
	for y in range(3, h - 3):
		for x in range(3, w - 3):
			if kind[y * w + x] != 1:
				continue
			ink += 1
			var near := false
			for dy in range(-3, 4):
				for dx in range(-3, 4):
					near = near or kind[(y + dy) * w + x + dx] == 0
			edge += int(near)
	return {"hair_px": hair, "tones": tones, "ink_px": ink, "ink_at_edge": float(edge) / maxf(ink, 1.0)}



## Where the fuel of a fire is, in the node's space: the middle along x and how much there is (cloud batch 47).
func _fuel(f: Node3D) -> Vector2:
	var n: Vector3i = f._gas.n
	var h: float = f.size.y / n.y
	var g := _cells(f, "gas%d" % f._gas._turn)
	var at := 0.0
	var all := 0.0
	for i in g.size() / 4:
		at += g[i * 4 + 2] * (i % n.x + 0.5 - 0.5 * n.x) * h
		all += g[i * 4 + 2]
	return Vector2(at / maxf(all, 1.0e-6), all)


## Where the hot gas of a fire is, in the node's space: the middle along x and how much there is, below `below` metres
## (cloud batch 47).
func _hot(f: Node3D, below := INF) -> Vector2:
	var n: Vector3i = f._gas.n
	var h: float = f.size.y / n.y
	var g := _cells(f, "gas%d" % f._gas._turn)
	var at := 0.0
	var all := 0.0
	for i in g.size() / 4:
		if (i / n.x % n.y + 0.5) * h > below:
			continue
		var x := (i % n.x + 0.5 - 0.5 * n.x) * h
		at += g[i * 4 + 1] * x
		all += g[i * 4 + 1]
	return Vector2(at / maxf(all, 1.0e-6), all)




## The fire drawn with the places of a ray shared in 2x2 blocks against every pixel marching all of them (cloud batch 51): the same
## moment twice, and four frames in a row of the shared way, for flicker.
func _firecheap() -> void:
	var keep: String = OS.get_cmdline_user_args()[1] if OS.get_cmdline_user_args().size() > 1 else ""
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.12, 0.13, 0.16)
	stage.add_child(env)
	var post := MeshInstance3D.new()                   # something in the gas, for the edges
	post.mesh = BoxMesh.new()
	post.mesh.size = Vector3(0.12, 1.4, 0.12)
	post.position = Vector3(0.25, 0.7, 0.3)
	stage.add_child(post)
	var view := SubViewport.new()
	view.size = Vector2i(320, 320)
	view.world_3d = root.world_3d
	view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	root.add_child(view)
	var cam := Camera3D.new()
	view.add_child(cam)
	cam.look_at_from_position(Vector3(0, 1.3, 3.2), Vector3(0, 1.1, 0))
	var f := Fire.new()
	f.cells = 48
	f.light_energy = 0.0
	stage.add_child(f)
	for t in 90:
		await process_frame
	var shot := func() -> Image:
		view.render_target_update_mode = SubViewport.UPDATE_ONCE
		await RenderingServer.frame_post_draw
		return view.get_texture().get_image()
	got["shared_at_start"] = f._box.material_override.get_shader_parameter("shared_") == true
	f.process_mode = Node.PROCESS_MODE_DISABLED
	var two := []
	for shared in [false, true]:
		f._box.material_override.set_shader_parameter("shared_", shared)
		f._pick_look(f._box.material_override, false)  # cloud batch 60: the variant for that march
		await process_frame
		two.append(await shot.call())
	var sum := 0.0
	var most := 0.0
	var lit := [0, 0]
	for y in 320:
		for x in 320:
			var a: Color = two[0].get_pixel(x, y)
			var b: Color = two[1].get_pixel(x, y)
			var d := (absf(a.r - b.r) + absf(a.g - b.g) + absf(a.b - b.b)) / 3.0
			sum += d
			most = maxf(most, d)
			lit[0] += int(a.r > 0.5 and a.r > a.b + 0.25)
			lit[1] += int(b.r > 0.5 and b.r > b.b + 0.25)
	got["mean_difference"] = snappedf(sum / (320.0 * 320.0), 0.0001)
	got["most_difference"] = snappedf(most, 0.001)
	got["flame_px"] = lit
	f.process_mode = Node.PROCESS_MODE_INHERIT
	var frames := []
	for k in 4:                                        # four frames in a row, the shared way, the fire running
		await process_frame
		frames.append(await shot.call())
	if keep != "":
		var side := Image.create(640, 320, false, two[0].get_format())
		side.blit_rect(two[0], Rect2i(0, 0, 320, 320), Vector2i(0, 0))
		side.blit_rect(two[1], Rect2i(0, 0, 320, 320), Vector2i(320, 0))
		side.save_png(keep.path_join("fire_old_new.png"))
		var row := Image.create(1280, 320, false, frames[0].get_format())
		for k in 4:
			row.blit_rect(frames[k], Rect2i(0, 0, 320, 320), Vector2i(320 * k, 0))
		row.save_png(keep.path_join("fire_four_frames.png"))

## A fire added after 40 drawn frames burns at once and draws without errors (F9, cloud batch 49), and cel() on cloth that
## was never wet prints no error.
func _late() -> void:
	const Wet := preload("wet.gd")
	var cloth := MeshInstance3D.new()
	cloth.mesh = PlaneMesh.new()
	cloth.position = Vector3(0, -5, 0)
	stage.add_child(cloth)
	Wet.cel(cloth)
	got["cel_meta"] = cloth.get_meta(Wet.CEL, false)
	var view := SubViewport.new()
	view.size = Vector2i(240, 240)
	view.world_3d = root.world_3d
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(view)
	var cam := Camera3D.new()
	view.add_child(cam)
	cam.look_at_from_position(Vector3(0, 1.0, 4.0), Vector3(0, 0.8, 0))
	for t in 40:                               # drawn frames before the fire
		await RenderingServer.frame_post_draw
	var f := Fire.new()
	f.cells = 48
	f.light_energy = 0.0
	f.rate = 20                                # its first step comes frames after it is first drawn, as at a real frame rate
	stage.add_child(f)
	for t in 60:
		await process_frame
	await RenderingServer.frame_post_draw
	var seen := view.get_texture().get_image()
	if OS.get_cmdline_user_args().size() > 1:
		seen.save_png(OS.get_cmdline_user_args()[1].path_join("late.png"))
	var flame := 0
	for y in seen.get_height():
		for x in seen.get_width():
			var c := seen.get_pixel(x, y)
			flame += int(c.r > 0.5 and c.r > c.b + 0.25)
	got["flame_px"] = flame

## A fire that is carried trails behind it (R11, cloud batch 47); one that stands still is as before.
func _firecarry() -> void:
	var fires := []
	for k in 2:
		var f := Fire.new()
		f.cells = 48
		f.position = Vector3(6.0 * k, 0, 0)
		f.light_energy = 0.0
		stage.add_child(f)
		fires.append(f)
	for t in 90:
		await process_frame
		fires[1].position.x += 1.5 / 60.0      # 1.5 m/s
	for k in 2:
		var hot := _hot(fires[k])
		got[["still", "carried"][k] + "_hot_x_m"] = snappedf(hot.x, 0.001)
		got[["still", "carried"][k] + "_hot"] = snappedf(hot.y, 0.1)
	got["carried_speed"] = snappedf((fires[1].global_basis.inverse() * fires[1]._carried).x, 0.01)


## A jet of air at the source (R12, cloud batch 47): a gentle one feeds the flame, a hard one puts it out.
func _fireblow() -> void:
	var fires := []
	for k in 3:
		var f := Fire.new()
		f.cells = 48
		f.position = Vector3(6.0 * k, 0, 0)
		f.light_energy = 0.0
		f.air_jet_radius = 0.25                # as wide as the flame
		stage.add_child(f)
		fires.append(f)
	for t in 110:
		await process_frame
		if t == 40:                            # it burns first, then the jets start
			for k in 3:
				got[["none", "gentle", "hard"][k] + "_hot_before"] = snappedf(_hot(fires[k]).y, 0.1)
				fires[k].air_jet = [0.0, 3.0, 14.0][k]
	for k in 3:
		var name_: String = ["none", "gentle", "hard"][k]
		var hot := _hot(fires[k])
		got[name_ + "_hot"] = snappedf(hot.y, 0.1)
		got[name_ + "_hot_x_m"] = snappedf(hot.x, 0.001)
		got[name_ + "_flame"] = snappedf(_hot(fires[k], 0.6).y, 0.1)   # at the source, where it burns
		got[name_ + "_lit"] = fires[k].lit
		got[name_ + "_at_source_mps"] = snappedf(fires[k].blown_at(Vector3(0, fires[k].radius * 0.5, 0)), 0.01)


## A jet of fuel (R13, cloud batch 47): into a flame it burns along the jet, without a flame it only spreads.
func _firefuel() -> void:
	var fires := []
	for k in 4:                                # a flame, a flame with the jet, the jet alone, a slow jet alone
		var f := Fire.new()
		f.cells = 48
		f.position = Vector3(6.0 * k, 0, 0)
		f.light_energy = 0.0
		f.emitting = k < 2
		f.fuel_jet = 0.0 if k == 0 else 6.0
		f.fuel_jet_speed = 1.0 if k == 3 else 4.0
		stage.add_child(f)
		fires.append(f)
	for t in 90:
		await process_frame
	for k in 4:
		var name_: String = ["flame", "fed", "alone", "slow"][k]
		var hot := _hot(fires[k])
		var fuel := _fuel(fires[k])
		got[name_ + "_hot"] = snappedf(hot.y, 0.1)
		got[name_ + "_hot_x_m"] = snappedf(hot.x, 0.001)
		got[name_ + "_fuel"] = snappedf(fuel.y, 0.1)
		got[name_ + "_fuel_x_m"] = snappedf(fuel.x, 0.001)

## The campfire (cloud batch 52): the lamp comes from the heat in the grid, read back without waiting. It stands in the glow, takes its
## colour from how hot the glow is, throws shadows and moves only when the glow has moved; four lamps without shadow stand up the flame
## for a tall highlight. The plain fire next to it keeps its one round source and its flickering lamp without shadow.
func _campfire() -> void:
	var fires := []
	for k in 2:
		var f := Fire.new()
		f.cells = 48
		f.radius = 0.25
		f.position = Vector3(6.0 * k, 0, 0)
		f.light_energy = 2.0
		f.campfire = k == 1
		stage.add_child(f)
		fires.append(f)
	var camp: Node3D = fires[1]
	var moved := 0
	var was := Vector3.INF
	for t in 120:
		await process_frame
		if t >= 60:
			moved += int(camp._lamp.position != was)
		was = camp._lamp.position
	var g: PackedFloat32Array = camp._gas.glow
	var layers := 0
	for layer in g.size() / 5:
		layers += int(g[layer * 5] > 0.0)
	got.glow_layers = layers
	got.plain_reads_glow = fires[0]._gas.glows
	got.plain_shadow = fires[0]._lamp.shadow_enabled
	got.plain_lamps = fires[0]._lamp.get_child_count()
	got.plain_lamp_y = snappedf(fires[0]._lamp.position.y, 0.001)
	got.lamp_y = snappedf(camp._lamp.position.y, 0.001)
	got.lamp_shadow = camp._lamp.shadow_enabled
	got.shadow_moves_in_60 = moved
	got.lamp_energy = snappedf(camp._lamp.light_energy, 0.01)
	var ys := []
	for l in camp._glows:
		ys.append(l.global_position.y)
	got.highlight_lamps = ys.size()
	got.highlight_tall_m = snappedf(ys.max() - ys.min(), 0.001) if ys.size() > 0 else 0.0
	got.hot_green = snappedf(camp._lamp.light_color.g, 0.001)
	camp.heat = 0.3                            # cooler: the glow and the lamp go redder
	for t in 90:
		await process_frame
	got.cool_green = snappedf(camp._lamp.light_color.g, 0.001)
	camp.campfire = false                      # switched off while it runs: the plain lamp again
	for t in 5:
		await process_frame
	got.off_shadow = camp._lamp.shadow_enabled
	got.off_reads_glow = camp._gas.glows


## Heat haze, a glowing body and motion blur (cloud batch 53), the same moment of a campfire each time: haze bends only what lies
## behind the hot gas, and with no strength it is the plain picture; the body lets less of the background through the flame (two
## backgrounds, the change between them); blur gives another picture of the flame and leaves the rest alone.
func _firelook() -> void:
	var keep: String = OS.get_cmdline_user_args()[1] if OS.get_cmdline_user_args().size() > 1 else ""
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.1, 0.12, 0.16)
	stage.add_child(env)
	for x in [-0.3, -0.1, 0.1, 0.3]:                   # thin posts behind the fire, for the haze to bend
		var post := MeshInstance3D.new()
		post.mesh = BoxMesh.new()
		post.mesh.size = Vector3(0.03, 3.0, 0.03)
		post.position = Vector3(x, 1.5, -1.0)
		var m := StandardMaterial3D.new()
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.albedo_color = Color(0.9, 0.9, 0.9)
		post.material_override = m
		stage.add_child(post)
	var view := SubViewport.new()
	view.size = Vector2i(320, 320)
	view.world_3d = root.world_3d
	view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	root.add_child(view)
	var cam := Camera3D.new()
	view.add_child(cam)
	cam.look_at_from_position(Vector3(0, 0.7, 1.7), Vector3(0, 0.55, 0))
	var f := Fire.new()
	f.cells = 48
	f.radius = 0.25
	f.campfire = true
	f.light_energy = 0.0
	stage.add_child(f)
	for t in 120:
		await process_frame
	var shot := func() -> Image:
		view.render_target_update_mode = SubViewport.UPDATE_ONCE
		await RenderingServer.frame_post_draw
		return view.get_texture().get_image()
	f.process_mode = Node.PROCESS_MODE_DISABLED
	var look: ShaderMaterial = f._box.material_override
	var pics := {}
	for name_ in ["none", "haze", "haze0", "body", "blur", "none_b", "body_b"]:
		look.set_shader_parameter("haze", 0.0 if name_ == "haze0" else 1.0)
		look.set_shader_parameter("body_", name_.begins_with("body"))
		look.set_shader_parameter("blur_", name_ == "blur")
		look.set_shader_parameter("shutter", 1.0 / 60.0 if name_ == "blur" else 0.0)
		f._pick_look(look, name_.begins_with("haze"))  # cloud batch 60: the variant for these switches
		env.environment.background_color = Color(0.7, 0.75, 0.8) if name_.ends_with("_b") else Color(0.1, 0.12, 0.16)
		await process_frame
		pics[name_] = await shot.call()
	var diff := func(a: Image, b: Image, x0: int, x1: int) -> float:
		var sum := 0.0
		for y in 320:
			for x in range(x0, x1):
				var p: Color = a.get_pixel(x, y)
				var q: Color = b.get_pixel(x, y)
				sum += (absf(p.r - q.r) + absf(p.g - q.g) + absf(p.b - q.b)) / 3.0
		return sum / (320.0 * (x1 - x0))
	got.haze_middle = snappedf(diff.call(pics.none, pics.haze, 120, 200), 0.0001)      # the posts behind the flame
	got.haze_sides = snappedf(diff.call(pics.none, pics.haze, 0, 40) + diff.call(pics.none, pics.haze, 280, 320), 0.0001)
	got.haze_none = snappedf(diff.call(pics.none, pics.haze0, 0, 320), 0.0001)
	var through := func(a: Image, b: Image) -> float:   # over the flame's pixels: how much of the background shows through
		var sum := 0.0
		var n := 0
		for y in 320:
			for x in 320:
				var c: Color = pics.none.get_pixel(x, y)
				if c.r > 0.45 and c.r > c.b + 0.25:
					sum += absf(a.get_pixel(x, y).b - b.get_pixel(x, y).b) / 0.64
					n += 1
		return sum / maxf(n, 1)
	got.flame_px = 0
	for y in 320:
		for x in 320:
			var c: Color = pics.none.get_pixel(x, y)
			got.flame_px += int(c.r > 0.45 and c.r > c.b + 0.25)
	got.through_plain = snappedf(through.call(pics.none, pics.none_b), 0.001)
	got.through_body = snappedf(through.call(pics.body, pics.body_b), 0.001)
	got.blur_middle = snappedf(diff.call(pics.none, pics.blur, 120, 200), 0.0001)
	got.blur_sides = snappedf(diff.call(pics.none, pics.blur, 0, 40) + diff.call(pics.none, pics.blur, 280, 320), 0.0001)
	f.process_mode = Node.PROCESS_MODE_INHERIT
	if keep != "":
		var side := Image.create(1280, 320, false, pics.none.get_format())
		for k in 4:
			side.blit_rect(pics[["none", "haze", "body", "blur"][k]], Rect2i(0, 0, 320, 320), Vector2i(320 * k, 0))
		side.save_png(keep.path_join("fire_looks.png"))
		f.heat_haze = true
		f.glowing_body = true
		f.motion_blur = true
		var row := Image.create(1280, 320, false, pics.none.get_format())
		for k in 4:
			await process_frame
			row.blit_rect(await shot.call(), Rect2i(0, 0, 320, 320), Vector2i(320 * k, 0))
		row.save_png(keep.path_join("fire_looks_four_frames.png"))


## Glowing logs and embers (cloud batch 54): the logs take on the fire's heat quickly and give it up slowly, and their cracks glow;
## embers rise above the flame, a jet of air carries them along, and once the fire is out they go out too.
func _fireglow() -> void:
	var keep: String = OS.get_cmdline_user_args()[1] if OS.get_cmdline_user_args().size() > 1 else ""
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.02, 0.02, 0.03)
	stage.add_child(env)
	var fires := []
	var views := []
	for k in 2:                                        # still air, and a gentle jet of air along +x
		var f := Fire.new()
		f.cells = 48
		f.radius = 0.25
		f.campfire = true
		f.light_energy = 0.0
		f.embers = 400
		f.air_jet = 2.0 * k                            # a gentle jet along +x: it blows the flame along and feeds it
		f.air_jet_radius = 0.25
		f.position = Vector3(8.0 * k, 0, 0)
		stage.add_child(f)
		fires.append(f)
		var view := SubViewport.new()
		view.size = Vector2i(320, 320)
		view.world_3d = root.world_3d
		view.render_target_update_mode = SubViewport.UPDATE_DISABLED
		root.add_child(view)
		var cam := Camera3D.new()
		view.add_child(cam)
		cam.look_at_from_position(f.position + Vector3(0, 0.9, 2.6), f.position + Vector3(0, 0.9, 0))
		views.append(view)
	var log_ := MeshInstance3D.new()
	log_.mesh = CylinderMesh.new()
	log_.mesh.top_radius = 0.06
	log_.mesh.bottom_radius = 0.07
	log_.mesh.height = 0.8
	log_.position = Vector3(0, 0.07, 0.15)
	log_.rotation = Vector3(0, 0, PI / 2)
	log_.material_override = fires[0].logs_look()
	stage.add_child(log_)
	var shot := func(k: int) -> Image:
		views[k].render_target_update_mode = SubViewport.UPDATE_ONCE
		await RenderingServer.frame_post_draw
		return views[k].get_texture().get_image()
	var sparks := func(im: Image, above: float) -> Vector3:   # embers: bright dots above the flame, how many and their middle (x, height)
		var n := 0
		var x := 0.0
		var y := 0.0
		for py in roundi(320 * (1.0 - above)):
			for px in 320:
				var c: Color = im.get_pixel(px, py)
				if c.r > 0.5 and c.r > c.b + 0.3:
					n += 1
					x += px
					y += py
		return Vector3(n, x / maxf(n, 1) - 160.0, 160.0 - y / maxf(n, 1))
	for t in 150:
		await process_frame
	got.log_heat_lit = snappedf(fires[0]._logs.get_shader_parameter("heat"), 0.01)
	for f in fires:
		f._box.visible = false                         # the embers and the log alone
	var pics := []
	for k in 2:
		pics.append(await shot.call(k))
	var still: Vector3 = sparks.call(pics[0], 0.55)
	var windy: Vector3 = sparks.call(pics[1], 0.0)        # the jet blows them along low down: the whole picture
	got.embers_px = int(still.x)
	got.embers_up_px = snappedf(still.z, 0.1)
	got.embers_x_px = snappedf(still.y, 0.1)
	got.windy_embers_px = int(windy.x)
	got.windy_embers_x_px = snappedf(windy.y, 0.1)
	var cracks := 0                                     # the log, lower part of the picture
	for py in range(200, 320):
		for px in 320:
			var c: Color = pics[0].get_pixel(px, py)
			cracks += int(c.r > 0.5 and c.r > c.b + 0.3)
	got.cracks_px = cracks
	for f in fires:
		f.emitting = false
	for t in 60:
		await process_frame
	got.log_heat_out_1s = snappedf(fires[0]._logs.get_shader_parameter("heat"), 0.01)
	for t in 300:
		await process_frame
	got.embers_px_out_6s = int(sparks.call(await shot.call(0), 0.55).x)
	if keep != "":
		var side := Image.create(640, 320, false, pics[0].get_format())
		side.blit_rect(pics[0], Rect2i(0, 0, 320, 320), Vector2i(0, 0))
		side.blit_rect(pics[1], Rect2i(0, 0, 320, 320), Vector2i(320, 0))
		side.save_png(keep.path_join("embers_still_windy.png"))


## Shafts from one light map a frame, stars as points (cloud batch 55), each against the old way at the same moment: the shafts of a
## tank whose water falls over, seen through its side, and the stars round a lamp's reflection at night.
func _waterlightmap() -> void:
	var keep: String = OS.get_cmdline_user_args()[1] if OS.get_cmdline_user_args().size() > 1 else ""
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.3, 0.4, 0.55)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.6, 0.65, 0.7)
	env.environment.ambient_light_energy = 0.6
	stage.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.light_energy = 1.2
	stage.add_child(sun)
	sun.look_at_from_position(Vector3(0.4, 2.0, 0.6), Vector3.ZERO)
	var deep := Water.new()                            # a tank whose water falls over: shafts under the falling wave
	deep.size = Vector3(1.2, 1.0, 1.2)
	deep.cells = 32
	deep.fill_to = Vector3(0.35, 0.95, 1)
	stage.add_child(deep)
	var pond := Water.new()                            # a wide pond at night with a lamp: stars
	pond.size = Vector3(4, 0.3, 4)
	pond.cells = 40
	pond.fill_to = Vector3(1, 0.5, 1)
	pond.position = Vector3(10, 0, 0)
	stage.add_child(pond)
	var lamp := OmniLight3D.new()
	lamp.light_energy = 3.0
	lamp.light_color = Color(1.0, 0.8, 0.5)
	lamp.omni_range = 6.0
	lamp.position = Vector3(10, 0.9, -1.4)
	lamp.visible = false
	stage.add_child(lamp)
	var views := []
	for k in 2:
		var view := SubViewport.new()
		view.size = Vector2i(320, 240)
		view.world_3d = root.world_3d
		view.render_target_update_mode = SubViewport.UPDATE_DISABLED
		root.add_child(view)
		var cam := Camera3D.new()
		cam.fov = 40.0 if k == 0 else 50.0
		view.add_child(cam)
		if k == 0:
			cam.look_at_from_position(Vector3(0, 0.32, 2.1), Vector3(0, 0.3, 0))
		else:
			cam.look_at_from_position(Vector3(10, 0.9, 2.6), Vector3(10, 0.1, -1.0))
			pond.star_camera = cam
		views.append(view)
	for t in 72:
		await physics_frame
	deep.process_mode = Node.PROCESS_MODE_DISABLED
	pond.process_mode = Node.PROCESS_MODE_DISABLED
	var shot := func(w: Node3D, k: int) -> Image:
		w._light(w._box.material_override)
		await process_frame
		await process_frame
		views[k].render_target_update_mode = SubViewport.UPDATE_ONCE
		await RenderingServer.frame_post_draw
		return views[k].get_texture().get_image()
	var change := func(a: Image, b: Image) -> float:       # mean change of brightness
		var sum := 0.0
		for y in a.get_height():
			for x in a.get_width():
				sum += absf(a.get_pixel(x, y).get_luminance() - b.get_pixel(x, y).get_luminance())
		return sum / (a.get_width() * a.get_height())
	got.map_at_start = deep.shafts_map and deep.star_points
	var pics := {}
	for way in ["map", "old", "none"]:
		deep.shafts_map = way == "map"
		deep.shafts = 0.0 if way == "none" else 1.0
		pics[way] = await shot.call(deep, 0)
	got.shafts_map = snappedf(change.call(pics.map, pics.none), 0.0001)     # how much the shafts add, each way
	got.shafts_old = snappedf(change.call(pics.old, pics.none), 0.0001)
	got.shafts_differ = snappedf(change.call(pics.map, pics.old), 0.0001)
	var shaft_pics: Array = [pics.old, pics.map]
	sun.visible = false                                # night, one lamp
	lamp.visible = true
	pond._lamps_in = 0
	for way in ["points", "old", "none"]:
		pond.star_points = way == "points"
		pond.stars = 0.0 if way == "none" else 1.0
		pics[way] = await shot.call(pond, 1)
	for way in ["points", "old"]:                      # the rays: pixels the stars brighten, and their middle
		var n := 0
		var x := 0.0
		for py in 240:
			for px in 320:
				if pics[way].get_pixel(px, py).get_luminance() > pics.none.get_pixel(px, py).get_luminance() + 0.08:
					n += 1
					x += px
		got["stars_%s_px" % way] = n
		got["stars_%s_x" % way] = snappedf(x / maxf(n, 1) / 320.0, 0.001)
	if keep != "":
		var both := Image.create(640, 480, false, pics.points.get_format())   # old way left, new right: shafts, stars
		both.blit_rect(shaft_pics[0], Rect2i(0, 0, 320, 240), Vector2i(0, 0))
		both.blit_rect(shaft_pics[1], Rect2i(0, 0, 320, 240), Vector2i(320, 0))
		both.blit_rect(pics.old, Rect2i(0, 0, 320, 240), Vector2i(0, 240))
		both.blit_rect(pics.points, Rect2i(0, 0, 320, 240), Vector2i(320, 240))
		both.save_png(keep.path_join("shafts_stars_old_new.png"))
		pond.process_mode = Node.PROCESS_MODE_INHERIT  # four frames in a row of the new way, the water running
		deep.process_mode = Node.PROCESS_MODE_INHERIT
		deep.shafts_map = true
		deep.shafts = 1.0
		sun.visible = true
		lamp.visible = false
		var row := Image.create(1280, 240, false, pics.points.get_format())
		for k in 4:
			await physics_frame
			row.blit_rect(await shot.call(deep, 0), Rect2i(0, 0, 320, 240), Vector2i(320 * k, 0))
		row.save_png(keep.path_join("shafts_four_frames.png"))


## Reflections (cloud batch 57): a red figure and a fire on the far shore of a still pond, and the same figure by a pond whose water
## falls over. The scene, the old way (one sky colour), by angle and as a mirror; where the figure shows in the water; four frames.
func _watermirror() -> void:
	var keep: String = OS.get_cmdline_user_args()[1] if OS.get_cmdline_user_args().size() > 1 else ""
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.25, 0.35, 0.55)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.5, 0.55, 0.65)
	env.environment.ambient_light_energy = 0.6
	stage.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.light_energy = 0.8
	stage.add_child(sun)
	sun.look_at_from_position(Vector3(1, 2, 1.5), Vector3.ZERO)
	var red := StandardMaterial3D.new()
	red.albedo_color = Color(0.8, 0.1, 0.1)
	var ponds := []
	var views := []
	var cams := []
	for k in 2:                                        # 0 still, 1 the water falls over
		var at := Vector3(10 * k, 0, 0)
		var ground := MeshInstance3D.new()
		ground.mesh = PlaneMesh.new()
		ground.mesh.size = Vector2(8, 8)
		ground.position = at
		stage.add_child(ground)
		var figure := MeshInstance3D.new()
		figure.mesh = BoxMesh.new()
		figure.mesh.size = Vector3(0.25, 1.0, 0.25)
		figure.material_override = red
		figure.position = at + Vector3(-0.6, 0.5, -1.3)
		stage.add_child(figure)
		var pond := Water.new()
		pond.size = Vector3(3, 0.4, 2)
		pond.cells = 40
		pond.glitter = 0.0
		pond.fill_to = Vector3(1, 0.5, 1) if k == 0 else Vector3(0.45, 1.0, 1)
		pond.position = at
		stage.add_child(pond)
		var view := SubViewport.new()
		view.size = Vector2i(320, 240)
		view.world_3d = root.world_3d
		view.render_target_update_mode = SubViewport.UPDATE_DISABLED
		root.add_child(view)
		var cam := Camera3D.new()
		cam.fov = 50.0
		view.add_child(cam)
		cam.look_at_from_position(at + Vector3(0, 0.6, 2.2), at + Vector3(0, 0.25, -0.6))
		pond.star_camera = cam
		ponds.append(pond)
		views.append(view)
		cams.append(cam)
	var fire := Fire.new()                             # the fire on the still pond's shore
	fire.cells = 32
	fire.radius = 0.15
	fire.size = Vector3(0.8, 1.6, 0.8)
	fire.position = Vector3(0.6, 0.0, -1.3)
	stage.add_child(fire)
	for t in 40:
		await physics_frame
	var shot := func(k: int) -> Image:
		ponds[k]._reflect(ponds[k]._box.material_override)
		await process_frame
		await process_frame
		views[k].render_target_update_mode = SubViewport.UPDATE_ONCE
		await RenderingServer.frame_post_draw
		return views[k].get_texture().get_image()
	var set_way := func(k: int, way: String) -> void:
		ponds[k].reflect_scene = way == "angle"
		ponds[k].mirror = way == "mirror"
	var shore: int = int(cams[0].unproject_position(Vector3(0, 0.2, -1.0)).y) + 2       # rows below it are water
	var figure_x: float = cams[0].unproject_position(Vector3(-0.6, 0.5, -1.3)).x
	var fire_x: int = int(cams[0].unproject_position(Vector3(0.6, 0.3, -1.3)).x)
	var reds := func(img: Image) -> Vector2:        # red pixels in the water: how many, and their middle
		var n := 0
		var x := 0.0
		for py in range(shore, 240):
			for px in 320:
				var c := img.get_pixel(px, py)
				if c.r > c.g + 0.2 and c.r > c.b + 0.2:
					n += 1
					x += px
		return Vector2(n, x / maxf(n, 1))
	var water_change := func(a: Image, b: Image) -> float:   # mean change of brightness in the water
		var sum := 0.0
		for py in range(shore, 240):
			for px in 320:
				sum += absf(a.get_pixel(px, py).get_luminance() - b.get_pixel(px, py).get_luminance())
		return sum / (320.0 * (240 - shore))
	got.off_at_start = not ponds[0].reflect_scene and not ponds[0].mirror
	for p in ponds:
		p.process_mode = Node.PROCESS_MODE_DISABLED
	fire.process_mode = Node.PROCESS_MODE_DISABLED
	var pics := {}
	for way in ["old", "angle", "mirror"]:
		set_way.call(0, way)
		pics[way] = await shot.call(0)
		var r: Vector2 = reds.call(pics[way])
		got[way + "_red_px"] = int(r.x)
		got[way + "_red_x"] = snappedf(r.y - figure_x, 0.1)              # where the figure shows, beside where it stands
		var lit := 0                                                     # the fire's colour under it in the water
		for py in range(shore, 240):
			for px in range(maxi(fire_x - 20, 0), mini(fire_x + 20, 320)):
				var c: Color = pics[way].get_pixel(px, py)
				if c.r > 0.6 and c.r > c.b + 0.25:
					lit += 1
		got[way + "_fire_px"] = lit
	got.shore_row = shore
	for way in ["old", "mirror"]:                      # the falling water: the figure in it broken up
		set_way.call(1, way)
		pics["waves_" + way] = await shot.call(1)
		got["waves_%s_red_px" % way] = int(reds.call(pics["waves_" + way]).x)
	for p in ponds:
		p.process_mode = Node.PROCESS_MODE_INHERIT
	fire.process_mode = Node.PROCESS_MODE_INHERIT
	for way in ["old", "mirror"]:                      # four frames in a row of the still pond, the water running
		set_way.call(0, way)
		var row := []
		for f in 4:
			await physics_frame
			row.append(await shot.call(0))
		var most := 0.0
		for f in 3:
			most = maxf(most, water_change.call(row[f], row[f + 1]))
		got[way + "_frame_change"] = snappedf(most, 0.0001)
		if way == "mirror":                            # the mirror's picture drawn every second frame only
			ponds[0].mirror_every = 2
			for f in 4:
				await physics_frame
			got.every2_red_px = int(reds.call(await shot.call(0)).x)
			ponds[0].mirror_every = 1
		if keep != "" and way == "mirror":
			var strip := Image.create(1280, 240, false, row[0].get_format())
			for f in 4:
				strip.blit_rect(row[f], Rect2i(0, 0, 320, 240), Vector2i(320 * f, 0))
			strip.save_png(keep.path_join("mirror_four_frames.png"))
	if keep != "":
		var all := Image.create(960, 480, false, pics.old.get_format())   # top: old, by angle, mirror; below: falling water, old and mirror
		for i in 3:
			all.blit_rect(pics[["old", "angle", "mirror"][i]], Rect2i(0, 0, 320, 240), Vector2i(320 * i, 0))
		all.blit_rect(pics.waves_old, Rect2i(0, 0, 320, 240), Vector2i(0, 240))
		all.blit_rect(pics.waves_mirror, Rect2i(0, 0, 320, 240), Vector2i(320, 240))
		all.save_png(keep.path_join("reflections_old_angle_mirror.png"))

## Smooth metal and glass beside a campfire (cloud batch 58): the old way (Godot's materials, nothing set up) and the presets of
## shine.gd. How bright the metal ball is outside its highlight, the glass's blinding pixels and its glow, the room probe.
func _shine() -> void:
	var keep: String = OS.get_cmdline_user_args()[1] if OS.get_cmdline_user_args().size() > 1 else ""
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.01, 0.012, 0.02)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.3, 0.38, 0.55)
	env.environment.ambient_light_energy = 0.12
	env.environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	stage.add_child(env)
	var plain := func(c: Color, rough: float, metal: float) -> StandardMaterial3D:
		var m := StandardMaterial3D.new()
		m.albedo_color = c
		m.roughness = rough
		m.metallic = metal
		return m
	var put := func(mesh: Mesh, at: Vector3, m: Material, turn := Vector3.ZERO) -> MeshInstance3D:
		var n := MeshInstance3D.new()
		n.mesh = mesh
		n.material_override = m
		n.position = at
		n.rotation = turn
		stage.add_child(n)
		return n
	var floor_mesh := PlaneMesh.new()
	floor_mesh.size = Vector2(12, 12)
	put.call(floor_mesh, Vector3.ZERO, plain.call(Color(0.35, 0.33, 0.3), 0.8, 0.0))
	var wall := BoxMesh.new()
	wall.size = Vector3(7, 3.2, 0.05)
	put.call(wall, Vector3(0, 1.6, -1.3), plain.call(Color(0.36, 0.25, 0.17), 0.8, 0.0))
	var fire := Fire.new()
	fire.campfire = true
	fire.cells = 40
	fire.position.y = 0.08
	stage.add_child(fire)
	var ball_mesh := SphereMesh.new()
	ball_mesh.radius = 0.28
	ball_mesh.height = 0.56
	var ball: MeshInstance3D = put.call(ball_mesh, Vector3(1.0, 0.28, 0.3), null)
	var pane_mesh := BoxMesh.new()
	pane_mesh.size = Vector3(1.4, 1.1, 0.02)
	var pane: MeshInstance3D = put.call(pane_mesh, Vector3(-1.0, 0.56, 0.6), null, Vector3(0, 1.2, 0))
	var old_glass: StandardMaterial3D = plain.call(Color(0.9, 0.95, 1.0, 0.15), 0.05, 0.0)
	old_glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	var room: ReflectionProbe = Shine.room(stage, Vector3(0, 1.0, 0.4), Vector3(7, 3.4, 6), [fire], [ball, pane])
	var view := SubViewport.new()
	view.size = Vector2i(320, 240)
	view.world_3d = root.world_3d
	view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	root.add_child(view)
	var cam := Camera3D.new()
	cam.fov = 40.0
	view.add_child(cam)
	cam.look_at_from_position(Vector3(0, 1.1, 4.0), Vector3(0, 0.6, 0))
	ball.material_override = Shine.metal(Color(0.8, 0.8, 0.8), 0.15)
	pane.material_override = Shine.glass()
	for t in 60:
		await physics_frame
	got.drawn_once = room.update_mode == ReflectionProbe.UPDATE_ONCE
	var shot := func() -> Image:
		await process_frame
		view.render_target_update_mode = SubViewport.UPDATE_ONCE
		await RenderingServer.frame_post_draw
		return view.get_texture().get_image()
	var at: Vector2 = cam.unproject_position(ball.position)
	var r := 0.28 * 120.0 / tan(deg_to_rad(20.0)) / cam.position.distance_to(ball.position)
	var pane_at: Vector2 = cam.unproject_position(pane.position)
	var look := func(img: Image) -> Dictionary:
		var sum := 0.0
		var n := 0
		for y in range(int(at.y - r), int(at.y + r)):
			for x in range(int(at.x - r), int(at.x + r)):
				if Vector2(x, y).distance_to(at) < 0.8 * r:
					var l := img.get_pixel(x, y).get_luminance()
					if l < 0.85:                      # outside the highlight
						sum += l
						n += 1
		var blind := 0
		var glow := 0
		for y in range(int(pane_at.y - 50), int(pane_at.y + 30)):
			for x in range(int(pane_at.x - 22), int(pane_at.x + 22)):
				var c := img.get_pixel(x, y)
				if c.get_luminance() > 0.97:
					blind += 1
				elif c.r > 0.45 and c.r > c.b + 0.2:
					glow += 1
		return {"ball": snappedf(sum / maxf(n, 1), 0.001), "blind": blind, "glow": glow}
	fire.process_mode = Node.PROCESS_MODE_DISABLED
	room.set_process(false)
	var pics := {}
	for way in ["old", "new"]:
		ball.material_override = plain.call(Color(0.8, 0.8, 0.8), 0.15, 1.0) if way == "old" else Shine.metal(Color(0.8, 0.8, 0.8), 0.15)
		pane.material_override = old_glass if way == "old" else Shine.glass()
		room.visible = way == "new"
		pics[way] = await shot.call()
		var seen: Dictionary = look.call(pics[way])
		for k in seen:
			got["%s_%s" % [way, k]] = seen[k]
	room.set_process(true)                             # the fire's lamp at half: the room in the metal dims with it
	var full: float = fire._lamp.light_energy
	await process_frame
	got.strength_full = snappedf(room.intensity, 0.01)
	fire._lamp.light_energy = 0.5 * full
	await process_frame
	await process_frame
	got.strength_half = snappedf(room.intensity, 0.01)
	if keep != "":
		var both := Image.create(640, 240, false, pics.old.get_format())     # old way left, presets right
		both.blit_rect(pics.old, Rect2i(0, 0, 320, 240), Vector2i(0, 0))
		both.blit_rect(pics.new, Rect2i(0, 0, 320, 240), Vector2i(320, 0))
		both.save_png(keep.path_join("shine_old_new.png"))

## Every effect in one scene (cloud batch 59), as bench_effects.gd `all` builds it: each one running, each one seen in the picture and
## gone from it when switched off, the pane broken into pieces, the hair left out of the water's mirror.
func _alleffects() -> void:
	var keep: String = OS.get_cmdline_user_args()[1] if OS.get_cmdline_user_args().size() > 1 else ""
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.3, 0.4, 0.55)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.6, 0.65, 0.7)
	env.environment.ambient_light_energy = 0.6
	stage.add_child(env)
	var sun := DirectionalLight3D.new()
	stage.add_child(sun)
	var fx := AllEffects.build(stage, sun)
	var view := SubViewport.new()
	view.size = Vector2i(320, 240)
	view.world_3d = root.world_3d
	view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	root.add_child(view)
	var cam := Camera3D.new()
	cam.fov = 50.0
	view.add_child(cam)
	cam.look_at_from_position(AllEffects.EYE, AllEffects.AT)
	fx.pond.star_camera = cam
	for t in 50:
		await physics_frame
	var pane: Node3D = AllEffects.shoot(fx)
	var holder: Node = pane.get_parent()
	for t in 20:
		await physics_frame
	got.pieces = holder.find_children("*", "RigidBody3D", true, false).size()
	got.all_on = AllEffects.ALL.all(func(k): return fx.on[k])
	got.few_in_all = AllEffects.FEW.all(func(k): return k in AllEffects.ALL)
	got.hair_on_gpu = fx.hair.on_gpu()
	got.cape_on_gpu = fx.cape.on_gpu()
	got.fire_why_not = fx.fire.why_not
	got.room_once = fx.room.update_mode == ReflectionProbe.UPDATE_ONCE
	got.mirror_on = fx.pond.reflect_scene and fx.pond._mirror_cam != null
	got.mirror_leaves_out_hair = fx.pond._mirror_cam != null and fx.pond._mirror_cam.cull_mask & AllEffects.HAIR_LAYER == 0 and fx.hair.layers == AllEffects.HAIR_LAYER
	stage.process_mode = Node.PROCESS_MODE_DISABLED       # the same moment for every picture
	var shot := func() -> Image:
		fx.pond._reflect(fx.pond._box.material_override)
		await process_frame
		await process_frame
		view.render_target_update_mode = SubViewport.UPDATE_ONCE
		await RenderingServer.frame_post_draw
		return view.get_texture().get_image()
	var change := func(a: Image, b: Image) -> float:
		var sum := 0.0
		for y in 240:
			for x in 320:
				sum += absf(a.get_pixel(x, y).get_luminance() - b.get_pixel(x, y).get_luminance())
		return sum / (320.0 * 240.0)
	var all_on: Image = await shot.call()
	got.same_again = snappedf(change.call(all_on, await shot.call()), 0.0001)
	for k: String in AllEffects.ALL:                     # each one off in turn: how much of the picture it was
		if k == "glass":
			holder.visible = false
		else:
			AllEffects.switch(fx, k, false)
		got["without_" + k] = snappedf(change.call(all_on, await shot.call()), 0.0001)
		got["hidden_" + k] = k == "glass" or fx.nodes[k].all(func(n): return not n.visible)
		if k == "glass":
			holder.visible = true
		else:
			AllEffects.switch(fx, k, true)
	if keep != "":
		all_on.save_png(keep.path_join("all_effects.png"))

## Cloud batch 61: the campfire in company. The pond's mirror draws the lamps without their shadows, so the fire's shadow, drawn again
## whenever something near it moves, is drawn once and not twice; the picture stays nearly the same. A folder after it keeps the pictures.
func _firecompany() -> void:
	var keep: String = OS.get_cmdline_user_args()[1] if OS.get_cmdline_user_args().size() > 1 else ""
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.3, 0.4, 0.55)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.6, 0.65, 0.7)
	env.environment.ambient_light_energy = 0.6
	stage.add_child(env)
	var sun := DirectionalLight3D.new()
	stage.add_child(sun)
	var fx := AllEffects.build(stage, sun)
	var view := SubViewport.new()
	view.size = Vector2i(320, 240)
	view.world_3d = root.world_3d
	root.add_child(view)
	var cam := Camera3D.new()
	cam.fov = 50.0
	view.add_child(cam)
	cam.look_at_from_position(AllEffects.EYE, AllEffects.AT)
	fx.pond.star_camera = cam
	for t in 50:
		await physics_frame
	got.off_at_start = not fx.pond.mirror_shadows
	var calls := func() -> float:                        # draw calls of a frame, every viewport and shadow, while the cape moves
		var sum := 0.0
		for t in 10:
			await RenderingServer.frame_post_draw
			sum += RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
		return sum / 10.0
	fx.pond.mirror_shadows = true
	await process_frame
	got.calls_old = await calls.call()
	fx.pond.mirror_shadows = false
	await process_frame
	got.calls_new = await calls.call()
	got.mirror_atlas_new = fx.pond._mirror_view.positional_shadow_atlas_size
	for k in ["with", "without"]:                        # falling pieces of glass beside the fire, with and without their shadows
		fx.glass_shadows = k == "with"
		var pane: Node3D = AllEffects.shoot(fx)
		for t in 6:
			await physics_frame
		var looks := pane.get_parent().find_children("*", "MeshInstance3D", true, false)
		got["glass_" + k + "_casting"] = looks.filter(func(m: MeshInstance3D) -> bool: return m.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF).size()
		got["glass_" + k + "_looks"] = looks.size()
		got["calls_glass_" + k] = await calls.call()
	stage.process_mode = Node.PROCESS_MODE_DISABLED       # the same moment for both pictures
	view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	var shot := func(old: bool) -> Array:
		fx.pond.mirror_shadows = old
		fx.pond._reflect(fx.pond._box.material_override)
		await process_frame
		await process_frame
		view.render_target_update_mode = SubViewport.UPDATE_ONCE
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		return [view.get_texture().get_image(), fx.pond._mirror_view.get_texture().get_image()]
	var old: Array = await shot.call(true)
	var new: Array = await shot.call(false)
	for k in 2:                                          # mean and largest change of brightness, in the middle half
		var d := _difference(old[k], new[k])
		var most := 0.0
		for x in d:
			most = maxf(most, absf(x))
		got[["picture_change", "mirror_change"][k]] = [snappedf(_mean(d), 0.0001), snappedf(most, 0.001)]
	if keep != "":
		for k in 2:
			var a: Image = old[k]
			var both := Image.create(a.get_width() * 2 + 4, a.get_height(), false, Image.FORMAT_RGBA8)
			both.fill(Color.WHITE)
			a.convert(Image.FORMAT_RGBA8)
			new[k].convert(Image.FORMAT_RGBA8)
			both.blit_rect(a, Rect2i(Vector2i.ZERO, a.get_size()), Vector2i.ZERO)
			both.blit_rect(new[k], Rect2i(Vector2i.ZERO, a.get_size()), Vector2i(a.get_width() + 4, 0))
			both.save_png(keep.path_join(["mirror_shadows_old_new_picture.png", "mirror_shadows_old_new_mirror.png"][k]))


## Cloud batch 62: solvers that wait. With every effect of `all` hidden and stopped, the solver of cloth and hair computes nothing; shown
## again they go on. With the project setting tinynedo/hidden_solvers_wait off, as before: computed always.
func _waiting() -> void:
	var sun := DirectionalLight3D.new()
	stage.add_child(sun)
	var fx := AllEffects.build(stage, sun)
	for t in 30:
		await physics_frame
	var world: Node = root.get_node_or_null("SoftWorld")
	got.world = world != null
	if world == null:
		return
	var ticks := func(n: int) -> int:                    # how often the solver ticked in n frames
		var was: int = world._clock
		for t in n:
			await physics_frame
			await process_frame
		return world._clock - was
	got.running = await ticks.call(10)
	for e in AllEffects.ALL:
		AllEffects.switch(fx, e, false)
	await physics_frame
	got.all_off = await ticks.call(10)
	var who: Node3D = fx.nodes.character[0]
	who.process_mode = Node.PROCESS_MODE_INHERIT        # running, but hidden: still waits
	got.hidden_running = await ticks.call(10)
	who.visible = true                                 # shown, but stopped: waits too
	who.process_mode = Node.PROCESS_MODE_DISABLED
	got.stopped_shown = await ticks.call(10)
	AllEffects.switch(fx, "character", true)
	got.again = await ticks.call(10)
	got.cape_on_gpu = fx.cape.on_gpu()
	for e in AllEffects.ALL:
		AllEffects.switch(fx, e, false)
	ProjectSettings.set_setting("tinynedo/hidden_solvers_wait", false)
	got.old_way_off = await ticks.call(10)
	ProjectSettings.set_setting("tinynedo/hidden_solvers_wait", true)


## Cloud batch 63: stripes in the campfire. Close up, the flame with the places shared in 2x2 blocks, every pixel on its own, and a
## reference of 256 places; what is left of the difference to the reference after a 9x9 blur, blurred again 4x4, runs in lines (grain
## of a pixel or a block is gone by then): `lines`, in 255ths. A folder after it keeps 4x crops.
func _stripes() -> void:
	var keep: String = OS.get_cmdline_user_args()[1] if OS.get_cmdline_user_args().size() > 1 else ""
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.3, 0.4, 0.55)
	stage.add_child(env)
	var view := SubViewport.new()
	view.size = Vector2i(640, 360)
	view.world_3d = root.world_3d
	view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	root.add_child(view)
	var cam := Camera3D.new()
	view.add_child(cam)
	cam.look_at_from_position(Vector3(0, 0.45, 1.0), Vector3(0, 0.38, 0))
	var f := Fire.new()
	f.radius = 0.25
	f.campfire = true
	f.light_energy = 0.0
	stage.add_child(f)
	await _ticks(300)
	f.process_mode = Node.PROCESS_MODE_DISABLED                # the same moment for every picture
	var look: ShaderMaterial = f._box.material_override
	var middle := Vector2i(cam.unproject_position(Vector3(0, 0.35, 0)))
	var shot := func(shared: bool, steps: int) -> Image:
		look.set_shader_parameter("shared_", shared)
		look.set_shader_parameter("steps", steps)
		f._pick_look(look, false)
		for t in 3:
			view.render_target_update_mode = SubViewport.UPDATE_ONCE
			await RenderingServer.frame_post_draw
		return view.get_texture().get_image().get_region(Rect2i(middle - Vector2i(100, 75), Vector2i(200, 150)))
	var ref: Image = await shot.call(false, 256)
	var crops := {}
	for k in ["shared", "single"]:
		crops[k] = await shot.call(k == "shared", 40)
		var l := _lines(crops[k], ref)
		got[k + "_lines"] = snappedf(l.x, 0.01)
		got[k + "_grain"] = snappedf(l.y, 0.01)
	got.flame_seen = crops.single.get_pixelv(Vector2i(100, 75)).get_luminance() > 0.3
	Quality.half_size(root)                                  # FSR from half size: the fire leaves the shared way out
	Quality.half_size(view)
	got.shares_at_half = f.shares()
	ref = await shot.call(false, 256)
	for k in ["fsr_shared", "fsr_own"]:
		crops[k] = await shot.call(k == "fsr_shared" or f.shares(), 40)
		var l := _lines(crops[k], ref)
		got[k + "_lines"] = snappedf(l.x, 0.01)
	Quality.half_size(root, false)
	Quality.half_size(view, false)
	got.shares_again = f.shares()
	if keep != "":
		for k in crops:
			var c: Image = crops[k]
			c.convert(Image.FORMAT_RGBA8)
			c.resize(800, 600, Image.INTERPOLATE_NEAREST)
			c.save_png(keep.path_join("stripes_%s_4x.png" % (k if k.begins_with("fsr") else "full_" + k)))


## Cloud batch 63: the faults in the picture of `all`, at 960x540, every effect on, one still moment. Flashes: pixels of the pond
## gone white on every channel (the campfire's lamps clipped to an even white confetti). A folder after it keeps the picture.
func _allfaults() -> void:
	var keep: String = OS.get_cmdline_user_args()[1] if OS.get_cmdline_user_args().size() > 1 else ""
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(1.0, 0.0, 1.0)     # a sky of magenta: where the pond's mirror sees nothing
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.6, 0.65, 0.7)
	env.environment.ambient_light_energy = 0.6
	stage.add_child(env)
	var sun := DirectionalLight3D.new()
	stage.add_child(sun)
	var fx := AllEffects.build(stage, sun)
	var view := SubViewport.new()
	view.size = Vector2i(960, 540)
	view.world_3d = root.world_3d
	view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	root.add_child(view)
	var cam := Camera3D.new()
	cam.fov = 50.0
	view.add_child(cam)
	cam.look_at_from_position(AllEffects.EYE, AllEffects.AT)
	fx.pond.star_camera = cam
	await _ticks(90)
	AllEffects.shoot(fx)
	await _ticks(20)
	stage.process_mode = Node.PROCESS_MODE_DISABLED       # one still moment
	fx.pond._reflect(fx.pond._box.material_override)
	for t in 3:
		view.render_target_update_mode = SubViewport.UPDATE_ONCE
		await RenderingServer.frame_post_draw
	var pic := view.get_texture().get_image()
	pic.convert(Image.FORMAT_RGB8)
	var white := 0
	var sky := 0
	for y in range(346, 524):                              # the pond's open water, below the shore
		for x in range(29, 864):
			var c := pic.get_pixel(x, y)
			if minf(c.r, minf(c.g, c.b)) > 0.93:
				white += 1
			if c.r > 0.55 and c.b > 0.55 and c.g < 0.45 * minf(c.r, c.b) + 0.05 and not (x > 620 and x < 760 and y < 390):   # not the ball
				sky += 1
	got.white_flashes = white
	got.sky_on_pond = sky
	got.flame_in_glass_tall = _tallest_patch(pic, Rect2i(110, 180, 190, 140))
	var pond: Water = fx.pond                                # the bottom's bright lines alone, then none
	var look: ShaderMaterial = pond._box.material_override
	pond.shafts = 0.0
	pond.glitter = 0.0
	pond.reflect_scene = false
	var lines := {}
	for k in ["caustic_lines", "plain_lines"]:
		pond.caustics = 1.0 if k == "caustic_lines" else 0.0
		pond._light(look)
		pond._reflect(look)
		for t in 3:
			view.render_target_update_mode = SubViewport.UPDATE_ONCE
			await RenderingServer.frame_post_draw
		got[k] = _column_lines(view.get_texture().get_image(), Rect2i(60, 380, 780, 140))
	if keep != "":
		pic.save_png(keep.path_join("all_faults.png"))


## Cloud batch 72: a material drawn by a small neural network (studio/tools/neural_material). `neural DIR [SIZE]`: DIR holds the
## grids a0 a1 b0 b1, and neural_raw.gdshader from make_shader.py --raw; the network's colour, normal and roughness, drawn on a
## square that fills a picture of SIZE (256), go to DIR/godot_color.png, _normal.png, _rough.png, to be held against decode.py's.
func _neural() -> void:
	var args := OS.get_cmdline_user_args()
	var dir: String = args[1] if args.size() > 1 else ""
	var size: int = int(args[2]) if args.size() > 2 else 256
	if dir == "" or not FileAccess.file_exists(dir.path_join("neural_raw.gdshader")):
		got.error = "no neural_raw.gdshader in " + dir
		return
	var look := ShaderMaterial.new()
	look.shader = Shader.new()
	look.shader.code = FileAccess.get_file_as_string(dir.path_join("neural_raw.gdshader"))
	for g in ["a0", "a1", "b0", "b1"]:
		var im := Image.load_from_file(dir.path_join(g + ".png"))
		im.convert(Image.FORMAT_RGBA8)                         # as stored: no mipmaps, no compression, no colour conversion
		look.set_shader_parameter("grid_" + g, ImageTexture.create_from_image(im))
		if g == "a0":
			look.set_shader_parameter("grid_size", float(im.get_width()))
	var view := SubViewport.new()
	view.size = Vector2i(size, size)
	view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	view.own_world_3d = true
	root.add_child(view)
	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = 2.0
	view.add_child(cam)
	var square := MeshInstance3D.new()
	square.mesh = QuadMesh.new()
	square.mesh.size = Vector2(2, 2)
	square.position = Vector3(0, 0, -1)
	square.material_override = look
	view.add_child(square)
	for k in 3:
		look.set_shader_parameter("show", k)
		for t in 2:
			view.render_target_update_mode = SubViewport.UPDATE_ONCE
			await RenderingServer.frame_post_draw
		var pic := view.get_texture().get_image()
		pic.convert(Image.FORMAT_RGB8)
		pic.save_png(dir.path_join("godot_%s.png" % ["color", "normal", "rough"][k]))
	got.size = size


## The largest bright patch in `area` of `pic`: its height over its width, as standard deviations (a round disc 1, a tongue of flame more).
func _tallest_patch(pic: Image, area: Rect2i) -> float:
	var w := area.size.x
	var h := area.size.y
	var bright := PackedByteArray()
	bright.resize(w * h)
	for y in h:
		for x in w:
			var c := pic.get_pixel(area.position.x + x, area.position.y + y)
			bright[y * w + x] = 1 if 0.3 * c.r + 0.6 * c.g + 0.1 * c.b > 0.7 else 0
	var best := PackedInt32Array()
	for start in w * h:
		if bright[start] != 1:
			continue
		bright[start] = 2
		var todo := PackedInt32Array([start])
		var patch := PackedInt32Array()
		while not todo.is_empty():
			var i := todo[todo.size() - 1]
			todo.remove_at(todo.size() - 1)
			patch.append(i)
			for j in [i - 1 if i % w > 0 else -1, i + 1 if i % w < w - 1 else -1, i - w, i + w]:
				if j >= 0 and j < w * h and bright[j] == 1:
					bright[j] = 2
					todo.append(j)
		if patch.size() > best.size():
			best = patch
	if best.size() < 3:
		return 0.0
	var mx := 0.0
	var my := 0.0
	for i in best:
		mx += i % w
		my += i / w
	mx /= best.size()
	my /= best.size()
	var vx := 0.0
	var vy := 0.0
	for i in best:
		vx += pow(i % w - mx, 2.0)
		vy += pow(i / w - my, 2.0)
	return snappedf(sqrt(vy / maxf(vx, 1e-6)), 0.01)


## What runs in long lines down the screen in `area` of `pic`, in 255ths of brightness: the brightness opened over 3x3 (single dots
## out), minus its 9x9 mean, then averaged down each column; the root of the mean square of those column means.
func _column_lines(pic: Image, area: Rect2i) -> float:
	var w := area.size.x
	var h := area.size.y
	var lum := PackedFloat32Array()
	lum.resize(w * h)
	for y in h:
		for x in w:
			var c := pic.get_pixel(area.position.x + x, area.position.y + y)
			lum[y * w + x] = 255.0 * (0.3 * c.r + 0.6 * c.g + 0.1 * c.b)
	for pass_ in 2:                                          # the least over 3x3, then the most: an opening
		var o := PackedFloat32Array()
		o.resize(w * h)
		for y in h:
			for x in w:
				var v := lum[y * w + x]
				for j in range(-1, 2):
					for i in range(-1, 2):
						var u := lum[clampi(y + j, 0, h - 1) * w + clampi(x + i, 0, w - 1)]
						v = minf(v, u) if pass_ == 0 else maxf(v, u)
				o[y * w + x] = v
		lum = o
	var sat := PackedFloat64Array()                           # summed area, one row and column of zeros in front
	sat.resize((w + 1) * (h + 1))
	for y in h:
		for x in w:
			sat[(y + 1) * (w + 1) + x + 1] = lum[y * w + x] + sat[y * (w + 1) + x + 1] + sat[(y + 1) * (w + 1) + x] - sat[y * (w + 1) + x]
	var sum := 0.0
	for x in w:
		var col := 0.0
		for y in h:
			var x0 := clampi(x - 4, 0, w - 1)
			var x1 := clampi(x + 4, 0, w - 1) + 1
			var y0 := clampi(y - 4, 0, h - 1)
			var y1 := clampi(y + 4, 0, h - 1) + 1
			var mean := (sat[y1 * (w + 1) + x1] - sat[y0 * (w + 1) + x1] - sat[y1 * (w + 1) + x0] + sat[y0 * (w + 1) + x0]) / ((x1 - x0) * (y1 - y0))
			col += lum[y * w + x] - mean
		sum += pow(col / h, 2.0)
	return snappedf(sqrt(sum / w), 0.001)


## What runs in lines in the difference of `a` to `ref` (see _stripes), and all of it, in 255ths of brightness.
func _lines(a: Image, ref: Image) -> Vector2:
	var w := a.get_width()
	var h := a.get_height()
	var d := PackedFloat32Array()
	d.resize(w * h)
	for y in h:
		for x in w:
			d[y * w + x] = 255.0 * (a.get_pixel(x, y).get_luminance() - ref.get_pixel(x, y).get_luminance())
	var box := func(v: PackedFloat32Array, k: int) -> PackedFloat32Array:   # a k x k mean, the edges repeated
		var o := PackedFloat32Array()
		o.resize(w * h)
		for y in h:
			for x in w:
				var sum := 0.0
				for j in k:
					for i in k:
						sum += v[clampi(y + j - k / 2, 0, h - 1) * w + clampi(x + i - k / 2, 0, w - 1)]
				o[y * w + x] = sum / (k * k)
		return o
	var smooth: PackedFloat32Array = box.call(d, 9)
	for i in d.size():
		d[i] -= smooth[i]
	var lines: PackedFloat32Array = box.call(d, 4)
	var sl := 0.0
	var sd := 0.0
	for i in d.size():
		sl += lines[i] * lines[i]
		sd += d[i] * d[i]
	return Vector2(sqrt(sl / d.size()), sqrt(sd / d.size()))


## One slider for all: what each node makes of it, a change while it runs, a node with its own, and the automatic one.
func _quality() -> void:
	var cloth := _sheet(Vector3(0, 1, 0), 16, 1.0, SoftNode)
	var own := _sheet(Vector3(2, 1, 0), 16, 1.0, SoftNode)
	own.quality = 1.0
	stage.add_child(cloth)
	stage.add_child(own)
	var skin := MeshInstance3D.new()
	skin.mesh = SphereMesh.new()
	stage.add_child(skin)
	var hair := Hair.new()
	hair.strands = 1000
	hair.hairs_each = 4
	skin.add_child(hair)
	var slab := MeshInstance3D.new()
	slab.mesh = PlaneMesh.new()
	slab.mesh.size = Vector2(0.5, 0.5)
	slab.mesh.subdivide_width = 60
	slab.mesh.subdivide_depth = 60
	slab.position = Vector3(4, 0, 0)
	stage.add_child(slab)
	var flesh := Flesh.new()
	slab.add_child(flesh)
	for q: float in [1.0, 0.25, 2.0]:
		Quality.value = q
		var fire := Fire.new()                 # these two take it when they start
		fire.position = Vector3(8, 0, 0)
		stage.add_child(fire)
		var water := Water.new()
		water.position = Vector3(12, 0, 0)
		stage.add_child(water)
		flesh.start()
		for t in 12:
			await physics_frame
			await process_frame
		var d := Takeover.driver(cloth)
		got["at_%d" % int(q * 100)] = {"steps": d.soft.substeps, "own_steps": Takeover.driver(own).soft.substeps, "strands": hair._hair.strands,
			"hair_mm": 1000.0 * hair._hair.width.x, "skin_points": flesh._flesh.count, "skin_steps": flesh._flesh.substeps,
			"fire_cells": fire._gas.n.y if fire._gas != null else 0, "water_mm": 1000.0 * water.cell(), "low": _low(cloth), "errors": fire.why_not + water.why_not + hair.error + flesh.error}
		fire.queue_free()
		water.queue_free()
	Quality.value = 0.0
	got["project"] = Quality.now()
	# the automatic one, told how long the GPU took: too long, then in between, then next to nothing
	Quality.automatic = true
	var fps := float(Engine.max_fps) if Engine.max_fps > 0 else DisplayServer.screen_get_refresh_rate()
	var frame := 1000.0 / (fps if fps > 0.0 else 60.0)
	var after := func(part: float, seconds: float) -> float:
		for k in int(seconds * 10.0):
			Quality.watch(frame * part, 0.1)
		return Quality.now()
	got["automatic"] = [after.call(1.5, 1.5), after.call(1.5, 30.0), after.call(0.7, 30.0), after.call(0.1, 200.0)]
	Quality.held += 1                          # as a recording does
	got["held"] = after.call(1.5, 30.0)
	Quality.held -= 1
	# exactly on the edge it must not go up and down for ever
	var turns := 0
	var last := Quality.now()
	for k in 1200:                             # two minutes; the work goes with the quality, and 1 is a little too much
		if Quality.watch(frame * 0.95 * Quality.now(), 0.1):
			turns += 1
	got["turns_at_the_edge"] = turns
	# and with a real fire alone, which never reaches a million frames a second
	cloth.queue_free()
	own.queue_free()
	skin.queue_free()
	slab.queue_free()
	var alone := Fire.new()
	stage.add_child(alone)
	var before := Quality.now()
	Engine.max_fps = 1000000
	for t in 200:
		await process_frame
	Engine.max_fps = 0
	got["fire_alone"] = [before, Quality.now(), alone.cost]
	Quality.automatic = false
	Quality.watch(0.0, 0.0)
	got["automatic_off"] = Quality.now()


## Skin that gives way: a slab, a ball pressed into it and taken away, a heavy ball put down on it, and a limb in a tight ring.
func _flesh() -> void:
	var slab := MeshInstance3D.new()
	slab.mesh = PlaneMesh.new()
	slab.mesh.size = Vector2(0.6, 0.6)
	slab.mesh.subdivide_width = 58
	slab.mesh.subdivide_depth = 58
	var red := StandardMaterial3D.new()
	slab.mesh.material = red
	stage.add_child(slab)
	var f := Flesh.new()
	slab.add_child(f)
	var ball := AnimatableBody3D.new()
	ball.sync_to_physics = false
	_solid(ball, SphereShape3D.new(), Vector3(0, 0.1, 0))
	ball.get_child(0).shape.radius = 0.04
	await process_frame
	await process_frame
	got["on_gpu"] = f.on_gpu()
	if not f.on_gpu():
		got["why"] = f.error
		return
	got["material_kept"] = f._own.surface_get_material(0) == red
	var dent := [PackedFloat32Array()]
	f._flesh.watch = func(b: PackedByteArray) -> void: dent[0] = b.to_float32_array()
	var look := func(what: String, middle: Vector3) -> void:       # how far in and out the skin is, and how deep in the ball
		var low := 0.0
		var high := 0.0
		var inside := 0.0
		var home: PackedVector3Array = f._flesh.ground.pose.points(f._flesh.ground.skin)
		for e in dent[0].size() / 20:
			var d := Vector3(dent[0][e * 20], dent[0][e * 20 + 1], dent[0][e * 20 + 2])
			low = minf(low, d.y)
			high = maxf(high, d.y)
			inside = maxf(inside, 0.04 - middle.distance_to(home[e] + d))
		got[what] = {"in_mm": -1000.0 * low, "out_mm": 1000.0 * high, "in_ball_mm": 1000.0 * inside}
	for t in 120:
		await physics_frame
		await process_frame
		ball.position.y = lerpf(0.1, 0.02, minf(t / 60.0, 1.0))
	await look.call("pressed", ball.position)
	for t in 60:                               # deeper than it can go
		await physics_frame
		await process_frame
		ball.position.y = lerpf(0.02, -0.015, minf(t / 40.0, 1.0))
	await look.call("too_deep", ball.position)
	ball.position = Vector3(5, 5, 0)
	for t in 90:
		await physics_frame
		await process_frame
	await look.call("after", ball.position)
	var heavy := RigidBody3D.new()
	heavy.mass = 2.0
	_solid(heavy, SphereShape3D.new(), Vector3(0, 0.05, 0))
	heavy.get_child(0).shape.radius = 0.04
	var way := AABB()
	for t in 240:
		await physics_frame
		await process_frame
		if t == 180:
			way = AABB(heavy.position, Vector3.ZERO)
		elif t > 180:
			way = way.expand(heavy.position)
	got["rests_at_mm"] = 1000.0 * (heavy.position.y - 0.04)
	got["still_bobs_mm"] = 1000.0 * way.size.y
	got["still_creeps_mm"] = 1000.0 * Vector2(way.size.x, way.size.z).length()
	heavy.queue_free()
	var world: Node = f._world
	f.stop()
	got["given_back"] = not f.on_gpu() and f._own == null and world._fleshes.is_empty() and world._follows.is_empty()
	slab.queue_free()
	# a limb of two bones, the lower one a hand; a ring of cloth is pulled tight around the upper one
	var bones := Skeleton3D.new()
	bones.add_bone("arm_1_l")
	bones.add_bone("hand_l")
	bones.set_bone_parent(1, 0)
	bones.set_bone_rest(1, Transform3D(Basis.IDENTITY, Vector3(0, 0.5, 0)))
	bones.reset_bone_poses()
	stage.add_child(bones)
	var tube := CylinderMesh.new()
	tube.top_radius = 0.1
	tube.bottom_radius = 0.1
	tube.height = 1.0
	tube.rings = 48
	tube.radial_segments = 48
	var arrays := tube.get_mesh_arrays()
	var which := PackedInt32Array()
	var share := PackedFloat32Array()
	for q: Vector3 in arrays[Mesh.ARRAY_VERTEX]:
		which.append_array([1 if q.y > 0.0 else 0, 0, 0, 0])
		share.append_array([1.0, 0.0, 0.0, 0.0])
	for v in arrays[Mesh.ARRAY_VERTEX].size():
		arrays[Mesh.ARRAY_VERTEX][v].y += 0.5
	arrays[Mesh.ARRAY_BONES] = which
	arrays[Mesh.ARRAY_WEIGHTS] = share
	var limb := MeshInstance3D.new()
	limb.mesh = ArrayMesh.new()
	limb.mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	limb.skin = bones.create_skin_from_rest_transforms()
	bones.add_child(limb)
	limb.skeleton = NodePath("..")
	f = Flesh.new()
	limb.add_child(f)
	await process_frame
	await process_frame
	got["limb_on_gpu"] = f.on_gpu()
	var hand := 0
	for e in f._flesh.count:
		hand += int(f._flesh.ground.pose.points(f._flesh.ground.skin)[e].y > 0.51)
	got["soft_points"] = f._flesh.count
	got["soft_in_hand"] = hand
	got["by_name"] = {}
	for bone in ["fleg_4_l", "hleg_4_r", "hleg_3_r", "hleg_1_l", "leg_1_l", "leg_3_r", "leg1_1_l", "leg12_3_r", "thigh_l", "tail_1"]:
		got.by_name[bone] = Flesh.how_soft(bone)
	var ring := CylinderMesh.new()
	ring.top_radius = 0.12
	ring.bottom_radius = 0.12
	ring.height = 0.03
	ring.rings = 2
	ring.radial_segments = 48
	ring.cap_top = false
	ring.cap_bottom = false
	var tight: SoftBody3D = SoftNode.new()
	tight.mesh = ring
	tight.position.y = 0.25
	tight.total_mass = 0.1
	tight.gravity_scale = 0.0
	tight.linear_stiffness = 1.0
	tight.simulation_precision = 10
	tight.body_meshes = [limb.get_path()] as Array[NodePath]
	stage.add_child(tight)
	dent[0] = PackedFloat32Array()
	f._flesh.watch = func(b: PackedByteArray) -> void: dent[0] = b.to_float32_array()
	var before := PackedFloat32Array()
	var most := 0.0
	for t in 240:
		await physics_frame
		await process_frame
		tight.shrinking_factor = 0.35 * smoothstep(0, 120, t)
		if t > 180:
			for e in mini(before.size(), dent[0].size()) / 20:
				most = maxf(most, Vector3(dent[0][e * 20] - before[e * 20], dent[0][e * 20 + 1] - before[e * 20 + 1], dent[0][e * 20 + 2] - before[e * 20 + 2]).length())
			before = dent[0]
	var deep := 0.0
	for e in dent[0].size() / 20:
		deep = maxf(deep, -Vector3(dent[0][e * 20], dent[0][e * 20 + 1], dent[0][e * 20 + 2]).dot(Vector3(dent[0][e * 20 + 8], dent[0][e * 20 + 9], dent[0][e * 20 + 10])))
	got["ring_in_mm"] = 1000.0 * deep
	got["ring_twitch_mm"] = 1000.0 * most


## A face in short: a slab with blend shapes as Godot imports them, one that lifts a side of it with hair on it and two that do nothing
## where a ball presses. What is drawn is read from the picture, seen from above.
func _shapes() -> void:
	var plane := PlaneMesh.new()
	plane.size = Vector2(0.4, 0.4)
	plane.subdivide_width = 38
	plane.subdivide_depth = 38
	var arrays := plane.get_mesh_arrays()
	var mesh := ArrayMesh.new()
	mesh.blend_shape_mode = Mesh.BLEND_SHAPE_MODE_NORMALIZED
	var forms: Array[Array] = []
	for n in ["lift", "left", "right"]:
		mesh.add_blend_shape(n)
		var to: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX].duplicate()
		for i in to.size():
			match n:
				"lift": to[i].y += 0.05 * smoothstep(0.08, 0.14, to[i].x)
				"left": to[i].y += 0.02 * smoothstep(0.1, 0.15, to[i].z)
				"right": to[i].y += 0.02 * smoothstep(0.1, 0.15, -to[i].z)
		forms.append([to, arrays[Mesh.ARRAY_NORMAL], arrays[Mesh.ARRAY_TANGENT]])
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, forms)
	var slab := MeshInstance3D.new()
	slab.mesh = mesh
	var see := ShaderMaterial.new()            # how high it is, as a colour
	see.shader = Shader.new()
	see.shader.code = "shader_type spatial; render_mode unshaded; varying float y; void vertex() { y = VERTEX.y; } void fragment() { ALBEDO = vec3(y * 4.0 + 0.5); }"
	slab.material_override = see
	stage.add_child(slab)
	root.use_hdr_2d = true
	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = 0.3
	cam.position.y = 1.0
	cam.rotation.x = -PI / 2
	stage.add_child(cam)
	cam.make_current()
	var high := func(at: Vector2) -> float:    # mm
		await process_frame
		await RenderingServer.frame_post_draw
		var seen := root.get_texture().get_image()
		return 250.0 * (seen.get_pixelv(Vector2i(cam.unproject_position(Vector3(at.x, 0, at.y)))).r - 0.5)
	var f := Flesh.new()
	f.max_depth = 0.03
	slab.add_child(f)
	var hair := Hair.new()
	hair.strands = 200
	hair.length = 0.02
	hair.only_boxes = [AABB(Vector3(0.15, -1, -0.2), Vector3(0.05, 2, 0.4))] as Array[AABB]
	hair.visible = false
	slab.add_child(hair)
	for t in 10:
		await physics_frame
		await process_frame
	got["on_gpu"] = f.on_gpu() and hair.on_gpu()
	slab.set_blend_shape_value(0, 1.0)
	got["lifted_mm"] = [await high.call(Vector2(0.14, 0.0)), 50.0]      # at once, without swinging
	for t in 5:
		await physics_frame
		await process_frame
	var off := 0.0
	var h: RefCounted = hair._hair
	var points: PackedVector3Array = Parts.of_mesh(mesh, false).points
	var there: PackedFloat32Array = hair._world._rd.buffer_get_data(hair._world._buf.move1, h.ground.first * 16, points.size() * 16).to_float32_array()
	for k in range(0, h.root.size(), 8):
		var e := int(h.root[k])
		off = maxf(off, Vector3(there[e * 4], there[e * 4 + 1], there[e * 4 + 2]).distance_to(points[e] + Vector3(0, 0.05 * smoothstep(0.08, 0.14, points[e].x), 0)))
	got["roots_off_mm"] = 1000.0 * off
	slab.set_blend_shape_value(0, 0.0)
	var ball := AnimatableBody3D.new()
	ball.sync_to_physics = false
	_solid(ball, SphereShape3D.new(), Vector3(0, 0.1, 0))
	ball.get_child(0).shape.radius = 0.04
	for t in 180:                              # until it lies still
		await physics_frame
		await process_frame
		ball.position.y = lerpf(0.1, 0.025, minf(t / 60.0, 1.0))
	var dents := []
	for on: Array in [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.3, 0.0]]:
		slab.set_blend_shape_value(1, on[0])
		slab.set_blend_shape_value(2, on[1])
		dents.append(await high.call(Vector2.ZERO))
	got["dents_mm"] = dents
	root.use_hdr_2d = false


## Without compute shaders: the same nodes, Godot's own physics, no errors.
## What is in the grid of a fire: four numbers for each cell.
func _cells(f: Node3D, name_: String) -> PackedFloat32Array:
	var bytes: PackedByteArray = f._gas._rd.texture_get_data(f._gas._tex[name_], 0)
	var out := PackedFloat32Array()
	out.resize(bytes.size() / 2)
	for i in out.size():
		out[i] = bytes.decode_half(i * 2)
	return out


func _fire() -> void:
	var fires := []
	for k in 4:                                # still air, wind, a ball in the way, nothing burns
		var f := Fire.new()
		f.cells = 48
		f.position = Vector3(5.0 * k, 0, 0)
		f.light_energy = 0.0
		f.wind = Vector3(1.5, 0, 0) if k == 1 else Vector3.ZERO
		f.emitting = k != 3
		stage.add_child(f)
		fires.append(f)
	var ball := SphereShape3D.new()
	ball.radius = 0.3
	_solid(StaticBody3D.new(), ball, Vector3(10, 1.0, 0))
	for t in 90:
		await process_frame
	for k in 4:
		var f = fires[k]
		var n: Vector3i = f._gas.n
		var h: float = f.size.y / n.y
		var g := _cells(f, "gas%d" % f._gas._turn)
		var top := 0.0
		var aside := 0.0
		var all := 0.0
		var in_ball := 0.0
		for i in g.size() / 4:
			var c := Vector3(i % n.x + 0.5 - 0.5 * n.x, i / n.x % n.y + 0.5, i / (n.x * n.y) + 0.5 - 0.5 * n.z) * h
			var much := g[i * 4] + g[i * 4 + 1]
			if much > 0.05:
				top = maxf(top, c.y)
			aside += much * c.x
			all += much
			if c.distance_to(Vector3(0, 1.0, 0)) < 0.3 - 1.5 * h:
				in_ball = maxf(in_ball, much)
		var what: String = ["still", "wind", "ball", "off"][k]
		got[what + "_top_m"] = top
		got[what + "_aside_m"] = aside / maxf(all, 1.0e-6)
		got[what + "_all"] = all
		got[what + "_in_ball"] = in_ball
	# what the pressure leaves of the swelling and shrinking, against how much the speeds change from cell to cell at all
	var f = fires[1]
	var n: Vector3i = f._gas.n
	var v := _cells(f, "vel0")
	var left := 0.0
	var turns := 0.0
	for z in range(2, n.z - 2):
		for y in range(n.y * 3 / 5, n.y - 2):      # above the flame, where nothing burns and swells
			for x in range(2, n.x - 2):
				var i := (x + n.x * (y + n.y * z)) * 4
				var d := v[i + 4] - v[i - 4] + v[i + 4 * n.x + 1] - v[i - 4 * n.x + 1] + v[i + 4 * n.x * n.y + 2] - v[i - 4 * n.x * n.y + 2]
				left += pow(d / (2.0 * f.size.y / n.y), 2.0)
				turns += pow(v[i + 3], 2.0)
	got["left_over"] = sqrt(left / maxf(turns, 1.0e-9))


func _water() -> void:
	var made := {}
	for k: String in ["basin", "dam", "tap", "float"]:
		var w := Water.new()
		w.size = Vector3(1, 0.6, 1)
		w.cells = 24
		w.position = Vector3(4.0 * made.size(), 0, 0)
		if k == "dam":
			w.fill_to = Vector3(0.4, 0.8, 1)
		if k == "tap":
			w.fill_to = Vector3.ZERO
			w.tap = 40.0
			w.tap_at = Vector3(0, 0.5, 0)
		stage.add_child(w)
		made[k] = w
	var balls := []
	for k in 2:                                # one that floats and one that does not
		var s := SphereShape3D.new()
		s.radius = 0.12
		var b: RigidBody3D = _solid(RigidBody3D.new(), s, Vector3(12.0 - 0.25 + 0.5 * k, 0.45, 0))
		b.mass = [0.3, 2.5][k] * 1000.0 * 4.18879 * pow(0.12, 3.0)
		b.axis_lock_linear_x = true
		b.axis_lock_linear_z = true
		balls.append(b)
	_solid(StaticBody3D.new(), WorldBoundaryShape3D.new(), Vector3.ZERO)
	var highest := 0.0
	var bob := 0.0
	for t in 300:
		await physics_frame
		if t == 40:
			for p in made.dam._liquid.drops():
				highest = maxf(highest, p.x / made.dam._liquid.n.x)
		if t >= 200:
			bob += balls[0].position.y / 100.0
	got["dam_went_to"] = highest                # 1: the far wall
	for k in made:
		var w = made[k]
		var mean := 0.0
		var d: PackedVector3Array = w._liquid.drops()
		for p in d:
			mean += p.y * w.cell() / d.size()
		got[k + "_level_m"] = 2.0 * mean
		got[k + "_litres"] = d.size() / float(Water.DROPS) * pow(w.cell(), 3.0) * 1000.0
	got["light_ball_m"] = bob
	got["heavy_ball_m"] = balls[1].position.y


## Light under water (cloud batch 45): bright lines on the bottom and shafts in the water, from the waves of the computed
## water, and the underside of the surface seen from below.
func _waterlight() -> void:
	var keep: String = OS.get_cmdline_user_args()[1] if OS.get_cmdline_user_args().size() > 1 else ""
	var env := WorldEnvironment.new()                 # light enough to see the bottom without the sun
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.3, 0.4, 0.55)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.6, 0.65, 0.7)
	env.environment.ambient_light_energy = 0.6
	stage.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.light_energy = 1.2
	stage.add_child(sun)
	sun.look_at_from_position(Vector3(0.4, 2.0, 0.6), Vector3.ZERO)
	var sand := StandardMaterial3D.new()
	sand.albedo_color = Color(0.78, 0.72, 0.6)
	var views := {}
	var waters := {}
	for k: String in ["calm", "wave"]:
		var x := -3.0 if k == "calm" else 3.0
		var w := Water.new()
		w.size = Vector3(1.6, 0.5, 1.6)
		w.cells = 32
		w.position = Vector3(x, 0, 0)
		w.fill_to = Vector3(1, 0.5, 1) if k == "calm" else Vector3(0.3, 0.95, 1)
		stage.add_child(w)
		waters[k] = w
		var bottom := MeshInstance3D.new()
		bottom.mesh = PlaneMesh.new()
		bottom.mesh.size = Vector2(2.4, 2.4)
		bottom.material_override = sand
		bottom.position = Vector3(x, -0.002, 0)
		stage.add_child(bottom)
		var view := SubViewport.new()
		view.size = Vector2i(240, 240)
		view.world_3d = root.world_3d
		view.render_target_update_mode = SubViewport.UPDATE_DISABLED
		root.add_child(view)
		var cam := Camera3D.new()
		cam.fov = 40.0
		view.add_child(cam)
		cam.look_at_from_position(Vector3(x, 2.6, 0.01), Vector3(x, 0, 0))
		views[k] = view
	var side := SubViewport.new()                      # the shafts: through the side of the tank, as in an aquarium
	side.size = Vector2i(240, 240)
	side.world_3d = root.world_3d
	side.render_target_update_mode = SubViewport.UPDATE_DISABLED
	root.add_child(side)
	var side_cam := Camera3D.new()
	side_cam.fov = 40.0
	side.add_child(side_cam)
	side_cam.look_at_from_position(Vector3(0, 0.32, 2.1), Vector3(0, 0.3, 0))
	views["side"] = side
	var deep := Water.new()                            # a deeper tank whose water falls over
	deep.size = Vector3(1.2, 1.0, 1.2)
	deep.cells = 32
	deep.fill_to = Vector3(0.35, 0.95, 1)
	stage.add_child(deep)
	waters["side"] = deep
	var toggle := {"calm": "caustics", "wave": "caustics", "side": "shafts"}
	var lines := {}                                    # brightness that the caustics add or take, per pixel
	for t in 73:
		await physics_frame
		if t not in [60, 72]:
			continue
		for k in views:                                # the same moment of the water in every picture
			waters[k].process_mode = Node.PROCESS_MODE_DISABLED
		for k in views:
			for lit in [true, false]:
				var two := []
				for c in [1.0, 0.0]:
					sun.visible = lit
					waters[k].set(toggle[k], c)
					waters[k]._light(waters[k]._box.material_override)
					await process_frame
					views[k].render_target_update_mode = SubViewport.UPDATE_ONCE
					await RenderingServer.frame_post_draw
					two.append(views[k].get_texture().get_image())
				var name := "%s_%s_%d" % [k, "sun" if lit else "dark", t]
				if keep != "" and lit:
					two[0].save_png(keep.path_join("waterlight_%s.png" % name))
				lines[name] = _difference(two[0], two[1])
				got[name + "_lines"] = snappedf(_mean(lines[name]), 0.0001)
		for k in views:
			waters[k].set(toggle[k], 1.0)
			waters[k].process_mode = Node.PROCESS_MODE_INHERIT
		sun.visible = true
	waters.calm.process_mode = Node.PROCESS_MODE_DISABLED
	for k: String in ["up", "grazing", "under"]:       # from under the calm water: Snell's window and the mirror beyond it
		var view := SubViewport.new()
		view.size = Vector2i(240, 240)
		view.world_3d = root.world_3d
		view.render_target_update_mode = SubViewport.UPDATE_DISABLED
		root.add_child(view)
		var cam := Camera3D.new()
		cam.fov = 90.0 if k == "under" else 30.0
		view.add_child(cam)
		var at := Vector3(-3.0, 0.07, 0.35)
		var to: Vector3 = {"up": Vector3(0, 1, 0.001), "grazing": Vector3(0, 0.27, -1), "under": Vector3(0, 1, -1)}[k]
		cam.look_at_from_position(at, at + to)
		await process_frame
		view.render_target_update_mode = SubViewport.UPDATE_ONCE
		await RenderingServer.frame_post_draw
		var seen := view.get_texture().get_image()
		if keep != "":
			seen.save_png(keep.path_join("waterlight_%s.png" % k))
		var sum := 0.0
		for y in range(80, 160):
			for x in range(80, 160):
				sum += seen.get_pixel(x, y).get_luminance() / 6400.0
		got[k + "_brightness"] = snappedf(sum, 0.001)
	for k in ["calm", "wave", "side"]:                 # how much the lines and shafts changed between the two moments
		var a: PackedFloat32Array = lines[k + "_sun_60"]
		var b: PackedFloat32Array = lines[k + "_sun_72"]
		var change := PackedFloat32Array()
		for i in a.size():
			change.append(absf(a[i] - b[i]))
		got[k + "_moved"] = snappedf(_mean(change), 0.0001)



## Light on water (cloud batch 46): the glittering path of a low sun from two places, a lamp's long reflection at
## night, still water that does not flicker, and a high sun that keeps its one highlight.
func _waterglitter() -> void:
	var keep: String = OS.get_cmdline_user_args()[1] if OS.get_cmdline_user_args().size() > 1 else ""
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.45, 0.5, 0.6)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.5, 0.55, 0.6)
	env.environment.ambient_light_energy = 0.5
	stage.add_child(env)
	var sun := DirectionalLight3D.new()
	stage.add_child(sun)
	var w := Water.new()
	w.size = Vector3(4, 0.3, 4)
	w.cells = 40
	w.fill_to = Vector3(1, 0.5, 1)
	stage.add_child(w)
	var lamp := OmniLight3D.new()
	lamp.light_energy = 3.0
	lamp.light_color = Color(1.0, 0.8, 0.5)
	lamp.omni_range = 6.0
	lamp.visible = false
	lamp.position = Vector3(0, 0.9, -1.4)
	stage.add_child(lamp)
	var bulb := MeshInstance3D.new()                   # what the camera sees of the lamp
	bulb.mesh = SphereMesh.new()
	bulb.mesh.radius = 0.05
	bulb.mesh.height = 0.1
	var glow := StandardMaterial3D.new()
	glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	glow.albedo_color = Color(1.0, 0.85, 0.6)
	bulb.material_override = glow
	bulb.visible = false
	lamp.add_child(bulb)
	var view := SubViewport.new()
	view.size = Vector2i(320, 240)
	view.world_3d = root.world_3d
	view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	root.add_child(view)
	var cam := Camera3D.new()
	cam.fov = 50.0
	view.add_child(cam)
	w.star_camera = cam                                # the stars as points are worked out for the camera they are seen with (cloud batch 55)
	var places := [[Vector3(0, 0.9, 2.6), Vector3(0, 0.1, -1.0)], [Vector3(-1.3, 0.7, 2.4), Vector3(0.6, 0.1, -1.0)]]
	var to_sun := Vector3(0.25, 0.17, -1).normalized()        # about 10 degrees high, behind the water
	sun.look_at_from_position(to_sun, Vector3.ZERO)
	await _ticks(40)
	w.process_mode = Node.PROCESS_MODE_DISABLED
	var shot := func(glitter: float) -> Image:
		w.glitter = glitter
		w._light(w._box.material_override)
		await process_frame
		view.render_target_update_mode = SubViewport.UPDATE_ONCE
		await RenderingServer.frame_post_draw
		return view.get_texture().get_image()
	for i in places.size():                            # the path points to the sun
		cam.look_at_from_position(places[i][0], places[i][1])
		var with: Image = await shot.call(1.0)
		var without: Image = await shot.call(0.0)
		if keep != "":
			with.save_png(keep.path_join("glitter_sun_%d.png" % i))
		var flashes := _bright_places(with, without, 0.25)
		got["sun_%d_flashes" % i] = flashes.size()
		var sum := 0.0
		for f in flashes:
			sum += f.x
		got["sun_%d_path_x" % i] = snappedf(sum / maxf(flashes.size(), 1.0) / view.size.x, 0.001)
		got["sun_%d_sun_x" % i] = snappedf(cam.unproject_position(cam.global_position + to_sun * 1000.0).x / view.size.x, 0.001)
	w.process_mode = Node.PROCESS_MODE_INHERIT       # still water runs on: the flashes stay where they are
	cam.look_at_from_position(places[0][0], places[0][1])
	var before: Image = await shot.call(1.0)
	await _ticks(1)
	var after: Image = await shot.call(1.0)
	var a := _bright_places(before, after, -1.0)
	var on_before := 0
	var changed := 0
	for y in before.get_height():
		for x in before.get_width():
			var p := before.get_pixel(x, y).get_luminance()
			var q := after.get_pixel(x, y).get_luminance()
			on_before += int(p > 0.8)
			changed += int((p > 0.8) != (q > 0.8))
	got["still_flash_px"] = on_before
	got["still_changed_px"] = changed
	w.process_mode = Node.PROCESS_MODE_DISABLED
	sun.look_at_from_position(Vector3(0.4, 2.0, 0.6), Vector3.ZERO)  # a high sun: its one highlight, nothing new
	var high_with: Image = await shot.call(1.0)
	var high_without: Image = await shot.call(0.0)
	got["high_sun_same"] = high_with.get_data() == high_without.get_data()
	sun.visible = false                                # night, one lamp
	env.environment.background_color = Color(0.02, 0.03, 0.06)
	env.environment.ambient_light_energy = 0.05
	lamp.visible = true
	bulb.visible = true
	w._lamps_in = 0
	var night_with: Image = await shot.call(1.0)
	var night_without: Image = await shot.call(0.0)
	if keep != "":
		night_with.save_png(keep.path_join("glitter_lamp.png"))
	var lit := _bright_places(night_without, null, 0.5)           # the bulb itself
	var low := 1e9
	var high := -1e9
	for f in lit:
		low = minf(low, f.y)
		high = maxf(high, f.y)
	got["lamp_px_high"] = high - low + 1.0 if lit.size() > 0 else 0.0
	var seen := cam.unproject_position(lamp.global_position).x
	low = 1e9
	high = -1e9
	for f in _bright_places(night_with, night_without, 0.15):
		if absf(f.x - seen) < 0.1 * view.size.x:
			low = minf(low, f.y)
			high = maxf(high, f.y)
	got["reflection_px_long"] = high - low + 1.0 if high > low else 0.0


## Pixels that are brighter in a than in b by more than `by` (b null: brighter than `by`), as (x, y).
func _bright_places(a: Image, b: Variant, by: float) -> PackedVector2Array:
	var out := PackedVector2Array()
	if by < 0.0:
		return out
	for y in a.get_height():
		for x in a.get_width():
			var l := a.get_pixel(x, y).get_luminance()
			if (b == null and l > by) or (b != null and l - (b as Image).get_pixel(x, y).get_luminance() > by):
				out.append(Vector2(x, y))
	return out

## Brightness of a minus brightness of b, for each pixel of the middle half of two pictures.
func _difference(a: Image, b: Image) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	for y in range(a.get_height() / 4, a.get_height() * 3 / 4):
		for x in range(a.get_width() / 4, a.get_width() * 3 / 4):
			out.append(a.get_pixel(x, y).get_luminance() - b.get_pixel(x, y).get_luminance())
	return out


## Compiled variants (cloud batch 60): water with all its light and a campfire with its looks draw with shaders compiled for the
## parts in use, and give the picture of the shader that holds every part, at the same moment; the old ways get variants of
## their own; the same switches give the same Shader.
func _variants() -> void:
	var keep: String = OS.get_cmdline_user_args()[1] if OS.get_cmdline_user_args().size() > 1 else ""
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.3, 0.4, 0.55)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.6, 0.65, 0.7)
	env.environment.ambient_light_energy = 0.6
	stage.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.light_energy = 1.2
	stage.add_child(sun)
	sun.look_at_from_position(Vector3(0.4, 2.0, 0.6), Vector3.ZERO)
	var w := Water.new()                               # a tank whose water falls over: lines, shafts, a highlight
	w.size = Vector3(1.2, 1.0, 1.2)
	w.cells = 32
	w.fill_to = Vector3(0.35, 0.95, 1)
	stage.add_child(w)
	var lamp := OmniLight3D.new()                      # a lamp for the flashes
	lamp.light_energy = 2.0
	lamp.omni_range = 4.0
	lamp.position = Vector3(-0.4, 1.3, -0.3)
	stage.add_child(lamp)
	var f := Fire.new()                                # a campfire with a body and blur, far from the water
	f.cells = 48
	f.radius = 0.25
	f.campfire = true
	f.glowing_body = true
	f.motion_blur = true
	f.light_energy = 0.0
	f.position = Vector3(20, 0, 0)
	stage.add_child(f)
	var views := []
	for k in 2:
		var view := SubViewport.new()
		view.size = Vector2i(320, 240)
		view.world_3d = root.world_3d
		view.render_target_update_mode = SubViewport.UPDATE_DISABLED
		root.add_child(view)
		var cam := Camera3D.new()
		cam.fov = 45.0
		view.add_child(cam)
		if k == 0:
			cam.look_at_from_position(Vector3(0, 0.9, 2.1), Vector3(0, 0.3, 0))
		else:
			cam.look_at_from_position(Vector3(20, 0.9, 2.8), Vector3(20, 0.75, 0))
		views.append(view)
	for t in 90:
		await physics_frame
	w.process_mode = Node.PROCESS_MODE_DISABLED
	f.process_mode = Node.PROCESS_MODE_DISABLED
	var wl: ShaderMaterial = w._box.material_override
	var fl: ShaderMaterial = f._box.material_override
	var shot := func(k: int) -> Image:
		w._light(wl)
		w._reflect(wl)
		f._pick_look(fl, false)
		await process_frame
		await process_frame
		views[k].render_target_update_mode = SubViewport.UPDATE_ONCE
		await RenderingServer.frame_post_draw
		return views[k].get_texture().get_image()
	var change := func(a: Image, b: Image) -> Array:       # mean and largest change of brightness
		var sum := 0.0
		var most := 0.0
		for y in a.get_height():
			for x in a.get_width():
				var d := absf(a.get_pixel(x, y).get_luminance() - b.get_pixel(x, y).get_luminance())
				sum += d
				most = maxf(most, d)
		return [snappedf(sum / (a.get_width() * a.get_height()), 0.0001), snappedf(most, 0.001)]
	var pics := {}
	for way in ["variant", "whole"]:                   # the new way, then the shader with every part, as before
		w.compiled_variants = way == "variant"
		f.compiled_variants = way == "variant"
		pics["water_" + way] = await shot.call(0)
		got["water_parts_" + way] = Array(Variants.parts_of(wl.shader))
		pics["fire_" + way] = await shot.call(1)
		got["fire_parts_" + way] = Array(Variants.parts_of(fl.shader))
	got.water_change = change.call(pics.water_variant, pics.water_whole)
	got.fire_change = change.call(pics.fire_variant, pics.fire_whole)
	w.compiled_variants = true
	f.compiled_variants = true
	w.shafts_map = false                               # the old ways have variants of their own
	w.star_points = false
	fl.set_shader_parameter("shared_", false)
	for way in ["variant", "whole"]:
		w.compiled_variants = way == "variant"
		f.compiled_variants = way == "variant"
		pics["water_old_" + way] = await shot.call(0)
		got["water_old_parts_" + way] = Array(Variants.parts_of(wl.shader))
		pics["fire_old_" + way] = await shot.call(1)
		got["fire_old_parts_" + way] = Array(Variants.parts_of(fl.shader))
	got.water_old_change = change.call(pics.water_old_variant, pics.water_old_whole)
	got.fire_old_change = change.call(pics.fire_old_variant, pics.fire_old_whole)
	got.water_ways_differ = change.call(pics.water_variant, pics.water_old_variant)   # the check sees a change where there is one
	got.fire_ways_differ = change.call(pics.fire_variant, pics.fire_old_variant)
	w.compiled_variants = true
	f.compiled_variants = true
	w.shafts_map = true
	w.star_points = true
	fl.set_shader_parameter("shared_", true)
	sun.visible = false                                # no sun: the lines and the shafts leave the shader
	w._light(wl)
	got.water_dark_parts = Array(Variants.parts_of(wl.shader))
	sun.visible = true
	w._light(wl)
	got.same_shader = Variants.of(Fire.LOOK, PackedStringArray(["GAS_PLAIN", "GAS_SHARED"])) == Variants.of(Fire.LOOK, PackedStringArray(["GAS_SHARED", "GAS_PLAIN"]))
	got.made = Variants.count()
	var frames := []
	if keep != "":
		w.process_mode = Node.PROCESS_MODE_INHERIT     # four frames in a row of the new way, both running
		f.process_mode = Node.PROCESS_MODE_INHERIT
		for k in 4:
			await physics_frame
			frames.append([await shot.call(0), await shot.call(1)])
		var side := Image.create(640, 480, false, pics.water_whole.get_format())   # left as before, right the variant; water, fire
		side.blit_rect(pics.water_whole, Rect2i(0, 0, 320, 240), Vector2i(0, 0))
		side.blit_rect(pics.water_variant, Rect2i(0, 0, 320, 240), Vector2i(320, 0))
		side.blit_rect(pics.fire_whole, Rect2i(0, 0, 320, 240), Vector2i(0, 240))
		side.blit_rect(pics.fire_variant, Rect2i(0, 0, 320, 240), Vector2i(320, 240))
		side.save_png(keep.path_join("variants_old_new.png"))
		var row := Image.create(1280, 480, false, pics.water_whole.get_format())
		for k in 4:
			row.blit_rect(frames[k][0], Rect2i(0, 0, 320, 240), Vector2i(320 * k, 0))
			row.blit_rect(frames[k][1], Rect2i(0, 0, 320, 240), Vector2i(320 * k, 240))
		row.save_png(keep.path_join("variants_four_frames.png"))


func _mean(v: PackedFloat32Array) -> float:
	var sum := 0.0
	for x in v:
		sum += absf(x)
	return sum / maxf(v.size(), 1.0)

func _break() -> void:
	var box := BoxMesh.new()
	box.size = Vector3(1, 0.5, 0.25)
	var whole := 0.0
	var dice := RandomNumberGenerator.new()
	var seeds := PackedVector3Array()
	for i in 40:
		seeds.append(Vector3(dice.randf_range(-0.5, 0.5), dice.randf_range(-0.25, 0.25), dice.randf_range(-0.125, 0.125)))
	var t0 := Time.get_ticks_usec()
	var cut: Array = Breakable.cut(box, seeds)
	got["cut_ms"] = (Time.get_ticks_usec() - t0) / 1000.0
	var one_sided := 0
	for i in cut.size():
		whole += cut[i].volume
		for j in cut[i].bonds:
			one_sided += int(not cut[j].bonds.has(i) or absf(cut[j].bonds[i] - cut[i].bonds[j]) > 1.0e-3)
	got["volume"] = whole / 0.125
	got["pieces"] = cut.size()
	got["one_sided_bonds"] = one_sided
	_solid(StaticBody3D.new(), WorldBoundaryShape3D.new(), Vector3.ZERO)
	var made := []
	for k in 6:                                # laid down, dropped from 6 m, shot at, a wall that is shot at, a pane that a ball goes through, a wall that it only touches
		var b := Breakable.new()
		b.mesh = box
		b.mass = 200.0
		b.strength = 800.0
		b.position = Vector3(12.0 * k, [0.26, 6.0, 0.26, 0.25, 0.25, 0.25][k], 0)
		b.freeze = k >= 3
		if k == 4:
			b.mesh = BoxMesh.new()
			b.mesh.size = Vector3(1, 0.5, 0.02)
			b.kind = Breakable.Kind.GLASS
			b.strength = 150.0
			b.mass = 25.0
		stage.add_child(b)
		made.append(b)
	var balls := []
	for k in 2:
		var s := SphereShape3D.new()
		s.radius = 0.1
		var ball: RigidBody3D = _solid(RigidBody3D.new(), s, Vector3(48.0 + 12.0 * k, 0.35, 1.5))
		ball.mass = 30.0
		ball.continuous_cd = true
		ball.linear_velocity = Vector3(0, 0, [-15.0, -2.0][k])
		balls.append(ball)
	for t in 20:
		await physics_frame
	got["ball_goes_on"] = balls[0].position.z < -0.2
	for k in [2, 3]:
		made[k].hit(made[k].position + Vector3(0, 0.15, 0.125), Vector3(0, 0, -400))
	for t in 160:
		await physics_frame
	for k in 6:
		var bodies := 0
		var kg := 0.0
		var fastest := 0.0
		for n in stage.get_children():
			if n is RigidBody3D and not n in balls and absf(n.position.x - 12.0 * k) < 6.0:
				bodies += 1
				kg += n.mass
				fastest = maxf(fastest, n.linear_velocity.length())
		var what: String = ["laid", "dropped", "shot", "wall", "hit", "touched"][k]
		got[what + "_bodies"] = bodies
		got[what + "_kg"] = kg
		got[what + "_fastest"] = fastest
	got["wall_stands"] = is_instance_valid(made[3]) and made[3].freeze and made[3].parts.size() > 0


## Records a second of everything, builds the same scene again and plays it: the cloth has to be where it was.
func _replay() -> void:
	var file := "user://selftest_replay_%d.res" % OS.get_process_id()
	var was := PackedVector3Array()
	var fell := 0.0
	var skin_was := PackedVector3Array()
	for round_ in 2:
		var all := Node3D.new()
		var s := _sheet(Vector3(0, 1.2, 0), 16, 1.0, SoftNode)
		s.name = "Sheet"
		all.add_child(s)
		var skull := MeshInstance3D.new()
		skull.name = "Skull"
		skull.mesh = SphereMesh.new()
		skull.position = Vector3(3, 1, 0)
		all.add_child(skull)
		var h := Hair.new()
		h.name = "Fur"
		h.strands = 500
		skull.add_child(h)
		for z in [[Fire, "Fire", Vector3(-3, 0, 0)], [Water, "Water", Vector3(-6, 0, 0)]]:
			var n: Node3D = z[0].new()
			n.name = z[1]
			n.position = z[2]
			n.cells = 16
			all.add_child(n)
		var ball := RigidBody3D.new()
		ball.name = "Ball"
		var c := CollisionShape3D.new()
		c.shape = SphereShape3D.new()
		ball.add_child(c)
		var see := MeshInstance3D.new()
		see.name = "Look"
		see.mesh = SphereMesh.new()
		ball.add_child(see)
		ball.position = Vector3(6, 9, 0)
		all.add_child(ball)
		var slab := MeshInstance3D.new()
		slab.name = "Slab"
		slab.mesh = BoxMesh.new()
		slab.mesh.size = Vector3(0.4, 0.1, 0.4)
		slab.mesh.subdivide_width = 20
		slab.mesh.subdivide_depth = 20
		slab.position = Vector3(9, 1, 0)
		var flesh := Flesh.new()
		flesh.name = "Flesh"
		slab.add_child(flesh)
		all.add_child(slab)
		var press := AnimatableBody3D.new()
		press.name = "Press"
		press.sync_to_physics = false
		var round_shape := CollisionShape3D.new()
		round_shape.shape = SphereShape3D.new()
		round_shape.shape.radius = 0.05
		press.add_child(round_shape)
		press.position = Vector3(9, 1.085, 0)
		all.add_child(press)
		var r := Replay.new()
		r.name = "Replay"
		r.mode = Replay.Mode.RECORD if round_ == 0 else Replay.Mode.PLAY
		r.file = file
		r.seconds = 1.0
		all.add_child(r)
		stage.add_child(all)
		if round_ == 0:
			while r.why_not == "" and (r.recording == null or r.recording.count < 30):
				await RenderingServer.frame_post_draw
				if r.recording.count == 21 and was.is_empty():
					was = _points(s)
					fell = ball.position.y
					skin_was = flesh._own.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
			got["kinds"] = r.recording.tracks.map(func(t: Dictionary) -> String: return t.kind)
			got["late"] = r.late
		else:
			r.playing = false
			r.time = 20.5 / 30.0
			await _ticks(6)
			var node: MeshInstance3D
			for k in r.recording.tracks.size():
				var t: Dictionary = r.recording.tracks[k]
				if t.kind == "soft":
					node = r._shown[k].node
				if t.kind == "skin":
					var there: PackedVector3Array = r._shown[k].skin.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
					var home: PackedVector3Array = slab.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
					var skin_off := 0.0
					var dent := 0.0
					for v in there.size():
						skin_off = maxf(skin_off, there[v].distance_to(skin_was[v]))
						dent = maxf(dent, there[v].distance_to(home[v]))
					got["skin_off_m"] = skin_off
					got["skin_dent_m"] = dent
					got["skin_soft_again"] = flesh.on_gpu()
				if t.kind == "body":
					got["ball_off_m"] = absf(r._shown[k].node.global_position.y - fell)
			var off := 0.0
			for v: Vector3 in node.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
				var near := INF
				for p in was:
					near = minf(near, p.distance_to(node.global_transform * v))
				off = maxf(off, near)
			got["cloth_off_m"] = off
			got["computed_again"] = s.on_gpu() or h._hair != null or ball.can_process()
			got["shown"] = r._shown.filter(func(z: Dictionary) -> bool: return z.node.visible).size()
			r.speed = 3.0
			r.loop = false
			var ends := [0]
			r.ended.connect(func() -> void: ends[0] += 1)
			r.playing = true
			await _ticks(60)
			got["ended"] = ends[0]
		got["replay_why_not"] = r.why_not
		all.queue_free()
		await process_frame
	DirAccess.remove_absolute(file)


func _fallback() -> void:
	var fire := Fire.new()
	stage.add_child(fire)
	await process_frame
	await process_frame
	got["fire_why_not"] = fire.why_not
	var plain := _sheet(Vector3(0, 2, 0))
	var ours := _sheet(Vector3(3, 2, 0), 16, 1.0, SoftNode)
	stage.add_child(plain)
	stage.add_child(ours)
	await _ticks(5)
	var y := PhysicsServer3D.soft_body_get_point_global_position(plain.get_physics_rid(), 0).y
	var any: Node = ours
	any.apply_central_impulse(Vector3(0, 0, 1))
	await _ticks(30)
	got["godot_moves_it"] = PhysicsServer3D.soft_body_get_point_global_position(plain.get_physics_rid(), 0).y < y - 0.1
	got["impulse_m"] = any.get_point_transform(0).z - 0.5
	got["on_gpu"] = Takeover.driver(plain) != null or ours.on_gpu()
	await _fur()



## Cloud batch 83: the savings for `all` in 16.7 ms, each with its own switch, in the scene of bench_effects.gd all at one still moment.
## soft_level_map (water, on): the picture against four looks, the same. hard_shadow and highlight_lamps (fire, off, they can be seen):
## what they change, and that fewer highlight lamps give the same light in all. With a folder as the second argument, the pictures
## before and after go there, at 960x540.
func _savings() -> void:
	var keep: String = OS.get_cmdline_user_args()[1] if OS.get_cmdline_user_args().size() > 1 else ""
	var wide := Vector2i(960, 540) if keep != "" else Vector2i(480, 270)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.3, 0.4, 0.55)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.6, 0.65, 0.7)
	env.environment.ambient_light_energy = 0.6
	stage.add_child(env)
	var sun := DirectionalLight3D.new()
	stage.add_child(sun)
	var fx := AllEffects.build(stage, sun)
	var view := SubViewport.new()
	view.size = wide
	view.world_3d = root.world_3d
	view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	root.add_child(view)
	var cam := Camera3D.new()
	cam.fov = 50.0
	view.add_child(cam)
	cam.look_at_from_position(AllEffects.EYE, AllEffects.AT)
	fx.pond.star_camera = cam
	for t in 150:
		await physics_frame
	var f: Fire = fx.fire
	var w: Water = fx.pond
	for n: Node in [f, w, fx.cape, fx.hair]:              # one still moment
		n.process_mode = Node.PROCESS_MODE_DISABLED
	var wl: ShaderMaterial = w._box.material_override
	var shot := func() -> Image:
		w._light(wl)
		for k in 30:                                    # the lamps' strengths settle on the switches as they are
			f._light_from_heat(0.0)
		await process_frame
		await process_frame
		view.render_target_update_mode = SubViewport.UPDATE_ONCE
		await RenderingServer.frame_post_draw
		return view.get_texture().get_image()
	var change := func(a: Image, b: Image) -> Array:       # mean and largest change of brightness, in 255ths
		var sum := 0.0
		var most := 0.0
		for y in a.get_height():
			for x in a.get_width():
				var d := absf(a.get_pixel(x, y).get_luminance() - b.get_pixel(x, y).get_luminance()) * 255.0
				sum += d
				most = maxf(most, d)
		return [snappedf(sum / (a.get_width() * a.get_height()), 0.001), snappedf(most, 0.1)]
	var lamps := func() -> Array:                         # highlight lamps lit, their light in all, the main lamp's
		var lit := 0
		var sum := 0.0
		for l: OmniLight3D in f._glows:
			if l.visible:
				lit += 1
				sum += l.light_energy
		return [lit, snappedf(sum, 0.001), snappedf(f._lamp.light_energy, 0.001)]
	var pics := {}
	var warm1: Image = await shot.call()
	var warm2: Image = await shot.call()
	got.still_change = change.call(warm1, warm2)
	w.soft_level_map = false
	pics.water_four_looks = await shot.call()
	got.soft_off = wl.get_shader_parameter("soft_map_on")
	w.soft_level_map = true
	pics.water_one_look = await shot.call()
	got.soft_on = wl.get_shader_parameter("soft_map_on")
	got.water_soft_change = change.call(pics.water_four_looks, pics.water_one_look)
	got.lamps_4 = await lamps.call()
	got.soft_shadow_size = f._lamp.light_size
	for way in ["hard_shadow", "two_highlights", "no_highlights"]:   # each against the picture without it just before and just after
		var before: Image = await shot.call()
		f.hard_shadow = way == "hard_shadow"
		f.highlight_lamps = {"two_highlights": 2, "no_highlights": 0}.get(way, 4)
		pics["fire_" + way] = await shot.call()
		got["lamps_" + way] = await lamps.call()
		got["shadow_size_" + way] = f._lamp.light_size
		f.hard_shadow = false
		f.highlight_lamps = 4
		var after: Image = await shot.call()
		got[way + "_change"] = change.call(before, pics["fire_" + way])
		got[way + "_back"] = change.call(before, after)
		pics["fire_before_" + way] = before
	if keep != "":
		for k in pics:
			pics[k].save_png(keep.path_join("savings_%s.png" % k))
		for n: Node in [f, w, fx.cape, fx.hair]:          # four frames in a row, everything moving, the savings as they come
			n.process_mode = Node.PROCESS_MODE_INHERIT
		for k in 4:
			await physics_frame
			view.render_target_update_mode = SubViewport.UPDATE_ONCE
			await RenderingServer.frame_post_draw
			view.get_texture().get_image().save_png(keep.path_join("savings_frame_%d.png" % k))
