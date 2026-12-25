class_name FastOutfit3D
extends Node
## Dresses a character whose painted clothes come with light sheets of cloth, as studio/tools/garment_sheet.py of video-lab makes them:
## add it as a child of the imported character. Every skinned mesh called "sheet_NAME" becomes a FastSoftBody3D on the same skeleton, in the
## colours of the paint, and the painted "clothes_NAME" is hidden. The red of the sheet's vertex colour says how far a point may swing.
##
## A "clothes_NAME" without a sheet, a belt or a boot, stays the solid piece it is. It goes on and off like the others.
##
## take_off() and put_on() work while the game runs. The file and its materials stay as they are.

const Soft := preload("soft_body.gd")
const Driver := preload("fast/driver.gd")

## How far the freest point may go from its place on the skin, in metres. 0: anywhere.
@export_range(0.0, 2.0, 0.01, "or_greater") var max_distance := 0.3
## What the cloth weighs, in kg/m²: 0.1 silk, 0.2 cotton, 0.4 jeans, 0.9 leather.
@export_range(0.02, 5.0, 0.01, "or_greater") var weight := 0.2
## How easily it folds: 0 is cardboard, 0.02 cotton, 1 silk.
@export_range(0.0, 1.0, 0.001, "or_greater") var bend_give := 0.02
## How fast the air goes, in m/s, besides the wind of Area3D nodes, and how uneven it is.
@export var wind := Vector3.ZERO
@export_range(0.0, 1.0, 0.01) var gusts := 0.0
## See FastSoftBody3D.
@export_range(0.0, 50.0, 0.1, "or_greater") var pull_limit := 0.0

## All garments are on the character.
signal dressed

var error := ""                                # why there are no clothes, or ""

var _pieces := {}                              # name: [the cloth or null, the sheet or null, the painted garment or null, were they visible]


func _ready() -> void:
	_dress.call_deferred()


func _exit_tree() -> void:
	for k: String in _pieces:
		var one: Array = _pieces[k]
		if is_instance_valid(one[0]):
			one[0].queue_free()
		if is_instance_valid(one[1]):
			one[1].visible = one[3]
		if is_instance_valid(one[2]):
			one[2].visible = one[4]
			one[2].remove_meta(Driver.OVER)
	_pieces.clear()


## The names of all garments, also of those that are taken off: "skirt" for "sheet_skirt".
func garments() -> PackedStringArray:
	return PackedStringArray(_pieces.keys())


## The cloth of a garment, for settings of its own, or null: a solid piece has none.
func cloth(garment: String) -> SoftBody3D:
	return _pieces[garment][0] if _pieces.has(garment) else null


func is_on(garment: String) -> bool:
	if not _pieces.has(garment):
		return false
	return _pieces[garment][0].is_inside_tree() if _pieces[garment][0] != null else _pieces[garment][2].visible


## Shows what is under it. It costs nothing while it is off.
func take_off(garment: String) -> void:
	if is_on(garment) and _pieces[garment][0] == null:
		_pieces[garment][2].visible = false
	elif is_on(garment):
		_pieces[garment][0].get_parent().remove_child(_pieces[garment][0])


func put_on(garment: String) -> void:
	if not _pieces.has(garment) or is_on(garment):
		return
	if _pieces[garment][0] == null:
		_pieces[garment][2].visible = true
	else:
		_pieces[garment][1].get_parent().add_child(_pieces[garment][0])


func _dress() -> void:
	if not is_inside_tree() or not _pieces.is_empty():
		return
	var all := get_parent().find_children("*", "MeshInstance3D", true, false)
	for m: MeshInstance3D in all:
		if not String(m.name).begins_with("sheet_") or m is SoftBody3D or m.mesh == null or not m.get_node_or_null(m.skeleton) is Skeleton3D:
			continue
		var garment := String(m.name).trim_prefix("sheet_")
		var painted: MeshInstance3D = null
		for p: MeshInstance3D in all:
			if String(p.name) == "clothes_" + garment or garment == "clothes" and String(p.name) == "clothes":
				painted = p
		_pieces[garment] = [_cloth(m), m, painted, m.visible, painted != null and painted.visible]
	if not _pieces.is_empty():
		for p: MeshInstance3D in all:
			var solid := String(p.name).trim_prefix("clothes_")
			if String(p.name).begins_with("clothes_") and not _pieces.has(solid) and p.mesh != null and not p is SoftBody3D:
				_pieces[solid] = [null, null, p, false, p.visible]
	if _pieces.is_empty():
		error = "no skinned mesh under %s is called sheet_ and a name" % get_parent().name
		push_warning("%s: %s" % [name, error])
		return
	for k: String in _pieces:                  # all are hidden before the first is worn: it lies on what is visible
		if _pieces[k][1] != null:
			_pieces[k][1].visible = false
		if _pieces[k][2] != null:
			_pieces[k][2].visible = false
			_pieces[k][2].set_meta(Driver.OVER, true)
	for k: String in _pieces:
		put_on(k)
		if _pieces[k][0] == null:
			continue
		var it: SoftBody3D = _pieces[k][0]
		it.skeleton = it.get_path_to(_pieces[k][1].get_node(_pieces[k][1].skeleton))
	dressed.emit()


func _cloth(sheet: MeshInstance3D) -> SoftBody3D:
	var it: SoftBody3D = Soft.new()
	it.name = "cloth_" + String(sheet.name).trim_prefix("sheet_")
	it.mesh = sheet.mesh
	it.skin = sheet.skin
	it.transform = sheet.transform
	it.layers = sheet.layers
	it.max_distance = max_distance
	it.bend_give = bend_give
	it.wind = wind
	it.gusts = gusts
	it.pull_limit = pull_limit
	it.thickness = 0.003                       # the sheet lies a few millimetres off the skin
	it.total_mass = maxf(weight * _area(sheet.mesh), 0.001)
	var was := sheet.get_active_material(0)
	if was is BaseMaterial3D:                  # Godot's import takes the vertex colour for paint, here it says what is free
		var m: BaseMaterial3D = was.duplicate()
		m.vertex_color_use_as_albedo = false
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
		it.material_override = m
	return it


static func _area(mesh: Mesh) -> float:
	var sum := 0.0
	var f := mesh.get_faces()
	for i in range(0, f.size(), 3):
		sum += 0.5 * (f[i + 1] - f[i]).cross(f[i + 2] - f[i]).length()
	return sum
