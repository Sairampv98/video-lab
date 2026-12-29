@tool
class_name FastBreakable3D
extends RigidBody3D
## Something that breaks: glass, wood, stone. Give it a convex mesh (a box, a cylinder, a pane). When the scene starts it is cut
## into pieces once, on the CPU; until a blow is too hard for the bonds between them it stays one body and costs no more than any
## other. What comes off are plain rigid bodies of Godot's own physics. `freeze` it to make a wall that only loses pieces.

const Parts := preload("res://addons/godot_tinynedo/fast/parts.gd")

signal broke(pieces: int)

enum Kind { STONE, GLASS, WOOD }

@export var mesh: Mesh: set = _again
@export var material: Material
## Of the new faces. Empty: `material`.
@export var inside: Material
@export var kind := Kind.STONE
@export_range(2, 200, 1) var pieces := 24
## What a bond takes, in N s for each square metre of the face two pieces share. Glass 150, brick 800, wood 2500.
@export_range(1.0, 100000.0, 1.0, "or_greater", "exp") var strength := 800.0
## How far a blow is felt, in metres.
@export_range(0.01, 5.0, 0.01, "or_greater") var reach := 0.35
@export var random_seed := 1
## Seconds until loose pieces go. 0: they stay.
@export_range(0.0, 120.0, 0.1) var clean_up := 0.0
## Frozen only: pieces that touch the lowest part of it hold on to the ground, the rest falls when nothing holds it.
@export var stands_on_ground := true
## The pieces cast shadows. Off (SAI, 29 December): they cast none, from any light. A lamp's shadow is drawn again in every frame
## in which something near it moves, so falling pieces beside a campfire cost a shadow drawing each frame: about 90 of the 247
## draw calls of `all` (cloud batch 63). On: as before.
@export var piece_shadows := true: set = _shadows

var parts := []                                # of each piece: {points, faces, middle, volume, bonds: {other: area}, shape, look}
var _whole := 0.0                              # volume of all
var _speed := Vector3.ZERO                     # before the blow
var _turn := Vector3.ZERO
var _hits := []


func _again(m: Mesh) -> void:
	mesh = m
	update_gizmos()


func _shadows(on: bool) -> void:
	piece_shadows = on
	for p in parts:
		if p.get("look") is MeshInstance3D and is_instance_valid(p.look):
			p.look.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if on else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _ready() -> void:
	if mesh == null or has_meta("replayed"):
		return
	if Engine.is_editor_hint():
		var look := MeshInstance3D.new()
		look.mesh = mesh
		look.material_override = material
		add_child(look, false, Node.INTERNAL_MODE_BACK)
		return
	if parts.is_empty():
		parts = cut(mesh, _seeds())
		for p in parts:
			_whole += p.volume
	_show()
	contact_monitor = true
	max_contacts_reported = 8


## Where the pieces have their middle: evenly for stone, along the longest side for wood, denser at the middle for glass.
func _seeds() -> PackedVector3Array:
	var dice := RandomNumberGenerator.new()
	dice.seed = random_seed
	var box := mesh.get_aabb()
	var out := PackedVector3Array()
	var long := box.size.max_axis_index()
	for i in pieces:
		var at := Vector3(dice.randf(), dice.randf(), dice.randf())
		if kind == Kind.WOOD:
			at[long] = 0.5 + (at[long] - 0.5) * 0.35
		elif kind == Kind.GLASS:
			at = Vector3.ONE * 0.5 + (at - Vector3.ONE * 0.5) * pow(dice.randf(), 0.5)
		out.append(box.position + at * box.size)
	return out


