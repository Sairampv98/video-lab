extends Node
## All soft bodies of one World3D on the GPU, in the same buffers, so they touch each other. It ticks with the physics and
## writes the result straight into the meshes that are drawn: nothing comes back to the CPU except bounds and pushes.

@warning_ignore_start("integer_division")      # meant: counts and indices

const Parts := preload("parts.gd")
const Pose := preload("pose.gd")
const OPS: Array[String] = ["SHIFT", "SKIN", "PINS", "KICK", "MOVE", "FORGET", "CLEAR", "HALF", "HASH", "FIND", "PREDICT", "SOLVE", "SERIAL",
	"VOLUME", "INFLATE", "DRAIN", "TOUCH", "COVER", "FINISH", "BEAR", "FACES", "NORMALS", "SEEP", "DRAW"]
const Quality := preload("../quality.gd")
const HAIR_SHAPE := preload("hair_shape.gdshaderinc")      # so that an exported game has it, however little is exported
const FLESH_OPS: Array[String] = ["HOME", "SWING", "PRESS", "YIELD", "DENT", "SHOW"]
const STRAND_OPS: Array[String] = ["NEAR", "STEP", "TIED", "DRAW", "KEEP"]
const TOUCHES := 10                            # K in soft.comp
const SLOTS := 128
const SHAPES := 256
const PLANES := 4096
const FLUIDS := 16
const STAND := 4                               # ticks from one look of stand_in.gd to the next
const SCALE := 1.0e4                           # pushes come back as whole numbers of 1 / SCALE N s

## One soft body. Whoever makes it fills in the first part, world.gd the rest.
class Soft:
	var topo: Dictionary
	var points: PackedVector3Array             # in the world, where it starts
	var rest: PackedVector3Array               # its shape without any force
	var inv_mass: PackedFloat32Array
	var layer := 1
	var mask := 1
	var exclude: Array[RID] = []
	var gravity := Vector3(0, -9.8, 0)
	var gravity_scale := 1.0
	var density := 1500.0
	var soak := 1.5
	var dry := 20.0
	var cling := 1.0                           # how much more it rubs on the skin when it is wet
	var press := Vector3.ZERO
	var gas := 0.0
	var wind := Vector3.ZERO
	var drag := 0.0
	var damping := 0.01
	var air_damping := 0.0
	var thick := 0.01
	var friction := 0.5
	var itself := false
	var still := false
	var node: Node3D                           # the node it is drawn by: hidden or stopped, it waits (cloud batch 62)
	var give := Vector3(0.0, 0.0, 0.01)
	var shrink := 1.0
	var kick := Vector3.ZERO
	var pull_limit := 0.0                      # clothes: see soft_body.gd
	var pace := Vector3.ZERO                   # the speed of its held points as far as they may pull at it
	var spared := Vector3.ZERO                 # the speed above that, which it was given
	var held_at := Vector3.INF                 # where they were, on average
	var held_rows := PackedFloat32Array()
	var substeps := 10
	var thrifty := false                       # low quality: half of the points look for what they touch, by turns
	var pins := {}                             # point -> where to
	var kicks := {}                            # point -> N s
	var to_local := Transform3D.IDENTITY
	var move := Transform3D.IDENTITY
	var surfaces := []                         # [vertex buffer, vertices, draw rows, attribute buffer or RID(), where the wetness is in it and how far apart]
	var damp := 0.0                            # seconds for which it may still be wet
	var areas := true                          # Area3D nodes change its gravity, damping and wind
	var remass := false                        # inv_mass has changed
	var first_face := 0
	var slot_before := 0
	var age := 0                               # ticks since it is here
	var stand := RID()                         # the body that rays and areas find in its place, see stand_in.gd
	var stood := Callable()                    # gets the triangles, now and then
	var watch := false                         # `now` is wanted
	var now := PackedVector3Array()            # its points a frame or two ago
	var box := AABB()                          # as it was at `stamp`: the GPU answers a few ticks late
	var speed := 0.0
	var stamp := 0
	var slot := -1
	var first := 0
	var serial := Vector2i.ZERO
	var volume := 1.0
	var heft := 0.0                            # what one of its points weighs, in kg
	var widest := 0.0                          # its longest edge at rest
	var settle := 0.4                          # seconds to get from the rest pose into the one it starts in
	var pose: Pose                             # what it is worn on, with `skin` as Pose.skin_rows() gives it
	var skin := PackedFloat32Array()
	var bends := []                            # what the blend shapes do to it, from Pose.bends()
	var on_skin := PackedByteArray()           # 1: held by the skin
	var loose := PackedFloat32Array()          # how far each point may go from the skin, < 0: anywhere
	var _held := {}
	var _held_skin := PackedByteArray()
	var _draws := []                           # [uniform set, first, vertices]

## A mesh that only follows its skeleton or its node: what clothes lie on and hair grows from.
class Follow:
	var pose: Pose
	var skin: PackedFloat32Array
	var bends := []                            # as in Soft
	var tris := PackedInt32Array()             # empty: nothing can touch it
	var size := 0.0
	var wearers := []                          # the Soft and Hair it is for
	var slot := -1
	var first := 0
	var _last := Transform3D.IDENTITY

## Skin that gives way: some of the points of a Follow, its first ones. See flesh.comp.
class Flesh:
	var ground: Follow
	var count := 0                             # how many of its points
	var inv_mass := PackedFloat32Array()
	var rows := PackedByteArray()              # `Flesh` in flesh.comp, one for each
	var ring := PackedInt32Array()
	var fine := PackedByteArray()              # `Fine` there, the vertices of all surfaces
	var surfaces := []                         # [vertex buffer, its vertices, first in `fine`, how many there, surface]
	var substeps := 4
	var layer := 1
	var mask := 1
	var exclude: Array[RID] = []
	var bones := RID()                         # the skeleton of the renderer
	var changed := false                       # `rows` or `inv_mass`
	var watch := Callable()                    # for tests: gets `dent` after every tick
	var slot: int:
		get: return ground.slot
	var _buf := {}
	var _set := RID()
	var _shows: Array[RID] = []


## Hair or fur, grown from a Follow without triangles.
class Hair:
	var ground: Follow
	var points := 8                            # of each strand
	var strands := 0
	var root: PackedFloat32Array               # 8 for each strand: three points of `ground`, length of a piece, shares, height
	var rest: PackedFloat32Array               # 4 for each point: as seen from the root; distance over two pieces
	var layer := 1
	var mask := 1
	var exclude: Array[RID] = []
	var gravity := Vector3(0, -9.8, 0)
	var damping := 1.0
	var wind := Vector3.ZERO
	var drag := 1.0
	var stiff := Vector2(60, 10)
	var density := 1300.0
	var soak := 1.0
	var dry := 20.0
	var clump := 0.7                           # how much less wind wet hair catches
	var inertia := 0.5
	var radius := 0.002
	var width := Vector2(0.001, 0.0002)
	var copies := 1                            # drawn hairs for each strand
	var smooth := 1                            # drawn pieces for each of its pieces
	var shape := Vector4.ZERO                  # see hair_shape.gdshaderinc
	var frizz := 0.0
	var uneven := 0.0
	var tied := false                          # some points move with the root, see `rest`
	var locks := 0.022                         # metres from one thick wet lock to the next
	var pixel := 0.0                           # half of one, 1 m from the camera
	var own_skin := true
	var friction := 0.5
	var length := 0.05
	var camera := Vector3.ZERO
	var vertex_buffer := RID()
	var substeps := 4
	var slot := -1
	var _buf := {}
	var _set := {}
	var _draw := RID()
	var _new := true
	var _first_look := true
	var node: Node3D                           # the node it is drawn by: hidden or stopped, it waits (cloud batch 62)

	func drawn() -> int:
		return strands * copies * ((points - 1) * smooth + 1)

var error := ""
## For measuring: true fills `cost` with milliseconds, phase by phase. "cpu ..." is this script, the rest the GPU.
var profile := false
var _whole := 2                                # so many ticks everything looks for what it touches, also what is thrifty
var _watching := false                         # by FastQuality, when it goes up and down by itself
var cost := {}
var _rd: RenderingDevice
var _shader := {}
var _pipe := {}
var _sets := {}
var _buf := {}
var _all: Array[Soft] = []
var _follows: Array[Follow] = []
var _hairs: Array[Hair] = []
var _fleshes: Array[Flesh] = []
var _poses: Array[Pose] = []
var _strand_ops := {}                         # points of a strand -> [shaders, pipelines]
var _total := 0                               # points, with those that only follow
var _state := {}                               # Soft -> [first, points] in the buffers there are now
var _dirty := true
var _n := 0
var _entries := 0
var _cells := 1024
var _colours := []
var _cell := 0.1
var _reach := 0.05
var _deep := 0.05
var _touching := false
var _before := {}                              # shape -> where it was in the tick before
var _levels := {}
var _hulls := {}
var _draw_pending := false
var _space := RID()
var _clock := 0
var _loads := PackedFloat32Array()             # of every shape: the middle of its body's mass, 1 / mass, 1 / inertia, the first shape of its body
var _pressing := {}                            # bodies that the cloth has pushed in the last tick
var _keys := []                                # of every shape: body and number, as in _before


static func of(node: Node3D) -> Node:
	var world := node.get_world_3d()
	if world.has_meta("tinynedo_fast") and is_instance_valid(world.get_meta("tinynedo_fast")):
		return world.get_meta("tinynedo_fast")
	var out: Node = new()
	out.name = "SoftWorld"
	out._space = world.space
	world.set_meta("tinynedo_fast", out)
	node.get_tree().root.add_child.call_deferred(out)
	return out


## "" if this computer can do it, or why not.
static func why_not() -> String:
	if RenderingServer.get_rendering_device() == null:
		return "the renderer has no compute shaders (Compatibility, or no window)"
	var rd := RenderingServer.get_rendering_device()
	if rd.limit_get(RenderingDevice.LIMIT_MAX_COMPUTE_WORKGROUP_INVOCATIONS) < 64:
		return "the GPU takes less than 64 invocations in a group"
	return ""


