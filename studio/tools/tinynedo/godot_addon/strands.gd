@tool
class_name FastHair3D
extends MeshInstance3D
## Hair or fur on a mesh, also on one with a skeleton: thousands of strands, simulated on the GPU. Put it under the
## MeshInstance3D it grows on, or name that in `grow_on`. It takes the colours of the mesh by itself.
##
## Godot has no strands of its own. Without a GPU for it the same strands are drawn and follow the skeleton, but do not swing.

@warning_ignore_start("integer_division")      # meant: counts and indices

const World := preload("fast/world.gd")
const Parts := preload("fast/parts.gd")
const Pose := preload("fast/pose.gd")
const LOOK := preload("fast/hair.gdshader")
const Quality := preload("quality.gd")

## The mesh it grows on. Empty: the parent.
@export_node_path("MeshInstance3D") var grow_on := NodePath()
@export_range(1, 100000, 1, "or_greater") var strands := 8000
## Points of a strand: 6 to 8 for fur, 12 to 16 for long hair.
@export_range(4, 32) var points_each := 8
## In metres.
@export_range(0.001, 1.0, 0.001, "or_greater") var length := 0.04
## How much shorter the shortest strand is.
@export_range(0.0, 1.0, 0.01) var uneven := 0.3
@export var seed_ := 1

@export_group("Hairs")
## Hairs that are drawn for each strand that is computed. Few strands with many hairs cost less than the other way round, and look like
## locks: 1 for fur, 8 to 20 for a head.
@export_range(1, 64) var hairs_each := 1
## 0: as FastQuality and the project settings say. Otherwise this node's own, 0.1 to 2, see FastQuality.
@export_range(0.0, 2.0, 0.05) var quality := 0.0
## How far the hairs are from their strand at the root and at the tip, in metres. Less at the tip: pointed locks.
@export var lock_width := Vector2(0.012, 0.004)
## Radius of a curl in metres, 0: straight.
@export_range(0.0, 0.1, 0.0005, "or_greater") var curl := 0.0
## How many times it turns between root and tip.
@export_range(0.0, 20.0, 0.1, "or_greater") var curl_turns := 4.0
## How far single hairs stray, in metres.
@export_range(0.0, 0.05, 0.0005, "or_greater") var frizz := 0.0
## How much shorter single hairs of a strand are.
@export_range(0.0, 1.0, 0.01) var hairs_uneven := 0.2

@export_group("Tied")
## All strands are led over the skin to `tie_at` and hang from there: a tail, a bun, pigtails with two nodes.
@export var tied := false
## Where the band is, in the coordinates of the mesh. It has to be outside of it.
@export var tie_at := Vector3.ZERO
@export_range(0.001, 0.1, 0.001, "or_greater") var tie_radius := 0.015

@export_group("Where")
## Only where one of these bones moves the skin most. Empty: everywhere. The start of the name is enough: "tail".
@export var only_bones: PackedStringArray = []
## Not where one of these does.
@export var bald_bones: PackedStringArray = []
## Only in these boxes, in the coordinates of the mesh.
@export var only_boxes: Array[AABB] = []

@export_group("Shape")
## Which way it is combed, in the coordinates of the mesh.
@export var comb := Vector3(0, -1, 0)
## Parted: on one side it is combed along this as well, on the other side against it. (1, 0, 0) is a parting in the middle of a head
## that looks along z. Its length counts against that of `comb`.
@export var parting := Vector3.ZERO
## 0 stands up straight, 1 lies flat.
@export_range(0.0, 1.0, 0.01) var lie := 0.6
## Half as wide as a strand is at its root, in metres.
@export_range(0.0001, 0.02, 0.0001, "or_greater") var half_width := 0.0015
@export var root_tint := Color(0.75, 0.75, 0.75)
@export var tip_tint := Color.WHITE
## They cast a shadow of their own. For long hair; with fur the body's shadow is enough.
@export var shadows := false

