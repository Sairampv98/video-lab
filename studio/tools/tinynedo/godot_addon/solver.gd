extends RefCounted
## The tinyNeDO solver on Godot's RenderingDevice.
##
## The compute shaders and the network's weights in upstream/ are tinyNeDO's own, unmodified (Apache-2.0); those in shaders/ are
## changed from them, see there. This file is the loop around them: it makes the buffers, fills the parameters and records the passes in the order of tinyNeDO's
## native/vulkan/src/tinynedo_vulkan.cpp at the commit named in README.md. conformance.gd checks it against tinyNeDO's
## own reference results.
##
## Left out, because nothing here uses them: rigid bodies, the 3D distance texture, tearing, cooperative matrices.
##
## Use: make(mesh, ee), then step(params) once per frame, then positions(). free_all() when done.
## `mesh` is a Dictionary from mesh_builder.gd. Positions are in the world's metres.

@warning_ignore_start("integer_division")      # meant: counts and indices

const UNIFORM := ["sim", "caps", "dat", "rod_params"]
# pass -> [shader file, its buffers in the order of their bindings]
const PASSES := {
	"prepare": ["physics_prepare", ["sim", "caps", "pos", "vel", "inertial", "candidate", "pred", "pin_targets"]],
	"vertex_grad": ["physics_vertex_grad", ["sim", "caps", "pos", "vel", "inertial", "candidate", "grad", "rest", "grad_acc"]],
	"cloth_grad": ["physics_cloth_grad", ["sim", "faces", "face_dm", "face_area", "hinges", "hinge_w", "vel", "candidate", "grad_acc"]],
	"tet_grad": ["tet_grad", ["tets", "tet_dm", "tet_mat", "candidate", "grad_acc"]],
	"rod": ["rod_grad", ["rod_params", "rod_segs", "rod_seg_meta", "rod_bends", "rod_bend_meta", "candidate", "vel", "grad_acc", "pos", "ribbon_pos", "ribbon_norm"]],
	"resolve": ["grad_resolve", ["grad", "grad_acc"]],
	"broad": ["broadphase_contact", ["sim", "faces", "edges", "rest", "pos", "candidate", "grad_acc", "vt_table", "vt_cells",
		"vt_pairs", "pair_counts", "ee_pairs", "indirect", "vt_elems", "vt_rank", "vt_q", "ee_table", "ee_cells", "ee_elems",
		"ee_rank", "ee_q", "block_sums"]],
	"dat_trunc": ["dat_truncate", ["dat", "faces", "edges", "vt_pairs", "ee_pairs", "pair_counts", "candidate", "pred", "update", "frac"]],
	"dat_ops": ["dat_ops", ["dat", "caps", "pos", "vel", "candidate", "update", "raw_grad", "last_grad", "last_update", "log_scale", "pred", "frac"]],
	"finish_step": ["finish_step", ["dat", "pos", "vel", "candidate"]],
	"reduce": ["nedo_reduce", ["grad", "raw_grad", "stats", "pool", "coarse_acc"]],
	"encode": ["nedo_encode", ["weights", "raw_grad", "last_grad", "last_update", "log_scale", "stats", "h0", "v"]],
	"restrict": ["nedo_restrict", ["cluster_id", "v", "coarse_acc"]],
	"coarse1": ["nedo_coarse1", ["weights", "cluster_inv", "coarse_row", "coarse_nbr", "coarse_acc", "coarse_h"]],
	"super": ["nedo_super", ["weights", "super_id", "super_inv", "super_row", "super_nbr", "coarse_h", "super_acc", "super_h", "super_out"]],
	"coarse2": ["nedo_coarse2", ["weights", "coarse_row", "coarse_nbr", "coarse_h", "coarse_out"]],
	"update": ["nedo_update_scalar", ["weights", "csr_row", "csr_nbr", "h0", "v", "dir", "pool", "cluster_id", "coarse_out"]],
	"finish": ["nedo_finish", ["weights", "raw_grad", "log_scale", "update", "dir", "pool"]],
}
# pass -> our own file for it: the network's two large passes, and what else needs subgroups, for a GPU without them
const OURS := {"update": "nedo_update", "encode": "nedo_encode"}
const PLAIN := {"reduce": "nedo_reduce_plain"}
const DEFAULTS := {
	"substeps": 2, "iterations": 8, "dt": 1.0 / 60.0, "gravity": 9.81, "damping": 0.3, "mu": 30.0, "ka": 30.0,
	"warp_scale": 1.0, "weft_scale": 1.0, "wind": Vector3.ZERO, "wind_drag": 0.0, "wind_lift": 0.0, "floor_y": -1000.0,
	"contact_r": 0.012, "contact_k": 1.8e4, "sdf_k": 5.0e4, "friction": 0.35, "friction_eps": 0.01, "query_radius": 0.036,
	"sphere": Vector4(0, -10, 0, 0), "sphere_vel": Vector3.ZERO, "rod_drag": 0.0,
	"self_contact": true,          # false: it may pass through itself, and there is no limit to its speed
}
const MAX_CAPSULES := 32
# the self-contact search (broadphase_contact.comp)
enum { CLEAR, EXTENT, COUNT, SCAN, SCAN_ADD, SCATTER, QUERY_VT, QUERY_EE, CHECK, REBUILD_VT, REBUILD_EE, INDIRECT, VT_GRAD, EE_GRAD }
const STATE_WORDS := 16
const SCAN_BLOCK := 1024
const MIN_PAIRS := 65536
const PAIRS_PER_ELEMENT := 16
const MAX_PAIRS := 16777216        # 128 MiB of pairs, the largest storage buffer every Vulkan device can bind
const LOG_SCALE_START := -9.21034037