func _init() -> void:
	process_physics_priority = 1000            # after everything that moves what these follow
	_rd = RenderingServer.get_rendering_device()
	error = why_not()
	if error == "":
		_compile()


func _source(file: String) -> String:
	var here := (get_script() as Script).resource_path.get_base_dir()
	var out := FileAccess.get_file_as_string(here.path_join(file))
	for part: String in ["fluid.comp", "flesh.comp"]:
		out = out.replace("// %s\n" % part, FileAccess.get_file_as_string(here.path_join(part)))
	return out


func _compile(ops := OPS) -> void:
	var text := _source("soft.comp")
	for op in ops:
		var src := RDShaderSource.new()
		src.source_compute = "#version 450\n#define OP_%s\n%s" % [op, text]
		var spirv := _rd.shader_compile_spirv_from_source(src)
		if spirv.compile_error_compute != "":
			error = "%s: %s" % [op, spirv.compile_error_compute]
			push_error(error)
			return
		_shader[op] = _rd.shader_create_from_spirv(spirv, "soft_" + op)
		_pipe[op] = _rd.compute_pipeline_create(_shader[op])


func add(one: RefCounted) -> void:
	if one is Soft:
		_all.append(one)
	elif one is Follow:
		_follows.append(one)
	elif one is Flesh:
		for f: Follow in _follows.duplicate():     # what lies on this mesh already
			if f.pose.node == one.ground.pose.node and f.tris.size() > 0:
				one.ground.wearers.append_array(f.wearers)
				_follows.erase(f)
		one.ground.wearers.append(one)
		_follows.append(one.ground)
		_fleshes.append(one)
	else:
		_hairs.append(one)
	_dirty = true


func remove(one: RefCounted) -> void:
	if one is Soft:
		_all.erase(one)
	elif one is Follow:
		_follows.erase(one)
	else:
		if one is Flesh:
			_fleshes.erase(one)
			_follows.erase(one.ground)             # what lay on it lies on the mesh as it is
			for w: RefCounted in one.ground.wearers:
				if w != one:
					lie_on(one.ground.pose.node, one.ground.size, w)
		else:
			_hairs.erase(one)
		for k in one._buf:
			_rd.free_rid(one._buf[k])
		one._buf.clear()
	for f: Follow in _follows.duplicate():
		f.wearers.erase(one)
		if f.wearers.is_empty():
			_follows.erase(f)
	_dirty = true


## A mesh as something to lie on, as coarse as is good for what lies on it. All that lie on the same mesh share it.
func lie_on(m: MeshInstance3D, size: float, wearer: RefCounted) -> void:
	for f in _follows:
		if f.pose.node == m and f.tris.size() > 0 and (f.size <= size * 1.5 or _fleshes.any(func(o: Flesh) -> bool: return o.ground == f)):
			f.wearers.append(wearer)
			return
	var one := Follow.new()
	one.pose = Pose.new(m)
	one.size = size
	one.wearers = [wearer]
	var topo := Parts.of_mesh(m.mesh, false)
	var less := Parts.coarse(topo, size, one.pose.place().basis.get_scale().x)
	one.skin = one.pose.skin_rows(topo, less[0])
	one.bends = one.pose.bends(topo, less[0])
	one.tris = less[1]
	for f: Follow in _follows.duplicate():     # the finer one is good for all
		if f.pose.node == m and f.tris.size() > 0:
			one.wearers.append_array(f.wearers)
			_follows.erase(f)
	add(one)


## With a skeleton everything waits until it has its pose for the frame that is drawn next. Otherwise clothes would lag
## behind the body they are on by one frame, and a dancer's arm would stick out of the sleeve.
func _with_frames() -> bool:
	return not _follows.is_empty() or _all.any(func(s: Soft) -> bool: return s.pose != null)


## Meta of the scene tree: true in a frame in which the characters stand still because they are drawn on twos. Clothes, hair and skin
## then stand still with them, and the next frame computes the time of both: otherwise a coat swings on around a frozen body.
const HOLD := &"tinynedo_hold"
var _held := 0.0
var _rows_was := PackedFloat32Array()          # the bones as they were at the end of the last tick


func _ready() -> void:
	RenderingServer.frame_pre_draw.connect(_frame)


func _frame() -> void:
	if Quality.is_automatic() and is_inside_tree():
		_watching = true
		var ms := 0.0
		for k: String in cost:
			if k not in ["cpu shapes", "cpu tick", "points", "entries"]:
				ms += cost[k]
		Quality.report(self, ms)
	elif _watching:
		_watching = false
	if error == "" and is_inside_tree() and _with_frames() and not get_tree().paused:
		_held = minf(_held + minf(get_process_delta_time(), 0.05), 0.1)
		if not get_tree().get_meta(HOLD, false):
			_now(_held)
			_held = 0.0
	_draw()


func _exit_tree() -> void:
	_free_all()


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE:
		_free_all()


func _free_all() -> void:
	if _rd == null:
		return
	for k in _strand_ops:
		for op in _strand_ops[k][0]:
			_rd.free_rid(_strand_ops[k][0][op])
	_strand_ops.clear()
	for h in _hairs + _fleshes:
		for k in h._buf:
			_rd.free_rid(h._buf[k])
		h._buf.clear()
	for op in _shader:
		_rd.free_rid(_shader[op])              # frees its pipeline and sets too
	_shader.clear()
	_pipe.clear()
	_sets.clear()
	for k in _buf:
		_rd.free_rid(_buf[k])
	_buf.clear()


# ---------------------------------------------------------------------------------------------- the buffers

func _store(k: String, bytes: PackedByteArray, least := 16) -> void:
	if bytes.size() < maxi(least, 16):          # there may be nothing at all of a kind
		bytes.resize(maxi(least, 16))
	_buf[k] = _rd.storage_buffer_create(bytes.size(), bytes)


