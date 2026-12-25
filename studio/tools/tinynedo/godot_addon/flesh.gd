@tool
class_name FastFlesh3D
extends Node
## Makes the skin of a character soft: it gives way where something touches it, comes out around a tight belt, and swings when
## the character lands. Put it under the MeshInstance3D of the body, or name that in `body`. The mesh keeps its materials, its
## skeleton and its animations. Clothes that lie on this mesh press into it.
##
## Godot can swing whole bones (SpringBoneSimulator3D), but nothing in it dents a skin. Without a GPU for it the character
## looks as it does without this node.

@warning_ignore_start("integer_division")      # meant: counts and indices

const World := preload("fast/world.gd")
const Parts := preload("fast/parts.gd")
const Pose := preload("fast/pose.gd")
const Quality := preload("quality.gd")

## How soft each part of a body is if `parts` does not say so: what a bone's name has in it, first match. leg_3 is a person's foot and
## an animal's leg below wrist or hock, leg_4 its paw.
const SOFT := [["thumb", 0.0], ["index", 0.0], ["middle", 0.0], ["ring", 0.0], ["pinky", 0.0], ["little", 0.0], ["finger", 0.0], ["toe", 0.0],
	["hand", 0.0], ["foot", 0.0], ["leg_3", 0.0], ["leg_4", 0.0], ["eye", 0.0], ["jaw", 0.3], ["head", 0.3], ["neck", 0.3],
	["forearm", 0.35], ["lowerarm", 0.35], ["arm_2", 0.35], ["shoulder", 0.4], ["clavicle", 0.4], ["arm", 0.6],
	["shin", 0.45], ["calf", 0.45], ["lowerleg", 0.45], ["leg_2", 0.45], ["thigh", 0.9], ["leg", 0.9]]

const REST := &"tinynedo_rest"

## The body. Empty: the node this one is under.
@export_node_path("MeshInstance3D") var body := NodePath()
@export_group("How soft")
## 0 is hard, 1 as soft as fat.
@export_range(0.0, 1.0, 0.01) var softness := 1.0:
	set(v):
		softness = v
		_again()
## How deep something can press in, in metres, before it meets the bone. Thin limbs give less by themselves.
@export_range(0.0, 0.2, 0.001, "or_greater") var max_depth := 0.04:
	set(v):
		max_depth = v
		_again()
## Softer or harder for the bones whose names begin so, 0 to 1. Without it, a head, hands and feet are hard or nearly so.
@export var parts: Dictionary[String, float] = {}:
	set(v):
		parts = v
		_again()
## A colour of the mesh's vertices that says how soft it is there: 0 is hard. It multiplies the rest.
@export_enum("None", "Red", "Green", "Blue", "Alpha") var painted := 0
## How hard it is to press in. Does not change how it swings.
@export_range(0.1, 50.0, 0.1, "or_greater") var firmness := 3.0:
	set(v):
		firmness = v
		_again()
## How far a dent reaches around what presses, in metres.
@export_range(0.0, 0.2, 0.001, "or_greater") var reach := 0.025:
	set(v):
		reach = v
		_again()
## How much of what is pressed in comes out around it. 1: all of it, as in flesh; 0: as in foam.
@export_range(0.0, 1.0, 0.01) var bulge := 0.8:
	set(v):
		bulge = v
		_again()
@export_range(0.0, 1.0, 0.01) var friction := 0.5:
	set(v):
		friction = v
		_again()
@export_group("How it swings")
## Swings in a second, of the softest parts. Harder ones swing faster.
@export_range(0.5, 20.0, 0.1, "or_greater") var swing := 4.0:
	set(v):
		swing = v
		_again()
## 0 swings for ever, 1 not at all.
@export_range(0.0, 2.0, 0.01) var damping := 0.3:
	set(v):
		damping = v
		_again()
@export_group("Contact")
@export_flags_3d_physics var collision_layer := 1
## What can press into it. The character's own capsule, its ragdoll and what hangs on its bones never do.
@export_flags_3d_physics var collision_mask := 1
## Metres between the points that are computed. Smaller shows finer dents and costs more. 0: 2.5 cm.
@export_range(0.0, 0.1, 0.001, "or_greater") var cell := 0.0
## Small steps in a tick.
@export_range(1, 30) var precision := 4
## 0: as FastQuality and the project settings say. Otherwise this node's own, 0.1 to 2, see FastQuality.
@export_range(0.0, 2.0, 0.05) var quality := 0.0