@export_group("Movement")
## How fast it swings back to how it is combed, at the root and at the tip, in 1/s. Gravity bends it by 9.8 / stiffness²
## metres: fur 60 and 25, long hair 12 and 0.
@export var stiffness := Vector2(60, 25)
@export_range(0.0, 20.0, 0.1, "or_greater") var damping := 2.0
## How much it is left behind when the body moves: 1 is right, less is calmer.
@export_range(0.0, 1.0, 0.01) var inertia := 0.6
@export var gravity_scale := 1.0
## Of a hair, in kg/m³. Below that of water it floats up: 1300 is bare hair, 900 fur that holds air.
@export_range(1.0, 10000.0, 1.0, "or_greater") var density := 1300.0
## How much water it takes up, in parts of its own weight: wet hair hangs down until it is dry.
@export_range(0.0, 10.0, 0.01, "or_greater") var soak := 2.0
@export_range(0.1, 120.0, 0.1, "or_greater") var dry_seconds := 20.0
## Soaked hairs stick together and turn soft, and the wind finds less to push on: 0 is as dry, 1 not moved by it at all.
@export_range(0.0, 1.0, 0.01) var wet_clump := 0.7
## Then neighbouring strands run together to thick locks, with gaps between them: about so far from one to the next, in metres.
## Only read at the start. Fur makes finer ones: 0.006.
@export_range(0.002, 0.05, 0.001, "or_greater") var wet_locks := 0.022
@export var wind := Vector3.ZERO
@export_range(0.0, 20.0, 0.1, "or_greater") var air_drag := 1.0

@export_group("Contact")
@export_flags_3d_physics var collision_layer := 1
@export_flags_3d_physics var collision_mask := 1
## Long hair lies on the whole body. Fur need not: it stays above the skin it grows from, which costs far less.
@export var touch_body := false
@export_range(0.0, 1.0, 0.01) var friction := 0.5
@export_range(0.0, 0.05, 0.001, "or_greater") var radius := 0.002

var error := ""                                # why it does not swing, or ""
var _hair: World.Hair
var _world: Node
var _own: ArrayMesh
var _q := 1.0                                  # the quality it has grown with: so many times the strands, each the thicker


## Its mesh is made when the game runs. The editor gives every new mesh node a cube, which would only be in the way,
## and warns when there is none.
func _validate_property(property: Dictionary) -> void:
	if property.name == "mesh":
		property.usage = PROPERTY_USAGE_NONE


func _no_cube() -> void:
	if mesh == null or mesh is BoxMesh:
		mesh = ArrayMesh.new()


func _ready() -> void:
	if Engine.is_editor_hint():
		_no_cube.call_deferred()
	elif not has_meta("replayed"):
		_grow.call_deferred()


func _exit_tree() -> void:
	if _hair != null and is_instance_valid(_world):
		_world.remove(_hair)
	_hair = null


func on_gpu() -> bool:
	return _hair != null


