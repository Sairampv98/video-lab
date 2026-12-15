# DSA studio shot player for Godot 4.8.
#
# Loads a GLB and a shot list (the same shots_epNN.json the Blender and three.js players use) at run time,
# plays one shot frame by frame, and quits after the last frame, so Movie Maker records exactly that shot.
# The look (Environment, CameraAttributes, light, floor, material overrides) is a swappable layer: it is read
# from looks/<name>/look.json and the .tres files next to it, never written into this script.
#
# Run (Movie Maker writes every frame, however slow):
#   godot --path project --rendering-method forward_plus --write-movie out.avi --fixed-fps 24 --resolution 1920x1080 \
#         -- --shot hero --look pretty
# Options after "--":
#   --shot ID            shot id from the shot list (default hero)
#   --look NAME          looks/NAME/look.json (default plain)
#   --shots PATH         shot list JSON (default res://assets/shots_ep01.json); its "glb" is relative to it
#   --glb PATH           override the GLB
#   --exposure F --ambient F --sun F --floor-y F --no-floor   tweak the look without editing it
#   --pass beauty|alpha|depth   alpha: transparent background, no floor; depth: linear depth as grey (near = white)
#   --from N --to N      render only frames N..M of the shot (1-based, inclusive), for resumable chunks
#   --hold N             extra frames to hold the last pose (default 0)
#   --hud PATH           2D text drawn by Godot itself over the 3D (titles, state cards), timed per frame (phase 2)
#   --no-post --no-fog --no-particles   switch single fx of the look off (the M02 comp adds grain/vignette in Natron)
# Phase 2 adds the look's optional "fx" block (ideas from the owner's flythrough.gd): procedural night sky,
# volumetric fog with spot-light shafts, a glossy floor with a glowing grid (screen-space reflections), dust motes,
# a spark ring, a lens post shader (fringe, vignette, grain) and a hand-held drift with banking on the camera.
# A shot may set "cam_interp": "hermite" (smooth curve through the keys) and "emit" tracks (glowing materials).
extends Node3D

var args := {}
var shot := {}
var frame := 1
var last := 1
var cam: Camera3D
var sun: DirectionalLight3D
var model: Node3D
var base := {}            # node -> {world, scale, quat}
var tracks := {}          # "dloc" / "scale" / "drot" -> {node name: [[frame, value], ...]}
var mat_tracks := {}      # material name -> [[frame, rgba], ...]
var mats := {}            # material name -> [materials]
var cam_keys := {}
var linear_cam := false
var cam_attr: CameraAttributesPractical
var look := {}
var fx := {}
var post: ShaderMaterial
var sparks: GPUParticles3D
var spark_ring: MeshInstance3D
var spots: Array = []
var emit_tracks := {}     # material name -> [[frame, energy], ...]
var hud_items: Array = []
var fps := 24.0

func _ready() -> void:
	_parse_args()
	var shots_path: String = args.get("shots", "res://assets/shots_ep01.json")
	var spec: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(shots_path))
	for s in spec["shots"]:
		if s["id"] == args.get("shot", "hero"):
			shot = s
	if shot.is_empty():
		push_error("no shot " + str(args.get("shot")))
		get_tree().quit(2)
		return
	var glb_spec: String = spec["glb"]
	var glb: String = args.get("glb", glb_spec if glb_spec.is_absolute_path() else shots_path.get_base_dir().path_join(glb_spec))
	model = _load_glb(glb)
	add_child(model)
	_collect(model)
	_setup_look()
	_setup_tracks()
	_setup_fx()
	_setup_hud()
	frame = int(args.get("from", 1))
	last = int(args.get("to", int(shot["frames"]))) + int(args.get("hold", 0))
	Engine.max_fps = 0
	print("shot %s: frames %d..%d at %d fps, look %s, pass %s, renderer %s" % [shot["id"], frame, last, int(shot["fps"]),
		args.get("look", "plain"), args.get("pass", "beauty"), RenderingServer.get_current_rendering_method()])
	_apply(frame)

func _process(_delta: float) -> void:
	# Movie Maker calls _process once per written frame. The frame drawn now shows the pose set last time.
	frame += 1
	if frame > last:
		get_tree().quit()
		return
	_apply(frame)

