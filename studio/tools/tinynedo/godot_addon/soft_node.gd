extends MeshInstance3D
## What cloth.gd and hair.gd share: time, held points, colliders, wind.
##
## The node is in the group "shot_time", so previz2godot's shot_driver.gd tells it the time of every drawn frame, also
## through the pre-roll of a shot that starts later. In a scene without a driver it runs by itself. The same frames give
## the same result: every frame is a whole number of equal steps, whatever the computer needs for them.

const Solver := preload("solver.gd")
const Builder := preload("mesh_builder.gd")
const MOST_STEPS := 24

@export var fps := 24
## Seconds it falls and settles before the first frame, with everything else standing still.
@export var settle_s := 0.0
@export_group("Surroundings")
@export var floor_y := 0.0
## CollisionShape3D nodes with a sphere or capsule shape, 32 at most. Put them under a BoneAttachment3D to follow a body.
@export var colliders: Array[NodePath] = []
@export var wind := Vector3.ZERO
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
var _held := PackedFloat32Array()  # the held points in the frame before
var _hold := []                    # [point, the node it follows, its place in that node]
var _params := {}
var _told := false


func _enter_tree() -> void:             # not _ready: the driver runs a shot's pre-roll in its own _ready
	add_to_group("shot_time")
	_steps = steps_per_frame if steps_per_frame > 0 else _own_steps()
	process_priority = 1000        # after what it follows has moved


func _process(delta: float) -> void:
	if not _driven and not Engine.is_editor_hint():
		_go_to(_clock)
		_clock += delta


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


## Made by cloth.gd or hair.gd: puts the solver's positions into the mesh that is drawn.
func _show() -> void:
	pass


func _go_to(t: float) -> void:
	if error != "":
		return
	var to := roundi(t * fps)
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
	_solver = Solver.new()
	error = _solver.make(_data, _data.get("ee", false))
	if error != "":
		_solver = null
		return false
	_begin()
	_show()
	return true


func _begin() -> void:
	_restarted()
	_frame = 0
	_rows = _capsules()
	_held = _targets()
	for i in roundi(settle_s * fps):
		_step_frame()


func _step_frame() -> void:
	var rows := _capsules()
	var held := _targets()
	var steps := _steps_for(held)
	var p := _params.merged({"dt": 1.0 / (fps * steps), "iterations": iterations, "substeps": substeps, "floor_y": floor_y, "wind": wind,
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
			for h in _hold:
				for k in 3:
					to[h[0] * 4 + k] = lerpf(_held[h[0] * 4 + k], held[h[0] * 4 + k], u)
			_solver.set_pin_targets(to)
		_solver.step(p)
		_after_step(p.dt)
	_rows = rows
	_held = held


## Cloth has a limit to how far it goes in a step (solver.gd, reach), so a frame in which something is fast takes more of them.
func _steps_for(held: PackedFloat32Array) -> int:
	var far := Solver.reach(_params) * substeps
	if far <= 0.0:
		return _steps
	var fast := 0.0
	for h in _hold:
		var i: int = h[0] * 4
		fast = maxf(fast, Vector3(held[i] - _held[i], held[i + 1] - _held[i + 1], held[i + 2] - _held[i + 2]).length() * fps)
	fast = maxf(fast, _solver.fastest() + 9.81 / fps) * 1.2
	var need := ceili(fast / (far * fps))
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
		var at := _place(c)
		var scale_ := at.basis.get_scale()
		var r: float = c.shape.radius * maxf(scale_.x, scale_.z)
		var half: Vector3 = at.basis.y * maxf(c.shape.height * 0.5 - c.shape.radius, 0.0) if c.shape is CapsuleShape3D else Vector3.ZERO
		var a := at.origin - half
		var b := at.origin + half
		out.append_array([a.x, a.y, a.z, r, b.x, b.y, b.z, 0.0, 0.0, 0.0, 0.0, 0.0])
	return out


func _targets() -> PackedFloat32Array:
	var out := PackedFloat32Array()
	if not _hold.is_empty():
		out.resize(_solver.n * 4)
		for h in _hold:
			var p: Vector3 = _place(h[1]) * h[2]
			out[h[0] * 4] = p.x
			out[h[0] * 4 + 1] = p.y
			out[h[0] * 4 + 2] = p.z
			out[h[0] * 4 + 3] = 1.0
	return out


## Where a node is in the world. A BoneAttachment3D is asked by way of its skeleton: until the first frame is drawn, and so
## during a shot's pre-roll, it is not at its bone yet.
func _place(node: Node3D) -> Transform3D:
	if node is BoneAttachment3D:
		var sk := (node.get_node_or_null(node.get_external_skeleton()) if node.get_use_external_skeleton() else node.get_parent()) as Skeleton3D
		if sk != null and sk.find_bone(node.bone_name) >= 0:
			return _place(sk) * sk.get_bone_global_pose(sk.find_bone(node.bone_name))
	var up := node.get_parent() as Node3D
	return node.global_transform if up == null or node.top_level else _place(up) * node.transform


## Holds a point (in the world) by `node`, or by this node's parent without one.
func _hold_by(point: int, node: Node3D, world: Vector3) -> void:
	if node == null:
		node = get_parent() as Node3D
	if node != null:
		_hold.append([point, node, _place(node).affine_inverse() * world])


## Drawn in the world's coordinates from here on: the solver has moved everything already.
func _to_world() -> void:
	top_level = true
	global_transform = Transform3D.IDENTITY
	extra_cull_margin = 16384.0