## The anime look for hair (cloud batch 43): give a hair node, computed (FastHair3D) or replayed (FastReplay3D's hair), two
## or three flat tones and one ink line round the whole hair, with its strands still moving as before. A look that sets
## each mesh's own materials calls this for hair, because hair draws with `material_override`, which wins over them:
##   load("res://addons/godot_tinynedo/strands.gd").cel(mesh_instance, {"tones": 3, "shadow": 0.62, "ink_px": 3.0})
## opts: tones (2 or 3), shadow (the darkest tone as a share of the lit one), ink_px, ink (colour), hair_depth (metres the
## ink lies behind the hair: 0.25, behind the whole head, so the line goes round the hair as a whole, not round each hair);
## {"off": true} gives the hair back its own look. ink_from (cloud batch 56): the ink from one hair of every so many of a lock,
## widened by how far the lock's hairs spread (at most by ink_px); 1, every hair, as before. 12 costs less but stray tips get no ink.
## Returns false for a mesh that is no hair of this plugin.
static func cel(node: MeshInstance3D, opts := {}) -> bool:
	var old := node.material_override as ShaderMaterial
	if old == null or old.shader == null:
		return false
	var path := old.shader.resource_path.get_file()
	var replayed := path.begins_with("replay_hair")
	if not (path.begins_with("hair") or replayed) or path.ends_with("_ink.gdshader"):
		return false
	var base := "res://addons/godot_tinynedo/fast/" + ("replay_hair" if replayed else "hair")
	var m := ShaderMaterial.new()
	m.shader = load(base + (".gdshader" if opts.get("off", false) else "_cel.gdshader"))
	for u in old.shader.get_shader_uniform_list():        # the movement (a replay's picture and box) and the colours stay
		var v: Variant = old.get_shader_parameter(u.name)
		if v != null:
			m.set_shader_parameter(u.name, v)
	if not opts.get("off", false):
		m.set_shader_parameter("tones", clampi(int(opts.get("tones", 3)), 2, 3))
		m.set_shader_parameter("shadow", float(opts.get("shadow", 0.62)))
		var ink := ShaderMaterial.new()
		ink.shader = load(base + "_ink.gdshader")
		for u in old.shader.get_shader_uniform_list():
			var v: Variant = old.get_shader_parameter(u.name)
			if v != null:
				ink.set_shader_parameter(u.name, v)
		ink.set_shader_parameter("px", float(opts.get("ink_px", 3.0)))
		ink.set_shader_parameter("depth", float(opts.get("hair_depth", 0.25)))
		ink.set_shader_parameter("ink", opts.get("ink", Color(0.08, 0.06, 0.06)))
		ink.set_shader_parameter("ink_from", int(opts.get("ink_from", 1)))
		if not replayed and node.has_method("_smooth"):
			ink.set_shader_parameter("each", (node.points_each - 1) * node._smooth() + 1)
			ink.set_shader_parameter("lock", node.lock_width / sqrt(node._q))
		m.next_pass = ink
	node.material_override = m
	return true


## Again with the properties as they are now.
func grow() -> void:
	_exit_tree()
	_grow()


func _grow() -> void:
	var ground := (get_parent() if grow_on.is_empty() else get_node_or_null(grow_on)) as MeshInstance3D
	if ground == null or ground.mesh == null:
		error = "it has no mesh to grow on"
		push_error("%s: %s" % [name, error])
		return
	_q = Quality.now(quality)
	var topo := Parts.of_mesh(ground.mesh, false)
	var pose := Pose.new(ground)
	var all := pose.skin_rows(topo, PackedInt32Array(range(topo.points.size())))
	var scale_ := pose.place().basis.get_scale().x
	var made := _strands(ground, topo, pose, all, scale_)
	if made.root.is_empty():
		error = "there is no skin where it should grow"
		push_error("%s: %s" % [name, error])
		return
	error = World.why_not() if not get_meta("still", false) else "it is told to be still"
	_draw_mesh(ground, topo, made, hairs_each if error == "" else 1, _smooth() if error == "" else 1)
	if error != "":
		_still(ground, pose, made, all, scale_)
		return
	top_level = true
	global_transform = Transform3D.IDENTITY
	custom_aabb = AABB(Vector3.ONE * -1000.0, Vector3.ONE * 2000.0)
	var h := World.Hair.new()
	h.points = points_each
	h.strands = made.root.size() / 8
	h.root = made.root
	h.rest = made.rest
	h.own_skin = not touch_body
	h.length = length
	h.copies = hairs_each
	h.tied = tied
	h.smooth = _smooth()
	h.vertex_buffer = RenderingServer.mesh_surface_get_vertex_buffer_rd_rid(_own.get_rid(), 0)
	h.ground = World.Follow.new()
	h.ground.pose = pose
	h.ground.skin = all
	if ground.get_blend_shape_count() > 0:     # a beard goes with the chin
		var roots := {}
		for s in h.strands:
			for k in 3:
				roots[int(made.root[s * 8 + k])] = true
		h.ground.bends = pose.bends(topo, PackedInt32Array(range(topo.points.size())), PackedInt32Array(roots.keys()))
	h.ground.wearers = [h]
	h.node = self
	_hair = h
	_read()
	_world = World.of(self)
	if touch_body:
		_world.lie_on(ground, 0.02, h)
	_world.add(h.ground)
	_world.add(h)


