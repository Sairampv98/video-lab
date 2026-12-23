extends "soft_node.gd"
## Strands of hair, fur tufts, grass or a fringe, grown from the surface of another mesh and drawn as thin ribbons that
## face the camera. Give it a material (material_override) with cull_mode "disabled".

@warning_ignore_start("integer_division")      # meant: counts and indices

## The mesh the strands grow from, also one with a skeleton, and the node they are held by. Without the second, they are held
## by the place on the mesh where they grow.
@export var grow_on: NodePath
@export var held_by: NodePath
## Where they grow, as boxes in the coordinates of `grow_on` (with a skeleton, in its rest pose). Without any: everywhere.
@export var parts: Array[AABB] = []
@export var strands := 400
## Points per strand. More bend more softly.
@export var points_each := 16
@export var length := 0.3
## Half the width of a strand at its root, in metres.
@export var half_width := 0.0025
## 0 stands straight out from the surface, 1 hangs straight down before anything moves.
@export_range(0.0, 1.0) var hang := 0.7
## Combs it: the way it lies, in the coordinates of `grow_on`. Strands lie against the surface and are held there until they are
## past the middle of `parts`, so hair combed back does not fall over the face. It needs `held_by`.
@export var comb := Vector3.ZERO
## How hard a strand is to stretch. Below 400 it gets visibly longer when the head moves.
@export var stretch := 400.0
## How hard a strand is to bend. 0.018 is soft hair.
@export var bend := 0.018
@export var wind_drag := 0.22
@export var seed_ := 1

const MOST := 1.05                 # a strand's piece never gets longer than this times its length
var limited := 0                   # how often that had to be enforced
var _before := PackedFloat32Array()


func _build() -> Dictionary:
	var ground := get_node_or_null(grow_on) as MeshInstance3D
	if ground == null or ground.mesh == null:
		error = "grow_on is not a MeshInstance3D with a mesh"
		return {}
	var surface := Surface.new(ground)
	var at := surface.now()
	var areas := PackedFloat32Array()
	var tris := []
	var total := 0.0
	for t in surface.tris.size() / 3:
		var i := [surface.tris[t * 3], surface.tris[t * 3 + 1], surface.tris[t * 3 + 2]]
		var middle := (surface.points[i[0]] + surface.points[i[1]] + surface.points[i[2]]) / 3.0
		if parts.is_empty() or parts.any(func(box: AABB) -> bool: return box.has_point(middle)):
			total += 0.5 * (at[i[1]] - at[i[0]]).cross(at[i[2]] - at[i[0]]).length()
			areas.append(total)
			tris.append(i)
	if tris.is_empty():
		error = "no triangle of grow_on is inside `parts`"
		return {}
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_
	var points := PackedVector3Array()
	var follow: Node3D = get_node_or_null(held_by) if held_by != NodePath() else ground
	var moves := held_by == NodePath() and (surface.skinned or ground.get_blend_shape_count() > 0)
	var step := length / (points_each - 1)
	var around := _capsules()
	var combed := comb != Vector3.ZERO and held_by != NodePath()
	var way := (Surface.place(ground).basis * comb).normalized()
	if surface.skinned and combed:         # turned as the node that holds it has turned since the rest pose
		var bone := follow as BoneAttachment3D
		if bone != null:
			var sk := bone.get_parent() as Skeleton3D
			way = (Surface.place(bone).basis * sk.get_bone_global_rest(sk.find_bone(bone.bone_name)).basis.inverse() * comb).normalized()
	var middles := PackedVector3Array()
	var normals := PackedVector3Array()
	var centre := Vector3.ZERO
	if combed:
		for three: Array in tris:
			middles.append((at[three[0]] + at[three[1]] + at[three[2]]) / 3.0)
			normals.append((at[three[2]] - at[three[0]]).cross(at[three[1]] - at[three[0]]).normalized())
			centre += middles[-1] / tris.size()
	var held := {}
	_hold.clear()
	_on_hold.clear()
	_on = surface if moves else null
	for s in strands:
		var three: Array = tris[mini(areas.bsearch(rng.randf() * total), tris.size() - 1)]
		var c := [at[three[0]], at[three[1]], at[three[2]]]
		var u := sqrt(rng.randf())
		var v := rng.randf()
		var share := Vector3(1.0 - u, u * (1.0 - v), u * v)
		var root: Vector3 = c[0] * share.x + c[1] * share.y + c[2] * share.z
		var out: Vector3 = (c[2] - c[0]).cross(c[1] - c[0]).normalized()
		var p := root + out * 0.002
		var long := step * rng.randf_range(0.85, 1.0)
		if moves:
			_hold_on(points.size(), three, share, 0.002)
		else:
			_hold_by(points.size(), follow, p)
		var lies := combed
		for k in points_each:
			if lies and k > 0:
				held[points.size()] = true
				_hold_by(points.size(), follow, p)
			points.append(p)
			lies = lies and (k < 2 or (p - centre).dot(way) < 0.0) and k < points_each - 4
			if lies:
				var near := 0
				var best := INF
				for m in middles.size():
					var far := p.distance_squared_to(middles[m])
					if far < best:
						best = far
						near = m
				var up := normals[near]
				p += (way - up * way.dot(up)).normalized() * long
				p += up * maxf(0.0, 0.003 - (p - middles[near]).dot(up))
				continue
			var to := p + (way if combed else out).lerp(Vector3.DOWN, hang * minf(1.0, (k + 1) / 4.0)).normalized() * long
			for again in 3:            # around the head, not through it
				to = p + (_outside(to, around) - p).normalized() * long
			p = to
	_params = {"mu": 24.0, "ka": 36.0, "sdf_k": 7000.0, "contact_r": 0.011, "self_contact": false, "rod_drag": wind_drag}
	_to_world()
	return Builder.strands(points, points_each, 0.0018, stretch, bend, held)


