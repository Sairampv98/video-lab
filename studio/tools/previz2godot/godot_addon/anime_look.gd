extends RefCounted
## The anime look (cloud batch 15, docs/ANIME_FROM_CODE.md A1): characters drawn as cel animation on top of the usual lighting.
## shot_look.gd's `_look_anime` calls apply(); nothing else in shot_look.gd changes, so every other look renders as before.
##
## The lighting and the background come from the outdoor look when the shot has an outdoor palette, else from the pretty look.
## Then every character (a mesh under a lead, second or crowd object of the shot, or under a Skeleton3D, or under a node with
## the meta `cel` = true; `cel` = false leaves one out)
## gets two materials instead of its own:
##   cel : three flat tones from the key light only (shadow, middle, lit), with a slightly wavy edge between them so it looks
##         drawn, a small hard highlight, and its colour mostly kept under coloured light ("keep colour", meta `cel_keep`, 0..1).
##         The shadow tone is the character's own colour, darker and a little cooler, so a character never goes black;
##         a cast shadow takes it whole, so shadow speckle from the shadow map can't break the tones.
##   ink : the same mesh drawn again a little bigger, back faces only, in dark ink: a line about 3 px wide at 1080p
##         (meta `cel_ink_px`), the same width in pixels at any distance and any picture size.
## The key light is the brightest DirectionalLight3D; characters are moved to their own render layer and the other directional
## lights (the fills) stop lighting them, so the tones stay three.
## Options on the command line after --: --cel-keep F, --ink-px F, --pass mask (the mask for tools/paint.py, below).

const LAYER := 1 << 19            # render layer 20: characters only

const CEL := """
shader_type spatial;
render_mode ambient_light_disabled, specular_disabled;
uniform vec4 albedo : source_color = vec4(1.0);
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap, hint_default_white;
uniform bool use_vertex_colour = false;
uniform vec3 shadow_tint : source_color = vec3(0.62, 0.58, 0.78);
uniform float shadow = 0.42;          // the shadow tone, as a share of the lit one
uniform float middle = 0.72;          // the middle tone
uniform float to_middle = 0.04;       // light amount where shadow turns to middle
uniform float to_lit = 0.40;          // and where middle turns to lit
uniform float wave = 0.04;            // how far the edge between tones wanders
uniform float keep_colour = 0.6;
uniform float shine = 0.93;           // highlight where the reflected light is this close to the eye
uniform float shine_amount = 0.30;
varying vec3 world;
void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	vec3 c = albedo.rgb * texture(albedo_tex, UV).rgb;
	if (use_vertex_colour) { c *= OUTPUT_IS_SRGB ? mix(1.055 * pow(max(COLOR.rgb, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, COLOR.rgb * 12.92, lessThan(COLOR.rgb, vec3(0.0031308))) : COLOR.rgb; }
	ALBEDO = c;
	EMISSION = c * shadow_tint * 0.08;   // never quite black, even with no key light
}
void light() {
	float d = LIGHT_IS_DIRECTIONAL ? 1.0 : 0.0;    // point and spot lights don't break the tones
	float w = sin(world.x * 19.0 + sin(world.y * 11.0)) * sin(world.z * 15.0 + world.y * 9.0);
	float amount = dot(NORMAL, LIGHT) + w * wave;
	if (ATTENUATION < 0.5) { amount = min(amount, 0.0); }   // in a cast shadow: the shadow tone, all of it
	vec3 lc = LIGHT_COLOR / PI;
	lc = mix(lc, vec3(dot(lc, vec3(0.299, 0.587, 0.114))), keep_colour);
	vec3 tone = amount > to_lit ? lc : (amount > to_middle ? lc * middle : lc * shadow * shadow_tint);
	DIFFUSE_LIGHT += tone * d;
	float r = dot(reflect(-LIGHT, NORMAL), VIEW);
	SPECULAR_LIGHT += lc * (r > shine && amount > to_lit ? shine_amount : 0.0) * d;
}
"""

const INK := """
shader_type spatial;
render_mode unshaded, cull_front, shadows_disabled;
uniform vec4 ink : source_color = vec4(0.10, 0.07, 0.07, 1.0);
uniform float px = 3.0;               // line width in pixels of a 1080-high picture
void vertex() {
	vec4 clip = PROJECTION_MATRIX * (MODELVIEW_MATRIX * vec4(VERTEX, 1.0));
	vec3 n = normalize((MODELVIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec2 dir = (PROJECTION_MATRIX * vec4(n, 0.0)).xy * VIEWPORT_SIZE;
	float len = length(dir);
	if (len > 1e-6) {
		vec2 off = dir / len * px * (VIEWPORT_SIZE.y / 1080.0);    // pixels
		clip.xy += off / VIEWPORT_SIZE * 2.0 * clip.w;
	}
	POSITION = clip;
}
void fragment() {
	ALBEDO = ink.rgb;
}
"""

