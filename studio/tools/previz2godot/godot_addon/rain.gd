extends Node3D
## Rain: falling streaks, a splash crown where each drop lands on the ground, rings where it lands on water, and clear drops
## lying on surfaces. Every drop is worked out in the shaders from `shot_time` alone (shot_driver.gd sets it every frame): drop k
## falls again and again, once every `fall` seconds, each time from another place picked by a hash of (k, the time it falls), so a
## frame looks the same however it is reached and nothing is kept between frames.
##
## The settings come from the shot spec (tools/rain.py), in the script's axes (Z up). The rain falls in a box `size` metres across
## round `centre`, from `high` metres above the land, whose heights come as a grid; `water` lists circles of still water
## [x, y, radius, level] where a drop makes rings instead of a crown; `lying` lists the drops that lie on things [x, y, z, radius].
##
## Rain that stops (cloud batch 22): from `freeze_t` (seconds of the shot) a wave runs out from `freeze_at` at `wave` m/s; each
## drop stops where it is when the wave reaches it, with a small overshoot (it goes on a little and springs back), and its streak
## shrinks to a bead. Its own clock stands still until `thaw_t`, when every drop falls on again from where it hung. Where the
## drop is in each of its falls decides when the wave reaches it, so this too is worked out from the time alone (a short loop
## over its falls since `freeze_t`). freeze_t < 0: no freeze.

@export var seed := 11
@export var centre := Vector2.ZERO
@export var size := 12.0
@export var rate := 60.0                     # drops a square metre a second
@export var speed := 7.0                     # m/s, as it falls (a raindrop's own speed)
@export var high := 6.0                      # metres above the land where it starts
@export var drop_mm := 2.0
@export var streak := 0.021                  # seconds of fall one streak shows (half a frame at 24 fps)
@export var colour := Color(0.85, 0.88, 0.93, 0.45)
@export var bead_mm := 0.0                   # a hanging drop's bead, across and high (cloud batch 38); 0: as before, as wide as the streak
@export var wind := Vector3.ZERO             # Godot axes, m/s
@export var grid := PackedFloat32Array()
@export var grid_n := 0
@export var water: Array = []
@export var lying: Array = []
@export var most := 60000
@export var freeze_t := -1.0
@export var freeze_at := Vector2.ZERO
@export var wave := 12.0
@export var thaw_t := -1.0
var shot_time := 0.0:
	set(v):
		shot_time = v
		for m in _mats:
			m.set_shader_parameter("t", v)

var drops := 0
var _mats: Array[ShaderMaterial] = []

const COMMON := """
uniform float t;
uniform float fall;
uniform float speed;
uniform float high;
uniform vec2 centre;
uniform float size;
uniform vec3 wind;
uniform float seed;
uniform sampler2D heights : filter_linear, repeat_disable;
uniform bool has_heights = false;
uniform float grid_n = 2.0;
uniform vec4 water[8];
uniform int waters = 0;
uniform float freeze_t = -1.0;
uniform vec2 freeze_at;
uniform float wave = 12.0;
uniform float thaw_t = -1.0;
float h1(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7)) + seed * 17.13) * 43758.5453); }
vec2 spot(float k, float n) {                    // where drop k falls the n-th time, in the script's x and y
	return centre + (vec2(h1(vec2(k, n)), h1(vec2(n + 3.1, k * 1.7))) - 0.5) * size;
}
float land(vec2 xy) {
	if (!has_heights) return 0.0;
	vec2 uv = ((xy - centre) / size + 0.5) * (grid_n - 1.0) / grid_n + 0.5 / grid_n;    // texel centres are the grid points
	return texture(heights, uv).r;
}
int wet(vec2 xy) {                               // the water a place lies in, or -1
	for (int i = 0; i < 8; i++) {
		if (i >= waters) break;
		if (distance(xy, water[i].xy) < water[i].z) return i;
	}
	return -1;
}
vec3 godot(vec2 xy, float z) { return vec3(xy.x, z, -xy.y); }
// the time drop k stops: the first of its falls (each from its own spot) during which the wave reaches that spot. A fall that
// would start where the wave has already been does not happen: the answer is then -1 - (when it would have started), and the
// drop stays away until the thaw. 1e9: not yet (up to the shot's time t)
float reach(float k, float off) {
	float n0 = floor(freeze_t / fall + off);
	for (int i = 0; i < 96; i++) {
		float n = n0 + float(i);
		float a = (n - off) * fall;
		if (a > t) break;
		float r = freeze_t + distance(spot(k, n), freeze_at) / max(wave, 0.01);
		if (r < a + fall) return r >= a ? r : -1.0 - a;
	}
	return 1e9;
}
// drop k's own clock: the shot's time until the freeze wave reaches it, then (nearly) still until the thaw
float clock(float k, float off) {
	if (freeze_t < 0.0) return t;
	float r = reach(k, off);
	if (r < 0.0) r = -1.0 - r;                     // kept away: its clock waits at the start of that fall
	if (t <= r) return t;
	if (thaw_t >= 0.0 && t >= thaw_t) return t - (thaw_t - r);
	float tau = t - r;
	return r + 0.045 * exp(-tau / 0.03) * sin(tau * 6.2832 / 0.09);      // goes on a little, springs back, hangs
}
float stillness(float k, float off) {             // 0 falling, 1 hanging, 2 kept away
	if (freeze_t < 0.0) return 0.0;
	float r = reach(k, off);
	if (r < 0.0) return (thaw_t >= 0.0 && t >= thaw_t) ? 0.0 : (t >= -1.0 - r ? 2.0 : 0.0);
	if (t <= r || (thaw_t >= 0.0 && t >= thaw_t)) return 0.0;
	return clamp((t - r) / 0.06, 0.0, 1.0);
}
"""

