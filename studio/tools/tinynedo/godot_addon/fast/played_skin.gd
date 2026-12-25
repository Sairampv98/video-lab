extends RefCounted
## Shows a recorded skin on the character that is there: a copy of its mesh, the dents of the computed points, and the GPU spreads
## them over the vertices (pack.comp). Nothing is simulated. The dents are as before the skeleton moves the mesh.

const Flesh := preload("res://addons/godot_tinynedo/flesh.gd")

var error := ""
var mesh: ArrayMesh
var _node: MeshInstance3D
var _rd: RenderingDevice
var _scale := 1.0
var _rest_weight := 0.0
var _parts := []                               # [surface, its vertices, first in `fine`, how many there]
var _shader := RID()
var _pipe := RID()
var _dents := RID()
var _fine := RID()
var _sets: Array[RID] = []


## `t` as FastReplay3D has recorded it.
func _init(node: MeshInstance3D, t: Dictionary) -> void:
	_rd = RenderingServer.get_rendering_device()
	if _rd == null:
		error = "the renderer has no compute shaders"
		return
	if node == null or node.mesh == null or node.mesh.get_surface_count() != t.surfaces.size() or range(t.surfaces.size()).any(
			func(s: int) -> bool: return node.mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX].size() != t.surfaces[s]):
		error = "it is not the mesh the skin was recorded on"
		return
	var src := RDShaderSource.new()
	src.source_compute = "#version 450\n#define OP_SPREAD\n" + FileAccess.get_file_as_string(
			(get_script() as Script).resource_path.get_base_dir().path_join("pack.comp"))
	var spirv := _rd.shader_compile_spirv_from_source(src)
	if spirv.compile_error_compute != "":
		error = spirv.compile_error_compute
		push_error(error)
		return
	_shader = _rd.shader_create_from_spirv(spirv, "pack_SPREAD")
	_pipe = _rd.compute_pipeline_create(_shader)
	_node = node
	_scale = t.scale
	_parts = t.parts
	mesh = Flesh.copy(node.mesh)
	var fine: PackedByteArray = t.fine.decompress(t.fine_size, FileAccess.COMPRESSION_ZSTD)
	_fine = _rd.storage_buffer_create(fine.size(), fine)
	_dents = _rd.storage_buffer_create(t.count * 12)
	for p in _parts:
		var all: Array[RDUniform] = []
		var from := [_dents, RenderingServer.mesh_surface_get_vertex_buffer_rd_rid(mesh.get_rid(), p[0]), _fine]
		for k in 3:
			var u := RDUniform.new()
			u.binding = k
			u.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
			u.add_id(from[k])
			all.append(u)
		_sets.append(_rd.uniform_set_create(all, _shader, 0))
	Flesh.draw(node, mesh)
	RenderingServer.frame_pre_draw.connect(_keep)


func _keep() -> void:
	if is_instance_valid(_node):
		_rest_weight = Flesh.keep(_node, mesh, _rest_weight)


func show(dents: PackedByteArray) -> void:
	_rd.buffer_update(_dents, 0, dents.size(), dents)
	var l := _rd.compute_list_begin()
	_rd.compute_list_bind_compute_pipeline(l, _pipe)
	for k in _parts.size():
		var many: int = _parts[k][3]
		var pc := PackedFloat32Array([8192.0 * _scale, 0, 0, 0]).to_byte_array()
		pc.append_array(PackedInt32Array([many, _parts[k][2], _parts[k][1], 0]).to_byte_array())
		_rd.compute_list_bind_uniform_set(l, _sets[k], 0)
		_rd.compute_list_set_push_constant(l, pc, 32)
		_rd.compute_list_dispatch(l, mini(1024, ceili(many / 64.0)), ceili(many / 65536.0), 1)
	_rd.compute_list_end()
	var bones := _node.get_skin_reference()
	if bones != null:                          # Godot moves the mesh again only when a bone has moved
		var b := bones.get_skeleton()
		RenderingServer.skeleton_bone_set_transform(b, 0, RenderingServer.skeleton_bone_get_transform(b, 0))


## The character gets its own mesh back.
func stop() -> void:
	if RenderingServer.frame_pre_draw.is_connected(_keep):
		RenderingServer.frame_pre_draw.disconnect(_keep)
	if is_instance_valid(_node) and _node.is_inside_tree():
		Flesh.draw(_node, _node.mesh)


func _notification(what: int) -> void:
	if what != NOTIFICATION_PREDELETE or _rd == null:
		return
	for r: RID in _sets + [_dents, _fine, _shader]:      # a pipeline goes with its shader
		if r.is_valid() and (not r in _sets or _rd.uniform_set_is_valid(r)):
			_rd.free_rid(r)
