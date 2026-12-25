extends Node3D
## A meadow: single blades of grass and flowers among them, in two MultiMeshes, seeded, bent by the wind in the vertex shader
## and lit through from behind (BACKLIGHT). Everything moves only with `shot_time` (shot_driver.gd sets it every frame), so a
## frame looks the same however it is reached. Close to the camera the blades are as thick as asked; further away fewer are
## planted (a share of (near / distance)^2), so a wide field costs what a near patch does.
##
## The settings come from the shot spec (tools/meadow.py), in the script's axes (Z up); the ground is a grid of heights over the
## field, so the blades stand on the land. Circles in `clear` (set pieces, water) are left bare.

@export var seed := 7
@export var centre := Vector2.ZERO          # the field's middle, script x and y
@export var size := 20.0                    # metres across, a square
@export var density := 300.0                # blades a square metre near the camera
@export var height := 0.35                  # metres, the usual blade
@export var flowers := 3.0                  # a square metre near the camera
@export var near := 6.0                     # metres from `eye` where the full density ends
@export var eye := Vector3.ZERO             # where the camera mostly is, script axes
@export var most := 250000                  # blades at most
@export var grass := Color("#4f7f2a")
@export var tip := Color("#c9d87a")
@export var back := Color("#9fc85a")        # the light that comes through a blade from behind
@export var bloom: Array = [Color("#f4f1e6"), Color("#f2c94c"), Color("#c86fc9")]
@export var wind := Vector3.ZERO            # m/s, Godot axes
@export_range(0.0, 1.0) var gusts := 0.4
@export var grid := PackedFloat32Array()    # heights, n by n, row by row along script y, from the corner (centre - size / 2)
@export var grid_n := 0
@export var clear: Array = []               # [[x, y, radius], ...], script axes
var shot_time := 0.0:
	set(v):
		shot_time = v
		for m in _mats:
			m.set_shader_parameter("t", v)

var blades := 0
var heads := 0
var _mats: Array[ShaderMaterial] = []

const SHADER := """
shader_type spatial;
render_mode cull_disabled, world_vertex_coords;
uniform float t;
uniform vec3 wind;
uniform float gusts;
uniform vec3 grass_col : source_color;
uniform vec3 tip_col : source_color;
uniform vec3 back_col : source_color;
uniform bool head = false;
varying float up;
varying vec3 tint;
void vertex() {
	vec3 foot = MODEL_MATRIX[3].xyz;
	float tall = length(MODEL_MATRIX[1].xyz);
	float h = UV.y;
	if (head) {                                  // a flower head rides on the top of its stalk
		tall = INSTANCE_CUSTOM.x;
		foot.y -= tall;
		h = 1.0;
	}
	float speed = length(wind.xz);
	vec2 to = speed > 0.0 ? wind.xz / speed : vec2(1.0, 0.0);
	float own = fract(sin(foot.x * 12.9898 + foot.z * 78.233) * 43758.5453);
	float at = t - dot(foot.xz, to) / max(speed, 1.0);             // a gust runs over the field with the wind
	float gust = 0.6 * sin(at * 1.9) + 0.4 * sin(at * 3.1 + 1.3);
	float lean = 0.012 * speed * speed / (1.0 + 0.012 * speed * speed);
	float flutter = 0.04 * min(speed, 6.0) * sin(t * (5.0 + 3.0 * own) + own * 6.2832);
	float bend = clamp(lean * (1.0 + 0.8 * gusts * gust) + flutter * 0.2, -0.9, 0.9);
	float go = bend * h * h * tall;
	VERTEX.xz += to * go;
	VERTEX.y -= 0.5 * go * go / max(tall, 0.001);                  // it bends, it does not grow
	up = h;
	tint = COLOR.rgb;
}
void fragment() {
	vec3 c = head ? tint : mix(grass_col, tip_col, up * up) * tint;
	ALBEDO = c;
	ROUGHNESS = 0.75;
	SPECULAR = 0.25;
	BACKLIGHT = head ? c * 0.4 : back_col * up;
}
"""


func _ready() -> void:
	add_to_group("shot_time")
	_plant()


func ground_at(x: float, y: float) -> float:
	if grid_n < 2:
		return 0.0
	var cell := size / float(grid_n - 1)
	var gx := clampf((x - centre.x + size / 2.0) / cell, 0.0, float(grid_n - 1) - 0.001)
	var gy := clampf((y - centre.y + size / 2.0) / cell, 0.0, float(grid_n - 1) - 0.001)
	var i := int(gx)
	var j := int(gy)
	var u := gx - i
	var v := gy - j
	var a := grid[j * grid_n + i]
	var b := grid[j * grid_n + i + 1]
	var c := grid[(j + 1) * grid_n + i]
	var d := grid[(j + 1) * grid_n + i + 1]
	return lerpf(lerpf(a, b, u), lerpf(c, d, u), v)


