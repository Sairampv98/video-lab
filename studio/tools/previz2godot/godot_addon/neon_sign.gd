extends Node3D
## A neon sign (cloud batch 21, docs/ANIME_FROM_CODE.md A7): a few letters of an invented script, never a real word or brand,
## drawn as glass tubes: a white-hot core, the coloured tube and a soft glow round it, and a light in front that tints the wall
## behind and anything near. Every glyph is made from `seed` alone: two to four strokes between points of a 3 x 4 grid.
## A flicker, also seeded, dims the sign now and then; it is worked out from `shot_time` (shot_driver.gd sets it every frame),
## so a frame looks the same however it is reached.
## The sign is a plane `width` metres wide facing its node's +Z (the stage's -Y, towards the default camera), its bottom edge at
## the node's origin. tools/script3d.py makes one for each entry of a place's "signs".

const SHADER := """
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled;
uniform vec4 segs[64];
uniform int n_segs = 0;
uniform vec3 colour : source_color = vec3(1.0, 0.25, 0.6);
uniform float aspect = 3.0;
uniform float on = 1.0;
void fragment() {
	vec2 p = vec2(UV.x * aspect, 1.0 - UV.y);
	float d = 1e9;
	for (int i = 0; i < 64; i++) {
		if (i >= n_segs) { break; }
		vec2 a = segs[i].xy; vec2 b = segs[i].zw;
		vec2 pa = p - a; vec2 ba = b - a;
		float h = clamp(dot(pa, ba) / max(dot(ba, ba), 1e-6), 0.0, 1.0);
		d = min(d, length(pa - ba * h));
	}
	float core = 1.0 - smoothstep(0.012, 0.022, d);
	float tube = 1.0 - smoothstep(0.045, 0.058, d);
	float glow = exp(-d * d / (2.0 * 0.11 * 0.11)) * 0.55;
	ALBEDO = (colour * (tube * 2.2 + glow) + vec3(core * 2.5)) * on;
}
"""

@export var seed := 3
@export var letters := 4
@export var width := 1.6
@export var colour := Color(1.0, 0.25, 0.6)
@export var flicker := 0.15          # share of time steps (1/12 s) when the sign dims
@export var light_energy := 1.6
@export var light_range := 3.5

var shot_time := 0.0:
	set(v):
		shot_time = v
		_apply()

var _mat: ShaderMaterial
var _light: OmniLight3D
var _quad: MeshInstance3D


## the strokes of the whole sign, in sign units (height 1, x from 0 to the aspect), from the seed alone
static func strokes(seed_: int, letters_: int) -> Array:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_ * 7919 + 17
	var out := []
	var cell := 0.72
	for k in letters_:
		var x0 := 0.18 + k * (cell + 0.16)
		var pt := func(i: int, j: int) -> Vector2: return Vector2(x0 + i * cell / 2.0, 0.14 + j * 0.24)
		var n := rng.randi_range(2, 4)
		var used := {}
		while used.size() < n:
			var i := rng.randi_range(0, 2); var j := rng.randi_range(0, 3)
			var di := rng.randi_range(-1, 1); var dj := rng.randi_range(-1, 1)
			var i2 := clampi(i + di * rng.randi_range(1, 2), 0, 2); var j2 := clampi(j + dj * rng.randi_range(1, 3), 0, 3)
			if i2 == i and j2 == j:
				continue
			var key := "%d%d%d%d" % [mini(i, i2), mini(j, j2), maxi(i, i2), maxi(j, j2)]
			if used.has(key):
				continue
			used[key] = true
			var a: Vector2 = pt.call(i, j); var b: Vector2 = pt.call(i2, j2)
			out.append(Vector4(a.x, a.y, b.x, b.y))
	return out


static func aspect_of(letters_: int) -> float:
	return 0.18 * 2 + letters_ * 0.72 + (letters_ - 1) * 0.16


## 1 when lit, 0.25 when it dims: a seeded draw for each twelfth of a second
static func lit(seed_: int, flicker_: float, t: float) -> float:
	var step := int(floor(t * 12.0 + 1e-6))
	var h := sin(float(step) * 12.9898 + float(seed_) * 78.233) * 43758.5453
	return 0.25 if h - floor(h) < flicker_ else 1.0


func _ready() -> void:
	var asp := aspect_of(letters)
	var segs := strokes(seed, letters)
	_quad = MeshInstance3D.new()
	_quad.name = "Glass"
	var q := QuadMesh.new()
	q.size = Vector2(width, width / asp)
	q.center_offset = Vector3(0, width / asp / 2.0, 0)
	_quad.mesh = q
	_mat = ShaderMaterial.new()
	var sh := Shader.new(); sh.code = SHADER
	_mat.shader = sh
	_mat.set_shader_parameter("segs", segs)
	_mat.set_shader_parameter("n_segs", segs.size())
	_mat.set_shader_parameter("colour", Vector3(colour.r, colour.g, colour.b))
	_mat.set_shader_parameter("aspect", asp)
	_quad.material_override = _mat
	_quad.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_quad)
	_light = OmniLight3D.new()
	_light.name = "Spill"
	_light.light_color = colour
	_light.omni_range = light_range
	_light.omni_attenuation = 1.4
	_light.shadow_enabled = false
	_light.position = Vector3(0, width / asp / 2.0, 0.35)
	add_child(_light)
	_apply()


func _apply() -> void:
	if _mat == null:
		return
	var on := lit(seed, flicker, shot_time)
	_mat.set_shader_parameter("on", on)
	_light.light_energy = light_energy * on