func _rebuild() -> void:
	_dirty = false
	_rows_was = PackedFloat32Array()
	_whole = 2
	var old := _buf
	_buf = {}
	var was := _state
	_state = {}
	var was_n := _n
	_n = 0
	var slot := 0
	for one in _all:
		one.slot_before = one.slot
		one.slot = slot
		one.first = _n
		slot += 1
		_n += one.points.size()
	_total = _n
	for f in _follows:
		f.slot = slot
		f.first = _total
		slot += 1
		_total += f.skin.size() / 20
	for h in _hairs:
		h.slot = slot
		slot += 1
	if slot > SLOTS:
		error = "more than %d soft bodies, bodies they lie on and hairs in one world" % SLOTS
		push_error(error)
		return
	_poses = []
	var bones := 0
	for o in _all + _follows:
		if o.pose != null and not _poses.has(o.pose):
			var same := _poses.filter(func(p: Pose) -> bool: return p.skeleton != null and p.skeleton == o.pose.skeleton and p.skin == o.pose.skin)
			if not same.is_empty():
				o.pose.first = same[0].first
				continue
			_poses.append(o.pose)
			o.pose.first = bones
			bones += o.pose.count()
	var pos := PackedFloat32Array()
	var vel := PackedFloat32Array()
	var rest := PackedFloat32Array()
	var info := PackedInt32Array()
	var tri := PackedInt32Array()
	var adj := PackedInt32Array()
	var entry := PackedFloat32Array()
	var links: Array = []
	var lens: Array = []
	var serial := PackedInt32Array()
	var serial_len := PackedFloat32Array()
	_cell = 0.02
	_reach = 0.0
	_deep = 0.0
	var edge := 0.0
	for one in _all:
		var e := Parts.mean_edge(one.topo.tris, one.rest)
		edge = maxf(edge, e)
		_reach = maxf(_reach, 2.0 * one.thick + 0.5 * e)
		_deep = maxf(_deep, e)
		one.widest = 0.0
		var all := 0.0
		for i in one.inv_mass.size():
			all += 1.0 / one.inv_mass[i] if one.inv_mass[i] > 0.0 else 0.0
		one.heft = all / maxi(one.inv_mass.size(), 1)
		for k in range(0, one.topo.tris.size(), 3):
			var x: Vector3 = one.rest[one.topo.tris[k]]
			var y: Vector3 = one.rest[one.topo.tris[k + 1]]
			var z: Vector3 = one.rest[one.topo.tris[k + 2]]
			one.widest = maxf(one.widest, maxf(x.distance_to(y), maxf(y.distance_to(z), z.distance_to(x))))
	# How far a triangle may reach from its place in the table: the less, the fewer have to be looked at. But then larger ones are cut,
	# and each cut makes four. So it is what nine of ten triangles need, of those that anything looks for.
	var piece := 0.01
	var at_rest := {}
	for f in _follows:
		if f.tris.size() > 0:
			at_rest[f] = f.pose.points(f.skin)
			piece = maxf(piece, Parts.reaches(f.tris, at_rest[f]))
	for one in _all:
		if at_rest.is_empty() or one.itself or not _hairs.is_empty() or _all.any(func(o: Soft) -> bool: return o != one and (o.mask & one.layer or one.mask & o.layer)):
			piece = maxf(piece, Parts.reaches(one.topo.tris, one.rest))
	piece = minf(piece, maxf(edge, 0.02))
	for one in _all:
		var t: Dictionary = one.topo
		var base := one.first
		var faces := tri.size() / 4
		one.first_face = faces
		for i in one.points.size():
			var p := one.points[i]
			pos.append_array([p.x, p.y, p.z, 0.0 if _is_held(one, i) else one.inv_mass[i]])
			vel.append_array([0.0, 0.0, 0.0, one.loose[i] if i < one.loose.size() else -1.0])
			var r := one.rest[i]
			rest.append_array([r.x, r.y, r.z, 0.0])
			info.append_array([one.slot, adj.size() + t.faces_from[i], adj.size() + t.faces_from[i + 1], 0])
		for f in t.faces:
			adj.append(faces + f)
		for k in t.tris.size() / 3:
			tri.append_array([base + t.tris[k * 3], base + t.tris[k * 3 + 1], base + t.tris[k * 3 + 2], one.slot])
		entry.append_array(Parts.entries(t.tris, one.rest, piece, faces))
		for c in t.colours.size():
			if c == links.size():
				links.append(PackedInt32Array())
				lens.append(PackedFloat32Array())
			for i in t.colours[c][0]:
				links[c].append(base + i)
			lens[c].append_array(Parts.lengths(t.colours[c][0], t.colours[c][1], one.rest))
		var from := serial_len.size() / 2
		for i in t.serial[0]:
			serial.append(base + i)
		serial_len.append_array(Parts.lengths(t.serial[0], t.serial[1], one.rest))
		one.serial = Vector2i(from, serial_len.size() / 2)
		one.volume = 0.0
		for k in t.tris.size() / 3:
			one.volume += one.rest[t.tris[k * 3]].dot(one.rest[t.tris[k * 3 + 2]].cross(one.rest[t.tris[k * 3 + 1]])) / 6.0
		one.volume = maxf(absf(one.volume), 1.0e-6)
		one._held = one.pins.duplicate()
		if one.box.size == Vector3.ZERO:
			one.box = AABB(one.points[0], Vector3.ZERO) if one.points.size() > 0 else AABB()
			for p in one.points:
				one.box = one.box.expand(p)
			one.stamp = _clock
		_state[one] = [one.first, one.points.size()]
	var soft_faces := tri.size() / 4
	var skin := PackedFloat32Array()
	var bend := PackedFloat32Array()           # the weights of the blend shapes, now and a tick ago; then for every row its entries: from, to; then the entries
	for o in _all + _follows:
		if o.pose != null and not o.bends.is_empty():
			o.set_meta("weights_first", bend.size())
			o.set_meta("weights_sent", PackedFloat32Array())
			bend.resize(bend.size() + 2 * o.pose.node.get_blend_shape_count())
	bend.resize(maxi(ceili(bend.size() / 4.0), 1) * 4)
	for o in _all + _follows:
		if o.pose == null:
			continue
		if not o.bends.is_empty():
			var at: int = bend.size() / 4
			o.set_meta("bends_first", at)
			at += ceili(o.bends[0].size() / 4.0)
			var from: PackedFloat32Array = o.bends[0].duplicate()
			for k in from.size():
				from[k] += at
			from.resize(ceili(from.size() / 4.0) * 4)
			bend.append_array(from)
			var entries: PackedFloat32Array = o.bends[1].duplicate()
			for k in range(3, entries.size(), 4):
				entries[k] += o.get_meta("weights_first")
			bend.append_array(entries)
		o.set_meta("skin_first", skin.size() / 20)
		var rows: PackedFloat32Array = o.skin.duplicate()
		for k in rows.size() / 20:
			rows[k * 20 + 3] += o.first
			for x in 8:
				rows[k * 20 + 4 + x] += o.pose.first
		skin.append_array(rows)
	for f in _follows:
		var at := tri.size() / 4
		for k in f.tris.size() / 3:
			tri.append_array([f.first + f.tris[k * 3], f.first + f.tris[k * 3 + 1], f.first + f.tris[k * 3 + 2], f.slot | 0x10000])
		if f.tris.size() > 0:
			entry.append_array(Parts.entries(f.tris, at_rest[f], piece, at))
	pos.resize(maxi(_total, 1) * 4)
	vel.resize(maxi(_total, 1) * 4)
	for one in _fleshes:
		for e in one.count:
			pos[(one.ground.first + e) * 4 + 3] = one.inv_mass[e]
	_colours = []
	var link := PackedInt32Array()
	var len_ := PackedFloat32Array()
	for c in links.size():
		_colours.append([len_.size() / 2, lens[c].size() / 2])
		link.append_array(links[c])
		len_.append_array(lens[c])
	for one in _all:
		one.serial += Vector2i.ONE * (len_.size() / 2)
	link.append_array(serial)
	len_.append_array(serial_len)
	_cell = maxf(_reach + _deep + piece, 0.02)
	_entries = entry.size() / 4
	_cells = maxi(1021, _entries * 2 + 1)
	var many := maxi(_n, 1)
	_store("pos", pos.to_byte_array())
	_store("prev", pos.to_byte_array())
	_store("vel", vel.to_byte_array())
	_store("link", link.to_byte_array())
	_store("tri", tri.to_byte_array())
	info.resize((maxi(_n, 1) + SLOTS) * 4)
	_store("info", info.to_byte_array())
	_store("adj", adj.to_byte_array())
	_store("body", PackedByteArray(), SLOTS * 240)
	_store("shape", PackedByteArray(), SHAPES * 96)
	_store("plane", PackedByteArray(), PLANES * 16)
	var none := PackedByteArray()
	none.resize(many * TOUCHES * 4)
	none.fill(255)
	_store("cand", none)
	var heads := PackedByteArray()              # empty lists: zeros would be a list that never ends, and stop the GPU
	heads.resize(_cells * 4)
	heads.fill(0xff)
	_store("head", heads, heads.size())
	_store("spot", PackedByteArray(), _entries * 16)
	_store("delta", PackedByteArray(), many * 16)
	_store("move0", PackedByteArray(), maxi(_total, 1) * 16)
	_store("move1", PackedByteArray(), maxi(_total, 1) * 16)
	_store("skin", skin.to_byte_array(), 80)
	_store("bend", bend.to_byte_array())
	_store("bone", PackedByteArray(), maxi(bones, 1) * 48)
	_store("report", PackedByteArray(), SLOTS * 32 + SHAPES * 64)
	_store("load", PackedByteArray(), SHAPES * 32)
	_store("ride", PackedByteArray(), SHAPES * 64)
	_store("face", PackedByteArray(), soft_faces * 36)
	_store("hit", PackedByteArray(), SHAPES * 32 + (0 if _fleshes.is_empty() else (_total - _n) * 16))
	_store("rest", rest.to_byte_array())
	_store("list", PackedByteArray(), many * 32)
	_store("nrm", PackedByteArray(), many * 16)
	_store("aim", pos.to_byte_array())
	_store("last", PackedByteArray(), many * 16)
	_store("wet", PackedByteArray(), many * 8)
	_store("nothing", PackedByteArray())
	_store("fluid", PackedByteArray(), FLUIDS * 80)
	_store("who", PackedByteArray(), (SHAPES + SLOTS) * 16)
	_store("entry", entry.to_byte_array())
	_store("len", len_.to_byte_array())
	_store("g", PackedByteArray(), 64)
	var draw := PackedFloat32Array()
	for one in _all:
		one._draws = []
		for s in one.surfaces:
			one._draws.append([RID(), draw.size() / 4, s[1], s[0], s[3], s[4]])
			var rows: PackedFloat32Array = s[2].duplicate()
			for k in rows.size() / 4:
				rows[k * 4] += one.first
				rows[k * 4 + 1] += one.first
			draw.append_array(rows)
	_store("draw", draw.to_byte_array())
	# what was already moving goes on from where it is
	for one in _all:
		if was.has(one) and was[one][1] == one.points.size():
			for k in ["pos", "prev", "vel", "move0", "move1", "nrm"]:
				_rd.buffer_copy(old[k], _buf[k], was[one][0] * 16, one.first * 16, one.points.size() * 16)
			if one.age >= 10:
				_rd.buffer_copy(old.info, _buf.info, (was_n + one.slot_before) * 16, (_n + one.slot) * 16, 16)
			_rd.buffer_copy(old.wet, _buf.wet, was[one][0] * 4, one.first * 4, one.points.size() * 4)
	for f in _follows:
		_state[f] = [f.first, f.skin.size() / 20]
		if was.has(f) and was[f][1] == f.skin.size() / 20:
			for k in ["pos", "prev", "vel", "move0", "move1"]:
				_rd.buffer_copy(old[k], _buf[k], was[f][0] * 16, f.first * 16, was[f][1] * 16)
		else:
			_state[f].append(true)             # it starts here
	for one in _all:
		if not (was.has(one) and was[one][1] == one.points.size()):
			_state[one].append(true)
	for op in _sets:
		if _rd.uniform_set_is_valid(_sets[op]):
			_rd.free_rid(_sets[op])
	_sets.clear()
	for k in old:
		_rd.free_rid(old[k])
	var names := ["g", "pos", "prev", "vel", "link", "tri", "info", "adj", "body", "shape", "plane", "cand", "head", "delta", "move0",
		"move1", "skin", "bone", "report", "rest", "list", "draw", "nrm", "who", "entry", "len", "spot", "fluid", "wet", "aim", "last", "load", "ride", "hit", "face", "bend"]
	if not _fleshes.is_empty() and not _pipe.has(FLESH_OPS[-1]):
		_compile(FLESH_OPS)
		if error != "":
			return
	for op in OPS + (FLESH_OPS if not _fleshes.is_empty() else [] as Array[String]):
		var list: Array[RDUniform] = []
		for b in names.size():
			var u := RDUniform.new()
			u.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
			u.binding = b
			u.add_id(_buf[names[b]])
			list.append(u)
		_sets[op] = _rd.uniform_set_create(list, _shader[op], 0)
	for one in _all:
		for d in one._draws:
			var u := RDUniform.new()
			u.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
			u.binding = 0
			u.add_id(d[3])
			var w := RDUniform.new()
			w.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
			w.binding = 1
			w.add_id(d[4] if d[4].is_valid() else _buf.nothing)
			d[0] = _rd.uniform_set_create([u, w], _shader["DRAW"], 1)
	for h in _hairs:
		_hair_sets(h)
	for one in _fleshes:
		if one._buf.is_empty():
			_flesh_sets(one)


