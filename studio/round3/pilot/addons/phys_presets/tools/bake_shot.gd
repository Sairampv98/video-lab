extends SceneTree
## phys-presets bake for shots built by previz2godot. Run headless after building the shot:
##   godot --headless --path PROJECT --script res://addons/phys_presets/tools/bake_shot.gd -- --scene res://shots/<id>.tscn
##        [--cells 12x10] [--settle 1.5] [--only NodeName]
##
## Every node whose shotspec meta has "sim": "<preset>" becomes a simulated sheet that FOLLOWS its rigid animation:
##   * the sheet is the node's model, read as a thin plate lying in the node's local X-Z plane (its mesh's bounding box);
##   * the grid column nearest the node's origin (its pivot, e.g. a page's hinge) is pinned;
##   * a grab handle holds part of the far edge ("grab": "corner" = the third at +Z, "edge" = all of it) on the path
##     the rigid animation gives it, from when the node starts moving until "release" (0..1, default 0.7) of the move;
##   * after release the sheet falls and settles under gravity and air drag onto two contact floors: where the
##     rigid animation starts and where it ends (so stacked pages land on the pages before them);
##   * extra meta: "wind": [x, y, z], "gust": 0..1, "impulses": [{"t", "at", "radius", "dv"}], "cells": [nx, nz].
##   * hand-driven grab: meta "grab_with": "<node name>" (e.g. a BoneAttachment3D fingertip point) and "grab_t": [grab, release]
##     (seconds; --markers FILE.json overrides them with "grab_<grab_marker>" / "release_<grab_marker>"). The scene is first
##     played in the tree once to record that node; between grab and release the handle then moves WITH the hand (its
##     motion since the grab), not along the rigid animation. If the hand is more than 30 mm from the grabbed edge at the
##     grab, the rigid path is used and a warning is printed.
##   * hinge follow (a rigid node, no sim): meta "hinge_follow": "<node name>", "hinge_axis", "grab_t", "grab_marker",
##     "with": [names]: between grab and release the node (and the "with" nodes) turns about its hinge so its far edge
##     follows the hand; after the release it eases back onto its own track over 0.25 s. Rebuild the scene before re-baking.
##   godot ... -- --scene res://shots/<id>.tscn [--markers res://shots/<id>.markers.json]
## The result per node: a PhysCache (res://shots/sim/<id>__<node>.res) and a PhysCachePlayer sibling "<node>_Sim";
## the rigid node is hidden. The scene file is saved in place (re-run previz2godot.py first to start clean).

var args := {}


var _ran := false
var rec := {}          # hand node name -> Array[Transform3D] per frame (global), from the recording pass
var markers := {}


func _process(_delta: float) -> bool:
	# runs on the first frame: the recording pass needs a live scene tree
	if not _ran:
		_ran = true
		_run()
	return false


func _run() -> void:
	var raw := OS.get_cmdline_user_args()
	var i := 0
	while i < raw.size():
		args[raw[i].trim_prefix("--")] = raw[i + 1] if i + 1 < raw.size() else ""
		i += 2
	var path: String = args.get("scene", "")
	var ps: PackedScene = load(path)
	var root: Node3D = ps.instantiate()
	var ap: AnimationPlayer = root.get_node("ShotAnimation")
	var anim: Animation = ap.get_animation(StringName(String(root.get("shot_name"))))
	var fps := int(root.get("fps"))
	var sid := String(root.get("shot_name"))
	var report := []
	if args.has("markers") and FileAccess.file_exists(String(args["markers"])):
		markers = JSON.parse_string(FileAccess.get_file_as_string(String(args["markers"])))["markers"]
	_record(ps, root)
	for node in root.find_children("*", "Node3D", true, false):
		if (node.get_meta("shotspec", {}) as Dictionary).has("hinge_follow"):
			var hr := _hinge_follow(root, node as Node3D, node.get_meta("shotspec"), anim, fps)
			if not hr.is_empty():
				report.append(hr)
	var targets: Array[Node3D] = []        # collect first: baking removes old "_Sim" players from the tree
	for node in root.find_children("*", "Node3D", true, false):
		if not (node is PhysCachePlayer) and (node.get_meta("shotspec", {}) as Dictionary).has("sim"):
			targets.append(node)
	for node in targets:
		var meta: Dictionary = node.get_meta("shotspec", {})
		if args.has("only") and String(node.name) != args["only"]:
			continue
		var r := _bake_node(root, node as Node3D, meta, anim, fps, sid)
		if not r.is_empty():
			report.append(r)
	var out := PackedScene.new()
	var err := out.pack(root)
	if err == OK:
		err = ResourceSaver.save(out, path)
	print("BAKE %s: %d sheets, scene saved: %s" % [path, report.size(), error_string(err)])
	for r in report:
		print("  ", r)
	root.free()
	quit(0 if err == OK else 1)


