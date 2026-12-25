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
##         The shadow tone is the character's own colour, a little darker, with its hue kept (batch 26: it was darker and
##         purple), so a character never goes black; a cast shadow takes it whole, so shadow speckle from the shadow map
##         can't break the tones.
##         A texture made from photos is calmed (batch 26): each point of it is the average of a small disc around it, `calm`
##         texels across (meta `cel_calm`, default 8 for a textured surface, 0 = as it is), so fine detail goes and the
##         patches of colour stay; `--cel-levels N` also rounds its brightness to N steps (fewer colours; 0 = off).
##   ink : the same mesh drawn again a little bigger, back faces only, in dark ink: a line about 3 px wide at 1080p
##         (meta `cel_ink_px`), the same width in pixels at any distance and any picture size. It is pushed back from the
##         camera by `ink_depth` metres (meta `cel_ink_depth`, default 0.06), so it shows only along the outline and where a
##         part stands really in front of another (an arm across the chest), not in folds, fingers and the inside of a hand.
## The key light is the brightest DirectionalLight3D; characters are moved to their own render layer and the other directional
## lights (the fills) stop lighting them, so the tones stay three.
## Options on the command line after --: --cel-keep F, --ink-px F, --ink-depth F, --cel-calm F, --cel-levels N, --cel-shadow F,
## --pass mask (the mask for tools/paint.py, below).

const LAYER := 1 << 19            # render layer 20: characters only

