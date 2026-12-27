extends RefCounted
## Smooth metal and glass from what Godot has (cloud batch 58, M1, M2):
##   ball.material_override = Shine.metal(Color.SILVER)
##   pane.material_override = Shine.glass()
##   Shine.room(self, Vector3(0, 1, 0), Vector3(7, 3.4, 6), [fire], [ball, pane])
## room() adds a reflection probe for the room that is drawn once, when the fires have lit the room, and whose strength then follows the
## fires' light, so the room in the metal and the glass flickers with the fire without drawing the room six times every frame. Give it
## the shiny nodes: only they then read the probe (layer 19), which costs nothing the drift shows instead of 20 ms at 960x540 on
## lavapipe. The flame itself shows in both as the fire's highlight lamps (FastFire3D `campfire`); SSR is left off, since in a ball it
## shows nothing and costs more than the probe.
const GLASS := preload("fast/glass.gdshader")
const SHINY_LAYER := 1 << 18                     # layer 19: what takes the room's reflection, when room() is given the shiny nodes


static func metal(c: Color, rough := 0.15) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.metallic = 1.0
	m.roughness = rough
	return m


static func glass(rough := 0.03, dim := 0.08) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = GLASS
	m.set_shader_parameter("dim", dim)
	m.set_shader_parameter("rough", rough)
	return m


static func room(parent: Node, at: Vector3, size: Vector3, fires := [], shiny := []) -> ReflectionProbe:
	var probe := Room.new()
	probe.size = size
	probe.position = at
	probe.fires = fires
	if not shiny.is_empty():                      # only these take the room's reflection; the rest skip reading it
		probe.reflection_mask = SHINY_LAYER
		for n in shiny:
			(n as VisualInstance3D).layers |= SHINY_LAYER
	parent.add_child(probe)
	return probe


## A reflection probe drawn once the fires have burned for `settle` frames, and again on redraw(); its strength follows the fires.
class Room extends ReflectionProbe:
	var fires := []
	var settle := 30
	var follow := true                           # the strength follows the fires' light
	var _age := 0
	var _lit_at := 0.0                           # the fires' light when it was drawn

	func _init() -> void:
		box_projection = true
		interior = true
		update_mode = ReflectionProbe.UPDATE_ONCE

	## Draw the room again, as after a big change in it.
	func redraw() -> void:
		_age = 0

	func _light() -> float:
		var sum := 0.0
		for f in fires:
			if is_instance_valid(f) and f._lamp != null:
				sum += f._lamp.light_energy
		return sum

	func _process(_dt: float) -> void:
		_age += 1
		if _age == settle:
			update_mode = ReflectionProbe.UPDATE_ALWAYS          # one frame, then once again
			_lit_at = _light()
		elif _age == settle + 1:
			update_mode = ReflectionProbe.UPDATE_ONCE
		if follow and _lit_at > 0.0:
			intensity = clampf(_light() / _lit_at, 0.25, 3.0)
