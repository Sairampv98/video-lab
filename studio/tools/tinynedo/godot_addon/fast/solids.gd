extends RefCounted
## The balls, boxes, capsules and cylinders that stand in the box of a fire or of water, as gas.comp and liquid.comp read them.


## Stands with its floor at `node`, `size` large. {rows: 28 floats for each shape, who: the body of each}
static func near(node: Node3D, size: Vector3, mask: int, most: int) -> Dictionary:
	var out := PackedFloat32Array()
	var who: Array[RID] = []
	if Engine.is_editor_hint() or mask == 0:
		return {"rows": out, "who": who}
	var into := node.global_transform.orthonormalized().affine_inverse()
	var ask := PhysicsShapeQueryParameters3D.new()
	var box := BoxShape3D.new()
	box.size = size
	ask.shape = box
	ask.transform = node.global_transform.orthonormalized() * Transform3D(Basis(), Vector3(0, 0.5 * size.y, 0))
	ask.collision_mask = mask
	for hit in node.get_world_3d().direct_space_state.intersect_shape(ask, most):
		var rid: RID = hit.rid
		if hit.collider is SoftBody3D:
			continue
		var shape := PhysicsServer3D.body_get_shape(rid, hit.shape)
		var data = PhysicsServer3D.shape_get_data(shape)
		var dims := Vector3.ZERO
		var kind := 0.0
		match PhysicsServer3D.shape_get_type(shape):
			PhysicsServer3D.SHAPE_SPHERE:
				dims.x = data
				kind = 1.0
			PhysicsServer3D.SHAPE_BOX:
				dims = data
				kind = 2.0
			PhysicsServer3D.SHAPE_CAPSULE:
				dims = Vector3(data.radius, 0.5 * data.height - data.radius, 0)
				kind = 3.0
			PhysicsServer3D.SHAPE_CYLINDER:
				dims = Vector3(data.radius, 0.5 * data.height, 0)
				kind = 4.0
			_:
				continue
		var at: Transform3D = into * (PhysicsServer3D.body_get_state(rid, PhysicsServer3D.BODY_STATE_TRANSFORM) * PhysicsServer3D.body_get_shape_transform(rid, hit.shape))
		var back := at.orthonormalized().affine_inverse()
		for r in 3:
			out.append_array([back.basis.x[r], back.basis.y[r], back.basis.z[r], back.origin[r]])
		var body := PhysicsServer3D.body_get_direct_state(rid)
		var goes: Vector3 = into.basis * (body.linear_velocity if body != null else Vector3.ZERO)
		var spins: Vector3 = into.basis * (body.angular_velocity if body != null else Vector3.ZERO)
		var mid: Vector3 = into * (body.transform.origin if body != null else hit.collider.global_position)
		out.append_array([dims.x, dims.y, dims.z, kind, goes.x, goes.y, goes.z, 0.0, spins.x, spins.y, spins.z, 0.0, mid.x, mid.y, mid.z, 0.0])
		who.append(rid)
	return {"rows": out, "who": who}
