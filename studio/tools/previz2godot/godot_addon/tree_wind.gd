extends Node
## Trees that give way to the wind. Their models stand still (the skeleton for wind is taken off, script3d.py), so a shader bends
## them: from the foot up, more the higher, with small movements in the leaves. shot_driver.gd sets `shot_time` on every frame,
## so a frame looks the same however it is reached.

@export var wind := Vector3.ZERO           # m/s, in the world
@export_range(0.0, 1.0) var gusts := 0.4
@export var trees: Array[NodePath] = []
var shot_time := 0.0:
	set(v):
		shot_time = v
		for m: ShaderMaterial in _made.values():
			m.set_shader_parameter("t", v)

const VERTEX_CODE := """
uniform vec3 wind;
uniform float gusts;
uniform float t;
uniform float high;                        // of the model, in its own units
void vertex() {
	vec3 foot = MODEL_MATRIX[3].xyz;
	float tall = max(high * length(MODEL_MATRIX[1].xyz), 0.01);
	float up = clamp((VERTEX.y - foot.y) / tall, 0.0, 1.0);
	float speed = length(wind.xz);
	vec2 to = wind.xz / max(speed, 0.001);
	float own = foot.x * 1.7 + foot.z * 2.3;
	float at = t - dot(foot.xz, to) / max(speed, 1.0);                         // a gust goes from tree to tree
	float gust = 0.6 * sin(at * 1.7) + 0.4 * sin(at * 2.9 + 1.0);
	float swing = sin(t * 10.0 / sqrt(tall) + own);                            // a tall tree swings slowly
	float lean = 0.0008 * speed * speed;
	lean = lean / (1.0 + 4.0 * lean) * (1.0 + 0.7 * gusts * gust + 0.4 * swing);
	float go = tall * lean * up * up;
	vec2 out_ = VERTEX.xz - foot.xz;
	float loose = min(length(out_) / tall, 0.5) * up;                          // leaves and twigs, not the trunk
	vec3 shake = vec3(sin(t * 7.3 + VERTEX.y * 2.1 + own), 0.6 * sin(t * 8.9 + VERTEX.x * 1.9 + VERTEX.z * 1.3), cos(t * 6.1 + VERTEX.x * 2.3));
	VERTEX.xz += to * go;
	VERTEX.y -= up > 0.0 ? 0.5 * go * go / (up * tall) : 0.0;                  // it bends, it does not get longer
	VERTEX += shake * (0.006 * speed * loose * sqrt(tall));
}
"""

static var _shaders := {}
var _made := {}


func _ready() -> void:
	add_to_group("shot_time")
	for path in trees:
		var tree := get_node_or_null(path)
		if tree == null:
			continue
		for mi: MeshInstance3D in tree.find_children("*", "MeshInstance3D", true, false):
			for s in mi.mesh.get_surface_count():
				var from := mi.get_active_material(s) as BaseMaterial3D
				if from != null:
					mi.set_surface_override_material(s, _swaying(from, mi.mesh))


func _swaying(from: BaseMaterial3D, mesh: Mesh) -> ShaderMaterial:
	var key := [from, mesh]
	if _made.has(key):
		return _made[key]
	var cut := from.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED
	var bumps := from.normal_enabled and from.normal_texture != null
	var code := "shader_type spatial;\nrender_mode world_vertex_coords, %s;\n" % ("cull_disabled" if from.cull_mode == BaseMaterial3D.CULL_DISABLED else "cull_back")
	code += VERTEX_CODE + """
uniform vec4 color : source_color;
uniform sampler2D color_map : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform sampler2D rough_map : filter_linear_mipmap, repeat_enable, hint_default_white;
uniform sampler2D bump_map : hint_normal, filter_linear_mipmap, repeat_enable;
uniform float rough;
uniform float metal;
uniform float bump;
uniform float cut_at;
void fragment() {
	vec4 c = color * texture(color_map, UV);
"""
	if from.vertex_color_use_as_albedo:
		code += "	c *= %s;\n" % ("vec4(mix(pow((COLOR.rgb + 0.055) / 1.055, vec3(2.4)), COLOR.rgb / 12.92, lessThan(COLOR.rgb, vec3(0.04045))), COLOR.a)" if from.vertex_color_is_srgb else "COLOR")
	code += "	vec3 r = texture(rough_map, UV).rgb;\n	ALBEDO = c.rgb;\n	ROUGHNESS = rough * r.g;\n	METALLIC = metal * r.b;\n"
	if bumps:
		code += "	NORMAL_MAP = texture(bump_map, UV).rgb;\n	NORMAL_MAP_DEPTH = bump;\n"
	if cut:
		code += "	ALPHA = c.a;\n	ALPHA_SCISSOR_THRESHOLD = cut_at;\n"
	code += "}\n"
	if not _shaders.has(code):
		_shaders[code] = Shader.new()
		_shaders[code].code = code
	var m := ShaderMaterial.new()
	m.shader = _shaders[code]
	var box := mesh.get_aabb()
	for one in [["wind", wind], ["gusts", gusts], ["t", shot_time], ["high", box.end.y], ["color", from.albedo_color], ["color_map", from.albedo_texture],
			["rough_map", from.roughness_texture], ["bump_map", from.normal_texture], ["rough", from.roughness], ["metal", from.metallic],
			["bump", from.normal_scale], ["cut_at", from.alpha_scissor_threshold]]:
		if one[1] != null:
			m.set_shader_parameter(one[0], one[1])
	_made[key] = m
	return m
