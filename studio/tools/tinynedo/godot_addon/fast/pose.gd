extends RefCounted
## Where the bones of a skinned mesh are, after everything that changes them (animation, IK, spring bones), or where a mesh
## without a skeleton is. And which bones move which of its points.

const Parts := preload("parts.gd")

var node: MeshInstance3D
var skeleton: Skeleton3D
var skin: Skin
var bones: Array[Transform3D] = []             # in the skeleton's coordinates, times the bind pose
var first := 0                                 # its first row in the world's buffer
var _binds: Array[Transform3D] = []
var _of := PackedInt32Array()
var _fresh := false
var _trunk := PackedByteArray()                # 1: from the root to where the first limbs part
var _main := -1                                # the bind that moves most of its points


func _init(of: MeshInstance3D) -> void:
	node = of
	skeleton = of.get_node_or_null(of.skeleton) as Skeleton3D if not of.skeleton.is_empty() else null
	if skeleton == null or not has_bones(of.mesh):
		skeleton = null
		return
	skin = of.skin if of.skin != null else skeleton.create_skin_from_rest_transforms()
	for b in skin.get_bind_count():
		var bone := skin.get_bind_bone(b)
		if bone < 0:
			bone = skeleton.find_bone(skin.get_bind_name(b))
		_of.append(bone)
		_binds.append(skin.get_bind_pose(b))
	skeleton.skeleton_updated.connect(_updated)
	_updated()


static func has_bones(mesh: Mesh) -> bool:
	return mesh is ArrayMesh and mesh.get_surface_count() > 0 and mesh.surface_get_format(0) & Mesh.ARRAY_FORMAT_BONES != 0


## Asked while the skeleton still has what its modifiers made of it: afterwards it forgets that.
func _updated() -> void:
	bones.resize(_of.size())
	for b in _of.size():
		bones[b] = skeleton.get_bone_global_pose(_of[b]) * _binds[b] if _of[b] >= 0 else Transform3D.IDENTITY


func count() -> int:
	return maxi(_of.size(), 1)


func place() -> Transform3D:
	return skeleton.global_transform if skeleton != null else node.global_transform


## Where most of the mesh is and how it is turned. Many clips move the character with its bones while the skeleton stays where it is.
func whereabouts() -> Transform3D:
	if skeleton == null or bones.is_empty():
		return place()
	if _main < 0:
		var sum := PackedFloat32Array()
		sum.resize(bones.size())
		for s in node.mesh.get_surface_count():
			var arrays := node.mesh.surface_get_arrays(s)
			if arrays[Mesh.ARRAY_BONES] == null or arrays[Mesh.ARRAY_BONES].is_empty():
				continue
			var b: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
			var w: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
			var per: int = b.size() / arrays[Mesh.ARRAY_VERTEX].size()
			var step := maxi(1, b.size() / per / 1000) * per      # some 1,000 of its points will do
			for v in range(0, b.size(), step):
				for x in per:
					sum[b[v + x]] += w[v + x]
		_main = 0
		for b in sum.size():
			if sum[b] > sum[_main]:
				_main = b
	return place() * bones[_main]


## Three rows for every bone, in the world. `into` 0 is the rest pose, 1 the pose it is in, and between them it is on its way.
## That is for the limbs: the trunk is where it will be from the beginning, or a clip with the place of the character in its bones
## would drag the clothes through the room.
func rows(out: PackedFloat32Array, into := 1.0) -> void:
	var to := place()
	if skeleton != null and into < 1.0:
		var all: Array[Transform3D] = []
		all.resize(skeleton.get_bone_count())
		var done := PackedByteArray()
		done.resize(all.size())
		for b in _of.size():
			_rows(out, to * (_on_the_way(_of[b], into, all, done) * _binds[b] if _of[b] >= 0 else Transform3D.IDENTITY))
		return
	if skeleton == null:
		_rows(out, to)
		return
	for b in bones:
		_rows(out, to * b)


func _on_the_way(b: int, into: float, all: Array[Transform3D], done: PackedByteArray) -> Transform3D:
	if not done[b]:
		if _trunk.is_empty():
			_find_trunk()
		var one := skeleton.get_bone_pose(b) if _trunk[b] == 1 else skeleton.get_bone_rest(b).interpolate_with(skeleton.get_bone_pose(b), into)
		var up := skeleton.get_bone_parent(b)
		all[b] = _on_the_way(up, into, all, done) * one if up >= 0 else one
		done[b] = 1
	return all[b]


func _find_trunk() -> void:
	_trunk.resize(skeleton.get_bone_count())
	for root in skeleton.get_parentless_bones():
		var b := root
		_trunk[b] = 1
		while skeleton.get_bone_children(b).size() == 1:
			b = skeleton.get_bone_children(b)[0]
			_trunk[b] = 1


func _rows(out: PackedFloat32Array, t: Transform3D) -> void:
	for r in 3:
		out.append(t.basis.x[r])
		out.append(t.basis.y[r])
		out.append(t.basis.z[r])
		out.append(t.origin[r])


