extends SceneTree
## Hair on a head of life size: Godot's own way on the left, the plugin on the right, the same style, movement and surroundings.
##   -- STYLE FLUID film            pictures in hair_STYLE_FLUID.png (turning, just stopped, at rest), and what can be measured
##   -- STYLE FLUID none|godot|ours whole frames by the clock
## Styles: long, wavy, curly, afro, short, tail, pigtails, beard. Fluids: air, wind, water, honey, wet (just out of the water).
## Godot's side: several layers of cards with drawn strands and anisotropic light, on chains of SpringBoneSimulator3D. It knows no
## fluids, so what one would set by hand for each is set here.
const A := "res://addons/godot_tinynedo/"
const APART := 0.27
const HEAD := Vector3(0.078, 0.115, 0.095)     # half of its width, height, depth
const TURN := 90                                # ticks that it turns and nods, then it stands still
const LONG := 300
const SKIN := Color(0.78, 0.57, 0.46)
const HAIR := Color(0.33, 0.19, 0.10)
const BAND := Vector3(0, 0.075, -0.118)
const TAILS := [Vector3(0.1, 0.03, -0.045), Vector3(-0.1, 0.03, -0.045)]
## length, curl, turns; for the plugin: strands, hairs each, lie, stiffness, points; for Godot: cards in a layer, layers, joints, stiffness
const STYLES := {
	"long": [0.42, 0.0, 0.0, 1100, 14, 0.96, Vector2(7, 0), 16, 90, 3, 8, 0.25],
	"wavy": [0.36, 0.007, 2.5, 1000, 14, 0.95, Vector2(8, 0), 14, 90, 3, 8, 0.35],
	"curly": [0.26, 0.011, 5.0, 900, 14, 0.85, Vector2(11, 3), 12, 90, 3, 7, 0.6],
	"afro": [0.085, 0.006, 4.0, 2600, 8, 0.05, Vector2(60, 45), 6, 420, 2, 3, 3.0],
	"short": [0.045, 0.0, 0.0, 3000, 6, 0.75, Vector2(70, 40), 6, 320, 2, 2, 4.0],
	"tail": [0.42, 0.0, 0.0, 900, 14, 0.9, Vector2(9, 0), 18, 26, 2, 8, 0.3],
	"pigtails": [0.32, 0.004, 3.0, 450, 14, 0.9, Vector2(9, 0), 18, 16, 2, 7, 0.3],
	"beard": [0.05, 0.003, 1.5, 1600, 6, 0.7, Vector2(60, 25), 6, 180, 2, 3, 2.0],
}

var style := "long"
var fluid := "air"
var how := "film"
var heads := {}
var ours: Array[Node] = []
var tips_godot := PackedVector3Array()
var bones_godot := PackedVector3Array()
var pool: Node3D
var tick := 0


func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	style = a[0]
	fluid = a[1]
	how = a[2]
	await process_frame
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	root.size = Vector2i(1280, 720)
	await process_frame
	await process_frame
	_surroundings()
	var t0 := Time.get_ticks_usec()
	for side in ["godot", "ours"]:
		if how == side or how == "film":
			var x := (-APART if (side == "godot") == (style != "tail") else APART) if how == "film" else 0.0
			heads[side] = _person(x)
			call("_" + side, heads[side])
	var start := (Time.get_ticks_usec() - t0) / 1000.0
	if how == "film":
		await _film()
	else:
		await _time(start)
	quit()


func _move() -> void:
	tick += 1
	var t := minf(tick, TURN) / 60.0
	for h: Node3D in heads.values():
		h.rotation = Vector3(0.12 * sin(t * TAU * 0.67), 0.9 * sin(t * TAU * 1.0), 0)
	if fluid == "wet" and tick == TURN + 30 and pool != null:
		pool.queue_free()                       # out of the water
		pool = null