static var no_subgroups := false    # true: as on a GPU without them (for tests)

var rd: RenderingDevice
var n := 0                         # vertices
var _own := 0                      # those the network moves, the first ones; the others are only touched
var error := ""
var _f := 0
var _h := 0
var _e := 0
var _t := 0
var _c := 0
var _s := 0
var _segs := 0
var _bends := 0
var _strands := 0
var _nodes := 0
var _ee := false
var _table := 1024
var _stride := 0
var _vt_pairs := 0
var _ee_pairs := 0
var _rest_excl_r2 := 0.0025
var _caps := 0
var _pins := false
var _buf := {}
var _pipe := {}
var _list := -1


# ---------------------------------------------------------------------------------------------- setting up

## Returns "" or what went wrong. `ee` also finds edge-against-edge contacts of the cloth with itself (slower).
func make(mesh: Dictionary, ee := false) -> String:
	rd = RenderingServer.create_local_rendering_device()
	if rd == null:
		return _fail("no GPU device: Godot needs a window and the Forward+ or Mobile renderer's driver (not --headless)")
	n = mesh.positions.size() / 4
	_own = mesh.get("touched_from", n)
	_f = _count(mesh, "faces", 4)
	_h = _count(mesh, "hinges", 4)
	_e = _count(mesh, "edges", 2)
	_t = _count(mesh, "tets", 4)
	_c = mesh.cluster_inv_size.size()
	_s = _count(mesh, "super_inv_size", 1)
	_segs = _count(mesh, "rod_segs", 2)
	_bends = _count(mesh, "rod_bends", 4)
	_strands = mesh.get("num_strands", 0)
	_nodes = mesh.get("nodes_per_strand", 0)
	_ee = ee and _e > 0
	if mesh.get("rest_excl_r2", 0.0) > 0.0:
		_rest_excl_r2 = mesh.rest_excl_r2
	var here: String = get_script().resource_path.get_base_dir() + "/upstream/"
	var weights := FileAccess.get_file_as_bytes(here + "tiny_nedo_v3_w32.f16.bin")
	if weights.size() != 26768:
		return _fail("the weights are missing or damaged: " + here + "tiny_nedo_v3_w32.f16.bin")

	_uniform("sim", 256)
	_uniform("caps", 16 + MAX_CAPSULES * 48)
	_uniform("dat", 128)
	_uniform("rod_params", 32)
	_store("weights", weights.size() * 2, _as_floats(weights))
	var pos: PackedByteArray = mesh.positions.to_byte_array()
	for k in ["pos", "inertial", "candidate"]:
		_store(k, n * 16, pos)
	_store("vel", n * 16, _pinned_velocity(mesh.pinned))
	_store("rest", n * 16, mesh.rest_pos.to_byte_array())
	for k in ["pred", "pin_targets", "grad", "raw_grad", "last_grad", "last_update", "update", "dir"]:
		_store(k, n * 16)
	_store("grad_acc", n * 32)
	_store("frac", n * 4)
	_store("log_scale", 32, _log_scale(PackedFloat32Array([LOG_SCALE_START, LOG_SCALE_START, LOG_SCALE_START]), true))
	for row in [["faces", "faces"], ["face_dm", "face_dm_inv"], ["face_area", "face_area"], ["hinges", "hinges"],
			["hinge_w", "hinge_weight"], ["edges", "edges"], ["tets", "tets"], ["tet_dm", "tet_dm_inv"], ["tet_mat", "tet_mat"],
			["csr_row", "csr_row_ptr"], ["csr_nbr", "csr_neighbors"], ["cluster_id", "cluster_id"], ["cluster_inv", "cluster_inv_size"],
			["coarse_row", "coarse_row_ptr"], ["coarse_nbr", "coarse_neighbors"], ["super_id", "super_id"], ["super_inv", "super_inv_size"],
			["super_row", "super_row_ptr"], ["super_nbr", "super_neighbors"], ["rod_segs", "rod_segs"], ["rod_seg_meta", "rod_seg_meta"],
			["rod_bends", "rod_bends"], ["rod_bend_meta", "rod_bend_meta"]]:
		var bytes: PackedByteArray = mesh[row[1]].to_byte_array() if mesh.has(row[1]) else PackedByteArray()
		_store(row[0], bytes.size(), bytes)
	for k in ["super_acc", "super_h", "super_out"]:
		_store(k, _s * 128)
	for k in ["coarse_acc", "coarse_h", "coarse_out"]:
		_store(k, _c * 128)
	_store("stats", _groups(n) * 16)
	_store("pool", 128)
	_store("h0", n * 128)
	_store("v", n * 128)
	_store("ribbon_pos", _strands * _nodes * 32)
	_store("ribbon_norm", _strands * _nodes * 32)

	while _table < _f or _table < _e:
		_table <<= 1
	_stride = _blocks(maxi(maxi(_table, n), maxi(_e, 1)))
	_vt_pairs = clampi(PAIRS_PER_ELEMENT * n, MIN_PAIRS, MAX_PAIRS) if _f > 0 else 1
	_ee_pairs = clampi(PAIRS_PER_ELEMENT * _e, MIN_PAIRS, MAX_PAIRS) if _ee else 0
	var sizes: PackedFloat32Array = mesh.positions if mesh.has("touched_from") else mesh.rest_pos
	_contact_buffers("vt", _f, n, _half_extent_limit(sizes, mesh.get("faces"), 4, 3))
	_contact_buffers("ee", _e if _ee else 0, _e if _ee else 0, _half_extent_limit(sizes, mesh.get("edges"), 2, 2))
	_store("vt_pairs", _vt_pairs * 8)
	_store("ee_pairs", _ee_pairs * 8)
	_store("block_sums", 2 * _stride * 4)
	_store("pair_counts", 16)
	_store("indirect", 128)
	# The shader that writes the dispatch sizes has `indirect` bound, and Godot allows a buffer one kind of use per
	# compute list, so the dispatches read them from a copy.
	_buf["args"] = rd.storage_buffer_create(128, _zeros(128), RenderingDevice.STORAGE_BUFFER_USAGE_DISPATCH_INDIRECT)

	var plain := no_subgroups or not _has_subgroups()
	for k in PASSES:
		if (k == "rod" and _segs == 0) or (k == "super" and _s == 0) or (k == "tet_grad" and _t == 0) \
				or (k in ["broad", "cloth_grad"] and _f == 0):
			continue
		var path: String = here + "shaders/" + PASSES[k][0] + ".comp"
		if OURS.has(k) or (plain and PLAIN.has(k)):
			path = here.trim_suffix("upstream/") + "shaders/" + (OURS[k] if OURS.has(k) else PLAIN[k]) + ".comp"
		var why := _make_pass(k, path, plain)
		if why != "":
			return _fail(why)
	return ""