const STREAK := """
shader_type spatial;
render_mode unshaded, cull_disabled, world_vertex_coords, blend_mix, depth_draw_never, shadows_disabled;
uniform vec4 colour : source_color;
uniform float bead_x = 1.0;                 // a hanging drop's width and height as shares of the streak's (bead_mm)
uniform float bead_y = 0.08;
%s
void vertex() {
	float k = INSTANCE_CUSTOM.x;
	float u = clock(k, INSTANCE_CUSTOM.y) / fall + INSTANCE_CUSTOM.y;
	float n = floor(u);
	u = fract(u);
	float still = stillness(k, INSTANCE_CUSTOM.y);
	vec2 xy = spot(k, n);
	int w = wet(xy);
	float ground = w >= 0 ? water[w].w : land(xy);
	vec3 drift = wind * (1.0 - u) * fall;       // it lands at xy; the wind carried it there
	vec3 p = godot(xy, ground + high * (1.0 - u)) - drift;
	vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), INV_VIEW_MATRIX[2].xyz));  // the streak turns to face the camera
	VERTEX = p + side * VERTEX.x * mix(1.0, bead_x, min(still, 1.0)) + vec3(0.0, VERTEX.y * mix(1.0, bead_y, min(still, 1.0)), 0.0);   // a hanging drop is a bead
	if (still > 1.5) VERTEX = p;                 // kept away: nothing drawn
}
void fragment() {
	ALBEDO = colour.rgb;
	ALPHA = colour.a * (1.0 - abs(UV.x * 2.0 - 1.0));
}
"""

const CROWN := """
shader_type spatial;
render_mode cull_disabled, world_vertex_coords, blend_mix, depth_draw_never;
uniform vec4 colour : source_color;
uniform bool rings = false;
uniform float life = 0.18;
%s
varying float fade;
void vertex() {
	float k = INSTANCE_CUSTOM.x;
	float u = clock(k, INSTANCE_CUSTOM.y) / fall + INSTANCE_CUSTOM.y;
	float n = floor(u) - 1.0;                  // the drop that landed last
	float age = fract(u) * fall;
	vec2 xy = spot(k, n);
	int w = wet(xy);
	bool show = (w >= 0) == rings && age < life;      // it has rained before the shot began: drops land from its first frame
	float ground = w >= 0 ? water[w].w : land(xy);
	float a = age / life;
	float grow = rings ? 0.02 + 0.28 * a : 0.003 + 0.017 * sqrt(a);       // a crown is 2 to 4 cm across; a ring grows to 30 cm
	float up = rings ? 0.002 : 0.022 * sin(3.1416 * min(a * 1.3, 1.0));
	VERTEX = godot(xy, ground + 0.002) + vec3(VERTEX.x * grow, VERTEX.y * up, VERTEX.z * grow) * (show ? 1.0 : 0.0);
	fade = show ? 1.0 - a : 0.0;
}
void fragment() {
	ALBEDO = colour.rgb;
	if (rings) {
		float r = length(UV * 2.0 - 1.0);
		ALPHA = fade * colour.a * smoothstep(0.82, 0.92, r) * (1.0 - smoothstep(0.94, 1.0, r)) * 2.0;
	} else {
		ALPHA = fade * colour.a;
	}
	ROUGHNESS = 0.1;
	SPECULAR = 0.8;
}
"""


func _ready() -> void:
	add_to_group("shot_time")
	_make()


func _heights() -> ImageTexture:
	var im := Image.create(grid_n, grid_n, false, Image.FORMAT_RF)
	for j in grid_n:
		for i in grid_n:
			im.set_pixel(i, j, Color(grid[j * grid_n + i], 0, 0))       # texture row j is grid row j (script y grows with v)
	return ImageTexture.create_from_image(im)