func _film() -> void:
	var all := Image.create(1280, 1440 / 2, false, Image.FORMAT_RGB8)
	var shots := [70, TURN + 12, LONG - 1]
	var said := {"godot": {}, "ours": {}}
	var was := {}
	for k in LONG:
		_move()
		await physics_frame
		await process_frame
		if k in shots:
			await RenderingServer.frame_post_draw
			var i := root.get_texture().get_image()
			i.convert(Image.FORMAT_RGB8)
			var z := shots.find(k)
			var part := i.get_region(Rect2i(0, 0, 1280, 720))
			part.save_png("res://hair_%s_%s_%d.png" % [style, fluid, z])
		if k % 6 == 0:
			for side in said:
				var p: PackedVector3Array = tips_godot if side == "godot" else _tips()
				if p.is_empty():
					continue
				var mean := Vector3.ZERO
				for v in p:
					mean += v / p.size()
				var speed := 0.0
				if was.has(side) and was[side].size() == p.size():
					for v in p.size():
						speed += p[v].distance_to(was[side][v]) / 0.1 / p.size()
				was[side] = p.duplicate()
				if k == 66:
					said[side].fast = speed
				if k > TURN and speed > 0.03:
					said[side].calm = (k - TURN) / 60.0
				if k >= LONG - 6:
					said[side].low = mean.y - heads[side].global_position.y
					said[side].wide = _spread(p, mean)
	var line := "HAIR %s in %s |" % [style, fluid]
	for side in said:
		var inside := _inside(side)
		line += " %s: tips %.2f m/s in the turn, calm after %.1f s, end %.3f m above the middle of the head, spread %.3f, in the head %.1f %%, deepest %.0f mm;" % [side,
			said[side].get("fast", 0.0), said[side].get("calm", 0.0), said[side].get("low", 0.0), said[side].get("wide", 0.0), inside[0] * 100, inside[1] * 1000]
	for h in ours:
		if h.error != "":
			line += " WRONG " + h.error
	print(line)


func _spread(p: PackedVector3Array, mean: Vector3) -> float:
	var sum := 0.0
	for v in p:
		sum += (v - mean).length_squared() / p.size()
	return sqrt(sum)


func _points(h: Node) -> PackedFloat32Array:
	return RenderingServer.get_rendering_device().buffer_get_data(h._hair._buf.pos).to_float32_array() if h._hair != null else PackedFloat32Array()


func _tips() -> PackedVector3Array:
	var out := PackedVector3Array()
	for h in ours:
		var f := _points(h)
		for i in range((h.points_each - 1) * 4, f.size(), h.points_each * 4 * 5):
			out.append(Vector3(f[i], f[i + 1], f[i + 2]))
	return out


## Share of the points that are in the head, and how deep.
func _inside(side: String) -> Array:
	var all := bones_godot
	if side == "ours":
		all = PackedVector3Array()
		for h in ours:
			var f := _points(h)
			for i in range(0, f.size(), 4):
				all.append(Vector3(f[i], f[i + 1], f[i + 2]))
	var n := 0
	var deep := 0.0
	var into: Transform3D = heads[side].global_transform.affine_inverse()
	for v in all:
		var l := (into * v / HEAD).length()
		if l < 1.0:
			deep = maxf(deep, (1.0 - l) * HEAD.x)
			n += int((1.0 - l) * HEAD.x > 0.002)
	return [n / maxf(all.size(), 1), deep]


func _time(start: float) -> void:
	var ms := []
	for k in LONG:
		_move()
		var t0 := Time.get_ticks_usec()
		await process_frame
		if k > 20:
			ms.append((Time.get_ticks_usec() - t0) / 1000.0)
	ms.sort()
	print("HAIRTIME %s %s | median %.2f ms, 19 of 20 under %.2f, worst %.2f | start %.0f" % [style, how, ms[ms.size() / 2], ms[int(ms.size() * 0.95)], ms[-1], start])


# --------------------------------------------------------------------------------------------------------------------- the scene

func _mat(c: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = 0.6
	return m


func _surroundings() -> void:
	var cam := Camera3D.new()
	cam.fov = 32
	cam.near = 0.02
	root.add_child(cam)
	cam.look_at_from_position(Vector3(0.1, 1.62, 1.35) if style != "tail" else Vector3(-0.1, 1.62, -1.35), Vector3(0, 1.45, 0))      # a tail is behind
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = {"water": Color(0.35, 0.55, 0.65), "honey": Color(0.75, 0.6, 0.3)}.get(fluid, Color(0.62, 0.66, 0.7))
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.75, 0.8, 0.9)
	env.environment.ambient_light_energy = 0.45
	env.environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	root.add_child(env)
	root.msaa_3d = Viewport.MSAA_4X
	var back := 1.0 if style != "tail" else -1.0
	for l in [[Vector3(-0.7, 0.6 * back + (0.0 if back > 0 else PI), 0), 1.5, true], [Vector3(-0.5, 2.6 * back, 0), 0.7, false]]:
		var sun := DirectionalLight3D.new()
		sun.rotation = l[0]
		sun.light_energy = l[1]
		sun.shadow_enabled = l[2]
		sun.directional_shadow_max_distance = 5.0
		root.add_child(sun)
	if fluid in ["water", "honey", "wet"]:
		pool = load(A + "fluid_area.gd").new()
		pool.density = 1000.0 if fluid != "honey" else 1400.0
		pool.drag = 1.0 if fluid != "honey" else 20.0
		var c := CollisionShape3D.new()
		c.shape = BoxShape3D.new()
		c.shape.size = Vector3(4, 4, 4)
		pool.add_child(c)
		pool.position = Vector3(0, 1.5, 0)
		root.add_child(pool)