# ---------------------------------------------------------------- arguments
func _parse_args() -> void:
	var a := OS.get_cmdline_user_args()
	var i := 0
	while i < a.size():
		var k: String = a[i].trim_prefix("--")
		if i + 1 < a.size() and not a[i + 1].begins_with("--"):
			args[k] = a[i + 1]
			i += 2
		else:
			args[k] = true
			i += 1

# ---------------------------------------------------------------- model
func _load_glb(path: String) -> Node3D:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	var err := doc.append_from_file(path, state)
	if err != OK:
		push_error("cannot load " + path)
		get_tree().quit(3)
	return doc.generate_scene(state)

func _collect(n: Node) -> void:
	if n is Node3D:
		base[n] = {"world": n.global_position, "scale": n.scale, "quat": n.quaternion}
	if n is MeshInstance3D:
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		for s in n.mesh.get_surface_count():
			var m: Material = n.get_active_material(s)
			if m:
				if not mats.has(m.resource_name):
					mats[m.resource_name] = []
				if not mats[m.resource_name].has(m):
					mats[m.resource_name].append(m)
	for c in n.get_children():
		_collect(c)

func _node(name: String) -> Node3D:
	var n := model.find_child(name, true, false)
	if n == null:
		n = model.find_child(name.replace(".", ""), true, false)
	return n as Node3D

# Blender (Z up) to Godot (Y up): (x, y, z) -> (x, z, -y), as in the three.js player.
func _g(v: Array) -> Vector3:
	return Vector3(v[0], v[2], -v[1])

# ---------------------------------------------------------------- look (swappable layer)
func _setup_look() -> void:
	var name: String = args.get("look", "plain")
	var dir := "res://looks/" + name
	look = JSON.parse_string(FileAccess.get_file_as_string(dir + "/look.json"))
	var pass_name: String = args.get("pass", "beauty")
	var we := WorldEnvironment.new()
	var env: Environment = load(dir + "/" + look["environment"]).duplicate()
	if args.has("exposure"):
		env.tonemap_exposure = float(args["exposure"])
	if args.has("ambient"):
		env.ambient_light_energy = float(args["ambient"])
	cam_attr = load(dir + "/" + look["camera_attributes"]).duplicate() if look.has("camera_attributes") else null
	if pass_name == "alpha":
		env.background_mode = Environment.BG_CLEAR_COLOR
		get_viewport().transparent_bg = true
		env.fog_enabled = false
	# Compatibility (OpenGL) lights the same scene brighter than Forward+: a look may scale its lights for it.
	var light_scale := 1.0
	if RenderingServer.get_current_rendering_method() == "gl_compatibility":
		light_scale = float(look.get("compat_light_scale", 1.0))
	env.ambient_light_energy *= light_scale
	we.environment = env
	add_child(we)
	sun = DirectionalLight3D.new()
	var s: Dictionary = look.get("sun", {})
	sun.light_energy = float(args.get("sun", s.get("energy", 0.6))) * light_scale
	sun.shadow_enabled = true
	sun.light_angular_distance = s.get("angular_distance", 0.0)
	sun.shadow_blur = s.get("shadow_blur", 1.0)
	sun.directional_shadow_max_distance = s.get("shadow_distance", 60.0)
	sun.light_color = Color(s.get("color", "#ffffff"))
	var d: Array = s.get("from", [-8, -10, 18])               # direction the light comes from, Blender axes
	add_child(sun)
	sun.look_at_from_position(_g(d), Vector3.ZERO, Vector3.UP)
	# floor that catches shadows; with fog in the environment it fades into the background
	if look.has("floor") and not args.has("no-floor") and pass_name != "alpha":
		var f := MeshInstance3D.new()
		var pm := PlaneMesh.new()
		pm.size = Vector2(400, 400)
		f.mesh = pm
		f.material_override = load(dir + "/" + look["floor"]["material"])
		f.position = Vector3(0, float(args.get("floor-y", look["floor"].get("y", -1.0))), 0)
		f.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(f)
	# material overrides: keep each GLB material's colour, take everything else from the override
	for pattern in look.get("material_overrides", {}):
		var ov: Material = load(dir + "/" + look["material_overrides"][pattern])
		for mname in mats:
			if mname.match(pattern):
				_override_material(mname, ov)
	# per-node materials (phase 2): e.g. pointer and tick labels drawn light on a dark stage, without touching
	# the cell numbers that share the GLB's Mat_Ink
	for pattern in look.get("node_materials", {}):
		var nd: Dictionary = look["node_materials"][pattern]
		var nm := StandardMaterial3D.new()
		nm.albedo_color = Color(nd.get("color", "#ffffff"))
		nm.roughness = float(nd.get("roughness", 0.6))
		if nd.has("emission"):
			nm.emission_enabled = true
			nm.emission = nm.albedo_color
			nm.emission_energy_multiplier = float(nd["emission"])
		for mi in model.find_children(pattern, "MeshInstance3D", true, false):
			mi.material_override = nm
	cam = Camera3D.new()
	cam.keep_aspect = Camera3D.KEEP_WIDTH
	cam.near = 0.1
	cam.far = 400.0
	if cam_attr:
		cam.attributes = cam_attr
	add_child(cam)
	cam.current = true
	if pass_name == "depth":
		_add_depth_quad()

