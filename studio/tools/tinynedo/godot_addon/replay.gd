@tool
class_name FastReplay3D
extends Node3D
## Records cloth, soft skin, hair, fire, water and rigid bodies once and plays them back without computing them again: at the best quality
## the computer that recorded can do, also on one without a GPU for it, and the same every time.
##
## Put it next to what is to be recorded and name that in `source`. Set `mode` to RECORD and run the scene, best with
## `godot --path PROJECT --fixed-fps 60 SCENE`, so that a slow computer drops nothing. Then set `mode` to PLAY: what was recorded
## is taken out of the scene and its recording shown instead. Everything else in the scene goes on as it was, also a skeleton:
## start its animation together with this node, or set `time` from the same AnimationPlayer.

const Pack := preload("res://addons/godot_tinynedo/fast/pack.gd")
const Wet := preload("res://addons/godot_tinynedo/fast/wet.gd")
const Takeover := preload("res://addons/godot_tinynedo/fast/takeover.gd")
const Recording := preload("res://addons/godot_tinynedo/recording.gd")
const Hair := preload("res://addons/godot_tinynedo/strands.gd")
const Flesh := preload("res://addons/godot_tinynedo/flesh.gd")
const Played := preload("res://addons/godot_tinynedo/fast/played_skin.gd")
const Fire := preload("res://addons/godot_tinynedo/fire.gd")
const Water := preload("res://addons/godot_tinynedo/water.gd")
const Quality := preload("res://addons/godot_tinynedo/quality.gd")
const Breakable := preload("res://addons/godot_tinynedo/breakable.gd")
const HAIR := preload("res://addons/godot_tinynedo/fast/replay_hair.gdshader")

signal recorded(recording: Recording)      # it is finished and saved
signal ended                                   # the last picture was shown, and it does not loop

enum Mode { OFF, RECORD, PLAY }

@export var mode := Mode.OFF
## Everything in it is recorded, itself included. Empty: the parent.
@export_node_path("Node3D") var source := NodePath()
@export_file("*.res") var file := "res://replay.res"

@export_group("Record")
## Pictures in a second. A film needs its own rate, a game 30 or 60.
@export_range(1.0, 120.0, 1.0) var rate := 30.0
@export_range(0.1, 120.0, 0.1, "or_greater") var seconds := 5.0
## Left out at the start: until cloth has settled, or fire burns.
@export_range(0.0, 60.0, 0.1, "or_greater") var skip := 0.0
@export var quit_when_done := false

@export_group("Play")
@export var playing := true
@export var loop := true
@export_range(0.0, 4.0, 0.01, "or_greater") var speed := 1.0
## Where it is, in seconds. Can be set or animated.
var time := 0.0: set = _seek

var why_not := ""                              # why nothing is recorded or played, or ""
var late := 0                                  # pictures the computer was too slow for: the one after stands in for them
var recording: Recording

var _pack: Pack
var _clock := 0.0
var _due := 0                                  # pictures that have to be taken after this frame
var _known := {}                               # instance id: track
var _live := []                                # of each track: what it reads from
var _back := Transform3D.IDENTITY              # from the world into the source
var _out: Array[Node] = []                     # what the recording stands in for
var _shown := []                               # of each track: {node, ...}
var _now := -1


func _get_property_list() -> Array[Dictionary]:
	return [{"name": "time", "type": TYPE_FLOAT, "usage": PROPERTY_USAGE_EDITOR, "hint": PROPERTY_HINT_RANGE, "hint_string": "0,60,0.01,or_greater"}]


func _enter_tree() -> void:
	if Engine.is_editor_hint() or mode != Mode.PLAY or recording != null:
		return
	recording = load(file) as Recording if ResourceLoader.exists(file) else null
	if recording == null:
		_no("there is no recording in " + file)
		return
	var from := _source()
	for t in recording.tracks:                 # before they get ready, so that they never start
		var node := from.get_node_or_null(t.path) if from != null else null
		if node != null:
			node.set_meta("replayed", true)
			_out.append(node)