var error := ""                                # why it is not soft, or ""
var _mesh_node: MeshInstance3D
var _mesh: Mesh
var _own: ArrayMesh                            # drawn in its place, the GPU writes into it
var _flesh: World.Flesh
var _world: Node
var _rest_weight := 0.0                        # of REST, see keep()
var _made := {}                                # what the properties are turned into numbers with


func _ready() -> void:
	if not Engine.is_editor_hint():
		start.call_deferred()


func _enter_tree() -> void:
	if is_node_ready() and not Engine.is_editor_hint():
		start.call_deferred()


func _exit_tree() -> void:
	stop()


func on_gpu() -> bool:
	return _flesh != null and error == ""


## Again with the mesh and the properties as they are now.
func start() -> void:
	stop()
	if not is_inside_tree() or has_meta("replayed"):      # FastReplay3D shows what it has recorded
		return
	error = _start()
	if error != "":
		push_warning("%s stays hard: %s" % [name, error])
		stop()
	else:
		RenderingServer.frame_pre_draw.connect(_keep)


func _keep() -> void:
	if _own != null and is_instance_valid(_mesh_node):
		_rest_weight = keep(_mesh_node, _own, _rest_weight)


## The mesh is as it was without this node.
func stop() -> void:
	if RenderingServer.frame_pre_draw.is_connected(_keep):
		RenderingServer.frame_pre_draw.disconnect(_keep)
	_rest_weight = 0.0
	if _flesh != null and is_instance_valid(_world):
		_world.remove(_flesh)
	_flesh = null
	if _own != null and is_instance_valid(_mesh_node) and _mesh_node.is_inside_tree():
		_show(_mesh_node.mesh)
	_own = null


func _start() -> String:
	_mesh_node = (get_parent() if body.is_empty() else get_node_or_null(body)) as MeshInstance3D
	if _mesh_node == null or _mesh_node.mesh == null:
		return "it is not under a MeshInstance3D with a mesh, and `body` names none"
	if _mesh_node is SoftBody3D:
		return "a SoftBody3D is soft already"
	var why := World.why_not()
	if why != "":
		return why
	_mesh = _mesh_node.mesh
	var topo := Parts.of_mesh(_mesh, false)
	if topo.tris.is_empty():
		return "its mesh has no triangles"
	var pose := Pose.new(_mesh_node)
	var scale_ := pose.place().basis.get_scale().x
	var size := (cell if cell > 0.0 else 0.025) / sqrt(Quality.now(quality))
	var less := Parts.coarse(topo, size, scale_)
	var soft := _soft(topo, pose, less[0], scale_)
	# the soft points first, so that the rest is left out of everything
	var order := PackedInt32Array()
	for e in soft.how.size():
		if soft.deep[e] > 0.0:
			order.append(e)
	var count := order.size()
	if count == 0:
		return "no part of it is soft"
	for e in soft.how.size():
		if soft.deep[e] <= 0.0:
			order.append(e)
	var to := PackedInt32Array()
	to.resize(order.size())
	var only := PackedInt32Array()
	var how := PackedFloat32Array()
	var deep := PackedFloat32Array()
	for e in order.size():
		to[order[e]] = e
		only.append(less[0][order[e]])
		how.append(soft.how[order[e]])
		deep.append(soft.deep[order[e]])
	var tris := PackedInt32Array()
	for e: int in less[1]:
		tris.append(to[e])
	var ground := World.Follow.new()
	ground.pose = pose
	ground.size = size
	ground.skin = pose.skin_rows(topo, only)
	ground.bends = pose.bends(topo, only)
	ground.tris = tris
	_flesh = World.Flesh.new()
	_flesh.ground = ground
	_flesh.count = count
	_made = {"how": how, "deep": deep, "scale": scale_}
	_around(topo, only, tris, scale_)
	_numbers()
	_draw_mesh(topo, only, tris, less[2], to)
	_flesh.substeps = Quality.steps(precision, Quality.now(quality), 2, 30)
	_flesh.layer = collision_layer
	_flesh.mask = collision_mask
	_flesh.exclude = _own_bodies(pose.skeleton)
	if pose.skeleton != null and _mesh_node.get_skin_reference() != null:
		_flesh.bones = _mesh_node.get_skin_reference().get_skeleton()
	_world = World.of(_mesh_node)
	if _world.error != "":
		return _world.error
	_world.add(_flesh)
	return ""