func _override_material(mname: String, ov: Material) -> void:
	var list: Array = mats[mname]
	var fresh := []
	for m in list:
		var n: BaseMaterial3D = ov.duplicate()
		n.resource_name = mname
		if m is BaseMaterial3D:
			n.albedo_color = m.albedo_color
		fresh.append(n)
		_replace_material(model, m, n)
	mats[mname] = fresh

func _replace_material(n: Node, old: Material, new: Material) -> void:
	if n is MeshInstance3D:
		for s in n.mesh.get_surface_count():
			if n.get_active_material(s) == old:
				n.set_surface_override_material(s, new)
	for c in n.get_children():
		_replace_material(c, old, new)

func _add_depth_quad() -> void:
	# A quad glued in front of the camera; its shader reads the depth buffer and writes linear depth as grey.
	var q := MeshInstance3D.new()
	var qm := QuadMesh.new()
	qm.size = Vector2(2, 2)
	qm.flip_faces = true
	q.mesh = qm
	q.extra_cull_margin = 16384.0
	var sm := ShaderMaterial.new()
	sm.shader = load("res://passes/depth.gdshader")
	q.material_override = sm
	cam.add_child(q)

# ---------------------------------------------------------------- animation
func _setup_tracks() -> void:
	for n in shot.get("hide", []):
		var o := _node(n)
		if o:
			o.visible = false
	for p in ["dloc", "scale", "drot"]:
		tracks[p] = {}
	for k in shot.get("keys", []):
		var name: String = k[0]
		var prop: String = k[1]
		if not tracks.has(prop):
			continue
		if not tracks[prop].has(name):
			tracks[prop][name] = {}
		tracks[prop][name][int(k[3])] = k[2]          # last key per frame wins
	for prop in tracks:
		for name in tracks[prop]:
			tracks[prop][name] = _sorted(tracks[prop][name])
	var mt := {}
	for m in shot.get("mat", []):
		if not mt.has(m[0]):
			mt[m[0]] = {}
		var v = m[1]
		if typeof(v) == TYPE_STRING and v == "base":
			var mm = mats.get(m[0], [])
			if mm.is_empty():
				continue
			var c: Color = mm[0].albedo_color.srgb_to_linear()
			v = [c.r, c.g, c.b, 1.0]
		mt[m[0]][int(m[2])] = v
	for name in mt:
		mat_tracks[name] = _sorted(mt[name])
	for e in shot.get("emit", []):
		if not emit_tracks.has(e[0]):
			emit_tracks[e[0]] = {}
		emit_tracks[e[0]][int(e[2])] = float(e[1])
	for name in emit_tracks:
		emit_tracks[name] = _sorted(emit_tracks[name])
	fps = float(shot.get("fps", 24))
	cam_keys = {"loc": [], "tgt": [], "lens": []}
	for c in shot["cam"]:
		cam_keys["loc"].append([int(c[0]), c[1]])
		cam_keys["tgt"].append([int(c[0]), c[2]])
		cam_keys["lens"].append([int(c[0]), c[3]])
	linear_cam = shot.get("ease", "") == "linear"

func _sorted(d: Dictionary) -> Array:
	var ks := d.keys()
	ks.sort()
	var out := []
	for k in ks:
		out.append([k, d[k]])
	return out

func _ease(t: float) -> float:
	return t * t * (3.0 - 2.0 * t)

