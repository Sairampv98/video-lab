extends SceneTree
# -- gpu|godot : does the rest of the game still find a soft body? ray, shape query, Area3D signals and overlaps, collision exception
const Take := preload("res://addons/godot_tinynedo/fast/takeover.gd")
func _initialize() -> void:
	await process_frame
	var how: String = OS.get_cmdline_user_args()[0]; var stage := Node3D.new(); root.add_child(stage); var said := {}
	var m := PlaneMesh.new(); m.size = Vector2(1, 1); m.subdivide_width = 12; m.subdivide_depth = 12
	var s := SoftBody3D.new(); s.mesh = m; s.name = "cloth"
	if how == "gpu": root.add_child(Take.new())
	var a := Area3D.new(); var c := CollisionShape3D.new(); c.shape = BoxShape3D.new(); c.shape.size = Vector3(3, 3, 3); a.add_child(c); stage.add_child(a)
	a.body_entered.connect(func(b: Node) -> void: said["body_entered " + b.name] = true); a.body_exited.connect(func(b: Node) -> void: said["body_exited " + b.name] = true)
	stage.add_child(s)
	for i in 14: s.set_point_pinned(i, true); s.set_point_pinned(14 * 13 + i, true)
	for t in 60: await physics_frame
	var space := stage.get_world_3d().direct_space_state
	var ray := space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(0.1, 2, 0.1), Vector3(0.1, -2, 0.1)))
	var q := PhysicsShapeQueryParameters3D.new(); q.shape = BoxShape3D.new(); q.shape.size = Vector3(1, 1, 1)
	print("SEEN ", ProjectSettings.get_setting("physics/3d/physics_engine"), " ", how, " on gpu ", Take.driver(s) != null, " | ray hits ", ray.get("collider"), " at ", ray.get("position"), " | shape query ", space.intersect_shape(q).map(func(h): return str(h.collider)), " | overlapping_bodies ", a.get_overlapping_bodies(), " | signals ", said.keys())
	quit()