func _restarted() -> void:
	_before = _data.positions


## The nearest place that is not inside a collider.
func _outside(p: Vector3, rows: PackedFloat32Array) -> Vector3:
	for i in range(0, rows.size(), 12):
		var a := Vector3(rows[i], rows[i + 1], rows[i + 2])
		var b := Vector3(rows[i + 4], rows[i + 5], rows[i + 6])
		var q := Geometry3D.get_closest_point_to_segment(p, a, b) if a != b else a
		var room := rows[i + 3] + 0.004
		if p.distance_to(q) < room:
			p = q + (p - q).normalized() * room
	return p


## On stiff strands the network's step size keeps growing from frame to frame, until after a second the hair stands on
## end (500 strands, seen at 24 frames a second). So it starts afresh with every frame.
func _step_frame() -> void:
	_solver.forget()
	super()


## The network sizes its step by all points together, so one strand that runs away disturbs all the others. From root to
## tip, no piece may get longer than MOST; what is moved gets the speed that belongs to the way it really went.
func _after_step(dt: float) -> void:
	var x := _solver.positions()
	var rest: PackedFloat32Array = _data.rod_seg_meta
	var v := PackedFloat32Array()
	var s := 0
	for i in range(1, _of_its_own()):
		if i % points_each == 0:
			continue
		var a := Vector3(x[i * 4 - 4], x[i * 4 - 3], x[i * 4 - 2])
		var d := Vector3(x[i * 4], x[i * 4 + 1], x[i * 4 + 2]) - a
		var most := rest[s * 4] * MOST
		s += 1
		var l := d.length()
		if l <= most:
			continue
		if v.is_empty():
			v = _solver.read("vel")
		limited += 1
		var p := a + (d * (most / l) if is_finite(l) else Vector3(0, -most, 0))
		for k in 3:
			x[i * 4 + k] = p[k]
			v[i * 4 + k] = (p[k] - _before[i * 4 + k]) / dt
	if not v.is_empty():
		_solver.move(x, v)
	_before = x


func _show() -> void:
	var camera := get_viewport().get_camera_3d()
	var got := _solver.ribbons(camera.global_position if camera != null else Vector3(0, 1.6, 100), half_width)
	var count: int = strands * points_each * 2
	var v := PackedVector3Array()
	var nrm := PackedVector3Array()
	var uv := PackedVector2Array()
	var index := PackedInt32Array()
	v.resize(count)
	nrm.resize(count)
	uv.resize(count)
	for i in count:
		v[i] = Vector3(got[0][i * 4], got[0][i * 4 + 1], got[0][i * 4 + 2])
		nrm[i] = Vector3(got[1][i * 4], got[1][i * 4 + 1], got[1][i * 4 + 2])
		uv[i] = Vector2(i & 1, (i / 2 % points_each) / float(points_each - 1))      # along the strand from root to tip
	for i in count / 2 - 1:
		if i % points_each < points_each - 1:
			index.append_array([i * 2, i * 2 + 2, i * 2 + 3, i * 2, i * 2 + 3, i * 2 + 1])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = v
	arrays[Mesh.ARRAY_NORMAL] = nrm
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_INDEX] = index
	var drawn := ArrayMesh.new()
	drawn.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	mesh = drawn