func free_all() -> void:
	if rd == null:
		return
	for k in _pipe:
		for r in ["set", "pipeline", "shader"]:
			if _pipe[k][r].is_valid():
				rd.free_rid(_pipe[k][r])
	for k in _buf:
		rd.free_rid(_buf[k])
	_pipe.clear()
	_buf.clear()
	rd.free()
	rd = null


func _fail(why: String) -> String:
	error = why
	free_all()
	return why


## The weights are 16-bit floats in their file. As 32-bit ones they need no GPU with 16-bit floats, and are read faster.
func _as_floats(halves: PackedByteArray) -> PackedByteArray:
	var out := _zeros(halves.size() * 2)
	for i in halves.size() / 2:
		out.encode_float(i * 4, halves.decode_half(i * 2))
	return out


## Whether compute shaders have subgroups with sums. Godot 4.8 knows it but has no names for it in GDScript: limit 40 is the
## shader stages with subgroups (16 is compute), limit 41 what they can do (4 is sums). A Godot that has other numbers there
## answers with something that has neither bit, and gets the shaders without subgroups.
func _has_subgroups() -> bool:
	return rd.limit_get(40 as RenderingDevice.Limit) & 16 != 0 and rd.limit_get(41 as RenderingDevice.Limit) & 4 != 0