func _read() -> void:
	_hair.layer = collision_layer
	_hair.mask = collision_mask
	_hair.gravity = ProjectSettings.get_setting("physics/3d/default_gravity") * ProjectSettings.get_setting("physics/3d/default_gravity_vector") * gravity_scale
	_hair.damping = damping
	_hair.wind = wind
	_hair.drag = air_drag
	_hair.stiff = stiffness
	_hair.inertia = inertia
	_hair.radius = radius
	_hair.friction = friction
	_hair.density = density
	_hair.soak = soak
	_hair.dry = dry_seconds
	_hair.clump = wet_clump
	_hair.locks = wet_locks
	_hair.width = Vector2(1.0, 0.15) * half_width * _thicker()
	_hair.shape = Vector4(lock_width.x / sqrt(_q), lock_width.y / sqrt(_q), curl, curl_turns)
	_hair.frizz = frizz
	_hair.uneven = hairs_uneven
	var cam := get_viewport().get_camera_3d()
	if cam != null:
		_hair.camera = cam.global_position
		_hair.pixel = 0.7 * tan(deg_to_rad(cam.fov) * 0.5) / maxf(get_viewport().get_visible_rect().size.y, 1.0) if cam.projection == Camera3D.PROJECTION_PERSPECTIVE else 0.0


func _process(_dt: float) -> void:
	if _hair != null and Quality.now(quality) != _q:
		grow()
	elif _hair != null:
		_read()


## Fewer hairs are thicker, so that no skin shows through.
func _thicker() -> float:
	return minf(pow(_q, -0.8), 4.0)


## Drawn pieces for each computed one: enough for the curls to be round.
func _smooth() -> int:
	return clampi(ceili(maxf(8.0 * curl_turns if curl > 0.0 else 0.0, 12.0 if hairs_each > 1 else 0.0) / (points_each - 1)), 1, 8)


## Where each strand grows and how it lies: {root, rest, place: [three points, shares]}. The same seed gives the same hair.
func _strands(ground: MeshInstance3D, topo: Dictionary, pose: Pose, rows: PackedFloat32Array, scale_: float) -> Dictionary:
	var dice := RandomNumberGenerator.new()
	dice.seed = seed_
	var name_of := func(i: int) -> String:
		var best := 0
		for x in 8:
			if rows[i * 20 + 12 + x] > rows[i * 20 + 12 + best]:
				best = x
		var b := int(rows[i * 20 + 4 + best])
		return pose.skeleton.get_bone_name(pose._of[b]) if pose.skeleton != null and pose._of[b] >= 0 else ""
	var fits := func(what: String, list: PackedStringArray) -> bool:
		for x in list:
			if what.begins_with(x):
				return true
		return false
	var good := PackedByteArray()
	for i in topo.points.size():
		var ok := true
		if pose.skeleton != null and (not only_bones.is_empty() or not bald_bones.is_empty()):
			var b: String = name_of.call(i)
			ok = (only_bones.is_empty() or fits.call(b, only_bones)) and not fits.call(b, bald_bones)
		if ok and not only_boxes.is_empty():
			ok = only_boxes.any(func(a: AABB) -> bool: return a.has_point(topo.points[i]))
		good.append(int(ok))
	var tris := PackedInt32Array()
	var upto := PackedFloat32Array()
	var area := 0.0
	for t in topo.tris.size() / 3:
		var i := [topo.tris[t * 3], topo.tris[t * 3 + 1], topo.tris[t * 3 + 2]]
		if good[i[0]] and good[i[1]] and good[i[2]]:
			area += (topo.points[i[1]] - topo.points[i[0]]).cross(topo.points[i[2]] - topo.points[i[0]]).length()
			tris.append(t)
			upto.append(area)
	var out := {"root": PackedFloat32Array(), "rest": PackedFloat32Array(), "tri": tris, "of": PackedInt32Array()}
	if tris.is_empty():
		return out
	var mid := Vector3.ZERO                    # what tied hair is led around, and where the parting is
	if tied or parting != Vector3.ZERO:
		for t in tris:
			mid += (topo.points[topo.tris[t * 3]] + topo.points[topo.tris[t * 3 + 1]] + topo.points[topo.tris[t * 3 + 2]]) / (3.0 * tris.size())
	for s in maxi(1, roundi(strands * _q)):
		var t := tris[mini(upto.bsearch(dice.randf() * area), tris.size() - 1)]
		var a: int = topo.tris[t * 3]
		var b: int = topo.tris[t * 3 + 1]
		var c: int = topo.tris[t * 3 + 2]
		var u := dice.randf()
		var v := dice.randf()
		if u + v > 1.0:
			u = 1.0 - u
			v = 1.0 - v
		var pa: Vector3 = topo.points[a]
		var tx: Vector3 = (topo.points[b] - pa).normalized()
		var n: Vector3 = (topo.points[c] - pa).cross(topo.points[b] - pa).normalized()
		var f := Basis(tx, n, tx.cross(n))
		var combed := (comb + parting * signf((pa * (1.0 - u - v) + topo.points[b] * u + topo.points[c] * v - mid).dot(parting))).normalized()
		var way := combed - n * combed.dot(n)
		way = way.normalized() if way.length() > 0.05 else f.z
		way = way.rotated(n, dice.randfn(0.0, 0.18))
		var piece := length * (1.0 - uneven * dice.randf()) / (points_each - 1)
		out.root.append_array([a, b, c, piece, 1.0 - u - v, u, v, 0.0])
		out.of.append(t)
		var at := Vector3.ZERO
		var line := PackedVector3Array([at])
		var held := 0                          # points up to the band
		if tied:
			var got := _to_band(pa * (1.0 - u - v) + topo.points[b] * u + topo.points[c] * v, mid, dice)
			line = got.line
			held = got.held
			piece = got.piece
			out.root[-5] = piece
		for k in points_each - 1 if not tied else 0:
			var flat := lie * (0.55 + 0.45 * minf(1.0, 2.0 * k / (points_each - 1)))
			at += (n * (1.0 - flat) + way * flat).normalized() * piece
			line.append(at)
		for k in points_each:
			var q := line[k] * f                # as seen from the root
			out.rest.append_array([q.x, q.y, q.z, (line[k].distance_to(line[k - 2]) if k > 1 else piece) * (-1.0 if k < held else 1.0)])
	_lead(out, topo, mid, area * 0.5 * scale_ * scale_, scale_)
	return out


