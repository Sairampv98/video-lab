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
const LOGS := preload("res://addons/godot_tinynedo/fast/logs.gdshader")
const EMBERS := preload("res://addons/godot_tinynedo/fast/embers.gdshader")
const Variants := preload("res://addons/godot_tinynedo/fast/variants.gd")
static var _hazy: Shader                       # LOOK with HAZE defined: only a fire with haze makes Godot copy the picture
const SHADOW_STILL := 0.2                      # campfire: how far, in radii, the glow moves before the shadow is drawn again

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
## A campfire: six tongues that breathe each on its own, a white-yellow core and deep red tips with a frayed edge, a lamp whose
## strength, place and colour come from the heat in the grid and that throws shadows, and a highlight in shiny things as tall as the
## flame (cloud batch 52). Off: one round source and one flickering lamp, as before.
@export var campfire := false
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
## picture (cloud batch 51). Off: every pixel looks at every place, as before 2026-12-27. Left out while the viewport draws smaller
## and scales up (see shares()).
@export var shared_march := true
## The flame is drawn by a shader compiled for the parts in use (cloud batch 60): one of the two marches, the campfire's or the
## plain colours, body, blur and haze only when on, so the GPU carries no code that does not run. A new set costs one compile.
## Off: one shader that holds every part and reads each switch in every pixel, as before.
@export var compiled_variants := true
## Heat haze: what is behind the flame and the hot air over it is bent by the heat along the line of sight, a wobble that rises
## with the gas (cloud batch 53, F4). Godot copies the picture for it once a frame. Off below quality 0.5.
@export var heat_haze := false
## Glowing soot hides what is behind it, so the flame has a body and bright thin sheets instead of glowing glass (F7).
@export var glowing_body := false
## Motion blur along the gas's speed: each pixel sees its own moment while the shutter is open, half a frame; the 2x2 blocks of
## `shared_march` share four moments (F8). Off below quality 1.
@export var motion_blur := false
## Embers: glowing bits born where the foot of the flame is hot, carried up by the gas, cooling until they go out (cloud batch 54).
## How many there may be at once, at quality 1; 0: none.
@export_range(0, 4000, 10) var embers := 0
## Lights what is around it. 0: no light.
@export_range(0.0, 20.0, 0.1) var light_energy := 2.0
## Cloud batch 83, a saving that can be seen, so off: the campfire's shadow lamp has a hard-edged filtered shadow (light_size 0)
## instead of the soft one that grows with the distance from what casts it, which costs on every pixel the lamp lights.
@export var hard_shadow := false
## Cloud batch 83, a saving that can be seen, so 4: how many of the campfire's four highlight lamps (the layers that glow most)
## are lit. Each lamp lights every pixel in its reach, 6 m round a campfire, which is the whole scene of `all`. Fewer lamps share the
## light of the others, so the scene is as bright; the highlight in shiny things gets shorter. 0: the main lamp takes it all.
@export_range(0, 4) var highlight_lamps := 4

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
var _mean_glow := 0.0                          # campfire: the glow of the last seconds, which the lamp's strength is measured against
var _glows: Array[OmniLight3D] = []            # campfire: the lamps of the tall highlight
var _shown_glows := 4                          # how many of them highlight_lamps last showed
var _highlight_reach := 1.0                    # campfire: how far the highlight lamps reach, against the main one (0.35 tried: black shadows, 3 % saved)
var _logs: ShaderMaterial                      # logs_look(), when asked for
var _log_heat := 0.0                           # how hot the logs are: follows the fire's heat slowly
var _sparks: GPUParticles3D                    # the embers
var _lamp_at := Vector3.INF                    # campfire: the middle of the glow, evened out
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
	for n in [_box, _lamp, _sparks]:
		if is_instance_valid(n):
			n.queue_free()
	_box = null
	_sparks = null
	_glows.clear()
	_lamp = null


