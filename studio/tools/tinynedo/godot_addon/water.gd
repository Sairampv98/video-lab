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
const WaterMap := preload("res://addons/godot_tinynedo/fast/water_map.gd")
const STARS := preload("res://addons/godot_tinynedo/fast/water_stars.gdshader")
const STAR := preload("res://addons/godot_tinynedo/fast/water_star.gdshader")
const Variants := preload("res://addons/godot_tinynedo/fast/variants.gd")
const MOST_PATCHES := 262144                   # star points: patches of the surface looked at, at most
const OWN_LAYER := 1 << 19                     # with reflections, the water and its stars are on layer 20 only, which their mirror does not see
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
## The water is drawn by a shader compiled for the parts in use (cloud batch 60): light map or the old shafts, stars by search,
## reflections, glitter, each only when on, so the GPU carries no code that does not run. A new set of switches costs one compile.
## Off: one shader that holds every part and reads each switch in every pixel, as before.
@export var compiled_variants := true

@export_group("Light under water")
## The sun that makes the bright lines on the bottom (from the waves of this water). Empty: the first visible
## DirectionalLight3D of the scene. Without a sun, or at energy 0, there are none, and the water looks as before.
@export var sun: DirectionalLight3D
## How strong the bright lines on the bottom are. 0: the bottom as before.
@export_range(0.0, 2.0, 0.01) var caustics := 1.0
## How strong the shafts of sunlight in the water are. 0: none.
@export_range(0.0, 2.0, 0.01) var shafts := 1.0
## The shafts look the light up in a map made once a frame for the whole water, instead of working it out at each place of each
## pixel's ray (cloud batch 55). Off: as before.
@export var shafts_map := true
## The bottom's bright lines read the level evened out over a cell from a map made once a frame, one look where they took four
## (cloud batch 83): the same numbers, since the mean of four looks half a cell apart is bilinear between the edges and middles of the
## cells. Off: four looks, as before.
@export var soft_level_map := true

@export_group("Light on water")
## The glittering path of a low sun (below about 20 degrees) and the long, broken reflections of up to four lamps
## (OmniLight3D and SpotLight3D, the nearest), made of many small flashes. 0: one smooth highlight, as before.
@export_range(0.0, 2.0, 0.01) var glitter := 1.0
## The size of one small wave that flashes, in metres.
@export_range(0.005, 0.2, 0.001) var glint_size := 0.02
## Rays round the brightest flashes. 0: none.
@export_range(0.0, 2.0, 0.01) var stars := 1.0
## The rays are drawn as points, one for each small patch that flashes brightly, instead of every pixel looking for flashes round it
## (cloud batch 55). Off: as before.
@export var star_points := true

@export_group("Reflections")
## The water mirrors the real scene, the shore, figures and fire, more at a flat angle and broken up by the waves (cloud batch 57,
## M3): a second, smaller picture of the scene from below the surface, drawn in every frame. The water and its stars are then on
## layer 20 only. Off: one colour of the sky, as before.
@export var reflect_scene := false
## A mirror (M4): still water shows the scene nearly wholly, at any angle; waves break the picture up. Turns reflect_scene on.
@export var mirror := false
## The size of the mirror's picture, as a part of the screen's width and of its height: 0.5 is a quarter of the pixels.
@export_range(0.25, 1.0, 0.05) var mirror_size := 0.5
## Layers the mirror's picture leaves out, for what is costly to draw again and small in the water (cloud batch 59: a head of
## hair). 0: everything the camera sees.
@export_flags_3d_render var mirror_leave_out := 0
## Draw the mirror's picture in one frame of every so many: 2 does about half the mirror's work, with the scene in the water one
## frame late.
@export_range(1, 4) var mirror_every := 1
## Lamps throw shadows in the mirror's picture too. Off (cloud batch 61): the mirror's picture lights with lamps but leaves out their
## shadows, so that Godot does not draw a lamp's shadow a second time for it. A shadow is drawn again in every frame in which anything
## near the lamp moves; with a campfire beside the pond that was 68 of 247 draw calls of the frame. A film always has them.
## On: as before.
@export var mirror_shadows := false