func _make_pass(k: String, path: String, plain: bool) -> String:
	var src := RDShaderSource.new()
	src.language = RenderingDevice.SHADER_LANGUAGE_GLSL
	# The files stay as tinyNeDO ships them. The network's activations are kept in 32 bits instead of 16 here: on the AMD
	# GPU this was written on, 16 bits missed tinyNeDO's own limits in two of its six test scenes, 32 bits meets them all.
	# With the weights in 32 bits too, nothing needs 16-bit floats, which older GPUs do not have.
	src.source_compute = FileAccess.get_file_as_string(path).replace("float16_t v_buf[]", "float v_buf[]") \
		.replace("float16_t weights[]", "float weights[]").replace("#extension GL_EXT_shader_16bit_storage : require", "") \
		.replace("#extension GL_EXT_shader_explicit_arithmetic_types_float16 : require", "")
	if plain:
		src.source_compute = src.source_compute.replace("#define SUBGROUPS 1", "#define SUBGROUPS 0")
	if src.source_compute == "":
		return "cannot read " + path
	var spirv := rd.shader_compile_spirv_from_source(src)
	if spirv.compile_error_compute != "":
		return "%s: %s" % [path.get_file(), spirv.compile_error_compute]
	var shader := rd.shader_create_from_spirv(spirv)
	if not shader.is_valid():
		return path.get_file() + ": this GPU does not take the shader"
	var bound: Array[RDUniform] = []
	for i in PASSES[k][1].size():
		var u := RDUniform.new()
		u.binding = i
		u.uniform_type = RenderingDevice.UNIFORM_TYPE_UNIFORM_BUFFER if PASSES[k][1][i] in UNIFORM else RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
		u.add_id(_buf[PASSES[k][1][i]])
		bound.append(u)
	var made := {"shader": shader, "set": rd.uniform_set_create(bound, shader, 0), "pipeline": rd.compute_pipeline_create(shader)}
	_pipe[k] = made
	return "" if made.set.is_valid() and made.pipeline.is_valid() else path.get_file() + ": no pipeline"


func _count(mesh: Dictionary, key: String, per: int) -> int:
	return mesh[key].size() / per if mesh.has(key) else 0


