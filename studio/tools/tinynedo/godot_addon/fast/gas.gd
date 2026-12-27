extends RefCounted
## The grid behind FastFire3D: textures, pipelines and one step of gas.comp. It knows nothing of nodes.

const OPS: Array[String] = ["MOVE", "DIVIDE", "PRESS", "FREE", "SHADE", "GLOW"]
const SOURCES := 8
const SOLIDS := 16
const JETS := 4                                 # jets of air or fuel, 12 floats each (cloud batch 47)

static var _shader := {}
static var _pipe := {}
static var _users := 0                       # grids there are; the last one takes the pipelines with it

var error := ""
var n := Vector3i.ZERO
var gas := RID()                               # what to draw: smoke, temperature, fuel
var shade := RID()
var vel := RID()                               # the speed of the gas after a step, m/s (cloud batch 53: motion blur)
var rounds := 12                               # half sweeps of the pressure
var glow := PackedFloat32Array()               ## with `glows`: per layer of 8, how much glows, its middle (x, y, z, metres) and how hot, from a step or two ago
var glows := false                             ## work out `glow` after each step, read back without waiting (cloud batch 52)

var _rd: RenderingDevice
var _tex := {}
var _sampler := RID()
var _params := RID()
var _sets := {}
var _turn := 0
var _glow_buf := RID()
var _asked := false                            # a read of `glow` is under way


func _init(cells: Vector3i) -> void:
	_rd = RenderingServer.get_rendering_device()
	if _rd == null:
		error = "the renderer has no compute shaders (Compatibility, or no window)"
		return
	n = cells
	_users += 1
	if _pipe.is_empty():
		var text := FileAccess.get_file_as_string((get_script() as Script).resource_path.get_base_dir().path_join("gas.comp"))
		for op in OPS:
			var src := RDShaderSource.new()
			src.source_compute = "#version 450\n#define OP_%s\n%s" % [op, text]
			var spirv := _rd.shader_compile_spirv_from_source(src)
			if spirv.compile_error_compute != "":
				error = "%s: %s" % [op, spirv.compile_error_compute]
				push_error(error)
				_pipe.clear()
				return
			_shader[op] = _rd.shader_create_from_spirv(spirv, "gas_" + op)
			_pipe[op] = _rd.compute_pipeline_create(_shader[op])
	var s := RDSamplerState.new()
	s.min_filter = RenderingDevice.SAMPLER_FILTER_LINEAR
	s.mag_filter = RenderingDevice.SAMPLER_FILTER_LINEAR
	_sampler = _rd.sampler_create(s)
	var four := RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT
	for k in ["vel0", "vel1", "gas0", "gas1"]:
		_tex[k] = _texture(four, n)
	_tex.press = _texture(RenderingDevice.DATA_FORMAT_R32_SFLOAT, n)
	_tex.swell = _texture(RenderingDevice.DATA_FORMAT_R16_SFLOAT, n)
	_tex.shade = _texture(RenderingDevice.DATA_FORMAT_R16_SFLOAT, (n + Vector3i.ONE) / 2)
	_params = _rd.storage_buffer_create(128 + SOURCES * 32 + SOLIDS * 112 + JETS * 48)
	_glow_buf = _rd.storage_buffer_create(40 * 4)
	shade = _tex.shade
	vel = _tex.vel0
	gas = _tex.gas0
	for turn in 2:                             # MOVE reads gas[turn] and writes the other; speeds go 0 -> 1 -> 0 in every step
		_sets["MOVE%d" % turn] = _bind("MOVE", "vel0", "gas%d" % turn, "vel1", "gas%d" % (1 - turn))
		_sets["DIVIDE%d" % turn] = _bind("DIVIDE", "vel1", "gas%d" % (1 - turn), "", "")
		_sets["PRESS%d" % turn] = _bind("PRESS", "", "", "", "")
		_sets["FREE%d" % turn] = _bind("FREE", "vel1", "gas%d" % (1 - turn), "vel0", "")
		_sets["SHADE%d" % turn] = _bind("SHADE", "", "gas%d" % (1 - turn), "", "")
		_sets["GLOW%d" % turn] = _bind("GLOW", "", "gas%d" % (1 - turn), "", "")


func _texture(format: int, size: Vector3i) -> RID:
	var f := RDTextureFormat.new()
	f.format = format
	f.texture_type = RenderingDevice.TEXTURE_TYPE_3D
	f.width = size.x
	f.height = size.y
	f.depth = size.z
	f.usage_bits = RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT | RenderingDevice.TEXTURE_USAGE_STORAGE_BIT | RenderingDevice.TEXTURE_USAGE_CAN_COPY_TO_BIT | RenderingDevice.TEXTURE_USAGE_CAN_COPY_FROM_BIT
	var t := _rd.texture_create(f, RDTextureView.new())
	_rd.texture_clear(t, Color(0, 0, 0, 0), 0, 1, 0, 1)
	return t