func _ready() -> void:
	set_process(not Engine.is_editor_hint() and mode != Mode.OFF)
	if Engine.is_editor_hint() or why_not != "":
		return
	if mode == Mode.PLAY:
		for node: Node in _out:
			if node is Node3D:
				node.visible = false
			if node is SoftBody3D:             # Jolt complains if it loses its physics space before Godot has placed it
				_still_soon(node)
			else:
				_still(node)
		for t in recording.tracks:
			_shown.append(_build(t))
		_show(0)
	elif mode == Mode.RECORD:
		_pack = Pack.new()
		if _pack.error != "":
			_no(_pack.error)
			return
		recording = Recording.new()
		recording.rate = rate
		_clock = -skip
		RenderingServer.frame_post_draw.connect(_take)
		Quality.held += 1


func _still_soon(node: SoftBody3D) -> void:
	for k in 3:
		await get_tree().physics_frame
	_still(node)


func _still(node: Node) -> void:
	if is_instance_valid(node):
		node.process_mode = Node.PROCESS_MODE_DISABLED


func _exit_tree() -> void:
	if RenderingServer.frame_post_draw.is_connected(_take):
		RenderingServer.frame_post_draw.disconnect(_take)
		Quality.held -= 1
	for z in _shown:                           # a character gets its own skin back
		if z.get("skin") != null:
			z.skin.stop()


func _source() -> Node:
	return get_parent() if source.is_empty() else get_node_or_null(source)


func _no(why: String) -> void:
	why_not = why
	push_warning("FastReplay3D: " + why)
	set_process(false)


func _process(delta: float) -> void:
	if mode == Mode.PLAY:
		if playing and why_not == "":
			time = time + delta * speed
	elif _pack != null and recording.count < _all():
		_clock += delta
		if _clock > 0.0:
			_due = maxi(floori(_clock * rate + 0.001) - recording.count, 0)


# ------------------------------------------------------------------------------------------------------------ record

func _all() -> int:
	return maxi(roundi(seconds * rate), 1)


func _take() -> void:
	if _due < 1:
		return
	late += _due - 1
	var from := _source()
	if from == null:
		_no("there is no source")
		return
	if recording.count == 0:
		_back = from.global_transform.affine_inverse() if from is Node3D else Transform3D.IDENTITY
	_find(from, from)
	for k in recording.tracks.size():
		var t := recording.tracks[k]
		var at := Transform3D.IDENTITY
		var got := PackedByteArray()
		var there: bool = is_instance_valid(_live[k].node) and _live[k].node.is_inside_tree()
		if there and t.kind == "skin":         # it has started again, or is gone
			there = is_instance_valid(_live[k].by) and _live[k].by._flesh == _live[k].flesh
		if there:
			at = _back * _live[k].node.global_transform
			there = _live[k].node.is_visible_in_tree()
			if there:
				got = _read(t, _live[k])
				t.size = got.size()
				got = got.compress(FileAccess.COMPRESSION_ZSTD)
		for z in _due:
			t.data.append(got)
			t.seen.append(int(there))
			for v in [at.basis.x, at.basis.y, at.basis.z, at.origin]:
				t.at.append_array([v.x, v.y, v.z])
	recording.count += _due
	_due = 0
	if recording.count >= _all():
		_finish()


func _finish() -> void:
	RenderingServer.frame_post_draw.disconnect(_take)
	Quality.held -= 1
	for t in recording.tracks:
		if t.kind == "body":
			t.data.clear()
	if late > 0:
		push_warning("FastReplay3D: too slow for %d of %d pictures. Run it with --fixed-fps 60, then none is lost." % [late, recording.count])
	var bad := ResourceSaver.save(recording, file, ResourceSaver.FLAG_COMPRESS)
	if bad != OK:
		_no("cannot write %s: %s" % [file, error_string(bad)])
	_pack = null
	recorded.emit(recording)
	if quit_when_done:
		get_tree().quit()


## Looks for what is new: pieces that have come off are nodes of their own.
func _find(node: Node, from: Node) -> void:
	if node == self or node.has_meta("replayed"):
		return
	var id := node.get_instance_id()
	if not _known.has(id):
		var t := {}
		var live := {"node": node}
		if node is SoftBody3D:
			t = _soft(node, live)
		elif node is Hair:
			t = _hair(node, live)
		elif node is Flesh:
			t = _skin(node, live)
		elif node is Fire or node is Water:
			t = _volume(node, live)
		elif node is MeshInstance3D and node.mesh != null:
			t = _body(node)
		if not t.is_empty():
			_known[id] = true
			if not t.has("path"):
				t.path = from.get_path_to(node)
			t.first = recording.count
			t.data = []
			t.at = PackedFloat32Array()
			t.seen = PackedByteArray()
			t.size = 0
			recording.tracks.append(t)
			_live.append(live)
	for c in node.get_children(true):
		_find(c, from)


