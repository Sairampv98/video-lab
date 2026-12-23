extends "soft_node.gd"
## A sheet of cloth, or a body that is soft all the way through, from the MeshInstance3D's own mesh.
##
## CLOTH: any triangle mesh (a subdivided PlaneMesh, a skirt from a model). Its triangles are what bends, so 2 to 4 cm
## edges look best. Give its material cull_mode "disabled", or the back is not drawn.
## SOFT: any closed mesh. It is filled with tetrahedra ("cells" of them along its longest side) and drawn inside them.

@warning_ignore_start("integer_division")      # meant: counts and indices

enum Kind { CLOTH, SOFT }
@export var kind := Kind.CLOTH
@export_group("Cloth")
## kg per square metre: silk 0.08, cotton 0.2, denim 0.4.
@export var weight := 0.2
## How hard it is to stretch, in newton per metre.
@export var stretch := 60.0
## How hard it is to fold: silk 0.00002, cotton 0.0001, denim 0.001.
@export var bend := 1.0e-4
## How strongly the wind takes it.
@export var wind_drag := 0.24
## How much of that the wind also pulls along the surface. 0.5 keeps a flag stretched out; a loose sheet on the ground needs
## 0.05, or the wind takes it away.
@export_range(0.0, 1.0) var wind_along := 0.5
## Also looks for edges that cross edges when it falls on itself. Slower.
@export var careful_folds := true
@export_group("Soft body")
@export var cells := 6
## Stiffness in pascal: jelly 5000, soft rubber 50000.
@export var stiffness := 20000.0
## kg per cubic metre.
@export var density := 300.0
@export_group("Held places")
## Boxes in this node's own coordinates: the points inside them are held. With a skeleton, in its rest pose.
@export var held: Array[AABB] = []
## The node each box follows, in the same order. A box without one follows the mesh's own skeleton, or this node's parent.
@export var held_by: Array[NodePath] = []

var tris := PackedInt32Array()         # its triangles, of the points of points_now()
var _of := PackedInt32Array()          # drawn vertex -> its point in the simulation
var _inside := {}                      # SOFT: where the drawn points sit in the tetrahedra
var _surfaces := []
var _shade := PackedInt32Array()       # drawn vertex -> the vertices it shares a smooth normal with


## A soft body takes 12 steps at 24 frames a second: dropped, it comes back to 0.45 of the height, with 3 steps to 0.19.
func _own_steps() -> int:
	return maxi(1, ceili((288.0 if kind == Kind.SOFT else 60.0) / fps))


func _build() -> Dictionary:
	if mesh == null:
		error = "it has no mesh"
		return {}
	var here := Surface.place(self)
	var surface := Surface.new(self, true)
	if surface.tris.is_empty():
		error = "its mesh has no triangles"
		return {}
	tris = surface.tris
	_of = surface.of
	var points := surface.now()            # as it stands at the beginning: with a skeleton, in the pose of that moment
	if kind == Kind.SOFT:
		_inside = Builder.fill(points, tris, maxi(cells, 1))
		points = _inside.points
	var pinned := PackedFloat32Array()
	pinned.resize(points.size())
	var own := here.affine_inverse()
	_hold.clear()
	_on_hold.clear()
	for i in points.size():
		var at := surface.points[i] if kind == Kind.CLOTH else own * points[i]
		for b in held.size():
			if held[b].grow(1e-4).has_point(at):
				pinned[i] = 1.0
				var by := get_node_or_null(held_by[b]) as Node3D if b < held_by.size() else null
				if by == null and surface.skinned and kind == Kind.CLOTH:
					_hold_on(i, [i, i, i], Vector3(1, 0, 0), 0.0)
				else:
					_hold_by(i, by, points[i])
				break
	_on = surface if not _on_hold.is_empty() else null
	_keep_drawn(here)
	_to_world()
	if kind == Kind.SOFT:
		_params = {"contact_r": 0.006, "self_contact": false}
		return Builder.solid(points, _inside.tets, pinned, density, stiffness)
	var out := Builder.cloth(surface.now(true) if surface.skinned else points, tris, pinned, weight, bend)
	for i in points.size():
		for k in 3:
			out.positions[i * 4 + k] = points[i][k]
	var thick := clampf(0.32 * out.edge, 0.004, 0.015)      # what tinyNeDO is tested with, for this size of triangles
	_params = {"mu": stretch, "ka": stretch, "wind_drag": wind_drag, "wind_lift": wind_along * wind_drag, "contact_r": thick, "query_radius": 3.0 * thick}
	out["ee"] = careful_folds
	return out


