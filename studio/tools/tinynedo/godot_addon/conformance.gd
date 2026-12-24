extends SceneTree
## Runs tinyNeDO's own conformance scenes through solver.gd and writes the results for its compare.mjs.
##   godot --path PROJECT --script res://addons/godot_tinynedo/conformance.gd -- PACKS_DIR OUT_DIR [plain]
## The result folder is called vulkan-scalar_f16-godot: the same shaders as tinyNeDO's own Vulkan backend in that mode,
## so compare.mjs holds it to the same limits.

@warning_ignore_start("integer_division")      # meant: counts and indices

const Solver := preload("solver.gd")
const Tnpk := preload("tnpk.gd")


func _init() -> void:
	var a := OS.get_cmdline_user_args()
	Solver.no_subgroups = a.size() > 2 and a[2] == "plain"      # the shaders for a GPU without subgroups
	var ok := a.size() in [2, 3]
	if ok:
		for f in DirAccess.get_files_at(a[0]):
			if f.ends_with(".tnpk"):
				ok = _scene(a[0].path_join(f), a[1].path_join("vulkan-scalar_f16-godot").path_join(f)) and ok
	print("CONFORMANCE ", "DONE" if ok else "FAILED")
	quit(0 if ok else 1)


func _scene(path: String, out: String) -> bool:
	var pk := Tnpk.read(path)
	var mesh := {"rest_excl_r2": pk["m.rest_excl_r2"][0]}
	for k: String in pk:
		if k.begins_with("m.") and k != "m.rest_excl_r2":
			mesh[k.substr(2)] = pk[k]
	var p := {}
	for k: String in pk:
		if k.begins_with("p.") and k not in ["p.capsules", "p.ee_enabled"]:
			var v = pk[k]
			match v.size():
				1: p[k.substr(2)] = v[0]
				3: p[k.substr(2)] = Vector3(v[0], v[1], v[2])
				_: p[k.substr(2)] = Vector4(v[0], v[1], v[2], v[3])
	var s := Solver.new()
	var t0 := Time.get_ticks_msec()
	var why := s.make(mesh, pk["p.ee_enabled"][0] != 0)
	if why != "":
		print("SCENE ", path.get_file(), " FAILED ", why)
		return false
	var made := Time.get_ticks_msec() - t0
	var res := {"meta.backend": "vulkan", "meta.variant": "scalar_f16", "meta.device": s.rd.get_device_name() + " / Godot " + Engine.get_version_info().string,
		"meta.weights": "f16", "meta.pack_fnv1a64": Tnpk.fingerprint(path)}
	for k in ["", "2"]:
		var got := s.forward_only(pk["k%s.grad_in" % k], pk["k%s.last_grad" % k], pk["k%s.last_update" % k], pk["k%s.log_scale_in" % k])
		res["fwd%s.update" % k] = got[0]
		res["fwd%s.log_scale" % k] = got[1]
	s.reset(pk["k.pos_perturbed"], mesh.pinned)
	_script(s, pk, 1)
	res["grad.grad"] = s.gradient_only(p)
	s.reset(mesh.positions, mesh.pinned)
	var marks: PackedInt32Array = pk["t.checkpoints"]
	var frames: int = pk["t.frames"][0]
	var track := PackedFloat32Array()
	t0 = Time.get_ticks_msec()
	for frame in range(1, frames + 1):
		_script(s, pk, frame)
		s.step(p)
		if frame in marks:
			var x := s.positions()
			for i in s.n:
				track.append_array(x.slice(i * 4, i * 4 + 3))
	res["traj.checkpoints"] = marks
	res["traj.pos"] = track
	print("SCENE %s set up %d ms, %.1f ms a frame, contacts %s" % [path.get_file(), made, (Time.get_ticks_msec() - t0) / float(frames), s.contacts()])
	s.free_all()
	Tnpk.write(out, res)
	return true


func _script(s: Solver, pk: Dictionary, frame: int) -> void:
	var dt: float = pk["p.dt"][0]
	if pk.has("p.capsules"):
		var c: PackedFloat32Array = pk["p.capsules"].duplicate()
		for i in c.size() / 12:
			for k in 3:
				c[i * 12 + k] += c[i * 12 + 8 + k] * ((frame - 1) * dt)
				c[i * 12 + 4 + k] += c[i * 12 + 8 + k] * ((frame - 1) * dt)
		s.set_capsules(c)
	if pk.has("t.pin_vel"):
		var rest: PackedFloat32Array = pk["m.rest_pos"]
		var to := PackedFloat32Array()
		to.resize(s.n * 4)
		for i in s.n:
			if pk["m.pinned"][i] > 0.5:
				for k in 3:
					to[i * 4 + k] = rest[i * 4 + k] + pk["t.pin_vel"][k] * (frame * dt)
				to[i * 4 + 3] = 1.0
		s.set_pin_targets(to.to_byte_array())