func _start() -> void:
	var h := size.y / Quality.cells(cells, Quality.now(quality))
	_gas = Gas.new(Vector3i((size / h).round()).max(Vector3i.ONE * 8))
	why_not = _gas.error
	if why_not != "":
		push_warning("FastFire3D: " + why_not)
		return
	for k in 3:
		_seen.append(Texture3DRD.new())
	_seen[1].texture_rd_rid = _gas.shade
	_seen[2].texture_rd_rid = _gas.vel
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
	look.set_shader_parameter("speed", _seen[2])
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
	if emitting and campfire:
		for k in 6:                                # separate tongues, each with its own breath (the prototype of 2026-12-27)
			var turn := k * TAU / 6.0 + 0.5 * sin(_clock * 0.7 + k * 2.1)
			var out := radius * (0.75 if k % 2 == 0 else 0.4)
			var breath := maxf(0.0, 0.55 + 0.45 * sin(_clock * (4.0 + 1.3 * k) + k * 1.9) + 0.3 * sin(_clock * (9.0 + k)))
			sources.append_array([cos(turn) * out, radius * 0.3, sin(turn) * out, radius * 0.42, fuel * 2.2 * breath, smoke, heat * (0.6 + 0.4 * breath) if lit else 0.0, speed * (0.6 + breath)])
	elif emitting:
		sources.append_array([0.0, radius * 0.5, 0.0, radius, fuel, smoke, heat if lit else 0.0, speed])
	for b in _bursts:
		if sources.size() < Gas.SOURCES * 8:
			sources.append_array([b[0].x, b[0].y, b[0].z, b[1], 22.0 * b[2], 10.0 * b[2], 0.9, 1.0 * b[2]])
		b[3] -= dt
	_bursts = _bursts.filter(func(b: Array) -> bool: return b[3] > 0.0)
	_gas.step(p, sources, solids, jets)
	_seen[0].texture_rd_rid = _gas.gas
	var look: ShaderMaterial = _box.material_override
	var q := Quality.now(quality)
	var blur := motion_blur and q >= 1.0
	for v in [["size", size], ["steps", Quality.rays(steps, q)], ["body_", glowing_body], ["blur_", blur], ["shutter", 0.5 * minf(get_process_delta_time(), 2.0 / rate) if blur else 0.0], ["dense", density], ["glow", glow], ["smoke_tint", smoke_color], ["detail", detail], ["clock", _clock], ["shared_", shares()], ["campfire", campfire],
			["sun", sun[1]], ["sky", sun[2]]]:
		look.set_shader_parameter(v[0], v[1])
	_pick_look(look, heat_haze and q >= 0.5)
	var burning := float(emitting and lit and fuel > 0.0 and heat >= 0.08)
	_burn_logs(dt, burning)
	_embers(q, burning > 0.0)
	burning += _flash
	_flash *= exp(-3.0 * dt)
	_lamp.visible = light_energy > 0.0
	var reach := maxf(4.0 * size.x, 12.0 * radius)
	if _lamp.omni_range != reach:              # only when it changes: a new range draws the shadow again (cloud batch 52)
		_lamp.omni_range = reach
	_gas.glows = campfire
	if campfire:
		_light_from_heat(dt)
		return
	if not _glows.is_empty():                     # the campfire was switched off: the lamp as it was, one, without shadow
		for l in _glows:
			l.queue_free()
		_glows.clear()
		_lamp.shadow_enabled = false
		_lamp.light_size = 0.0
		_lamp.light_specular = 0.5
		_lamp.light_color = Color(1.0, 0.55, 0.2)
		_lamp_at = Vector3.INF
	_lamp.position = Vector3(0, minf(3.0 * radius, 0.5 * size.y), 0)
	var flicker := 1.0 + 0.18 * sin(_clock * 11.0) + 0.12 * sin(_clock * 23.7 + 1.3)
	_lamp.light_energy = lerpf(_lamp.light_energy, light_energy * burning * flicker, 0.3)


## Whether the flame is drawn with `shared_march` now: not while the viewport draws smaller and scales up (FastQuality.half_size, or
## Godot's own 3D scaling), because the 2x2 blocks are then 4x4 pixels of the screen and the scale-up draws them out into stripes
## (cloud batch 63). Every pixel then marches on its own: at half size that costs less than the shared way at full size.
func shares() -> bool:
	return shared_march and (not is_inside_tree() or get_viewport().scaling_3d_scale >= 0.99)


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


