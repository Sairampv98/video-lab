@tool
class_name FastFire3D
extends Node3D
## Fire and smoke in a box, computed on a small grid on the GPU and drawn as a volume. The box stands on this node. The flame
## starts at the node; it goes around balls, boxes, capsules and cylinders of other bodies, and what moves stirs it.
## `burst()` makes an explosion. Needs Forward+ or Mobile; with Compatibility nothing is drawn, and `why_not` says so.

const Gas := preload("res://addons/godot_tinynedo/fast/gas.gd")
const Quality := preload("res://addons/godot_tinynedo/quality.gd")
const Solids := preload("res://addons/godot_tinynedo/fast/solids.gd")
const LOOK := preload("res://addons/godot_tinynedo/fast/gas.gdshader")

## The box the gas can be in, in metres.
@export var size := Vector3(1.5, 3.0, 1.5): set = _again_v
## Cells along the height. Time and memory grow with the third power: 64 is meant for integrated GPUs.
@export_range(16, 192, 8) var cells := 64: set = _again_i
## 0: as FastQuality and the project settings say. Otherwise this node's own, 0.1 to 2, see FastQuality.
@export_range(0.0, 2.0, 0.05) var quality := 0.0
## Steps in a second. A slower one costs less and looks calmer.
@export_range(10, 60, 1) var rate := 60
@export var emitting := true

@export_group("Source")
@export_range(0.01, 2.0, 0.01, "or_greater") var radius := 0.3
## Fuel in a second. 0 gives smoke only.
@export_range(0.0, 20.0, 0.1) var fuel := 3.0
## Smoke in a second, besides that of the flame.
@export_range(0.0, 20.0, 0.1) var smoke := 0.0
## How hot the source itself is: 1 is the hottest flame. Below 0.08 nothing burns.
@export_range(0.0, 1.5, 0.01) var heat := 0.6
## How fast it leaves the source, in m/s.
@export_range(0.0, 20.0, 0.1) var speed := 0.6
## Whether the source burns. A hard jet of air puts it out; set it again to light it.
@export var lit := true

@export_group("Air jet")
## Blowing at the fire, in m/s where the air leaves the jet. 0: none. Gently (below about 2 m/s) it feeds the flame; hard
## enough at the source, which a larger and hotter source takes more of, it puts the fire out.
@export_range(0.0, 40.0, 0.1, "or_greater") var air_jet := 0.0
## Where the jet starts, in the node's space, ...
@export var air_jet_at := Vector3(-0.8, 0.15, 0)
## ... and which way it blows.
@export var air_jet_toward := Vector3(1, 0, 0)
@export_range(0.01, 1.0, 0.01, "or_greater") var air_jet_radius := 0.08
## How far it reaches, in metres.
@export_range(0.1, 10.0, 0.1, "or_greater") var air_jet_reach := 1.5

@export_group("Fuel jet")
## Fuel blown in, in a second (as `fuel`). 0: none. It burns where it meets the flame and not elsewhere.
@export_range(0.0, 40.0, 0.1, "or_greater") var fuel_jet := 0.0
## How fast it leaves the jet, in m/s.
@export_range(0.0, 40.0, 0.1, "or_greater") var fuel_jet_speed := 4.0
## Where the jet starts, in the node's space, ...
@export var fuel_jet_at := Vector3(-0.6, 0.3, 0)
## ... and which way it blows.
@export var fuel_jet_toward := Vector3(1, 0, 0)
@export_range(0.01, 1.0, 0.01, "or_greater") var fuel_jet_radius := 0.06
## How far it reaches, in metres.
@export_range(0.1, 10.0, 0.1, "or_greater") var fuel_jet_reach := 1.5

@export_group("Gas")
## How strongly hot gas rises, in m/s² for the hottest.
@export_range(0.0, 60.0, 0.1) var lift := 14.0
@export_range(0.0, 20.0, 0.1) var smoke_weight := 0.3
## Small whirls that the grid is too coarse for.
@export_range(0.0, 20.0, 0.1) var whirls := 5.0
@export_range(0.0, 10.0, 0.01) var burn_rate := 2.5
## Smoke that one unit of fuel leaves.
@export_range(0.0, 4.0, 0.01) var soot := 0.35
@export_range(0.0, 10.0, 0.01) var cooling := 1.2
## The part of the smoke that is lost in a second.
@export_range(0.0, 5.0, 0.01) var fading := 0.35
@export var wind := Vector3.ZERO
## A fire that is carried trails behind: the node's own speed counts as wind against it. Off: the gas moves with the node.
@export var trails := true
@export var closed_floor := true
## Which bodies it goes around.
@export_flags_3d_physics var collision_mask := 1

