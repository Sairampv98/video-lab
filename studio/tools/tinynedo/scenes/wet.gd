extends SceneTree
## Wet things are darker, and turn light again as they dry. Two cloths and a tuft of hair hang half in water, the water goes away.
##   -- film      pictures in wet_0.png to wet_5.png, and how wet the cloth is from top to bottom
##   -- record    the same, and keeps it in wet.res
##   -- play      shows wet.res at the same moments, in played_0.png to played_5.png: how far that is from the first pictures
##   -- watch     until the window is closed
const A := "res://addons/godot_tinynedo/"
const Takeover := preload("res://addons/godot_tinynedo/fast/takeover.gd")
const OUT := 60                                 # tick at which the water goes away
const AT := [50, 75, 180, 300, 420, 660]
const DRY := 3.0

var cloths: Array[SoftBody3D] = []
var pool: Area3D
var water: MeshInstance3D
var tick := 0
var all := Node3D.new()                         # what is recorded
var replay: Node


func _initialize() -> void:
	_go()


func _go() -> void:
	await process_frame
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	root.size = Vector2i(960, 540)
	_stage()
	var args := OS.get_cmdline_user_args()
	var how: String = args[0] if args.size() > 0 else "film"
	root.add_child(all)
	if how in ["record", "play"]:
		replay = load(A + "replay.gd").new()
		replay.mode = 1 if how == "record" else 2
		replay.file = "res://wet.res"
		replay.seconds = AT[-1] / 60.0 + 0.5
	if how == "play":
		await _play()
		return
	for k in 2:
		cloths.append(_cloth(k))
	_tuft()
	_pool()
	if replay != null:
		all.add_child(replay)
	var when := []
	if how == "watch":
		while true:
			await physics_frame
			_step()
	var shots := 0
	while shots < AT.size():
		await physics_frame
		await process_frame
		_step()
		if tick == AT[shots]:
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png("res://wet_%d.png" % shots)
			print("WET %4.1f s after it came out | plain cloth %s | whole %.3f" % [(tick - OUT) / 60.0, _bands(cloths[0]), _mean(cloths[0])])
			shots += 1
			if replay != null:
				when.append(replay.recording.count - 1)
	if replay != null:
		var f := FileAccess.open("res://wet_when.json", FileAccess.WRITE)
		f.store_string(JSON.stringify(when))
		f.close()
		await replay.recorded
	quit()


func _play() -> void:
	replay.playing = false
	all.add_child(replay)
	await process_frame
	var when: Array = JSON.parse_string(FileAccess.get_file_as_string("res://wet_when.json"))
	var line := "WET played, why not: '%s' |" % replay.why_not
	for k in when.size():
		replay.time = (when[k] + 0.5) / replay.recording.rate
		for z in 3:
			await process_frame
		await RenderingServer.frame_post_draw
		var got := root.get_texture().get_image()
		got.save_png("res://played_%d.png" % k)
		var first := Image.load_from_file("res://wet_%d.png" % k)
		got.convert(first.get_format())
		if k > 0:                               # the first has the water in it
			line += " %.1f dB" % first.compute_image_metrics(got, false).peak_snr
	print(line)
	quit()


func _step() -> void:
	tick += 1
	if tick == OUT:
		pool.queue_free()
		water.queue_free()


func _stage() -> void:
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-35, 30, 0)
	sun.shadow_enabled = true
	root.add_child(sun)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.72, 0.76, 0.8)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.7, 0.75, 0.8)
	env.environment.ambient_light_energy = 0.6
	root.add_child(env)
	var cam := Camera3D.new()
	cam.fov = 40
	root.add_child(cam)
	cam.look_at_from_position(Vector3(0, 1.15, 2.1), Vector3(0, 1.05, 0))