## The character's own capsule is around all of it; its ragdoll and the hit boxes on its bones are inside.
func _own_bodies(skeleton: Skeleton3D) -> Array[RID]:
	var out: Array[RID] = []
	var up: Node = _mesh_node
	while up != null:
		if up is CollisionObject3D:
			out.append(up.get_rid())
		up = up.get_parent()
	if skeleton != null:
		for b: CollisionObject3D in skeleton.find_children("*", "CollisionObject3D", true, false):
			out.append(b.get_rid())
	return out


## How soft what hangs on a bone is, by the bone's name in small letters.
static func how_soft(bone: String) -> float:
	var at := bone.find("leg")
	if at >= 0:                                # leg1_1_l, leg1_2_l: the legs of an insect, a shell with nothing soft on it
		var rest := bone.substr(at + 3).split("_")
		if rest.size() > 1 and rest[0].is_valid_int() and rest[1].is_valid_int():
			return 0.0
	for x in SOFT:
		if bone.contains(x[0]):
			return x[1]
	return 1.0


## How soft each point is, 0 to 1, and how deep it can go: not further than a part of the way to the bone it hangs on.
func _soft(topo: Dictionary, pose: Pose, only: PackedInt32Array, scale_: float) -> Dictionary:
	var out := {"how": PackedFloat32Array(), "deep": PackedFloat32Array()}
	var rows := pose.skin_rows(topo, only)
	var of_bone := PackedFloat32Array()
	var lines := []                            # of every bone, in the mesh as it was made: from, to
	if pose.skeleton != null:
		for k in pose._of.size():
			var b: int = pose._of[k]
			var what := pose.skeleton.get_bone_name(b).to_lower() if b >= 0 else ""
			var s := how_soft(what)
			for x: String in parts:
				if what.begins_with(x.to_lower()):
					s = parts[x]
			of_bone.append(s)
			var next := Vector3.ZERO           # to the middle of its children
			var children := pose.skeleton.get_bone_children(b) if b >= 0 else PackedInt32Array()
			for c in children:
				next += pose.skeleton.get_bone_rest(c).origin / children.size()
			var back: Transform3D = pose._binds[k].affine_inverse()
			lines.append([back.origin, back * next])
	# where a bone has none after it, it goes to the furthest point that hangs on it. Of a forearm without a hand the hand is
	# hard, and of a shin without a foot the foot
	var ends := {}
	if pose.skeleton != null:
		for k in pose._of.size():
			var b: int = pose._of[k]
			if b >= 0 and pose.skeleton.get_bone_children(b).is_empty():
				var what := pose.skeleton.get_bone_name(b).to_lower()
				ends[k] = 0.55 if what.contains("arm") else (0.82 if what.contains("leg") or what.contains("shin") or what.contains("calf") else 2.0)
		for e in only.size() if not ends.is_empty() else 0:
			for x in 8:
				var k := int(rows[e * 20 + 4 + x])
				if rows[e * 20 + 12 + x] > 0.5 and ends.has(k) and lines[k][0].distance_squared_to(topo.points[only[e]]) > lines[k][0].distance_squared_to(lines[k][1]):
					lines[k][1] = topo.points[only[e]]
	var paint := PackedFloat32Array()
	if painted > 0:
		paint.resize(topo.points.size())
		paint.fill(1.0)
		var at := 0
		for s in _mesh.get_surface_count():
			var arrays := _mesh.surface_get_arrays(s)
			if arrays[Mesh.ARRAY_COLOR] != null:
				for v in arrays[Mesh.ARRAY_COLOR].size():
					paint[topo.of[at + v]] = arrays[Mesh.ARRAY_COLOR][v][painted - 1]
			at += arrays[Mesh.ARRAY_VERTEX].size()
	for e in only.size():
		var how := 0.0
		var far := INF
		var p: Vector3 = topo.points[only[e]]
		if of_bone.is_empty():
			how = 1.0
		for x in 8 if not of_bone.is_empty() else 0:
			var w := rows[e * 20 + 12 + x]
			if w > 0.0:
				var b := int(rows[e * 20 + 4 + x])
				var share := 1.0
				if ends.has(b) and ends[b] < 1.0:
					var way: Vector3 = lines[b][1] - lines[b][0]
					share = 1.0 - smoothstep(ends[b] - 0.08, ends[b], (p - lines[b][0]).dot(way) / maxf(way.length_squared(), 1.0e-12))
				how += w * of_bone[b] * share
				if w > 0.3:
					far = minf(far, p.distance_to(Geometry3D.get_closest_point_to_segment(p, lines[b][0], lines[b][1])))
		how *= softness * (paint[only[e]] if painted > 0 else 1.0)
		var deep := minf(max_depth * how, 0.5 * far * scale_)
		out.how.append(how)
		out.deep.append(deep if deep >= 0.0005 else 0.0)
	return out


