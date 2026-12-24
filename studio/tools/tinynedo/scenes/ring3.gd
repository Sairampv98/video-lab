extends "res://ring.gd"
# -- TICKS FORCE: the cloth is pulled down by a force on its middle, not by a pin. Does it jam where it is too thick?
func p_y(s, i: int) -> float: return s.get_point_transform(i).y
func _initialize() -> void:
	await process_frame
	var a := OS.get_cmdline_user_args(); var hz := int(a[0]); var force := float(a[1]); Engine.physics_ticks_per_second = hz
	root.size = Vector2i(1500, 500); root.add_child(stage); var n := 41; var sun := DirectionalLight3D.new(); sun.rotation = Vector3(-0.8, 0.7, 0); root.add_child(sun); var sets := {}; var X := 0.0
	for r in [0.2, 0.1, 0.05, 0.025]:
		for own in [true]:
			var plate := ring(Vector3(X, 0, 0), r)
			for k in 12:                       # a plate round the ring: the hole is the only way down
				var c := CollisionShape3D.new(); c.shape = BoxShape3D.new(); c.shape.size = Vector3(0.6, 0.03, 0.8); var an := TAU * k / 12
				c.transform = Transform3D(Basis(Vector3.UP, -an), Vector3(cos(an), 0, sin(an)) * (r + 0.015 + 0.3)); plate.add_child(c)
			var s := soft(plane(1.0, n), Transform3D(Basis(), Vector3(X, 0.05, 0)), {"total_mass": 0.15, "bend_give": 5.0, "thickness": 0.004, "friction": 0.1, "simulation_precision": int(a[2]) if a.size() > 2 else 10, "self_collision": own, "layer": 0})
			s.collision_layer = 1 << sets.size(); s.collision_mask = 1 | s.collision_layer
			sets["ring %3.0f mm, self_collision %s" % [r * 1000, own]] = [s, X]; X += 2.0
	var cam := Camera3D.new(); cam.position = Vector3(3.0, 0.6, 5.2); root.add_child(cam); cam.look_at(Vector3(3.0, -0.2, 0)); cam.fov = 42; var pics := []; var mid_ := n * (n / 2) + n / 2
	for t in 3 * hz:
		if t > hz / 4:
			for k in sets: for i in 25: sets[k][0].apply_force(mid_ + (i % 5 - 2) + (i / 5 - 2) * n, Vector3(0, -force / 25.0 if p_y(sets[k][0], mid_) > -1.2 else 0.0, 0))
		await physics_frame
		if t == 2 * hz or t == 3 * hz - 1: await RenderingServer.frame_post_draw; pics.append(root.get_texture().get_image())
	for k in sets:
		var p := pts(sets[k][0]); var below := 0; var far := 0.0
		for i in p.size():
			var o := p[i] - Vector3(sets[k][1], 0, 0); below += int(o.y < -0.02)
			if (i + 1) % n: far = maxf(far, p[i].distance_to(p[i + 1]) * (n - 1))
		print("RING %s, %s N: gone %s, below %d %%, middle at %.2f m, longest edge %.2f, fastest %.2f" % [k, force, p[mid_].y < -1.0, 100 * below / p.size(), p[mid_].y, far, quick(sets[k][0])])
	var w0: int = pics[0].get_width(); var h0: int = pics[0].get_height(); var im := Image.create(w0, h0 * 2, false, pics[0].get_format())
	for k in 2: im.blit_rect(pics[k], Rect2i(0, 0, w0, h0), Vector2i(0, k * h0))
	im.save_png("res://ring3_%d_%d.png" % [hz, force * 10]); quit()
