extends SceneTree
# Pictures of hands for hand_views.py: loads each GLB of a job list at run time and saves one PNG per camera.
#   godot --path ANY_EMPTY_FOLDER -s hand_views.gd -- JOBS.json
# A job with "anim", "fps" and "frames" plays that animation and saves every frame: each shot's "out" holds %04d for the frame.
# JOBS.json: [{"glb": path, "shots": [{"eye": [x,y,z], "target": [x,y,z], "up": [x,y,z], "out": path.png}]}], size in "size" of each job.
var args := OS.get_cmdline_user_args()

func _initialize() -> void:
	var jobs: Array = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
	var cam := Camera3D.new(); root.add_child(cam)
	cam.fov = 28.0
	cam.near = 0.01
	var key := DirectionalLight3D.new(); root.add_child(key)
	key.light_energy = 1.1
	var fill := DirectionalLight3D.new(); root.add_child(fill)
	fill.light_energy = 0.35
	var env := WorldEnvironment.new(); env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.20, 0.22, 0.25)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.42, 0.42, 0.45)
	root.add_child(env)
	await process_frame
	for job in jobs:
		root.size = Vector2i(int(job.get("size", 512)), int(job.get("size", 512)))
		var doc := GLTFDocument.new()
		var st := GLTFState.new()
		if doc.append_from_file(job["glb"], st) != OK:
			push_error("cannot read " + str(job["glb"])); continue
		var scene: Node3D = doc.generate_scene(st)
		root.add_child(scene)
		var player: AnimationPlayer = null
		if job.has("anim"):
			var found := scene.find_children("*", "AnimationPlayer", true, false)
			if found.size() > 0:
				player = found[0]
				player.play(job["anim"])
				player.pause()
		var nframes: int = int(job.get("frames", 1))
		for f in range(nframes):
			if player != null:
				player.seek(float(f) / float(job.get("fps", 24)), true)
			for s in job["shots"]:
				await shoot(cam, key, fill, s, f if player != null else -1)
		scene.queue_free()
		await process_frame
	quit(0)

func shoot(cam: Camera3D, key: DirectionalLight3D, fill: DirectionalLight3D, s: Dictionary, f: int) -> void:
	var e: Array = s["eye"]; var t: Array = s["target"]; var u: Array = s["up"]
	var eye := Vector3(e[0], e[1], e[2]); var tgt := Vector3(t[0], t[1], t[2])
	cam.fov = float(s.get("fov", 28.0))
	cam.look_at_from_position(eye, tgt, Vector3(u[0], u[1], u[2]))
	# the key light comes from above the camera's left shoulder, the fill from its right
	key.global_transform = cam.global_transform
	key.rotate_object_local(Vector3.RIGHT, -0.35)
	key.rotate_object_local(Vector3.UP, -0.45)
	fill.global_transform = cam.global_transform
	fill.rotate_object_local(Vector3.UP, 0.9)
	await process_frame
	await process_frame
	var out: String = s["out"]
	if f >= 0:
		out = out % f
	root.get_texture().get_image().save_png(out)
