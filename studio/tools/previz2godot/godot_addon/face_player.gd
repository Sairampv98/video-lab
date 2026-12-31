extends Node
## Moves a character's face from the shot's own data, after its clips: the jaw follows the voice's word times and the
## eyes blink at set times. Made by build_scene.gd for a character whose model has face joints (tools/bones.py).
## shot_driver.gd sets `shot_time` on every frame, after the AnimationTree has posed the skeleton, so these poses win.
## Data (meta "face"): {"jaw": {"bone", "open_deg"}, "eyes": [{"bone", "closed_scale"}], "mouth": [[t, 0..1], ...],
## "blinks": [t, ...], "shapes": {"blink": [names], "jaw": name}, "curves": {"times", "names", "frames"}}. Shapes are found by name on every mesh of the skeleton (lips, teeth and tongue move together). Everything is a pure function of the shot time, so any frame renders the same on its own.
## "curves" (tools/face_cues.py, batch 82): ARKit's shapes by name at those times, the lips of the character's lines over its face
## cue; each frame sets every named shape it finds, read between the two keys around the shot time. With curves the jaw shape
## is not moved by "mouth" (the curves hold the jaw), and a blink shuts the lids over what the curves give them. A model with
## no skeleton (a head alone) takes the meshes under the character's node.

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
var _times: PackedFloat32Array = PackedFloat32Array()
var _frames: Array = []
var _cmesh: Array = []     # [mesh, [number of the shape for each curve name, or -1]]
var _blink_col := {}       # number of the curve of a lid shape, by its name
const WIDE := 0.45         # how much of jawOpen, the widest a mouth goes, a loud syllable uses


func _ready() -> void:
	add_to_group("shot_time")
	_sk = get_node_or_null(skeleton_path) as Skeleton3D
	_face = get_meta("face", {})
	var root: Node = _sk if _sk != null else get_parent()
	_read_curves(root)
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
				_lids.append([mi, mi.find_blend_shape_by_name(StringName(nm)), String(nm)])
		if String(shapes.get("jaw", "")) != "" and mi.find_blend_shape_by_name(StringName(shapes["jaw"])) >= 0:
			_lips.append([mi, mi.find_blend_shape_by_name(StringName(shapes["jaw"]))])


func _read_curves(root: Node) -> void:
	var cv = _face.get("curves")
	if not cv is Dictionary or root == null:
		return
	var names: Array = cv.get("names", [])
	for t in cv.get("times", []):
		_times.append(float(t))
	_frames = cv.get("frames", [])
	for k in names.size():
		if String(names[k]) in ["eyeBlinkLeft", "eyeBlinkRight"]:
			_blink_col[String(names[k])] = k
	for m in root.find_children("*", "MeshInstance3D", true, false):
		var mi := m as MeshInstance3D
		if not mi.mesh is ArrayMesh:
			continue
		var idx: Array = []
		var any := false
		for nm in names:
			var b := mi.find_blend_shape_by_name(StringName(nm))
			idx.append(b)
			any = any or b >= 0
		if any:
			_cmesh.append([mi, idx])
	if _sk == null:
		var shapes = _face.get("shapes")
		if shapes is Dictionary:
			for mi in _cmesh:
				for nm in shapes.get("blink", []):
					var b := (mi[0] as MeshInstance3D).find_blend_shape_by_name(StringName(nm))
					if b >= 0:
						_lids.append([mi[0], b, String(nm)])


func _curves_at(t: float) -> Array:
	# the curves' values at time t, read between the two keys around it
	var n := _times.size()
	if n == 0:
		return []
	if t <= _times[0]:
		return _frames[0]
	if t >= _times[n - 1]:
		return _frames[n - 1]
	var lo := 0
	var hi := n - 1
	while hi - lo > 1:
		var mid := (lo + hi) / 2
		if _times[mid] <= t:
			lo = mid
		else:
			hi = mid
	var u := (t - _times[lo]) / maxf(1e-6, _times[hi] - _times[lo])
	var a: Array = _frames[lo]
	var b: Array = _frames[hi]
	var out: Array = []
	for k in a.size():
		out.append(lerpf(float(a[k]), float(b[k]), u))
	return out


func _lid_base(cv: Array, lid: Array) -> float:
	# what the curves give a lid shape (a face cue can narrow the eyes), 0 without curves
	if cv.is_empty() or not _blink_col.has(String(lid[2])):
		return 0.0
	return float(cv[int(_blink_col[String(lid[2])])])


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
	var cv := _curves_at(t)
	for m in _cmesh:
		var idx: Array = m[1]
		for k in idx.size():
			if int(idx[k]) >= 0:
				(m[0] as MeshInstance3D).set_blend_shape_value(int(idx[k]), float(cv[k]))
	if _sk == null:
		var bl := _blink(t)
		for l in _lids:
			var mi := l[0] as MeshInstance3D
			mi.set_blend_shape_value(int(l[1]), maxf(bl, _lid_base(cv, l)))
		return
	if _jaw >= 0:
		var o := clampf(_value(_list("mouth"), t), 0.0, 1.0)
		var ang := -deg_to_rad(float(_face["jaw"].get("open_deg", 10.0))) * o
		_sk.set_bone_pose_rotation(_jaw, _jaw_rest * Quaternion(_jaw_axis, ang))
	var b := _blink(t)
	for e in _eyes:
		_sk.set_bone_pose_scale(int(e[0]), Vector3(1.0, 1.0 - (1.0 - float(e[1])) * b, 1.0))
	for l in _lids:
		var mi := l[0] as MeshInstance3D
		mi.set_blend_shape_value(int(l[1]), maxf(b, _lid_base(cv, l)))
	if not _lips.is_empty() and cv.is_empty():
		var o := WIDE * clampf(_value(_list("mouth"), t), 0.0, 1.0)
		for l in _lips:
			(l[0] as MeshInstance3D).set_blend_shape_value(int(l[1]), o)