func _cloth(k: int) -> SoftBody3D:
	var plane := PlaneMesh.new()
	plane.orientation = PlaneMesh.FACE_Z
	plane.size = Vector2(0.5, 0.8)
	plane.subdivide_width = 22
	plane.subdivide_depth = 36
	var s: SoftBody3D = load(A + "soft_body.gd").new()
	s.mesh = plane
	s.total_mass = 0.12
	s.dry_seconds = DRY
	s.air_drag = 0.5
	var look := StandardMaterial3D.new()
	look.cull_mode = BaseMaterial3D.CULL_DISABLED
	look.roughness = 0.95
	look.albedo_color = Color(0.75, 0.28, 0.24)
	if k == 1:                                  # with a pattern and holes
		var img := Image.create(64, 64, false, Image.FORMAT_RGBA8)
		for y in 64:
			for x in 64:
				var hole := Vector2(x % 32 - 16, y % 32 - 16).length() < 6.0
				img.set_pixel(x, y, Color(0.9, 0.87, 0.75, 0.0 if hole else 1.0) if (x / 32 + y / 32) % 2 == 0 else Color(0.35, 0.5, 0.7, 0.0 if hole else 1.0))
		look.albedo_color = Color.WHITE
		look.albedo_texture = ImageTexture.create_from_image(img)
		look.uv1_scale = Vector3(3, 5, 1)
		look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	s.set_surface_override_material(0, look)
	s.position = Vector3(-0.68 + 0.58 * k, 1.1, 0)
	all.add_child(s)
	var points: PackedVector3Array = plane.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	for i in points.size():
		if points[i].y > 0.399:                 # the upper edge
			s.set_point_pinned(i, true)
	return s


func _tuft() -> void:
	var ball := SphereMesh.new()
	ball.radius = 0.09
	ball.height = 0.18
	var skull := MeshInstance3D.new()
	skull.mesh = ball
	skull.position = Vector3(0.55, 1.4, 0)
	all.add_child(skull)
	var h: MeshInstance3D = load(A + "strands.gd").new()
	h.strands = 500
	h.hairs_each = 10
	h.length = 0.55
	h.comb = Vector3(0, -1, 0)
	h.stiffness = Vector2(8, 3)
	h.root_tint = Color(0.62, 0.42, 0.2)
	h.tip_tint = Color(0.72, 0.5, 0.26)
	h.dry_seconds = DRY
	skull.add_child(h)


func _pool() -> void:
	pool = load(A + "fluid_area.gd").new()
	pool.density = 1000.0
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	shape.shape.size = Vector3(2.4, 1.0, 1.0)
	pool.add_child(shape)
	pool.position = Vector3(0, 0.6, 0)
	root.add_child(pool)
	water = MeshInstance3D.new()
	water.mesh = BoxMesh.new()
	water.mesh.size = shape.shape.size
	water.position = pool.position
	var look := StandardMaterial3D.new()
	look.albedo_color = Color(0.3, 0.6, 0.75, 0.35)
	look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	water.material_override = look
	root.add_child(water)


func _wetness(s: SoftBody3D) -> PackedFloat32Array:
	var d := Takeover.driver(s)
	if d == null or d.soft == null:
		return PackedFloat32Array()
	var all := RenderingServer.get_rendering_device().buffer_get_data(d.world._buf.wet).to_float32_array()
	return all.slice(d.soft.first, d.soft.first + d.soft.points.size())


func _mean(s: SoftBody3D) -> float:
	var w := _wetness(s)
	var sum := 0.0
	for x in w:
		sum += x
	return sum / maxi(1, w.size())


## In five bands from the upper edge to the lower one.
func _bands(s: SoftBody3D) -> String:
	var d := Takeover.driver(s)
	if d == null or d.soft == null:
		return "not on the GPU"
	var w := _wetness(s)
	var sum := [0.0, 0.0, 0.0, 0.0, 0.0]
	var many := [0, 0, 0, 0, 0]
	for i in w.size():
		var b := clampi(int((0.4 - d.soft.topo.points[i].y) / 0.8 * 5.0), 0, 4)
		sum[b] += w[i]
		many[b] += 1
	return " ".join(range(5).map(func(b: int) -> String: return "%.2f" % (sum[b] / maxi(1, many[b]))))