## The arrays of the mesh as it is drawn, with its materials; only places, normals and tangents change later.
func _keep_drawn(here: Transform3D) -> void:
	var seen := {}
	for s in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(s)
		for k in [Mesh.ARRAY_BONES, Mesh.ARRAY_WEIGHTS]:
			arrays[k] = null
		if arrays[Mesh.ARRAY_INDEX] == null or arrays[Mesh.ARRAY_INDEX].is_empty():
			arrays[Mesh.ARRAY_INDEX] = PackedInt32Array(range(arrays[Mesh.ARRAY_VERTEX].size()))
		var normals = arrays[Mesh.ARRAY_NORMAL]
		for i in arrays[Mesh.ARRAY_VERTEX].size():
			var key := [_of[_shade.size()], Vector3i((normals[i] * 100.0).round()) if normals != null and not normals.is_empty() else Vector3i.ZERO]
			if not seen.has(key):
				seen[key] = _shade.size()
			_shade.append(seen[key])
		_surfaces.append([arrays, get_active_material(s), arrays[Mesh.ARRAY_TANGENT] != null and not arrays[Mesh.ARRAY_TANGENT].is_empty()])
	var flip := here.basis.determinant() < 0.0
	for s in _surfaces if flip else []:
		s[0][Mesh.ARRAY_INDEX].reverse()


## Every point of the welded mesh, where it is now.
func points_now() -> PackedVector3Array:
	var x := _solver.positions()
	var out := PackedVector3Array()
	if kind == Kind.CLOTH:
		out.resize(_of_its_own())
		for i in out.size():
			out[i] = Vector3(x[i * 4], x[i * 4 + 1], x[i * 4 + 2])
		return out
	out.resize(_inside.share.size() / 4)
	for i in out.size():
		var p := Vector3.ZERO
		for k in range(i * 4, i * 4 + 4):
			var c: int = _inside.hold[k] * 4
			p += Vector3(x[c], x[c + 1], x[c + 2]) * _inside.share[k]
		out[i] = p
	return out


func _show() -> void:
	var now := points_now()
	var normals := PackedVector3Array()
	normals.resize(_shade.size())
	var start := 0
	for s in _surfaces:
		var index: PackedInt32Array = s[0][Mesh.ARRAY_INDEX]
		for t in range(0, index.size(), 3):
			var a := now[_of[start + index[t]]]
			var up := (now[_of[start + index[t + 2]]] - a).cross(now[_of[start + index[t + 1]]] - a)      # Godot's front is clockwise
			for k in 3:
				normals[_shade[start + index[t + k]]] += up
		start += s[0][Mesh.ARRAY_VERTEX].size()
	var drawn := ArrayMesh.new()
	start = 0
	for s in _surfaces:
		var count: int = s[0][Mesh.ARRAY_VERTEX].size()
		var v := PackedVector3Array()
		var nrm := PackedVector3Array()
		v.resize(count)
		nrm.resize(count)
		for i in count:
			v[i] = now[_of[start + i]]
			nrm[i] = normals[_shade[start + i]].normalized()
		s[0][Mesh.ARRAY_VERTEX] = v
		s[0][Mesh.ARRAY_NORMAL] = nrm
		if s[2]:
			var tool := SurfaceTool.new()
			s[0][Mesh.ARRAY_TANGENT] = null
			tool.create_from_arrays(s[0])
			tool.generate_tangents()
			tool.commit(drawn)
		else:
			drawn.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, s[0])
		drawn.surface_set_material(drawn.get_surface_count() - 1, s[1])
		start += count
	mesh = drawn
