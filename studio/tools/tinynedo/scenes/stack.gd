extends SceneTree
# cloth on cloth on a slope of 20 degrees (tan 0.364), lower one held: how far the upper one slides. And two sheets on a ball.
const T := preload("res://addons/godot_tinynedo/fast/takeover.gd")
func mid(s) -> Vector3:
	var d = T.driver(s); var m := Vector3.ZERO; var p: PackedVector3Array = d.world.points_of(d.soft)
	for q in p: m += q / p.size()
	return m
func sheet(at: Transform3D, size: float, n: int, mu: float, prec: int):
	var s = load("res://addons/godot_tinynedo/soft_body.gd").new(); var m := PlaneMesh.new(); m.size = Vector2.ONE * size; m.subdivide_width = n - 2; m.subdivide_depth = n - 2
	s.mesh = m; s.transform = at; s.friction = mu; s.simulation_precision = prec; root.add_child(s); return s
func _initialize() -> void:
	await process_frame
	var x := 0.0; var slope := []; var balls := []
	for mu in [0.1, 0.3, 0.5, 0.9]:
		for prec in [5, 15]:
			x += 4.0
			var b := StaticBody3D.new(); var c := CollisionShape3D.new(); c.shape = BoxShape3D.new(); c.shape.size = Vector3(3, 0.2, 9); b.add_child(c); b.position = Vector3(x, 0, 0); b.rotation.x = deg_to_rad(20); root.add_child(b)
			var r := Basis(Vector3.RIGHT, deg_to_rad(20)); var up := r.y
			var low = sheet(Transform3D(r, b.position + up * 0.12), 1.6, 24, mu, prec)
			for i in 24 * 24: if i < 24 or i >= 24 * 23: low.set_point_pinned(i, true)
			slope.append([mu, prec, low, sheet(Transform3D(r, b.position + up * 0.17), 0.7, 14, mu, prec)])
			var o := StaticBody3D.new(); var d := CollisionShape3D.new(); d.shape = SphereShape3D.new(); d.shape.radius = 0.4; o.add_child(d); o.position = Vector3(x, 30, 0); root.add_child(o)
			balls.append([mu, prec, sheet(Transform3D(Basis(), Vector3(x, 30.45, 0)), 1.2, 24, mu, prec), sheet(Transform3D(Basis(), Vector3(x, 30.5, 0)), 1.2, 24, mu, prec)])
	for t in 60: await physics_frame
	var a := slope.map(func(s): return mid(s[3]))
	for t in 120: await physics_frame
	for k in slope.size(): print("STACK friction ", slope[k][0], " precision ", slope[k][1], " slides in 2 s mm ", snappedf(1000 * mid(slope[k][3]).distance_to(a[k]), 0.1), " | on a ball after 3 s, low y ", snappedf(mid(balls[k][2]).y - 30, 0.01), " high y ", snappedf(mid(balls[k][3]).y - 30, 0.01))
	quit()