func _zeros(size: int) -> PackedByteArray:
	var b := PackedByteArray()
	b.resize(size)
	return b


func _store(key: String, size: int, data := PackedByteArray()) -> void:
	size = (maxi(size, 16) + 15) & ~15
	var full := data.duplicate()
	full.resize(size)                  # resize fills with zeros
	_buf[key] = rd.storage_buffer_create(size, full)


func _uniform(key: String, size: int) -> void:
	_buf[key] = rd.uniform_buffer_create(size, _zeros(size))


func _contact_buffers(key: String, elements: int, queries: int, limit: float) -> void:
	var table := _zeros((2 * _table + STATE_WORDS) * 4 if elements > 0 else 16)
	if elements > 0:
		table.encode_float((2 * _table + 2) * 4, limit)
	_store(key + "_table", table.size(), table)
	_store(key + "_cells", elements * 32)
	_store(key + "_elems", elements * 32)
	_store(key + "_rank", elements * 8)
	_store(key + "_q", queries * 8)


## Four times the largest half extent of a triangle (or edge) at rest: the search's cells do not grow past it.
func _half_extent_limit(rest: PackedFloat32Array, idx, stride: int, corners: int) -> float:
	var h := 0.0
	if idx != null:
		for e in idx.size() / stride:
			for k in 3:
				var lo := INF
				var hi := -INF
				for c in corners:
					var x := rest[idx[e * stride + c] * 4 + k]
					lo = minf(lo, x)
					hi = maxf(hi, x)
				h = maxf(h, 0.5 * (hi - lo))
	return 4.0 * h if h > 0.0 else INF


func _pinned_velocity(pinned: PackedFloat32Array) -> PackedByteArray:
	var v := PackedFloat32Array()
	v.resize(n * 4)
	for i in n:
		v[i * 4 + 3] = pinned[i]
	return v.to_byte_array()


func _log_scale(three: PackedFloat32Array, both: bool) -> PackedByteArray:
	var v := PackedFloat32Array([three[0], three[1], three[2], 0, 0, 0, 0, 0])
	if both:
		for k in 3:
			v[4 + k] = three[k]
	return v.to_byte_array()


# ---------------------------------------------------------------------------------------------- what the caller sets

func _write(key: String, bytes: PackedByteArray) -> void:
	rd.buffer_update(_buf[key], 0, bytes.size(), bytes)


## Back to `positions` (4 floats per vertex, the fourth its mass), at rest.
func reset(positions_and_mass: PackedFloat32Array, pinned: PackedFloat32Array) -> void:
	var p := positions_and_mass.to_byte_array()
	for k in ["pos", "inertial", "candidate"]:
		_write(k, p)
	_write("vel", _pinned_velocity(pinned))
	for k in ["pred", "pin_targets"]:
		_write(k, _zeros(n * 16))
	forget()
	_pins = false


## Where the pinned vertices go in the next step: 4 floats per vertex, the fourth 1 where the target counts.
func set_pin_targets(targets: PackedByteArray) -> void:
	_write("pin_targets", targets)
	_pins = true


## Only these triangles (4 numbers each) and edges (2) take part from now on: the mesh's own ones first, then those near it.
func set_near(faces: PackedInt32Array, edges: PackedInt32Array) -> void:
	_f = faces.size() / 4
	_e = edges.size() / 2
	if _f > 0:
		_write("faces", faces.to_byte_array())
	if _e > 0:
		_write("edges", edges.to_byte_array())


## 12 floats per capsule: one end, radius, other end, 0, velocity, 0. A sphere has both ends in one place.
func set_capsules(rows: PackedFloat32Array) -> void:
	_caps = mini(rows.size() / 12, MAX_CAPSULES)
	var b := PackedInt32Array([_caps, 0, 0, 0]).to_byte_array()
	b.append_array(rows.slice(0, _caps * 12).to_byte_array())
	_write("caps", b)


## How far a point may go in one substep, 0 for no limit. This is how tinyNeDO keeps cloth from passing through itself,
## and so it is also a limit to its speed: reach / (dt / substeps).
static func reach(p: Dictionary) -> float:
	var q := DEFAULTS.merged(p, true)
	return 0.5 * 0.85 * q.query_radius if q.self_contact else 0.0


