extends SceneTree
## Load each GLB given after "--", print every MeshInstance3D: name, parent, triangle count, world AABB, origin.
## Used to check that a GLB edited in Blender or Gator still has the node names and pivots the shot spec expects.

func _init() -> void:
	var args := OS.get_cmdline_user_args()
	for path in args:
		var ps: PackedScene = load(path)
		if ps == null:
			print("CHECK ", path, " FAILED TO LOAD")
			continue
		var root := ps.instantiate()
		var rows := []
		_walk(root, Transform3D.IDENTITY, rows)
		print("CHECK ", path, " meshes ", rows.size())
		for r in rows:
			print("  ", r)
		root.free()
	quit()


func _walk(n: Node, parent_xf: Transform3D, rows: Array) -> void:
	var xf := parent_xf
	if n is Node3D:
		xf = parent_xf * (n as Node3D).transform
	if n is MeshInstance3D and n.mesh:
		var tris := 0
		for s in n.mesh.get_surface_count():
			var a = n.mesh.surface_get_arrays(s)
			tris += (a[Mesh.ARRAY_INDEX].size() if a[Mesh.ARRAY_INDEX] else a[Mesh.ARRAY_VERTEX].size()) / 3
		var aabb: AABB = xf * n.get_aabb()
		rows.append("%-17s parent=%-17s tris=%-4d origin=%s  aabb=%s..%s" % [n.name, n.get_parent().name, tris,
			str(xf.origin.snapped(Vector3.ONE * 0.001)), str(aabb.position.snapped(Vector3.ONE * 0.001)), str(aabb.end.snapped(Vector3.ONE * 0.001))])
	for c in n.get_children():
		_walk(c, xf, rows)