## Where its bones are now, as a box around them.
func box() -> AABB:
	if skeleton == null:
		return node.global_transform * node.mesh.get_aabb()
	var to := place()
	var out := AABB(to * skeleton.get_bone_global_pose(0).origin, Vector3.ZERO)
	for b in skeleton.get_bone_count():
		out = out.expand(to * skeleton.get_bone_global_pose(b).origin)
	return out


## For points of the mesh, as Parts.of_mesh() counts them: place at rest, which point of the body, up to 8 bones and weights.
func skin_rows(topo: Dictionary, only: PackedInt32Array) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	out.resize(only.size() * 20)
	var vertex := PackedInt32Array()           # point -> a vertex of it
	vertex.resize(topo.points.size())
	for v in range(topo.of.size() - 1, -1, -1):
		vertex[topo.of[v]] = v
	var arrays := []
	var from := PackedInt32Array()
	var at := 0
	for s in node.mesh.get_surface_count():
		arrays.append(node.mesh.surface_get_arrays(s))
		from.append(at)
		at += arrays[-1][Mesh.ARRAY_VERTEX].size()
	for k in only.size():
		var p: Vector3 = topo.points[only[k]]
		out[k * 20] = p.x
		out[k * 20 + 1] = p.y
		out[k * 20 + 2] = p.z
		out[k * 20 + 3] = k
		var v := vertex[only[k]]
		var s := from.size() - 1
		while from[s] > v:
			s -= 1
		v -= from[s]
		var b = arrays[s][Mesh.ARRAY_BONES]
		if skeleton == null or b == null or b.is_empty():
			out[k * 20 + 12] = 1.0
			continue
		var w: PackedFloat32Array = arrays[s][Mesh.ARRAY_WEIGHTS]
		var per: int = b.size() / arrays[s][Mesh.ARRAY_VERTEX].size()
		var sum := 0.0
		for x in per:
			sum += w[v * per + x]
		for x in mini(per, 8):
			out[k * 20 + 4 + x] = b[v * per + x]
			out[k * 20 + 12 + x] = w[v * per + x] / maxf(sum, 1e-6)
	return out


## What the blend shapes of the mesh do to the points of skin_rows(): [for each of them its first entry and the one after its last,
## the entries: way (3), blend shape]. Empty if it has none. `needed`: only for these of the points.
func bends(topo: Dictionary, only: PackedInt32Array, needed := PackedInt32Array()) -> Array:
	var shapes := node.get_blend_shape_count()
	if shapes == 0:
		return []
	var vertex := PackedInt32Array()           # point -> a vertex of it, the same as in skin_rows()
	vertex.resize(topo.points.size())
	for v in range(topo.of.size() - 1, -1, -1):
		vertex[topo.of[v]] = v
	var relative: bool = not node.mesh is ArrayMesh or node.mesh.blend_shape_mode == Mesh.BLEND_SHAPE_MODE_RELATIVE
	var here := []                             # shape -> where every vertex goes, all surfaces after each other
	for k in shapes:
		here.append(PackedVector3Array())
	for s in node.mesh.get_surface_count():
		var all := node.mesh.surface_get_blend_shape_arrays(s)
		for k in shapes:
			here[k].append_array(all[k][Mesh.ARRAY_VERTEX])
	var from := PackedFloat32Array()
	from.resize(only.size() * 2)
	var entries := PackedFloat32Array()
	for e in (needed if not needed.is_empty() else PackedInt32Array(range(only.size()))):
		var v := vertex[only[e]]
		var p: Vector3 = Vector3.ZERO if relative else topo.points[only[e]]
		from[e * 2] = entries.size() / 4
		for k in shapes:
			var d: Vector3 = here[k][v] - p
			if d.length_squared() > 1.0e-10:   # a hundredth of a millimetre
				entries.append(d.x)
				entries.append(d.y)
				entries.append(d.z)
				entries.append(k)
		from[e * 2 + 1] = entries.size() / 4
	return [from, entries]


## How far each blend shape is on now.
func weights() -> PackedFloat32Array:
	var out := PackedFloat32Array()
	for k in node.get_blend_shape_count():
		out.append(node.get_blend_shape_value(k))
	return out


## Every point at this moment, on the CPU: only for the start and for tests.
func points(rows_: PackedFloat32Array, bends_ := []) -> PackedVector3Array:
	var out := PackedVector3Array()
	var on := weights() if not bends_.is_empty() else PackedFloat32Array()
	var to := place()
	var b: Array[Transform3D] = []
	if skeleton == null:
		b.append(to)
	for x in bones:
		b.append(to * x)
	for k in rows_.size() / 20:
		var p := Vector3(rows_[k * 20], rows_[k * 20 + 1], rows_[k * 20 + 2])
		for x in range(bends_[0][k * 2], bends_[0][k * 2 + 1]) if not on.is_empty() else []:
			p += on[int(bends_[1][x * 4 + 3])] * Vector3(bends_[1][x * 4], bends_[1][x * 4 + 1], bends_[1][x * 4 + 2])
		var q := Vector3.ZERO
		for x in 8:
			if rows_[k * 20 + 12 + x] > 0.0:
				q += b[int(rows_[k * 20 + 4 + x])] * p * rows_[k * 20 + 12 + x]
		out.append(q)
	return out
