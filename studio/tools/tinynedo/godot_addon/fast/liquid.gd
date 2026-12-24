extends RefCounted
## The drops and the grid behind FastWater3D, and one step of liquid.comp. It knows nothing of nodes.

const OPS: Array[String] = ["CLEAR", "POUR", "GIVE", "FACE", "NEED", "PRESS", "STOP", "TAKE", "SHOW", "COUNT", "ROW", "ROWS", "FIRST", "SORT", "BACK"]
const SOLIDS := 16
const ORDER := 100                             # steps until the drops are put in order again

static var _shader := {}
static var _pipe := {}
static var _users := 0

var error := ""
var n := Vector3i.ZERO
var most := 0                                  # drops there is room for
var there := 0                                 # drops that are out
var rounds := 40                               # half sweeps of the pressure
var full := RID()                              # what to draw

var _rd: RenderingDevice
var _buf := {}
var _sets := {}
var _nodes := 0
var _next := 0                                 # goes on with every drop that has to come out a second time
var _count := 0


## `start`: places of the first drops, in cells. `room`: how many there can be in all.
func _init(cells: Vector3i, start: PackedVector3Array, room: int) -> void:
	_rd = RenderingServer.get_rendering_device()
	if _rd == null:
		error = "the renderer has no compute shaders (Compatibility, or no window)"
		return
	n = cells
	_users += 1
	if _pipe.is_empty():
		var text := FileAccess.get_file_as_string((get_script() as Script).resource_path.get_base_dir().path_join("liquid.comp"))
		for op in OPS:
			var src := RDShaderSource.new()
			src.source_compute = "#version 450\n#define OP_%s\n%s" % [op, text]
			var spirv := _rd.shader_compile_spirv_from_source(src)
			if spirv.compile_error_compute != "":
				error = "%s: %s" % [op, spirv.compile_error_compute]
				push_error(error)
				return
			_shader[op] = _rd.shader_create_from_spirv(spirv, "liquid_" + op)
			_pipe[op] = _rd.compute_pipeline_create(_shader[op])
	most = maxi(room, start.size())
	there = start.size()
	_nodes = (n.x + 1) * (n.y + 1) * (n.z + 1)
	var drops := PackedFloat32Array()
	drops.resize(most * 20)
	for i in start.size():
		drops[i * 20] = start[i].x
		drops[i * 20 + 1] = start[i].y
		drops[i * 20 + 2] = start[i].z
		drops[i * 20 + 3] = 1.0
	_buf.drop = _rd.storage_buffer_create(maxi(most, 1) * 80, drops.to_byte_array() if most > 0 else PackedByteArray())
	_buf.other = _rd.storage_buffer_create(maxi(most, 1) * 80)
	for b in [["g", 80 + SOLIDS * 112], ["sum", _nodes * 32], ["face", _nodes * 16], ["cell", _nodes * 8], ["press", _nodes * 4], ["push", SOLIDS * 32]]:
		_buf[b[0]] = _rd.storage_buffer_create(b[1])
		_rd.buffer_clear(_buf[b[0]], 0, b[1])
	var f := RDTextureFormat.new()
	f.format = RenderingDevice.DATA_FORMAT_R16_SFLOAT
	f.texture_type = RenderingDevice.TEXTURE_TYPE_3D
	f.width = n.x
	f.height = n.y
	f.depth = n.z
	f.usage_bits = RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT | RenderingDevice.TEXTURE_USAGE_STORAGE_BIT | RenderingDevice.TEXTURE_USAGE_CAN_COPY_TO_BIT | RenderingDevice.TEXTURE_USAGE_CAN_COPY_FROM_BIT
	full = _rd.texture_create(f, RDTextureView.new())
	_rd.texture_clear(full, Color(0, 0, 0, 0), 0, 1, 0, 1)
	for op in OPS:
		var out: Array[RDUniform] = []
		var names := ["g", "drop", "sum", "face", "cell", "press", "push"]
		for k in range(7) + ([7] if op == "SHOW" else [8] if op in ["SORT", "BACK"] else []):
			var u := RDUniform.new()
			u.binding = k
			u.uniform_type = RenderingDevice.UNIFORM_TYPE_IMAGE if k == 7 else RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
			u.add_id(full if k == 7 else _buf.other if k == 8 else _buf[names[k]])
			out.append(u)
		_sets[op] = _rd.uniform_set_create(out, _shader[op], 0)