@export_group("Look")
@export var smoke_color := Color(0.35, 0.34, 0.33)
@export_range(0.0, 60.0, 0.1) var density := 9.0
@export_range(0.0, 30.0, 0.1) var glow := 5.0
## Detail finer than the grid, for the eye only.
@export_range(0.0, 1.0, 0.01) var detail := 0.5
## Places looked at along each line of sight.
@export_range(8, 128, 1) var steps := 40
## Each pixel of a 2x2 block looks at every fourth place and the block shares what it found: a quarter of the work for nearly the same
## picture (cloud batch 51). Off: every pixel looks at every place, as before 2026-12-27.
@export var shared_march := true
## Lights what is around it. 0: no light.
@export_range(0.0, 20.0, 0.1) var light_energy := 2.0

## Why nothing burns, or nothing.
var why_not := ""
var profile := false
var cost := 0.0                                ## GPU milliseconds of one step, with `profile`

var _gas: RefCounted
var _box: MeshInstance3D
var _lamp: OmniLight3D
var _light: DirectionalLight3D
var _seen: Array[Texture3DRD] = []
var _left := 0.0
var _clock := 0.0
var _flash := 0.0                              # light of the explosions, fades
var _bursts := []                              # [where in the node's space, radius, strength, seconds left]
var _was := Vector3.INF                        # where the node was at the last step
var _carried := Vector3.ZERO                   # the node's own speed, in the world, evened out


func _again_v(v: Vector3) -> void:
	size = v.max(Vector3.ONE * 0.05)
	_drop()


func _again_i(v: int) -> void:
	cells = v
	_drop()


## An explosion at `at` (in the world): fuel and heat all at once.
func burst(at: Vector3, how_large := 0.35, strength := 1.0) -> void:
	_bursts.append([to_local(at), how_large, strength, 0.08])
	_flash += 6.0 * strength


func _exit_tree() -> void:
	_drop()


func _drop() -> void:
	for t in _seen:
		t.texture_rd_rid = RID()
	_seen.clear()
	if _gas != null:
		_gas.free_all()
	_gas = null
	for n in [_box, _lamp]:
		if is_instance_valid(n):
			n.queue_free()
	_box = null
	_lamp = null


func _start() -> void:
	var h := size.y / Quality.cells(cells, Quality.now(quality))
	_gas = Gas.new(Vector3i((size / h).round()).max(Vector3i.ONE * 8))
	why_not = _gas.error
	if why_not != "":
		push_warning("FastFire3D: " + why_not)
		return
	for k in 2:
		_seen.append(Texture3DRD.new())
	_seen[1].texture_rd_rid = _gas.shade
	_seen[0].texture_rd_rid = _gas.gas             # before the first drawing: an empty one makes the material unusable for good (F9)
	_box = MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	var at := ArrayMesh.new()                  # with the floor of the box at the node
	var arrays := mesh.get_mesh_arrays()
	for i in arrays[Mesh.ARRAY_VERTEX].size():
		arrays[Mesh.ARRAY_VERTEX][i].y += 0.5 * size.y
	at.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	_box.mesh = at
	_box.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var look := ShaderMaterial.new()
	look.shader = LOOK
	look.set_shader_parameter("gas", _seen[0])
	look.set_shader_parameter("shade", _seen[1])
	_box.material_override = look
	add_child(_box, false, Node.INTERNAL_MODE_BACK)
	_lamp = OmniLight3D.new()
	_lamp.light_color = Color(1.0, 0.55, 0.2)
	add_child(_lamp, false, Node.INTERNAL_MODE_BACK)


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	if _gas == null and why_not == "":
		_start()
	if why_not != "":
		return
	_left = minf(_left + delta, 2.0 / rate)
	if _left < 1.0 / rate - 0.001:
		return
	_left = maxf(0.0, _left - 1.0 / rate)
	if profile or Quality.is_automatic():
		cost = _gas.cost()
		if Quality.is_automatic():
			Quality.report(self, cost)
	_step(1.0 / rate)


