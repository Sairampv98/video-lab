extends "res://stack.gd"
# GPU ms a tick for one cloth on a ball, by size; and fur. Medians.
func _initialize() -> void:
	await process_frame
	var a := OS.get_cmdline_user_args(); var n := int(a[0]); var who: Node = null
	var o := StaticBody3D.new(); var d := CollisionShape3D.new(); d.shape = SphereShape3D.new(); d.shape.radius = 0.4; o.add_child(d); root.add_child(o)
	var cam := Camera3D.new(); cam.position = Vector3(0, 1, 2.5); root.add_child(cam)
	var w: Node
	if n > 0:
		for k in int(a[1]): who = sheet(Transform3D(Basis(), Vector3(0, 0.5 + 0.05 * k, 0)), 1.2, n, 0.5, 5)
		for t in 5: await physics_frame
		w = T.driver(who).world
	else:
		var m := MeshInstance3D.new(); m.mesh = SphereMesh.new(); root.add_child(m); var f = load("res://addons/godot_tinynedo/strands.gd").new(); f.strands = -n; m.add_child(f)
		for t in 5: await process_frame
		w = f._world
	w.profile = true; var all := {}
	for t in 150:
		await process_frame
		if t > 40:
			for k in w.cost: all[k] = all.get(k, []) + [w.cost[k]]
	var line := ""; var sum := 0.0
	for k in all:
		var l: Array = all[k]; l.sort(); line += " %s %.2f" % [k, l[l.size() / 2]]
		if k in ["move and hash", "find", "hair", "steps"]: sum += l[l.size() / 2]
	print("COST ", a, " GPU ms ", snappedf(sum, 0.01), " |", line); quit()