## Cuts the convex hull of a mesh into the parts that are nearest to each seed (Voronoi). Together they fill it.
static func cut(from: Mesh, seeds: PackedVector3Array) -> Array:
	var hull: ConvexPolygonShape3D = from.create_convex_shape(true, false)
	var planes: Array[Plane] = Parts.hull(hull.points)
	var box := from.get_aabb().grow(0.01 * from.get_aabb().size.length())
	var whole := []                            # [who is behind this face: -1 the outside, its corners in order]
	for axis in 3:
		for side in 2:
			var c := PackedVector3Array()
			for k in 4:
				var p := box.position
				p[axis] += box.size[axis] * side
				p[(axis + 1) % 3] += box.size[(axis + 1) % 3] * float(k == 1 or k == 2)
				p[(axis + 2) % 3] += box.size[(axis + 2) % 3] * float(k >= 2)
				c.append(p)
			if side == 0:
				c.reverse()
			whole.append([-1, c])
	for p: Plane in planes:
		whole = _less(whole, p, -1)
	var out := []
	var new_index := {}
	for i in seeds.size():
		var faces := whole
		var order := range(seeds.size())
		order.sort_custom(func(a: int, b: int) -> bool: return seeds[a].distance_squared_to(seeds[i]) < seeds[b].distance_squared_to(seeds[i]))
		var far := INF
		for j: int in order:
			var d := seeds[i].distance_to(seeds[j])
			if j == i or d < 1.0e-6:
				continue
			if d > 2.0 * far:
				break
			faces = _less(faces, Plane((seeds[j] - seeds[i]) / d, 0.5 * (seeds[i] + seeds[j])), j)
			if faces.is_empty():
				break
			far = 0.0
			for f in faces:
				for c: Vector3 in f[1]:
					far = maxf(far, c.distance_to(seeds[i]))
		var one := {"faces": faces, "points": PackedVector3Array(), "volume": 0.0, "middle": Vector3.ZERO, "bonds": {}}
		for f in faces:
			var c: PackedVector3Array = f[1]
			one.points.append_array(c)
			var area := 0.0
			for k in range(1, c.size() - 1):
				var v := (c[0] - seeds[i]).dot((c[k] - seeds[i]).cross(c[k + 1] - seeds[i])) / 6.0
				one.volume += v
				one.middle += v * 0.25 * (seeds[i] + c[0] + c[k] + c[k + 1])
				area += 0.5 * (c[k] - c[0]).cross(c[k + 1] - c[0]).length()
			if f[0] >= 0:
				one.bonds[f[0]] = area
		if absf(one.volume) < 1.0e-9:
			continue
		one.middle /= one.volume
		one.volume = absf(one.volume)
		new_index[i] = out.size()
		out.append(one)
	for one in out:
		var bonds := {}
		for j in one.bonds:
			if new_index.has(j) and out[new_index[j]].bonds.size() > 0:
				bonds[new_index[j]] = one.bonds[j]
		one.new_bonds = bonds
	for one in out:
		one.bonds = one.new_bonds
		one.erase("new_bonds")
	return out


## What is left of a convex body behind a plane. The new face belongs to `who`.
static func _less(faces: Array, p: Plane, who: int) -> Array:
	var out := []
	var rim := PackedVector3Array()
	var eps := 1.0e-6
	for f in faces:
		var c: PackedVector3Array = f[1]
		var left := PackedVector3Array()
		for k in c.size():
			var a := c[k]
			var b := c[(k + 1) % c.size()]
			var da := p.distance_to(a)
			var db := p.distance_to(b)
			if da <= eps:
				left.append(a)
				if da >= -eps:
					rim.append(a)
			if (da < -eps and db > eps) or (da > eps and db < -eps):
				var x := a.lerp(b, da / (da - db))
				left.append(x)
				rim.append(x)
		if left.size() >= 3:
			out.append([f[0], left])
	var same := PackedVector3Array()
	for r in rim:
		var known := false
		for s in same:
			known = known or s.distance_squared_to(r) < 1.0e-10
		if not known:
			same.append(r)
	if out.is_empty() or same.size() < 3:
		return out
	for f in out:                              # it only touched a face that is there already
		if (f[1][1] - f[1][0]).cross(f[1][2] - f[1][0]).normalized().dot(p.normal) > 0.99999 and absf(p.distance_to(f[1][0])) < 1.0e-5:
			return out
	var mid := Vector3.ZERO
	for s in same:
		mid += s / same.size()
	var x := (same[0] - mid).normalized()
	var y := p.normal.cross(x)
	var sorted := Array(same)
	sorted.sort_custom(func(a: Vector3, b: Vector3) -> bool: return atan2((a - mid).dot(y), (a - mid).dot(x)) < atan2((b - mid).dot(y), (b - mid).dot(x)))
	out.append([who, PackedVector3Array(sorted)])
	return out