func _sample(keys: Array, f: float, linear := false):
	if f <= keys[0][0]:
		return keys[0][1]
	if f >= keys[-1][0]:
		return keys[-1][1]
	var i := 0
	while keys[i + 1][0] < f:
		i += 1
	var f0: float = keys[i][0]
	var f1: float = keys[i + 1][0]
	var t := 1.0 if f1 == f0 else (f - f0) / (f1 - f0)
	if not linear:
		t = _ease(t)
	var a = keys[i][1]
	var b = keys[i + 1][1]
	if typeof(a) == TYPE_ARRAY:
		var r := []
		for k in a.size():
			r.append(a[k] + (b[k] - a[k]) * t)
		return r
	return a + (b - a) * t

func _apply(f: int) -> void:
	for name in tracks["dloc"]:
		var o := _node(name)
		if o:
			o.global_position = base[o]["world"] + _g(_sample(tracks["dloc"][name], f))
	for name in tracks["scale"]:
		var o := _node(name)
		if o:
			var s: Array = _sample(tracks["scale"][name], f)
			o.scale = base[o]["scale"] * Vector3(s[0], s[2], s[1])
	for name in tracks["drot"]:
		var o := _node(name)
		if o:
			var r: Array = _sample(tracks["drot"][name], f)
			var q := Quaternion.from_euler(Vector3(deg_to_rad(r[0]), deg_to_rad(r[2]), -deg_to_rad(r[1])))
			o.quaternion = q * base[o]["quat"]
	for name in mat_tracks:
		var c: Array = _sample(mat_tracks[name], f)
		for m in mats.get(name, []):
			if m is BaseMaterial3D:
				m.albedo_color = Color(c[0], c[1], c[2]).linear_to_srgb()
	for name in emit_tracks:
		var en: float = _sample(emit_tracks[name], f)
		for m in mats.get(name, []):
			if m is BaseMaterial3D:
				m.emission_enabled = en > 0.001
				m.emission = m.albedo_color
				m.emission_energy_multiplier = en
	var herm: bool = shot.get("cam_interp", "") == "hermite"
	var lens: float = _herm(cam_keys["lens"], f) if herm else _sample(cam_keys["lens"], f, linear_cam)
	cam.fov = rad_to_deg(2.0 * atan(18.0 / lens))           # 36 mm wide sensor, horizontal field of view
	var pos := _g(_herm(cam_keys["loc"], f)) if herm else _g(_sample(cam_keys["loc"], f, linear_cam))
	var tgt := _g(_herm(cam_keys["tgt"], f)) if herm else _g(_sample(cam_keys["tgt"], f, linear_cam))
	var roll := 0.0
	if fx.has("drift"):
		# hand-held drift (owner's flythrough): small sines in screen space, plus banking into sideways curves
		var t := f / fps
		var dr: Dictionary = fx["drift"]
		var amp := float(dr.get("amp", 0.03))
		var fwd := (tgt - pos).normalized()
		var right := fwd.cross(Vector3.UP).normalized()
		pos += right * (sin(t * 1.7) * amp + sin(t * 4.1) * amp * 0.4) + Vector3.UP * sin(t * 2.3) * amp * 0.8
		if herm:
			var acc := (_g(_herm(cam_keys["loc"], f + 1.0)) - 2.0 * _g(_herm(cam_keys["loc"], f)) + _g(_herm(cam_keys["loc"], f - 1.0))) * fps * fps
			roll = clampf(-acc.dot(right) * float(dr.get("bank", 0.02)), -0.12, 0.12)
	var up := Vector3.UP.rotated((tgt - pos).normalized(), roll) if roll != 0.0 else Vector3.UP
	cam.look_at_from_position(pos, tgt, up)
	if post:
		post.set_shader_parameter("frame", float(f))
	if sparks:
		var on: bool = f >= int(fx["sparks"].get("from", 0)) and f <= int(fx["sparks"].get("to", 1000000))
		sparks.emitting = on
		spark_ring.visible = on
		if on:
			var tt := (f - int(fx["sparks"].get("from", 0))) / fps
			spark_ring.rotation = Vector3(0.0, tt * 1.4, 0.0)
			spark_ring.scale = Vector3.ONE * (minf(1.0, tt * 3.0) * (1.0 + 0.06 * sin(tt * 5.0)))
	for i in spots.size():
		spots[i].light_energy = float(fx["spots"][i].get("energy", 12.0)) * (1.0 + 0.12 * sin(f / fps * 2.0 + i * 2.0))
	_update_hud(f / fps)
	if cam_attr and look.get("focus_on_target", false):
		var dist := pos.distance_to(tgt)                     # depth of field: keep the camera's target sharp
		if shot.has("dof_amount"):              # [[frame, amount], ...]: e.g. blur the set behind a title
			cam_attr.dof_blur_amount = _sample(shot["dof_amount"], f)
		var ff: Array = shot.get("focus", [look.get("focus_near", 3.0), look.get("focus_far", 3.0)])
		if shot.has("focus_keys"):              # [[frame, [near, far]], ...] around the target distance
			ff = _sample(shot["focus_keys"], f)
		cam_attr.dof_blur_far_distance = dist + float(ff[1])
		cam_attr.dof_blur_near_distance = max(0.3, dist - float(ff[0]))

