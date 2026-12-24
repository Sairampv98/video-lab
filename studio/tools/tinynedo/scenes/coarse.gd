extends "res://hard.gd"
# coarse sheets on every shape, and coarse nets that hold rigid bodies
func shp(k: String) -> Shape3D:
	var s: Shape3D
	match k:
		"ball": s = ball(0.1)
		"ball3": s = ball(0.3)
		"box": s = BoxShape3D.new(); s.size = Vector3(0.3, 0.2, 0.2)
		"capsule": s = CapsuleShape3D.new(); s.radius = 0.1; s.height = 0.5
		"cylinder": s = CylinderShape3D.new(); s.radius = 0.12; s.height = 0.2
		"convex": s = ConvexPolygonShape3D.new(); s.points = PackedVector3Array([Vector3(0, 0.15, 0), Vector3(-0.15, -0.1, -0.1), Vector3(0.15, -0.1, -0.1), Vector3(0, -0.1, 0.15)])
	return s
func _initialize() -> void:
	await process_frame
	root.add_child(stage); var on := {}; var net := {}
	for k in ["ball", "ball3", "box", "capsule", "cylinder", "convex"]:
		for n in [2, 4, 8]:
			var X := place(); solid(shp(k), Vector3(X, 0, 0)); on["%s %d" % [k, n]] = soft(plane(1.2, n), Transform3D(Basis(), Vector3(X + 0.03, 0.45, 0.02)), {"friction": 0.9, "total_mass": 0.3})
		var X := place(); var s := soft(plane(1.2, 4), Transform3D(Basis(), Vector3(X, 0, 0)), {"total_mass": 0.5}); for c in [0, 3, 12, 15]: s.set_point_pinned(c, true)
		var r := RigidBody3D.new(); var c := CollisionShape3D.new(); c.shape = shp(k); r.add_child(c); r.mass = 0.5; r.position = Vector3(X + 0.03, 0.45, 0.02); stage.add_child(r); net[k] = r
	for t in 240: await physics_frame
	for k in on: check("sheet of %s points on a %s, height m" % [k.split(" ")[1], k.split(" ")[0]], mid(on[k]).y, -0.5, 0.6); check("   fastest point m/s", quick(on[k]), 0, 1.5)
	for k in net: check("%s on a net of 16 points, height m" % k, net[k].position.y, -0.8, 0.5)
	print("PHYS ", bad, " wrong"); quit()
