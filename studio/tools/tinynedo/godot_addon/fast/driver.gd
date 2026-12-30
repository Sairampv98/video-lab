extends Node
## Lets the GPU do what a SoftBody3D does. The node stays what it is: its properties, pins, attachments, collision layers and
## materials are read from it all the time, so scenes and scripts need no change. Godot's own body waits in a space that
## never runs; give_back() lets it go on from where the GPU has left it.

const World := preload("world.gd")
const Wet := preload("wet.gd")
const Quality := preload("../quality.gd")
const Parts := preload("parts.gd")
const Pose := preload("pose.gd")
const StandIn := preload("stand_in.gd")
const OVER := &"tinynedo_over"              # meta of a mesh that is worn over the cloth, a belt: the cloth does not lie on it

static var _parked := RID()                    # the space that never runs, there as long as somebody waits in it
static var _waiting := 0

var body: SoftBody3D
var soft: World.Soft
var world: Node
var error := ""
var _mesh: Mesh                                # of the node
var _darker := 0.0                             # how much darker it is where it is wet
var _over: ShaderMaterial
var _damp := false                             # and whether that is drawn now
var _own: ArrayMesh                            # drawn in its place, the GPU writes into it
var _was: Array = []                           # three points of Godot's body: they tell when somebody moves the node
var _three := PackedInt32Array()
var _params := []
var _ticks := 0
var _here := false                             # Godot's body waits in the parked space
var _stand: StandIn                            # what rays and areas find


func _init(of: SoftBody3D) -> void:
	body = of
	name = "GPU"
	process_physics_priority = 999             # after what it is held by, before the world


func _ready() -> void:
	error = World.why_not()
	if error == "":
		error = _take()
	if error != "":
		_leave()


func _exit_tree() -> void:
	if soft != null:
		if is_instance_valid(world):
			world.remove(soft)
		soft = null
	_unpark(RID())
	queue_free()                               # if the body comes back into the tree, it gets a new one


## Godot's own simulation goes on from here.
func give_back() -> void:
	if soft == null:
		return
	var rid := body.get_physics_rid()
	var points: PackedVector3Array = world.points_of(soft)
	_unpark(body.get_world_3d().space)
	for v in soft.topo.of.size():
		if v < body.get_point_count():
			PhysicsServer3D.soft_body_move_point(rid, v, points[soft.topo.of[v]])
	_leave()


## The node is as it was without the GPU.
func _leave() -> void:
	_unpark(body.get_world_3d().space)
	_base(body.mesh)
	RenderingServer.instance_set_custom_aabb(body.get_instance(), body.custom_aabb)
	if _damp:
		_show_wet(false)
	_handler(true)
	if soft != null and is_instance_valid(world):
		world.remove(soft)
	soft = null
	queue_free()


func _unpark(into: RID) -> void:
	_no_stand()
	if not _here:
		return
	_here = false
	PhysicsServer3D.soft_body_set_space(body.get_physics_rid(), into)
	_waiting -= 1
	if _waiting == 0 and _parked.is_valid():
		PhysicsServer3D.free_rid(_parked)
		_parked = RID()


func _take() -> String:
	_mesh = body.mesh
	if _mesh == null or _mesh.get_surface_count() == 0:
		return "it has no mesh"
	var topo := Parts.of_mesh(_mesh)
	if topo.tris.is_empty():
		return "its mesh has no triangles"
	soft = World.Soft.new()
	soft.topo = topo
	var rid := body.get_physics_rid()
	var at := body.global_transform
	soft.rest = Transform3D(at.basis, Vector3.ZERO) * topo.points
	if body.top_level and at == Transform3D.IDENTITY and _godot_has_it(rid):
		soft.points = topo.points.duplicate()  # Godot has already put the place of the node into its points
		for v in mini(topo.of.size(), body.get_point_count()):
			soft.points[topo.of[v]] = PhysicsServer3D.soft_body_get_point_global_position(rid, v)
	else:
		soft.points = at * topo.points
	if not _parked.is_valid():
		_parked = PhysicsServer3D.space_create()
	if not _here:
		_here = true
		_waiting += 1
		PhysicsServer3D.soft_body_set_space(rid, _parked)
	_choose_three()
	_wear()
	soft.inv_mass = PackedFloat32Array()
	soft.inv_mass.resize(topo.points.size())
	_params = []                               # another mesh has other masses, also with the same settings
	_read(true)
	_make_mesh()
	world = World.of(body)
	if world.error != "":
		return world.error
	soft.node = body
	world.add(soft)
	for f in _lies_on:
		world.lie_on(f[0], f[1], soft)
	return ""



