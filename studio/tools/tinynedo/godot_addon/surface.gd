extends RefCounted
## The surface of a MeshInstance3D, and where it is at this moment in the world: moved by its node, its blend shapes and its
## skeleton. It is worked out here because the GPU does it for drawing only, and a film's pre-roll asks before anything is
## drawn. Points that share a place are one point.

@warning_ignore_start("integer_division")      # meant: counts and indices

const Builder := preload("mesh_builder.gd")

var points := PackedVector3Array()             # at rest, in the mesh's own coordinates
var tris := PackedInt32Array()
var of := PackedInt32Array()                   # every vertex of the mesh, surface after surface -> its point
var skinned := false
var _node: Node3D                              # where it is, and
var _under := Transform3D.IDENTITY             # its place in that node
var _mesh: Mesh
var _shapes: MeshInstance3D                    # who has the weights of the blend shapes, or null
var _deltas := {}                              # blend shape -> how far it moves every point
var _skeleton: Skeleton3D
var _skin: Skin
var _per := 4                                  # bones per point
var _bones := PackedInt32Array()
var _weights := PackedFloat32Array()


## `own` is for a node that will draw something else from now on: its parent and its place there are remembered instead.
func _init(from: MeshInstance3D, own := false) -> void:
	_mesh = from.mesh
	_node = from
	if own:
		_node = from.get_parent() as Node3D
		_under = from.transform
	else:
		_shapes = from if from.get_blend_shape_count() > 0 else null
	var welded := Builder.weld(_mesh, Transform3D.IDENTITY)
	points = welded.points
	tris = welded.tris
	of = welded.of
	_skeleton = from.get_node_or_null(from.skeleton) as Skeleton3D if from.skeleton != NodePath() else null
	if _skeleton != null:
		_skin = from.skin if from.skin != null else _skeleton.create_skin_from_rest_transforms()
		_read_weights()


func _read_weights() -> void:
	var parts := []
	for s in _mesh.get_surface_count():
		var arrays := _mesh.surface_get_arrays(s)
		if arrays[Mesh.ARRAY_BONES] == null or arrays[Mesh.ARRAY_BONES].is_empty():
			return                               # part of it is not skinned: it goes with its node
		_per = maxi(_per, arrays[Mesh.ARRAY_BONES].size() / arrays[Mesh.ARRAY_VERTEX].size())
		parts.append(arrays)
	_bones.resize(points.size() * _per)
	_weights.resize(points.size() * _per)
	var at := 0
	for arrays in parts:
		var count: int = arrays[Mesh.ARRAY_VERTEX].size()
		var per: int = arrays[Mesh.ARRAY_BONES].size() / count
		for i in count:
			for k in per:
				_bones[of[at + i] * _per + k] = arrays[Mesh.ARRAY_BONES][i * per + k]
				_weights[of[at + i] * _per + k] = arrays[Mesh.ARRAY_WEIGHTS][i * per + k]
		at += count
	skinned = true


## Every point in the world. With `at_rest` the skeleton stands in its rest pose. With `only`, just those points are right.
func now(at_rest := false, only := PackedInt32Array()) -> PackedVector3Array:
	var out := points.duplicate()
	if _shapes != null and is_instance_valid(_shapes):
		for b in _shapes.get_blend_shape_count():
			var w := _shapes.get_blend_shape_value(b)
			if absf(w) > 1e-6:
				var by := _delta(b)
				for i in out.size():
					out[i] += by[i] * w
	var to := (place(_node) if _node != null else Transform3D.IDENTITY) * _under
	if not skinned:
		return to * out
	var bones: Array[Transform3D] = []
	for b in _skin.get_bind_count():
		var bone := _skin.get_bind_bone(b)
		if bone < 0:
			bone = _skeleton.find_bone(_skin.get_bind_name(b))
		var pose := Transform3D.IDENTITY
		if bone >= 0:
			pose = _skeleton.get_bone_global_rest(bone) if at_rest else _skeleton.get_bone_global_pose(bone)
		bones.append(to * pose * _skin.get_bind_pose(b))
	for i in (only if not only.is_empty() else PackedInt32Array(range(out.size()))):
		var p := Vector3.ZERO
		var sum := 0.0
		for k in range(i * _per, i * _per + _per):
			if _weights[k] > 0.0:
				p += (bones[_bones[k]] * out[i]) * _weights[k]
				sum += _weights[k]
		out[i] = p / sum if sum > 0.0 else to * out[i]
	return out


func _delta(b: int) -> PackedVector3Array:
	if not _deltas.has(b):
		var by := PackedVector3Array()
		by.resize(points.size())
		var at := 0
		for s in _mesh.get_surface_count():
			var moved: PackedVector3Array = _mesh.surface_get_blend_shape_arrays(s)[b][Mesh.ARRAY_VERTEX]
			var relative: bool = _mesh is ArrayMesh and _mesh.blend_shape_mode == Mesh.BLEND_SHAPE_MODE_RELATIVE
			for i in moved.size():
				by[of[at + i]] = moved[i] if relative else moved[i] - points[of[at + i]]
			at += moved.size()
		_deltas[b] = by
	return _deltas[b]


## Where a node is in the world. A BoneAttachment3D is asked by way of its skeleton: until the first frame is drawn, and so
## during a film's pre-roll, it is not at its bone yet.
static func place(node: Node3D) -> Transform3D:
	if node is BoneAttachment3D:
		var sk := (node.get_node_or_null(node.get_external_skeleton()) if node.get_use_external_skeleton() else node.get_parent()) as Skeleton3D
		if sk != null and sk.find_bone(node.bone_name) >= 0:
			return place(sk) * sk.get_bone_global_pose(sk.find_bone(node.bone_name))
	var up := node.get_parent() as Node3D
	return node.global_transform if up == null or node.top_level else place(up) * node.transform