# ---------------------------------------------------------------- phase 2: smooth camera, fx layer, HUD
# Hermite curve through the keys (zero speed at the first and last key), timed by frame: the camera glides
# through every key instead of easing to a stop at each one.
func _herm(keys: Array, f: float):
	if keys.size() == 1 or f <= keys[0][0]:
		return keys[0][1]
	if f >= keys[-1][0]:
		return keys[-1][1]
	var i := 0
	while keys[i + 1][0] < f:
		i += 1
	var h: float = keys[i + 1][0] - keys[i][0]
	var s: float = (f - keys[i][0]) / h
	var s2 := s * s
	var s3 := s2 * s
	var a = keys[i][1]
	var b = keys[i + 1][1]
	var scalar := typeof(a) != TYPE_ARRAY
	var out := []
	var n: int = 1 if scalar else a.size()
	for k in n:
		var p0: float = a if scalar else a[k]
		var p1: float = b if scalar else b[k]
		var m0 := _tan(keys, i, k, scalar) * h
		var m1 := _tan(keys, i + 1, k, scalar) * h
		out.append((2*s3 - 3*s2 + 1) * p0 + (s3 - 2*s2 + s) * m0 + (-2*s3 + 3*s2) * p1 + (s3 - s2) * m1)
	return out[0] if scalar else out

func _tan(keys: Array, i: int, k: int, scalar: bool) -> float:
	if i == 0 or i == keys.size() - 1:
		return 0.0
	var v := func(j): return keys[j][1] if scalar else keys[j][1][k]
	var a: float = (v.call(i) - v.call(i - 1)) / (keys[i][0] - keys[i - 1][0])
	var b: float = (v.call(i + 1) - v.call(i)) / (keys[i + 1][0] - keys[i][0])
	return (a + b) * 0.5