## Whether Godot's own body has its points: until then they are all zero.
func _godot_has_it(rid: RID) -> bool:
	if body.get_point_count() == 0 or not PhysicsServer3D.soft_body_get_space(rid).is_valid():
		return false
	var first := PhysicsServer3D.soft_body_get_point_global_position(rid, 0)
	for v in range(1, body.get_point_count()):
		if not PhysicsServer3D.soft_body_get_point_global_position(rid, v).is_equal_approx(first):
			return true
	return false


var _lies_on: Array = []
var _passed := 0.0                             # seconds, for the gusts


## Clothes: a mesh with bones and a skeleton. It starts in the pose, its pinned points stay on the skin, and it lies on the
## other meshes of that skeleton. A vertex colour can say how far a point may go: red times `max_distance`.
func _wear() -> void:
	_lies_on = []
	var skeleton := body.get_node_or_null(body.skeleton) as Skeleton3D if not body.skeleton.is_empty() else null
	var on: Array = []
	for path in _extra("body_meshes", []):
		on.append(body.get_node_or_null(path))
	if skeleton != null and Pose.has_bones(_mesh):
		soft.pose = Pose.new(body)
		soft.settle = _extra("settle", 0.4)
		var all := PackedInt32Array(range(soft.topo.points.size()))
		soft.skin = soft.pose.skin_rows(soft.topo, all)
		soft.bends = soft.pose.bends(soft.topo, all)
		soft.points = soft.pose.points(soft.skin, soft.bends)
		soft.rest = Transform3D(skeleton.global_transform.basis, Vector3.ZERO) * soft.topo.points
		var far: float = _extra("max_distance", 0.0)
		if far > 0.0:
			soft.loose.resize(all.size())
			soft.loose.fill(far)
			var at := 0
			for s in _mesh.get_surface_count():
				var arrays := _mesh.surface_get_arrays(s)
				if arrays[Mesh.ARRAY_COLOR] != null:
					for v in arrays[Mesh.ARRAY_COLOR].size():
						soft.loose[soft.topo.of[at + v]] = far * arrays[Mesh.ARRAY_COLOR][v].r
				at += arrays[Mesh.ARRAY_VERTEX].size()
		if on.is_empty():
			for m in skeleton.find_children("*", "MeshInstance3D", true, false):
				if not m is SoftBody3D and m.visible and not m.has_meta(OVER) and Pose.has_bones(m.mesh) and m.get_node_or_null(m.skeleton) == skeleton:
					on.append(m)
	var edge := Parts.mean_edge(soft.topo.tris, soft.rest)
	for m in on:
		if m is MeshInstance3D and m.mesh != null:
			_lies_on.append([m, edge * 0.7])


## The mesh that is drawn: a copy the GPU may write into, with the node's own materials.
func _make_mesh() -> void:
	_own = ArrayMesh.new()
	soft.surfaces = []
	var base := 0
	for s in _mesh.get_surface_count():
		var arrays := _mesh.surface_get_arrays(s)
		var count: int = arrays[Mesh.ARRAY_VERTEX].size()
		arrays[Mesh.ARRAY_BONES] = null
		arrays[Mesh.ARRAY_WEIGHTS] = null
		if arrays[Mesh.ARRAY_NORMAL] == null or arrays[Mesh.ARRAY_NORMAL].is_empty():
			arrays[Mesh.ARRAY_NORMAL] = PackedVector3Array()
			arrays[Mesh.ARRAY_NORMAL].resize(count)
			arrays[Mesh.ARRAY_NORMAL].fill(Vector3.UP)
		if arrays[Mesh.ARRAY_TANGENT] == null or arrays[Mesh.ARRAY_TANGENT].is_empty():
			arrays[Mesh.ARRAY_TANGENT] = PackedFloat32Array()
			for v in count:
				arrays[Mesh.ARRAY_TANGENT].append_array([1.0, 0.0, 0.0, 1.0])
		var flags := Mesh.ARRAY_FLAG_USE_STORAGE_BUFFER
		if _mesh is ArrayMesh:                 # what CUSTOM0 to 3 are made of
			flags |= _mesh.surface_get_format(s) & (0xfff << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
		var wet: bool = soft.soak > 0.0 and _darker > 0.0 and arrays[Mesh.ARRAY_CUSTOM3] == null
		if wet:
			arrays[Mesh.ARRAY_CUSTOM3] = PackedFloat32Array()
			arrays[Mesh.ARRAY_CUSTOM3].resize(count)
			flags |= Mesh.ARRAY_CUSTOM_R_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM3_SHIFT
		_own.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, flags)
		_own.surface_set_material(s, _mesh.surface_get_material(s))
		var at := 0
		if wet:
			var format := _own.surface_get_format(s)
			at = RenderingServer.mesh_surface_get_format_offset(format, count, Mesh.ARRAY_CUSTOM3) / 4 | RenderingServer.mesh_surface_get_format_attribute_stride(format, count) / 4 << 16
		soft.surfaces.append([RenderingServer.mesh_surface_get_vertex_buffer_rd_rid(_own.get_rid(), s), count, _tangents(arrays, base),
			RenderingServer.mesh_surface_get_attribute_buffer_rd_rid(_own.get_rid(), s) if wet else RID(), at])
		base += count
	_base(_own)


