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
## The result per node: a PhysCache (res://shots/sim/<id>__<node>.res) and a PhysCachePlayer sibling "<node>_Sim";
## the rigid node is hidden. The scene file is saved in place (re-run previz2godot.py first to start clean).

var args := {}


func _initialize() -> void:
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
	var start_xf := _track_xf(anim, np, rest0, t_a)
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
	s.handles = [{"idx": ids, "offs": offs, "target": follow, "t0": t_a, "t1": t_rel, "compliance": float(meta.get("grab_compliance", 0.0))}]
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
	var f0 := maxi(0, int(floor(t_a * fps)))
	var f1 := mini(nfr - 1, int(ceil(t_b * fps + float(args.get("settle", 1.5)) * fps)))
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
	return "%s: %s, %dx%d particles, frames %d..%d (%d), moves %.2f-%.2f s, released %.2f s, bake %.0f ms (%.2f ms/frame), hash %s" % [
		node.name, cache.preset, s.nx, s.nz, f0, f1, frames.size(), t_a, t_b, t_rel, cache.bake_ms,
		cache.bake_ms / frames.size(), cache.final_hash]