func _setup_fx() -> void:
	fx = look.get("fx", {}).duplicate(true)
	for k in shot.get("fx", {}):           # a shot may move or replace any fx entry (spots, dust, sparks ...)
		fx[k] = shot["fx"][k]
	for k in shot.get("fx_off", []):
		fx.erase(k)
	if fx.is_empty():
		return
	var pass_name: String = args.get("pass", "beauty")
	var env: Environment = null
	for c in get_children():
		if c is WorldEnvironment:
			env = c.environment
	if fx.has("sky") and pass_name != "alpha":
		var sky := Sky.new()
		var sm := ProceduralSkyMaterial.new()
		var sk: Dictionary = fx["sky"]
		sm.sky_top_color = Color(sk["top"]); sm.sky_horizon_color = Color(sk["horizon"])
		sm.ground_horizon_color = Color(sk.get("ground_horizon", sk["horizon"])); sm.ground_bottom_color = Color(sk.get("ground", sk["top"]))
		sm.sky_energy_multiplier = float(sk.get("energy", 1.0)); sm.ground_energy_multiplier = float(sk.get("energy", 1.0))
		sky.sky_material = sm
		env.background_mode = Environment.BG_SKY
		env.sky = sky
	if fx.has("fog") and pass_name == "beauty" and not args.has("no-fog"):
		var fg: Dictionary = fx["fog"]
		env.volumetric_fog_enabled = true
		env.volumetric_fog_density = float(fg.get("density", 0.02))
		env.volumetric_fog_albedo = Color(fg.get("albedo", "#d9d9f2"))
		env.volumetric_fog_anisotropy = float(fg.get("anisotropy", 0.55))
		env.volumetric_fog_length = float(fg.get("length", 60.0))
		env.volumetric_fog_ambient_inject = float(fg.get("ambient_inject", 0.3))
		env.volumetric_fog_sky_affect = float(fg.get("sky_affect", 0.4))
	if fx.get("ssr", false) and pass_name == "beauty":
		env.ssr_enabled = true; env.ssr_max_steps = 64; env.ssr_fade_in = 0.15; env.ssr_fade_out = 2.0
	if fx.get("ssil", false):
		env.ssil_enabled = true; env.ssil_intensity = float(fx.get("ssil_intensity", 1.0))
	if fx.has("grid_floor") and pass_name != "alpha" and not args.has("no-floor"):
		_add_grid_floor(fx["grid_floor"])
	for sp_def in fx.get("spots", []):
		var sp := SpotLight3D.new()
		sp.light_color = Color(sp_def.get("color", "#ffffff")); sp.light_energy = float(sp_def.get("energy", 12.0))
		sp.spot_range = float(sp_def.get("range", 22.0)); sp.spot_angle = float(sp_def.get("angle", 22.0))
		sp.spot_attenuation = float(sp_def.get("attenuation", 0.8)); sp.shadow_enabled = true
		sp.light_volumetric_fog_energy = float(sp_def.get("fog", 3.0))
		add_child(sp)
		sp.look_at_from_position(_g(sp_def["pos"]), _g(sp_def["target"]), Vector3.UP)
		spots.append(sp)
	if fx.has("rim"):
		var rim := OmniLight3D.new()
		rim.light_color = Color(fx["rim"].get("color", "#4db8ff")); rim.light_energy = float(fx["rim"].get("energy", 3.0))
		rim.omni_range = float(fx["rim"].get("range", 18.0)); rim.position = _g(fx["rim"]["pos"])
		add_child(rim)
	if not args.has("no-particles"):
		if fx.has("dust"):
			_add_dust(fx["dust"])
		if fx.has("sparks"):
			_add_sparks(fx["sparks"])
	if fx.has("post") and not args.has("no-post") and pass_name == "beauty":
		_add_post(fx["post"])

func _add_grid_floor(d: Dictionary) -> void:
	var sh := Shader.new()
	sh.code = """shader_type spatial;
uniform vec3 accent = vec3(0.3, 0.7, 1.0);
uniform vec3 base = vec3(0.025, 0.028, 0.04);
uniform float cell = 1.0;
uniform float glow = 0.9;
uniform float fade = 0.06;
uniform vec2 center = vec2(0.0);
uniform float rough = 0.12;
varying vec3 wpos;
void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 g = abs(fract(wpos.xz / cell - 0.5) - 0.5) / fwidth(wpos.xz / cell);
	float line = 1.0 - min(min(g.x, g.y), 1.0);
	float f = exp(-length(wpos.xz - center) * fade);
	ALBEDO = base;
	ROUGHNESS = rough;
	SPECULAR = 0.6;
	EMISSION = accent * line * glow * f;
}"""
	var m := ShaderMaterial.new()
	m.shader = sh
	var ac := Color(d.get("accent", "#40b0ff"))
	var bc := Color(d.get("base", "#07080b"))
	m.set_shader_parameter("accent", Vector3(ac.r, ac.g, ac.b))
	m.set_shader_parameter("base", Vector3(bc.r, bc.g, bc.b))
	m.set_shader_parameter("cell", float(d.get("cell", 1.0)))
	m.set_shader_parameter("glow", float(d.get("glow", 0.9)))
	m.set_shader_parameter("fade", float(d.get("fade", 0.06)))
	m.set_shader_parameter("rough", float(d.get("roughness", 0.12)))
	var c: Array = d.get("center", [0, 0])
	m.set_shader_parameter("center", Vector2(c[0], -c[1]))
	var fl := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(300, 300)
	fl.mesh = pm
	fl.material_override = m
	fl.position = Vector3(0, float(d.get("y", 0.0)) - 0.01, 0)
	add_child(fl)

func _soft_dot() -> GradientTexture2D:
	var g := Gradient.new()
	g.set_color(0, Color(1, 1, 1, 1)); g.set_color(1, Color(1, 1, 1, 0))
	var t := GradientTexture2D.new(); t.gradient = g; t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5); t.fill_to = Vector2(1.0, 0.5); t.width = 64; t.height = 64
	return t

