extends RefCounted
## The light maps of FastWater3D (cloud batch 55): water_map.comp once a frame. `level`: each column's water pressed together and the
## height of its surface. `caustic`: the sunlight that reaches each cell, against flat water. It knows nothing of nodes.

const OPS: Array[String] = ["LEVEL", "CAUSTIC", "SOFT"]

static var _shader := {}
static var _pipe := {}
static var _users := 0

var error := ""
var level := RID()
var caustic := RID()
var soft := RID()                              ## cloud batch 83: wl_level_soft at (2 n.x + 1) x (2 n.z + 1) places, edges and middles of the cells

var _rd: RenderingDevice
var _n := Vector3i.ZERO
var _params := RID()
var _sampler := RID()
var _sets := {}


## `full`: the water's grid (liquid.gd), `n` its cells.
func _init(full: RID, n: Vector3i) -> void:
	_rd = RenderingServer.get_rendering_device()
	if _rd == null:
		error = "the renderer has no compute shaders"
		return
	_n = n
	_users += 1
	if _pipe.is_empty():
		var text := FileAccess.get_file_as_string((get_script() as Script).resource_path.get_base_dir().path_join("water_map.comp"))
		for op in OPS:
			var src := RDShaderSource.new()
			src.source_compute = "#version 450\n#define OP_%s\n%s" % [op, text]
			var spirv := _rd.shader_compile_spirv_from_source(src)
			if spirv.compile_error_compute != "":
				error = "%s: %s" % [op, spirv.compile_error_compute]
				push_error(error)
				return
			_shader[op] = _rd.shader_create_from_spirv(spirv, "water_map_" + op)
			_pipe[op] = _rd.compute_pipeline_create(_shader[op])
	var s := RDSamplerState.new()
	s.min_filter = RenderingDevice.SAMPLER_FILTER_LINEAR
	s.mag_filter = RenderingDevice.SAMPLER_FILTER_LINEAR
	for k in ["repeat_u", "repeat_v", "repeat_w"]:
		s.set(k, RenderingDevice.SAMPLER_REPEAT_MODE_CLAMP_TO_EDGE)
	_sampler = _rd.sampler_create(s)
	_params = _rd.storage_buffer_create(48)
	level = _texture(RenderingDevice.DATA_FORMAT_R32G32_SFLOAT, Vector3i(n.x, n.z, 1), RenderingDevice.TEXTURE_TYPE_2D)
	caustic = _texture(RenderingDevice.DATA_FORMAT_R16_SFLOAT, n, RenderingDevice.TEXTURE_TYPE_3D)
	soft = _texture(RenderingDevice.DATA_FORMAT_R32_SFLOAT, Vector3i(2 * n.x + 1, 2 * n.z + 1, 1), RenderingDevice.TEXTURE_TYPE_2D)
	_sets.LEVEL = _bind("LEVEL", [[0, RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER, [_params]], [1, RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, [_sampler, full]],
		[2, RenderingDevice.UNIFORM_TYPE_IMAGE, [level]]])
	_sets.CAUSTIC = _bind("CAUSTIC", [[0, RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER, [_params]], [1, RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, [_sampler, full]],
		[2, RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, [_sampler, level]], [3, RenderingDevice.UNIFORM_TYPE_IMAGE, [caustic]]])
	_sets.SOFT = _bind("SOFT", [[0, RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER, [_params]], [1, RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, [_sampler, full]], [2, RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, [_sampler, level]],
		[3, RenderingDevice.UNIFORM_TYPE_IMAGE, [soft]]])


func _texture(format: int, size: Vector3i, kind: int) -> RID:
	var f := RDTextureFormat.new()
	f.format = format
	f.texture_type = kind
	f.width = size.x
	f.height = size.y
	f.depth = size.z
	f.usage_bits = RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT | RenderingDevice.TEXTURE_USAGE_STORAGE_BIT | RenderingDevice.TEXTURE_USAGE_CAN_UPDATE_BIT | RenderingDevice.TEXTURE_USAGE_CAN_COPY_TO_BIT
	var t := _rd.texture_create(f, RDTextureView.new())
	_rd.texture_clear(t, Color(-1, -1, 0, 0) if kind == RenderingDevice.TEXTURE_TYPE_2D else Color(1, 1, 1, 1), 0, 1, 0, 1)
	return t


func _bind(op: String, parts: Array) -> RID:
	var out: Array[RDUniform] = []
	for p in parts:
		var u := RDUniform.new()
		u.binding = p[0]
		u.uniform_type = p[1]
		for id in p[2]:
			u.add_id(id)
		out.append(u)
	return _rd.uniform_set_create(out, _shader[op], 0)


## Works out the maps for the water as it is now. `caustics`: the caustic map too, not only the level. `softs`: the evened-out
## level too (cloud batch 83).
func update(size: Vector3, edge: float, light_to: Vector3, caustics: bool, softs := false) -> void:
	var p := PackedFloat32Array([size.x, size.y, size.z, edge, _n.x, _n.y, _n.z, 0.0, light_to.x, light_to.y, light_to.z, 0.0]).to_byte_array()
	_rd.buffer_update(_params, 0, p.size(), p)
	var l := _rd.compute_list_begin()
	_rd.compute_list_bind_compute_pipeline(l, _pipe.LEVEL)
	_rd.compute_list_bind_uniform_set(l, _sets.LEVEL, 0)
	_rd.compute_list_dispatch(l, (_n.x + 7) / 8, (_n.z + 7) / 8, 1)
	if softs:
		_rd.compute_list_add_barrier(l)
		_rd.compute_list_bind_compute_pipeline(l, _pipe.SOFT)
		_rd.compute_list_bind_uniform_set(l, _sets.SOFT, 0)
		_rd.compute_list_dispatch(l, (2 * _n.x + 8) / 8, (2 * _n.z + 8) / 8, 1)
	if caustics:
		_rd.compute_list_add_barrier(l)
		_rd.compute_list_bind_compute_pipeline(l, _pipe.CAUSTIC)
		_rd.compute_list_bind_uniform_set(l, _sets.CAUSTIC, 0)
		_rd.compute_list_dispatch(l, (_n.x + 3) / 4, (_n.y + 3) / 4, (_n.z + 3) / 4)
	_rd.compute_list_end()


func free_all() -> void:
	if _rd == null or _n == Vector3i.ZERO:
		return
	_n = Vector3i.ZERO
	for s in _sets.values():
		if s.is_valid() and _rd.uniform_set_is_valid(s):
			_rd.free_rid(s)
	_sets.clear()
	for r in [level, caustic, soft, _params, _sampler]:
		if r.is_valid():
			_rd.free_rid(r)
	_users -= 1
	if _users == 0:
		for op in _shader:
			_rd.free_rid(_shader[op])
		_shader.clear()
		_pipe.clear()
