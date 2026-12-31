extends SceneTree
## Frame time of cloud batches 43 to 83, feature off against on. Run: --script res://bench.gd -- water|fire|firecheap|campfire|firelook|fireglow|cel|all|few|firein|allsave|empty|neural [WxH] [WARM]
## neural (cloud batch 72) needs the folder neural_wall beside this script.
## all: every effect in one scene (character with hair and cloth, campfire, water with all its light, reflections, breaking glass), then
## all but one, for each, and none, three turns; few: the same with the character, the campfire and the water.
## WxH: the window, 1920x1080 if left out. WARM: frames before each measurement, 30 if left out (lavapipe: 5 is enough).
## fsr after them: FSR from half size (FastQuality.half_size, cloud batch 63), for games and previews. all and few also measure
## "all fsr" in each turn (cloud batch 83). allsave: the savings of cloud batch 83 in the scene of all, one by one (see _allsave).
## Each measurement takes at least 4 seconds and at least 5 frames. Pictures go to res://pics/WxH_LABEL.png.
const Water := preload("res://addons/godot_tinynedo/water.gd")
const Fire := preload("res://addons/godot_tinynedo/fire.gd")
const Hair := preload("res://addons/godot_tinynedo/strands.gd")
const Wet := preload("res://addons/godot_tinynedo/fast/wet.gd")
const AllEffects := preload("res://addons/godot_tinynedo/fast/all_effects.gd")
const Quality := preload("res://addons/godot_tinynedo/quality.gd")
var stage := Node3D.new()
var cam := Camera3D.new()
var sun := DirectionalLight3D.new()
var size := Vector2i(1920, 1080)
var warm := 30


func _initialize() -> void:
	await process_frame
	var args := OS.get_cmdline_user_args()
	if args.size() > 1:
		size = Vector2i(int(args[1].get_slice("x", 0)), int(args[1].get_slice("x", 1)))
	if args.size() > 2:
		warm = int(args[2])
	root.size = size
	Quality.half_size(root, "fsr" in args)
	if "fsr" in args:
		print("FSR from half size")
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
	root.add_child(stage)
	stage.add_child(cam)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.3, 0.4, 0.55)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.6, 0.65, 0.7)
	env.environment.ambient_light_energy = 0.6
	stage.add_child(env)
	stage.add_child(sun)
	print("CARD ", RenderingServer.get_video_adapter_name(), " ", root.size)
	await call("_" + OS.get_cmdline_user_args()[0])
	quit()


func _ticks(n: int) -> void:
	for i in n:
		await physics_frame


## Average over `secs` seconds: whole frame on the clock, and the GPU time of the picture alone.
func _time(label: String, secs := 4.0) -> void:
	for i in warm:
		await process_frame
	var t0 := Time.get_ticks_usec()
	var n := 0
	var gpu := 0.0
	var calls := 0.0                            # draw calls and triangles of the frame, every viewport and shadow (cloud batch 61):
	var tris := 0.0                             # the same on every computer, so the cloud machine can count what the laptop pays for
	while Time.get_ticks_usec() - t0 < secs * 1e6 or n < 5:
		await process_frame
		gpu += RenderingServer.viewport_get_measured_render_time_gpu(root.get_viewport_rid())
		calls += RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
		tris += RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
		n += 1
	print("TIME %-28s frame %7.2f ms  draw %7.2f ms  frames %d  calls %d  ktris %d" % [label, (Time.get_ticks_usec() - t0) / 1000.0 / n, gpu / n, n,
		roundi(calls / n), roundi(tris / n / 1000.0)])
	root.get_texture().get_image().save_png("res://pics/%dx%d_%s.png" % [size.x, size.y, label.replace(" ", "_")])


func _floor(at := Vector3.ZERO) -> void:
	var sand := StandardMaterial3D.new()
	sand.albedo_color = Color(0.78, 0.72, 0.6)
	var f := MeshInstance3D.new()
	f.mesh = PlaneMesh.new()
	f.mesh.size = Vector2(12, 12)
	f.material_override = sand
	f.position = at + Vector3(0, -0.002, 0)
	stage.add_child(f)