## Which strand leads the lock that each one joins when it is wet: the nearest of a few, on the same side of a parting.
func _lead(out: Dictionary, topo: Dictionary, mid: Vector3, area: float, scale_: float) -> void:
	var many: int = out.root.size() / 8
	var leaders := clampi(int(area / (wet_locks * wet_locks)), ceili(many / 24.0), ceili(many / 3.0))
	var cell := maxf(sqrt(area / leaders) / scale_, 1e-6)
	var cells := {}
	var at := PackedVector3Array()
	for s in many:
		var r: PackedFloat32Array = out.root.slice(s * 8, s * 8 + 7)
		at.append(topo.points[int(r[0])] * r[4] + topo.points[int(r[1])] * r[5] + topo.points[int(r[2])] * r[6])
		if s < leaders:                        # they grow at random places, so the first ones will do
			cells.get_or_add(Vector3i((at[s] / cell).floor()), []).append(s)
	for s in many:
		var best := s
		var least := INF
		if s >= leaders:
			var c := Vector3i((at[s] / cell).floor())
			for x in range(-1, 2):
				for y in range(-1, 2):
					for z in range(-1, 2):
						for l: int in cells.get(c + Vector3i(x, y, z), []):
							var d := at[s].distance_squared_to(at[l])
							if d < least and (parting == Vector3.ZERO or ((at[s] - mid).dot(parting) < 0.0) == ((at[l] - mid).dot(parting) < 0.0)):
								least = d
								best = l
		out.root[s * 8 + 7] = best