func _show() -> void:
	for p in parts:
		if not p.has("mesh"):
			var m := ArrayMesh.new()
			for inner in 2:
				var st := SurfaceTool.new()
				st.begin(Mesh.PRIMITIVE_TRIANGLES)
				var any := false
				for f in p.faces:
					if int(f[0] >= 0) != inner:
						continue
					any = true
					var c: PackedVector3Array = f[1]
					var n := (c[1] - c[0]).cross(c[2] - c[0]).normalized()
					var u := n.cross(Vector3.UP if absf(n.y) < 0.9 else Vector3.RIGHT).normalized()
					for k in range(1, c.size() - 1):
						for q: Vector3 in [c[0], c[k + 1], c[k]]:     # Godot's front is clockwise
							st.set_normal(n)
							st.set_uv(Vector2(q.dot(u), q.dot(n.cross(u))))
							st.add_vertex(q)
				if any:
					st.commit(m)
					m.surface_set_material(m.get_surface_count() - 1, inside if inner == 1 and inside != null else material)
			p.mesh = m
			p.hull = ConvexPolygonShape3D.new()
			p.hull.points = p.points
		p.look = MeshInstance3D.new()
		p.look.mesh = p.mesh
		p.look.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if piece_shadows else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(p.look, false, Node.INTERNAL_MODE_BACK)
		p.shape = CollisionShape3D.new()
		p.shape.shape = p.hull
		add_child(p.shape, false, Node.INTERNAL_MODE_BACK)


func _integrate_forces(state: PhysicsDirectBodyState3D) -> void:
	# GodotPhysics3D gives no impulse: then it is what the body lost of its speed, shared by its contacts
	var lost := (_speed + state.total_gravity * state.step - state.linear_velocity).length() / maxf(state.inverse_mass, 1.0e-6) / maxi(1, state.get_contact_count())
	for k in state.get_contact_count():
		var push := state.get_contact_impulse(k).length()
		if push == 0.0:
			push = lost
		if push > 0.0:
			_hits.append([state.get_contact_local_position(k), push])
	if not _hits.is_empty():
		_break.call_deferred()
	else:
		_speed = state.linear_velocity
		_turn = state.angular_velocity


## A frozen body is not told of contacts, but its state has them, and keeps the old ones until the list is made anew. With
## GodotPhysics3D they come without an impulse, so the blow is worked out from what the other body weighs and how fast it came.
func _physics_process(_dt: float) -> void:
	if not freeze or Engine.is_editor_hint() or parts.is_empty():
		return
	var state := PhysicsServer3D.body_get_direct_state(get_rid())
	if state == null or state.get_contact_count() == 0:
		return
	var seen := {}
	for k in state.get_contact_count():
		var rid := state.get_contact_collider(k)
		var other := PhysicsServer3D.body_get_direct_state(rid) if rid.is_valid() else null
		if other == null or other.inverse_mass <= 0.0 or seen.has(rid) or PhysicsServer3D.body_get_mode(rid) < PhysicsServer3D.BODY_MODE_RIGID:
			continue
		seen[rid] = true
		var came := state.get_contact_collider_velocity_at_position(k)
		var push := absf(came.dot(state.get_contact_local_normal(k))) / other.inverse_mass
		_hits.append([state.get_contact_collider_position(k), push, null, rid, came, 0.0])
	PhysicsServer3D.body_set_max_contacts_reported(get_rid(), 0)
	PhysicsServer3D.body_set_max_contacts_reported(get_rid(), max_contacts_reported)
	if not _hits.is_empty():
		_break()


## A blow at `at` (in the world) of `push` N s: a bullet, a hammer, an explosion.
func hit(at: Vector3, push: Vector3) -> void:
	_hits.append([at, push.length(), push])
	_break()


func _break() -> void:
	var hits := _hits
	_hits = []
	var broken := false
	for h in hits:
		var at := to_local(h[0])
		for i in parts.size():
			for j: int in parts[i].bonds.keys():
				if j < i:
					continue
				var there: Vector3 = 0.5 * (parts[i].middle + parts[j].middle)
				var felt: float = h[1] * maxf(0.0, 1.0 - there.distance_to(at) / reach)
				if felt > strength * parts[i].bonds[j]:
					if h.size() > 5:
						h[5] = maxf(h[5], strength * parts[i].bonds[j])    # a crack runs on by itself
					parts[i].bonds.erase(j)
					parts[j].bonds.erase(i)
					broken = true
	if broken:
		_part(hits)