## Neck and shoulders stand still, the head turns.
func _person(x: float) -> Node3D:
	for part in [[0.045, 0.2, Vector3(x, 1.40, -0.012), 0.0], [0.065, 0.36, Vector3(x, 1.27, -0.02), PI / 2]]:
		var b := StaticBody3D.new()
		var c := CollisionShape3D.new()
		c.shape = CapsuleShape3D.new()
		c.shape.radius = part[0]
		c.shape.height = part[1]
		b.add_child(c)
		var see := MeshInstance3D.new()
		see.mesh = CapsuleMesh.new()
		see.mesh.radius = part[0] - 0.003
		see.mesh.height = part[1] - 0.006
		see.material_override = _mat(SKIN if part[3] == 0.0 else Color(0.25, 0.32, 0.42))
		b.add_child(see)
		b.position = part[2]
		b.rotation.z = part[3]
		root.add_child(b)
	var head := Node3D.new()
	head.position = Vector3(x, 1.56, 0)
	var skull := MeshInstance3D.new()
	skull.name = "Skull"
	var ball := SphereMesh.new()
	ball.radius = 1.0
	ball.height = 2.0
	ball.radial_segments = 96
	ball.rings = 64
	var arrays := ball.get_mesh_arrays()
	var p: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var n: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	for i in p.size():
		n[i] = (p[i] / HEAD).normalized()
		p[i] *= HEAD
	arrays[Mesh.ARRAY_VERTEX] = p
	arrays[Mesh.ARRAY_NORMAL] = n
	skull.mesh = ArrayMesh.new()
	skull.mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	skull.mesh.surface_set_material(0, _mat(SKIN))
	head.add_child(skull)
	for k in 5:                                 # nose, eyes, ears
		var m := MeshInstance3D.new()
		m.mesh = SphereMesh.new()
		m.mesh.radius = [0.013, 0.011, 0.011, 0.02, 0.02][k]
		m.mesh.height = m.mesh.radius * [2.6, 1.6, 1.6, 2.4, 2.4][k]
		m.position = [Vector3(0, -0.012, 0.097), Vector3(0.03, 0.018, 0.08), Vector3(-0.03, 0.018, 0.08), Vector3(0.076, -0.005, -0.005), Vector3(-0.076, -0.005, -0.005)][k]
		m.material_override = _mat([SKIN, Color(0.08, 0.06, 0.05), Color(0.08, 0.06, 0.05), SKIN, SKIN][k])
		if k > 2:
			m.scale = Vector3(0.4, 1, 1)
		head.add_child(m)
	root.add_child(head)
	return head


func _where(part := 0) -> Array[AABB]:
	if style == "beard":
		return [AABB(Vector3(-1, -1, 0.012), Vector3(2, 0.942, 1)), AABB(Vector3(-0.03, -0.047, 0.03), Vector3(0.06, 0.019, 1)), AABB(Vector3(-1, -0.06, 0.0), Vector3(0.94, 0.05, 0.045)), AABB(Vector3(0.06, -0.06, 0.0), Vector3(1, 0.05, 0.045))]
	if style == "pigtails":
		var from := 0.0 if part == 0 else -1.0
		return [AABB(Vector3(from, 0.055, -1), Vector3(1, 1, 2)), AABB(Vector3(from, -0.05, -1), Vector3(1, 2, 0.995))]
	return [AABB(Vector3(-1, 0.055, -1), Vector3(2, 1, 2)), AABB(Vector3(-1, -0.05, -1), Vector3(2, 2, 0.995))]


# ------------------------------------------------------------------------------------------------------------------ the plugin