func _material(code: String, extra := {}) -> ShaderMaterial:
	var sh := Shader.new()
	sh.code = code % COMMON
	var m := ShaderMaterial.new()
	m.shader = sh
	var fall := high / maxf(speed, 0.1)
	m.set_shader_parameter("fall", fall)
	m.set_shader_parameter("speed", speed)
	m.set_shader_parameter("high", high)
	m.set_shader_parameter("centre", centre)
	m.set_shader_parameter("size", size)
	m.set_shader_parameter("wind", wind)
	m.set_shader_parameter("seed", float(seed))
	m.set_shader_parameter("colour", colour)
	if grid_n >= 2:
		m.set_shader_parameter("heights", _heights())
		m.set_shader_parameter("has_heights", true)
		m.set_shader_parameter("grid_n", float(grid_n))
	var w := PackedVector4Array()
	for x in water.slice(0, 8):
		w.append(Vector4(float(x[0]), float(x[1]), float(x[2]), float(x[3])))
	while w.size() < 8:
		w.append(Vector4.ZERO)
	m.set_shader_parameter("water", w)
	m.set_shader_parameter("waters", mini(water.size(), 8))
	m.set_shader_parameter("freeze_t", freeze_t)
	m.set_shader_parameter("freeze_at", freeze_at)
	m.set_shader_parameter("wave", wave)
	m.set_shader_parameter("thaw_t", thaw_t)
	for k in extra:
		m.set_shader_parameter(k, extra[k])
	m.set_shader_parameter("t", shot_time)
	_mats.append(m)
	return m


func _instances(mesh: Mesh, n: int) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = n
	var rng := RandomNumberGenerator.new()
	rng.seed = seed
	for k in n:
		mm.set_instance_transform(k, Transform3D.IDENTITY)
		mm.set_instance_custom_data(k, Color(float(k), rng.randf(), 0, 0))     # its number, and where in its fall it starts
	var lo := Vector3(centre.x - size, -100.0, -centre.y - size)
	mm.custom_aabb = AABB(lo, Vector3(size * 2.0, 400.0, size * 2.0))             # the shader moves them: never cull
	return mm


func _make() -> void:
	var fall := high / maxf(speed, 0.1)
	drops = mini(int(rate * size * size * fall), most)
	if drops > 0:
		var q := QuadMesh.new()                   # a streak: as wide as the drop, as long as its fall in `streak` seconds
		q.size = Vector2(drop_mm / 1000.0 * 2.5, speed * streak)      # wider than the drop: a lit streak reads wider than it is
		q.center_offset = Vector3(0, speed * streak / 2.0, 0)
		var s := MultiMeshInstance3D.new()
		s.name = "Streaks"
		s.multimesh = _instances(q, drops)
		# bead_mm: the hanging bead as wide and as high as that, not the streak's width and a twelfth of its length
		var bead := {} if bead_mm <= 0.0 else {"bead_x": bead_mm / (drop_mm * 2.5), "bead_y": bead_mm / 1000.0 / maxf(speed * streak, 1e-4)}
		s.material_override = _material(STREAK, bead)
		s.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(s)
		var c := CylinderMesh.new()               # a crown: an open cup of water that rises and falls
		c.top_radius = 1.0
		c.bottom_radius = 0.45
		c.height = 1.0
		c.cap_top = false
		c.cap_bottom = false
		c.radial_segments = 12
		c.rings = 1
		var cr := MultiMeshInstance3D.new()
		cr.name = "Crowns"
		cr.multimesh = _instances(c, drops)
		cr.material_override = _material(CROWN, {"rings": false, "life": 0.12, "colour": Color(0.9, 0.93, 0.97, 0.3)})
		cr.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(cr)
		if not water.is_empty():
			var p := PlaneMesh.new()
			p.size = Vector2(2.0, 2.0)
			var ri := MultiMeshInstance3D.new()
			ri.name = "Rings"
			ri.multimesh = _instances(p, drops)
			ri.material_override = _material(CROWN, {"rings": true, "life": 0.6, "colour": Color(0.92, 0.95, 1.0, 0.22)})
			ri.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(ri)
	if not lying.is_empty():                      # clear drops lying on things: small round lenses of water
		var sp := SphereMesh.new()
		sp.radius = 1.0
		sp.height = 1.2
		sp.radial_segments = 12
		sp.rings = 6
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = sp
		mm.instance_count = lying.size()
		for k in lying.size():
			var d: Array = lying[k]
			var r := float(d[3])
			mm.set_instance_transform(k, Transform3D(Basis().scaled(Vector3(r, r * 0.6, r)), Vector3(float(d[0]), float(d[2]) + r * 0.25, -float(d[1]))))
		var mat := StandardMaterial3D.new()
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		mat.albedo_color = Color(0.9, 0.95, 1.0, 0.25)
		mat.roughness = 0.03
		mat.metallic_specular = 1.0
		mat.rim_enabled = true
		mat.rim = 0.6
		mat.clearcoat_enabled = true
		mat.clearcoat = 1.0
		mat.refraction_enabled = true
		mat.refraction_scale = 0.08
		var li := MultiMeshInstance3D.new()
		li.name = "Lying"
		li.multimesh = mm
		li.material_override = mat
		add_child(li)
