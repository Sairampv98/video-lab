extends SceneTree
# Loads a hand GLB at run time, plays all 8 movements and saves 4 frames of each as one strip; then times 600 frames of playback.
#   godot --path PROJECT -s hand_godot.gd -- IN.glb OUT_PREFIX
var args := OS.get_cmdline_user_args()

func _initialize() -> void:
	var doc := GLTFDocument.new()
	var st := GLTFState.new()
	if doc.append_from_file(args[0], st) != OK:
		push_error("cannot read " + args[0]); quit(1); return
	var scene: Node3D = doc.generate_scene(st)
	root.add_child(scene)
	var cam := Camera3D.new(); root.add_child(cam)
	cam.fov = 40.0
	var light := DirectionalLight3D.new(); root.add_child(light)
	light.rotation_degrees = Vector3(-35, -30, 0)
	var env := WorldEnvironment.new(); env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.17, 0.21, 0.26)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.5, 0.5, 0.55)
	root.add_child(env)
	root.size = Vector2i(480, 270)
	var ap: AnimationPlayer = scene.find_children("*", "AnimationPlayer", true, false)[0]
	var skel: Skeleton3D = scene.find_children("*", "Skeleton3D", true, false)[0]
	var mi: MeshInstance3D = scene.find_children("*", "MeshInstance3D", true, false)[0]
	print("bones ", skel.get_bone_count(), " surfaces ", mi.mesh.get_surface_count(), " animations ", ap.get_animation_list())
	await process_frame
	var rows := []
	for anim in ["wave", "rps", "snap", "squeeze", "flip", "roll", "pen", "walk"]:
		var shots := []
		for f in [0, 24, 48, 72]:
			ap.play(anim); ap.seek(f / 24.0, true); ap.pause()
			var aabb := mi.get_aabb()
			var c := mi.global_transform * aabb.get_center()
			cam.look_at_from_position(c + Vector3(0, 0, 0.45), c)
			await process_frame
			await process_frame
			var im := root.get_texture().get_image(); im.resize(480, 270); shots.append(im)
		var strip := Image.create(480 * 4, 270, false, shots[0].get_format())
		for i in 4:
			strip.blit_rect(shots[i], Rect2i(0, 0, 480, 270), Vector2i(480 * i, 0))
		rows.append(strip)
	var sheet := Image.create(480 * 4, 270 * 8, false, rows[0].get_format())
	for i in 8:
		sheet.blit_rect(rows[i], Rect2i(0, 0, 480 * 4, 270), Vector2i(0, 270 * i))
	sheet.save_png(args[1] + "_godot.png")
	ap.play("rps")
	var t0 := Time.get_ticks_usec()
	for i in 600:
		await process_frame
	print("600 frames at 480x270 in software Vulkan: %.1f ms each" % ((Time.get_ticks_usec() - t0) / 600000.0))
	quit(0)