func _tank(size: Vector3, fill: Vector3) -> Water:
	var w := Water.new()
	w.size = size
	w.fill_to = fill
	w.sun = sun
	stage.add_child(w)
	return w


func _mode(w: Water, c: float, s: float, g: float, st: float) -> void:
	w.caustics = c
	w.shafts = s
	w.glitter = g
	w.stars = st
	w._light(w._box.material_override)


func _cases(w: Water, view: String) -> void:
	for c in [["all off", 0, 0, 0, 0], ["caustics", 1, 0, 0, 0], ["shafts", 0, 1, 0, 0], ["glitter no stars", 0, 0, 1, 0],
			["glitter stars", 0, 0, 1, 1], ["all on", 1, 1, 1, 1], ["all off again", 0, 0, 0, 0],
			["shafts old way", 0, 1, 0, 0], ["glitter stars old way", 0, 0, 1, 1], ["all on old way", 1, 1, 1, 1]]:
		w.shafts_map = not c[0].ends_with("old way")      # cloud batch 55: the light map and the star points, against the old way
		w.star_points = w.shafts_map
		_mode(w, c[1], c[2], c[3], c[4])
		await _time("%s %s" % [view, c[0]])
	w.shafts_map = true
	w.star_points = true


func _lamps() -> void:
	for i in 3:
		var l := OmniLight3D.new()
		l.position = Vector3(-1.0 + i, 1.4, -1.2)
		l.light_color = Color(1.0, 0.8, 0.5)
		l.omni_range = 6.0
		stage.add_child(l)


func _water() -> void:
	_floor()
	_lamps()
	sun.look_at_from_position(Vector3(0.3, 0.5, -1.5), Vector3.ZERO)      # low sun in front: the glitter path
	var w := _tank(Vector3(2, 1, 2), Vector3(0.4, 0.9, 1))
	cam.look_at_from_position(Vector3(0, 1.5, 2.1), Vector3(0, 0.25, 0))
	await _ticks(60)
	w.process_mode = Node.PROCESS_MODE_DISABLED                          # the same moment of the water in every case
	await _cases(w, "above")
	sun.look_at_from_position(Vector3(0.4, 2.0, 0.6), Vector3.ZERO)
	cam.look_at_from_position(Vector3(0, 0.45, 2.3), Vector3(0, 0.4, 0))  # through the side, as in an aquarium
	await _cases(w, "side")
	w.process_mode = Node.PROCESS_MODE_INHERIT
	_mode(w, 1, 1, 1, 1)
	await _time("moving all on")


## Cloud batch 59: what each effect costs in company. All on, all but each one in turn, none; three turns, since the machine drifts.
func _together(which: Array, name: String) -> void:
	var fx := AllEffects.build(stage, sun, which)
	cam.fov = 50.0
	cam.look_at_from_position(AllEffects.EYE, AllEffects.AT)
	await _ticks(90)
	for turn in 3:
		for k: String in [""] + which:
			for e: String in which:
				AllEffects.switch(fx, e, e != k)
			AllEffects.shoot(fx)
			await _time(name if k == "" else "%s but %s" % [name, k])
		if "reflections" in which:                                       # the old way: the water's mirror draws the hair again
			for e: String in which:
				AllEffects.switch(fx, e, true)
			fx.pond.mirror_leave_out = 0
			AllEffects.shoot(fx)
			await _time(name + " hair in the mirror")
			fx.pond.mirror_leave_out = AllEffects.HAIR_LAYER
		if not "fsr" in OS.get_cmdline_user_args():                       # cloud batch 83: what FSR from half size gives the whole scene
			for e: String in which:
				AllEffects.switch(fx, e, true)
			Quality.half_size(root, true)
			AllEffects.shoot(fx)
			await _time(name + " fsr")
			Quality.half_size(root, false)
		for e: String in which:
			AllEffects.switch(fx, e, false)
		await _time(name + " none")
	for e: String in which:                                               # four frames in a row, all on
		AllEffects.switch(fx, e, true)
	AllEffects.shoot(fx)
	await _ticks(10)
	for k in 4:
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("res://pics/%dx%d_%s_frame_%d.png" % [size.x, size.y, name, k])
		await process_frame


