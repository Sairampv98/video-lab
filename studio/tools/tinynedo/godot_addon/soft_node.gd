extends MeshInstance3D
## What cloth.gd and hair.gd share: time, held points, colliders, wind.
##
## By itself the node runs with the scene. To render a shot, set `shot_time` (in seconds) once for every frame instead, after
## everything it follows has moved; all these nodes are in the group "shot_time". The same frames give the same result:
## every frame is a whole number of equal steps, whatever the computer needs for them.

@warning_ignore_start("integer_division")      # meant: counts and indices

const Solver := preload("solver.gd")
const Builder := preload("mesh_builder.gd")
const Surface := preload("surface.gd")
const MOST_STEPS := 24
const MOST_POINTS := 40000

## Frames simulated per second. In a game that runs at 60, set 60.
@export var fps := 24
## Seconds it falls and settles before the first frame, with everything else standing still.
@export var settle_s := 0.0
@export_group("Surroundings")
@export var floor_y := 0.0
## CollisionShape3D nodes with a sphere or capsule shape, 32 at most. Put them under a BoneAttachment3D to follow a body.
@export var colliders: Array[NodePath] = []
## Meshes it collides with, as they move, also with a skeleton or blend shapes: a few thousand triangles, not a whole
## landscape. Another cloth or soft body can be one of them: this one gives way to it, not the other way round.
@export var touch: Array[NodePath] = []
@export var wind := Vector3.ZERO
## How uneven the wind is, from 0 (steady) to 1. In a steady wind a flag goes slack.
@export_range(0.0, 1.0) var gusts := 0.4
@export var friction := 0.35
@export var damping := 0.3
@export_group("Solver")
@export var iterations := 8
@export var substeps := 2
## Solver steps per frame, 0 to choose by itself. More steps lose less energy: a soft ball bounces higher.
@export var steps_per_frame := 0

var shot_time := 0.0:
	set(t):
		_driven = true
		_go_to(t)
var error := ""
var _solver: Solver
var _data := {}
var _driven := false
var _frame := -1
var _clock := 0.0
var _steps := 3                    # least solver steps per frame: about 1/72 s each, near the 1/60 s tinyNeDO is tested with
var _rows := PackedFloat32Array()  # the colliders in the frame before
var _held := PackedVector4Array()  # the held points in the frame before
var _hold := []                    # [point, the node it follows, its place in that node]
var _on: Surface                   # the skinned surface that holds points, or null
var _on_hold := []                 # [point, three points of that surface, how much of each, how far above it]
var _on_points := PackedInt32Array()
var _fixed := PackedInt32Array()   # every held point
var _touched := []                 # what it collides with: {first, from, between, share}
var _passed := 0                   # frames since the beginning, those of settle_s too
var _busy := false
var _params := {}
var _told := false


func _enter_tree() -> void:             # not _ready: the driver runs a shot's pre-roll in its own _ready
	add_to_group("shot_time")
	_steps = steps_per_frame if steps_per_frame > 0 else _own_steps()
	process_priority = 1000        # after what it follows has moved


func _process(delta: float) -> void:
	if not _driven and not Engine.is_editor_hint():
		_go_to(_clock)
		_clock += minf(delta, 1.0 / fps)      # a computer that is too slow shows it slower, it does not fall behind for good


func _exit_tree() -> void:
	if _solver != null:
		_solver.free_all()
		_solver = null


## Made by cloth.gd or hair.gd: what the solver needs, as mesh_builder.gd gives it. {} when there is nothing to do.
func _build() -> Dictionary:
	return {}


## Made by hair.gd: it starts from the beginning (again).
func _restarted() -> void:
	pass


## Made by hair.gd: what has to be put right after every step.
func _after_step(_dt: float) -> void:
	pass


## Steps per frame when nobody says how many: about 1/60 s each.
func _own_steps() -> int:
	return maxi(1, ceili(60.0 / fps))


## How many points are its own; the others are only touched.
func _of_its_own() -> int:
	return _data.get("touched_from", _solver.n)


## Made by cloth.gd or hair.gd: puts the solver's positions into the mesh that is drawn.
func _show() -> void:
	pass


func _go_to(t: float) -> void:
	if error != "" or _busy:
		return
	_busy = true                   # two that touch each other: the second one takes the first as it is
	_go(t)
	_busy = false