func _soft(node: SoftBody3D, live: Dictionary) -> Dictionary:
	var d := Takeover.driver(node)
	if d == null or d.soft == null or d.soft.surfaces.is_empty():
		return {}                              # not yet on the GPU, or never: Godot's own bodies are not recorded
	var count := 0
	var wet := false
	var mesh := ArrayMesh.new()
	for s in d._own.get_surface_count():
		var arrays: Array = d._own.surface_get_arrays(s)
		var custom: int = d._own.surface_get_format(s) & (0xfff << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
		if d.soft.surfaces[s][3].is_valid():   # which vertex it is: how wet that is comes in a picture
			wet = true
			for v in arrays[Mesh.ARRAY_CUSTOM3].size():
				arrays[Mesh.ARRAY_CUSTOM3][v] = count + v
		count += arrays[Mesh.ARRAY_VERTEX].size()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_FLAG_USE_DYNAMIC_UPDATE | custom)
		var m: Material = node.get_surface_override_material(s) if s < node.get_surface_override_material_count() else null
		mesh.surface_set_material(s, m if m != null else d._own.surface_get_material(s))
	live.driver = d
	var over: Material = node.material_overlay
	if wet and over == null:
		over = Wet.over(node.get_active_material(0), d._darker)
		over.set_shader_parameter("played", true)
	else:
		wet = false
	return {"kind": "soft", "mesh": mesh, "material": node.material_override, "over": over, "wet": count if wet else 0}


## Only the points that were computed, and once how they are spread over the mesh. They are as they were before the skeleton moves
## them: mesh, skeleton, animation and materials are the character's own when it is played.
func _skin(node: Flesh, live: Dictionary) -> Dictionary:
	if not node.on_gpu() or not node._flesh._buf.has("dent"):
		return {}
	live.node = node._mesh_node
	live.by = node
	live.flesh = node._flesh
	var surfaces := []
	for s in node._mesh.get_surface_count():
		surfaces.append(node._mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX].size())
	var parts := []
	for z in node._flesh.surfaces:
		parts.append([z[4], z[1], z[2], z[3]])
	var fine: PackedByteArray = node._flesh.fine
	return {"kind": "skin", "body": _source().get_path_to(node._mesh_node), "surfaces": surfaces, "parts": parts, "count": node._flesh.count,
		"scale": node._made.scale, "fine": fine.compress(FileAccess.COMPRESSION_ZSTD), "fine_size": fine.size()}


func _hair(node: Hair, live: Dictionary) -> Dictionary:
	if node._hair == null or not node.has_meta("arrays"):
		return {}
	var all: Array = node.get_meta("arrays")
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	for k in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_COLOR, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_TEX_UV2, Mesh.ARRAY_INDEX]:
		arrays[k] = all[k]
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	live.hair = node._hair
	live.world = node._world
	var h: RefCounted = node._hair
	var look := {"points": h.points, "copies": h.copies, "smooth_": h.smooth, "shape": h.shape, "frizz": h.frizz, "uneven": h.uneven, "clump": minf(1.0, 1.4 * h.clump), "width": h.width}
	if node.material_override is ShaderMaterial:
		for u in ["shine", "sharpness", "dark_roots", "wet_darker", "uneven_colour"]:
			var v: Variant = node.material_override.get_shader_parameter(u)
			if v != null:
				look[u] = v
	return {"kind": "hair", "mesh": mesh, "points": h.points, "strands": h.strands, "look": look, "shadow": node.cast_shadow, "box": PackedFloat32Array()}


func _volume(node: Node3D, live: Dictionary) -> Dictionary:
	if node._box == null:
		return {}
	var look: ShaderMaterial = node._box.material_override.duplicate()
	var t := {"kind": "volume", "look": look, "mesh": node._box.mesh, "lamp": PackedFloat32Array(), "grids": []}
	if node is Fire:
		var n: Vector3i = node._gas.n
		t.grids = [["gas", n, 4], ["shade", (n + Vector3i.ONE) / 2, 1]]
		live.from = [node._gas.gas, node._gas.shade]
		live.lamp = node._lamp
		t.lamp_color = node._lamp.light_color
	else:
		t.grids = [["full", node._liquid.n, 1]]
		live.from = [node._liquid.full]
	for g in t.grids:
		look.set_shader_parameter(g[0], null)
	return t


