extends SceneTree
## previz2godot builder: turns the JSON that previz2godot.py writes (from a shot spec) into a Godot scene file.
## Run headless from the project folder (previz2godot.py does this for you):
##   godot --headless --path PROJECT --script res://addons/previz2godot/build_scene.gd -- --in X.godot.json --out res://shots/X.tscn
## Every value arrives already converted to Godot's Y-up metres, so this script only creates nodes and keys.

var shot_root: Node3D
var nodes := {}
var models := false
var stats := {"nodes": 0, "standins": 0, "models": 0, "labels": 0, "tracks": 0, "keys": 0}


func _init() -> void:
	var a := {}
	var raw := OS.get_cmdline_user_args()
	var i := 0
	while i < raw.size():
		a[raw[i].trim_prefix("--")] = raw[i + 1] if i + 1 < raw.size() else ""
		i += 2
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(a["in"]))
	if d.is_empty():
		push_error("BUILD cannot read " + str(a.get("in")))
		quit(1)
		return
	models = bool(d.get("models", false))
	_build(d, a["out"])
	quit(0)


func v3(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])


func q4(a: Array) -> Quaternion:
	return Quaternion(a[0], a[1], a[2], a[3])


func col(s: String) -> Color:
	return Color.html(s)


func own(n: Node) -> void:
	n.owner = shot_root


func path_of(name: String) -> NodePath:
	if name == "__camera":
		return NodePath("ShotCamera")
	if name == "__target":
		return NodePath("ShotTarget")
	var parts: PackedStringArray = []
	var n: Node = nodes[name]
	while n != shot_root:
		parts.insert(0, String(n.name))
		n = n.get_parent()
	return NodePath("/".join(parts))


func _build(d: Dictionary, out: String) -> void:
	shot_root = Node3D.new()
	shot_root.name = String(d["id"]).validate_node_name()
	shot_root.set_script(load("res://addons/previz2godot/shot_driver.gd"))
	shot_root.set("fps", int(d["fps"]))
	shot_root.set("frames", int(d["frames"]))
	shot_root.set("shot_name", String(d["id"]))
	shot_root.set_meta("events", d["events"])
	shot_root.set_meta("palette", d.get("palette", {}))
	if d.get("on_twos", false):
		shot_root.set_meta("on_twos", true)        # shot_driver.gd holds the characters' poses two frames

	for n in d["nodes"]:
		var node := Node3D.new()
		node.name = n["name"]
		var parent: Node = shot_root if n["parent"] == null else nodes[n["parent"]]
		parent.add_child(node)
		own(node)
		node.position = v3(n["pos"])
		node.quaternion = q4(n["quat"])
		node.scale = v3(n["scale"])
		node.visible = n["visible"]
		if not (n["meta"] as Dictionary).is_empty():
			node.set_meta("shotspec", n["meta"])
			var lamp = (n["meta"] as Dictionary).get("lamp")
			if typeof(lamp) == TYPE_DICTIONARY:          # a prop that shines (script3d.py: "light")
				var omni := OmniLight3D.new()
				omni.name = "Lamp"
				omni.light_color = Color.html(String(lamp["color"]))
				omni.light_energy = float(lamp["energy"])
				omni.omni_range = float(lamp["range_m"])
				omni.position = Vector3(0, float(lamp["up_m"]), 0)
				node.add_child(omni)
				own(omni)
		if n.get("follow") != null:
			node.set_script(load("res://addons/previz2godot/follow_anchors.gd"))
		for k in (n.get("props", {}) as Dictionary):
			var pv = n["props"][k]
			node.set_meta(k, v3(pv) if pv is Array else pv)
		nodes[n["name"]] = node
		stats.nodes += 1
		var standin := Node3D.new()
		standin.name = "StandIn"
		node.add_child(standin)
		own(standin)
		var k := 0
		for sh in n["shapes"]:
			standin.add_child(_shape(sh, k))
			own(standin.get_child(k))
			k += 1
			stats.standins += 1
		if models and n["model"] != null:
			if _attach_model(node, n["model"], n):
				standin.visible = false
		if models and n["hide_with_models"]:
			node.visible = false
			node.set_meta("stand_in_only", true)   # the ids look shows it again, to compare with the previz

	# second pass, now that every node exists: follow anchors and character rigs
	for n in d["nodes"]:
		if n.get("follow") != null:
			var fnode: Node3D = nodes[n["name"]]
			var paths: Array[NodePath] = []
			var names := PackedStringArray()
			for a in n["follow"]["anchors"]:
				paths.append(_rel(fnode, nodes[a]))
				names.append(String(a))
			fnode.set("anchors", paths)
			fnode.set("anchor_names", names)
		if models and n.get("rig") != null:
			_rig(nodes[n["name"]], n)
		if models and n.get("attach") != null:
			_attach(nodes[n["name"]], n)
	if models:
		_bends(d["nodes"])
		_sway(d["nodes"])
		_meadow(d["nodes"])
		_rain(d["nodes"])
	_signs(d["nodes"])

	for lb in d["labels"]:
		_label(lb)

	if d.get("floor", true):
		var fl := MeshInstance3D.new()
		fl.name = "Floor"
		var pm := PlaneMesh.new()
		pm.size = Vector2(40, 40)
		fl.mesh = pm
		var fm := StandardMaterial3D.new()
		fm.albedo_color = col(d.get("floor_color", "#E9E2D4"))
		fm.roughness = 0.9
		fl.material_override = fm
		shot_root.add_child(fl)
		own(fl)
		fl.add_to_group("shotspec_floor", true)

	var cam := Camera3D.new()
	cam.name = "ShotCamera"
	cam.keep_aspect = Camera3D.KEEP_WIDTH
	cam.near = 0.03
	cam.far = 200.0
	cam.position = v3(d["camera"]["pos"])
	cam.quaternion = q4(d["camera"]["quat"])
	cam.fov = d["camera"]["fov"]
	cam.current = true
	shot_root.add_child(cam)
	own(cam)
	var tgt := Node3D.new()
	tgt.name = "ShotTarget"
	tgt.position = v3(d["camera"]["target"])
	shot_root.add_child(tgt)
	own(tgt)

	if d.has("edit"):
		_edit_layer(d["edit"])

	var anim := _animation(d)
	var lib := AnimationLibrary.new()
	lib.add_animation(String(d["id"]), anim)
	var ap := AnimationPlayer.new()
	ap.name = "ShotAnimation"
	shot_root.add_child(ap)
	own(ap)
	ap.add_animation_library("", lib)
	ap.assigned_animation = String(d["id"])

	var ps := PackedScene.new()
	var err := ps.pack(shot_root)
	if err == OK:
		DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(out.get_base_dir()))
		err = ResourceSaver.save(ps, out)
	if err != OK:
		push_error("BUILD failed: " + error_string(err))
		return
	print("BUILD OK %s  nodes %d, stand-in shapes %d, models %d, labels %d, tracks %d, keys %d" % [
		out, stats.nodes, stats.standins, stats.models, stats.labels, stats.tracks, stats.keys])
	shot_root.free()


