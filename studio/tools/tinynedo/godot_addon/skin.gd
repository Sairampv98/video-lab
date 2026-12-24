class_name FastSkin3D
extends Node
## Light in the skin, set up so that it works: add it as a child of the character's MeshInstance3D. Shadows get soft, reddish edges,
## and with a light behind it thin skin glows red: fingers, ears, the nose. It is Godot's own subsurface scattering with settings that fit a body in
## metres; the materials in the file stay as they are.
##
## Forward+ only, and the light needs shadows, because the shadow map tells how thick the skin is. The sun and OmniLight3D shine through, a SpotLight3D does not.

const DEFAULT_BIAS := 0.05                     # Godot's own for every light, more than a finger is thick

## How far light spreads under the surface. It blurs what is painted on the skin a little, so more is not better.
@export_range(0.05, 1.0, 0.01) var softness := 0.3: set = _set_softness
## How thick skin can be and still glow a little, in metres. Fingers of a grown-up are 0.015 to 0.02.
@export_range(0.0, 0.2, 0.001, "suffix:m") var glow := 0.033: set = _set_glow
## How bright it glows.
@export_range(0.0, 4.0, 0.05) var glow_energy := 1.0: set = _set_energy
## Only these surfaces of the mesh, for example without the eyes or the clothes. Empty: all.
@export var surfaces: PackedInt32Array = []
## White where there is skin, black where there is none, in the UVs of the mesh: for a character that is painted in one piece.
@export var mask: Texture2D
## Lights that still have Godot's own transmittance bias, which is too much for a finger, get one that fits.
@export var fit_lights := true

var error := ""                                # why there is no light in the skin, or ""

var _before := {}                              # surface: the override it had
var _made: Array[BaseMaterial3D] = []


func _enter_tree() -> void:
	if fit_lights:
		get_tree().node_added.connect(_fit)


func _exit_tree() -> void:
	if get_tree().node_added.is_connected(_fit):
		get_tree().node_added.disconnect(_fit)
	var body := get_parent() as MeshInstance3D
	if body != null:
		for k: int in _before:
			if body.get_surface_override_material(k) in _made:
				body.set_surface_override_material(k, _before[k])
	_before.clear()
	_made.clear()


func _ready() -> void:
	var body := get_parent() as MeshInstance3D
	if body == null or body.mesh == null:
		error = "it has to be a child of a MeshInstance3D with a mesh"
	elif RenderingServer.get_current_rendering_method() != "forward_plus":
		error = "Godot has light in the skin in the Forward+ renderer only"
	if error != "":
		push_warning("%s: %s" % [name, error])
		return
	for k in body.mesh.get_surface_count():
		if not surfaces.is_empty() and k not in surfaces:
			continue
		var was := body.get_active_material(k)
		if was != null and not was is BaseMaterial3D:
			error = "surface %d has a shader of its own, which this cannot change" % k
			push_warning("%s: %s" % [name, error])
			continue
		var m: BaseMaterial3D = was.duplicate() if was != null else StandardMaterial3D.new()
		m.subsurf_scatter_enabled = true
		m.subsurf_scatter_skin_mode = true
		m.subsurf_scatter_transmittance_enabled = true
		if mask != null:
			m.subsurf_scatter_texture = mask
			m.subsurf_scatter_transmittance_texture = mask
		_before[k] = body.get_surface_override_material(k)
		_made.append(m)
		body.set_surface_override_material(k, m)
	_set_softness(softness)
	_set_glow(glow)
	if fit_lights:
		for l in get_tree().root.find_children("*", "Light3D", true, false):
			_fit(l)


func _fit(node: Node) -> void:
	if node is Light3D and is_equal_approx(node.shadow_transmittance_bias, DEFAULT_BIAS):
		node.shadow_transmittance_bias = 0.002


func _set_softness(to: float) -> void:
	softness = maxf(to, 0.05)
	for m in _made:
		m.subsurf_scatter_strength = softness
	_set_energy(glow_energy)


func _set_energy(to: float) -> void:
	glow_energy = to
	for m in _made:                            # Godot multiplies the glow with the softness; that is taken out again
		m.subsurf_scatter_transmittance_color = Color(1, 1, 1, 0.5 * to / softness)


func _set_glow(to: float) -> void:
	glow = to
	for m in _made:
		m.subsurf_scatter_transmittance_enabled = to > 0.0
		m.subsurf_scatter_transmittance_depth = 3.0 * to       # Godot's skin has gone dark at a third of its depth