func _all() -> void:
	await _together(AllEffects.ALL, "all")


func _few() -> void:
	await _together(AllEffects.FEW, "few")


## Cloud batch 61: what the campfire costs in `all`, part by part. Each case is `all` with one part of the fire taken away; "haze"
## adds the heat haze, which `all` leaves off; "fire" takes the whole fire away; "old mirror" draws the lamps' shadows in the pond's
## mirror again, as before batch 61; "glass shadows" leaves the shadows of the falling pieces of glass out (FastBreakable3D.piece_shadows).
## By turns, three times: the machine's speed drifts. The line ends with the draw calls and
## triangles of the frame, the same on every computer.
func _firein() -> void:
	var fx := AllEffects.build(stage, sun, AllEffects.ALL)
	cam.fov = 50.0
	cam.look_at_from_position(AllEffects.EYE, AllEffects.AT)
	await _ticks(90)
	for turn in 3:
		for k: String in ["", "volume", "lamps", "highlights", "shadow", "mirror", "simulation", "fire", "haze", "old mirror", "glass shadows"]:
			_fire_part(fx, k)
			AllEffects.shoot(fx)
			await _time("all" if k == "" else ("all with " + k if k in ["haze", "old mirror"] else "all but fire " + k))
	_fire_part(fx, "")


## Cloud batch 83: the savings for `all` in 16.7 ms, each with its own switch, by turns, three times. "all" is the scene as it comes
## (FastWater3D.soft_level_map on, which gives the same picture); "water four looks" switches that saving off. The fire's savings can
## be seen, so they are off unless asked: "hard shadow" (FastFire3D.hard_shadow), "two highlights" and "no highlights"
## (FastFire3D.highlight_lamps 2 and 0), and both together. "fsr": FSR from half size (FastQuality.half_size); "fsr saved" with
## the two seen savings too. To find where the water's 12 ms go: "but water simulation" stops its computing and keeps its picture,
## "but water light" switches off its caustics, shafts, glitter and stars. Pictures of every line go to res://pics as usual.
func _allsave() -> void:
	var fx := AllEffects.build(stage, sun, AllEffects.ALL)
	cam.fov = 50.0
	cam.look_at_from_position(AllEffects.EYE, AllEffects.AT)
	await _ticks(90)
	var f: Fire = fx.fire
	var w: Water = fx.pond
	for turn in 3:
		for k: String in ["", "water four looks", "hard shadow", "two highlights", "no highlights", "hard shadow no highlights", "fsr",
				"fsr saved", "but water simulation", "but water light"]:
			w.soft_level_map = k != "water four looks"
			f.hard_shadow = k in ["hard shadow", "hard shadow no highlights", "fsr saved"]
			f.highlight_lamps = 2 if k == "two highlights" else (0 if k in ["no highlights", "hard shadow no highlights", "fsr saved"] else 4)
			Quality.half_size(root, k.begins_with("fsr"))
			w.process_mode = Node.PROCESS_MODE_DISABLED if k == "but water simulation" else Node.PROCESS_MODE_INHERIT
			var light := 0.0 if k == "but water light" else 1.0
			_mode(w, light, light, light, light)
			AllEffects.shoot(fx)
			await _time("all" if k == "" else ("all " + k))
	Quality.half_size(root, false)


