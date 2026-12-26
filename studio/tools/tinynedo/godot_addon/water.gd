@tool
class_name FastWater3D
extends Node3D
## Water that moves: waves, splashes, a tap. In a box that stands on this node, computed on the GPU. It goes around balls,
## boxes, capsules and cylinders of other bodies; rigid ones float in it or sink. For water that is only there, for clothes and
## fur, FluidArea3D costs far less. Needs Forward+ or Mobile; with Compatibility nothing is drawn, and `why_not` says so.

const Liquid := preload("res://addons/godot_tinynedo/fast/liquid.gd")
const Quality := preload("res://addons/godot_tinynedo/quality.gd")
const Solids := preload("res://addons/godot_tinynedo/fast/solids.gd")
const LOOK := preload("res://addons/godot_tinynedo/fast/liquid.gdshader")
const DROPS := 6                               # in a full cell

## The box the water is in, in metres. Its sides hold the water, but no bodies: give it walls if they must not leave.
@export var size := Vector3(2, 1, 2): set = _again_v
## Cells along the longest side. 48 is meant for integrated GPUs.
@export_range(16, 160, 8) var cells := 48: set = _again_i
## 0: as FastQuality and the project settings say. Otherwise this node's own, 0.1 to 2, see FastQuality.
@export_range(0.0, 2.0, 0.05) var quality := 0.0
## The water that is there at the start, as parts of the box: from here ...
@export var fill_from := Vector3(0, 0, 0): set = _again_from
## ... to here. (1, 0.4, 1) is a basin, (0.3, 0.9, 1) a dam that breaks.
@export var fill_to := Vector3(1, 0.4, 1): set = _again_to
## In kg/m³: what floats in it.
@export_range(100.0, 3000.0, 1.0, "or_greater") var density := 1000.0
## 1: whirls go on for long. Less is thicker: oil 0.8, honey 0.
@export_range(0.0, 1.0, 0.01) var lively := 1.0
@export_flags_3d_physics var collision_mask := 1

@export_group("Tap")
## Litres in a second.
@export_range(0.0, 200.0, 0.1, "or_greater") var tap := 0.0
@export var tap_at := Vector3(0, 0.8, 0)
@export_range(0.01, 0.5, 0.01, "or_greater") var tap_radius := 0.06
@export var tap_speed := Vector3(0, -1, 0)
## Litres that the tap can add before water from all over the box comes out of it again.
@export_range(0.0, 5000.0, 1.0, "or_greater") var tap_room := 200.0: set = _again_f

@export_group("Look")
@export var tint := Color(0.35, 0.75, 0.8)
@export_range(0.0, 20.0, 0.01) var murk := 1.2
@export_range(8, 200, 1) var steps := 64

@export_group("Light under water")
## The sun that makes the bright lines on the bottom (from the waves of this water). Empty: the first visible
## DirectionalLight3D of the scene. Without a sun, or at energy 0, there are none, and the water looks as before.
@export var sun: DirectionalLight3D
## How strong the bright lines on the bottom are. 0: the bottom as before.
@export_range(0.0, 2.0, 0.01) var caustics := 1.0
## How strong the shafts of sunlight in the water are. 0: none.
@export_range(0.0, 2.0, 0.01) var shafts := 1.0

@export_group("Light on water")
## The glittering path of a low sun (below about 20 degrees) and the long, broken reflections of up to four lamps
## (OmniLight3D and SpotLight3D, the nearest), made of many small flashes. 0: one smooth highlight, as before.
@export_range(0.0, 2.0, 0.01) var glitter := 1.0
## The size of one small wave that flashes, in metres.
@export_range(0.005, 0.2, 0.001) var glint_size := 0.02
## Rays round the brightest flashes. 0: none.
@export_range(0.0, 2.0, 0.01) var stars := 1.0

var why_not := ""
var profile := false
var cost := 0.0                                ## GPU milliseconds of one step, with `profile`

var _liquid: RefCounted
var _cells := 0                               # as it was when this water was made
var _box: MeshInstance3D
var _seen: Texture3DRD
var _drip := 0.0
var _found: DirectionalLight3D               # the sun found in the scene when `sun` is empty
var _look_for := 0                           # ticks until the scene is searched for a sun again
var _lamps: Array[Light3D] = []              # the nearest lamps
var _lamps_in := 0                           # ticks until the scene is searched for lamps again


