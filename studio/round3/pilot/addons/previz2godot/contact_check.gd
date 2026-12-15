extends SceneTree
## Contact check for shots with a 'rig' block: plays the shot headless (shot_driver.apply_frame) and, for every hand,
## measures how far its contact node (BoneAttachment3D child) is from its target, frame by frame.
##   godot --headless --path PROJECT --script res://addons/previz2godot/contact_check.gd -- --scene res://shots/<id>.tscn
##         [--frames 0,80,200 | --every 1] [--out D:/.../contact.json] [--verbose 1]
## Prints per hand: mean / 95th percentile / max distance in mm over the frames checked, and the worst frame.

var _ran := false


func _process(_delta: float) -> bool:
	# the scene tree is only live once the main loop runs, so the work starts on the first frame
	if not _ran:
		_ran = true
		_run()
	return false


func _run() -> void:
	var raw := OS.get_cmdline_user_args()
	var args := {}
	var i := 0
	while i < raw.size():
		args[raw[i].trim_prefix("--")] = raw[i + 1] if i + 1 < raw.size() else ""
		i += 2
	var root: Node3D = (load(args["scene"]) as PackedScene).instantiate()
	get_root().add_child(root)
	root.set_process(false)
	var frames := int(root.get("frames"))
	var list: Array[int] = []
	if args.has("frames"):
		for s in String(args["frames"]).split(","):
			list.append(int(s))
	else:
		var every := int(args.get("every", "1"))
		for f in range(0, frames, every):
			list.append(f)
	var hands := []
	for m in root.find_children("HandPrep_*", "SkeletonModifier3D", true, false):
		hands.append({"name": String(m.name).trim_prefix("HandPrep_"), "mod": m, "target": m.get_node(m.get("target")),
			"contact": m.get_node(m.get("contact")), "wrist": m.get_node(m.get("wrist")), "d": []})
	var verbose := args.has("verbose")
	var f_done := -1
	for f in list:
		while f_done < f:                      # characters carry state from frame to frame: play every frame up to f
			f_done += 1
			root.call("apply_frame", f_done, false)
		for h in hands:
			var c: Vector3 = (h["contact"] as Node3D).global_position
			var t: Vector3 = (h["target"] as Node3D).global_position
			var d := c.distance_to(t) * 1000.0
			h["d"].append([f, d])
			if verbose:
				var sk := (h["mod"] as SkeletonModifier3D).get_skeleton()
				var hb := sk.find_bone("hand_" + String(h["name"]).to_lower())
				var hw := sk.global_transform * sk.get_bone_global_pose(hb)
				print("f %d %s target %s contact %s wrist_goal %s wrist_bone %s  d %.1f mm  palm(-Z of target) %s hand -> %s" % [f, h["name"],
					t.snapped(Vector3.ONE * 0.001), c.snapped(Vector3.ONE * 0.001), (h["wrist"] as Node3D).global_position.snapped(Vector3.ONE * 0.001),
					hw.origin.snapped(Vector3.ONE * 0.001), d, (-(h["target"] as Node3D).global_basis.z).snapped(Vector3.ONE * 0.01),
					hw.basis.get_rotation_quaternion()])
	var report := {}
	for h in hands:
		var ds: Array = (h["d"] as Array).map(func(x): return x[1])
		var sorted := ds.duplicate()
		sorted.sort()
		var worst: Array = (h["d"] as Array).reduce(func(a, b): return a if a[1] >= b[1] else b)
		var mean := 0.0
		for v in ds:
			mean += v
		mean /= max(1, ds.size())
		report[h["name"]] = {"frames": ds.size(), "mean_mm": snappedf(mean, 0.01), "p95_mm": snappedf(sorted[int(0.95 * (sorted.size() - 1))], 0.01),
			"max_mm": snappedf(worst[1], 0.01), "worst_frame": worst[0]}
		print("CONTACT %s %s" % [h["name"], JSON.stringify(report[h["name"]])])
	if args.has("out"):
		var fa := FileAccess.open(String(args["out"]), FileAccess.WRITE)
		fa.store_string(JSON.stringify({"scene": args["scene"], "hands": report,
			"per_frame": hands.map(func(h): return {"hand": h["name"], "d_mm": h["d"]})}, " "))
	root.queue_free()
	quit(0)
