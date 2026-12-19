extends RefCounted
## Reads the editable layer of a shot built by previz2godot (EditKeys markers and every spec object's own transform) and
## returns it as plain data in Godot axes. Used by the editor button (editor_plugin.gd) and the command line
## (export_edits_cli.gd). godot2spec.py converts the result to the shot spec's Z-up values and keeps only what changed.


static func _v(v: Vector3) -> Array:
	return [v.x, v.y, v.z]


static func _q(q: Quaternion) -> Array:
	return [q.x, q.y, q.z, q.w]


static func _markers(parent: Node) -> Array:
	var out := []
	if parent == null:
		return out
	for m in parent.get_children():
		if m is Marker3D:
			out.append({"name": String(m.name), "pos": _v((m as Marker3D).position), "quat": _q((m as Marker3D).quaternion),
				"key": m.get_meta("key", {})})
	return out


static func collect(root: Node) -> Dictionary:
	var d := {"format": "godot_edits.v1", "shot": String(root.get("shot_name")),
		"spec_path": String(root.get_meta("edit_spec_path", "")), "edits_path": String(root.get_meta("edit_edits_path", "")),
		"models": bool(root.get_meta("edit_models", true)),
		"camera": [], "camera_targets": [], "objects": [], "tracks": {}, "problems": []}
	var layer := root.get_node_or_null("EditKeys")
	if layer == null:
		d["problems"].append("no EditKeys layer: rebuild the shot with a previz2godot that writes one")
		return d
	d["camera"] = _markers(layer.get_node_or_null("Camera"))
	d["camera_targets"] = _markers(layer.get_node_or_null("CameraTargets"))
	for o in root.get_meta("edit_objects", []):
		var n := root.get_node_or_null(NodePath(String(o["path"])))
		if n == null or not (n is Node3D):
			d["problems"].append("object %s is missing from the scene (deleted or renamed?)" % o["name"])
			continue
		var n3 := n as Node3D
		d["objects"].append({"name": o["name"], "pos": _v(n3.position), "quat": _q(n3.quaternion), "scale": _v(n3.scale),
			"visible": n3.visible, "animated": o["animated"]})
	for g in root.find_children("Keys_*", "Node3D", true, false):
		if not g.has_meta("edit_object"):
			continue
		var t := {}
		for pg in g.get_children():
			t[String(pg.name)] = _markers(pg)
		d["tracks"][String(g.get_meta("edit_object"))] = t
	return d