## Only what Godot's physics moves: the rest of the scene is there when it is played, too.
func _body(node: MeshInstance3D) -> Dictionary:
	var up: Node = node.get_parent()
	while up != null and not up is RigidBody3D:
		if up is SoftBody3D or up is Skeleton3D or up is Fire or up is Water:
			return {}
		up = up.get_parent()
	if up == null or up.freeze and not up is Breakable:
		return {}
	var materials := []
	for s in node.get_surface_override_material_count():
		materials.append(node.get_surface_override_material(s))
	return {"kind": "body", "path": _source().get_path_to(up), "mesh": node.mesh, "material": node.material_override, "materials": materials}


func _read(t: Dictionary, live: Dictionary) -> PackedByteArray:
	var out := PackedByteArray()
	match t.kind:
		"soft":
			for s in live.driver.soft.surfaces:
				out.append_array(_pack.mesh(s[0], s[1]))
			if t.wet > 0:
				for s in live.driver.soft.surfaces:
					var some: PackedByteArray = _pack.wet(s[3], s[4], s[1]) if s[3].is_valid() and live.driver._damp else PackedByteArray()
					some.resize(s[1])
					out.append_array(some)
		"skin":
			out = _pack.dents(live.flesh._buf.dent, t.count, t.scale)
		"hair":
			var got := _pack.hair(live.world, live.hair)
			for z in _due:
				t.box.append_array([got.corner.x, got.corner.y, got.corner.z, got.side])
			out = got.bytes
		"volume":
			for g in t.grids.size():
				out.append_array(_pack.grid(live.from[g], t.grids[g][1], t.grids[g][2]))
			if live.has("lamp"):
				for z in _due:
					t.lamp.append_array([live.lamp.light_energy if live.lamp.visible else 0.0, live.lamp.position.y, live.lamp.omni_range])
	return out


# -------------------------------------------------------------------------------------------------------------- play

func _build(t: Dictionary) -> Dictionary:
	if t.kind == "skin":
		var on := _source().get_node_or_null(t.body) as MeshInstance3D
		var skin := Played.new(on, t)
		if skin.error != "":
			push_warning("FastReplay3D: %s stays hard: %s" % [t.body, skin.error])
		return {"node": on, "skin": skin if skin.error == "" else null}
	var node := MeshInstance3D.new()
	node.mesh = t.mesh
	var out := {"node": node}
	match t.kind:
		"soft":
			node.material_override = t.material
			if t.get("wet", 0) == 0:
				node.material_overlay = t.get("over")
			node.custom_aabb = AABB(Vector3.ONE * -1000.0, Vector3.ONE * 2000.0)
		"body":
			node.material_override = t.material
			for s in t.materials.size():
				node.set_surface_override_material(s, t.materials[s])
		"hair":
			var look := ShaderMaterial.new()
			look.shader = HAIR
			for u in t.look:
				look.set_shader_parameter(u, t.look[u])
			node.material_override = look
			node.cast_shadow = t.shadow
			node.custom_aabb = AABB(Vector3.ONE * -1000.0, Vector3.ONE * 2000.0)
		"volume":
			node.material_override = t.look.duplicate()
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			if not t.lamp.is_empty():
				out.lamp = OmniLight3D.new()
				out.lamp.light_color = t.lamp_color
				node.add_child(out.lamp)
	node.visible = false
	add_child(node, false, Node.INTERNAL_MODE_BACK)
	return out


func _seek(to: float) -> void:
	time = maxf(to, 0.0)
	if recording == null or mode != Mode.PLAY or _shown.is_empty() or recording.count == 0:
		return
	var long := recording.seconds()
	if time >= long:
		if loop:
			time = fmod(time, long)
		else:
			time = long
			if playing and _now < recording.count - 1 or playing and speed > 0.0:
				playing = false
				ended.emit()
	_show(clampi(floori(time * recording.rate + 0.001), 0, recording.count - 1))


