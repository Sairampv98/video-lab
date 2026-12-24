extends "res://hard_base.gd"
# -- CLIP STRANDS LENGTH [still]: fur on a running fox: how deep in the skin, how long, how fast, how it looks
func _initialize() -> void:
	await process_frame
	var a := OS.get_cmdline_user_args()
	set_stage()
	var fox := load_glb("res://fox.glb"); stage.add_child(fox)
	var ap: AnimationPlayer = fox.find_children("*", "AnimationPlayer", true, false)[0]
	var clip := ""
	for n in ap.get_animation_list(): if a[0] in n: clip = n
	print("FOX clips ", ap.get_animation_list(), " play ", clip)
	ap.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
	ap.play(clip)
	var body: MeshInstance3D = fox.find_children("*", "MeshInstance3D", true, false)[0]
	var hair = load("res://addons/godot_tinynedo/strands.gd").new()
	hair.strands = int(a[1]); hair.length = float(a[2]); hair.comb = Vector3(-1, -0.35, 0); hair.points_each = 8
	if a.size() > 3: hair.set_meta("still", true)
	cam.position = Vector3(0.5, 0.75, 1.7); stage.add_child(Node3D.new())
	var t0 := Time.get_ticks_msec()
	body.add_child(hair)
	for k in 3: await process_frame
	print("FOX made in ms ", Time.get_ticks_msec() - t0, " on gpu ", hair.on_gpu(), " '", hair.error, "'")
	cam.look_at(Vector3(0, 0.45, 0))
	var pics := []
	for t in 150:
		await process_frame
		if t % 25 == 24: pics.append(await shot())
	if hair.on_gpu():
		var w: Node = hair._world; var h = hair._hair; var rd := RenderingServer.get_rendering_device()
		var p := rd.buffer_get_data(h._buf.pos).to_float32_array()
		var skin: PackedVector3Array = h.ground.pose.points(h.ground.skin)
		var deep := []; var stretch := 0.0; var bad := 0; var out := 0.0
		for s in range(0, h.strands, 7):
			var i := [int(h.root[s * 8]), int(h.root[s * 8 + 1]), int(h.root[s * 8 + 2])]
			var n := (skin[i[2]] - skin[i[0]]).cross(skin[i[1]] - skin[i[0]]).normalized()
			var long := 0.0; var low := 1.0
			for k in h.points:
				var q := Vector3(p[(s * h.points + k) * 4], p[(s * h.points + k) * 4 + 1], p[(s * h.points + k) * 4 + 2])
				if not q.is_finite(): bad += 1
				if k:
					var r := Vector3(p[(s * h.points + k - 1) * 4], p[(s * h.points + k - 1) * 4 + 1], p[(s * h.points + k - 1) * 4 + 2])
					long += q.distance_to(r)
				low = minf(low, (q - skin[i[0]]).dot(n))
			deep.append(-low); stretch = maxf(stretch, long / (h.root[s * 8 + 3] * (h.points - 1)) - 1.0)
		deep.sort()
		print("FOX strands ", h.strands, " deepest under own skin mm: 99% ", snappedf(deep[int(deep.size() * 0.99)] * 1000, 0.1), " worst ", snappedf(deep[-1] * 1000, 0.1), " worst stretch % ", snappedf(stretch * 100, 0.1), " bad ", bad)
	sheet(pics, 3, "res://fox_%s%s.png" % [a[0], "_still" if a.size() > 3 else ""])
	quit()
