extends Node
## Plays a camera path from paths.json (written by previz2godot.py, the owner's flythrough layout plus lens and
## easing) on a Camera3D. Use it for in-game intro flyovers, attract mode and cutscenes.
##   keys: [[seconds, [x, y, z] position, [x, y, z] look-at, lens mm, easing], ...]  (Godot units, Y up)
## Between keys the camera moves with the key's easing, the same formulas as tools/previz2godot/shotspec.py, so a
## path played here matches the shot it came from. Set `time` yourself (manual) or let it run with `playing`.

@export_file("*.json") var paths_file := ""
@export var entry := ""
@export var camera_path: NodePath
@export var playing := true
@export var loop := false

var time := 0.0:
	set(v):
		time = v
		_apply()
var keys: Array = []
var seconds := 0.0
var _cam: Camera3D


func _ready() -> void:
	var all: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(paths_file))
	var e: Dictionary = all[entry]
	keys = e["keys"]
	seconds = float(e["seconds"])
	_cam = get_node(camera_path)
	_cam.keep_aspect = Camera3D.KEEP_WIDTH
	_apply()


func _process(delta: float) -> void:
	if playing:
		var t := time + delta
		if loop and seconds > 0.0:
			t = fmod(t, seconds)
		time = minf(t, seconds)


static func ease_named(name: String, u: float) -> float:
	u = clampf(u, 0.0, 1.0)
	match name:
		"linear": return u
		"step": return 0.0 if u < 1.0 else 1.0
		"in_out_sine": return -(cos(PI * u) - 1.0) / 2.0
		"in_out_cubic": return 4.0 * u * u * u if u < 0.5 else 1.0 - pow(-2.0 * u + 2.0, 3.0) / 2.0
		"in_out_quad": return 2.0 * u * u if u < 0.5 else 1.0 - pow(-2.0 * u + 2.0, 2.0) / 2.0
		"in_cubic": return u * u * u
		"out_cubic": return 1.0 - pow(1.0 - u, 3.0)
		"out_back":
			var c1 := 1.2
			var c3 := c1 + 1.0
			return 1.0 + c3 * pow(u - 1.0, 3.0) + c1 * pow(u - 1.0, 2.0)
	return u


func sample(t: float) -> Array:
	if keys.is_empty():
		return []
	if t <= float(keys[0][0]):
		return [keys[0][1], keys[0][2], keys[0][3]]
	for i in keys.size() - 1:
		var a: Array = keys[i]
		var b: Array = keys[i + 1]
		if t < float(b[0]):
			var k := ease_named(String(a[4]) if a.size() > 4 else "in_out_sine", (t - float(a[0])) / maxf(1e-6, float(b[0]) - float(a[0])))
			var p := Vector3(a[1][0], a[1][1], a[1][2]).lerp(Vector3(b[1][0], b[1][1], b[1][2]), k)
			var g := Vector3(a[2][0], a[2][1], a[2][2]).lerp(Vector3(b[2][0], b[2][1], b[2][2]), k)
			return [p, g, lerpf(float(a[3]), float(b[3]), k)]
	var z: Array = keys[-1]
	return [Vector3(z[1][0], z[1][1], z[1][2]), Vector3(z[2][0], z[2][1], z[2][2]), float(z[3])]


func _apply() -> void:
	if _cam == null or keys.is_empty():
		return
	var s := sample(time)
	var p: Vector3 = s[0] if s[0] is Vector3 else Vector3(s[0][0], s[0][1], s[0][2])
	var g: Vector3 = s[1] if s[1] is Vector3 else Vector3(s[1][0], s[1][1], s[1][2])
	_cam.global_position = p
	_cam.look_at(g, Vector3.UP)
	_cam.fov = rad_to_deg(2.0 * atan(18.0 / float(s[2])))