## A strand from its root over the skin to the band and on from there, as seen from the root in the coordinates of the mesh.
func _to_band(root: Vector3, mid: Vector3, dice: RandomNumberGenerator) -> Dictionary:
	var out_ := (tie_at - mid).normalized()
	var round_ := Basis(Quaternion(Vector3.UP, out_)) if out_.y > -0.99 else Basis(Vector3.RIGHT, PI)
	var turn := dice.randf() * TAU
	var band := tie_at + round_ * Vector3(cos(turn), 0, sin(turn)) * tie_radius * sqrt(dice.randf())
	var a := root - mid
	var b := band - mid
	var lift := radius + 0.012 * dice.randf()  # they lie on each other
	var way := PackedVector3Array()
	for k in 33:
		var t := k / 32.0
		way.append(mid + a.normalized().slerp(b.normalized(), t) * (lerpf(a.length(), b.length(), t) + lift * sin(PI * minf(t * 3.0, 0.5))) - root)
	var long := 0.0
	for k in 32:
		long += way[k].distance_to(way[k + 1])
	var piece := maxf(length * (1.0 - uneven * dice.randf()), long * 1.25) / (points_each - 1)
	var ahead := out_
	var line := PackedVector3Array([Vector3.ZERO])
	var held := 1
	var k := 0
	var at := Vector3.ZERO
	while line.size() < points_each:
		var left := piece
		while k < 32 and left > 0.0:
			var d := at.distance_to(way[k + 1])
			if d > left:
				at = at.move_toward(way[k + 1], left)
				left = 0.0
			else:
				at = way[k + 1]
				left -= d
				k += 1
		if k < 32:
			held += 1
		elif left > 0.0:
			at += ahead * left
			ahead = (ahead + comb.normalized() * 0.5 + Vector3(dice.randfn(), dice.randfn(), dice.randfn()) * 0.05).normalized()
		line.append(at)
	return {"line": line, "held": held + 1, "piece": piece}


## Ribbons, two vertices for each point. Their colour is that of the skin at the root.
func _draw_mesh(ground: MeshInstance3D, topo: Dictionary, made: Dictionary, copies: int, smooth_: int) -> void:
	var many: int = made.root.size() / 8
	var each := (points_each - 1) * smooth_ + 1
	var all := many * copies
	var colours := PackedColorArray()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	var index := PackedInt32Array()
	var skin_colour := _skin_colours(ground, topo)
	var dice := RandomNumberGenerator.new()
	dice.seed = seed_
	var row := PackedColorArray()
	row.resize(each * 2)
	var own := PackedVector2Array()
	own.resize(each * 2)
	var line := PackedVector2Array()
	for k in each:
		line.append(Vector2(0, k / float(each - 1)))
		line.append(Vector2(1, k / float(each - 1)))
	index.resize(all * (each - 1) * 6)
	var n := 0
	for s in many:
		var c := Color(0, 0, 0)
		for k in 3:
			c += skin_colour[int(made.root[s * 8 + k])] * made.root[s * 8 + 4 + k]
		for k in each:
			var tint := c * root_tint.lerp(tip_tint, k / float(each - 1))
			tint.a = 1.0
			row[k * 2] = tint
			row[k * 2 + 1] = tint
		for z in copies:
			colours.append_array(row)
			uv.append_array(line)
			own.fill(Vector2(dice.randf(), 0))
			uv2.append_array(own)
			var i := (s * copies + z) * each * 2
			for k in each - 1:
				index[n] = i
				index[n + 1] = i + 1
				index[n + 2] = i + 2
				index[n + 3] = i + 1
				index[n + 4] = i + 3
				index[n + 5] = i + 2
				i += 2
				n += 6
	var at := PackedVector3Array()
	at.resize(colours.size())
	var up := PackedVector3Array()
	up.resize(colours.size())
	up.fill(Vector3.UP)
	var tangents := PackedFloat32Array()
	tangents.resize(colours.size() * 4)
	for v in colours.size():
		tangents[v * 4] = 1.0
		tangents[v * 4 + 3] = 1.0
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = at
	arrays[Mesh.ARRAY_NORMAL] = up
	arrays[Mesh.ARRAY_TANGENT] = tangents
	arrays[Mesh.ARRAY_COLOR] = colours
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_TEX_UV2] = uv2
	arrays[Mesh.ARRAY_INDEX] = index
	_own = ArrayMesh.new()
	_own.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_FLAG_USE_STORAGE_BUFFER)
	set_meta("arrays", arrays)
	# fur would speckle itself, and the body casts its shadow
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadows else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mesh = _own
	if material_override == null:
		var m := ShaderMaterial.new()
		m.shader = LOOK
		if hairs_each == 1:                    # thin fur: light gets down to the skin, dark roots would only be specks on it
			m.set_shader_parameter("dark_roots", 0.1)
		material_override = m