## The neighbours and the triangles of every soft point, and how much skin it stands for.
func _around(topo: Dictionary, only: PackedInt32Array, tris: PackedInt32Array, scale_: float) -> void:
	var near := []
	var faces := []
	var area := PackedFloat32Array()
	var gap := PackedFloat32Array()
	area.resize(_flesh.count)
	for e in _flesh.count:
		near.append({})
		faces.append(PackedInt32Array())
	for t in range(0, tris.size(), 3):
		var a: Vector3 = topo.points[only[tris[t]]]
		var full: float = (topo.points[only[tris[t + 1]]] - a).cross(topo.points[only[tris[t + 2]]] - a).length() * 0.5 * scale_ * scale_
		for c in 3:
			var e := tris[t + c]
			if e < _flesh.count:
				area[e] += full / 3.0
				near[e][tris[t + (c + 1) % 3]] = true
				near[e][tris[t + (c + 2) % 3]] = true
				faces[e].append(tris[t + (c + 1) % 3])
				faces[e].append(tris[t + (c + 2) % 3])
	var ring := PackedInt32Array()
	var from := []
	for e in _flesh.count:
		var sum := 0.0
		for o: int in near[e]:
			sum += topo.points[only[e]].distance_to(topo.points[only[o]]) * scale_
		gap.append(maxf(sum / maxi(near[e].size(), 1), 1.0e-4))
		var at := ring.size()
		ring.append_array(PackedInt32Array(near[e].keys()))
		var mid := ring.size()
		ring.append_array(faces[e])
		from.append([at, mid, mid, ring.size()])
	_flesh.ring = ring
	_made["area"] = area
	_made["gap"] = gap
	_made["from"] = from


## The properties as the shader wants them, see `Flesh` in flesh.comp.
func _numbers() -> void:
	var rows := StreamPeerBuffer.new()
	var mass := PackedFloat32Array()
	for e in _flesh.count:
		var deep: float = _made.deep[e]
		var turns := TAU * swing / sqrt(maxf(_made.how[e], 0.1))
		var gap: float = _made.gap[e]
		for x: float in [turns * turns, 4.0 * pow(reach * turns / gap, 2.0), deep, 2.0 * damping * turns, bulge, 1.0 / (1.0 + 4.0 * pow(1.5 * reach / gap, 2.0)), friction, 0.0]:
			rows.put_float(x)
		for x: int in _made.from[e]:
			rows.put_u32(x)
		# as much flesh as there is above the bone, at 1000 kg/m³. That it is harder to press in than to swing is its firmness
		mass.append(1.0 / maxf(_made.area[e] * 1.5 * deep * 1000.0 * firmness, 1.0e-6))
	_flesh.rows = rows.data_array
	_flesh.inv_mass = mass


## A property has changed while it runs. How soft each part is needs the mesh again, the rest does not.
func _again() -> void:
	if _flesh == null or not is_inside_tree():
		return
	set_process(true)
	_made["old"] = true