func _track_xf(anim: Animation, np: NodePath, rest: Transform3D, t: float) -> Transform3D:
	var pos := rest.origin
	var rot := rest.basis.get_rotation_quaternion()
	var sc := rest.basis.get_scale()
	var ti := anim.find_track(np, Animation.TYPE_POSITION_3D)
	if ti >= 0: pos = anim.position_track_interpolate(ti, t)
	ti = anim.find_track(np, Animation.TYPE_ROTATION_3D)
	if ti >= 0: rot = anim.rotation_track_interpolate(ti, t)
	ti = anim.find_track(np, Animation.TYPE_SCALE_3D)
	if ti >= 0: sc = anim.scale_track_interpolate(ti, t)
	return Transform3D(Basis(rot).scaled(sc), pos)


func _bake_node(root: Node3D, node: Node3D, meta: Dictionary, anim: Animation, fps: int, sid: String) -> String:
	var model := node.get_node_or_null("Model") as MeshInstance3D
	var mesh: Mesh = model.mesh if model else null
	if mesh == null:
		# no model: use the first stand-in shape
		var sh := node.get_node_or_null("StandIn/Shape0") as MeshInstance3D
		mesh = sh.mesh if sh else null
		model = sh
	if mesh == null:
		push_warning("phys-presets: %s has no mesh to simulate" % node.name)
		return ""
	var aabb: AABB = model.transform * mesh.get_aabb()
	var np := NodePath(String(root.get_path_to(node)))
	var rest0 := node.transform
	# when does the rigid animation move?  first and last frame whose transform differs from the frame before
	var nfr := int(root.get("frames"))
	var t_a := -1.0
	var t_b := -1.0
	var prev := _track_xf(anim, np, rest0, 0.0)
	for f in range(1, nfr):
		var cur := _track_xf(anim, np, rest0, float(f) / fps)
		if not cur.is_equal_approx(prev):
			if t_a < 0.0: t_a = float(f - 1) / fps
			t_b = float(f) / fps
		prev = cur
	if t_a < 0.0:
		push_warning("phys-presets: %s does not move; nothing to bake" % node.name)
		return ""
	var preset := PhysPresets.get_preset(String(meta["sim"]), meta.get("sim_overrides", {}))
	var cells := Vector2i(12, 10)
	if meta.has("cells"):
		cells = Vector2i(int(meta["cells"][0]), int(meta["cells"][1]))
	elif args.has("cells"):
		var c := String(args["cells"]).split("x")
		cells = Vector2i(int(c[0]), int(c[1]))
	var s := XpbdSheet.new()
	var y_mid := aabb.position.y + aabb.size.y * 0.5
	s.half_thickness = aabb.size.y * 0.5
	s.build(Vector2(aabb.size.x, aabb.size.z), Vector3(aabb.position.x, y_mid, aabb.position.z), cells.x, cells.y, preset)
	# into the parent's space at the start pose
	var start_xf := _track_xf(anim, np, rest0, minf(t_a, _grab_times(meta)[0]) if (meta.has("grab_with") and rec.has(String(meta["grab_with"]))) else t_a)
	var local := PackedVector3Array(s.x)          # node-local grid, kept for the handle targets
	for id in s.n:
		var q := start_xf * s.x[id]
		s.x[id] = q; s.p[id] = q; s.rest[id] = q
	s._reset_shape_match()
	# pin the column nearest the pivot
	var pin_col := 0 if absf(aabb.position.x) <= absf(aabb.end.x) else s.nx - 1
	s.pin(s.column(pin_col))
	if s.nx > 3 and preset.get("shape_match", 0.0) == 0.0 and meta.get("clamp", false):
		s.pin(s.column(1 if pin_col == 0 else s.nx - 2))
	# grab handle: far edge (corner third at +Z, or the whole edge)
	var far := s.nx - 1 if pin_col == 0 else 0
	var ids := PackedInt32Array()
	var offs := PackedVector3Array()
	var grab: String = meta.get("grab", "corner")
	var k0 := 0 if grab == "edge" else int(s.nz * 2 / 3)
	for k in range(k0, s.nz):
		ids.append(k * s.nx + far)
		offs.append(local[k * s.nx + far])
	var release := float(meta.get("release", 0.7))
	var t_rel := t_a + (t_b - t_a) * release
	var follow := func(t: float, off: Vector3) -> Vector3:
		return _track_xf(anim, np, rest0, t) * off
	var t_h0 := t_a
	var hand_note := ""
	var edge_pts := []
	for k in ids:
		edge_pts.append(local[k])
	var hg := _hand_grab(root, node, meta, anim, np, rest0, fps, edge_pts)
	if not hg.is_empty():
		t_h0 = hg["t0"]
		t_rel = hg["t1"]
		hand_note = hg["note"]
		if hg.has("follow"):
			follow = hg["follow"]
	s.handles = [{"idx": ids, "offs": offs, "target": follow, "t0": t_h0, "t1": t_rel, "compliance": float(meta.get("grab_compliance", 0.0))}]
	# gravity in the parent's space (parents may be rotated)
	var pg := Transform3D.IDENTITY
	var up := node.get_parent() as Node3D
	while up != null and up != root:
		pg = up.transform * pg
		up = up.get_parent() as Node3D
	s.gravity = pg.basis.inverse() * Vector3(0, -9.81, 0)
	if meta.has("wind"):
		s.wind = Vector3(meta["wind"][0], meta["wind"][1], meta["wind"][2])
	s.gust = float(meta.get("gust", 0.0))
	for im in meta.get("impulses", []):
		s.impulses.append({"t": float(im["t"]), "at": Vector3(im["at"][0], im["at"][1], im["at"][2]), "radius": float(im["radius"]),
			"dv": Vector3(im["dv"][0], im["dv"][1], im["dv"][2])})
	# contact floors: the footprint at the start pose and at the end pose of the rigid move
	var end_xf := _track_xf(anim, np, rest0, t_b)
	for xf in [start_xf, end_xf]:
		var lo := Vector3(INF, INF, INF)
		var hi := Vector3(-INF, -INF, -INF)
		for id in s.n:
			var q: Vector3 = xf * local[id]
			lo = lo.min(q); hi = hi.max(q)
		s.floors.append({"y": lo.y - s.half_thickness + 0.00005, "x0": lo.x - 0.002, "x1": hi.x + 0.002, "z0": lo.z - 0.002, "z1": hi.z + 0.002})
	# bake
	var f0 := maxi(0, int(floor(minf(t_a, t_h0) * fps)))
	var f1 := mini(nfr - 1, int(ceil(maxf(t_b, t_rel) * fps + float(args.get("settle", 1.5)) * fps)))
	s.time = float(f0) / fps
	var cache := PhysCache.new()
	cache.preset = String(meta["sim"])
	cache.fps = fps
	cache.start_frame = f0
	cache.uv = s.uv
	cache.indices = s.tri
	cache.nx = s.nx
	cache.nz = s.nz
	var t0 := Time.get_ticks_usec()
	var frames: Array[PackedVector3Array] = []
	frames.append(PackedVector3Array(s.x))
	for f in range(f0 + 1, f1 + 1):
		s.step(1.0 / fps)
		frames.append(PackedVector3Array(s.x))
	cache.frames = frames
	cache.bake_ms = (Time.get_ticks_usec() - t0) / 1000.0
	cache.final_hash = s.state_hash()
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://shots/sim"))
	var cpath := "res://shots/sim/%s__%s.res" % [sid, node.name]
	ResourceSaver.save(cache, cpath)
	cache.take_over_path(cpath)            # a re-bake replaces the copy already loaded from that path
	# scene: hide the rigid node, add the player beside it
	var parent := node.get_parent()
	var old := parent.get_node_or_null(String(node.name) + "_Sim")
	if old:
		parent.remove_child(old)
		old.free()
	var pl := PhysCachePlayer.new()
	pl.name = String(node.name) + "_Sim"
	var mat: Material = mesh.surface_get_material(0) if mesh.get_surface_count() > 0 else null
	if model.material_override:
		mat = model.material_override
	var m2: BaseMaterial3D = (mat.duplicate() if mat is BaseMaterial3D else StandardMaterial3D.new())
	m2.cull_mode = BaseMaterial3D.CULL_DISABLED
	pl.material = m2
	pl.cache = cache
	parent.add_child(pl)
	pl.owner = root
	node.visible = false
	return "%s: %s, %dx%d particles, frames %d..%d (%d), moves %.2f-%.2f s, released %.2f s, bake %.0f ms (%.2f ms/frame), hash %s%s" % [
		node.name, cache.preset, s.nx, s.nz, f0, f1, frames.size(), t_a, t_b, t_rel, cache.bake_ms,
		cache.bake_ms / frames.size(), cache.final_hash, hand_note]


