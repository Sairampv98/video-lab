extends SceneTree
# What the quality slider saves and what it looks like. -- WHAT QUALITY film|time
# WHAT: cloth, hair, skin, fire, water
const A := "res://addons/godot_tinynedo/"
const Quality := preload("res://addons/godot_tinynedo/quality.gd")
const Takeover := preload("res://addons/godot_tinynedo/fast/takeover.gd")

var what := OS.get_cmdline_user_args()[0]
var q := OS.get_cmdline_user_args()[1].to_float()
var how := OS.get_cmdline_user_args()[2]
var stage := Node3D.new()
var cam := Camera3D.new()
var ball: AnimatableBody3D


func _initialize() -> void:
	_go()


func _mat(c: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = 0.6
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m


func _ball(r: float, at: Vector3) -> void:
	ball = AnimatableBody3D.new()
	ball.sync_to_physics = false
	var c := CollisionShape3D.new()
	c.shape = SphereShape3D.new()
	c.shape.radius = r
	ball.add_child(c)
	var m := MeshInstance3D.new()
	m.mesh = SphereMesh.new()
	m.mesh.radius = r
	m.mesh.height = 2.0 * r
	m.material_override = _mat(Color(0.85, 0.85, 0.9))
	ball.add_child(m)
	ball.position = at
	stage.add_child(ball)


func _look(from: Vector3, to: Vector3) -> void:
	cam.position = from
	cam.look_at(to)


func _cloth() -> void:
	_look(Vector3(0, 1.6, 2.6), Vector3(0, 0.6, 0))
	_ball(0.35, Vector3(0, 0.5, 0))
	for k in 2:
		var s: SoftBody3D = load(A + "soft_body.gd").new()
		s.mesh = PlaneMesh.new()
		s.mesh.size = Vector2.ONE * 1.5
		s.mesh.subdivide_width = 46
		s.mesh.subdivide_depth = 46
		s.total_mass = 0.4
		s.position.y = 1.0 + 0.1 * k
		s.rotation.y = 0.6 * k
		s.material_override = _mat([Color(0.7, 0.2, 0.2), Color(0.2, 0.35, 0.7)][k])
		stage.add_child(s)


func _hair() -> void:
	_look(Vector3(0.35, 0.1, 0.95), Vector3(0, -0.08, 0))
	var skull := MeshInstance3D.new()
	skull.mesh = SphereMesh.new()
	skull.mesh.radius = 0.1
	skull.mesh.height = 0.24
	skull.material_override = _mat(Color(0.85, 0.62, 0.5))
	stage.add_child(skull)
	var h: Node = load(A + "strands.gd").new()
	h.length = 0.42
	h.strands = 1100
	h.hairs_each = 14
	h.points_each = 16
	h.lie = 0.8
	h.stiffness = Vector2(12, 0)
	h.uneven = 0.12
	h.half_width = 0.00035
	h.shadows = true
	h.touch_body = true
	h.radius = 0.003
	h.frizz = 0.0015
	h.lock_width = Vector2(0.009, 0.004)
	h.comb = Vector3(0, -0.5, -0.9)
	h.parting = Vector3(0.8, 0, 0)
	h.only_boxes = [AABB(Vector3(-1, 0.055, -1), Vector3(2, 1, 2)), AABB(Vector3(-1, -0.05, -1), Vector3(2, 2, 0.995))] as Array[AABB]
	h.root_tint = Color(0.14, 0.07, 0.04)
	h.tip_tint = Color(0.3, 0.16, 0.08)
	h.wind = Vector3(-1.5, 0, 0)
	skull.add_child(h)


func _skin() -> void:
	_look(Vector3(0.25, 0.4, 0.6), Vector3(0, 0, 0))
	var m := MeshInstance3D.new()
	m.mesh = SphereMesh.new()
	m.mesh.radius = 0.2
	m.mesh.height = 0.3
	m.mesh.radial_segments = 128
	m.mesh.rings = 64
	m.material_override = _mat(Color(0.85, 0.62, 0.5))
	stage.add_child(m)
	m.add_child(load(A + "flesh.gd").new())
	_ball(0.05, Vector3(0.06, 0.3, 0.06))


func _fire() -> void:
	_look(Vector3(0, 1.4, 3.6), Vector3(0, 1.2, 0))
	stage.add_child(load(A + "fire.gd").new())


func _water() -> void:
	_look(Vector3(1.8, 1.7, 2.2), Vector3(0, 0.3, 0))
	var w: Node = load(A + "water.gd").new()
	w.fill_to = Vector3(0.4, 0.9, 1)
	stage.add_child(w)


func _go() -> void:
	await process_frame
	root.size = Vector2i(960, 720)
	Quality.value = q
	root.add_child(Takeover.new())
	root.add_child(stage)
	stage.add_child(cam)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.1, 0.11, 0.13) if what == "fire" else Color(0.72, 0.76, 0.82)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.8, 0.85, 1.0)
	env.environment.ambient_light_energy = 0.4
	stage.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-0.8, 0.6, 0)
	sun.shadow_enabled = true
	sun.light_energy = 0.3 if what == "fire" else 1.0
	stage.add_child(sun)
	call("_" + what)
	var own: Node = null                       # fire and water measure themselves
	for n in stage.get_children():
		if n.get("cost") != null:
			own = n
	var frames := []
	var gpu := []
	var draw := []
	var seen := root.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(seen, how == "time")
	var ticks := 200 if what in ["fire", "cloth"] else 110
	if how == "time" and OS.get_environment("SHORT") != "":
		ticks = 40
	for t in ticks:
		if what == "skin":
			ball.position.y = lerpf(0.3, 0.165, smoothstep(0, 60, t))
		var t0 := Time.get_ticks_usec()
		await physics_frame
		await process_frame
		var w := root.get_node_or_null("SoftWorld")
		if how == "time" and w != null:
			w.profile = true
		if own != null:
			own.profile = how == "time"
		if t > ticks / 4:
			frames.append((Time.get_ticks_usec() - t0) / 1000.0)
			draw.append(RenderingServer.viewport_get_measured_render_time_gpu(seen))
			if w != null:
				var sum := 0.0
				for k: String in w.cost:
					if k not in ["cpu shapes", "cpu tick", "points", "entries"]:
						sum += w.cost[k]
				gpu.append(sum)
			elif own != null:
				gpu.append(own.cost)
	for all: Array in [frames, gpu, draw]:
		all.sort()
	if how == "time":
		print("QUALITY %s %.2f | whole frame %.2f ms, solving %.2f ms, drawing %.2f ms | %s" % [what, q, frames[frames.size() / 2], gpu[gpu.size() / 2] if not gpu.is_empty() else 0.0,
			draw[draw.size() / 2], RenderingServer.get_video_adapter_name()])
	else:
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("res://quality_%s_%d.png" % [what, roundi(q * 100.0)])
		print("QUALITY %s %.2f filmed" % [what, q])
	quit()
