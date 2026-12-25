extends RefCounted
## Colours that sit in the points of a mesh, shown right in the Compatibility renderer. A GLB keeps them as linear light. Forward+ and
## Mobile work in linear light too, but Compatibility works in sRGB and takes them as they are: skin (0.67, 0.52, 0.47) came out as
## (0.41, 0.24, 0.19), a dark red hand on an arm with a picture on it. Here such a surface gets a shader that does what a GLB's
## material does, with the change from linear to sRGB in front. The mesh stays as it is, because cloth and hair read those numbers as
## data. Whoever does not paint with them has switched vertex_color_use_as_albedo off, and is left alone.

const CODE := """
uniform vec4 colour : source_color;
uniform sampler2D colour_map : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform sampler2D rough_map : filter_linear_mipmap, repeat_enable, hint_default_white;
uniform sampler2D metal_map : filter_linear_mipmap, repeat_enable, hint_default_white;
uniform sampler2D bump_map : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D glow_map : source_color, filter_linear_mipmap, repeat_enable, hint_default_white;
uniform vec4 glow : source_color;
uniform float rough;
uniform float metal;
uniform float specular;
uniform float bump;
uniform float cut_at;
uniform vec3 uv_scale;
uniform vec3 uv_offset;
void vertex() {
	UV = UV * uv_scale.xy + uv_offset.xy;
	if (OUTPUT_IS_SRGB) {
		COLOR.rgb = mix(1.055 * pow(max(COLOR.rgb, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, COLOR.rgb * 12.92, lessThan(COLOR.rgb, vec3(0.0031308)));
	}
}
void fragment() {
	vec4 c = colour * texture(colour_map, UV) * COLOR;
	ALBEDO = c.rgb;
	ROUGHNESS = rough * texture(rough_map, UV).g;
	METALLIC = metal * texture(metal_map, UV).b;
	SPECULAR = specular;
"""
static var _shaders := {}      # code -> shader
static var _made := {}         # material -> the one that takes its place


## every surface below `root` that is painted with its points' colours; gives how many materials were replaced
static func fix(root: Node) -> int:
	if RenderingServer.get_current_rendering_method() != "gl_compatibility":
		return 0
	var before := _made.size()
	for m in root.find_children("*", "MeshInstance3D", true, false):
		var mi := m as MeshInstance3D
		if mi.mesh == null:
			continue
		for i in mi.mesh.get_surface_count():
			var from := mi.get_active_material(i) as BaseMaterial3D
			if from == null or not from.vertex_color_use_as_albedo or from.vertex_color_is_srgb or from.shading_mode == BaseMaterial3D.SHADING_MODE_UNSHADED:
				continue
			if not _made.has(from):
				_made[from] = like(from)
			if mi.material_override == from:
				mi.material_override = _made[from]
			else:
				mi.set_surface_override_material(i, _made[from])
	return _made.size() - before


## a material that looks like `from`, a GLB's material as Godot imports it
static func like(from: BaseMaterial3D) -> ShaderMaterial:
	var code := "shader_type spatial;\nrender_mode %s;\n" % ["cull_back", "cull_front", "cull_disabled"][from.cull_mode] + CODE
	if from.normal_enabled:
		code += "	NORMAL_MAP = texture(bump_map, UV).rgb;\n	NORMAL_MAP_DEPTH = bump;\n"
	if from.emission_enabled:
		code += "	EMISSION = glow.rgb * texture(glow_map, UV).rgb;\n"
	if from.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
		code += "	ALPHA = c.a;\n"
		if from.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR:
			code += "	ALPHA_SCISSOR_THRESHOLD = cut_at;\n"
	code += "}\n"
	if not _shaders.has(code):
		_shaders[code] = Shader.new()
		_shaders[code].code = code
	var m := ShaderMaterial.new()
	m.shader = _shaders[code]
	m.render_priority = from.render_priority
	var with := {"colour": from.albedo_color, "colour_map": from.albedo_texture, "rough_map": from.roughness_texture, "metal_map": from.metallic_texture, "bump_map": from.normal_texture,
		"glow_map": from.emission_texture, "glow": from.emission * from.emission_energy_multiplier, "rough": from.roughness, "metal": from.metallic, "specular": from.metallic_specular,
		"bump": from.normal_scale, "cut_at": from.alpha_scissor_threshold, "uv_scale": from.uv1_scale, "uv_offset": from.uv1_offset}
	for k in with:
		if with[k] != null:
			m.set_shader_parameter(k, with[k])
	return m