func _go(t: float) -> void:
	var to := roundi(t * fps)
	for path in touch:
		var other := get_node_or_null(path)
		if other != null and other.has_method("points_now"):
			if _driven:
				other.shot_time = t
			elif other._solver == null:
				other._go_to(0.0)
	if _solver == null and not _start():
		push_error("%s: %s" % [name, error])
		return
	if to < _frame:                # back in time: from the beginning again
		_solver.reset(_data.positions, _data.pinned)
		_begin()
		_show()
	if to == _frame:
		return
	while _frame < to:
		_step_frame()
		_frame += 1
	_show()


func _start() -> bool:
	_data = _build()
	if _data.is_empty():
		error = error if error != "" else "nothing to simulate"
		return false
	if not touch.is_empty() and not _add_touched():
		return false
	_fixed.clear()
	for i in _data.pinned.size():
		if _data.pinned[i] > 0.5:
			_fixed.append(i)
	_solver = Solver.new()
	error = _solver.make(_data, _data.get("ee", false))
	if error != "":
		_solver = null
		return false
	_begin()
	_show()
	return true


func _add_touched() -> bool:
	_touched.clear()
	var longest := clampf(6.0 * _data.get("edge", 0.03), 0.1, 0.4)
	for path in touch:
		var node := get_node_or_null(path)
		var from = null
		if node != null and node != self and node.has_method("points_now") and node.error == "":
			from = node
		elif node is MeshInstance3D and node.mesh != null and not node.has_method("_after_step"):
			from = Surface.new(node)
		if from == null or from.tris.is_empty():
			error = "%s in `touch` is not a mesh, a cloth or a soft body" % path
			return false
		var at: PackedVector3Array = from.points_now() if from == node else from.now()
		var cut := Builder.cut(at, from.tris, longest)
		var one := {"first": _data.positions.size() / 4, "from": from, "between": cut.between, "share": cut.share}
		_touched.append(one)
		Builder.touched(_data, _all_of(one, at), cut.tris)
		if _data.positions.size() / 4 > MOST_POINTS:
			error = "`touch` has too much in it (%d points): use simpler meshes, colliders, or floor_y for a floor" % (_data.positions.size() / 4)
			return false
	# contacts with triangles are found the way cloth finds itself
	_params["self_contact"] = true
	_params["contact_r"] = maxf(_params.get("contact_r", 0.012), 0.008)
	_params["query_radius"] = 3.0 * _params.contact_r
	return true


func _all_of(one: Dictionary, at: PackedVector3Array) -> PackedVector3Array:
	var out := at.duplicate()
	for i in one.share.size():
		var w: Vector3 = one.share[i]
		out.append(at[one.between[i * 3]] * w.x + at[one.between[i * 3 + 1]] * w.y + at[one.between[i * 3 + 2]] * w.z)
	return out


func _begin() -> void:
	_restarted()
	_frame = 0
	_passed = 0
	_rows = _capsules()
	_held = _targets()
	for i in roundi(settle_s * fps):
		_step_frame()


func _step_frame() -> void:
	var rows := _capsules()
	var held := _targets()
	var steps := _steps_for(held)
	var p := _params.merged({"dt": 1.0 / (fps * steps), "iterations": iterations, "substeps": substeps, "floor_y": floor_y,
		"friction": friction, "damping": damping}, true)
	for s in range(1, steps + 1):
		var u := s / float(steps)
		var now := rows.duplicate()
		for i in rows.size():
			var k := i % 12
			if k in [0, 1, 2, 4, 5, 6]:
				now[i] = lerpf(_rows[i], rows[i], u)
			elif k > 7 and k < 11:                 # how fast it goes, from the middle between its two ends
				now[i] = 0.5 * (rows[i - 8] + rows[i - 4] - _rows[i - 8] - _rows[i - 4]) * fps
		_solver.set_capsules(now)
		if not held.is_empty():
			var to := held.duplicate()
			for i in _fixed:
				to[i] = _held[i].lerp(held[i], u)
			_solver.set_pin_targets(to.to_byte_array())
		p["wind"] = _wind_at((_passed + u) / fps)
		_solver.step(p)
		_after_step(p.dt)
	_rows = rows
	_held = held
	_passed += 1


