@tool
class_name GarmentMesh
extends PrimitiveMesh
## Cloth that goes around something: a cape with an arc of 180 degrees, a skirt, a sleeve or a poncho with 360. For the `mesh` of a
## SoftBody3D, whose first points, 0 to `around`, are the upper edge: those are the ones to pin.
##
## It stands upright like a CylinderMesh, its upper edge at the height of the node. The middle of the arc is at the back, +Z.

## Of the upper edge, in metres: a little more than the neck or the waist.
@export_range(0.01, 5.0, 0.005, "or_greater") var top_radius := 0.2:
	set(v):
		top_radius = v
		request_update()
## Of the lower edge.
@export_range(0.01, 5.0, 0.005, "or_greater") var bottom_radius := 0.5:
	set(v):
		bottom_radius = v
		request_update()
## How far the lower edge is below the upper one. 0 is a flat ring, as one cuts a cape.
@export_range(0.0, 5.0, 0.005, "or_greater") var height := 0.4:
	set(v):
		height = v
		request_update()
## How far it goes around, in degrees.
@export_range(10.0, 360.0, 1.0) var arc := 180.0:
	set(v):
		arc = v
		request_update()
## Squares along the edge.
@export_range(3, 200) var around := 24:
	set(v):
		around = v
		request_update()
## Squares from the upper to the lower edge.
@export_range(1, 200) var down := 20:
	set(v):
		down = v
		request_update()


func _create_mesh_array() -> Array:
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var index := PackedInt32Array()
	for row in down + 1:
		var k := float(row) / down
		for column in around + 1:
			var a := deg_to_rad(arc) * (float(column) / around - 0.5)
			var out := Vector3(sin(a), 0, cos(a))
			points.append(out * lerpf(top_radius, bottom_radius, k) + Vector3.DOWN * height * k)
			normals.append((out * height + Vector3.UP * (bottom_radius - top_radius)).normalized() if height > 0.0 or bottom_radius != top_radius else out)
			uvs.append(Vector2(float(column) / around, k))
	for row in down:
		for column in around:
			var i := row * (around + 1) + column
			index.append_array([i, i + 1, i + around + 1, i + 1, i + around + 2, i + around + 1])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = index
	return arrays