## Campfire (cloud batch 52): the lamp from the heat in the grid, as gas.gd read it back a step or two ago, without waiting for the GPU.
## Its strength follows the glow against the glow of the last seconds, it stands in the middle of the glow, and its colour goes from deep
## red to white-yellow with how hot the glowing gas is. Four more lamps stand in the four layers that glow most: a highlight in shiny
## things as tall as the flame, while the main lamp gives the shadows and no highlight of its own.
func _light_from_heat(dt: float) -> void:
	if _lamp.light_size != (0.0 if hard_shadow else 0.15):
		_lamp.light_size = 0.0 if hard_shadow else 0.15
	if _glows.is_empty():
		_lamp.shadow_enabled = true
		_lamp.light_specular = 0.0
		for k in 4:
			var l := OmniLight3D.new()
			l.light_size = 0.12
			l.light_specular = 1.5
			l.shadow_enabled = false
			_lamp.add_child(l)
			_glows.append(l)
	var g: PackedFloat32Array = _gas.glow
	var all := 0.0
	var at := Vector3.ZERO
	var hot := 0.0
	if g.size() == 40:
		for layer in 8:
			all += g[layer * 5]
			at += Vector3(g[layer * 5 + 1], g[layer * 5 + 2], g[layer * 5 + 3]) * g[layer * 5]
			hot += g[layer * 5 + 4] * g[layer * 5]
	if all <= 0.0:
		_mean_glow *= exp(-dt)
		_lamp.light_energy = lerpf(_lamp.light_energy, light_energy * _flash, 0.3)
		for l in _glows:
			l.light_energy = 0.0
		return
	at /= all
	hot /= all
	_mean_glow = all if _mean_glow <= 0.0 else lerpf(_mean_glow, all, 1.0 - exp(-dt / 2.0))
	var strength := clampf(all / maxf(_mean_glow, 1e-6), 0.0, 2.0) + _flash
	var warm := clampf((hot - 0.3) / 0.7, 0.0, 1.0)         # 0.3: deep red, 1.0 and hotter: white-yellow
	var colour := Color(1.0, 0.32, 0.08).lerp(Color(1.0, 0.78, 0.45), warm)
	_lamp.light_color = colour
	# The lamp with the shadow stands still until the middle of the glow has moved away by a fifth of the radius: Godot draws a
	# shadow again only when its lamp moves, so most frames cost no shadow at all. The four lamps without shadow follow the glow at once.
	_lamp_at = at if _lamp_at == Vector3.INF else _lamp_at.lerp(at, 1.0 - exp(-dt / 0.3))
	if _lamp.position.distance_to(_lamp_at) > SHADOW_STILL * radius:
		_lamp.position = _lamp_at
	var order := range(8)
	order.sort_custom(func(a: int, b: int) -> bool: return g[a * 5] > g[b * 5])
	var four := 0.0                                         # highlight_lamps (cloud batch 83): the light of the four, shared by those that are lit
	var lit := 0.0
	for k in 4:
		four += g[order[k] * 5]
		lit += g[order[k] * 5] if k < highlight_lamps else 0.0
	if highlight_lamps != _shown_glows:
		_shown_glows = highlight_lamps
		for k in 4:
			_glows[k].visible = k < highlight_lamps
	_lamp.light_energy = lerpf(_lamp.light_energy, light_energy * strength * (1.0 + (0.5 * four / all if highlight_lamps == 0 else 0.0)), 0.5)
	for k in highlight_lamps:
		var layer: int = order[k]
		var l := _glows[k]
		l.light_color = colour
		if l.omni_range != _lamp.omni_range * _highlight_reach:
			l.omni_range = _lamp.omni_range * _highlight_reach
		l.position = Vector3(g[layer * 5 + 1], g[layer * 5 + 2], g[layer * 5 + 3]) - _lamp.position    # the lamps are children of the main one
		l.light_energy = 0.5 * light_energy * strength * g[layer * 5] / all * four / maxf(lit, 1e-6)


## A material for the logs of this fire (cloud batch 54): bark that chars towards the flame and cracks that glow with its heat, which
## they take on and give up slowly. Give it to the log meshes; the fire keeps it up to date.
func logs_look() -> ShaderMaterial:
	if _logs == null:
		_logs = ShaderMaterial.new()
		_logs.shader = LOGS
	return _logs