## The network starts afresh: without what it remembers of its last steps, and with its first step size.
func forget() -> void:
	for k in ["last_grad", "last_update"]:
		_write(k, _zeros(n * 16))
	_write("log_scale", _log_scale(PackedFloat32Array([LOG_SCALE_START, LOG_SCALE_START, LOG_SCALE_START]), true))


## Puts points somewhere else between two steps: positions with their masses, and velocities with the held marks.
func move(positions_and_mass: PackedFloat32Array, velocities: PackedFloat32Array) -> void:
	_write("pos", positions_and_mass.to_byte_array())
	_write("vel", velocities.to_byte_array())


func _write_params(p: Dictionary, sub_dt: float) -> void:
	var q := DEFAULTS.merged(p, true)
	var ball: Vector4 = q.sphere
	var bv: Vector3 = q.sphere_vel
	var wind: Vector3 = q.wind
	var bulk: float = q.ka + q.mu
	var b := PackedInt32Array([n, _f, _h, _e]).to_byte_array()
	b.append_array(PackedFloat32Array([sub_dt, q.gravity, q.damping, q.mu,
		bulk, (-bulk - q.mu) / 2.0e-10, q.contact_r, q.contact_k,
		q.friction, q.friction_eps, q.query_radius, 0.0,
		0, 0, 0, 0]).to_byte_array())                                         # nobody pulls at a vertex
	b.append_array(PackedInt32Array([-1, _vt_pairs]).to_byte_array())
	b.append_array(PackedFloat32Array([_rest_excl_r2]).to_byte_array())
	b.append_array(PackedInt32Array([_table - 1]).to_byte_array())
	var box := PackedFloat32Array([0, -10, 0, 0, 0.1, 0.1, 0.1, 0.12, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0]).to_byte_array()   # no box
	b.append_array(PackedFloat32Array([ball.x, ball.y, ball.z, ball.w, bv.x, bv.y, bv.z, q.sdf_k]).to_byte_array())
	b.append_array(box)
	b.append_array(PackedInt32Array([_ee_pairs, int(_ee), _caps, int(_pins)]).to_byte_array())
	b.append_array(PackedFloat32Array([wind.x, wind.y, wind.z, q.wind_drag, q.warp_scale, q.weft_scale, q.wind_lift, q.floor_y]).to_byte_array())
	_write("sim", b)
	b = PackedInt32Array([n, _f]).to_byte_array()
	b.append_array(PackedFloat32Array([sub_dt, 0.85, reach(q), ball.w, q.floor_y]).to_byte_array())
	b.append_array(PackedInt32Array([_caps]).to_byte_array())
	b.append_array(PackedFloat32Array([ball.x, ball.y, ball.z, ball.w]).to_byte_array())
	b.append_array(box)
	_write("dat", b)
	if _segs > 0:
		b = PackedInt32Array([_segs, _bends, 0, 0]).to_byte_array()
		b.append_array(PackedFloat32Array([wind.x, wind.y, wind.z, q.rod_drag]).to_byte_array())
		_write("rod_params", b)


# ---------------------------------------------------------------------------------------------- recording passes

func _groups(count: int) -> int:
	return (count + 63) / 64


func _blocks(count: int) -> int:
	return (count + SCAN_BLOCK - 1) / SCAN_BLOCK


func _bind(k: String, push: PackedByteArray) -> void:
	rd.compute_list_bind_compute_pipeline(_list, _pipe[k].pipeline)
	rd.compute_list_bind_uniform_set(_list, _pipe[k].set, 0)
	if not push.is_empty():
		rd.compute_list_set_push_constant(_list, push, push.size())


func _run(k: String, groups: int, push := PackedByteArray()) -> void:
	if groups > 0:
		_bind(k, push)
		rd.compute_list_dispatch(_list, groups, 1, 1)


