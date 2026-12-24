extends SceneTree
## What happens to a SoftBody3D whose mesh is changed while it is on its way.
func _initialize() -> void:
	_go.call_deferred()

func _box(b: SoftBody3D) -> String:
	var n := b.get_point_count()
	if n == 0:
		return "no points"
	var box := AABB(PhysicsServer3D.soft_body_get_point_global_position(b.get_physics_rid(), 0), Vector3.ZERO)
	var d: Variant = Take.driver(b)
	var p := PackedVector3Array()
	if d != null and d.soft != null:
		p = d.world.points_of(d.soft)
		box = AABB(p[0], Vector3.ZERO)
	else:
		for i in n:
			p.append(PhysicsServer3D.soft_body_get_point_global_position(b.get_physics_rid(), i))
	for q in p:
		box = box.expand(q)
	return "%d points centre %.2v size %.2v gpu %s" % [p.size(), box.get_center(), box.size, d != null]

const Take := preload("res://addons/godot_tinynedo/fast/takeover.gd")

func _go() -> void:
	var gpu := "gpu" in OS.get_cmdline_user_args()
	if gpu:
		root.add_child(Take.new())
	var cam := Camera3D.new()
	root.add_child(cam)
	cam.look_at_from_position(Vector3(3, 2, 6), Vector3(3, 0, 0))
	var b := SoftBody3D.new()
	var pl := PlaneMesh.new()
	pl.size = Vector2.ONE
	pl.subdivide_width = 14
	pl.subdivide_depth = 14
	b.mesh = pl
	b.position = Vector3(3, 2, 0)
	b.rotation.y = 0.5
	root.add_child(b)
	for i in 30:
		await physics_frame
	var who := "%s %s" % [ProjectSettings.get_setting("physics/3d/physics_engine"), "gpu" if gpu else "godot"]
	print("SWAP ", who, " before | ", _box(b))
	b.mesh = BoxMesh.new()
	for k in [1, 2, 4, 10, 30]:
		for i in k:
			await physics_frame
		print("SWAP ", who, " +", k, " | ", _box(b), " node at ", b.global_position)
	quit()