func _ours(head: Node3D) -> void:
	var z: Array = STYLES[style]
	for part in 2 if style == "pigtails" else 1:
		var h: Node = load(A + "strands.gd").new()
		h.length = z[0]
		h.curl = z[1]
		h.curl_turns = z[2]
		h.strands = z[3]
		h.hairs_each = z[4]
		h.lie = z[5]
		h.stiffness = z[6]
		h.points_each = z[7]
		h.uneven = 0.12
		h.only_boxes = _where(part)
		h.half_width = 0.00035
		h.shadows = true
		h.touch_body = z[0] > 0.1
		h.radius = 0.003
		h.frizz = {"curly": 0.004, "afro": 0.004, "wavy": 0.003, "beard": 0.003}.get(style, 0.0015)
		h.lock_width = Vector2(0.009, 0.004) if z[0] > 0.1 else Vector2(0.004, 0.003)
		h.seed_ = 1 + part
		if z[0] > 0.2 and not style in ["tail", "pigtails"]:
			h.comb = Vector3(0, -0.5, -0.9)
			h.parting = Vector3(0.8, 0, 0)
		if style == "short":
			h.comb = Vector3(0, -0.5, 0.6)
		if style in ["tail", "pigtails"]:
			h.tied = true
			h.tie_at = BAND if style == "tail" else TAILS[part]
			h.tie_radius = 0.012
			h.lock_width = Vector2(0.007, 0.006)
			_band(head, h.tie_at)
		var skin := SKIN.srgb_to_linear()
		var c := HAIR.srgb_to_linear()
		h.root_tint = Color(c.r / skin.r, c.g / skin.g, c.b / skin.b)
		h.tip_tint = h.root_tint * 1.35
		if fluid == "wind":
			h.wind = Vector3(-5, 0, 1.5)
		head.get_node("Skull").add_child(h)
		ours.append(h)


func _band(head: Node3D, at: Vector3) -> void:
	var m := MeshInstance3D.new()
	m.mesh = TorusMesh.new()
	m.mesh.inner_radius = 0.012
	m.mesh.outer_radius = 0.02
	m.material_override = _mat(Color(0.7, 0.12, 0.15))
	m.position = at
	m.quaternion = Quaternion(Vector3.UP, at.normalized())
	head.add_child(m)


# --------------------------------------------------------------------------------------------------------------------- Godot's own

