extends "res://side.gd"
## Pole and wind by themselves: which points are held, and which way a flag goes that hangs from its TOP edge, face to the wind.
func _go() -> void:
	var a := OS.get_cmdline_user_args()
	if a[0] == "on":
		root.add_child(Take.new())
	var cam := Camera3D.new()
	root.add_child(cam)
	cam.look_at_from_position(Vector3(3, 1, 8), Vector3.ZERO)
	var pole := _sheet(24, 1.0, Vector3.ZERO, Color.GREEN, true)
	var top := _sheet(24, 1.0, Vector3(5, 0, 0), Color.RED, true)
	for k in 24:
		pole.set_point_pinned(k * 24, true)
		top.set_point_pinned(k, true)
	for x in [0.0, 5.0]:
		var wind := Area3D.new()
		var c := CollisionShape3D.new()
		c.shape = BoxShape3D.new()
		c.shape.size = Vector3(4, 6, 6)
		wind.add_child(c)
		wind.wind_force_magnitude = float(a[1])
		var from := Node3D.new()
		wind.add_child(from)
		wind.position.x = x
		from.position.z = float(a[2])                 # where the wind comes from, along z
		wind.wind_source_path = wind.get_path_to(from)
		root.add_child(wind)
	for i in 240:
		await physics_frame
		if i in [0, 60, 239]:
			var said := ""
			for f in [pole, top]:
				var p := _points(f)
				var m := Vector3.ZERO
				for q in p:
					m += q / p.size()
				said += " | first %.2v next %.2v row %.2v last %.2v mean %.2v" % [p[0], p[1], p[24], p[575], m - f.position * 0]
			print("W2 %s %s wind %s from z %s t %d%s" % [str(ProjectSettings.get_setting("physics/3d/physics_engine")).left(5), a[0], a[1], a[2], i, said])
	quit()