# ------------------------------------------------------------------ hand-driven grabs
func _grab_times(meta: Dictionary) -> Array:
	var gt: Array = meta.get("grab_t", [0.0, 0.0])
	var mk := String(meta.get("grab_marker", ""))
	var t0 := float(markers.get("grab_" + mk, gt[0])) if mk != "" else float(gt[0])
	var t1 := float(markers.get("release_" + mk, gt[1])) if mk != "" else float(gt[1])
	return [t0, t1]


## Play the scene once in the tree (shot_driver.apply_frame) and record every node named by "grab_with" or
## "hinge_follow", frame by frame (global transforms).
func _record(ps: PackedScene, root: Node3D) -> void:
	var names := {}
	for node in root.find_children("*", "Node3D", true, false):
		var m: Dictionary = node.get_meta("shotspec", {})
		for k in ["grab_with", "hinge_follow"]:
			if m.has(k):
				names[String(m[k])] = true
	if names.is_empty():
		return
	var live: Node3D = ps.instantiate()
	get_root().add_child(live)
	live.set_process(false)
	var found := {}
	for nm in names:
		var n := live.find_child(String(nm), true, false) as Node3D
		if n == null:
			push_warning("phys-presets: no node %s to record (hand-driven grab falls back to the rigid path)" % nm)
		else:
			found[nm] = n
			rec[nm] = []
	if not found.is_empty():
		var nfr := int(live.get("frames"))
		for f in nfr:
			live.call("apply_frame", f, false)
			for nm in found:
				(rec[nm] as Array).append(_now_global(found[nm] as Node3D))
	get_root().remove_child(live)
	live.free()