## These stay as long as the flesh does: they count its points from its own first one.
func _flesh_sets(one: Flesh) -> void:
	var still := PackedByteArray()
	still.resize(one.ground.skin.size() / 20 * 80)
	for k in [["rows", one.rows], ["ring", one.ring.to_byte_array()], ["dent", still], ["fine", one.fine]]:
		one._buf[k[0]] = _rd.storage_buffer_create(maxi(k[1].size(), 16), k[1] if k[1].size() >= 16 else PackedByteArray())
	var made := func(buffers: Array, op: String) -> RID:
		var list: Array[RDUniform] = []
		for b in 3:
			var u := RDUniform.new()
			u.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
			u.binding = b
			u.add_id(buffers[b])
			list.append(u)
		return _rd.uniform_set_create(list, _shader[op], 1)
	one._set = made.call([one._buf.rows, one._buf.ring, one._buf.dent], "PRESS")
	one._shows.clear()
	for s in one.surfaces:
		one._shows.append(made.call([one._buf.fine, s[0], one._buf.dent], "SHOW"))


func _strand_pipes(points: int) -> Array:
	if not _strand_ops.has(points):
		var text := _source("strands.comp").replace("// hair_shape.gdshaderinc\n", HAIR_SHAPE.code)
		var made := [{}, {}]
		for op in STRAND_OPS:
			var src := RDShaderSource.new()
			src.source_compute = "#version 450\n#define POINTS %du\n#define OP_%s\n%s" % [points, op, text]
			var spirv := _rd.shader_compile_spirv_from_source(src)
			if spirv.compile_error_compute != "":
				error = "strands %s: %s" % [op, spirv.compile_error_compute]
				push_error(error)
				return [{}, {}]
			made[0][op] = _rd.shader_create_from_spirv(spirv, "strands_" + op)
			made[1][op] = _rd.compute_pipeline_create(made[0][op])
		_strand_ops[points] = made
	return _strand_ops[points]


func _hair_sets(h: Hair) -> void:
	var made := _strand_pipes(h.points)
	if made[0].is_empty():
		return
	if h._buf.is_empty():
		var many := h.strands * h.points
		for b in [["pos", many * 16, null], ["vel", many * 16, null], ["root", 0, h.root], ["rest", 0, h.rest], ["near", many * 4, null], ["h", 208, null]]:
			var bytes: PackedByteArray = b[2].to_byte_array() if b[2] != null else PackedByteArray()
			if b[2] == null:
				bytes.resize(b[1])
			h._buf[b[0]] = _rd.storage_buffer_create(bytes.size(), bytes)
		h._new = true
	# its roots count in the body's points, and those may have a new place now
	var root := h.root.duplicate()
	for s in h.strands:
		for k in 3:
			root[s * 8 + k] += h.ground.first
	_rd.buffer_update(h._buf.root, 0, root.size() * 4, root.to_byte_array())
	h._set = {}
	for op in STRAND_OPS:
		var list: Array[RDUniform] = []
		for b in [[0, _buf.g], [5, _buf.tri], [9, _buf.shape], [12, _buf.head], [14, _buf.move0], [15, _buf.move1], [23, _buf.who], [24, _buf.entry], [26, _buf.spot], [27, _buf.fluid],
				[30, h._buf.pos], [31, h._buf.vel], [32, h._buf.root], [33, h._buf.rest], [34, h._buf.near], [35, h._buf.h]]:
			var u := RDUniform.new()
			u.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
			u.binding = b[0]
			u.add_id(b[1])
			list.append(u)
		h._set[op] = _rd.uniform_set_create(list, made[0][op], 0)
	var v := RDUniform.new()
	v.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
	v.binding = 0
	v.add_id(h.vertex_buffer)
	h._draw = _rd.uniform_set_create([v], made[0]["DRAW"], 1)


# ---------------------------------------------------------------------------------------------- what they hit

func _vec(out: PackedFloat32Array, v: Vector3, w: float) -> void:
	out.append(v.x)
	out.append(v.y)
	out.append(v.z)
	out.append(w)


## What the space and the areas a soft body is in make of its gravity, damping and wind, in the order Godot does it.
func _airs(space: PhysicsDirectSpaceState3D) -> void:
	var rid := _space if _space.is_valid() else get_viewport().find_world_3d().space
	var all: Vector3 = PhysicsServer3D.area_get_param(rid, PhysicsServer3D.AREA_PARAM_GRAVITY) * PhysicsServer3D.area_get_param(rid, PhysicsServer3D.AREA_PARAM_GRAVITY_VECTOR)
	var ask := PhysicsShapeQueryParameters3D.new()
	var box := BoxShape3D.new()
	ask.shape = box
	ask.collide_with_areas = true
	ask.collide_with_bodies = false
	for one in _all:
		if not one.areas:
			continue
		one.gravity = all
		one.press = Vector3.ZERO
		one.air_damping = 0.0
		box.size = one.box.size.max(Vector3.ONE * 0.01)
		var middle := one.box.get_center()
		ask.transform = Transform3D(Basis.IDENTITY, middle)
		ask.collision_mask = one.layer
		var found := {}
		for hit in space.intersect_shape(ask, 16):
			if hit.collider is Area3D:
				found[hit.collider] = true
		var sorted := found.keys()
		sorted.sort_custom(func(a: Area3D, b: Area3D) -> bool: return a.priority > b.priority)
		var sum := Vector3.ZERO
		var done := false
		for a: Area3D in sorted:
			if a.wind_force_magnitude > 0.0 and not a.wind_source_path.is_empty() and a.get_node_or_null(a.wind_source_path) is Node3D:
				var from: Node3D = a.get_node(a.wind_source_path)
				var way := -from.global_basis.z.normalized()    # as Godot has it
				var far := maxf((middle - from.global_position).dot(way), 0.0)
				one.press += way * a.wind_force_magnitude * (pow(far + 1.0, -a.wind_attenuation_factor) if a.wind_attenuation_factor > 0.0 else 1.0)
			if done or a.gravity_space_override == Area3D.SPACE_OVERRIDE_DISABLED:
				continue
			var g := a.gravity_direction * a.gravity
			if a.gravity_point:
				var to := a.global_transform * a.gravity_point_center - middle
				g = to.normalized() * a.gravity * (1.0 if a.gravity_point_unit_distance <= 0.0 else pow(a.gravity_point_unit_distance / maxf(to.length(), 0.01), 2.0))
			match a.gravity_space_override:
				Area3D.SPACE_OVERRIDE_COMBINE: sum += g
				Area3D.SPACE_OVERRIDE_COMBINE_REPLACE:
					sum += g
					done = true
				Area3D.SPACE_OVERRIDE_REPLACE:
					sum = g
					done = true
				Area3D.SPACE_OVERRIDE_REPLACE_COMBINE: sum = g
		one.gravity = sum if done else sum + all


## Where a soft body can be by now: as far from where it was last seen as its speed takes it in the meantime.
func _about(one: Soft, dt: float) -> AABB:
	var late := (_clock - one.stamp + 1) * dt
	return one.box.grow(_reach + 0.05 + late * (one.speed + late * (one.gravity.length() + one.press.length())))


## The shapes of all bodies near one soft body, straight from the physics server, so it does not matter who made them.
func _shapes(space: PhysicsDirectSpaceState3D, dt: float) -> Dictionary:
	var rows := PackedFloat32Array()
	var planes := PackedFloat32Array()
	var who := PackedInt32Array()
	_loads = PackedFloat32Array()
	_keys = []
	var owners := []
	var cover := false                         # is a gap in some mesh wider than what it meets
	var got := {}                              # body and shape -> row
	var now := {}
	var box := BoxShape3D.new()
	var stands: Array[RID] = []
	for one in _all:
		if one.stand.is_valid():
			stands.append(one.stand)
	var ask := PhysicsShapeQueryParameters3D.new()
	ask.shape = box
	ask.collision_mask = 0xffffffff
	for one in _all + _hairs + _fleshes:
		var about: AABB = _about(one, dt) if one is Soft else one.ground.pose.box().grow(one.length + 0.3 if one is Hair else 0.25)
		box.size = about.size
		ask.transform = Transform3D(Basis.IDENTITY, about.get_center())
		ask.exclude = one.exclude + stands
		for hit in space.intersect_shape(ask, 64):
			var rid: RID = hit.rid
			if hit.collider is SoftBody3D:          # one that Godot moves itself: it has no shape to ask for
				continue
			var layer := PhysicsServer3D.body_get_collision_layer(rid)
			var mask := PhysicsServer3D.body_get_collision_mask(rid)
			if not (one.mask & layer or one.layer & mask):
				continue
			var key := [rid, hit.shape]
			if not got.has(key):
				got[key] = _shape_rows(rid, hit.shape, about, rows, planes, now, owners)
			for r: int in got[key]:
				cover = cover or one is Soft and rows[r * 24 + 11] > 0.0 and one.widest > rows[r * 24 + 11]
				while who.size() < (r + 1) * 4:
					who.append(0)
				who[r * 4 + one.slot / 32] |= 1 << (one.slot % 32)
	_before = now
	return {"rows": rows, "planes": planes, "who": who, "owners": owners, "cover": cover, "loads": _loads, "keys": _keys}


## Every fluid_area.gd, and every Area3D with the metadata `fluid_density`, in the order of their priority.
## Only roughly: whether it is worth looking at how wet it is.
func _in_liquid(box: AABB, fluids: PackedFloat32Array) -> bool:
	for k in range(0, fluids.size(), 20):
		var middle := Vector3(fluids[k + 8], fluids[k + 9], fluids[k + 10])
		if fluids[k + 1] > 100.0 and middle.clamp(box.position, box.end).distance_to(middle) <= Vector3(fluids[k + 4], fluids[k + 5], fluids[k + 6]).length() + fluids[k + 5]:
			return true
	return false