const CEL := """
shader_type spatial;
render_mode ambient_light_disabled, specular_disabled;
uniform vec4 albedo : source_color = vec4(1.0);
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap, hint_default_white;
uniform bool use_vertex_colour = false;
uniform vec3 shadow_tint : source_color = vec3(0.97, 0.97, 1.0);   // nearly grey: the shadow keeps the character's hue
uniform float shadow = 0.62;          // the shadow tone, as a share of the lit one
uniform float middle = 0.82;          // the middle tone
uniform float calm = 0.0;             // texture: average over a disc this many texels across (0: as it is)
uniform float levels = 0.0;           // texture: brightness rounded to this many steps (0: off)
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
// The texture, calmed: the average of 13 points on a disc `calm` texels across, then the brightness in `levels` steps with
// the colour kept.
vec3 calmed(vec2 uv) {
	if (calm <= 0.0) { return texture(albedo_tex, uv).rgb; }
	vec2 t = calm * 0.5 / vec2(textureSize(albedo_tex, 0));
	vec3 sum = texture(albedo_tex, uv).rgb;
	for (int i = 0; i < 12; i++) {
		float a = float(i) * 2.39996;                       // golden angle: points spread evenly over the disc
		float r = sqrt((float(i) + 0.5) / 12.0);
		sum += texture(albedo_tex, uv + vec2(cos(a), sin(a)) * r * t).rgb;
	}
	vec3 c = sum / 13.0;
	if (levels >= 2.0) {
		float y = max(dot(c, vec3(0.299, 0.587, 0.114)), 1e-4);
		float q = (floor(y * levels) + 0.5) / levels;
		c = clamp(c * (q / y), 0.0, 1.0);
	}
	return c;
}
void fragment() {
	vec3 c = albedo.rgb * calmed(UV);
	if (use_vertex_colour) { c *= COLOR.rgb; }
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
uniform float depth = 0.06;           // pushed back from the camera this far (m): ink only where the depth really jumps
void vertex() {
	vec4 view = MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	view.xyz += normalize(view.xyz) * depth;                    // away from the eye; the outline still shows over what is far behind
	vec4 clip = PROJECTION_MATRIX * view;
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
	var opts := {"ink_depth": float(args.get("ink-depth", 0.06)), "calm": float(args.get("cel-calm", 8.0)),
		"levels": float(args.get("cel-levels", 0.0)), "shadow": float(args.get("cel-shadow", 0.62))}
	key_light_only(scene)
	for mi in scene.find_children("*", "MeshInstance3D", true, false):
		if is_character(mi):
			cel(mi, keep, ink_px, opts)
	if args.get("pass", "beauty") == "mask":
		mask_pass(scene, ink_px)


## The mask for tools/paint.py (`--pass mask`): characters and their ink pure white, everything else (the set, trees, rain,
## the sky) pure black, so the painting filter knows what to leave alone. Same camera, same moves, same depth of field.
## A mesh whose own shader moves its points keeps that shader's movement and only its colour changes (batch 28).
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
		var k: bool = is_character(g)
		var moved := _moved_by_shader(g as GeometryInstance3D)
		if moved == null:
			(g as GeometryInstance3D).material_override = white if k else black
		else:
			# batch 28: a mesh whose points its own shader moves (rain, and later hair and replayed cloth) keeps that movement
			# and changes only its colour, so its mask is where the picture shows it
			(g as GeometryInstance3D).material_override = mask_material(moved, Color.WHITE if k else Color.BLACK)


## The ShaderMaterial of a mesh whose spatial shader has its own vertex() (it may move the points), or null.
static func _moved_by_shader(g: GeometryInstance3D) -> ShaderMaterial:
	var mats: Array = [g.material_override]
	if g is MeshInstance3D and (g as MeshInstance3D).mesh != null:
		for s in (g as MeshInstance3D).mesh.get_surface_count():
			mats.append((g as MeshInstance3D).get_active_material(s))
	elif g is MultiMeshInstance3D and (g as MultiMeshInstance3D).multimesh != null and (g as MultiMeshInstance3D).multimesh.mesh != null:
		var mm: Mesh = (g as MultiMeshInstance3D).multimesh.mesh
		for s in mm.get_surface_count():
			mats.append(mm.surface_get_material(s))
	for m in mats:
		if m is ShaderMaterial and (m as ShaderMaterial).shader != null and (m as ShaderMaterial).shader != _cel_shader:   # the cel shader moves nothing
			var code: String = (m as ShaderMaterial).shader.code
			if code.contains("shader_type spatial") and code.contains("void vertex("):
				return m
	return null


static var _mask_shaders := {}

## A copy of the material (all its parameters) whose shader keeps everything but draws one flat colour: unshaded, no light(),
## and the colour written last in fragment(), so the vertex movement and any ALPHA or discard that shapes it stay.
static func mask_material(m: ShaderMaterial, colour: Color) -> ShaderMaterial:
	var key := "%d_%s" % [m.shader.get_instance_id(), colour.to_html()]
	if not _mask_shaders.has(key):
		var sh := Shader.new()
		sh.code = mask_code(m.shader.code, colour)
		_mask_shaders[key] = sh
	var out: ShaderMaterial = m.duplicate()
	out.shader = _mask_shaders[key]
	out.next_pass = null
	return out


static func mask_code(code: String, colour: Color) -> String:
	var c := _cut_function(code, "light")
	var rm := RegEx.create_from_string("render_mode\\s+([^;]*);")
	var hit := rm.search(c)
	if hit == null:
		c = c.replace("shader_type spatial;", "shader_type spatial;\nrender_mode unshaded;")
	elif not hit.get_string(1).contains("unshaded"):
		c = c.substr(0, hit.get_start(1)) + "unshaded, " + c.substr(hit.get_start(1))
	var col := "vec3(%.1f, %.1f, %.1f)" % [colour.r, colour.g, colour.b]
	var f := c.find("void fragment()")
	if f < 0:
		return c + "\nvoid fragment() { ALBEDO = %s; }\n" % col
	var end := _closing_brace(c, c.find("{", f))
	return c.substr(0, end) + "\tALBEDO = %s; EMISSION = vec3(0.0);\n" % col + c.substr(end)


## the text without the function `void NAME(...) { ... }`
static func _cut_function(code: String, name: String) -> String:
	var at := code.find("void %s(" % name)
	if at < 0:
		return code
	var end := _closing_brace(code, code.find("{", at))
	return code.substr(0, at) + code.substr(end + 1)


## where the brace that closes the one at `open` stands
static func _closing_brace(code: String, open: int) -> int:
	var depth := 0
	for i in range(open, code.length()):
		var ch := code[i]
		if ch == "{":
			depth += 1
		elif ch == "}":
			depth -= 1
			if depth == 0:
				return i
	return code.length()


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
## opts: ink_depth (m), calm (texels, only for a surface with a texture), levels, shadow; each can be set per character by the
## meta cel_ink_depth, cel_calm, cel_levels, cel_shadow.
static func cel(mi: MeshInstance3D, keep: float, ink_px: float, opts: Dictionary = {}) -> void:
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
	ink.set_shader_parameter("depth", _meta_up(mi, "cel_ink_depth", float(opts.get("ink_depth", 0.06))))
	var calm := _meta_up(mi, "cel_calm", float(opts.get("calm", 8.0)))
	var levels := _meta_up(mi, "cel_levels", float(opts.get("levels", 0.0)))
	var shade := _meta_up(mi, "cel_shadow", float(opts.get("shadow", 0.62)))
	for s in mi.mesh.get_surface_count():
		var old := mi.get_active_material(s)
		var m := ShaderMaterial.new()
		m.shader = _cel_shader
		m.set_shader_parameter("keep_colour", keep)
		m.set_shader_parameter("shadow", shade)
		if old is BaseMaterial3D:
			var b := old as BaseMaterial3D
			m.set_shader_parameter("albedo", b.albedo_color)
			if b.albedo_texture != null:
				m.set_shader_parameter("albedo_tex", b.albedo_texture)
				m.set_shader_parameter("calm", calm)          # only a textured surface is calmed
				m.set_shader_parameter("levels", levels)
			m.set_shader_parameter("use_vertex_colour", b.vertex_color_use_as_albedo)
		m.next_pass = ink
		mi.set_surface_override_material(s, m)
	mi.layers = LAYER