## A node's global transform right now. A point under a BoneAttachment3D is computed from the skeleton's pose (the
## attachment itself only catches up on the next idle frame).
func _now_global(n: Node3D) -> Transform3D:
	var att := n.get_parent() as BoneAttachment3D
	if att == null:
		return n.global_transform
	var sk := att.get_parent() as Skeleton3D
	var bi := sk.find_bone(att.bone_name) if sk else -1
	if bi < 0:
		return n.global_transform
	return sk.global_transform * sk.get_bone_global_pose(bi) * n.transform


## The hand's transform at time t (global, interpolated between recorded frames).
func _hand_at(nm: String, t: float, fps: int) -> Transform3D:
	var arr: Array = rec[nm]
	var x := clampf(t * fps, 0.0, float(arr.size() - 1))
	var i := int(floor(x))
	var j := mini(i + 1, arr.size() - 1)
	return (arr[i] as Transform3D).interpolate_with(arr[j] as Transform3D, x - i)


func _parent_global(root: Node3D, node: Node3D) -> Transform3D:
	var pg := Transform3D.IDENTITY
	var up := node.get_parent() as Node3D
	while up != null and up != root:
		pg = up.transform * pg
		up = up.get_parent() as Node3D
	return root.transform * pg


func _hand_grab(root: Node3D, node: Node3D, meta: Dictionary, anim: Animation, np: NodePath, rest0: Transform3D, fps: int, edge_pts: Array) -> Dictionary:
	if not meta.has("grab_with"):
		return {}
	var nm := String(meta["grab_with"])
	if not rec.has(nm):
		return {}
	var tt := _grab_times(meta)
	var t_g: float = tt[0]
	var t_r: float = tt[1]
	var pgi := _parent_global(root, node).affine_inverse()
	var h_g: Transform3D = pgi * _hand_at(nm, t_g, fps)
	var xf_g := _track_xf(anim, np, rest0, t_g)
	var d_mm := INF
	for q in edge_pts:      # the nearest grabbed particle (the page's far edge)
		d_mm = minf(d_mm, h_g.origin.distance_to(xf_g * (q as Vector3)) * 1000.0)
	var out := {"t0": t_g, "t1": t_r, "note": ", hand %s grab %.2f s release %.2f s, %.0f mm from the edge" % [nm, t_g, t_r, d_mm]}
	if d_mm > 30.0:
		out["note"] += " (too far: rigid path used)"
		push_warning("phys-presets: %s: %s is %.0f mm from the page edge at %.2f s; using the rigid path" % [node.name, nm, d_mm, t_g])
		return out
	var h_g_inv := h_g.affine_inverse()
	var p_g := _track_xf(anim, np, rest0, t_g)
	out["follow"] = func(t: float, off: Vector3) -> Vector3:
		return (pgi * _hand_at(nm, t, fps)) * h_g_inv * (p_g * off)
	return out