func _fluids() -> PackedFloat32Array:
	var out := PackedFloat32Array()
	var areas := get_tree().get_nodes_in_group("tinynedo_fluids") if is_inside_tree() else []
	areas.sort_custom(func(a: Area3D, b: Area3D) -> bool: return a.priority < b.priority)
	for a: Area3D in areas:
		if _space.is_valid() and a.get_world_3d().space != _space:
			continue
		for c in a.get_children():
			if not c is CollisionShape3D or c.disabled or out.size() >= FLUIDS * 20:
				continue
			var kind := -1
			var size := Vector3.ZERO
			var s: Vector3 = c.global_basis.get_scale()
			if c.shape is SphereShape3D:
				kind = 0
				size.x = c.shape.radius * s.x
			elif c.shape is CapsuleShape3D:
				kind = 1
				size = Vector3(c.shape.radius * s.x, maxf(c.shape.height * 0.5 * s.y - c.shape.radius * s.x, 0.0), 0.0)
			elif c.shape is BoxShape3D:
				kind = 2
				size = c.shape.size * 0.5 * s
			elif c.shape is CylinderShape3D:
				kind = 3
				size = Vector3(c.shape.radius * s.x, c.shape.height * 0.5 * s.y, 0.0)
			if kind < 0:
				continue
			var q: Quaternion = c.global_basis.orthonormalized().get_rotation_quaternion()
			out.append_array([kind, a.density if "density" in a else a.get_meta("fluid_density", 1000.0), a.drag if "drag" in a else 1.0, 0.0])
			_vec(out, size, 0.0)
			_vec(out, c.global_position, 0.0)
			out.append_array([q.x, q.y, q.z, q.w])
			_vec(out, a.global_basis.orthonormalized() * (a.flow if "flow" in a else a.get_meta("fluid_flow", Vector3.ZERO)), 0.0)
	return out


func _shape_rows(rid: RID, index: int, near: AABB, rows: PackedFloat32Array, planes: PackedFloat32Array, now: Dictionary, owners: Array) -> Array:
	var shape := PhysicsServer3D.body_get_shape(rid, index)
	var at: Transform3D = PhysicsServer3D.body_get_state(rid, PhysicsServer3D.BODY_STATE_TRANSFORM) * PhysicsServer3D.body_get_shape_transform(rid, index)
	var data = PhysicsServer3D.shape_get_data(shape)
	var scale := at.basis.get_scale()
	var turned := Transform3D(at.basis.orthonormalized(), at.origin)
	var key := [rid, index]
	var state := PhysicsServer3D.body_get_direct_state(rid)
	if state != null and state.inverse_mass > 0.0:
		# What can be pushed: not the way it has gone but the way it is about to go, so the push is there before it goes it.
		# A push that comes a tick after the touch makes a ball jump higher than it fell from
		var dt := get_physics_process_delta_time()
		var middle := state.transform.origin + state.center_of_mass
		var spin := state.angular_velocity * dt
		var about := Basis(spin.normalized(), spin.length()) if spin.length() > 1.0e-6 else Basis.IDENTITY
		var speed := state.linear_velocity * maxf(0.0, 1.0 - state.total_linear_damp * dt) + state.total_gravity * dt
		turned = Transform3D(about * turned.basis, middle + about * (turned.origin - middle) + speed * dt)
	var last: Transform3D = _before.get(key, at.orthonormalized())
	if last.origin.distance_to(turned.origin) > 2.0:
		last = turned                          # put elsewhere, not moved
	now[key] = turned
	var mode := PhysicsServer3D.body_get_mode(rid)
	var pushable := 1.0 if mode == PhysicsServer3D.BODY_MODE_RIGID or mode == PhysicsServer3D.BODY_MODE_RIGID_LINEAR else 0.0
	var friction := float(PhysicsServer3D.body_get_param(rid, PhysicsServer3D.BODY_PARAM_FRICTION))
	var kind := -1
	var size := Vector3.ZERO
	var sets := []                             # [first plane, planes]
	var corners := 0                           # of a convex shape
	var most := maxf(scale.x, maxf(scale.y, scale.z))
	match PhysicsServer3D.shape_get_type(shape):
		PhysicsServer3D.SHAPE_SPHERE:
			kind = 0
			size.x = float(data) * most
		PhysicsServer3D.SHAPE_CAPSULE:
			kind = 1
			size = Vector3(data.radius * most, maxf(data.height * 0.5 * scale.y - data.radius * most, 0.0), 0.0)
		PhysicsServer3D.SHAPE_BOX:
			kind = 2
			size = data * scale
		PhysicsServer3D.SHAPE_CYLINDER:
			kind = 3
			size = Vector3(data.radius * maxf(scale.x, scale.z), data.height * 0.5 * scale.y, 0.0)
		PhysicsServer3D.SHAPE_CONVEX_POLYGON:
			kind = 4
			if not _hulls.has(shape) or _hulls[shape][0] != data:
				var hull := Parts.hull(data)
				_hulls[shape] = [data, hull, Parts.corners(data, hull)]
			var from := planes.size() / 4
			for p: Plane in _hulls[shape][1]:
				var q := Transform3D(Basis.from_scale(scale), Vector3.ZERO) * p
				_vec(planes, q.normal, q.d)
			sets.append([from, planes.size() / 4 - from])
			# behind the planes: its middle and how far it reaches from there, then its corners, see OP_COVER
			var middle := Vector3.ZERO
			for v: Vector3 in _hulls[shape][2]:
				middle += scale * v / _hulls[shape][2].size()
			var far := 0.0
			for v: Vector3 in _hulls[shape][2]:
				far = maxf(far, middle.distance_to(scale * v))
			_vec(planes, middle, far)
			for v: Vector3 in _hulls[shape][2]:
				_vec(planes, scale * v, 0.0)
			corners = _hulls[shape][2].size()
		PhysicsServer3D.SHAPE_WORLD_BOUNDARY:
			kind = 4
			var from := planes.size() / 4
			_vec(planes, data.normal, data.d)
			sets.append([from, 1])
		PhysicsServer3D.SHAPE_CONCAVE_POLYGON, PhysicsServer3D.SHAPE_HEIGHTMAP:
			kind = 5
			if not _levels.has(shape):
				_levels[shape] = Parts.level(_level_faces(shape, data))
			var level: Dictionary = _levels[shape]
			var inside := (at.affine_inverse() * near)
			for t in Parts.level_near(level, inside, 128):
				var from := planes.size() / 4
				for k in 3:
					_vec(planes, scale * level.tris[t * 3 + k], 0.0)
				sets.append([from, 3])
	if kind < 0:
		return []
	if sets.is_empty():
		sets.append([0, 0])
	var small := 0.0
	match kind:
		0, 1: small = size.x
		2: small = minf(size.x, minf(size.y, size.z))
		3: small = minf(size.x, size.y)
		4:
			if PhysicsServer3D.shape_get_type(shape) == PhysicsServer3D.SHAPE_CONVEX_POLYGON and data.size() > 0:
				var hull := AABB(scale * data[0], Vector3.ZERO)
				for p: Vector3 in data:
					hull = hull.expand(scale * p)
				small = hull.get_shortest_axis_size() * 0.5
	var out := []
	var q0 := last.basis.get_rotation_quaternion()
	var q1 := turned.basis.get_rotation_quaternion()
	if q0.dot(q1) < 0.0:
		q0 = -q0
	for s in sets:
		if owners.size() >= SHAPES or planes.size() / 4 > PLANES:
			if not _levels.has("told"):
				_levels["told"] = {}
				push_warning("more than %d shapes near the soft bodies: the rest are ignored" % SHAPES)
			break
		out.append(owners.size())
		owners.append(rid if pushable > 0.0 else RID())
		_keys.append(key)
		if pushable > 0.0 and state != null and state.inverse_mass > 0.0:
			var turns := state.inverse_inertia
			var ends := state.transform.origin + state.center_of_mass + (state.linear_velocity * maxf(0.0, 1.0 - state.total_linear_damp * get_physics_process_delta_time()) + state.total_gravity * get_physics_process_delta_time()) * get_physics_process_delta_time()
			_vec(_loads, ends, state.inverse_mass)
			_loads.append_array([(turns.x + turns.y + turns.z) / 3.0 if mode == PhysicsServer3D.BODY_MODE_RIGID else 0.0, owners.find(rid), 0.0, 0.0])
		else:
			_loads.append_array([0.0, 0.0, 0.0, 0.0, 0.0, owners.size() - 1, 0.0, 0.0])
		rows.append_array([kind, s[0], s[1], friction])
		_vec(rows, size, pushable)
		_vec(rows, last.origin, small)
		_vec(rows, turned.origin, corners)
		rows.append_array([q0.x, q0.y, q0.z, q0.w, q1.x, q1.y, q1.z, q1.w])
	return out


func _level_faces(shape: RID, data) -> PackedVector3Array:
	if PhysicsServer3D.shape_get_type(shape) == PhysicsServer3D.SHAPE_CONCAVE_POLYGON:
		return data.faces
	var out := PackedVector3Array()
	var w: int = data.width
	var d: int = data.depth
	var h = data.heights
	for z in d - 1:
		for x in w - 1:
			var p := []
			for c in [[0, 0], [1, 0], [0, 1], [1, 1]]:
				p.append(Vector3(x + c[0] - (w - 1) * 0.5, h[(z + c[1]) * w + x + c[0]], z + c[1] - (d - 1) * 0.5))
			out.append_array([p[0], p[1], p[2], p[1], p[3], p[2]])
	return out


# ---------------------------------------------------------------------------------------------- a tick

func _physics_process(dt: float) -> void:
	if error == "" and not _with_frames():
		_now(dt)


func _now(dt: float) -> void:
	if _all.is_empty() and _hairs.is_empty() and _fleshes.is_empty() or dt <= 0.0:
		return
	if _all_wait():                                # nothing computed and nothing drawn: the GPU keeps where everything was
		return
	tick(dt, PhysicsServer3D.space_get_direct_state(_space if _space.is_valid() else get_viewport().find_world_3d().space))