## The colour of every point of the skin, linear: its material's, times texture, times vertex colour.
func _skin_colours(ground: MeshInstance3D, topo: Dictionary) -> PackedColorArray:
	var out := PackedColorArray()
	out.resize(topo.points.size())
	out.fill(Color.WHITE)
	var at := 0
	for s in ground.mesh.get_surface_count():
		var arrays := ground.mesh.surface_get_arrays(s)
		var m := ground.get_active_material(s) as BaseMaterial3D
		var image: Image = null
		var base := Color.WHITE
		if m != null:
			base = m.albedo_color.srgb_to_linear()
			if m.albedo_texture != null and arrays[Mesh.ARRAY_TEX_UV] != null:
				image = m.albedo_texture.get_image()
				if image != null and image.is_compressed():
					image.decompress()
		for v in arrays[Mesh.ARRAY_VERTEX].size():
			var c := base
			if image != null:
				var uv: Vector2 = arrays[Mesh.ARRAY_TEX_UV][v]
				c *= image.get_pixel(clampi(int(fposmod(uv.x, 1.0) * image.get_width()), 0, image.get_width() - 1),
					clampi(int(fposmod(uv.y, 1.0) * image.get_height()), 0, image.get_height() - 1)).srgb_to_linear()
			if m != null and m.vertex_color_use_as_albedo and arrays[Mesh.ARRAY_COLOR] != null:
				var vc: Color = arrays[Mesh.ARRAY_COLOR][v]
				c *= vc.srgb_to_linear() if m.vertex_color_is_srgb else vc
			out[topo.of[at + v]] = c
		at += arrays[Mesh.ARRAY_VERTEX].size()
	return out


## The fallback: an ordinary mesh with the bones of the skin under each root. Crossed ribbons, as nothing turns them to the camera.
func _still(ground: MeshInstance3D, pose: Pose, made: Dictionary, all: PackedFloat32Array, _scale: float) -> void:
	var arrays: Array = get_meta("arrays")
	var topo := Parts.of_mesh(ground.mesh, false)
	var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var bones := PackedInt32Array()
	var weights := PackedFloat32Array()
	for s in made.root.size() / 8:
		var i := [int(made.root[s * 8]), int(made.root[s * 8 + 1]), int(made.root[s * 8 + 2])]
		var a: Vector3 = topo.points[i[0]]
		var b: Vector3 = topo.points[i[1]]
		var c: Vector3 = topo.points[i[2]]
		var tx := (b - a).normalized()
		var n := (c - a).cross(b - a).normalized()
		var f := Basis(tx, n, tx.cross(n))
		var root: Vector3 = a * made.root[s * 8 + 4] + b * made.root[s * 8 + 5] + c * made.root[s * 8 + 6]
		var side := (tx if s % 2 == 0 else tx.cross(n)) * half_width * _thicker()
		var near: int = i[0]
		for k in points_each:
			var r: int = (s * points_each + k) * 4
			var p := root + f * Vector3(made.rest[r], made.rest[r + 1], made.rest[r + 2])
			var wide := side * (1.0 - 0.85 * k / (points_each - 1))
			for z in 2:
				at[(s * points_each + k) * 2 + z] = p + (wide if z else -wide)
				normals[(s * points_each + k) * 2 + z] = n
				for x in 8:
					bones.append(int(all[near * 20 + 4 + x]))
					weights.append(all[near * 20 + 12 + x])
	arrays[Mesh.ARRAY_VERTEX] = at
	arrays[Mesh.ARRAY_NORMAL] = normals
	var flags := 0
	if pose.skeleton != null:
		arrays[Mesh.ARRAY_BONES] = bones
		arrays[Mesh.ARRAY_WEIGHTS] = weights
		flags = Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS
	_own = ArrayMesh.new()
	_own.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, flags)
	mesh = _own
	global_transform = ground.global_transform
	if pose.skeleton != null:
		skin = pose.skin
		skeleton = get_path_to(pose.skeleton)