## The fire of `all` whole, then without `part` (see _firein).
func _fire_part(fx: Dictionary, part: String) -> void:
	var f: Fire = fx.fire
	AllEffects.switch(fx, "fire", part != "fire")
	f.process_mode = Node.PROCESS_MODE_DISABLED if part == "simulation" else Node.PROCESS_MODE_INHERIT
	f.heat_haze = part == "haze"
	f.light_energy = 0.0 if part == "lamps" else 2.0
	if f._box != null:
		f._box.visible = part != "volume"
		f._box.layers = 1 << 18 if part == "mirror" else 1
	fx.pond.mirror_leave_out = AllEffects.HAIR_LAYER | (1 << 18 if part == "mirror" else 0)
	if f._lamp != null:
		f._lamp.shadow_enabled = part != "shadow"
	for l in f._glows:
		l.visible = part != "highlights"
	fx.pond.mirror_shadows = part == "old mirror"
	fx.glass_shadows = part != "glass shadows"


func _empty() -> void:                          # Godot's own drawing: a floor and the sun, nothing of ours
	_floor()
	sun.look_at_from_position(Vector3(1, 2, 1), Vector3.ZERO)
	cam.look_at_from_position(Vector3(0, 1.2, 3.2), Vector3(0, 1.0, 0))
	await _time("empty")


func _fire() -> void:
	_floor()
	sun.look_at_from_position(Vector3(1, 2, 1), Vector3.ZERO)
	cam.look_at_from_position(Vector3(0, 1.2, 3.2), Vector3(0, 1.0, 0))
	await _time("fire none")
	var f := Fire.new()
	stage.add_child(f)
	await _ticks(120)
	await _time("fire plain", 6.0)
	f.air_jet = 4.0
	await _ticks(60)
	await _time("fire air jet", 6.0)
	f.air_jet = 0.0
	f.fuel_jet = 6.0
	await _ticks(60)
	await _time("fire fuel jet", 6.0)
	f.fuel_jet = 0.0
	for i in 90:                                                          # carried along x
		await physics_frame
		f.position.x = -0.8 + i * 1.5 / 60.0
	await _time("fire after carried", 1.0)


## Cloud batch 51: the fire with every pixel marching every place, with the places shared in 2x2 blocks, and not drawn (its computing alone).
func _firecheap() -> void:
	_floor()
	sun.look_at_from_position(Vector3(1, 2, 1), Vector3.ZERO)
	cam.look_at_from_position(Vector3(0, 1.2, 3.2), Vector3(0, 1.0, 0))
	await _time("fire none")
	var f := Fire.new()
	stage.add_child(f)
	await _ticks(120)
	for k in 2:                                                           # by turns: the machine's speed drifts
		f.shared_march = false
		await _time("fire every pixel", 6.0)
		f.shared_march = true
		await _time("fire shared 2x2", 6.0)
	f._box.visible = false
	await _time("fire not drawn", 6.0)


