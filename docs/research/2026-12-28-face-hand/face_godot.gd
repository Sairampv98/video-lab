extends SceneTree
# Loads a head GLB (face_glb.py) at run time, lists meshes and shapes, renders calm / jawOpen + eyeBlink / each mood in a strip.
#   godot --path PROJECT -s face_godot.gd -- IN.glb OUT.png
var args := OS.get_cmdline_user_args()

func _initialize() -> void:
	var doc := GLTFDocument.new(); var st := GLTFState.new()
	if doc.append_from_file(args[0], st) != OK:
		push_error("cannot read"); quit(1); return
	var scene: Node3D = doc.generate_scene(st); root.add_child(scene)
	var cam := Camera3D.new(); root.add_child(cam); cam.fov = 30.0
	var light := DirectionalLight3D.new(); root.add_child(light); light.rotation_degrees = Vector3(-20, 25, 0)
	var env := WorldEnvironment.new(); env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR; env.environment.background_color = Color(0.2, 0.22, 0.25)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; env.environment.ambient_light_color = Color(0.55, 0.55, 0.55)
	root.add_child(env)
	await process_frame
	var meshes := scene.find_children("*", "MeshInstance3D", true, false)
	var moods := []
	var n := 0
	for m in meshes:
		n += m.mesh.get_blend_shape_count()
		for i in m.mesh.get_blend_shape_count():
			var nm := String(m.mesh.get_blend_shape_name(i))
			if nm.begins_with("mood_") and not moods.has(nm): moods.append(nm)
	print("meshes ", meshes.size(), " shapes on all meshes ", n, " moods ", moods)
	cam.look_at_from_position(Vector3(0, 0.0, 0.55), Vector3(0, 0.0, 0))
	var looks := [{}, {"jawOpen": 1.0, "eyeBlinkLeft": 1.0}]
	for md in moods: looks.append({md: 1.0})
	var shots := []
	for lk in looks:
		for m in meshes:
			for i in m.mesh.get_blend_shape_count():
				m.set_blend_shape_value(i, lk.get(String(m.mesh.get_blend_shape_name(i)), 0.0))
		await process_frame; await process_frame
		var im := root.get_texture().get_image(); im.resize(240, 270); shots.append(im)
	var sheet := Image.create(240 * shots.size(), 270, false, shots[0].get_format())
	for i in shots.size(): sheet.blit_rect(shots[i], Rect2i(0, 0, 240, 270), Vector2i(240 * i, 0))
	sheet.save_png(args[1])
	quit(0)