func _again_v(v: Vector3) -> void:
	size = v.max(Vector3.ONE * 0.05)
	_drop()


func _again_i(v: int) -> void:
	cells = v
	_drop()


func _again_f(v: float) -> void:
	tap_room = v
	_drop()


func _again_from(v: Vector3) -> void:
	fill_from = v.clamp(Vector3.ZERO, Vector3.ONE)
	_drop()


func _again_to(v: Vector3) -> void:
	fill_to = v.clamp(Vector3.ZERO, Vector3.ONE)
	_drop()


func _exit_tree() -> void:
	_drop()


func _drop() -> void:
	if _seen != null:
		_seen.texture_rd_rid = RID()
	_seen = null
	if _liquid != null:
		_liquid.free_all()
	_liquid = null
	_cells = 0
	if is_instance_valid(_box):
		_box.queue_free()
	_box = null


## The size of a cell in metres.
func cell() -> float:
	return size[size.max_axis_index()] / (_cells if _cells > 0 else Quality.cells(cells, Quality.now(quality)))


func _start() -> void:
	_cells = Quality.cells(cells, Quality.now(quality))
	var h := cell()
	var n := Vector3i((size / h).round()).max(Vector3i.ONE * 4)
	var start := PackedVector3Array()
	var low := fill_from * Vector3(n)
	var high := fill_to * Vector3(n)
	var many := maxi(0, roundi((high.x - low.x) * (high.y - low.y) * (high.z - low.z) * DROPS))
	for i in many:                             # spread evenly without a pattern (Roberts 2018)
		var at := Vector3(fmod(0.5 + i * 0.8191725134, 1.0), fmod(0.5 + i * 0.6710436067, 1.0), fmod(0.5 + i * 0.5497004779, 1.0))
		start.append(low + at * (high - low))
	var room := many + (int(tap_room * 0.001 / pow(h, 3.0) * DROPS) if tap > 0.0 else 0)
	_liquid = Liquid.new(n, start, room)
	why_not = _liquid.error
	if why_not != "":
		push_warning("FastWater3D: " + why_not)
		return
	_seen = Texture3DRD.new()
	_seen.texture_rd_rid = _liquid.full
	var mesh := BoxMesh.new()
	mesh.size = size
	var arrays := mesh.get_mesh_arrays()
	for i in arrays[Mesh.ARRAY_VERTEX].size():
		arrays[Mesh.ARRAY_VERTEX][i].y += 0.5 * size.y
	var at := ArrayMesh.new()
	at.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	_box = MeshInstance3D.new()
	_box.mesh = at
	_box.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var look := ShaderMaterial.new()
	look.shader = LOOK
	look.set_shader_parameter("full", _seen)
	look.set_shader_parameter("cells", Vector3(n))
	look.set_shader_parameter("size", size)
	_box.material_override = look
	add_child(_box, false, Node.INTERNAL_MODE_BACK)


func _physics_process(dt: float) -> void:
	if _liquid == null and why_not == "":
		_start()
	if why_not != "":
		return
	if profile or Quality.is_automatic():
		cost = _liquid.cost()
		if Quality.is_automatic():
			Quality.report(self, cost)
	var into := global_transform.orthonormalized().affine_inverse()
	var g: Vector3 = into.basis * (ProjectSettings.get_setting("physics/3d/default_gravity_vector", Vector3.DOWN) * ProjectSettings.get_setting("physics/3d/default_gravity", 9.8))
	var h := cell()
	var in_it := Solids.near(self, size, collision_mask, Liquid.SOLIDS)
	_drip += tap * 0.001 * dt / pow(h, 3.0) * DROPS
	var out := int(_drip)
	_drip -= out
	_liquid.step(PackedFloat32Array([0, 0, 0, 0, h, dt, DROPS, density * pow(h, 3.0), g.x, g.y, g.z, lively, tap_at.x, tap_at.y, tap_at.z, tap_radius,
		tap_speed.x, tap_speed.y, tap_speed.z, 0.0]), in_it.rows, out)
	var rigid := false
	for rid: RID in in_it.who:
		rigid = rigid or PhysicsServer3D.body_get_mode(rid) >= PhysicsServer3D.BODY_MODE_RIGID
	if rigid:
		_liquid.pushes(_pushed.bind(in_it.who, global_basis.orthonormalized()), in_it.who.size())
	var look: ShaderMaterial = _box.material_override
	for v in [["tint", tint], ["murk", murk], ["steps", Quality.rays(steps, Quality.now(quality))]]:
		look.set_shader_parameter(v[0], v[1])
	_light(look)