## Only what an operation uses: the compiler leaves the rest out of the layout.
func _bind(op: String, vel: String, gas_: String, vel_to: String, gas_to: String) -> RID:
	var out: Array[RDUniform] = []
	var add := func(binding: int, type: int, ids: Array) -> void:
		var u := RDUniform.new()
		u.binding = binding
		u.uniform_type = type
		for id: RID in ids:
			u.add_id(id)
		out.append(u)
	add.call(0, RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER, [_params])
	if vel != "":
		add.call(1, RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, [_sampler, _tex[vel]])
	if gas_ != "" and op != "DIVIDE":
		add.call(2, RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE, [_sampler, _tex[gas_]])
	if vel_to != "":
		add.call(3, RenderingDevice.UNIFORM_TYPE_IMAGE, [_tex[vel_to]])
	if gas_to != "":
		add.call(4, RenderingDevice.UNIFORM_TYPE_IMAGE, [_tex[gas_to]])
	if op in ["PRESS", "FREE"]:
		add.call(5, RenderingDevice.UNIFORM_TYPE_IMAGE, [_tex.press])
	if op in ["PRESS", "DIVIDE"]:
		add.call(6, RenderingDevice.UNIFORM_TYPE_IMAGE, [_tex.swell])
	if op == "SHADE":
		add.call(7, RenderingDevice.UNIFORM_TYPE_IMAGE, [_tex.shade])
	if op == "GLOW":
		add.call(8, RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER, [_glow_buf])
	return _rd.uniform_set_create(out, _shader[op], 0)


## `params`: the first 32 floats of the buffer in gas.comp (n as whole numbers), then 8 floats for a source, 28 for a solid,
## 12 for a jet. The number of jets goes into the 30th float.
func step(params: PackedFloat32Array, sources: PackedFloat32Array, solids: PackedFloat32Array, jets := PackedFloat32Array()) -> void:
	params = params.duplicate()
	params[29] = mini(jets.size() / 12, JETS)
	var bytes := params.to_byte_array()
	for v in [[0, n.x], [4, n.y], [8, n.z], [12, sources.size() / 8]]:
		bytes.encode_s32(v[0], v[1])
	bytes.append_array(sources.to_byte_array())
	bytes.resize(128 + SOURCES * 32)
	bytes.append_array(solids.to_byte_array())
	if not jets.is_empty():
		bytes.resize(128 + SOURCES * 32 + SOLIDS * 112)
		bytes.append_array(jets.slice(0, JETS * 12).to_byte_array())
	_rd.buffer_update(_params, 0, bytes.size(), bytes)
	var read := glows and not _asked           # one read at a time; between them `glow` stays as it was
	if read:
		_rd.buffer_clear(_glow_buf, 0, 40 * 4)
	_rd.capture_timestamp("gas start")
	var l := _rd.compute_list_begin()
	_run(l, "MOVE", n)
	_run(l, "DIVIDE", n)
	for k in rounds:
		_run(l, "PRESS", Vector3i((n.x + 1) / 2, n.y, n.z), k & 1)
	_run(l, "FREE", n)
	_run(l, "SHADE", (n + Vector3i.ONE) / 2)
	if read:
		_run(l, "GLOW", n)
	_rd.compute_list_end()
	if read:
		_asked = true
		_rd.buffer_get_data_async(_glow_buf, _glowed, 0, 40 * 4)
	_rd.capture_timestamp("gas end")
	_turn = 1 - _turn
	gas = _tex["gas%d" % _turn]


func _run(l: int, op: String, size: Vector3i, odd := 0) -> void:
	_rd.compute_list_bind_compute_pipeline(l, _pipe[op])
	_rd.compute_list_bind_uniform_set(l, _sets["%s%d" % [op, _turn]], 0)
	_rd.compute_list_set_push_constant(l, PackedInt32Array([odd, 0, 0, 0]).to_byte_array(), 16)
	_rd.compute_list_dispatch(l, (size.x + 3) / 4, (size.y + 3) / 4, (size.z + 3) / 4)
	_rd.compute_list_add_barrier(l)


func _glowed(b: PackedByteArray) -> void:
	_asked = false
	if n == Vector3i.ZERO:
		return
	var v := b.to_int32_array()
	var out := PackedFloat32Array()
	out.resize(40)
	for layer in 8:
		var w := v[layer * 5] / 256.0
		out[layer * 5] = w
		for k in 4:
			out[layer * 5 + 1 + k] = v[layer * 5 + 1 + k] / 256.0 / w if w > 0.0 else 0.0
	glow = out


## Milliseconds the GPU needed for the last step it has finished.
func cost() -> float:
	var from := 0
	for i in _rd.get_captured_timestamps_count():
		var what := _rd.get_captured_timestamp_name(i)
		if what == "gas start":
			from = _rd.get_captured_timestamp_gpu_time(i)
		elif what == "gas end":
			return (_rd.get_captured_timestamp_gpu_time(i) - from) / 1.0e6
	return 0.0


func free_all() -> void:
	if _rd == null or n == Vector3i.ZERO:
		return
	n = Vector3i.ZERO
	for s in _sets.values():
		if _rd.uniform_set_is_valid(s):
			_rd.free_rid(s)
	for t in _tex.values():
		_rd.free_rid(t)
	for r in [_params, _sampler, _glow_buf]:
		if r.is_valid():
			_rd.free_rid(r)
	_sets.clear()
	_tex.clear()
	_users -= 1
	if _users == 0:
		for op in _shader:
			_rd.free_rid(_shader[op])          # and its pipeline with it
		_shader.clear()
		_pipe.clear()