## Rigid hinge follow (a cover): between grab and release the node turns about its hinge so its far edge follows the
## hand; the dense rotation keys of the node (and of its "with" nodes) are rewritten in that window.
func _hinge_follow(root: Node3D, node: Node3D, meta: Dictionary, anim: Animation, fps: int) -> String:
	var nm := String(meta["hinge_follow"])
	if not rec.has(nm):
		return ""
	var np := NodePath(String(root.get_path_to(node)))
	var ti := anim.find_track(np, Animation.TYPE_ROTATION_3D)
	if ti < 0:
		return ""
	var ha: Array = meta.get("hinge_axis", [0, 1, 0])
	var axis := Vector3(float(ha[0]), float(ha[2]), -float(ha[1])).normalized()      # spec Z up -> Godot Y up
	var rest0 := node.transform
	var model := node.get_node_or_null("Model") as MeshInstance3D
	var aabb: AABB = (model.transform * model.mesh.get_aabb()) if model and model.mesh else AABB(Vector3.ZERO, Vector3(0.2, 0.004, 0.27))
	var edge_local := Vector3(aabb.end.x, aabb.get_center().y, aabb.get_center().z)
	var tt := _grab_times(meta)
	var t_g: float = tt[0]
	var t_r: float = tt[1]
	var pgi := _parent_global(root, node).affine_inverse()
	var pivot := rest0.origin
	var perp := func(v: Vector3) -> Vector3:
		return v - axis * v.dot(axis)
	var e0: Vector3 = perp.call(rest0.basis * edge_local)
	var ang := func(p: Vector3) -> float:      # signed angle of p (parent space) about the hinge, from the rest edge
		var v: Vector3 = perp.call(p - pivot)
		return e0.signed_angle_to(v, axis)
	# the hand must be on the edge at the grab
	var q_g := anim.rotation_track_interpolate(ti, t_g)
	var e_a: Vector3 = pivot + Basis(q_g) * Vector3(edge_local.x, edge_local.y, aabb.position.z)      # the far edge, end to end
	var e_b: Vector3 = pivot + Basis(q_g) * Vector3(edge_local.x, edge_local.y, aabb.end.z)
	var h_p: Vector3 = (pgi * _hand_at(nm, t_g, fps)).origin
	var d_mm: float = h_p.distance_to(Geometry3D.get_closest_point_to_segment(h_p, e_a, e_b)) * 1000.0
	if d_mm > 30.0:
		push_warning("phys-presets: %s: %s is %.0f mm from the edge at %.2f s; hinge follow skipped" % [node.name, nm, d_mm, t_g])
		return "%s: hinge follow skipped, hand %s %.0f mm from the edge at %.2f s" % [node.name, nm, d_mm, t_g]
	# the track's range of angles (do not go through the desk)
	var lo := 0.0
	var hi := 0.0
	for k in anim.track_get_key_count(ti):
		var a: float = ang.call(pivot + Basis(anim.track_get_key_value(ti, k)) * edge_local)
		lo = minf(lo, a); hi = maxf(hi, a)
	var nodes := [node]
	for w in meta.get("with", []):
		var wn := node.get_parent().get_node_or_null(String(w)) as Node3D
		if wn:
			nodes.append(wn)
	var f_g := int(round(t_g * fps))
	var f_end := mini(int(anim.length * fps), int(round((t_r + 0.25) * fps)))
	var a_r := 0.0
	var changed := 0
	for f in range(f_g, f_end + 1):
		var t := float(f) / fps
		var a: float
		if t <= t_r:
			a = clampf(ang.call((pgi * _hand_at(nm, t, fps)).origin), lo, hi)
			a_r = a
		else:
			var a_trk: float = ang.call(pivot + Basis(anim.rotation_track_interpolate(ti, t)) * edge_local)
			a = lerpf(a_r, a_trk, clampf((t - t_r) / 0.25, 0.0, 1.0))
		for n in nodes:
			var tj := anim.find_track(NodePath(String(root.get_path_to(n))), Animation.TYPE_ROTATION_3D)
			if tj < 0:
				continue
			var k := anim.track_find_key(tj, t, Animation.FIND_MODE_APPROX)
			if k >= 0:
				anim.track_set_key_value(tj, k, (Quaternion(axis, a) * (n as Node3D).transform.basis.get_rotation_quaternion()).normalized())
				changed += 1
	return "%s: hinge follow with %s, grab %.2f s release %.2f s, %.0f mm from the edge at the grab, %d keys" % [node.name, nm, t_g, t_r, d_mm, changed]