## Every vertex: its point, one next to it, and how its tangent lies as seen from there, so that it turns with the cloth.
func _tangents(arrays: Array, base: int) -> PackedFloat32Array:
	var topo := soft.topo
	var out := PackedFloat32Array()
	var tangents: PackedFloat32Array = arrays[Mesh.ARRAY_TANGENT]
	for v in arrays[Mesh.ARRAY_VERTEX].size():
		var i: int = topo.of[base + v]
		var j := i
		var n := Vector3.ZERO
		for k in range(topo.faces_from[i], topo.faces_from[i + 1]):
			var f: int = topo.faces[k]
			var a: Vector3 = topo.points[topo.tris[f * 3]]
			n += (topo.points[topo.tris[f * 3 + 2]] - a).cross(topo.points[topo.tris[f * 3 + 1]] - a)
			if j == i:
				j = topo.tris[f * 3] if topo.tris[f * 3] != i else topo.tris[f * 3 + 1]
		n = n.normalized() if n.length() > 1e-12 else Vector3.UP
		var e: Vector3 = topo.points[j] - topo.points[i]
		e = (e - n * n.dot(e)).normalized()
		var t := Vector3(tangents[v * 4], tangents[v * 4 + 1], tangents[v * 4 + 2])
		t = (t - n * n.dot(t)).normalized()
		var c := e.dot(t) if t != Vector3.ZERO and e != Vector3.ZERO else 1.0
		out.append_array([i, j, c + (4.0 if tangents[v * 4 + 3] < 0.0 else 0.0), n.cross(e).dot(t)])
	return out


# ---------------------------------------------------------------------------------------------- every tick

func _physics_process(dt: float) -> void:
	if soft == null:
		return
	_passed += dt
	if body.mesh != _mesh and body.mesh != _own:
		_again()
		return
	_ticks += 1
	if _ticks == 3:
		_handler(false)                        # it has done what it does once: from now on it would only cost time
	_read(false)
	_moved()
	if _stand == null and _ticks == 1 and ProjectSettings.get_setting("tinynedo/found_by_rays", true):
		_stand = StandIn.new(body)
		soft.stand = _stand.rid
		soft.stood = _stand.faces
	if _stand != null and _ticks % 2 == 0:
		_stand.layer(body)
		_stand.let_through(soft.box, world._all.map(func(s: World.Soft) -> RID: return s.stand))
	if (soft.damp > 0.0) != _damp:
		_show_wet(soft.damp > 0.0)
	if _ticks % 30 == 0:
		for s in _own.get_surface_count():
			if _own.surface_get_material(s) != _mesh.surface_get_material(s):
				_own.surface_set_material(s, _mesh.surface_get_material(s))
	RenderingServer.instance_set_custom_aabb(body.get_instance(), soft.box.grow(0.1 + soft.box.get_longest_axis_size() * 0.1) if body.custom_aabb == AABB() else body.custom_aabb)