## Cloud batch 52: the plain fire against the campfire, and what the campfire's parts cost: the tongues in the drawing, the four
## lamps of the tall highlight, the shadow of the main lamp; not drawn: its computing, with the glow worked out and read back.
func _campfire() -> void:
	_floor()
	for x in [-0.7, 0.7]:                                                  # a dull ball and a shiny one, as in the still
		var b := MeshInstance3D.new()
		b.mesh = SphereMesh.new()
		b.mesh.radius = 0.25
		b.mesh.height = 0.5
		var m := StandardMaterial3D.new()
		m.albedo_color = Color(0.7, 0.7, 0.7) if x < 0.0 else Color(0.05, 0.05, 0.05)
		m.metallic = 0.0 if x < 0.0 else 0.9
		m.roughness = 0.8 if x < 0.0 else 0.08
		b.material_override = m
		b.position = Vector3(x, 0.25, 0)
		stage.add_child(b)
	sun.light_energy = 0.0
	cam.look_at_from_position(Vector3(0, 1.2, 3.2), Vector3(0, 0.6, 0))
	await _time("campfire none")
	var f := Fire.new()
	f.radius = 0.25
	f.light_energy = 3.0
	stage.add_child(f)
	await _ticks(120)
	f.campfire = true
	await _ticks(60)
	print("GLOW ", f._gas.glow)
	print("LAMP energy %.2f at %s colour %s" % [f._lamp.light_energy, f._lamp.position, f._lamp.light_color])
	var moves := 0
	var was: Vector3 = f._lamp.position
	for i in 120:
		await process_frame
		moves += int(f._lamp.position != was)
		was = f._lamp.position
	print("SHADOW drawn again in %d of 120 frames" % moves)
	for k in 3:                                                           # by turns: the machine's speed drifts
		f.campfire = false
		await _ticks(20)
		await _time("fire plain", 4.0)
		f.campfire = true
		await _ticks(20)
		await _time("fire campfire", 4.0)
		f._lamp.shadow_enabled = false
		await _time("campfire no shadow", 4.0)
		f._lamp.shadow_enabled = true
		f._lamp.omni_shadow_mode = OmniLight3D.SHADOW_DUAL_PARABOLOID         # tried and dropped: black corners in the shadows
		await _time("campfire dual paraboloid", 4.0)
		f._lamp.omni_shadow_mode = OmniLight3D.SHADOW_CUBE
		for l in f._glows:
			l.visible = false
		await _time("campfire no tall highlight", 4.0)
		for l in f._glows:
			l.visible = true
		f._highlight_reach = 0.35                                         # tried and dropped: the shadows go black
		await _time("campfire highlight third reach", 4.0)
		f._highlight_reach = 1.0
	f._box.visible = false
	await _time("campfire not drawn", 4.0)
	f.campfire = false
	await _ticks(20)
	await _time("fire plain not drawn", 4.0)


## Cloud batch 53: the campfire with heat haze, a glowing body and motion blur, each alone and all three.
func _firelook() -> void:
	_floor()
	for x in [-0.7, 0.7]:
		var b := MeshInstance3D.new()
		b.mesh = BoxMesh.new()
		b.mesh.size = Vector3(0.1, 1.6, 0.1)
		b.position = Vector3(x * 0.4, 0.8, -0.9)                         # posts behind the fire, for the haze to bend
		stage.add_child(b)
	sun.light_energy = 0.3
	cam.look_at_from_position(Vector3(0, 1.2, 3.2), Vector3(0, 0.6, 0))
	var f := Fire.new()
	f.radius = 0.25
	f.campfire = true
	stage.add_child(f)
	await _ticks(180)
	for k in 3:                                                           # by turns: the machine's speed drifts
		for look in ["campfire", "haze", "body", "blur", "all"]:
			f.heat_haze = look in ["haze", "all"]
			f.glowing_body = look in ["body", "all"]
			f.motion_blur = look in ["blur", "all"]
			await _time("look " + look, 4.0)


## Cloud batch 54: the campfire with plain logs, with glowing logs, and with embers too.
func _fireglow() -> void:
	_floor()
	sun.light_energy = 0.3
	cam.look_at_from_position(Vector3(0, 1.0, 2.4), Vector3(0, 0.6, 0))
	var f := Fire.new()
	f.radius = 0.25
	f.campfire = true
	stage.add_child(f)
	var plain := StandardMaterial3D.new()
	plain.albedo_color = Color(0.12, 0.08, 0.05)
	var logs := []
	for i in 3:
		var l := MeshInstance3D.new()
		l.mesh = CylinderMesh.new()
		l.mesh.top_radius = 0.06
		l.mesh.bottom_radius = 0.07
		l.mesh.height = 0.8
		l.position = Vector3(0, 0.07, 0)
		l.rotation = Vector3(PI / 2, i * PI / 3, 0)
		stage.add_child(l)
		logs.append(l)
	await _ticks(180)
	for k in 3:                                                           # by turns: the machine's speed drifts
		for look in ["plain logs", "glowing logs", "logs and 600 embers", "logs and 2000 embers"]:
			for l in logs:
				l.material_override = plain if look == "plain logs" else f.logs_look()
			f.embers = 600 if "600" in look else (2000 if "2000" in look else 0)
			await _ticks(30)
			await _time(look, 4.0)