## Every group of pieces that still hold together is a body of its own. This one keeps the largest, or what stands on the ground.
func _part(hits: Array) -> void:
	var group := PackedInt32Array()
	group.resize(parts.size())
	group.fill(-1)
	var groups := []
	for i in parts.size():
		if group[i] >= 0:
			continue
		var now := [i]
		group[i] = groups.size()
		var k := 0
		while k < now.size():
			for j: int in parts[now[k]].bonds:
				if group[j] < 0:
					group[j] = groups.size()
					now.append(j)
			k += 1
		groups.append(now)
	if groups.size() < 2:
		return
	var low := INF
	for p in parts:
		for q: Vector3 in p.points:
			low = minf(low, q.y)
	var keep := []
	var best := 0.0
	var largest := 0
	for g in groups.size():
		var volume := 0.0
		var holds := false
		for i: int in groups[g]:
			volume += parts[i].volume
			for q: Vector3 in parts[i].points:
				holds = holds or q.y < low + 0.01
		if volume > best:
			best = volume
			largest = g
		if freeze and stands_on_ground and holds:
			keep.append(g)
	if not (freeze and stands_on_ground):
		keep = [largest]
	var heavy := mass / _whole if _whole > 0.0 else 1.0
	var speed := _speed if not freeze else Vector3.ZERO
	var turn := _turn if not freeze else Vector3.ZERO
	var about := to_global(center_of_mass)
	var on := []                               # what hit a frozen one goes on together with what it broke loose: [where, speed]
	for h in hits:
		if h.size() < 6 or h[5] <= 0.0:
			continue
		var with := 0.0
		for i in parts.size():
			if not group[i] in keep:
				with += heavy * parts[i].volume * maxf(0.0, 1.0 - parts[i].middle.distance_to(to_local(h[0])) / reach)
		var other := PhysicsServer3D.body_get_direct_state(h[3])
		if with <= 0.0 or other == null:
			continue
		var kilos := 1.0 / other.inverse_mass
		var after: Vector3 = h[4] * maxf(0.0, 1.0 - h[5] / maxf(h[1], 1.0e-6)) * kilos / (kilos + with)
		other.linear_velocity = after
		on.append([h[0], after])
	for g in groups.size():
		if g in keep:
			continue
		var more: bool = groups[g].size() > 1  # it can break again
		var b: RigidBody3D = (get_script() as GDScript).new() if more else RigidBody3D.new()
		var middle := Vector3.ZERO
		var volume := 0.0
		for i: int in groups[g]:
			middle += parts[i].middle * parts[i].volume
			volume += parts[i].volume
		middle /= volume
		b.mass = maxf(heavy * volume, 0.001)
		b.collision_layer = collision_layer
		b.collision_mask = collision_mask
		b.physics_material_override = physics_material_override
		b.transform = global_transform
		var new_at := {}
		for i: int in groups[g]:
			new_at[i] = new_at.size()
		for i: int in groups[g]:
			var p: Dictionary = parts[i]
			if more:
				var bonds := {}
				for j in p.bonds:
					bonds[new_at[j]] = p.bonds[j]
				b.get("parts").append({"faces": p.faces, "points": p.points, "middle": p.middle, "volume": p.volume, "bonds": bonds, "mesh": p.mesh, "hull": p.hull})
				p.look.queue_free()
				p.shape.queue_free()
			else:
				p.look.reparent(b, false)
				p.shape.reparent(b, false)
		if more:
			for what in ["mesh", "material", "inside", "strength", "reach", "clean_up", "piece_shadows"]:
				b.set(what, get(what))
			b.set("_whole", volume)
		get_parent().add_child(b)
		b.global_transform = global_transform
		b.linear_velocity = speed + turn.cross(to_global(middle) - about)
		b.angular_velocity = turn
		for h in hits:
			if h.size() == 3:                  # a blow from the code: nothing else moves the pieces
				var near := maxf(0.0, 1.0 - middle.distance_to(to_local(h[0])) / reach)
				b.apply_central_impulse(h[2] * near * volume / _whole)
		for o in on:
			b.linear_velocity += o[1] * maxf(0.0, 1.0 - middle.distance_to(to_local(o[0])) / reach)
		if clean_up > 0.0:
			get_tree().create_timer(clean_up).timeout.connect(b.queue_free)
	var left := []
	var at := {}
	for i in parts.size():
		if group[i] in keep:
			at[i] = left.size()
			left.append(parts[i])
	var volume := 0.0
	for p in left:
		var bonds := {}
		for j in p.bonds:
			bonds[at[j]] = p.bonds[j]
		p.bonds = bonds
		volume += p.volume
	parts = left
	if parts.is_empty():
		queue_free()
	else:
		mass = maxf(heavy * volume, 0.001)
		_whole = volume
		if not freeze:
			linear_velocity = speed
			angular_velocity = turn
	broke.emit(groups.size())