## What is drawn. Another mesh makes the instance forget the materials set for its surfaces.
func _base(mesh: Mesh) -> void:
	RenderingServer.instance_set_base(body.get_instance(), mesh.get_rid() if mesh != null else RID())
	for s in body.get_surface_override_material_count():
		if body.get_surface_override_material(s) != null:
			RenderingServer.instance_set_surface_override_material(body.get_instance(), s, body.get_surface_override_material(s).get_rid())


## Darker where it is wet, over the node's own material. Something else that lies over it stays.
func _show_wet(on: bool) -> void:
	_damp = on
	if body.material_overlay != null or _darker <= 0.0 or soft.surfaces.is_empty() or not soft.surfaces[0][3].is_valid():
		return
	if on:                                     # anew each time: it may be made of something else by now
		_over = Wet.over(body.get_active_material(0), _darker)
		_over.set_shader_parameter("cel", bool(body.get_meta(Wet.CEL, false)))     # the anime look (wet.gd cel())
		body.set_meta(Wet.SHOWN, _over)
	RenderingServer.instance_geometry_set_material_overlay(body.get_instance(), _over.get_rid() if on else RID())


func _no_stand() -> void:
	if _stand != null:
		_stand.free_all()
		_stand = null


## The node has another mesh. In the first ticks that is the copy Godot makes for itself. Later somebody has set it: then Godot
## has to build its own body anew first, which it does when it draws, and the GPU starts from that.
func _again() -> void:
	_no_stand()
	world.remove(soft)
	soft = null
	var early := _ticks < 3
	_ticks = 0
	if early:
		_start_over()
	else:
		_handler(true)
		RenderingServer.frame_post_draw.connect(_start_over, CONNECT_ONE_SHOT)


func _start_over() -> void:
	if not is_inside_tree() or soft != null:
		return
	error = _take()
	if error != "":
		_leave()


## The function Godot draws its own body with, before every frame.
func _handler(on: bool) -> void:
	for c in RenderingServer.get_signal_connection_list("frame_pre_draw"):
		if c.callable.get_object() == body:
			if not on:
				set_meta("handler", c.callable)
				RenderingServer.frame_pre_draw.disconnect(c.callable)
			return
	if on and has_meta("handler"):
		RenderingServer.frame_pre_draw.connect(get_meta("handler"))


func _read(first: bool) -> void:
	soft.layer = body.collision_layer
	soft.mask = body.collision_mask
	if first or _ticks % 10 == 0:
		soft.exclude.assign(body.get_collision_exceptions().map(func(b: PhysicsBody3D) -> RID: return b.get_rid()))
	soft.still = not body.can_process() and body.disable_mode != CollisionObject3D.DISABLE_MODE_KEEP_ACTIVE
	var now := [body.total_mass, body.linear_stiffness, body.simulation_precision, body.shrinking_factor, body.pressure_coefficient,
		body.damping_coefficient, body.drag_coefficient, _extra("heaviest", 1.0), Quality.now(_extra("quality", 0.0))]
	if now != _params:
		var n := soft.inv_mass.size()
		var light := n / maxf(body.total_mass, 1.0e-4)
		if first or now[0] != _params[0] or now[7] != _params[7]:
			soft.inv_mass = Parts.inverse_masses(soft.topo, soft.rest, body.total_mass, _heavy(_extra("heaviest", 1.0)))
			soft.remass = not first
		_params = now
		# as stiff in N/m as Jolt makes it; the shader wants it in parts of the weight, see solve() there
		var give := 1.0 / maxf(pow(body.linear_stiffness, 3.0) * 1.0e5, 1.0e-6) / (light * 2.7777778e-6)
		soft.give = Vector3(give, give, maxf(_extra("bend_give", 0.02), give))
		soft.thrifty = now[8] < 0.6
		soft.substeps = Quality.steps(clampi(body.simulation_precision * 2, 2, 60), now[8], 8 if now[8] >= 0.25 else 6, 60)     # with 6 a curtain that a ball hits gets 1.6 times as long
		soft.shrink = 1.0 - body.shrinking_factor
		soft.gas = body.pressure_coefficient
		soft.damping = body.damping_coefficient
	soft.drag = maxf(body.drag_coefficient, _extra("air_drag", 0.0))
	soft.wind = Parts.gusty(_extra("wind", Vector3.ZERO), _extra("gusts", 0.0), _passed)
	soft.pull_limit = _extra("pull_limit", 0.0)
	soft.itself = _extra("self_collision", false)
	soft.friction = _extra("friction", 0.5)
	soft.gravity_scale = _extra("gravity_scale", 1.0)
	soft.density = _extra("density", 1500.0)
	soft.soak = _extra("soak", 1.5) if body.pressure_coefficient == 0.0 else 0.0    # hollow: rubber, not cloth
	soft.dry = _extra("dry_seconds", 20.0)
	soft.cling = _extra("wet_cling", 1.0)
	_darker = _extra("wet_darker", 0.45)
	soft.thick = _extra("thickness", 0.0)
	if soft.thick <= 0.0:
		soft.thick = minf(0.25 * Parts.mean_edge(soft.topo.tris, soft.rest), 0.02) if first else _thick
	_thick = soft.thick
	var pins := {}
	var on_skin := PackedByteArray()
	on_skin.resize(soft.topo.points.size())
	for k in body.get("pinned_points").size():
		var row := _pin(k)
		if row[0] < soft.topo.of.size():
			var i: int = soft.topo.of[row[0]]
			var to := body.get_node_or_null(row[1]) as Node3D if not row[1].is_empty() else null
			if soft.pose != null and to == null:
				on_skin[i] = 1
				continue
			pins[i] = to.global_transform * row[2] if to != null else soft.pins.get(i, _place(i))
	soft.pins = pins
	if soft.on_skin != on_skin:
		soft.on_skin = on_skin
		soft.held_rows = PackedFloat32Array()