## `params`: the first 20 floats of the buffer in liquid.comp (n as whole numbers). `pour`: how many drops come out of the tap.
func step(params: PackedFloat32Array, solids: PackedFloat32Array, pour: int) -> void:
	_count += 1
	var bytes := params.to_byte_array()
	for v in [[0, n.x], [4, n.y], [8, n.z], [12, solids.size() / 28]]:
		bytes.encode_s32(v[0], v[1])
	bytes.append_array(solids.to_byte_array())
	_rd.buffer_update(_buf.g, 0, bytes.size(), bytes)
	_rd.buffer_clear(_buf.push, 0, SOLIDS * 32)
	_rd.capture_timestamp("liquid start")
	var l := _rd.compute_list_begin()
	var new := mini(pour, most - there)
	_run(l, "POUR", new, _count, there)
	there += new
	pour = mini(pour - new, most)
	if pour > 0:                               # none left: some of those that are out come out again
		_run(l, "POUR", pour, _count, _next, most)
		_next = (_next + pour) % most
	if _count % ORDER == 1:
		var rows := (n.y + 1) * (n.z + 1)
		_run(l, "CLEAR", _nodes * 8)
		_run(l, "COUNT", there)
		_run(l, "ROW", rows)
		_run(l, "ROWS", rows)
		_run(l, "FIRST", rows)
		_run(l, "SORT", there)
		_run(l, "BACK", there)
	_run(l, "CLEAR", _nodes * 8)
	_run(l, "GIVE", there)
	_run(l, "FACE", _nodes)
	_run(l, "NEED", _nodes)
	for k in rounds:
		_run(l, "PRESS", _nodes, k & 1)
	_run(l, "STOP", _nodes)
	_run(l, "TAKE", there)
	_run(l, "SHOW", _nodes)
	_rd.compute_list_end()
	_rd.capture_timestamp("liquid end")


func _run(l: int, op: String, count: int, odd := 0, first := 0, b := 0) -> void:
	if count <= 0:
		return
	_rd.compute_list_bind_compute_pipeline(l, _pipe[op])
	_rd.compute_list_bind_uniform_set(l, _sets[op], 0)
	_rd.compute_list_set_push_constant(l, PackedInt32Array([count, odd, first, b]).to_byte_array(), 16)
	_rd.compute_list_dispatch(l, 1 if op == "ROWS" else (count + 63) / 64, 1, 1)
	_rd.compute_list_add_barrier(l)


## What the water did to the solids of the last step: `then` gets 8 whole numbers for each, 1/10000 N s and N m s.
func pushes(then: Callable, solids: int) -> void:
	if solids > 0:
		_rd.buffer_get_data_async(_buf.push, func(b: PackedByteArray) -> void: then.call(b.to_int32_array()), 0, solids * 32)


## Places of the drops in cells. Waits for the GPU: for tests.
func drops() -> PackedVector3Array:
	var f := _rd.buffer_get_data(_buf.drop, 0, there * 80).to_float32_array()
	var out := PackedVector3Array()
	for i in there:
		if f[i * 20 + 3] > 0.5:
			out.append(Vector3(f[i * 20], f[i * 20 + 1], f[i * 20 + 2]))
	return out


func cost() -> float:
	var from := 0
	for i in _rd.get_captured_timestamps_count():
		var what := _rd.get_captured_timestamp_name(i)
		if what == "liquid start":
			from = _rd.get_captured_timestamp_gpu_time(i)
		elif what == "liquid end":
			return (_rd.get_captured_timestamp_gpu_time(i) - from) / 1.0e6
	return 0.0


func free_all() -> void:
	if _rd == null or n == Vector3i.ZERO:
		return
	n = Vector3i.ZERO
	for s in _sets.values():
		if s.is_valid() and _rd.uniform_set_is_valid(s):
			_rd.free_rid(s)
	for b in _buf.values():
		_rd.free_rid(b)
	if full.is_valid():
		_rd.free_rid(full)
	_sets.clear()
	_buf.clear()
	_users -= 1
	if _users == 0:
		for op in _shader:
			_rd.free_rid(_shader[op])          # and its pipeline with it
		_shader.clear()
		_pipe.clear()