## Gusts that never repeat within a shot, and are the same every time.
func _wind_at(t: float) -> Vector3:
	if gusts <= 0.0 or wind == Vector3.ZERO:
		return wind
	var side := wind.cross(Vector3.UP).normalized() if absf(wind.normalized().y) < 0.9 else Vector3.RIGHT
	var strong := sin(t * 4.1) + 0.5 * sin(t * 9.7 + 1.0)
	var aside := sin(t * 7.9 + 2.0) + 0.5 * sin(t * 13.3)
	return wind * (1.0 + 0.6 * gusts * strong) + (side * aside + Vector3.UP * 0.25 * sin(t * 6.7)) * (gusts * wind.length())


## Cloth has a limit to how far it goes in a step (solver.gd, reach), so a frame in which something is fast takes more of them.
func _steps_for(held: PackedVector4Array) -> int:
	var far := Solver.reach(_params) * substeps
	if far <= 0.0:
		return _steps
	var pushed := 0.0
	for i in _fixed:
		pushed = maxf(pushed, held[i].distance_squared_to(_held[i]))
	pushed = sqrt(pushed) * fps
	var fast := maxf(pushed, _solver.fastest() + 9.81 / fps) * 1.2
	var need := ceili(fast / (far * fps))
	if not _touched.is_empty():        # what pushes it must not jump over it: a held point goes its whole way at once
		need = maxi(need, ceili(pushed / (0.6 * _params.contact_r * fps)))
	if need > MOST_STEPS and not _told:
		_told = true
		push_warning("%s: something moves at %.1f m/s, faster than this cloth can follow (%.1f m/s)" % [name, fast / 1.2, far * fps * MOST_STEPS])
	return clampi(need, _steps, maxi(_steps, MOST_STEPS))


func _capsules() -> PackedFloat32Array:
	var out := PackedFloat32Array()
	for path in colliders.slice(0, Solver.MAX_CAPSULES):
		var c := get_node_or_null(path) as CollisionShape3D
		if c == null or not (c.shape is SphereShape3D or c.shape is CapsuleShape3D):
			error = "%s is not a CollisionShape3D with a sphere or a capsule" % path
			push_error("%s: %s" % [name, error])
			return PackedFloat32Array()
		var at := Surface.place(c)
		var scale_ := at.basis.get_scale()
		var r: float = c.shape.radius * maxf(scale_.x, scale_.z)
		var half: Vector3 = at.basis.y * maxf(c.shape.height * 0.5 - c.shape.radius, 0.0) if c.shape is CapsuleShape3D else Vector3.ZERO
		var a := at.origin - half
		var b := at.origin + half
		out.append_array([a.x, a.y, a.z, r, b.x, b.y, b.z, 0.0, 0.0, 0.0, 0.0, 0.0])
	return out


func _targets() -> PackedVector4Array:
	var out := PackedVector4Array()
	if _fixed.is_empty():
		return out
	out.resize(_solver.n)
	for h in _hold:
		out[h[0]] = _fourth(Surface.place(h[1]) * h[2])
	if _on != null:
		var at := _on.now(false, _on_points)
		for h in _on_hold:
			var a := at[h[1][0]]
			var b := at[h[1][1]]
			var c := at[h[1][2]]
			var p: Vector3 = a * h[2].x + b * h[2].y + c * h[2].z
			out[h[0]] = _fourth(p + (c - a).cross(b - a).normalized() * h[3])
	for one in _touched:
		var at := _all_of(one, one.from.points_now() if one.from is Node else one.from.now())
		for i in at.size():
			out[one.first + i] = _fourth(at[i])
	return out


func _fourth(p: Vector3) -> Vector4:
	return Vector4(p.x, p.y, p.z, 1.0)


## Holds a point by three points of a skinned surface.
func _hold_on(point: int, three: Array, share: Vector3, above: float) -> void:
	_on_hold.append([point, three, share, above])
	for k in three:
		if not _on_points.has(k):
			_on_points.append(k)


## Holds a point (in the world) by `node`, or by this node's parent without one.
func _hold_by(point: int, node: Node3D, world: Vector3) -> void:
	if node == null:
		node = get_parent() as Node3D
	if node != null:
		_hold.append([point, node, Surface.place(node).affine_inverse() * world])


## Drawn in the world's coordinates from here on: the solver has moved everything already.
func _to_world() -> void:
	skeleton = NodePath()
	skin = null
	top_level = true
	global_transform = Transform3D.IDENTITY
	extra_cull_margin = 16384.0