func _cel() -> void:
	sun.look_at_from_position(Vector3(3, 1, -1), Vector3.ZERO)
	var skull := MeshInstance3D.new()
	skull.mesh = SphereMesh.new()
	skull.mesh.radius = 0.1
	skull.mesh.height = 0.2
	skull.position = Vector3(0, 1, 0)
	stage.add_child(skull)
	var h := Hair.new()
	h.strands = 1200
	h.hairs_each = 12
	h.length = 0.3
	h.points_each = 12
	h.touch_body = true
	h.lie = 0.8
	h.root_tint = Color(0.6, 0.33, 0.15)
	h.tip_tint = h.root_tint
	skull.add_child(h)
	cam.look_at_from_position(Vector3(0.2, 1.0, 0.55), Vector3(0, 0.9, 0))
	await _ticks(90)
	await _time("hair own look")
	print("CEL took ", Hair.cel(h, {"tones": 3, "ink_px": 2.0}))
	await _time("hair anime look")
	for k in 6:                                                           # cloud batch 56, by turns: the machine's speed drifts. Ink from every hair or one in 4 or 12
		Hair.cel(h, {"off": true})
		await _time("hair own look")
		Hair.cel(h, {"tones": 3, "ink_px": 2.0})
		await _time("hair anime look ink from all")
		h.material_override.next_pass = null
		await _time("hair anime tones alone")
		Hair.cel(h, {"tones": 3, "ink_px": 2.0, "ink_from": 4})
		await _time("hair anime ink from 1 in 4")
		Hair.cel(h, {"tones": 3, "ink_px": 2.0, "ink_from": 12})
		await _time("hair anime ink from 1 in 12")
	stage.remove_child(skull)
	# wet cloth over the whole picture
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = 1.8
	cam.look_at_from_position(Vector3(0, 0, 3), Vector3.ZERO)
	var at := PackedVector3Array([Vector3(-1.8, -1, 0), Vector3(1.8, -1, 0), Vector3(-1.8, 1, 0), Vector3(1.8, 1, 0)])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = at
	arrays[Mesh.ARRAY_COLOR] = PackedColorArray([Color(0.85, 0.55, 0.3), Color(0.85, 0.55, 0.3), Color(0.3, 0.45, 0.8), Color(0.3, 0.45, 0.8)])
	arrays[Mesh.ARRAY_CUSTOM3] = PackedFloat32Array([1, 0, 1, 0])
	arrays[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 2, 1, 1, 2, 3])
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_CUSTOM_R_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM3_SHIFT)
	var flat := StandardMaterial3D.new()
	flat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	flat.vertex_color_use_as_albedo = true
	flat.cull_mode = BaseMaterial3D.CULL_DISABLED
	var cloth := MeshInstance3D.new()
	cloth.mesh = mesh
	cloth.material_override = flat
	cloth.material_overlay = Wet.over(flat, 0.45)
	stage.add_child(cloth)
	await _time("wet own look")
	Wet.cel(cloth)
	await _time("wet anime look")