func _process(_dt: float) -> void:
	if _flesh == null or Engine.is_editor_hint():
		return
	if not is_instance_valid(_mesh_node) or _mesh_node.mesh != _mesh:
		start()
		return
	if _made.has("old"):
		_made.erase("old")
		var pose: Pose = _flesh.ground.pose
		var topo := Parts.of_mesh(_mesh, false)
		var only := PackedInt32Array()
		for e in _flesh.count:
			only.append(int(_made.only[e]))
		var soft := _soft(topo, pose, only, _made.scale)
		_made.how = soft.how
		_made.deep = soft.deep
		for e in _flesh.count:
			_made.deep[e] = maxf(_made.deep[e], 1.0e-5)
		_numbers()
		_flesh.changed = true
	for s in _own.get_surface_count():
		if _own.surface_get_material(s) != _mesh.surface_get_material(s):
			_own.surface_set_material(s, _mesh.surface_get_material(s))
	_flesh.layer = collision_layer
	_flesh.mask = collision_mask
	_flesh.substeps = Quality.steps(precision, Quality.now(quality), 2, 30)


## The mesh that is drawn: a copy the GPU may write into, with everything the node's own has. And for every vertex near something
## soft the triangle of the computed points it is on.
func _draw_mesh(topo: Dictionary, only: PackedInt32Array, tris: PackedInt32Array, group: PackedInt32Array, to: PackedInt32Array) -> void:
	_made["only"] = only
	var around := []                           # computed point -> its triangles
	around.resize(only.size())
	for e in only.size():
		around[e] = PackedInt32Array()
	var flat: Array[Basis] = []                # of every triangle: turns a place into shares of its second and third point, and a height
	for t in tris.size() / 3:
		var a: Vector3 = topo.points[only[tris[t * 3]]]
		var x: Vector3 = topo.points[only[tris[t * 3 + 1]]] - a
		var y: Vector3 = topo.points[only[tris[t * 3 + 2]]] - a
		var n := x.cross(y)
		flat.append(Basis(x, y, n / maxf(sqrt(n.length()), 1.0e-12)).inverse() if n.length() > 1.0e-14 else Basis())
		for c in 3:
			around[tris[t * 3 + c]].append(t)
	var on := []                               # point of the mesh -> [three computed points, their shares], or null
	on.resize(topo.points.size())
	var points: PackedVector3Array = topo.points
	for i in topo.points.size():
		var e := to[group[i]]
		var best := -INF
		var it := []
		for t: int in around[e]:
			var a := tris[t * 3]
			var b := tris[t * 3 + 1]
			var c := tris[t * 3 + 2]
			if a >= _flesh.count and b >= _flesh.count and c >= _flesh.count:
				continue
			var s: Vector3 = flat[t] * (points[i] - points[only[a]])
			var fits := minf(minf(s.x, s.y), minf(1.0 - s.x - s.y, 0.0)) - 0.1 * absf(s.z)
			if fits > best:
				best = fits
				var u := Vector3(1.0 - s.x - s.y, s.x, s.y).max(Vector3.ZERO)
				u /= u.x + u.y + u.z
				it = [a, b, c, u.x, u.y]
		if not it.is_empty():
			on[i] = it
	_own = copy(_mesh)
	var fine := StreamPeerBuffer.new()
	var many := 0
	var base := 0
	for s in _mesh.get_surface_count():
		var arrays := _mesh.surface_get_arrays(s)
		var count: int = arrays[Mesh.ARRAY_VERTEX].size()
		var kind: int = _mesh.surface_get_primitive_type(s) if _mesh is ArrayMesh else Mesh.PRIMITIVE_TRIANGLES
		var first := many
		var normals = arrays[Mesh.ARRAY_NORMAL]
		var places: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var of: PackedInt32Array = topo.of
		if kind == Mesh.PRIMITIVE_TRIANGLES and normals != null and normals.size() == count:
			var turned: PackedVector3Array = normals
			for v in count:
				var it = on[of[base + v]]
				if it != null:
					var p := places[v]
					var n := turned[v]
					fine.put_float(p.x)
					fine.put_float(p.y)
					fine.put_float(p.z)
					fine.put_float(0.0)
					fine.put_float(n.x)
					fine.put_float(n.y)
					fine.put_float(n.z)
					fine.put_float(v)
					fine.put_u32(it[0])
					fine.put_u32(it[1])
					fine.put_u32(it[2])
					fine.put_u16(roundi(it[3] * 65535.0))
					fine.put_u16(roundi(it[4] * 65535.0))
					many += 1
		if many > first:
			_flesh.surfaces.append([RenderingServer.mesh_surface_get_vertex_buffer_rd_rid(_own.get_rid(), s), count, first, many - first, s])
		base += count
	_flesh.fine = fine.data_array
	_show(_own)