var _thick := 0.0


func _extra(what: String, otherwise: Variant) -> Variant:
	return body.get(what) if what in body else body.get_meta(what, otherwise)


## Of a pinned point: which vertex, the node that holds it, where it is in that node's coordinates.
func _pin(k: int) -> Array:
	var path = body.get("attachments/%d/spatial_attachment_path" % k)
	var offset = body.get("attachments/%d/offset" % k)
	return [int(body.get("attachments/%d/point_index" % k)), path if path != null else NodePath(), offset if offset != null else Vector3.ZERO]


## The green of a vertex colour: 0 is the lightest cloth, 1 weighs `heaviest` times as much for its area.
func _heavy(most: float) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	if most == 1.0:
		return out
	out.resize(soft.topo.points.size())
	out.fill(1.0)
	var at := 0
	for s in _mesh.get_surface_count():
		var arrays := _mesh.surface_get_arrays(s)
		if arrays[Mesh.ARRAY_COLOR] != null:
			for v in arrays[Mesh.ARRAY_COLOR].size():
				out[soft.topo.of[at + v]] = lerpf(1.0, most, arrays[Mesh.ARRAY_COLOR][v].g)
		at += arrays[Mesh.ARRAY_VERTEX].size()
	return out


func _place(i: int) -> Vector3:
	return soft.now[i] if i < soft.now.size() else soft.points[i]


## Three points far from each other.
func _choose_three() -> void:
	var p := soft.topo.points as PackedVector3Array
	var a := 0
	var b := 0
	var c := 0
	for i in p.size():
		if p[i].distance_squared_to(p[a]) > p[b].distance_squared_to(p[a]):
			b = i
	for i in p.size():
		if (p[i] - p[a]).cross(p[b] - p[a]).length_squared() > (p[c] - p[a]).cross(p[b] - p[a]).length_squared():
			c = i
	_three = PackedInt32Array([soft.topo.of.find(a), soft.topo.of.find(b), soft.topo.of.find(c)])
	_was = _threes()


func _threes() -> Array:
	var out := []
	for v in _three:
		out.append(PhysicsServer3D.soft_body_get_point_global_position(body.get_physics_rid(), v))
	return out


## Somebody has set the node's transform: Godot has put that into its own body and forgotten it.
func _moved() -> void:
	var now := _threes()
	if now[0].is_equal_approx(_was[0]) and now[1].is_equal_approx(_was[1]) and now[2].is_equal_approx(_was[2]):
		return
	if _ticks > 3:
		var from := _basis(_was)
		if absf(from.determinant()) > 1e-12:
			var turn := _basis(now) * from.inverse()
			soft.move = Transform3D(turn, now[0] - turn * _was[0]) * soft.move
	_was = now


func _basis(p: Array) -> Basis:
	var x: Vector3 = p[1] - p[0]
	var y: Vector3 = p[2] - p[0]
	return Basis(x, y, x.cross(y))
