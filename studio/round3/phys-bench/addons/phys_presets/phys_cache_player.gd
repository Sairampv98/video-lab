@tool
class_name PhysCachePlayer
extends MeshInstance3D
## Plays a PhysCache. Set `shot_time` (seconds) from anything: an AnimationPlayer track, previz2godot's
## shot_driver.gd (it sets `shot_time` on every node in the group "shot_time"), or your own script.
## The sheet is drawn double-sided with smooth normals recomputed per frame.

@export var cache: PhysCache:
	set(c):
		cache = c
		_last = -1
		_show(0)
@export var material: Material
@export var shot_time := 0.0:
	set(t):
		shot_time = t
		if cache:
			_show(int(round(t * cache.fps)))

var _last := -1


func _ready() -> void:
	add_to_group("shot_time")
	_show(int(round(shot_time * (cache.fps if cache else 24))))


func _show(f: int) -> void:
	if cache == null or cache.frames.is_empty():
		return
	f = clampi(f - cache.start_frame, 0, cache.frames.size() - 1) + cache.start_frame
	if f == _last:
		return
	_last = f
	var pos := cache.frame_positions(f)
	var nrm := PackedVector3Array()
	nrm.resize(pos.size())
	var nx := cache.nx
	var nz := cache.nz
	for k in nz:
		for i in nx:
			var id := k * nx + i
			var l := id - 1 if i > 0 else id
			var r := id + 1 if i < nx - 1 else id
			var u := id - nx if k > 0 else id
			var d := id + nx if k < nz - 1 else id
			var nn := (pos[d] - pos[u]).cross(pos[r] - pos[l])
			nrm[id] = nn.normalized() if nn.length_squared() > 1e-20 else Vector3.UP
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = pos
	arr[Mesh.ARRAY_NORMAL] = nrm
	arr[Mesh.ARRAY_TEX_UV] = cache.uv
	arr[Mesh.ARRAY_INDEX] = cache.indices
	var am := ArrayMesh.new()
	am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	if material:
		am.surface_set_material(0, material)
	mesh = am