func _run_indirect(k: String, offset: int, push: PackedByteArray) -> void:
	_bind(k, push)
	rd.compute_list_dispatch_indirect(_list, _buf.args, offset)


func _wait() -> void:
	rd.compute_list_add_barrier(_list)


func _take_args() -> void:
	rd.compute_list_end()
	rd.buffer_copy(_buf.indirect, _buf.args, 0, 0, 128)
	_list = rd.compute_list_begin()


func _ints(a: int, b := 0, c := 0, d := 0) -> PackedByteArray:
	return PackedInt32Array([a, b, c, d]).to_byte_array()


func _one(a: int) -> PackedByteArray:
	return PackedInt32Array([a]).to_byte_array()


func _both(op: int, vt: int, ee: int) -> void:
	_run("broad", vt, _ints(op, 0))
	if _ee:
		_run("broad", ee, _ints(op, 1))
	_wait()


## Finds the pairs of vertex and triangle (and edge and edge) that are close to each other.
func _broadphase() -> void:
	var gt := _groups(_table)
	_both(CLEAR, gt, gt)
	_both(EXTENT, _groups(_f), _groups(_e))
	_both(COUNT, _groups(_f), _groups(_e))
	for op in [SCAN, SCAN_ADD]:
		_run("broad", _blocks(_table), _ints(op, 0, _table, 0))
		if _ee:
			_run("broad", _blocks(_table), _ints(op, 1, _table, _stride))
		_wait()
	_both(SCATTER, _groups(_f), _groups(_e))
	_run("broad", _groups(n), _ints(QUERY_VT, 0))
	if _ee:
		_run("broad", _groups(_e), _ints(QUERY_EE, 1))
	_wait()
	_run("broad", 1, _ints(CHECK))
	_take_args()
	# only does something when there were more pairs than fit
	var at := 0
	for row in [[SCAN, 2, 3], [SCAN_ADD, 2, 3], [-1, 0, 1]]:
		_run_indirect("broad", 32 + at, _ints(row[0], 2, n, 0) if row[0] >= 0 else _ints(REBUILD_VT, 0))
		if _ee:
			_run_indirect("broad", 80 + at, _ints(row[0], 3, _e, _stride) if row[0] >= 0 else _ints(REBUILD_EE, 1))
		_wait()
		at += 16
	_run("broad", 1, _ints(INDIRECT))
	_take_args()


## The network: from the gradient to a step for every vertex that is its own. Points that are only touched stay out of it:
## thousands of them that never move would drown the others in its averages.
func _network() -> void:
	var g := _groups(_own)
	var pc := _ints(_own, g, _c)
	_run("reduce", g, pc); _wait()
	_run("encode", g, pc); _wait()
	_run("restrict", _groups(_own * 32), pc); _wait()
	_run("coarse1", _c, pc)
	if _s > 0:
		_run("super", _s, _ints(_c, _s, 0))
	_wait()
	if _s > 0:
		for row in [[1, _c], [2, _s], [3, _s], [4, _c]]:
			_run("super", row[1], _ints(_c, _s, row[0])); _wait()
	_run("coarse2", _c, pc); _wait()
	_run("update", g, pc); _wait()
	_run("finish", g, pc); _wait()


## Shortens the moves that would take the cloth through itself; `from` is 1 for the first guess, 3 for the network's step.
func _truncate(from: int, touch: bool) -> void:
	_run("dat_trunc", _groups(n), _one(0)); _wait()
	if touch:
		_run_indirect("dat_trunc", 0, _one(from))
		if _ee:
			_run_indirect("dat_trunc", 16, _one(from + 1))
		_wait()


func _go() -> void:
	rd.compute_list_end()
	_list = -1
	rd.submit()
	rd.sync()