## Several layers of cards, each on a chain of bones. Tied hair is flat cards on the skull that do not move, and a tail that does.
func _godot(head: Node3D) -> void:
	var z: Array = STYLES[style]
	var joints: int = z[10]
	var sk := Skeleton3D.new()
	head.add_child(sk)
	sk.add_bone("head")
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = PackedVector3Array()
	arrays[Mesh.ARRAY_NORMAL] = PackedVector3Array()
	arrays[Mesh.ARRAY_TANGENT] = PackedFloat32Array()
	arrays[Mesh.ARRAY_TEX_UV] = PackedVector2Array()
	arrays[Mesh.ARRAY_BONES] = PackedInt32Array()
	arrays[Mesh.ARRAY_WEIGHTS] = PackedFloat32Array()
	arrays[Mesh.ARRAY_INDEX] = PackedInt32Array()
	var chains := []
	var ties := [BAND] if style == "tail" else TAILS if style == "pigtails" else []
	var wide: float = {"long": 0.022, "wavy": 0.022, "curly": 0.02, "tail": 0.024, "pigtails": 0.02}.get(style, 0.012)
	for layer in z[9]:
		var roots := _roots(z[8] if ties.is_empty() else 110, layer)
		for at: Vector3 in roots:
			var n := (at / HEAD / HEAD).normalized()
			if ties.is_empty():
				chains.append(_card(sk, arrays, _fall(at, n, z[0] * (1.0 - 0.08 * layer), joints, layer), n, wide, z[1] * 1.3, z[2], false))
			else:
				var tie: Vector3 = ties[0] if ties.size() == 1 or at.x > 0 else ties[1]
				var line := PackedVector3Array()
				for k in 7:
					var d := (at / HEAD).normalized().slerp((tie / HEAD).normalized(), k / 6.0) * HEAD
					line.append(d * (1.03 + 0.02 * layer) if k < 6 else tie)
				_card(sk, arrays, line, n, wide * 1.4, 0.0, 0.0, true)
		for t in ties.size():
			for c in z[8]:
				var turn: float = TAU * (c + 0.5 * layer) / z[8]
				var out: Vector3 = ties[t].normalized()
				var across := Vector3(cos(turn), sin(turn), 0) if absf(out.z) > 0.6 else Vector3(0, sin(turn), cos(turn))
				var line := PackedVector3Array()
				var p: Vector3 = ties[t] + across * (0.004 + 0.006 * layer)
				var way := (out + across * 0.25).normalized()
				for k in joints:
					line.append(p)
					p += way * (z[0] - 0.12) / (joints - 1)
					way = (way + Vector3.DOWN * 0.8).normalized()
				chains.append(_card(sk, arrays, line, across, wide, z[1] * 1.3, z[2], false))
	for t in ties:
		_band(head, t)
	var m := MeshInstance3D.new()
	m.mesh = ArrayMesh.new()
	m.mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var look := StandardMaterial3D.new()
	look.cull_mode = BaseMaterial3D.CULL_DISABLED
	look.albedo_texture = _strands_drawn(style in ["wavy", "curly", "afro", "beard"])
	look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	look.alpha_scissor_threshold = 0.35
	look.alpha_antialiasing_mode = BaseMaterial3D.ALPHA_ANTIALIASING_ALPHA_TO_COVERAGE
	look.roughness = 0.5
	look.metallic_specular = 0.25
	look.anisotropy_enabled = true
	look.anisotropy = 0.8
	m.material_override = look
	sk.add_child(m)
	m.skin = sk.create_skin_from_rest_transforms()
	m.skeleton = NodePath("..")
	var sim := SpringBoneSimulator3D.new()
	sk.add_child(sim)
	for k in 5:                                 # an egg out of three balls, neck and shoulders
		var s: SpringBoneCollision3D = SpringBoneCollisionSphere3D.new() if k < 3 else SpringBoneCollisionCapsule3D.new()
		s.radius = [0.08, 0.076, 0.076, 0.045, 0.065][k]
		if k > 2:
			s.height = [0.2, 0.36][k - 3]
		sim.add_child(s)
		if k < 3:
			s.bone_name = "head"
			s.position_offset = [Vector3(0, 0.03, -0.012), Vector3(0, 0.0, 0.015), Vector3(0, -0.035, 0.01)][k]
		else:
			s.top_level = true
			s.global_transform = Transform3D(Basis(Vector3.BACK, [0.0, PI / 2][k - 3]), Vector3(head.position.x, [1.40, 1.27][k - 3], [-0.012, -0.02][k - 3]))
	var drag: float = {"air": 0.12, "wind": 0.12, "wet": 0.25, "water": 0.85, "honey": 0.97}[fluid]
	var pull: float = {"air": 1.0, "wind": 1.0, "wet": 1.6, "water": 0.06, "honey": 0.0}[fluid]
	if fluid == "wind":
		sim.external_force = Vector3(-1.2, 0, 0.36)
	sim.setting_count = chains.size()
	for c in chains.size():
		sim.set_root_bone_name(c, "b%d" % chains[c][0])
		sim.set_end_bone_name(c, "b%d" % chains[c][1])
		sim.set_enable_all_child_collisions(c, true)
		sim.set_radius(c, 0.006)
		sim.set_stiffness(c, z[11])
		sim.set_drag(c, drag)
		sim.set_gravity(c, pull)
	sim.modification_processed.connect(func() -> void:      # the skeleton takes the bones back after drawing
		tips_godot.clear()
		bones_godot.clear()
		for c in chains:
			for b in range(c[0], c[1] + 1):
				bones_godot.append(sk.global_transform * sk.get_bone_global_pose(b).origin)
			tips_godot.append(bones_godot[-1]))


func _roots(many: int, layer: int) -> PackedVector3Array:
	var out := PackedVector3Array()
	var where := _where(0)
	if style == "pigtails":
		where.append_array(_where(1))
	var all := many * (3 if style != "beard" else 7)
	for c in all:
		var y := 1.0 - 2.0 * (c + 0.5) / all
		var turn := c * 2.39996 + layer * 0.9
		var at := Vector3(cos(turn) * sqrt(1 - y * y), y, sin(turn) * sqrt(1 - y * y)) * HEAD
		if where.any(func(a: AABB) -> bool: return a.has_point(at)):
			out.append(at)
	return out