func _shape(sh: Dictionary, k: int) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = "Shape%d" % k
	var s := v3(sh["size"])
	match sh["prim"]:
		"box":
			var m := BoxMesh.new()
			m.size = s
			mi.mesh = m
		"ball":
			var m := SphereMesh.new()
			m.radius = 0.5
			m.height = 1.0
			mi.mesh = m
			mi.scale = s
		"cyl":
			var m := CylinderMesh.new()
			m.top_radius = s.x / 2.0
			m.bottom_radius = s.x / 2.0
			m.height = s.y
			m.radial_segments = 16
			mi.mesh = m
	var mat := StandardMaterial3D.new()
	mat.albedo_color = col(sh["color"])
	mat.roughness = 0.8
	mi.material_override = mat
	mi.position = v3(sh["pos"])
	mi.quaternion = q4(sh["quat"])
	mi.set_meta("previz_group", int(sh["group"]))
	return mi


func _attach_model(node: Node3D, m: Dictionary, n: Dictionary) -> bool:
	var glb := "res://" + String(m["glb"])
	if not ResourceLoader.exists(glb):
		push_warning("BUILD model not found (run godot --import first): " + glb)
		return false
	var ps: PackedScene = load(glb)
	if m.get("node", null) != null:
		# one part of a multi-part GLB: its origin must be the spec object's pivot (sculta: | pivot(...))
		var inst := ps.instantiate()
		var part := inst.find_child(String(m["node"]), true, false)
		if part == null or not (part is MeshInstance3D):
			push_warning("BUILD no mesh node %s in %s" % [m["node"], glb])
			inst.free()
			return false
		var mesh: Mesh = (part as MeshInstance3D).mesh.duplicate(true)
		var dir := "res://shots/parts"
		DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(dir))
		var res_path := "%s/%s__%s.res" % [dir, glb.get_file().get_basename(), m["node"]]
		ResourceSaver.save(mesh, res_path)
		var mi := MeshInstance3D.new()
		mi.name = "Model"
		mi.mesh = load(res_path)
		node.add_child(mi)
		own(mi)
		inst.free()
	else:
		# edit state: material overrides and nodes added inside the instance (rig modifiers) are saved with the shot
		var inst := ps.instantiate(PackedScene.GEN_EDIT_STATE_INSTANCE)
		inst.name = "Model"
		node.add_child(inst)
		own(inst)
		shot_root.set_editable_instance(inst, true)     # 'editable children': pack() keeps what is added or changed inside
		if m.get("scale", null) != null:
			# uniform scale of the whole model (e.g. a stock character resized to the height the shot was staged for)
			inst.scale = Vector3.ONE * float(m["scale"])
		if m.get("material", null) != null:
			# one procedural material for the whole model (e.g. a mannequin's plain clay instead of its texture)
			var mm := StandardMaterial3D.new()
			mm.albedo_color = col(String(m["material"].get("color", "#C8B8A6")))
			mm.roughness = float(m["material"].get("roughness", 0.7))
			for mi in inst.find_children("*", "MeshInstance3D", true, false):
				(mi as MeshInstance3D).material_override = mm
		if bool(m.get("clear", false)):
			# water in the air: Godot would give a see-through surface the shadow of a solid one
			for mi in inst.find_children("*", "MeshInstance3D", true, false):
				(mi as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if n.get("clips") != null:
			_character(node, inst, n)
		elif n.has("face") and (n["face"] as Dictionary).has("curves"):
			_face_player(node, inst, n)       # a head alone, without clips: its face shapes from the curves (batch 82)
	stats.models += 1
	return true


## AnimationTree with one Transition node ("Clips"): each spec clip key ('idle', 'reach' ...) is an input that
## plays one of the GLB's animations; the shot's clip track sets parameters/Clips/transition_request.
func _character(node: Node3D, model: Node, n: Dictionary) -> void:
	var ap: AnimationPlayer = null
	for c in model.find_children("*", "AnimationPlayer", true, false):
		ap = c
		break
	if ap == null:
		push_warning("BUILD %s has clips but its model has no AnimationPlayer" % n["name"])
		return
	var rel: PackedStringArray = []
	var w: Node = ap
	while w != model:
		rel.insert(0, String(w.name))
		w = w.get_parent()
	var tree := AnimationTree.new()
	tree.name = "AnimationTree"
	node.add_child(tree)
	own(tree)
	tree.anim_player = NodePath("../Model/" + "/".join(rel))
	var bt := AnimationNodeBlendTree.new()
	var tr := AnimationNodeTransition.new()
	tr.xfade_time = float(n.get("xfade", 0.3))
	var clips: Dictionary = n["clips"]
	var keys := clips.keys()
	tr.input_count = keys.size()
	bt.add_node("Clips", tr, Vector2(300, 0))
	var loops: Array = n.get("loop_clips", [])
	for i in keys.size():
		var key: String = keys[i]
		tr.set_input_name(i, key)
		tr.set_input_reset(i, true)
		var an := AnimationNodeAnimation.new()
		an.animation = StringName(clips[key])
		if key in loops and ap.has_animation(StringName(clips[key])):
			an.use_custom_timeline = true
			an.timeline_length = ap.get_animation(StringName(clips[key])).length
			an.stretch_time_scale = false
			an.loop_mode = Animation.LOOP_LINEAR
		bt.add_node(key, an, Vector2(0, 140 * i))
		bt.connect_node("Clips", i, key)
	bt.connect_node("output", 0, "Clips")
	tree.tree_root = bt
	tree.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	tree.active = true
	if n.has("face"):
		_face_player(node, model, n)


## face_player.gd beside the model: the jaw, blinks and the face curves of the shot (with no skeleton only the curves and the lids)
func _face_player(node: Node3D, model: Node, n: Dictionary) -> void:
	var sks := model.find_children("*", "Skeleton3D", true, false)
	if sks.is_empty() and not (n["face"] as Dictionary).has("curves"):
		return
	var fp := Node.new()
	fp.name = "Face"
	fp.set_script(load("res://addons/previz2godot/face_player.gd"))
	fp.set_meta("face", n["face"])
	node.add_child(fp)
	own(fp)
	if not sks.is_empty():
		fp.set("skeleton_path", fp.get_path_to(sks[0]))
	fp.add_to_group("shot_time", true)


func _rel(from: Node, to: Node) -> NodePath:
	# path between two nodes of the scene being built (not yet in a SceneTree)
	var a: Array[Node] = []
	var w: Node = from
	while w != null:
		a.append(w)
		w = w.get_parent()
	var down: PackedStringArray = []
	w = to
	while w != null and not (w in a):
		down.insert(0, String(w.name))
		w = w.get_parent()
	var ups := a.find(w)
	var parts: PackedStringArray = []
	for _i in ups:
		parts.append("..")
	parts.append_array(down)
	return NodePath("/".join(parts) if parts.size() > 0 else ".")


## Attachment points from the spec's 'attach' list: [{bone, name, offset?}] -> a BoneAttachment3D "Attach_<name>" on the
## character's Skeleton3D with a child Node3D <name> at offset (bone space, metres), registered by name (bake_shot.gd's
## grab handles and hinge follow look nodes up by this name).
func _attach(node: Node3D, n: Dictionary) -> void:
	var model := node.get_node_or_null("Model")
	var sks := model.find_children("*", "Skeleton3D", true, false) if model else []
	if sks.is_empty():
		push_warning("BUILD %s has attach points but no Skeleton3D" % n["name"])
		return
	var sk: Skeleton3D = sks[0]
	for a in n["attach"]:
		if sk.find_bone(String(a["bone"])) < 0:
			push_warning("BUILD %s: no bone %s" % [n["name"], a["bone"]])
			continue
		var att := BoneAttachment3D.new()
		att.name = "Attach_" + String(a["name"])
		att.bone_name = String(a["bone"])
		sk.add_child(att)
		own(att)
		var pt := Node3D.new()
		pt.name = String(a["name"])
		if a.get("at_rest", null) != null:      # a point in the skeleton's rest space -> the bone's own space
			pt.position = sk.get_bone_global_rest(sk.find_bone(String(a["bone"]))).affine_inverse() * v3(a["at_rest"])
		else:
			pt.position = v3(a.get("offset", [0, 0, 0]))
		att.add_child(pt)
		own(pt)
		nodes[String(pt.name)] = pt


## Capes, hair, flags, sheets and soft balls from the spec's 'bends' (tools/bends.py), as nodes of the plugin godot_tinynedo.
## A 'body' is the capsules that stand for a character, each on its bone.
func _bends(all: Array) -> void:
	var bodies := {}
	var soft := {}                         # object name -> the nodes made here that others may touch
	for n in all:
		if (n.get("body", []) as Array).is_empty():
			continue
		var sk := _skeleton_of(nodes[n["name"]])
		if sk == null:
			push_warning("BUILD %s has a body for cloth but no Skeleton3D" % n["name"])
			continue
		bodies[n["name"]] = []
		for c in n["body"]:
			var from := v3(c["a"])
			var to := v3(c["b"])
			var shape := CollisionShape3D.new()
			shape.name = "Capsule"
			if from.distance_to(to) < 0.005:
				shape.shape = SphereShape3D.new()
			else:
				shape.shape = CapsuleShape3D.new()
				shape.shape.height = from.distance_to(to) + 2.0 * c["r"]
			shape.shape.radius = c["r"]
			var y := (to - from).normalized() if from.distance_to(to) >= 0.005 else Vector3.UP
			var x := y.cross(Vector3(0.3, 0.1, 0.9)).normalized()
			var bone := _on_bone(sk, String(c["bone"]))
			shape.transform = sk.get_bone_global_rest(bone.bone_idx).affine_inverse() * Transform3D(Basis(x, y, x.cross(y)), 0.5 * (from + to))
			bone.add_child(shape, true)
			own(shape)
			bodies[n["name"]].append(shape)
	var made := []
	for n in all:
		for b in n.get("bends", []):
			var node := _bend(nodes[n["name"]], b)
			if node == null:
				continue
			made.append([n["name"], b, node])
			if b["kind"] in ["sheet", "soft_ball", "flag"]:
				soft[n["name"]] = [node]
	for m in made:
		var colliders: Array[NodePath] = []
		var touch: Array[NodePath] = []
		for shape in bodies.get(m[0], []):
			colliders.append(_rel(m[2], shape))
		for other in m[1].get("on", []):
			if bodies.has(other):
				for shape in bodies[other]:
					colliders.append(_rel(m[2], shape))
			elif soft.has(other):
				touch.append(_rel(m[2], soft[other][0]))
			elif nodes.has(other):
				for mi in (nodes[other] as Node3D).find_children("*", "MeshInstance3D", true, false):
					if mi.get_parent().name != "StandIn":
						touch.append(_rel(m[2], mi))
		if m[1]["kind"] == "cape":             # it lies on the skin itself, and on what its wearer sits on
			for path in touch:
				var mi := m[2].get_node(path) as MeshInstance3D
				if mi != null and mi.mesh != null and not mi.has_method("points_now"):
					m[2].body_meshes.append(path)
			continue
		m[2].colliders = colliders
		m[2].touch = touch


func _sway(all: Array) -> void:
	var trees := all.filter(func(n): return n.get("sway") != null)
	if trees.is_empty():
		return
	var it: Node = load("res://addons/previz2godot/tree_wind.gd").new()
	it.name = "TreeWind"
	shot_root.add_child(it)
	own(it)
	it.add_to_group("shot_time", true)
	var w: Array = trees[0]["sway"]["wind"]
	it.wind = Vector3(w[0], w[1], w[2])
	it.gusts = trees[0]["sway"]["gusts"]
	var paths: Array[NodePath] = []
	for n in trees:
		paths.append(_rel(it, nodes[n["name"]]))
	it.trees = paths


## A meadow from the spec's 'meadow' (tools/meadow.py): blades and flowers planted when the scene opens (meadow.gd).
func _meadow(all: Array) -> void:
	for n in all.filter(func(x): return x.get("meadow") != null):
		var m: Dictionary = n["meadow"]
		var it: Node3D = load("res://addons/previz2godot/meadow.gd").new()
		it.name = "Meadow_" + String(n["name"])
		shot_root.add_child(it)
		own(it)
		it.add_to_group("shot_time", true)
		it.seed = int(m.get("seed", 7))
		it.centre = Vector2(float(m["centre"][0]), float(m["centre"][1]))
		it.size = float(m.get("size_m", 20.0))
		it.density = float(m.get("blades_per_m2", 300.0))
		it.height = float(m.get("height_m", 0.35))
		it.flowers = float(m.get("flowers_per_m2", 3.0))
		it.near = float(m.get("near_m", 6.0))
		var e: Array = m.get("eye", [0, 0, 0])
		it.eye = Vector3(float(e[0]), float(e[1]), float(e[2]))
		it.most = int(m.get("most", 250000))
		it.grass = Color(String(m.get("grass", "#4f7f2a")))
		it.tip = Color(String(m.get("tip", "#c9d87a")))
		it.back = Color(String(m.get("back", "#9fc85a")))
		var cols: Array = []
		for c in m.get("bloom", []):
			cols.append(Color(String(c)))
		it.bloom = cols
		var w: Array = m.get("wind", [0, 0, 0])
		it.wind = Vector3(float(w[0]), float(w[1]), float(w[2]))
		it.gusts = float(m.get("gusts", 0.4))
		it.grid = PackedFloat32Array(m.get("grid", []))
		it.grid_n = int(m.get("grid_n", 0))
		it.clear = m.get("clear", [])
		stats["meadow"] = stats.get("meadow", 0) + 1


## Neon signs from the spec's 'sign' (script3d.py sign_objects): one neon_sign.gd under each sign's node.
func _signs(all: Array) -> void:
	for n in all.filter(func(x): return x.get("sign") != null):
		var sg: Dictionary = n["sign"]
		var it: Node3D = load("res://addons/previz2godot/neon_sign.gd").new()
		it.name = "Neon"
		it.seed = int(sg.get("seed", 3))
		it.letters = int(sg.get("letters", 4))
		it.width = float(sg.get("width_m", 1.6))
		it.colour = col(String(sg.get("color", "#ff3fa0")))
		it.flicker = float(sg.get("flicker", 0.15))
		nodes[n["name"]].add_child(it)
		own(it)
		it.add_to_group("shot_time", true)
		stats["signs"] = stats.get("signs", 0) + 1


## Rain from the spec's 'rain' (tools/rain.py): every drop worked out in the shaders from shot_time (rain.gd).
func _rain(all: Array) -> void:
	for n in all.filter(func(x): return x.get("rain") != null):
		var r: Dictionary = n["rain"]
		var it: Node3D = load("res://addons/previz2godot/rain.gd").new()
		it.name = "Rain_" + String(n["name"])
		shot_root.add_child(it)
		own(it)
		it.add_to_group("shot_time", true)
		it.seed = int(r.get("seed", 11))
		it.centre = Vector2(float(r["centre"][0]), float(r["centre"][1]))
		it.size = float(r.get("size_m", 12.0))
		it.rate = float(r.get("rate", 60.0))
		it.speed = float(r.get("speed_mps", 7.0))
		it.high = float(r.get("high_m", 6.0))
		it.drop_mm = float(r.get("drop_mm", 2.0))
		it.streak = float(r.get("streak_s", 0.021))
		it.bead_mm = float(r.get("bead_mm", 0.0))
		if r.has("colour"):                         # the script's colour of the rain (cloud batch 38)
			var c: Array = r["colour"]
			it.colour = Color(float(c[0]), float(c[1]), float(c[2]), float(c[3]))
		var w: Array = r.get("wind", [0, 0, 0])
		it.wind = Vector3(float(w[0]), float(w[1]), float(w[2]))
		it.grid = PackedFloat32Array(r.get("grid", []))
		it.grid_n = int(r.get("grid_n", 0))
		it.water = r.get("water", [])
		it.lying = r.get("lying", [])
		var fz = r.get("freeze", null)
		if fz != null:                               # rain that stops (rain.gd)
			it.freeze_t = float(fz["at_s"])
			it.freeze_at = Vector2(float(fz["at"][0]), float(fz["at"][1]))
			it.wave = float(fz.get("wave_mps", 12.0))
			it.thaw_t = float(fz.get("thaw_s", -1.0))
		stats["rain"] = stats.get("rain", 0) + 1


func _skeleton_of(node: Node3D) -> Skeleton3D:
	var model := node.get_node_or_null("Model")
	var sks := model.find_children("*", "Skeleton3D", true, false) if model else []
	return sks[0] if not sks.is_empty() else null


func _on_bone(sk: Skeleton3D, bone: String) -> BoneAttachment3D:
	var there := sk.get_node_or_null("Bends_" + bone) as BoneAttachment3D
	if there == null:
		there = BoneAttachment3D.new()
		there.name = "Bends_" + bone
		there.bone_name = bone
		sk.add_child(there)
		own(there)
		there.bone_idx = sk.find_bone(bone)
	return there


func _bend(node: Node3D, b: Dictionary) -> MeshInstance3D:
	var folder := "res://addons/godot_tinynedo/"
	var kind := String(b["kind"])
	if kind == "cape":
		return _cape(node, b)
	var it: MeshInstance3D = load(folder + ("hair.gd" if kind == "hair" else "cloth.gd")).new()
	it.name = kind.to_pascal_case()
	it.fps = shot_root.fps
	it.floor_y = b["floor"]
	it.wind = v3(b["wind"])
	it.gusts = b["gusts"]
	it.settle_s = b.get("settle", 0.0)
	it.start_s = b.get("start", 0.0)
	var mat := StandardMaterial3D.new()
	mat.albedo_color = col(b["color"])
	mat.roughness = 0.45 if kind in ["hair", "soft_ball"] else 0.8
	mat.cull_mode = BaseMaterial3D.CULL_BACK if kind == "soft_ball" else BaseMaterial3D.CULL_DISABLED
	it.material_override = mat
	if kind == "soft_ball":
		it.kind = 1
		it.stiffness = b["stiffness"]
		var ball := SphereMesh.new()
		ball.radius = 0.5 * b["size"]
		ball.height = b["size"]
		ball.radial_segments = 32
		ball.rings = 16
		it.mesh = ball
		it.position.y = b["up"]
	elif kind == "hair":
		it.length = b["length"]
		it.strands = int(b["strands"])
		it.half_width = b["half_width"]
		var boxes: Array[AABB] = []
		for p in b["parts"]:
			boxes.append(AABB(v3(p[0]), v3(p[1])))
		it.parts = boxes
		it.comb = v3(b["comb"])
		it.wind_drag = 0.08
	else:
		var sheet := PlaneMesh.new()
		sheet.size = Vector2(b["size"][0], b["size"][1])
		sheet.subdivide_width = maxi(2, roundi(sheet.size.x / b["edge"]) - 1)
		sheet.subdivide_depth = maxi(2, roundi(sheet.size.y / b["edge"]) - 1)
		it.mesh = sheet
		it.weight = b["weight"]
	var sk := _skeleton_of(node) if b.has("bone") else null
	if not b.has("bone"):
		if kind == "sheet":
			it.position.y = b["up"]
			it.wind_along = 0.05               # else the wind takes a sheet that lies loose
		elif kind == "flag":               # it starts out along the wind
			it.mesh.orientation = PlaneMesh.FACE_Z
			it.bend = 3.0e-5
			it.held = [AABB(Vector3(-0.5 * b["size"][0] - 0.001, -9, -1), Vector3(0.002, 18, 2))] as Array[AABB]
			var along := Vector3(b["wind"][0], 0, b["wind"][2])
			var turned := node.quaternion.inverse() * Quaternion(Vector3.UP, atan2(-along.z, along.x)) if along.length() > 0.01 else Quaternion.IDENTITY
			it.transform = Transform3D(Basis(turned), Vector3(0, b["up"], 0)) * Transform3D(Basis.IDENTITY, Vector3(0.5 * b["size"][0] + 0.025, 0, 0))
		node.add_child(it)
	elif sk == null:
		push_warning("BUILD %s: a %s needs a character with a skeleton" % [node.name, kind])
		it.free()
		return null
	else:
		var bone := _on_bone(sk, String(b["bone"]))
		bone.add_child(it)
		it.grow_on = _rel(it, _highest(node, it))
		it.held_by = _rel(it, bone)
	own(it)
	stats["bends"] = stats.get("bends", 0) + 1
	return it


## The mesh of a character that reaches highest: the one with the head.
func _highest(node: Node3D, but: Node) -> MeshInstance3D:
	var most: MeshInstance3D = null
	for mi in node.get_node("Model").find_children("*", "MeshInstance3D", true, false):
		if mi != but and mi.mesh != null and not mi.has_method("points_now") and mi.get_script() == null and (most == null or mi.mesh.get_aabb().end.y > most.mesh.get_aabb().end.y):
			most = mi
	return most


## A cape is one layer of cloth on a body, so the plain solver moves it. The cloth of tinyNeDO, made for layers, now and then threw such
## a cape over the head while its wearer stood still. It is a garment that hangs on one bone: so it starts where the pose has that bone,
## and goes along when a character is put elsewhere. Only its upper edge stays on the bone.
func _cape(node: Node3D, b: Dictionary) -> MeshInstance3D:
	var sk := _skeleton_of(node)
	var bone := sk.find_bone(String(b["bone"])) if sk != null else -1
	if bone < 0:
		push_warning("BUILD %s: a cape needs a character with the bone %s" % [node.name, b["bone"]])
		return null
	var sheet := PlaneMesh.new()
	sheet.size = Vector2(b["size"][0], b["size"][1])
	sheet.subdivide_width = maxi(2, roundi(sheet.size.x / b["edge"]) - 1)
	sheet.subdivide_depth = maxi(2, roundi(sheet.size.y / b["edge"]) - 1)
	sheet.orientation = PlaneMesh.FACE_X
	var arrays := sheet.get_mesh_arrays()
	var p: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var edge := PackedInt32Array()
	var bones := PackedInt32Array()
	var weights := PackedFloat32Array()
	for i in p.size():
		if p[i].y > 0.5 * sheet.size.y - 0.001:
			edge.append(i)
		p[i] += v3(b["top"]) - Vector3(0, 0.5 * sheet.size.y, 0)
		bones.append_array([bone, 0, 0, 0])
		weights.append_array([1.0, 0.0, 0.0, 0.0])
	arrays[Mesh.ARRAY_VERTEX] = p
	arrays[Mesh.ARRAY_BONES] = bones
	arrays[Mesh.ARRAY_WEIGHTS] = weights
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var mat := StandardMaterial3D.new()
	mat.albedo_color = col(b["color"])
	mat.roughness = 0.8
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	var it: SoftBody3D = load("res://addons/godot_tinynedo/soft_body.gd").new()
	it.name = "Cape"
	it.mesh = mesh
	it.material_override = mat
	it.total_mass = b["weight"] * sheet.size.x * sheet.size.y
	it.wind = v3(b["wind"])
	it.gusts = b["gusts"]
	it.settle = 1.0
	it.pull_limit = 4.0                        # clips drop a body at up to 3 g; a cape left to gravity then stands on end
	sk.add_child(it)
	own(it)
	it.skin = sk.create_skin_from_rest_transforms()
	it.skeleton = _rel(it, sk)
	it.body_meshes = [_rel(it, _highest(node, it))] as Array[NodePath]
	for i in edge:
		it.set_point_pinned(i, true)
	stats["bends"] = stats.get("bends", 0) + 1
	return it


## Character contact rig from the spec's 'rig' block (Godot only; the previz shows stand-ins):
##   arms: [{side, target, pole?, contact?, upper?, lower?, hand?}] -> under the model's Skeleton3D, in order:
##         HandRig3D PREP, TwoBoneIK3D (upper/lower/hand, wrist node, pole node), HandRig3D ORIENT,
##         and a BoneAttachment3D on the hand with the contact node (registered by name for bake_shot.gd)
##   look: {bone, target, limit_deg?} -> LookAtModifier3D (last)
func _rig(node: Node3D, n: Dictionary) -> void:
	var model := node.get_node_or_null("Model")
	var sks := model.find_children("*", "Skeleton3D", true, false) if model else []
	if sks.is_empty():
		push_warning("BUILD %s has a rig block but no Skeleton3D" % n["name"])
		return
	var sk: Skeleton3D = sks[0]
	var hr := load("res://addons/previz2godot/hand_rig.gd")
	var rig: Dictionary = n["rig"]
	for arm in rig.get("arms", []):
		var s := String(arm["side"])
		var S := s.to_upper()
		var wrist := Node3D.new()
		wrist.name = "IK_Wrist_" + S
		node.add_child(wrist)
		own(wrist)
		var att := BoneAttachment3D.new()
		att.name = "Hand_" + S
		att.bone_name = String(arm.get("hand", "hand_" + s))
		sk.add_child(att)
		own(att)
		var cn := Node3D.new()
		cn.name = String(arm.get("contact", "Contact_" + S))
		att.add_child(cn)
		own(cn)
		nodes[String(cn.name)] = cn
		var tgt: Node3D = nodes[String(arm["target"])]
		var stages := []
		for st in [0, 1]:
			var m: SkeletonModifier3D = hr.new()
			m.name = ("HandPrep_" if st == 0 else "HandOrient_") + S
			m.set("stage", st)
			m.set("side", s)
			stages.append(m)
		var ik := TwoBoneIK3D.new()
		ik.name = "ArmIK_" + S
		for m in [stages[0], ik, stages[1]]:
			sk.add_child(m)
			own(m)
		for m in stages:
			m.set("target", _rel(m, tgt))
			m.set("wrist", _rel(m, wrist))
			m.set("contact", _rel(m, cn))
		ik.set_setting_count(1)
		ik.set_root_bone_name(0, String(arm.get("upper", "upperarm_" + s)))
		ik.set_middle_bone_name(0, String(arm.get("lower", "lowerarm_" + s)))
		ik.set_end_bone_name(0, String(arm.get("hand", "hand_" + s)))
		ik.set_target_node(0, _rel(ik, wrist))
		if arm.get("pole", null) != null:
			ik.set_pole_node(0, _rel(ik, nodes[String(arm["pole"])]))
	var lk = rig.get("look", null)
	if lk != null:
		var la := LookAtModifier3D.new()
		la.name = "LookAt"
		sk.add_child(la)
		own(la)
		la.bone_name = String(lk.get("bone", "head"))
		la.target_node = _rel(la, nodes[String(lk["target"])])
		# forward axis: the bone's local axis closest to the model's forward (+Z) in the rest pose
		var bi := sk.find_bone(la.bone_name)
		var fwd := sk.get_bone_global_rest(bi).basis.inverse() * Vector3(0, 0, 1)
		var ax := fwd.abs().max_axis_index()
		la.forward_axis = ax * 2 + (1 if fwd[ax] < 0.0 else 0)
		la.use_angle_limitation = true
		la.symmetry_limitation = true
		la.primary_limit_angle = deg_to_rad(float(lk.get("limit_deg", 60.0)))
		la.secondary_limit_angle = deg_to_rad(float(lk.get("limit_deg", 60.0)))


func _label(lb: Dictionary) -> void:
	var l := Label3D.new()
	l.name = lb["name"]
	l.text = lb["text"]
	var font_path := "res://" + String(lb.get("font", "fonts/Inter-Regular.otf"))
	if ResourceLoader.exists(font_path):
		l.font = load(font_path)
	l.font_size = 96
	# Inter's capital letters are about 0.727 of the font size tall
	l.pixel_size = float(lb["height"]) / (0.727 * 96.0)
	l.modulate = col(lb.get("color", "#1B1F2A"))
	l.outline_size = 0
	l.shaded = bool(lb.get("shaded", false))   # ink reads truer unshaded; set "shaded": true for foil or paint that should catch light
	l.double_sided = false
	l.alpha_cut = Label3D.ALPHA_CUT_OPAQUE_PREPASS
	l.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	l.position = v3(lb["pos"])
	l.quaternion = q4(lb["quat"])
	var parent: Node = nodes[lb["object"]]
	parent.add_child(l)
	own(l)
	stats.labels += 1


func _animation(d: Dictionary) -> Animation:
	var anim := Animation.new()
	var fps := float(d["fps"])
	anim.length = float(d["frames"]) / fps
	anim.step = 1.0 / fps
	for t in d["tracks"]:
		var p := path_of(t["node"])
		var i := -1
		match t["type"]:
			"position_3d":
				i = anim.add_track(Animation.TYPE_POSITION_3D)
				anim.track_set_path(i, p)
				var f := 0
				for v in t["values"]:
					anim.position_track_insert_key(i, f / fps, v3(v))
					f += 1
			"rotation_3d":
				i = anim.add_track(Animation.TYPE_ROTATION_3D)
				anim.track_set_path(i, p)
				var f := 0
				for v in t["values"]:
					anim.rotation_track_insert_key(i, f / fps, q4(v))
					f += 1
			"scale_3d":
				i = anim.add_track(Animation.TYPE_SCALE_3D)
				anim.track_set_path(i, p)
				var f := 0
				for v in t["values"]:
					anim.scale_track_insert_key(i, f / fps, v3(v))
					f += 1
			"fov":
				i = anim.add_track(Animation.TYPE_VALUE)
				anim.track_set_path(i, NodePath(String(p) + ":fov"))
				anim.value_track_set_update_mode(i, Animation.UPDATE_CONTINUOUS)
				var f := 0
				for v in t["values"]:
					anim.track_insert_key(i, f / fps, float(v))
					f += 1
			"meta":
				i = anim.add_track(Animation.TYPE_VALUE)
				anim.track_set_path(i, NodePath(String(p) + ":metadata/" + String(t["name"])))
				anim.value_track_set_update_mode(i, Animation.UPDATE_CONTINUOUS)
				var f := 0
				for v in t["values"]:
					anim.track_insert_key(i, f / fps, v3(v) if v is Array else float(v))
					f += 1
			"visible":
				i = anim.add_track(Animation.TYPE_VALUE)
				anim.track_set_path(i, NodePath(String(p) + ":visible"))
				anim.value_track_set_update_mode(i, Animation.UPDATE_DISCRETE)
				for k in t["keys"]:
					anim.track_insert_key(i, float(k[0]), bool(k[1]))
		if i >= 0:
			stats.tracks += 1
			stats.keys += anim.track_get_key_count(i)
	for c in d["clip_tracks"]:
		var node: Node = nodes[c["node"]]
		if node.get_node_or_null("AnimationTree") == null:
			continue
		var i := anim.add_track(Animation.TYPE_VALUE)
		anim.track_set_path(i, NodePath(String(path_of(c["node"])) + "/AnimationTree:parameters/Clips/transition_request"))
		anim.value_track_set_update_mode(i, Animation.UPDATE_DISCRETE)
		for k in c["keys"]:
			anim.track_insert_key(i, float(k[0]), String(k[1]))
		stats.tracks += 1
		stats.keys += anim.track_get_key_count(i)
	return anim


## The editable layer: Marker3D nodes a person moves in the editor. Nothing here is drawn in a render (markers only show
## in the editor). export_edits.gd reads them back; godot2spec.py turns that into spec and project edits.
func _marker(parent: Node, name: String, pos: Vector3, key: Dictionary) -> Marker3D:
	var m := Marker3D.new()
	m.name = name
	m.position = pos
	m.set_meta("key", key)
	parent.add_child(m)
	own(m)
	return m


func _edit_layer(e: Dictionary) -> void:
	shot_root.set_meta("edit_spec_path", e["spec_path"])
	shot_root.set_meta("edit_edits_path", e["edits_path"])
	shot_root.set_meta("edit_models", bool(e.get("models", false)))
	var layer := Node3D.new()
	layer.name = "EditKeys"
	layer.set_meta("help", "Move these markers, then use 'Save shot edits' (Project > Tools) or godot2spec.py. Each marker's 'key' meta holds t (seconds), easing and, for the camera, lens and roll.")
	shot_root.add_child(layer)
	own(layer)
	var cam := Node3D.new()
	cam.name = "Camera"
	layer.add_child(cam)
	own(cam)
	var tgt := Node3D.new()
	tgt.name = "CameraTargets"
	layer.add_child(tgt)
	own(tgt)
	var i := 0
	for k in e["camera"]:
		var key := {"t": float(k["t"]), "easing": String(k["easing"]), "lens": float(k["lens"]), "roll": float(k["roll"])}
		_marker(cam, "K%02d" % i, v3(k["pos"]), key)
		_marker(tgt, "K%02d" % i, v3(k["target"]), {"t": float(k["t"])})
		i += 1
	var listing := []
	for o in e["objects"]:
		var name := String(o["name"])
		listing.append({"name": name, "path": String(path_of(name)), "animated": o["animated"]})
		var tracks: Dictionary = o["tracks"]
		if tracks.is_empty():
			continue
		# keys live beside the object, in its parent's space, so a key's position is the object's own position value
		var parent: Node = layer if o["parent"] == null else nodes[o["parent"]]
		var grp := Node3D.new()
		grp.name = ("Keys_" + name).validate_node_name()
		grp.set_meta("edit_object", name)
		parent.add_child(grp)
		own(grp)
		for prop in tracks:
			var pg := Node3D.new()
			pg.name = String(prop)
			grp.add_child(pg)
			own(pg)
			var j := 0
			for k in tracks[prop]:
				var m := _marker(pg, "K%02d" % j, v3(k["pos"]), {"t": float(k["t"]), "easing": String(k["easing"])})
				m.quaternion = q4(k["quat"])
				j += 1
	shot_root.set_meta("edit_objects", listing)