func _quad(c: Color, size: Vector2, energy: float, billboard := true) -> QuadMesh:
	var q := QuadMesh.new(); q.size = size
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.vertex_color_use_as_albedo = true
	m.albedo_color = c * energy
	m.albedo_texture = _soft_dot()
	if billboard:
		m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	q.material = m
	return q

func _fade_curve() -> CurveTexture:
	var c := Curve.new(); c.add_point(Vector2(0, 0)); c.add_point(Vector2(0.15, 1)); c.add_point(Vector2(1, 0))
	var t := CurveTexture.new(); t.curve = c
	return t

func _add_dust(d: Dictionary) -> void:
	var p := GPUParticles3D.new()
	var ext := _g(d.get("extent", [10, 4, 3])).abs()
	p.amount = int(d.get("amount", 1200)); p.lifetime = 10.0; p.preprocess = 10.0
	p.fixed_fps = int(fps); p.interpolate = false; p.use_fixed_seed = true; p.seed = 7
	p.visibility_aabb = AABB(-ext * 1.5, ext * 3.0)
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX; pm.emission_box_extents = ext
	pm.gravity = Vector3(0, 0.02, 0); pm.initial_velocity_min = 0.02; pm.initial_velocity_max = 0.12
	pm.direction = Vector3(0, 1, 0); pm.spread = 180.0
	pm.turbulence_enabled = true; pm.turbulence_noise_strength = 0.6; pm.turbulence_noise_scale = 4.0
	pm.scale_min = 0.4; pm.scale_max = 1.3
	var ramp := Gradient.new(); ramp.set_color(0, Color(1, 1, 1, 0)); ramp.add_point(0.2, Color(1, 1, 1, 1))
	ramp.add_point(0.8, Color(1, 1, 1, 1)); ramp.set_color(ramp.get_point_count() - 1, Color(1, 1, 1, 0))
	var rt := GradientTexture1D.new(); rt.gradient = ramp; pm.color_ramp = rt
	pm.color = Color(d.get("color", "#e6ebff"))
	p.process_material = pm
	p.draw_pass_1 = _quad(Color(1, 1, 1), Vector2.ONE * float(d.get("size", 0.035)), float(d.get("energy", 1.4)))
	p.position = _g(d.get("center", [0, 0, 1.5]))
	add_child(p)

func _add_sparks(d: Dictionary) -> void:
	var ac := Color(d.get("color", "#2EC4B6"))
	var p := GPUParticles3D.new()
	p.amount = int(d.get("amount", 160)); p.lifetime = 1.6; p.preprocess = 0.0
	p.fixed_fps = int(fps); p.interpolate = false; p.use_fixed_seed = true; p.seed = 11
	p.transform_align = GPUParticles3D.TRANSFORM_ALIGN_Z_BILLBOARD_Y_TO_VELOCITY
	var r := float(d.get("radius", 0.7))
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_RING
	pm.emission_ring_axis = Vector3(0, 1, 0); pm.emission_ring_radius = r; pm.emission_ring_inner_radius = r * 0.85
	pm.emission_ring_height = 0.05
	pm.direction = Vector3(0, 1, 0); pm.spread = 25.0
	pm.initial_velocity_min = 1.0; pm.initial_velocity_max = 2.4
	pm.gravity = Vector3(0, -1.2, 0); pm.damping_min = 0.4; pm.damping_max = 0.9
	pm.scale_curve = _fade_curve()
	var ramp := Gradient.new(); ramp.set_color(0, Color(1, 1, 1, 1)); ramp.set_color(1, Color(ac.r, ac.g, ac.b, 0))
	var rt := GradientTexture1D.new(); rt.gradient = ramp; pm.color_ramp = rt
	p.process_material = pm
	p.draw_pass_1 = _quad(Color(1, 0.95, 0.85), Vector2(0.025, 0.2), 1.3, false)
	p.position = _g(d["at"])
	p.emitting = false
	add_child(p)
	sparks = p
	spark_ring = MeshInstance3D.new()
	var tm := TorusMesh.new(); tm.inner_radius = r * 0.97; tm.outer_radius = r * 1.03; tm.rings = 96
	spark_ring.mesh = tm
	var gm := StandardMaterial3D.new()
	gm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	gm.albedo_color = ac; gm.emission_enabled = true; gm.emission = ac; gm.emission_energy_multiplier = float(d.get("ring_energy", 4.0))
	spark_ring.material_override = gm
	spark_ring.position = _g(d["at"])
	spark_ring.visible = false
	add_child(spark_ring)