## How a card hangs before anything moves: off the skin, over the skull and down.
func _fall(at: Vector3, n: Vector3, long: float, joints: int, layer: int) -> PackedVector3Array:
	var line := PackedVector3Array()
	var p := at
	var down := {"short": Vector3(0, -0.6, 0.75), "afro": n}.get(style, Vector3.DOWN) as Vector3
	var first := Vector3(0.8 * signf(at.x), -0.5, -0.9).normalized() if long > 0.2 else down      # parted and combed back
	for k in joints:
		line.append(p)
		var to := first.lerp(down, minf(1.0, 0.3 * k))
		if (p / HEAD).length() < 1.2:              # along the skin, not through it
			to -= n * minf(0.0, to.dot(n))
		var way := n.lerp(to, minf(1.0, 0.6 + 0.35 * k) if style != "afro" else 0.0)
		p += way.normalized() * long / (joints - 1)
		var l := (p / HEAD).length()
		if l < 1.05 + 0.04 * layer:
			p *= (1.05 + 0.04 * layer) / l
		n = (p / HEAD / HEAD).normalized()
	return line


func _card(sk: Skeleton3D, arrays: Array, line: PackedVector3Array, n: Vector3, wide: float, curl: float, turns: float, still: bool) -> Array:
	var first := sk.get_bone_count()
	var parent := 0
	var from := Vector3.ZERO
	for p in line if not still else PackedVector3Array():
		var b := sk.add_bone("b%d" % sk.get_bone_count())
		sk.set_bone_parent(b, parent)
		sk.set_bone_rest(b, Transform3D(Basis(), p - from))
		sk.reset_bone_pose(b)
		parent = b
		from = p
	var parts := (line.size() - 1) * (4 if curl > 0.0 else 1)
	var begin: int = arrays[Mesh.ARRAY_VERTEX].size()
	var phase := sk.get_bone_count() * 1.7
	for j in parts + 1:
		var u := j / float(parts)
		var t := u * (line.size() - 1)
		var k := mini(int(t), line.size() - 2)
		var p := line[k].lerp(line[k + 1], t - k)
		var along := (line[k + 1] - line[k]).normalized()
		var across := along.cross(n)
		across = across.normalized() if across.length() > 0.05 else along.cross(Vector3.RIGHT).normalized()
		var up := across.cross(along)
		if curl > 0.0:
			var a := phase + TAU * turns * u
			p += (across * cos(a) + up * sin(a)) * curl * minf(1.0, u * 4.0)
		for s in 2:
			arrays[Mesh.ARRAY_VERTEX].append(p + across * wide * (0.5 if s else -0.5) * (1.0 - 0.35 * u))
			arrays[Mesh.ARRAY_NORMAL].append((up * signf(up.dot(n) + 0.001) + n * 0.6).normalized())
			arrays[Mesh.ARRAY_TANGENT].append_array([along.x, along.y, along.z, 1.0])
			arrays[Mesh.ARRAY_TEX_UV].append(Vector2(s, u))
			arrays[Mesh.ARRAY_BONES].append_array([0, 0, 0, 0] if still else [first + k, first + k + 1, 0, 0])
			arrays[Mesh.ARRAY_WEIGHTS].append_array([1.0, 0.0, 0.0, 0.0] if still else [1.0 - (t - k), t - k, 0.0, 0.0])
		if j < parts:
			var v := begin + j * 2
			arrays[Mesh.ARRAY_INDEX].append_array([v, v + 2, v + 1, v + 1, v + 2, v + 3])       # clockwise from outside
	return [first, sk.get_bone_count() - 1]


func _strands_drawn(waves: bool) -> ImageTexture:
	var dice := RandomNumberGenerator.new()
	dice.seed = 1
	var i := Image.create(128, 256, true, Image.FORMAT_RGBA8)
	i.fill(Color(HAIR.r, HAIR.g, HAIR.b, 0))
	for s in 60:
		var x := dice.randf_range(6, 121)
		var shade := dice.randf_range(0.6, 1.3)
		var phase := dice.randf() * TAU
		for y in dice.randi_range(190, 256):
			var u := y / 256.0
			var at := x + (sin(phase + u * 20.0) * 5.0 if waves else sin(phase + u * 4.0) * 1.5)
			for w in 2:
				i.set_pixel(clampi(int(at) + w, 0, 127), y, Color(HAIR.r * shade * (0.7 + 0.5 * u), HAIR.g * shade * (0.7 + 0.5 * u), HAIR.b * shade * (0.7 + 0.5 * u), 1))
	i.generate_mipmaps()
	return ImageTexture.create_from_image(i)
