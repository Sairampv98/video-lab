extends RefCounted
## Reads what the GPU has computed back in a form that can be kept (pack.comp).

const OPS: Array[String] = ["GRID", "MESH", "DENT", "WET", "BOX"]
const ROWS := 8192                             # strands in one column of the picture

var error := ""
var _rd: RenderingDevice
var _shader := {}
var _pipe := {}
var _out := {}                                 # size: buffer
var _box := RID()
var _sampler := RID()


func _init() -> void:
	_rd = RenderingServer.get_rendering_device()
	if _rd == null:
		error = "the renderer has no compute shaders (Compatibility, or no window)"
		return
	var text := FileAccess.get_file_as_string((get_script() as Script).resource_path.get_base_dir().path_join("pack.comp"))
	for op in OPS:
		var src := RDShaderSource.new()
		src.source_compute = "#version 450\n#define OP_%s\n%s" % [op, text]
		var spirv := _rd.shader_compile_spirv_from_source(src)
		if spirv.compile_error_compute != "":
			error = "%s: %s" % [op, spirv.compile_error_compute]
			push_error(error)
			return
		_shader[op] = _rd.shader_create_from_spirv(spirv, "pack_" + op)
		_pipe[op] = _rd.compute_pipeline_create(_shader[op])
	_box = _rd.storage_buffer_create(24)
	_sampler = _rd.sampler_create(RDSamplerState.new())


func mesh(vertices: RID, count: int) -> PackedByteArray:
	return _run("MESH", vertices, Vector4.ZERO, Vector4i(count, 0, 0, 0), count, count * 20)


## The dents of a skin, 12 bytes for each point that was computed. See played_skin.gd for the way back.
func dents(from: RID, count: int, scale: float) -> PackedByteArray:
	return _run("DENT", from, Vector4(8192.0 * scale, 0, 0, 0), Vector4i(count, 0, 0, 0), count, count * 12)


## How wet each vertex is, a byte for each. `at` is as in world.gd, `Soft.surfaces`.
func wet(attributes: RID, at: int, count: int) -> PackedByteArray:
	return _run("WET", attributes, Vector4.ZERO, Vector4i(count, at & 0xffff, at >> 16, 0), ceili(count / 4.0), count)


## {bytes, corner, side}: a picture of 16 bits for each of x, y, z and a direction, `points` times the columns wide.
func hair(world: Node, h: RefCounted) -> Dictionary:
	var many: int = h.points * h.strands
	_rd.buffer_update(_box, 0, 24, PackedInt32Array([1 << 30, 1 << 30, 1 << 30, -(1 << 30), -(1 << 30), -(1 << 30)]).to_byte_array())
	_run("BOX", h._buf.pos, Vector4.ZERO, Vector4i(many, 0, 0, 0), many, 0)
	var b := _rd.buffer_get_data(_box).to_int32_array()
	var corner := Vector3(b[0], b[1], b[2]) / 1000.0
	var side := maxf(maxf(b[3] - b[0], b[4] - b[1]), maxf(b[5] - b[2], 1.0)) / 1000.0
	var n := picture(h.points, h.strands)
	return {"corner": corner, "side": side, "bytes": world.keep_hair(h, n, corner, side)}


static func picture(points: int, strands: int) -> Vector2i:
	return Vector2i(points * ceili(strands / float(ROWS)), mini(strands, ROWS))


func grid(texture: RID, n: Vector3i, channels: int) -> PackedByteArray:
	var all := n.x * n.y * n.z
	return _run("GRID", texture, Vector4.ZERO, Vector4i(n.x, n.y, n.z, channels), all, all * channels * 2)


func _run(op: String, from: RID, box: Vector4, n: Vector4i, count: int, size: int) -> PackedByteArray:
	var room := maxi((size + 3) / 4 * 4, 16)
	if not _out.has(room):
		_out[room] = _rd.storage_buffer_create(room)
	var all: Array[RDUniform] = []
	for k in 3 if op == "BOX" else 2:
		var u := RDUniform.new()
		u.binding = k
		u.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
		if k == 0 and op == "GRID":
			u.uniform_type = RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE
			u.add_id(_sampler)
		u.add_id([from, _out[room], _box][k])
		all.append(u)
	if op == "BOX":
		all.remove_at(1)                       # it writes into the box only
	var bound := _rd.uniform_set_create(all, _shader[op], 0)
	var pc := PackedFloat32Array([box.x, box.y, box.z, box.w]).to_byte_array()
	pc.append_array(PackedInt32Array([n.x, n.y, n.z, n.w]).to_byte_array())
	var list := _rd.compute_list_begin()
	_rd.compute_list_bind_compute_pipeline(list, _pipe[op])
	_rd.compute_list_bind_uniform_set(list, bound, 0)
	_rd.compute_list_set_push_constant(list, pc, 32)
	_rd.compute_list_dispatch(list, mini(1024, ceili(count / 64.0)), ceili(count / 65536.0), 1)
	_rd.compute_list_end()
	var got := _rd.buffer_get_data(_out[room], 0, room).slice(0, size) if size > 0 else PackedByteArray()
	_rd.free_rid(bound)
	return got


func _notification(what: int) -> void:
	if what != NOTIFICATION_PREDELETE or _rd == null:
		return
	for r: RID in _out.values() + _shader.values() + [_box, _sampler]:      # a pipeline goes with its shader
		if r.is_valid():
			_rd.free_rid(r)
