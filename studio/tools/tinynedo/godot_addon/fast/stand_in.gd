extends RefCounted
## What rays, shape queries and Area3D find where the GPU has a soft body: a body in Godot's physics with the shape the cloth
## had a few ticks ago. It answers with the SoftBody3D node. It pushes nobody, as the GPU does that.

var rid := PhysicsServer3D.body_create()
var _shape := PhysicsServer3D.concave_polygon_shape_create()
var _space: RID
var _known := {}                               # bodies it must not get in the way of
var _in := false


func _init(node: SoftBody3D) -> void:
	_space = node.get_world_3d().space
	PhysicsServer3D.body_set_mode(rid, PhysicsServer3D.BODY_MODE_KINEMATIC)
	PhysicsServer3D.body_attach_object_instance_id(rid, node.get_instance_id())
	PhysicsServer3D.body_set_collision_mask(rid, 0)
	layer(node)


func layer(node: SoftBody3D) -> void:
	PhysicsServer3D.body_set_collision_layer(rid, node.collision_layer)
	PhysicsServer3D.body_set_ray_pickable(rid, node.ray_pickable)


## Three corners for every triangle, straight from the GPU.
func faces(bytes: PackedByteArray) -> void:
	if not rid.is_valid():
		return
	var at := bytes.to_vector3_array()
	if at.is_empty() or not at[0].is_finite():
		return
	PhysicsServer3D.shape_set_data(_shape, {"faces": at, "backface_collision": true})
	if not _in:
		_in = true
		PhysicsServer3D.body_add_shape(rid, _shape)
		PhysicsServer3D.body_set_space(rid, _space)


## Whoever comes near is told to pass through it, some way ahead.
func let_through(box: AABB, others: Array) -> void:
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = BoxShape3D.new()
	q.shape.size = box.size + Vector3.ONE * 6.0
	q.transform.origin = box.get_center()
	q.collision_mask = 0xffffffff
	q.exclude = others
	for hit in PhysicsServer3D.space_get_direct_state(_space).intersect_shape(q, 128):
		if not _known.has(hit.rid):
			_known[hit.rid] = true
			PhysicsServer3D.body_add_collision_exception(rid, hit.rid)
			if hit.collider is SoftBody3D:         # one that Godot moves itself
				PhysicsServer3D.soft_body_add_collision_exception(hit.rid, rid)
			else:
				PhysicsServer3D.body_add_collision_exception(hit.rid, rid)


func free_all() -> void:
	if rid.is_valid():
		PhysicsServer3D.free_rid(rid)
		PhysicsServer3D.free_rid(_shape)
		rid = RID()