func tick(dt: float, space: PhysicsDirectSpaceState3D) -> void:
	_clock += 1
	var t0 := Time.get_ticks_usec()
	for one in _all:
		if one.box.size == Vector3.ZERO and one.points.size() > 0:
			one.box = AABB(one.points[0], Vector3.ZERO)
			for p in one.points:
				one.box = one.box.expand(p)
			one.stamp = _clock
		if one.move != Transform3D.IDENTITY:
			one.box = one.box.merge(one.move * one.box)
		one.speed += one.kick.length()
		for i: int in one.kicks:
			one.speed = maxf(one.speed, one.speed + one.kicks[i].length() * one.inv_mass[i])
	if space != null:
		_airs(space)
	var hits := _shapes(space, dt) if space != null else {"rows": PackedFloat32Array(), "planes": PackedFloat32Array(), "who": PackedInt32Array(), "owners": [], "cover": false, "loads": PackedFloat32Array(), "keys": []}
	hits["fluids"] = _fluids()
	hits["damp"] = false
	for one in _all:
		one.damp = one.dry * 4.0 if one.soak > 0.0 and _in_liquid(one.box, hits.fluids) else maxf(one.damp - dt, 0.0)
		hits.damp = hits.damp or one.damp > 0.0
	var t1 := Time.get_ticks_usec()
	_carry(dt)
	# Clothes were made for the rest pose. Straight in another one a hand may be inside a skirt, and it would stay caught there:
	# so before they are seen, the body goes from the one to the other.
	var way := 0
	if _dirty:
		for one in _all:
			if one.pose != null and one.pose.skeleton != null and not _state.has(one):
				way = maxi(way, clampi(roundi(one.settle * 60.0), 0, 120))
	var worn := []                                 # what is on already waits meanwhile
	if way > 0:
		worn = _all.filter(func(o: Soft) -> bool: return _state.has(o)) + _hairs.filter(func(o: Hair) -> bool: return not o._new)
	for k in way:
		RenderingServer.call_on_render_thread(_tick.bind(1.0 / 60.0, hits, smoothstep(0.0, 0.8, float(k) / way), worn))
	var parts := ceili(dt / 0.05 - 0.01)           # after a held frame at 24 a second: twice, with the body halfway in the first
	for k in parts:
		if k > 0 and space != null:
			hits = _shapes(space, dt / parts).merged({"fluids": hits.fluids, "damp": hits.damp})
		RenderingServer.call_on_render_thread(_tick.bind(dt / parts, hits, 1.0, [], float(k + 1) / parts))
	if profile or _watching:
		cost["cpu shapes"] = (t1 - t0) / 1000.0
		cost["cpu tick"] = (Time.get_ticks_usec() - t1) / 1000.0
		cost["points"] = _n
		cost["entries"] = _entries


## Cloud batch 62: an entry waits while the node that draws it is hidden or stopped (a soft body: as `still` says, or hidden), and
## costs nothing then: hair is neither stepped nor drawn, and when every entry waits the whole tick is left out. Cloth that runs
## beside waiting cloth still pays for it, because they are stepped together. Project setting `tinynedo/hidden_solvers_wait`,
## on; off: everything is computed always, as before.
func _waits(one: RefCounted) -> bool:
	if not ProjectSettings.get_setting("tinynedo/hidden_solvers_wait", true):
		return false
	var n: Node3D = one.node
	if n == null or not is_instance_valid(n) or not n.is_inside_tree():
		return false
	if not n.is_visible_in_tree():
		return true
	if one is Soft:                                # stopped, unless it is to keep going (as the driver says with `still`)
		return one.still or not n.can_process() and n.get("disable_mode") != SoftBody3D.DISABLE_MODE_KEEP_ACTIVE
	return not n.can_process()


func _all_wait() -> bool:
	if not _fleshes.is_empty() or not ProjectSettings.get_setting("tinynedo/hidden_solvers_wait", true):
		return false
	return _all.all(_waits) and _hairs.all(_waits)


## A character that is put elsewhere takes its clothes and its hair along.
func _carry(dt: float) -> void:
	for o in _all + _follows + _hairs:
		var pose: Pose = o.pose if not o is Hair else o.ground.pose
		if pose == null:
			continue
		var now := pose.whereabouts()
		if o.has_meta("place"):
			var was: Transform3D = o.get_meta("place")
			if was.origin.distance_to(now.origin) > 1.0:
				_rows_was = PackedFloat32Array()
				if o is Soft:
					o.move = now * was.affine_inverse() * o.move
					o.held_at = Vector3.INF
				elif o is Hair:
					o._new = true
		o.set_meta("place", now)
		if o is Soft and (o.pull_limit > 0.0 or o.spared != Vector3.ZERO):
			_spare(o, dt)


func _is_held(one: Soft, i: int) -> bool:
	return one.pins.has(i) or i < one.on_skin.size() and one.on_skin[i] == 1


func _let_go(one: Soft, i: int) -> void:
	_rd.buffer_update(_buf.pos, (one.first + i) * 16 + 12, 4, PackedFloat32Array([one.inv_mass[i]]).to_byte_array())
	_rd.buffer_update(_buf.move1, (one.first + i) * 16, 16, PackedFloat32Array([0, 0, 0, 0]).to_byte_array())


## What the body speeds up beyond `pull_limit` the garment gets as a push, so that only the rest pulls at it.
func _spare(one: Soft, dt: float) -> void:
	if one.held_rows.is_empty():
		var held := PackedInt32Array()
		for i in one.on_skin.size():
			if one.on_skin[i] == 1:
				held.append(i)
		if held.is_empty() and one.loose.is_empty():
			one.held_at = Vector3.INF             # nothing holds it: it has been taken off
			one.spared = Vector3.ZERO
			return
		one.held_rows = one.pose.skin_rows(one.topo, held if held.size() > 0 else PackedInt32Array(range(one.topo.points.size())))
	var at := Vector3.ZERO
	var all := one.pose.points(one.held_rows)
	for p in all:
		at += p / all.size()
	var too_fast := Vector3.ZERO
	if one.held_at.is_finite() and one.pull_limit > 0.0:
		var go := (at - one.held_at) / dt
		one.pace += (go - one.pace).limit_length(one.pull_limit * dt)
		too_fast = go - one.pace
	one.held_at = at
	one.kick += too_fast - one.spared
	one.spared = too_fast


func _outfit(one: Soft) -> float:
	if one.pose != null:
		for f in _all.size():
			if _all[f].pose != null and _all[f].pose.skeleton == one.pose.skeleton:
				return f + 1.0
	return 0.0


func _mark(l: int, what: String) -> int:
	if not (profile or _watching):
		return l
	_rd.compute_list_end()
	_rd.capture_timestamp("soft " + what)
	return _rd.compute_list_begin()


func _read_marks() -> void:
	var last := 0
	for i in _rd.get_captured_timestamps_count():
		var what := _rd.get_captured_timestamp_name(i)
		var now := _rd.get_captured_timestamp_gpu_time(i)
		if what.begins_with("soft ") and what != "soft start":
			cost[what.substr(5)] = (now - last) / 1.0e6
		last = now


func _write(k: String, bytes: PackedByteArray) -> void:
	if bytes.size() > 0:
		_rd.buffer_update(_buf[k], 0, bytes.size(), bytes)