func _burn_logs(dt: float, burning: float) -> void:
	if _logs == null:
		return
	var to := clampf(heat, 0.0, 1.0) * burning
	_log_heat = lerpf(_log_heat, to, 1.0 - exp(-dt / (1.5 if to > _log_heat else 6.0)))   # quick to glow, slow to go dark
	_logs.set_shader_parameter("heat", _log_heat)
	_logs.set_shader_parameter("fire_at", global_position)
	_logs.set_shader_parameter("reach", maxf(1.6 * radius, 0.3))
	_logs.set_shader_parameter("clock", _clock)


func _embers(q: float, alive: bool) -> void:
	var count := roundi(embers * clampf(q, 0.25, 2.0))
	if count <= 0:
		if is_instance_valid(_sparks):
			_sparks.queue_free()
		_sparks = null
		return
	if _sparks == null:
		_sparks = GPUParticles3D.new()
		_sparks.lifetime = 4.0                 # in the world: a carried fire leaves its embers behind
		_sparks.visibility_aabb = AABB(Vector3(-0.5 * size.x, 0.0, -0.5 * size.z), size).grow(2.0)
		var how := ShaderMaterial.new()
		how.shader = EMBERS
		how.set_shader_parameter("gas", _seen[0])
		how.set_shader_parameter("speed", _seen[2])
		_sparks.process_material = how
		var dot := QuadMesh.new()
		dot.size = Vector2(0.012, 0.012)
		var look := StandardMaterial3D.new()
		look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		look.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
		look.vertex_color_use_as_albedo = true
		look.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		dot.material = look
		_sparks.draw_pass_1 = dot
		_sparks.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(_sparks, false, Node.INTERNAL_MODE_BACK)
	if _sparks.amount != count:
		_sparks.amount = count
	var how: ShaderMaterial = _sparks.process_material
	how.set_shader_parameter("size", size)
	how.set_shader_parameter("radius", radius)
	how.set_shader_parameter("alive", alive)


## The shader for the switches as they are now set on `look` (cloud batch 60), with or without heat haze: a compiled variant with
## only the parts in use, or, without `compiled_variants`, the one that holds them all.
func _pick_look(look: ShaderMaterial, haze: bool) -> void:
	var want: Shader = hazy_look() if haze else LOOK
	if compiled_variants:
		var on := PackedStringArray()
		on.append("GAS_SHARED" if look.get_shader_parameter("shared_") != false else "GAS_SINGLE")
		on.append("GAS_CAMPFIRE" if look.get_shader_parameter("campfire") == true else "GAS_PLAIN")
		if look.get_shader_parameter("body_") == true:
			on.append("GAS_BODY")
		if look.get_shader_parameter("blur_") == true:
			on.append("GAS_BLUR")
		if haze:
			on.append("HAZE")
		want = Variants.of(LOOK, on)
	if look.shader != want:
		look.shader = want
		for k in 3:
			look.set_shader_parameter(["gas", "shade", "speed"][k], _seen[k])


## The look of the gas with heat haze, every other part switched by its uniform: gas.gdshader with HAZE defined. Made once, when a
## fire first wants it.
static func hazy_look() -> Shader:
	if _hazy == null:
		_hazy = Shader.new()
		_hazy.code = LOOK.code.replace("shader_type spatial;", "shader_type spatial;\n#define HAZE")
	return _hazy


## The way to the light, how bright it is, and how bright the shadow is.
func _sun() -> Array:
	if not is_instance_valid(_light) and Engine.get_process_frames() % 30 == 0 or _clock < 0.05:
		var lights := get_tree().root.find_children("*", "DirectionalLight3D", true, false)
		_light = lights[0] if not lights.is_empty() else null
	if is_instance_valid(_light) and _light.is_visible_in_tree():
		var c: Color = _light.light_color * _light.light_energy
		return [_light.global_basis.z, Vector3(c.r, c.g, c.b), Vector3.ONE * 0.25]
	return [Vector3.UP, Vector3.ONE * 0.15, Vector3.ONE * 0.1]
