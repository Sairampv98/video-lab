extends Node
## Moves a character's face from the shot's own data, after its clips: the jaw follows the voice's word times and the
## eyes blink at set times. Made by build_scene.gd for a character whose model has face joints (tools/bones.py).
## shot_driver.gd sets `shot_time` on every frame, after the AnimationTree has posed the skeleton, so these poses win.
## Data (meta "face"): {"jaw": {"bone", "open_deg"}, "eyes": [{"bone", "closed_scale"}], "mouth": [[t, 0..1], ...],
## "blinks": [t, ...], "shapes": {"blink": [names], "jaw": name}}. Shapes are found by name on every mesh of the skeleton (lips, teeth and tongue move together). Everything is a pure function of the shot time, so any frame renders the same on its own.

@export var skeleton_path: NodePath
var shot_time := 0.0:
	set(v):
		shot_time = v
		_apply(v)

var _sk: Skeleton3D
var _face: Dictionary
var _jaw := -1
var _jaw_rest := Quaternion.IDENTITY
var _jaw_axis := Vector3(0, 0, 1)
var _eyes: Array = []
var _lids: Array = []      # [mesh, number of the shape]
var _lips: Array = []
const WIDE := 0.45         # how much of jawOpen, the widest a mouth goes, a loud syllable uses


func _ready() -> void:
	add_to_group("shot_time")
	_sk = get_node_or_null(skeleton_path) as Skeleton3D
	_face = get_meta("face", {})
	if _sk == null:
		return
	var j = _face.get("jaw")          # null when the face has no jaw joint
	if j is Dictionary and j.has("bone"):
		_jaw = _sk.find_bone(String(j["bone"]))
		if _jaw >= 0:
			_jaw_rest = _sk.get_bone_rest(_jaw).basis.get_rotation_quaternion()
			# the character's side axis in the jaw's own frame (a jaw added in Blender may have its own rotation)
			_jaw_axis = (_sk.get_bone_global_rest(_jaw).basis.orthonormalized().inverse() * Vector3(0, 0, 1)).normalized()
	for e in _list("eyes"):
		var b := _sk.find_bone(String(e["bone"]))
		if b >= 0:
			_eyes.append([b, float(e.get("closed_scale", 0.12))])
	var shapes = _face.get("shapes")
	if not shapes is Dictionary:
		return
	for m in _sk.find_children("*", "MeshInstance3D", true, false):
		var mi := m as MeshInstance3D
		if not mi.mesh is ArrayMesh:
			continue
		for nm in shapes.get("blink", []):
			if mi.find_blend_shape_by_name(StringName(nm)) >= 0:
				_lids.append([mi, mi.find_blend_shape_by_name(StringName(nm))])
		if String(shapes.get("jaw", "")) != "" and mi.find_blend_shape_by_name(StringName(shapes["jaw"])) >= 0:
			_lips.append([mi, mi.find_blend_shape_by_name(StringName(shapes["jaw"]))])


func _list(what: String) -> Array:
	var x = _face.get(what)
	return x if x is Array else []


func _value(keys: Array, t: float) -> float:
	if keys.is_empty() or t <= float(keys[0][0]):
		return 0.0 if keys.is_empty() else float(keys[0][1])
	for i in range(1, keys.size()):
		if t <= float(keys[i][0]):
			var a: Array = keys[i - 1]
			var b: Array = keys[i]
			var u := (t - float(a[0])) / maxf(1e-6, float(b[0]) - float(a[0]))
			u = u * u * (3.0 - 2.0 * u)
			return lerpf(float(a[1]), float(b[1]), u)
	return float(keys[-1][1])


func _blink(t: float) -> float:
	var best := 0.0
	for at in _list("blinks"):
		var u := t - float(at)
		var v := 0.0
		if u >= 0.0 and u < 0.07:
			v = u / 0.07
		elif u >= 0.07 and u < 0.11:
			v = 1.0
		elif u >= 0.11 and u < 0.23:
			v = 1.0 - (u - 0.11) / 0.12
		best = maxf(best, v)
	return best


func _apply(t: float) -> void:
	if _sk == null:
		return
	if _jaw >= 0:
		var o := clampf(_value(_list("mouth"), t), 0.0, 1.0)
		var ang := -deg_to_rad(float(_face["jaw"].get("open_deg", 10.0))) * o
		_sk.set_bone_pose_rotation(_jaw, _jaw_rest * Quaternion(_jaw_axis, ang))
	var b := _blink(t)
	for e in _eyes:
		_sk.set_bone_pose_scale(int(e[0]), Vector3(1.0, 1.0 - (1.0 - float(e[1])) * b, 1.0))
	for l in _lids:
		(l[0] as MeshInstance3D).set_blend_shape_value(int(l[1]), b)
	if not _lips.is_empty():
		var o := WIDE * clampf(_value(_list("mouth"), t), 0.0, 1.0)
		for l in _lips:
			(l[0] as MeshInstance3D).set_blend_shape_value(int(l[1]), o)