## `part`: how far the bodies are on their way from where the last tick left them to the pose they are in.
func _tick(dt: float, hits: Dictionary, into := 1.0, worn := [], part := 1.0) -> void:
	if _dirty:
		_rebuild()
	if _total == 0 or error != "":
		return
	var body := PackedFloat32Array()
	var list := PackedFloat32Array()
	var kicks := PackedFloat32Array()
	var moved := []
	var most := 1
	var gas := false
	var serial := false
	_touching = false
	for one in _all:
		most = maxi(most, one.substeps)
		gas = gas or one.gas > 0.0
		serial = serial or one.serial.y > one.serial.x
		_touching = _touching or one.itself
		_vec(body, one.gravity * one.gravity_scale, one.damping + one.air_damping)
		_vec(body, one.press, one.gas)
		_vec(body, one.wind, one.drag)
		body.append_array([one.thick, one.friction, float(one.itself), 1.0 if one.still or one in worn else 0.3 if one.age < 10 else 0.2 if one.age < 2 * Engine.physics_ticks_per_second else 0.0])
		one.age += 1
		_vec(body, one.give, one.shrink)
		_vec(body, one.kick, one.volume)
		body.append_array([one.first, one.points.size(), one.serial.x, one.serial.y])
		body.append_array([one.density, one.soak, one.dry, _outfit(one)])
		if one.move != Transform3D.IDENTITY:
			moved.append(one)
		for r in 3:                            # rows of the matrix, the shader turns them into columns
			var b := one.move.basis
			body.append_array([b.x[r], b.y[r], b.z[r], one.move.origin[r]])
		var l := one.to_local
		_vec(body, l.basis.x, one.cling)       # the last row of a matrix is not needed
		_vec(body, l.basis.y, 0.0)
		_vec(body, l.basis.z, 0.0)
		_vec(body, l.origin, 1.0)
		one.kick = Vector3.ZERO
		one.move = Transform3D.IDENTITY
		for i: int in one._held:
			if not one.pins.has(i):
				_let_go(one, i)
		for i: int in one.pins:
			if not one._held.has(i):
				_rd.buffer_update(_buf.pos, (one.first + i) * 16 + 12, 4, PackedFloat32Array([0.0]).to_byte_array())
			_vec(list, one.pins[i], one.first + i)
		one._held = one.pins.duplicate()
		if one._held_skin != one.on_skin:
			for i in one.on_skin.size():
				if one.on_skin[i] == 1:
					_rd.buffer_update(_buf.pos, (one.first + i) * 16 + 12, 4, PackedFloat32Array([0.0]).to_byte_array())
				elif i < one._held_skin.size() and one._held_skin[i] == 1 and not one.pins.has(i):
					_let_go(one, i)
			one._held_skin = one.on_skin
		if one.remass:
			one.remass = false
			for i in one.points.size():
				if not _is_held(one, i):
					_rd.buffer_update(_buf.pos, (one.first + i) * 16 + 12, 4, PackedFloat32Array([one.inv_mass[i]]).to_byte_array())
		for i: int in one.kicks:
			_vec(kicks, one.kicks[i], one.first + i)
		one.kicks.clear()
	_touching = _touching or _all.size() > 1 or not _follows.is_empty() and not (_all.is_empty() and _hairs.is_empty())      # flesh alone needs no search, hair on a body does
	for one in _fleshes:
		most = maxi(most, one.substeps)
		if one.changed:
			one.changed = false
			_rd.buffer_update(one._buf.rows, 0, one.rows.size(), one.rows)
			for e in one.count:
				_rd.buffer_update(_buf.pos, (one.ground.first + e) * 16 + 12, 4, one.inv_mass.slice(e, e + 1).to_byte_array())
	if not _poses.is_empty():
		var rows := PackedFloat32Array()
		for p in _poses:
			p.rows(rows, into)
		if part == 1.0:
			_rows_was = rows
		elif _rows_was.size() == rows.size():
			for k in rows.size():
				rows[k] = lerpf(_rows_was[k], rows[k], part)
		_write("bone", rows.to_byte_array())
	var h := maxi(1, ceili(most * dt * 60.0 - 0.01))    # small steps of the same length at any frame rate
	most = clampi(maxi(ceili(h * _strain(hits)), _hurry(hits)), 1, 60)
	for hair in _hairs:
		_hair_params(hair)
	var pinned := list.size() / 4
	list.append_array(kicks)
	var who: PackedInt32Array = hits.who
	who.resize((SHAPES + SLOTS) * 4)
	for a in _all:
		for b in _all:
			if a != b and (a.mask & b.layer or b.mask & a.layer):
				who[(SHAPES + a.slot) * 4 + b.slot / 32] |= 1 << (b.slot % 32)
	for f in _follows:
		if f.tris.size() > 0:
			for b in f.wearers:
				who[(SHAPES + f.slot) * 4 + b.slot / 32] |= 1 << (b.slot % 32)
	var shapes: int = hits.owners.size()
	var g := PackedByteArray()
	g.resize(64)
	for v in [[0, _n], [4, _n], [8, _entries], [12, _cells], [32, shapes], [36, SLOTS], [40, SHAPES], [44, hits.fluids.size() / 20]]:
		g.encode_u32(v[0], v[1])
	for v in [[16, _cell], [20, _reach], [24, _deep], [28, dt], [48, SCALE], [52, _cell - _reach - _deep], [56, ProjectSettings.get_setting("tinynedo/air_density", 1.2)],
			[60, float(_follows.any(func(f: Follow) -> bool: return f.tris.size() > 0))]]:
		g.encode_float(v[0], v[1])
	_write("g", g)
	_write("body", body.to_byte_array())
	_write("fluid", hits.fluids.to_byte_array())
	_write("shape", hits.rows.to_byte_array())
	_write("load", hits.loads.to_byte_array())
	_write("plane", hits.planes.to_byte_array())
	_write("who", who.to_byte_array())
	if list.size() > 0:
		_write("list", list.to_byte_array())
	var bent := {}                             # whose blend shapes are on -> where its rows are in `bend`
	for o in _all + _follows:
		if o.pose != null and not o.bends.is_empty():
			var on: PackedFloat32Array = o.pose.weights()
			var both: PackedFloat32Array = on + o.get_meta("weights", on)
			o.set_meta("weights", on)
			if both.count(0.0) < both.size():
				bent[o] = o.get_meta("bends_first")
				if both != o.get_meta("weights_sent"):
					o.set_meta("weights_sent", both)
					_rd.buffer_update(_buf.bend, o.get_meta("weights_first") * 4, both.size() * 4, both.to_byte_array())
	var step := dt / most
	var pushes: bool = hits.owners.any(func(o: RID) -> bool: return o.is_valid())
	if profile or _watching:
		_read_marks()
		_rd.capture_timestamp("soft start")
	var l := _rd.compute_list_begin()
	_run(l, "SHIFT", _total)
	_run(l, "FORGET", SLOTS * 8 + shapes * 16)
	_rd.compute_list_add_barrier(l)
	for one: Soft in moved:
		_run(l, "MOVE", one.points.size(), one.first, one.slot)
	if not moved.is_empty():
		_rd.compute_list_add_barrier(l)
	for o in _all + _follows:
		if o.pose != null:
			var how := 2 if _state[o].size() > 2 else 0
			if o is Follow:
				if how == 0 and (into == 0.0 or o._last.origin.distance_to(o.pose.whereabouts().origin) > 1.0):
					how = 1                    # put elsewhere: nothing on its way there is hit
				if how > 0 and _fleshes.any(func(f: Flesh) -> bool: return f.ground == o):
					how = 2
				o._last = o.pose.whereabouts()
			var flesh := bent.has(o) and _fleshes.any(func(f: Flesh) -> bool: return f.ground == o)
			_run(l, "SKIN", o.skin.size() / 20, o.get_meta("skin_first"), how, bent.get(o, 0), o.pose.node.get_blend_shape_count() if flesh else 0.0)
		if _state[o].size() > 2:
			_state[o].resize(2)
	_rd.compute_list_add_barrier(l)
	if pinned > 0:
		_run(l, "PINS", pinned)
	if kicks.size() > 0:
		_run(l, "KICK", kicks.size() / 4, pinned)
	_rd.compute_list_add_barrier(l)
	if _touching:
		_run(l, "CLEAR", _cells)
		_run(l, "HALF", _total)
		_rd.compute_list_add_barrier(l)
		_run(l, "HASH", _entries)
		_rd.compute_list_add_barrier(l)
		_rd.compute_list_add_barrier(l)
		l = _mark(l, "move and hash")
		_run(l, "FIND", _n, 0, 1 + _clock % 2 if _whole < 0 and not _all.is_empty() and _all.all(func(o: Soft) -> bool: return o.thrifty) else 0)
		_whole -= 1
		_rd.compute_list_add_barrier(l)
		l = _mark(l, "find")
	else:
		_whole = 2
	for hair in _hairs:
		if not hair in worn and not _waits(hair):
			_hair_run(l, hair, dt)
	l = _mark(l, "hair")
	_flesh_run(l, "HOME")
	for s in most if _n > 0 or not _fleshes.is_empty() else 0:
		var u0 := float(s) / most
		var u1 := float(s + 1) / most
		_run(l, "PREDICT", _total, 0, s, 0, u0, u1, step)
		_rd.compute_list_add_barrier(l)
		for op: String in ["SWING", "PRESS", "YIELD"]:
			_flesh_run(l, op, u0, u1, step)
		if gas:
			_run(l, "DRAIN", SLOTS)
			_rd.compute_list_add_barrier(l)
			_run(l, "VOLUME", _n)
			_rd.compute_list_add_barrier(l)
			_run(l, "INFLATE", _n, 0, 0, 0, u0, u1, step)
			_rd.compute_list_add_barrier(l)
		for c in _colours:
			_run(l, "SOLVE", c[1], c[0], 0, 0, u0, u1, step)
			_rd.compute_list_add_barrier(l)
		if serial:
			_run(l, "SERIAL", SLOTS, 0, 0, 0, u0, u1, step)
			_rd.compute_list_add_barrier(l)
		if _touching:
			_run(l, "TOUCH", _n, 0, 0, 0, u0, u1, step)
			_rd.compute_list_add_barrier(l)
		if hits.cover:
			_run(l, "COVER", _n, 0, int(_touching), 0, u0, u1, step)
			_rd.compute_list_add_barrier(l)
		_run(l, "FINISH", _n, 0, int(_touching or hits.cover), 0, u0, u1, step)
		if pushes:
			_rd.compute_list_add_barrier(l)
			_run(l, "BEAR", shapes, 0, 0, 0, u0, u1, step)
		_rd.compute_list_add_barrier(l)
	_flesh_run(l, "DENT")
	_run(l, "NORMALS", _n)
	if hits.damp:
		for turn in 2:
			_rd.compute_list_add_barrier(l)
			_run(l, "SEEP", _n, 0, turn)
	var shown := _all.filter(func(o: Soft) -> bool: return o.stood.is_valid() and (_clock + o.slot) % STAND == 0)
	for one: Soft in shown:
		_run(l, "FACES", one.topo.tris.size() / 3, one.first_face)
	_rd.compute_list_end()
	for one: Soft in shown:
		_rd.buffer_get_data_async(_buf.face, one.stood, one.first_face * 36, one.topo.tris.size() * 12)
	if profile or _watching:
		_rd.capture_timestamp("soft steps")
	# With something near that the cloth can push it is worth waiting for the GPU: an answer that comes two ticks later finds a
	# ball that has long fallen on, and the two never agree
	if pushes:
		_reported(_rd.buffer_get_data(_buf.report, 0, SLOTS * 32 + shapes * 64), _all.duplicate(), hits, _clock)
	else:
		_rd.buffer_get_data_async(_buf.report, _reported.bind(_all.duplicate(), {}, _clock), 0, SLOTS * 32)
	for one in _all:
		if one.watch:
			_rd.buffer_get_data_async(_buf.pos, _watched.bind(one), one.first * 16, one.points.size() * 16)
	for one in _fleshes:
		if one.watch.is_valid():
			_rd.buffer_get_data_async(one._buf.dent, one.watch, 0, one.count * 80)
	_draw_pending = true


func _flesh_run(l: int, op: String, u0 := 0.0, u1 := 1.0, step := 0.0) -> void:
	for one in _fleshes:
		_run(l, op, one.count, one.ground.first, one.ground.get_meta("skin_first") if op == "DENT" else one.slot, 0, u0, u1, step, 1.0, one._set)
	if not _fleshes.is_empty():
		_rd.compute_list_add_barrier(l)