func _add_post(d: Dictionary) -> void:
	var layer := CanvasLayer.new(); layer.layer = 1
	add_child(layer)
	var rect := ColorRect.new(); rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var sh := Shader.new()
	sh.code = """shader_type canvas_item;
uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap;
uniform float fringe = 0.0022;
uniform float vignette = 0.42;
uniform float grain = 0.035;
uniform float frame = 0.0;
float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233)) + frame * 0.618) * 43758.5453); }
void fragment() {
	vec2 uv = SCREEN_UV; vec2 d = uv - 0.5;
	float r2 = dot(d, d);
	vec3 c;
	c.r = texture(screen_tex, uv + d * fringe * r2 * 8.0).r;
	c.g = texture(screen_tex, uv).g;
	c.b = texture(screen_tex, uv - d * fringe * r2 * 8.0).b;
	c *= 1.0 - vignette * smoothstep(0.08, 0.55, r2 * 1.6);
	c += (hash(uv * 1000.0) - 0.5) * grain;
	COLOR = vec4(c, 1.0);
}"""
	post = ShaderMaterial.new(); post.shader = sh
	post.set_shader_parameter("fringe", float(d.get("fringe", 0.0022)))
	post.set_shader_parameter("vignette", float(d.get("vignette", 0.42)))
	post.set_shader_parameter("grain", float(d.get("grain", 0.035)))
	rect.material = post
	layer.add_child(rect)

# HUD: [{"text", "x", "y", "size", "color", "font", "from", "to", "align", "w", "bg"}] in seconds and 1920x1080 pixels.
# Drawn by Godot on a CanvasLayer above the post shader, so text stays sharp (no grain, no depth of field).
func _setup_hud() -> void:
	if not args.has("hud"):
		return
	var spec: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args["hud"]))
	var layer := CanvasLayer.new(); layer.layer = 2
	add_child(layer)
	var fonts := {}
	for it in spec["items"]:
		var holder := Control.new()
		holder.position = Vector2(it["x"], it["y"])
		layer.add_child(holder)
		if it.has("bg"):
			var bg := Panel.new()
			var sb := StyleBoxFlat.new()
			sb.bg_color = Color(it["bg"]); sb.set_corner_radius_all(int(it.get("radius", 14)))
			sb.border_color = Color(it.get("border", "#00000000")); sb.set_border_width_all(int(it.get("border_w", 0)))
			bg.add_theme_stylebox_override("panel", sb)
			bg.size = Vector2(it.get("w", 400), it.get("h", 100))
			holder.add_child(bg)
		var lb := Label.new()
		var fpath: String = spec["fonts"][it.get("font", "bold")]
		if not fonts.has(fpath):
			var ff := FontFile.new(); ff.load_dynamic_font(fpath); fonts[fpath] = ff
		lb.add_theme_font_override("font", fonts[fpath])
		lb.add_theme_font_size_override("font_size", int(it.get("size", 44)))
		lb.add_theme_color_override("font_color", Color(it.get("color", "#ffffff")))
		lb.text = it["text"]
		if it.has("pad"):
			lb.position = Vector2(it["pad"][0], it["pad"][1])
		if it.has("w") and not it.has("bg"):
			lb.size.x = float(it["w"])
		if it.get("align", "left") == "center":
			lb.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			lb.size.x = float(it.get("w", 400))
		holder.add_child(lb)
		holder.modulate.a = 0.0
		hud_items.append({"node": holder, "def": it})

func _update_hud(t: float) -> void:
	for h in hud_items:
		var it: Dictionary = h["def"]
		var a := clampf((t - float(it["from"])) / 0.3, 0.0, 1.0) * clampf((float(it.get("to", 1e9)) - t) / 0.3, 0.0, 1.0)
		h["node"].modulate.a = a
		h["node"].position.y = float(it["y"]) + (1.0 - a) * 14.0 * (1.0 if t < float(it["from"]) + 0.3 else 0.0)