func _step(dt: float) -> void:
	_clock += dt
	var into := global_transform.orthonormalized().affine_inverse()
	var down: Vector3 = ProjectSettings.get_setting("physics/3d/default_gravity_vector", Vector3.DOWN)
	var sun := _sun()
	var toward: Vector3 = (into.basis * sun[0]).normalized()
	var moved := Vector3.ZERO
	if trails and _was != Vector3.INF:
		moved = (global_position - _was) / dt
		if moved.length() > 50.0:              # put somewhere else, not carried
			moved = Vector3.ZERO
	_was = global_position
	_carried = _carried.lerp(moved, 0.5)
	var air := into.basis * (wind - _carried)  # the air stands still while the fire goes through it
	var up := into.basis * -down.normalized()
	var solids: PackedFloat32Array = Solids.near(self, size, collision_mask, Gas.SOLIDS).rows
	var p := PackedFloat32Array([0, 0, 0, 0, size.y / _gas.n.y, dt, whirls, solids.size() / 28, up.x, up.y, up.z, lift, air.x, air.y, air.z, smoke_weight,
		burn_rate, 1.2, soot, 1.5, cooling, 0.25, fading, float(closed_floor), toward.x, toward.y, toward.z, density, _clock, 0, 0, 0])
	var jets := PackedFloat32Array()
	if air_jet > 0.0 and air_jet_toward != Vector3.ZERO:
		var way := air_jet_toward.normalized()
		jets.append_array([air_jet_at.x, air_jet_at.y, air_jet_at.z, air_jet_radius, way.x * air_jet, way.y * air_jet, way.z * air_jet, air_jet_reach, 0, 0, 0, 0])
		if blown_at(Vector3(0.0, radius * 0.5, 0.0)) > 2.5 + 6.0 * radius * heat:
			lit = false
	if fuel_jet > 0.0 and fuel_jet_speed > 0.0 and fuel_jet_toward != Vector3.ZERO:
		var way := fuel_jet_toward.normalized() * fuel_jet_speed
		jets.append_array([fuel_jet_at.x, fuel_jet_at.y, fuel_jet_at.z, fuel_jet_radius, way.x, way.y, way.z, fuel_jet_reach, fuel_jet, 0, 0, 0])
	var sources := PackedFloat32Array()
	if emitting:
		sources.append_array([0.0, radius * 0.5, 0.0, radius, fuel, smoke, heat if lit else 0.0, speed])
	for b in _bursts:
		if sources.size() < Gas.SOURCES * 8:
			sources.append_array([b[0].x, b[0].y, b[0].z, b[1], 22.0 * b[2], 10.0 * b[2], 0.9, 1.0 * b[2]])
		b[3] -= dt
	_bursts = _bursts.filter(func(b: Array) -> bool: return b[3] > 0.0)
	_gas.step(p, sources, solids, jets)
	_seen[0].texture_rd_rid = _gas.gas
	var look: ShaderMaterial = _box.material_override
	for v in [["size", size], ["steps", Quality.rays(steps, Quality.now(quality))], ["dense", density], ["glow", glow], ["smoke_tint", smoke_color], ["detail", detail], ["clock", _clock], ["shared_", shared_march],
			["sun", sun[1]], ["sky", sun[2]]]:
		look.set_shader_parameter(v[0], v[1])
	var burning := float(emitting and lit and fuel > 0.0 and heat >= 0.08)
	burning += _flash
	_flash *= exp(-3.0 * dt)
	_lamp.visible = light_energy > 0.0
	_lamp.position = Vector3(0, minf(3.0 * radius, 0.5 * size.y), 0)
	_lamp.omni_range = maxf(4.0 * size.x, 12.0 * radius)
	var flicker := 1.0 + 0.18 * sin(_clock * 11.0) + 0.12 * sin(_clock * 23.7 + 1.3)
	_lamp.light_energy = lerpf(_lamp.light_energy, light_energy * burning * flicker, 0.3)


## How fast the air jet blows at `at`, in the node's space, in m/s: as gas.comp has it, slower as the jet widens.
func blown_at(at: Vector3) -> float:
	if air_jet <= 0.0 or air_jet_toward == Vector3.ZERO:
		return 0.0
	var way := air_jet_toward.normalized()
	var d := at - air_jet_at
	var along := d.dot(way)
	var wide := air_jet_radius + 0.12 * maxf(along, 0.0)
	var near := smoothstep(1.0, 0.5, (d - way * along).length() / wide) * smoothstep(-air_jet_radius, 0.0, along) * smoothstep(air_jet_reach, 0.6 * air_jet_reach, along)
	return near * air_jet * air_jet_radius / wide


## The way to the light, how bright it is, and how bright the shadow is.
func _sun() -> Array:
	if not is_instance_valid(_light) and Engine.get_process_frames() % 30 == 0 or _clock < 0.05:
		var lights := get_tree().root.find_children("*", "DirectionalLight3D", true, false)
		_light = lights[0] if not lights.is_empty() else null
	if is_instance_valid(_light) and _light.is_visible_in_tree():
		var c: Color = _light.light_color * _light.light_energy
		return [_light.global_basis.z, Vector3(c.r, c.g, c.b), Vector3.ONE * 0.25]
	return [Vector3.UP, Vector3.ONE * 0.15, Vector3.ONE * 0.1]