## The camera the star points and the reflections are worked out for. Empty: the one of this node's viewport, or the first current camera that sees
## this world.
var star_camera: Camera3D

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
var _map: RefCounted                           # the light maps (cloud batch 55)
var _caustic_seen: Texture3DRD
var _level_seen: Texture2DRD
var _soft_seen: Texture2DRD                    # soft_level_map (cloud batch 83)
var _stars: GPUParticles3D
var _stars_off := 0                           # ticks with the star points off
var _mirror_view: SubViewport                  # reflections: the scene from below the surface
var _mirror_cam: Camera3D
var _mirror_from: Environment                  # the environment the mirror's own one was copied from
var _mirror_turn := 0
var _layers_before := 0                       # the water's own layers, while reflections put it on layer 20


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
	for t in [_caustic_seen, _level_seen]:
		if t != null:
			t.texture_rd_rid = RID()
	_caustic_seen = null
	_level_seen = null
	if _map != null:
		_map.free_all()
	_map = null
	if is_instance_valid(_stars):
		_stars.queue_free()
	_stars = null
	if is_instance_valid(_mirror_view):
		_mirror_view.queue_free()
	_mirror_view = null
	_mirror_cam = null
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
	_map = WaterMap.new(_liquid.full, n)
	if _map.error == "":
		_caustic_seen = Texture3DRD.new()
		_caustic_seen.texture_rd_rid = _map.caustic
		_level_seen = Texture2DRD.new()
		_level_seen.texture_rd_rid = _map.level
		look.set_shader_parameter("light_map", _caustic_seen)
		look.set_shader_parameter("level_map", _level_seen)
		_soft_seen = Texture2DRD.new()
		_soft_seen.texture_rd_rid = _map.soft
		look.set_shader_parameter("soft_map", _soft_seen)
	else:
		_map = null
	_box.material_override = look
	add_child(_box, false, Node.INTERNAL_MODE_BACK)


func _physics_process(dt: float) -> void:
	if _liquid == null and why_not == "":
		_start()
	if why_not != "":
		return
	if not is_visible_in_tree() and ProjectSettings.get_setting("tinynedo/hidden_solvers_wait", true):
		return                                     # hidden water waits, as hidden fire does (cloud batch 62)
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
	var points := star_points and _map != null and stars > 0.0 and glitter > 0.0
	look.set_shader_parameter("stars", 0.0 if points else stars)
	var by_map := shafts_map and _map != null and shafts > 0.0 and lit != Color.BLACK
	look.set_shader_parameter("shafts_map", by_map)
	var levels := _map != null and caustics > 0.0 and lit != Color.BLACK       # the bottom's bright lines read the map of levels (cloud batch 63)
	look.set_shader_parameter("level_map_on", levels)
	look.set_shader_parameter("soft_map_on", levels and soft_level_map)
	if by_map or points or levels:
		_map.update(size, look.get_shader_parameter("edge") if look.get_shader_parameter("edge") != null else 0.45, to, by_map, levels and soft_level_map)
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
			var c := l.light_color * l.light_energy * 2.0 * l.light_specular  # as Godot: 1 at the default 0.5; a lamp without a highlight gives no flashes (cloud batch 63)
			at.append(Vector4(q.x, q.y, q.z, 1.0))
			lit_.append(Vector3(c.r, c.g, c.b))
	look.set_shader_parameter("lamps", at.size())
	while at.size() < 4:
		at.append(Vector4.ZERO)
		lit_.append(Vector3.ZERO)
	look.set_shader_parameter("lamp_at", at)
	look.set_shader_parameter("lamp_light", lit_)
	_star_points(points, lit, to, at, lit_)
	_pick_look(look)


## The shader for the switches as they are now set on `look` (cloud batch 60): a compiled variant with only the parts in use, or,
## without `compiled_variants`, the one that holds them all. Called after the switches are set, in _light and in _reflect.
func _pick_look(look: ShaderMaterial) -> void:
	var want: Shader = LOOK
	if compiled_variants:
		var p := func(name_: String, if_unset: Variant) -> Variant:
			var v: Variant = look.get_shader_parameter(name_)
			return if_unset if v == null else v
		var lit: Vector3 = p.call("light", Vector3.ZERO)
		var sunny := lit.x + lit.y + lit.z >= 1e-4                  # as wl_sunlit(): without a sun neither lines nor shafts
		var on := PackedStringArray()
		if sunny and float(p.call("caustics", 1.0)) > 0.0:
			on.append("WL_CAUSTICS")
		if sunny and float(p.call("shafts", 1.0)) > 0.0:
			on.append("WL_SHAFTS")
			on.append("WL_SHAFTS_MAP" if bool(p.call("shafts_map", false)) else "WL_SHAFTS_TRACED")
		if float(p.call("glitter", 1.0)) > 0.0:
			on.append("WL_GLITTER")
			if float(p.call("stars", 1.0)) > 0.0:
				on.append("WL_STAR_SEARCH")
		if float(p.call("reflect", 0.0)) > 0.0:
			on.append("WL_REFLECT")
		want = Variants.of(LOOK, on)
	if look.shader != want:
		look.shader = want
		look.set_shader_parameter("full", _seen)               # the pictures again, in case another shader did not keep them
		if _caustic_seen != null:
			look.set_shader_parameter("light_map", _caustic_seen)
		look.set_shader_parameter("level_map", _level_seen)
		look.set_shader_parameter("soft_map", _soft_seen)
		if is_instance_valid(_mirror_view):
			look.set_shader_parameter("mirror_pic", _mirror_view.get_texture())