func _bare(x: float, y: float) -> bool:
	for c in clear:
		if Vector2(x - float(c[0]), y - float(c[1])).length() < float(c[2]):
			return true
	return false


func _blade_mesh() -> ArrayMesh:
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	var nrm := PackedVector3Array()
	var steps := 4
	for k in steps + 1:
		var h := float(k) / steps
		var w := 0.022 * (1.0 - h) + 0.002          # of the blade's height: narrow, to a point
		var lean := 0.12 * h * h                    # a blade curves a little of its own
		for side in [-1.0, 1.0]:
			v.append(Vector3(side * w, h, lean))
			uv.append(Vector2(0.5 + side * 0.5, h))
			nrm.append(Vector3(0, 0.3, 1).normalized())
	var idx := PackedInt32Array()
	for k in steps:
		var a := k * 2
		idx.append_array([a, a + 1, a + 2, a + 1, a + 3, a + 2])
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_TEX_UV] = uv
	arr[Mesh.ARRAY_NORMAL] = nrm
	arr[Mesh.ARRAY_INDEX] = idx
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return m


func _material(is_head: bool) -> ShaderMaterial:
	var sh := Shader.new()
	sh.code = SHADER
	var m := ShaderMaterial.new()
	m.shader = sh
	m.set_shader_parameter("wind", wind)
	m.set_shader_parameter("gusts", gusts)
	m.set_shader_parameter("grass_col", grass)
	m.set_shader_parameter("tip_col", tip)
	m.set_shader_parameter("back_col", back)
	m.set_shader_parameter("head", is_head)
	m.set_shader_parameter("t", shot_time)
	_mats.append(m)
	return m


func _plant() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed
	var area := size * size
	var tries := int(minf(density * area, float(most) * 8.0))
	var keep := []                                   # [x, y, z, tall, yaw, tilt, shade]
	var stalks := []
	for i in tries:
		var x := centre.x + (rng.randf() - 0.5) * size
		var y := centre.y + (rng.randf() - 0.5) * size
		var tall := height * (0.55 + 0.7 * rng.randf())
		var yaw := rng.randf() * TAU
		var tilt := (rng.randf() - 0.5) * 0.5
		var shade := 0.8 + 0.35 * rng.randf()
		var chance := rng.randf()
		var flower := rng.randf() < flowers / maxf(density, 1.0)
		var colour := rng.randi() % maxi(bloom.size(), 1)
		var d := Vector2(x - eye.x, y - eye.y).length()
		if d > near and chance > (near / d) * (near / d):
			continue
		if _bare(x, y):
			continue
		var z := ground_at(x, y)
		if flower:
			stalks.append([x, y, z, tall * 1.25, yaw, tilt * 0.4, colour])
		else:
			keep.append([x, y, z, tall, yaw, tilt, shade])
		if keep.size() + stalks.size() >= most:
			break
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = _blade_mesh()
	mm.instance_count = keep.size() + stalks.size()
	var n := 0
	for b in keep + stalks:
		var basis := Basis(Vector3.UP, b[4]) * Basis(Vector3.RIGHT, b[5])
		mm.set_instance_transform(n, Transform3D(basis.scaled(Vector3(b[3], b[3], b[3])), Vector3(b[0], b[2], -b[1])))
		var s: float = b[6] if n < keep.size() else 0.85
		mm.set_instance_color(n, Color(s, s, s * 0.95))
		n += 1
	var mi := MultiMeshInstance3D.new()
	mi.name = "Blades"
	mi.multimesh = mm
	mi.material_override = _material(false)
	add_child(mi)
	blades = mm.instance_count
	if stalks.is_empty():
		return
	var hm := MultiMesh.new()
	hm.transform_format = MultiMesh.TRANSFORM_3D
	hm.use_colors = true
	hm.use_custom_data = true
	var sphere := SphereMesh.new()
	sphere.radius = 0.5
	sphere.height = 0.6
	sphere.radial_segments = 8
	sphere.rings = 4
	hm.mesh = sphere
	hm.instance_count = stalks.size()
	for k in stalks.size():
		var b: Array = stalks[k]
		var r := 0.09 * height
		var top := Vector3(b[0], b[2] + b[3], -b[1])
		hm.set_instance_transform(k, Transform3D(Basis().scaled(Vector3(r, r, r)), top))
		hm.set_instance_custom_data(k, Color(b[3], 0, 0, 0))
		hm.set_instance_color(k, bloom[b[6]] if not bloom.is_empty() else Color.WHITE)
	var hi := MultiMeshInstance3D.new()
	hi.name = "Flowers"
	hi.multimesh = hm
	hi.material_override = _material(true)
	add_child(hi)
	heads = stalks.size()
