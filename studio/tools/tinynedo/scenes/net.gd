extends "res://coarse.gd"
# -- [seconds]: bodies on nets, coarse and fine, light and heavy. Says when each falls through.
func _initialize() -> void:
	await process_frame
	root.add_child(stage); var all := {}; var fell := {}; var last_at := {}; var through := 0; var a := OS.get_cmdline_user_args()
	for k in ["ball", "box", "cylinder", "convex", "capsule"]:
		for n in [4, 16, 32]:
			for m in [0.1, 0.5, 5.0]:
				var X := place(); var s := soft(plane(1.2, n), Transform3D(Basis(), Vector3(X, 0, 0)), {"total_mass": 0.5}); for c in n * n: if c % n in [0, n - 1] or c < n or c >= n * n - n: s.set_point_pinned(c, true)
				var r := RigidBody3D.new(); var c := CollisionShape3D.new(); c.shape = shp(k); r.add_child(c); r.mass = m; r.can_sleep = false; r.position = Vector3(X + 0.03, 0.45, 0.02); stage.add_child(r); all["%s/%d/%s" % [k, n, m]] = [r, s, X, 0.0, 0.0, 0.0]
	if a.size() > 1: Engine.physics_ticks_per_second = int(a[1])
	var last := int(float(a[0]) * Engine.physics_ticks_per_second) if a.size() else 300
	for t in last:
		await physics_frame
		for k in all:
			var e: Array = all[k]; var r: RigidBody3D = e[0]
			if r.position.y < -1.0 and not fell.has(k): fell[k] = [t, last_at[k]]
			if r.position.y > mid(e[1]).y - 0.15: last_at[k] = Vector2(r.position.x - e[2], r.position.z)
			if t > 60: e[3] = maxf(e[3], r.linear_velocity.y)
			if t > last - 60: e[4] += r.linear_velocity.length() / 59.0
	var line := ""
	for k in fell: through += int(maxf(absf(fell[k][1].x), absf(fell[k][1].y)) < 0.5)
	for k in all: line += "%s %s up%.1f end%.2f; " % [k, "FELL@%d(%.2f,%.2f)" % [fell[k][0], fell[k][1].x, fell[k][1].y] if fell.has(k) else "y%.2f" % all[k][0].position.y, all[k][3], all[k][4]]
	print("NET ", fell.size(), " of ", all.size(), " fell, ", through, " of them inside the edge"); 
	var by := {}
	for k in all:
		var q: PackedStringArray = k.split("/"); var g := "points %s kg %s" % [int(q[1]) * int(q[1]), q[2]]; var e: Array = by.get(g, [0, 0.0, 0.0]); e[0] += int(fell.has(k)); e[1] = maxf(e[1], all[k][3]); e[2] = maxf(e[2], 0.0 if fell.has(k) else all[k][4]); by[g] = e
	for g in by: print("NET ", g, " fell ", by[g][0], "/5, fastest up ", snappedf(by[g][1], 0.1), ", speed at the end ", snappedf(by[g][2], 0.01))
	quit()
