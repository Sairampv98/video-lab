extends "res://coarse.gd"
# does a coarse sheet pass THROUGH the shape, or tip off it? depth: how deep the shape's middle line gets into the sheet's triangles
func _initialize() -> void:
	await process_frame
	root.add_child(stage); var on := {}; var net := {}
	for k in ["ball", "capsule", "convex"]:
		for n in [2, 4]:
			for off in [0.0, 0.03]:
				var X := place(); solid(shp(k), Vector3(X, 0, 0)); on["%s %d @%s" % [k, n, off]] = [soft(plane(1.2, n), Transform3D(Basis(), Vector3(X + off, 0.45, off * 0.7)), {"friction": 0.9, "total_mass": 0.3}), X]
	for off in [Vector3(0, 0.45, 0), Vector3(0.03, 0.45, 0.02), Vector3(0.1, 0.45, 0.05), Vector3(0.2, 0.45, 0.2)]:
		var X := place(); var s := soft(plane(1.2, 4), Transform3D(Basis(), Vector3(X, 0, 0)), {"total_mass": 0.5}); for c in [0, 3, 12, 15]: s.set_point_pinned(c, true)
		var r := RigidBody3D.new(); var c := CollisionShape3D.new(); c.shape = shp("ball"); r.add_child(c); r.mass = 0.5; r.position = Vector3(X, 0, 0) + off; stage.add_child(r); net[str(off)] = [r, s, X]
	for t in 150:
		await physics_frame
		if t % 15 == 14:
			for k in on:
				var p := pts(on[k][0]); var X: float = on[k][1]; var m := mid(on[k][0]); var low := 9.0; var high := -9.0
				for q in p: low = minf(low, q.y); high = maxf(high, q.y)
				if m.y > -1.5: print("P2 %s t%d mid (%.2f %.2f %.2f) low %.2f high %.2f" % [k, t, m.x - X, m.y, m.z, low, high])
			for k in net:
				var r: RigidBody3D = net[k][0]; var p := pts(net[k][1]); var low := 9.0
				for q in p: low = minf(low, q.y)
				if r.position.y > -2.5: print("P2 net %s t%d ball (%.2f %.2f %.2f) net low %.2f longest %.2f" % [k, t, r.position.x - net[k][2], r.position.y, r.position.z, low, long(net[k][1], 4)])
	quit()