static var _cel_shader: Shader
static var _ink_shader: Shader


static func apply(look: Node, scene: Node) -> void:
	var pal: Dictionary = scene.get_meta("palette", {})
	if pal.has("outdoor"):
		look.call("_look_outdoor", scene)
	else:
		look.call("_look_pretty", scene)
	var args: Dictionary = look.get("args")
	var keep := float(args.get("cel-keep", 0.6))
	var ink_px := float(args.get("ink-px", 3.0))
	key_light_only(scene)
	for mi in scene.find_children("*", "MeshInstance3D", true, false):
		if is_character(mi):
			cel(mi, keep, ink_px)
	if args.get("pass", "beauty") == "mask":
		mask_pass(scene, ink_px)


## The mask for tools/paint.py (`--pass mask`): characters and their ink pure white, everything else (the set, trees, rain,
## the sky) pure black, so the painting filter knows what to leave alone. Same camera, same moves, same depth of field.
static func mask_pass(scene: Node, ink_px: float) -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color.BLACK
	env.ambient_light_source = Environment.AMBIENT_SOURCE_DISABLED
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	for we in scene.find_children("*", "WorldEnvironment", true, false):
		(we as WorldEnvironment).environment = env
	var black := StandardMaterial3D.new()
	black.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	black.albedo_color = Color.BLACK
	var white := StandardMaterial3D.new()
	white.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	white.albedo_color = Color.WHITE
	var ink := ShaderMaterial.new()
	ink.shader = _ink_shader if _ink_shader != null else _make_ink()
	ink.set_shader_parameter("px", ink_px)
	ink.set_shader_parameter("ink", Color.WHITE)
	white.next_pass = ink
	for g in scene.find_children("*", "GeometryInstance3D", true, false):
		(g as GeometryInstance3D).material_override = white if is_character(g) else black


static func _make_ink() -> Shader:
	_ink_shader = Shader.new(); _ink_shader.code = INK
	return _ink_shader


## Characters are lit by the brightest directional light only, so their tones stay three.
static func key_light_only(scene: Node) -> void:
	var suns: Array = scene.find_children("*", "DirectionalLight3D", true, false)
	var key: DirectionalLight3D = null
	for s in suns:
		if key == null or (s as DirectionalLight3D).light_energy > key.light_energy:
			key = s
	for s in suns:
		if s != key:
			(s as DirectionalLight3D).light_cull_mask &= ~LAYER


## A mesh is a character's when it sits under a shot object of a character group (lead, second or crowd: the meta
## `shot_group` that previz2godot.py writes) or under a Skeleton3D, unless a node above it says otherwise with the meta `cel`.
const CHARACTER_GROUPS := [4, 8, 9]

static func is_character(mi: Node) -> bool:
	var n := mi
	var found := false
	while n != null:
		if n.has_meta("cel"):
			return bool(n.get_meta("cel"))
		if n is Skeleton3D or (n.has_meta("shot_group") and int(n.get_meta("shot_group")) in CHARACTER_GROUPS):
			found = true
		n = n.get_parent()
	return found


static func _meta_up(mi: Node, key: String, fallback: float) -> float:
	var n := mi
	while n != null:
		if n.has_meta(key):
			return float(n.get_meta(key))
		n = n.get_parent()
	return fallback


## Give one mesh the cel and ink materials, keeping each surface's own colour, texture and vertex colours.
static func cel(mi: MeshInstance3D, keep: float, ink_px: float) -> void:
	if _cel_shader == null:
		_cel_shader = Shader.new(); _cel_shader.code = CEL
		_ink_shader = Shader.new(); _ink_shader.code = INK
	if mi.mesh == null:
		return
	keep = _meta_up(mi, "cel_keep", keep)
	ink_px = _meta_up(mi, "cel_ink_px", ink_px)
	var ink := ShaderMaterial.new()
	ink.shader = _ink_shader
	ink.set_shader_parameter("px", ink_px)
	for s in mi.mesh.get_surface_count():
		var old := mi.get_active_material(s)
		var m := ShaderMaterial.new()
		m.shader = _cel_shader
		m.set_shader_parameter("keep_colour", keep)
		if old is BaseMaterial3D:
			var b := old as BaseMaterial3D
			m.set_shader_parameter("albedo", b.albedo_color)
			if b.albedo_texture != null:
				m.set_shader_parameter("albedo_tex", b.albedo_texture)
			m.set_shader_parameter("use_vertex_colour", b.vertex_color_use_as_albedo)
		m.next_pass = ink
		mi.set_surface_override_material(s, m)
	mi.layers = LAYER