## Small steps make cloth stiff. A body that weighs far more than the few points it lies on would stretch it until it falls
## through, so while such a one presses, the steps are up to six times as small.
func _strain(hits: Dictionary) -> float:
	var worst := 1.0
	for k: int in hits.owners.size():
		if not _pressing.has(hits.owners[k]):
			continue
		for one in _all:
			if hits.who[k * 4 + one.slot / 32] & (1 << (one.slot % 32)) and one.heft > 0.0:
				worst = maxf(worst, sqrt(1.0 / (hits.loads[k * 8 + 3] * one.heft * 500.0)))
	return minf(worst, 6.0)


## How many steps it takes so that nothing goes on by more than 4 mm in one: what hits cloth in few long steps tears at it.
func _hurry(hits: Dictionary) -> int:
	var farthest := 0.0
	for k: int in hits.owners.size():
		var r := k * 24
		farthest = maxf(farthest, Vector3(hits.rows[r + 12] - hits.rows[r + 8], hits.rows[r + 13] - hits.rows[r + 9], hits.rows[r + 14] - hits.rows[r + 10]).length())
	return ceili(farthest / 0.004)


func _hair_params(h: Hair) -> void:
	var f := PackedFloat32Array()
	_vec(f, h.gravity, h.damping)
	_vec(f, h.wind, h.drag)
	f.append_array([h.stiff.x, h.stiff.y, h.inertia, h.radius, h.width.x, h.width.y, float(h.own_skin), h.friction])
	_vec(f, h.camera, h.slot)
	f.append_array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1])
	f.append_array([h.density, h.soak, h.dry, h.clump])
	f.append_array([h.shape.x, h.shape.y, h.shape.z, h.shape.w, h.copies, h.smooth, h.frizz, h.pixel, h.uneven, h.locks, 0, 0])
	_rd.buffer_update(h._buf.h, 0, 208, f.to_byte_array())


func _hair_run(l: int, h: Hair, dt: float) -> void:
	var pipes: Dictionary = _strand_ops[h.points][1]
	if not h.own_skin and not h._new:
		_strand(l, pipes, h, "NEAR", h.strands * h.points, 2 if h._first_look else _clock % 2, 0, dt)
		h._first_look = false
		_rd.compute_list_add_barrier(l)
	var steps := clampi(ceili(h.substeps * dt * 60.0 - 0.01), 1, 32)
	_strand(l, pipes, h, "TIED" if h.tied else "STEP", h.strands, steps, int(h._new), dt / steps)
	h._new = false
	_rd.compute_list_add_barrier(l)


## The points of a hair as a picture, for a recording: see pack.gd.
func keep_hair(h: Hair, picture: Vector2i, corner: Vector3, side: float) -> PackedByteArray:
	var size := picture.x * picture.y * 8
	var out := _rd.storage_buffer_create(size)
	var made: Array = _strand_ops[h.points]
	var u := RDUniform.new()
	u.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
	u.binding = 0
	u.add_id(out)
	var bound := _rd.uniform_set_create([u], made[0]["KEEP"], 1)
	var count := h.points * h.strands
	var pc := PackedInt32Array([picture.y, count, picture.x, 0]).to_byte_array()
	pc.append_array(PackedFloat32Array([corner.x, corner.y, corner.z, side]).to_byte_array())
	var l := _rd.compute_list_begin()
	_rd.compute_list_bind_compute_pipeline(l, made[1]["KEEP"])
	_rd.compute_list_bind_uniform_set(l, h._set["KEEP"], 0)
	_rd.compute_list_bind_uniform_set(l, bound, 1)
	_rd.compute_list_set_push_constant(l, pc, 32)
	_rd.compute_list_dispatch(l, mini(1024, (count + 63) / 64), ceili(count / 65536.0), 1)
	_rd.compute_list_end()
	var got := _rd.buffer_get_data(out)
	_rd.free_rid(out)                          # and the set with it
	return got


func _strand(l: int, pipes: Dictionary, h: Hair, op: String, count: int, steps: int, fresh: int, dt: float) -> void:
	var pc := PackedByteArray()
	pc.resize(32)
	pc.encode_u32(0, h.drawn() * 2)
	pc.encode_u32(4, count)
	pc.encode_u32(8, steps)
	pc.encode_u32(12, fresh)
	pc.encode_float(16, dt)
	_rd.compute_list_bind_compute_pipeline(l, pipes[op])
	_rd.compute_list_bind_uniform_set(l, h._set[op], 0)
	if op == "DRAW":
		_rd.compute_list_bind_uniform_set(l, h._draw, 1)
	_rd.compute_list_set_push_constant(l, pc, 32)
	_rd.compute_list_dispatch(l, mini(1024, (count + 63) / 64) if op == "DRAW" else (count + 63) / 64, ceili(count / 65536.0) if op == "DRAW" else 1, 1)


func _run(l: int, op: String, count: int, first := 0, a := 0, b := 0, u0 := 0.0, u1 := 1.0, dt := 0.0, x := 1.0, extra := RID()) -> void:
	if count <= 0:
		return
	var pc := PackedByteArray()
	pc.resize(32)
	pc.encode_u32(0, first)
	pc.encode_u32(4, count)
	pc.encode_u32(8, a)
	pc.encode_u32(12, b)
	pc.encode_float(16, u0)
	pc.encode_float(20, u1)
	pc.encode_float(24, dt)
	pc.encode_float(28, x)
	_rd.compute_list_bind_compute_pipeline(l, _pipe[op])
	_rd.compute_list_bind_uniform_set(l, _sets[op], 0)
	if extra.is_valid():
		_rd.compute_list_bind_uniform_set(l, extra, 1)
	_rd.compute_list_set_push_constant(l, pc, 32)
	_rd.compute_list_dispatch(l, (count + 63) / 64, 1, 1)


## Once for every frame that is drawn, however many ticks it took.
func _draw() -> void:
	if not _draw_pending or _dirty or _buf.is_empty():
		return
	_draw_pending = false
	var l := _rd.compute_list_begin()
	for one in _all:
		for d in one._draws:
			if _rd.uniform_set_is_valid(d[0]):
				_run(l, "DRAW", d[2], d[1], d[5] if one.damp > 0.0 else 0, d[2], 0.0, 1.0, 0.0, 1.0, d[0])
	for h in _hairs:
		if not _waits(h):
			_strand(l, _strand_ops[h.points][1], h, "DRAW", h.drawn(), 0, 0, 0.0)
	for one in _fleshes:
		for k in one.surfaces.size():
			_run(l, "SHOW", one.surfaces[k][3], one.surfaces[k][2], 0, one.surfaces[k][1], 0.0, 1.0, 0.0, 1.0, one._shows[k])
	_rd.compute_list_end()
	for one in _fleshes:                       # Godot moves the mesh again only when a bone has moved
		if one.bones.is_valid():
			RenderingServer.skeleton_bone_set_transform(one.bones, 0, RenderingServer.skeleton_bone_get_transform(one.bones, 0))


## A frame or two later: how large they are, and what they pushed.
func _reported(bytes: PackedByteArray, then: Array[Soft], hits: Dictionary, when: int) -> void:
	var r := bytes.to_int32_array()
	for k in then.size():
		if r[k * 8] <= r[k * 8 + 3]:
			var low := Vector3(r[k * 8], r[k * 8 + 1], r[k * 8 + 2]) / 1000.0
			then[k].box = AABB(low, Vector3(r[k * 8 + 3], r[k * 8 + 4], r[k * 8 + 5]) / 1000.0 - low)
			then[k].speed = r[k * 8 + 7] / 1000.0
			then[k].stamp = when
	if hits.is_empty():
		return
	_pressing.clear()
	for k: int in hits.owners.size():
		var rid: RID = hits.owners[k]
		if not rid.is_valid():
			continue
		var first := int(hits.loads[k * 8 + 5])
		var at := SLOTS * 8 + first * 16
		if first == k and (r[at] or r[at + 1] or r[at + 2]):
			_pressing[rid] = true
			PhysicsServer3D.body_apply_central_impulse(rid, Vector3(r[at], r[at + 1], r[at + 2]) / SCALE)
			if hits.loads[k * 8 + 4] > 0.0:
				PhysicsServer3D.body_apply_torque_impulse(rid, Vector3(r[at + 3], r[at + 4], r[at + 5]) / SCALE)
		# the next tick starts where the cloth has left it, or the cloth would be hit twice
		var way := Vector3(r[at + 6], r[at + 7], r[at + 8]) / 1.0e5
		var turn := Vector3(r[at + 9], r[at + 10], r[at + 11]) / 1.0e5
		if _before.has(hits.keys[k]) and way.length() < 1.0:
			var was: Transform3D = _before[hits.keys[k]]
			var middle := Vector3(hits.loads[k * 8], hits.loads[k * 8 + 1], hits.loads[k * 8 + 2])
			var about := Basis(turn.normalized(), turn.length()) if turn.length() > 1.0e-6 else Basis.IDENTITY
			_before[hits.keys[k]] = Transform3D(about * was.basis, middle + about * (was.origin - middle) + way)


func _watched(bytes: PackedByteArray, one: Soft) -> void:
	var f := bytes.to_float32_array()
	var out := PackedVector3Array()
	out.resize(f.size() / 4)
	for i in out.size():
		out[i] = Vector3(f[i * 4], f[i * 4 + 1], f[i * 4 + 2])
	one.now = out


## All points of one body as they are now. Waits for the GPU: for tests and tools, not for every frame.
func points_of(one: Soft) -> PackedVector3Array:
	var out := PackedVector3Array()
	if not _state.has(one):
		return one.points
	var f := _rd.buffer_get_data(_buf.pos, _state[one][0] * 16, _state[one][1] * 16).to_float32_array()
	for i in f.size() / 4:
		out.append(Vector3(f[i * 4], f[i * 4 + 1], f[i * 4 + 2]))
	return out
