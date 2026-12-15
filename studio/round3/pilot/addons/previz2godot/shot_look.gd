extends Node
## Swappable shading layer for scenes built by previz2godot (an autoload; the scene itself carries no lights).
## Chosen on the command line: -- --look plain|pretty|ids  [--exposure F] [--sun F] [--no-dof] [--pass beauty|alpha]
##   plain  : flat key + fill, cream background, no post effects (fast drafts)
##   pretty : the studio look from STYLE.md: AgX, exposure 1.1, warm sun with soft PCSS shadows, SSAO, glow,
##            a shadow-catcher floor that melts into the background, depth of field on the shot's target
##   ids    : every stand-in shape unshaded in its previz group colour on black, labels and floor hidden.
##            It matches cpp-motion-guide's ID pass, so compare.py can measure how well the two renders agree.
## A look reads only what every built shot has: ShotCamera, ShotTarget, the Floor group and previz_group metas.

const MATTE := {0: Color8(0, 0, 0), 11: Color8(0, 0, 0), 1: Color8(26, 38, 51), 2: Color8(219, 71, 43), 3: Color8(219, 71, 43),
	4: Color8(255, 203, 108), 5: Color8(255, 203, 108), 6: Color8(255, 203, 108), 7: Color8(255, 203, 108),
	8: Color8(41, 217, 212), 9: Color8(46, 120, 189), 10: Color8(130, 76, 163), 14: Color8(130, 76, 163), 12: Color8(82, 148, 171)}

var args := {}
var look := "plain"
var _cam: Camera3D
var _target: Node3D
var _attr: CameraAttributesPractical


func _ready() -> void:
	process_priority = 100        # after shot_driver.gd has posed the frame
	var raw := OS.get_cmdline_user_args()
	var i := 0
	while i < raw.size():
		var k := raw[i].trim_prefix("--")
		if i + 1 < raw.size() and not raw[i + 1].begins_with("--"):
			args[k] = raw[i + 1]; i += 2
		else:
			args[k] = "1"; i += 1
	look = args.get("look", "plain")


## Called by shot_driver.gd from its _ready, so the very first rendered frame already has the look.
func apply(scene: Node) -> void:
	if scene.get_node_or_null("ShotCamera") == null:
		return
	_cam = scene.get_node("ShotCamera")
	_target = scene.get_node_or_null("ShotTarget")
	call("_look_" + look, scene)


func _env(bg: Color) -> Environment:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = bg
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(1, 0.98, 0.95)
	env.ambient_light_energy = 0.6
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	return env


func _add(scene: Node, n: Node) -> void:
	scene.add_child(n)


func _sun(scene: Node, energy: float, color: Color, from: Vector3, soft: float) -> DirectionalLight3D:
	var s := DirectionalLight3D.new()
	s.name = "LookSun"
	s.light_energy = float(args.get("sun", energy))
	s.light_color = color
	s.shadow_enabled = true
	s.light_angular_distance = soft
	s.shadow_blur = 1.2
	s.directional_shadow_max_distance = 12.0
	s.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	_add(scene, s)
	s.look_at_from_position(from, Vector3.ZERO, Vector3.UP)
	return s


func _look_plain(scene: Node) -> void:
	var we := WorldEnvironment.new()
	we.environment = _env(Color("#E9E2D4"))
	_add(scene, we)
	_sun(scene, 1.4, Color("#fff4e6"), Vector3(-3, 6, 4), 0.0)


func _look_pretty(scene: Node) -> void:
	# AgX greys a light background: a lighter, warmer input at energy 1.4 comes out near STYLE.md's #E9E2D4
	var env := _env(Color(0.968, 0.953, 0.918))
	env.background_energy_multiplier = float(args.get("bg-energy", 1.4))
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = float(args.get("exposure", 1.1))
	env.ambient_light_energy = 0.55
	env.ssao_enabled = true
	env.ssao_radius = 0.35
	env.ssao_intensity = 1.6
	env.ssao_power = 1.5
	# glow only on real highlights (the lamp bulb): a low threshold hazes thin dark text on white paper
	env.glow_enabled = float(args.get("glow", 0.3)) > 0.0
	env.glow_intensity = float(args.get("glow", 0.3))
	env.glow_hdr_threshold = float(args.get("glow-threshold", 2.5))
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.05
	env.adjustment_saturation = 1.2
	var we := WorldEnvironment.new()
	we.environment = env
	_add(scene, we)
	# angular_distance 0 with a wide PCF blur: soft edges without the speckle PCSS gives at low sample counts
	var sun := _sun(scene, 2.2, Color("#ffe9cf"), Vector3(-2.5, 5.0, 3.0), 0.0)
	sun.shadow_blur = 2.5
	var fill := DirectionalLight3D.new()
	fill.light_energy = 0.35
	fill.light_color = Color("#dfe8ff")
	_add(scene, fill)
	fill.look_at_from_position(Vector3(3, 2, -2), Vector3.ZERO, Vector3.UP)
	# shadow catcher: the floor shows only where shadows fall, so it melts into the cream background
	for f in get_tree().get_nodes_in_group("shotspec_floor"):
		var m := StandardMaterial3D.new()
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.shadow_to_opacity = true
		m.albedo_color = Color(0.2, 0.18, 0.16, 0.75)
		m.roughness = 1.0
		(f as MeshInstance3D).material_override = m
		(f as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if not args.has("no-dof"):
		_attr = CameraAttributesPractical.new()
		_attr.dof_blur_far_enabled = true
		_attr.dof_blur_near_enabled = true
		_attr.dof_blur_amount = float(args.get("dof", 0.06))
		_cam.attributes = _attr
	if args.get("pass", "beauty") == "alpha":
		env.background_mode = Environment.BG_CLEAR_COLOR
		get_viewport().transparent_bg = true


func _look_ids(scene: Node) -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color.BLACK
	env.ambient_light_source = Environment.AMBIENT_SOURCE_DISABLED
	var we := WorldEnvironment.new()
	we.environment = env
	_add(scene, we)
	for f in get_tree().get_nodes_in_group("shotspec_floor"):
		(f as Node3D).visible = false
	for l in scene.find_children("*", "Label3D", true, false):
		(l as Node3D).visible = false
	for mi in scene.find_children("*", "MeshInstance3D", true, false):
		if mi.has_meta("previz_group"):
			var m := StandardMaterial3D.new()
			m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			m.albedo_color = MATTE.get(int(mi.get_meta("previz_group")), Color8(240, 117, 33))
			(mi as MeshInstance3D).material_override = m
	# compare against stand-ins only: show every StandIn, hide every model
	for n in scene.find_children("StandIn", "Node3D", true, false):
		(n as Node3D).visible = true
	for n in scene.find_children("Model", "", true, false):
		if n is Node3D:
			(n as Node3D).visible = false
	for n in scene.find_children("*", "Node3D", true, false):
		if n.has_meta("stand_in_only"):
			(n as Node3D).visible = true
	get_viewport().msaa_3d = Viewport.MSAA_DISABLED
	get_viewport().screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED


func _process(_delta: float) -> void:
	if _attr and _target and _cam:
		var d := _cam.global_position.distance_to(_target.global_position)
		_attr.dof_blur_far_distance = d * 1.6
		_attr.dof_blur_far_transition = d * 1.2
		_attr.dof_blur_near_distance = d * 0.55
		_attr.dof_blur_near_transition = d * 0.35