## The sun as the shader needs it: its direction in this node's space, and its colour times its energy.
func _light(look: ShaderMaterial) -> void:
	var s := sun
	if s == null:
		if not is_instance_valid(_found) or not _found.is_inside_tree():
			_found = null
			_look_for -= 1
			if _look_for <= 0:
				_look_for = 60
				for n in get_tree().root.find_children("*", "DirectionalLight3D", true, false):
					if (n as DirectionalLight3D).is_visible_in_tree():
						_found = n
						break
		s = _found
	var lit := Color.BLACK
	var to := Vector3.UP
	if s != null and s.is_visible_in_tree():
		lit = s.light_color * s.light_energy
		to = (global_basis.orthonormalized().inverse() * s.global_basis.z).normalized()
	look.set_shader_parameter("light", Vector3(lit.r, lit.g, lit.b))
	look.set_shader_parameter("light_to", to)
	look.set_shader_parameter("caustics", caustics)
	look.set_shader_parameter("shafts", shafts)
	look.set_shader_parameter("shaft_steps", maxi(4, Quality.rays(steps, Quality.now(quality)) / 8))
	look.set_shader_parameter("glitter", glitter)
	look.set_shader_parameter("glint_size", glint_size)
	look.set_shader_parameter("stars", stars)
	_lamps_in -= 1
	if _lamps_in <= 0 or _lamps.any(func(l: Light3D) -> bool: return not is_instance_valid(l)):
		_lamps_in = 60
		_find_lamps()
	var at := PackedVector4Array()
	var lit_ := PackedVector3Array()
	var into := global_transform.orthonormalized().affine_inverse()
	for l in _lamps:
		if is_instance_valid(l) and l.is_visible_in_tree():
			var q := into * l.global_position
			var c := l.light_color * l.light_energy
			at.append(Vector4(q.x, q.y, q.z, 1.0))
			lit_.append(Vector3(c.r, c.g, c.b))
	look.set_shader_parameter("lamps", at.size())
	while at.size() < 4:
		at.append(Vector4.ZERO)
		lit_.append(Vector3.ZERO)
	look.set_shader_parameter("lamp_at", at)
	look.set_shader_parameter("lamp_light", lit_)


func _find_lamps() -> void:
	var all: Array[Light3D] = []
	for n in get_tree().root.find_children("*", "Light3D", true, false):
		if (n is OmniLight3D or n is SpotLight3D) and (n as Light3D).is_visible_in_tree():
			all.append(n)
	var here := global_position
	all.sort_custom(func(a: Light3D, b: Light3D) -> bool: return a.global_position.distance_squared_to(here) < b.global_position.distance_squared_to(here))
	_lamps = all.slice(0, 4)


func _pushed(r: PackedInt32Array, who: Array[RID], back: Basis) -> void:
	for k in who.size():
		var state := PhysicsServer3D.body_get_direct_state(who[k])
		if state == null or PhysicsServer3D.body_get_mode(who[k]) < PhysicsServer3D.BODY_MODE_RIGID:
			continue
		var push := back * Vector3(r[k * 8], r[k * 8 + 1], r[k * 8 + 2]) * 1.0e-4
		if push == Vector3.ZERO:
			continue
		PhysicsServer3D.body_apply_central_impulse(who[k], push.limit_length(2.0 / maxf(state.inverse_mass, 1.0e-6)))
		PhysicsServer3D.body_apply_torque_impulse(who[k], back * Vector3(r[k * 8 + 4], r[k * 8 + 5], r[k * 8 + 6]) * 1.0e-4)