## Stars as points (cloud batch 55): one particle for each small patch of the surface, shown when it flashes brightly towards the camera.
func _star_points(on: bool, lit: Color, to: Vector3, at: PackedVector4Array, lit_: PackedVector3Array) -> void:
	if not on:                                 # hidden at once; let go only after two seconds, since a new one takes frames to fill
		_stars_off += 1
		if is_instance_valid(_stars):
			(_stars.process_material as ShaderMaterial).set_shader_parameter("stars", 0.0)
			if _stars_off > 120:
				_stars.queue_free()
				_stars = null
		return
	_stars_off = 0
	var g := glint_size
	var first := Vector2i(floori(-0.5 * size.x / g), floori(-0.5 * size.z / g))
	var across := floori(0.5 * size.x / g) - first.x + 1
	var count := mini(across * (floori(0.5 * size.z / g) - first.y + 1), MOST_PATCHES)
	if _stars == null:
		_stars = GPUParticles3D.new()
		_stars.lifetime = 600.0
		_stars.explosiveness = 1.0
		_stars.fixed_fps = 0                    # worked out in every drawn frame, for the camera of that frame
		_stars.interpolate = false
		_stars.visibility_aabb = AABB(Vector3(-0.5 * size.x, 0.0, -0.5 * size.z), size).grow(1.0)
		var how := ShaderMaterial.new()
		how.shader = STARS
		how.set_shader_parameter("level", _level_seen)
		_stars.process_material = how
		var dot := QuadMesh.new()
		var look := ShaderMaterial.new()
		look.shader = STAR
		look.render_priority = 1               # after the water, which is see-through (it reads the picture) and would cover them
		dot.material = look
		_stars.draw_pass_1 = dot
		_stars.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(_stars, false, Node.INTERNAL_MODE_BACK)
	if _stars.amount != count:
		_stars.amount = count
	var into := global_transform.orthonormalized().affine_inverse()
	var cam := _camera()
	var sunlit := float(lit.r + lit.g + lit.b > 1e-4) * smoothstep(0.02, 0.2, to.y)
	var how: ShaderMaterial = _stars.process_material
	for v in [["size", size], ["cells", Vector3(_liquid.n)], ["glint_size", g], ["across", across], ["first", first],
			["eye", into * cam.global_position if cam != null else Vector3(0, 10, 0)], ["light_to", to], ["light", Vector3(lit.r, lit.g, lit.b)],
			["low", glitter * sunlit * (1.0 - smoothstep(0.25, 0.45, to.y))], ["glitter", glitter], ["stars", stars],
			["lamp_at", Projection(at[0], at[1], at[2], at[3])], ["lamp_light", Projection(Vector4(lit_[0].x, lit_[0].y, lit_[0].z, 0), Vector4(lit_[1].x, lit_[1].y, lit_[1].z, 0), Vector4(lit_[2].x, lit_[2].y, lit_[2].z, 0), Vector4(lit_[3].x, lit_[3].y, lit_[3].z, 0))]]:
		how.set_shader_parameter(v[0], v[1])


func _process(_dt: float) -> void:
	if _box != null and _liquid != null:
		_reflect(_box.material_override)


## Reflections (cloud batch 57): a camera mirrored in the water's mean level draws the scene into a smaller picture; the shader looks
## up each point of the surface in it, moved by the slope of the waves, and mixes it in by Fresnel, or nearly wholly as a mirror.
func _reflect(look: ShaderMaterial) -> void:
	_mirror_now(look)
	_pick_look(look)