## Cloud batch 72: a wall that fills the picture, with ordinary maps and drawn by a small neural network (studio/tools/neural_material,
## make_shader.py: the weights as constants). The material is a made-up one (random_net.py 256 64 1) in neural_wall beside this script;
## the ordinary maps are the network's own colour, normal and roughness baked once at 1024x1024, with mipmaps, so that both draw the
## same material. Near: the wall straight on, the material four times across. Far: the wall tilted away, 24 times across, where the
## network's grids, which have no mipmaps, are read more sparsely than their cells. By turns, three times.
func _neural() -> void:
	var dir: String = (get_script() as Script).resource_path.get_base_dir().path_join("neural_wall")
	if not FileAccess.file_exists(dir.path_join("neural.gdshader")):
		print("WRONG no neural_wall beside bench_effects.gd: copy studio/tools/tinynedo/scenes/neural_wall there")
		return
	var shader := func(file: String) -> Shader:
		var sh := Shader.new()
		sh.code = FileAccess.get_file_as_string(dir.path_join(file))
		return sh
	var net := ShaderMaterial.new()
	net.shader = shader.call("neural.gdshader")
	var raw := ShaderMaterial.new()
	raw.shader = shader.call("neural_raw.gdshader")
	for g in ["a0", "a1", "b0", "b1"]:
		var im := Image.load_from_file(ProjectSettings.globalize_path(dir.path_join(g + ".png")))
		im.convert(Image.FORMAT_RGBA8)                                  # as stored: no mipmaps, no compression, no colour conversion
		for m in [net, raw]:
			m.set_shader_parameter("grid_" + g, ImageTexture.create_from_image(im))
			m.set_shader_parameter("grid_size", float(im.get_width()))
	var bake := SubViewport.new()                                       # the ordinary maps: the network's output, baked once
	bake.size = Vector2i(1024, 1024)
	bake.own_world_3d = true
	bake.render_target_update_mode = SubViewport.UPDATE_DISABLED
	root.add_child(bake)
	var flat := Camera3D.new()
	flat.projection = Camera3D.PROJECTION_ORTHOGONAL
	flat.size = 2.0
	bake.add_child(flat)
	var square := MeshInstance3D.new()
	square.mesh = QuadMesh.new()
	square.mesh.size = Vector2(2, 2)
	square.position = Vector3(0, 0, -1)
	square.material_override = raw
	bake.add_child(square)
	var maps: Array[ImageTexture] = []
	for k in 3:
		raw.set_shader_parameter("show", k)
		for t in 2:
			bake.render_target_update_mode = SubViewport.UPDATE_ONCE
			await RenderingServer.frame_post_draw
		var im := bake.get_texture().get_image()
		im.convert(Image.FORMAT_RGBA8)
		im.generate_mipmaps()
		maps.append(ImageTexture.create_from_image(im))
	bake.queue_free()
	var plain := StandardMaterial3D.new()
	plain.albedo_texture = maps[0]
	plain.normal_enabled = true
	plain.normal_texture = maps[1]
	plain.roughness_texture = maps[2]
	plain.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
	plain.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var wall := MeshInstance3D.new()
	wall.mesh = QuadMesh.new()
	stage.add_child(wall)
	var lamp := OmniLight3D.new()
	lamp.position = Vector3(0.6, 0.5, 1.0)
	lamp.omni_range = 5.0
	stage.add_child(lamp)
	sun.look_at_from_position(Vector3(1, 1, 2), Vector3.ZERO)
	cam.fov = 50.0
	for turn in 3:
		for far in [false, true]:
			var tiles := 24.0 if far else 4.0
			plain.uv1_scale = Vector3(tiles, tiles, 1.0)
			net.set_shader_parameter("tiles", Vector2(tiles, tiles))
			if far:
				wall.mesh.size = Vector2(12, 12)
				wall.position = Vector3(0, 0, -6)
				wall.rotation = Vector3(-1.35, 0, 0)                      # nearly flat, as a floor seen far away
				cam.look_at_from_position(Vector3(0, 0.4, 0.5), Vector3(0, -0.4, -6))
			else:
				wall.mesh.size = Vector2(3.6, 2.0)                      # fills the picture at 2 m with 50 degrees
				wall.position = Vector3.ZERO
				wall.rotation = Vector3.ZERO
				cam.look_at_from_position(Vector3(0, 0, 2), Vector3.ZERO)
			for m in [plain, net]:
				wall.material_override = m
				await _time("neural %s %s" % ["far" if far else "near", "maps" if m == plain else "network"])