## One frame of `dt` seconds. `p` holds what differs from DEFAULTS.
func step(p := {}) -> void:
	var q := DEFAULTS.merged(p, true)
	var subs := maxi(q.substeps, 1)
	var touch: bool = _f > 0 and q.self_contact
	_write_params(q, q.dt / subs)
	_list = rd.compute_list_begin()
	for sub in subs:
		_run("prepare", _groups(n)); _wait()
		if touch:
			_broadphase()
		_truncate(1, touch)
		_run("dat_ops", _groups(n), _one(0)); _wait()
		for it in maxi(q.iterations, 1):
			_run("vertex_grad", _groups(n)); _wait()
			if _f > 0:
				_run("cloth_grad", _groups(maxi(_f, _h)))
			if _t > 0:
				_run("tet_grad", _groups(_t), _one(_t))
			if _segs > 0:
				_run("rod", _groups(maxi(_segs, _bends)), _rod_push(0, Vector3.ZERO, 0.0))
			if touch:
				_run_indirect("broad", 0, _ints(VT_GRAD, 0))
				if _ee:
					_run_indirect("broad", 16, _ints(EE_GRAD, 1))
			_wait()
			_run("resolve", _groups(n), _one(n)); _wait()
			_network()
			_truncate(3, touch)
			_run("dat_ops", _groups(n), _one(1)); _wait()
		_run("finish_step", _groups(n)); _wait()
	_go()


func _rod_push(op: int, camera: Vector3, half_width: float) -> PackedByteArray:
	var b := _ints(op, _strands, _nodes)
	b.append_array(PackedFloat32Array([camera.x, camera.y, camera.z, half_width]).to_byte_array())
	return b


# ---------------------------------------------------------------------------------------------- reading back

func read(key: String) -> PackedFloat32Array:
	return rd.buffer_get_data(_buf[key]).to_float32_array()


## 4 floats per vertex: where it is, and its mass.
func positions() -> PackedFloat32Array:
	return read("pos").slice(0, n * 4)


## The speed of the fastest of its own points, in metres per second.
func fastest() -> float:
	var v := read("vel")
	var top := 0.0
	for i in _own:
		top = maxf(top, v[i * 4] ** 2 + v[i * 4 + 1] ** 2 + v[i * 4 + 2] ** 2)
	return sqrt(top)


## Hair as flat ribbons that face the camera: [positions, normals], two vertices per node, 4 floats each.
func ribbons(camera: Vector3, half_width: float) -> Array:
	_list = rd.compute_list_begin()
	_run("rod", _groups(_strands * _nodes), _rod_push(1, camera, half_width))
	_go()
	return [read("ribbon_pos"), read("ribbon_norm")]


## How full the list of close pairs got: more than `room` and contacts were lost.
func contacts() -> Dictionary:
	var out := {}
	for k in (["vt", "ee"] if _ee else ["vt"]) if _f > 0 else []:
		var s := rd.buffer_get_data(_buf[k + "_table"], 2 * _table * 4, STATE_WORDS * 4)
		out[k] = {"most": s.decode_u32(16), "overflows": s.decode_u32(20), "room": _vt_pairs if k == "vt" else _ee_pairs}
	return out


# ---------------------------------------------------------------------------------------------- for conformance.gd

func forward_only(grad: PackedFloat32Array, last_grad: PackedFloat32Array, last_update: PackedFloat32Array, scale: PackedFloat32Array) -> Array:
	_write("grad", grad.to_byte_array())
	_write("last_grad", last_grad.to_byte_array())
	_write("last_update", last_update.to_byte_array())
	_write("log_scale", _log_scale(scale, false))
	_list = rd.compute_list_begin()
	_network()
	_go()
	return [read("update").slice(0, n * 4), read("log_scale").slice(4, 7)]


func gradient_only(p: Dictionary) -> PackedFloat32Array:
	var q := DEFAULTS.merged(p, true)
	_write_params(q, q.dt / maxi(q.substeps, 1))
	_list = rd.compute_list_begin()
	_run("vertex_grad", _groups(n)); _wait()
	if _f > 0:
		_run("cloth_grad", _groups(maxi(_f, _h))); _wait()
	if _t > 0:
		_run("tet_grad", _groups(_t), _one(_t)); _wait()
	_run("resolve", _groups(n), _one(n))
	_go()
	return read("grad").slice(0, n * 4)