func _mirror_now(look: ShaderMaterial) -> void:
	var on := (reflect_scene or mirror) and is_visible_in_tree()
	var cam := _camera() if on else null
	if on and _box.layers != OWN_LAYER:
		_layers_before = _box.layers
		_box.layers = OWN_LAYER
	elif not on and _box.layers == OWN_LAYER and _layers_before != 0:
		_box.layers = _layers_before
	if is_instance_valid(_stars):
		_stars.layers = _box.layers
	if cam == null:
		look.set_shader_parameter("reflect", 0.0)
		if is_instance_valid(_mirror_view):
			_mirror_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
		return
	var screen := Vector2(cam.get_viewport().get_visible_rect().size)
	var want := Vector2i((screen * mirror_size).round()).max(Vector2i(16, 16))
	if _mirror_view == null:
		_mirror_view = SubViewport.new()
		_mirror_view.use_hdr_2d = true                         # linear light, as the screen the water reads, not a tone-mapped picture
		_mirror_cam = Camera3D.new()
		_mirror_view.add_child(_mirror_cam)
		add_child(_mirror_view, false, Node.INTERNAL_MODE_BACK)
		look.set_shader_parameter("mirror_pic", _mirror_view.get_texture())
	_mirror_turn += 1
	if mirror_every > 1:
		_mirror_view.render_target_update_mode = SubViewport.UPDATE_ONCE if _mirror_turn % mirror_every == 0 else SubViewport.UPDATE_DISABLED
		if _mirror_turn % mirror_every != 0:
			look.set_shader_parameter("reflect", 1.0)
			return
	else:
		_mirror_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	if _mirror_view.size != want:
		_mirror_view.size = want
	var atlas := 2048 if mirror_shadows or OS.has_feature("movie") else 0      # 2048: Godot's own for a SubViewport
	if _mirror_view.positional_shadow_atlas_size != atlas:
		_mirror_view.positional_shadow_atlas_size = atlas
	var level := global_position.y + global_basis.y.y * size.y * (fill_to - fill_from).abs().x * (fill_to - fill_from).abs().y * (fill_to - fill_from).abs().z
	var t := cam.global_transform
	var flip := func(v: Vector3) -> Vector3: return Vector3(v.x, -v.y, v.z)
	var at := t.origin
	at.y = 2.0 * level - at.y
	_mirror_cam.fov = minf(cam.fov * 1.25, 120.0)                # a little wider: the waves and the near corners look beyond the screen's edge
	_mirror_cam.near = cam.near
	_mirror_cam.far = cam.far
	_mirror_cam.cull_mask = cam.cull_mask & ~OWN_LAYER & ~mirror_leave_out
	var sky_look: Environment = cam.environment if cam.environment != null else get_world_3d().environment
	if sky_look != _mirror_from:                                # the same sky and light, but not tone-mapped twice
		_mirror_from = sky_look
		_mirror_cam.environment = null
		if sky_look != null:
			_mirror_cam.environment = sky_look.duplicate()
			_mirror_cam.environment.tonemap_mode = Environment.TONE_MAPPER_LINEAR
			_mirror_cam.environment.tonemap_exposure = 1.0
			_mirror_cam.environment.tonemap_white = 1.0
			_mirror_cam.environment.glow_enabled = false
	_mirror_cam.current = true
	_mirror_cam.global_transform = Transform3D(Basis.looking_at(flip.call(-t.basis.z), flip.call(t.basis.y)), at)
	var vp: Projection = _mirror_cam.get_camera_projection() * Projection(_mirror_cam.get_camera_transform().affine_inverse())
	look.set_shader_parameter("mirror_vp", vp)
	look.set_shader_parameter("reflect", 1.0)
	look.set_shader_parameter("mirror_", 1.0 if mirror else 0.0)


func _camera() -> Camera3D:
	if is_instance_valid(star_camera):
		return star_camera
	var cam := get_viewport().get_camera_3d()
	if cam != null:
		return cam
	for c in get_tree().root.find_children("*", "Camera3D", true, false):
		if (c as Camera3D).current and c != _mirror_cam and (c as Camera3D).get_world_3d() == get_world_3d():
			return c
	return null


func _find_lamps() -> void:
	var all: Array[Light3D] = []
	for n in get_tree().root.find_children("*", "Light3D", true, false):
		if (n is OmniLight3D or n is SpotLight3D) and (n as Light3D).is_visible_in_tree() and (n as Light3D).light_specular > 0.0:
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