## The same mesh, and the GPU may write into it. Godot mixes the blend shapes of an imported mesh as shares: what is not theirs is
## the mesh itself, so a dent in it would fade as they come on, and stand out when they are more than 1 together. One more shape,
## the mesh as it is without a dent, takes away as much as all others give: then the dent stays whole. See keep().
static func copy(mesh: Mesh) -> ArrayMesh:
	var out := ArrayMesh.new()
	var made := mesh as ArrayMesh              # null for a box, a ball and so on
	if made != null:
		out.blend_shape_mode = made.blend_shape_mode
		for k in made.get_blend_shape_count():
			out.add_blend_shape(made.get_blend_shape_name(k))
		if _shares(made):
			out.add_blend_shape(REST)
	for s in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(s)
		var flags: int = Mesh.ARRAY_FLAG_USE_STORAGE_BUFFER
		var kind := Mesh.PRIMITIVE_TRIANGLES
		if made != null:
			kind = made.surface_get_primitive_type(s)
			flags |= made.surface_get_format(s) & (0xfff << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT | Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS)
		var shapes: Array[Array] = []
		if made != null:
			shapes = made.surface_get_blend_shape_arrays(s)
		if made != null and _shares(made):
			shapes.append([arrays[Mesh.ARRAY_VERTEX], arrays[Mesh.ARRAY_NORMAL], arrays[Mesh.ARRAY_TANGENT]])
			shapes[-1].resize(shapes[0].size())
		out.add_surface_from_arrays(kind, arrays, shapes,
				_lods(mesh, s, arrays[Mesh.ARRAY_VERTEX].size()), flags)
		out.surface_set_material(s, mesh.surface_get_material(s))
	return out


static func _shares(mesh: ArrayMesh) -> bool:
	return mesh.get_blend_shape_count() > 0 and mesh.blend_shape_mode == Mesh.BLEND_SHAPE_MODE_NORMALIZED


## Before every picture: gives REST its weight, for `mesh` from copy() that `node` draws. `was` is what this gave the last time.
static func keep(node: MeshInstance3D, mesh: ArrayMesh, was: float) -> float:
	var last := mesh.get_blend_shape_count() - 1
	if last < 0 or mesh.get_blend_shape_name(last) != REST:
		return 0.0
	var sum := 0.0
	for k in last:
		sum += node.get_blend_shape_value(k)
	if sum != was:
		RenderingServer.instance_set_blend_shape_weight(node.get_instance(), last, -sum)
	return sum


## The levels of detail an imported mesh has, as add_surface_from_arrays() wants them.
static func _lods(mesh: Mesh, s: int, vertices: int) -> Dictionary:
	var out := {}
	if mesh is ArrayMesh:
		for l: Dictionary in RenderingServer.mesh_get_surface(mesh.get_rid(), s).get("lods", []):
			var bytes: PackedByteArray = l.index_data
			var index := PackedInt32Array()
			if vertices <= 65536:
				for k in bytes.size() / 2:
					index.append(bytes.decode_u16(k * 2))
			else:
				index = bytes.to_int32_array()
			out[l.edge_length] = index
	return out


## What the node draws. Another mesh makes the instance forget the materials set for its surfaces, and its blend shapes.
func _show(mesh: Mesh) -> void:
	draw(_mesh_node, mesh)


static func draw(node: MeshInstance3D, mesh: Mesh) -> void:
	RenderingServer.instance_set_base(node.get_instance(), mesh.get_rid() if mesh != null else RID())
	for s in node.get_surface_override_material_count():
		if node.get_surface_override_material(s) != null:
			RenderingServer.instance_set_surface_override_material(node.get_instance(), s, node.get_surface_override_material(s).get_rid())
	for k in node.get_blend_shape_count():
		RenderingServer.instance_set_blend_shape_weight(node.get_instance(), k, node.get_blend_shape_value(k))
