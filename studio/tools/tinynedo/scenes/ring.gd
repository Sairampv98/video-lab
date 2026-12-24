extends "res://hard.gd"
# -- [ticks a second]: a cloth of 1 x 1 m hangs from its middle and is pulled down through a ring by a pin, wide and narrow, into water. Then out again.
# The ring is 24 capsules. Gathered, the cloth needs about sqrt(size * thickness) of room.
func ring(at: Vector3, r: float, thick := 0.015) -> StaticBody3D:
	var b := StaticBody3D.new(); b.position = at; var n := 24
	for k in n:
		var c := CollisionShape3D.new(); var s := CapsuleShape3D.new(); s.radius = thick; s.height = TAU * (r + thick) / n + 2.4 * thick; c.shape = s; var a := TAU * k / n
		c.transform = Transform3D(Basis(Vector3.UP, -a) * Basis(Vector3.RIGHT, PI / 2), Vector3(cos(a), 0, sin(a)) * (r + thick)); b.add_child(c)
	stage.add_child(b)
	var m := MeshInstance3D.new(); m.mesh = TorusMesh.new(); m.mesh.inner_radius = r; m.mesh.outer_radius = r + 2 * thick; var mm := StandardMaterial3D.new(); mm.albedo_color = Color.ORANGE_RED; m.material_override = mm; b.add_child(m); return b
func _initialize() -> void:
	await process_frame
	var a := OS.get_cmdline_user_args(); var hz := int(a[0]) if a.size() else 60; Engine.physics_ticks_per_second = hz
	root.size = Vector2i(1500, 420); root.add_child(stage); var sets := {}; var n := 41; var wide := 1.0; var sun := DirectionalLight3D.new(); sun.rotation = Vector3(-0.8, 0.7, 0); root.add_child(sun)
	for k in {"wide 200 mm": 0, "just 100 mm": 0, "narrow 25 mm": 0, "narrow 25 mm no self_collision": 0}:
		var r := float(k.split(" ")[1]) / 1000.0; var X := place(); ring(Vector3(X, 0, 0), r)
		var s := soft(plane(wide, n), Transform3D(Basis(), Vector3(X, 0.06, 0)), {"total_mass": 0.15, "bend_give": 5.0, "thickness": 0.004, "friction": 0.1, "simulation_precision": 10, "dry_seconds": 2.0, "soak": 2.0, "self_collision": not k.ends_with("collision")})
		var mid_ := n * (n / 2) + n / 2; s.set_point_pinned(mid_, true)
		var hook := Node3D.new(); hook.position = Vector3(X, 0.06, 0); stage.add_child(hook); s.set("attachments/0/spatial_attachment_path", s.get_path_to(hook)); s.set("attachments/0/point_index", mid_)
		var pool := box(Vector3(X, -2.0, 0), Vector3(3, 3.0, 3), 1000.0)          # its surface is at -0.5 m
		sets[k] = [s, hook, X, r, pool]
	var cam := Camera3D.new(); cam.position = Vector3(10, 1.2, 9); root.add_child(cam); cam.fov = 55; cam.look_at(Vector3(10, -0.4, 0)); var pics := []
	var said := {}
	for t in 8 * hz:
		var sec := t / float(hz); var y := 0.06 - 1.1 * clampf((sec - 0.5) / 3.0, 0, 1) + 0.0
		for k in sets: sets[k][1].position.y = y
		await physics_frame
		if t in [int(2.0 * hz), int(3.6 * hz), int(7.9 * hz)]:
			await RenderingServer.frame_post_draw; pics.append(root.get_texture().get_image())
		if t == int(3.6 * hz) or t == int(4.4 * hz) or t == int(7.9 * hz):
			for k in sets:
				var e: Array = sets[k]; var p := pts(e[0]); var below := 0; var d = Take.driver(e[0]); var w: PackedFloat32Array = RenderingServer.get_rendering_device().buffer_get_data(d.world._buf.wet, d.soft.first * 4, p.size() * 4).to_float32_array(); var low := 0.0; var nl := 0; var high := 0.0; var nh := 0; var bad_ := 0; var far := 0.0
				for i in p.size():
					below += int(p[i].y < -0.02)
					if p[i].y < -0.5: low += w[i]; nl += 1
					else: high += w[i]; nh += 1
					if (i + 1) % n: far = maxf(far, p[i].distance_to(p[i + 1]) / (wide / (n - 1))); bad_ += int(p[i].distance_to(p[i + 1]) > 1.5 * wide / (n - 1))
				print("RING %s at %.1f s: through %d %%, under water %d points wetness %.2f, above %.2f | longest edge %.2f, edges over 1.5x %d of %d, fastest %.2f m/s" % [k, sec, 100 * below / p.size(), nl, low / maxi(nl, 1), high / maxi(nh, 1), far, bad_, n * (n - 1), quick(e[0])])
		if t == int(4.4 * hz):
			for k in sets: sets[k][4].position.y = -50.0                          # the water is gone: it dries
	var w0: int = pics[0].get_width(); var h0: int = pics[0].get_height(); var im := Image.create(w0, h0 * pics.size(), false, pics[0].get_format())
	for k in pics.size(): im.blit_rect(pics[k], Rect2i(0, 0, w0, h0), Vector2i(0, k * h0))
	im.save_png("res://ring_%d.png" % hz); quit()