func _show(picture: int) -> void:
	if picture == _now or recording.count == 0:
		return
	_now = picture
	var from := _source()
	var base: Transform3D = from.global_transform if from is Node3D else Transform3D.IDENTITY
	for k in recording.tracks.size():
		var t := recording.tracks[k]
		var node: MeshInstance3D = _shown[k].node
		var i: int = picture - t.first
		if t.kind == "skin":                   # the character is shown, hidden and moved by the scene
			if _shown[k].skin != null and i >= 0 and i < t.seen.size() and t.seen[i] == 1:
				_shown[k].skin.show(t.data[i].decompress(t.size, FileAccess.COMPRESSION_ZSTD))
			continue
		node.visible = i >= 0 and i < t.seen.size() and t.seen[i] == 1
		if not node.visible:
			continue
		var a: PackedFloat32Array = t.at
		var z := i * 12
		node.global_transform = base * Transform3D(Vector3(a[z], a[z + 1], a[z + 2]), Vector3(a[z + 3], a[z + 4], a[z + 5]),
			Vector3(a[z + 6], a[z + 7], a[z + 8]), Vector3(a[z + 9], a[z + 10], a[z + 11]))
		if t.kind == "body":
			continue
		var b: PackedByteArray = t.data[i].decompress(t.size, FileAccess.COMPRESSION_ZSTD)
		match t.kind:
			"soft":
				var upto := 0
				for s in t.mesh.get_surface_count():
					var size: int = t.mesh.surface_get_array_len(s) * 20
					t.mesh.surface_update_vertex_region(s, 0, b.slice(upto, upto + size))
					upto += size
				if t.get("wet", 0) > 0:
					_wet_shown(t, _shown[k], b.slice(upto))
			"hair":
				var n := Pack.picture(t.points, t.strands)
				var image := Image.create_from_data(n.x, n.y, false, Image.FORMAT_RGBA16, b)
				if _shown[k].has("picture"):
					_shown[k].picture.update(image)
				else:
					_shown[k].picture = ImageTexture.create_from_image(image)
					node.material_override.set_shader_parameter("place", _shown[k].picture)
				node.material_override.set_shader_parameter("box", Vector4(t.box[i * 4], t.box[i * 4 + 1], t.box[i * 4 + 2], t.box[i * 4 + 3]))
				var ink: ShaderMaterial = node.material_override.next_pass as ShaderMaterial   # the anime look's ink (strands.gd cel())
				if ink != null:
					ink.set_shader_parameter("place", _shown[k].picture)
					ink.set_shader_parameter("box", node.material_override.get_shader_parameter("box"))
			"volume":
				_volume_shown(t, _shown[k], b, i)


func _wet_shown(t: Dictionary, shown: Dictionary, b: PackedByteArray) -> void:
	var damp := b.count(0) < b.size()
	shown.node.material_overlay = t.over if damp else null
	if not damp:
		return
	b.resize(ceili(b.size() / 1024.0) * 1024)
	var image := Image.create_from_data(1024, b.size() / 1024, false, Image.FORMAT_R8, b)
	if shown.has("wet"):
		shown.wet.update(image)
	else:
		shown.wet = ImageTexture.create_from_image(image)
		t.over.set_shader_parameter("place", shown.wet)


func _volume_shown(t: Dictionary, shown: Dictionary, b: PackedByteArray, i: int) -> void:
	var look: ShaderMaterial = shown.node.material_override
	var upto := 0
	for g in t.grids:
		var n: Vector3i = g[1]
		var sheet: int = n.x * n.y * g[2] * 2
		var format := Image.FORMAT_RGBAH if g[2] == 4 else Image.FORMAT_RH
		var images: Array[Image] = []
		for z in n.z:
			images.append(Image.create_from_data(n.x, n.y, false, format, b.slice(upto + z * sheet, upto + (z + 1) * sheet)))
		upto += sheet * n.z
		if shown.has(g[0]):
			shown[g[0]].update(images)
		else:
			shown[g[0]] = ImageTexture3D.new()
			shown[g[0]].create(format, n.x, n.y, n.z, false, images)
			look.set_shader_parameter(g[0], shown[g[0]])
	if shown.has("lamp"):
		look.set_shader_parameter("clock", (t.first + i) / recording.rate)
		shown.lamp.light_energy = t.lamp[i * 3]
		shown.lamp.position.y = t.lamp[i * 3 + 1]
		shown.lamp.omni_range = maxf(t.lamp[i * 3 + 2], 0.01)
