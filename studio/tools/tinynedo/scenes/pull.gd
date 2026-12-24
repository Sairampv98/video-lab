extends "res://ring.gd"
# a hanging strip, held at the top, pulled sideways at its lower middle by a known force: at rest tan(angle) = force / (weight below). And a free sheet: a = F / m
func _initialize() -> void:
	await process_frame
	root.add_child(stage); var free_ := {}
	for how in ["one point", "9 points", "all points"]:
		var X := place(); var s := soft(plane(0.6, 13), Transform3D(Basis(), Vector3(X, 0, 0)), {"total_mass": 0.2, "gravity_scale": 0.0, "air_drag": 0.0, "linear_stiffness": 1.0}); free_[how] = s
	free_["central force"] = soft(plane(0.6, 13), Transform3D(Basis(), Vector3(place(), 0, 0)), {"total_mass": 0.2, "gravity_scale": 0.0, "air_drag": 0.0})
	for t in 3: await physics_frame
	var z0 := {}; for k in free_: z0[k] = mid(free_[k]).x
	for t in 30:
		for k in free_:
			if k == "central force": free_[k].apply_central_force(Vector3(2, 0, 0)); continue
			var who := [84] if k == "one point" else ([84, 83, 85, 71, 97, 70, 72, 96, 98] if k == "9 points" else range(169))
			for i in who: free_[k].apply_force(i, Vector3(2.0 / who.size(), 0, 0))
		await physics_frame
	for k in free_: print("PULL 2 N on 0.2 kg for 0.5 s, %s: moved %.3f m, should be 1.25, longest edge %.2f" % [k, mid(free_[k]).x - z0[k], long(free_[k], 13)])
	quit()
