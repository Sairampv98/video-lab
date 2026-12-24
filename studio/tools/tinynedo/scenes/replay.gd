extends SceneTree
## Cloth, fur, fire, water with a cork and a pane that breaks: computed, recorded, and played from the recording.
##   -- record [SECONDS]  writes replay.res, and pictures of what was computed
##   -- check             plays it, and compares the same moments with those pictures
##   -- time live|play    whole frames by the clock
const A := "res://addons/godot_tinynedo/"
const AT := [15, 30, 45, 70, 100, 140]        # pictures of the recording that are looked at
const SIZE := Vector2i(1280, 720)

var stage := Node3D.new()
var replay: Node3D


func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	root.size = SIZE
	await process_frame
	var what: String = a[0]
	_surroundings()
	_things()
	if what != "time" or a[1] == "play":
		replay = load(A + "replay.gd").new()
		replay.name = "Replay"
		replay.mode = 1 if what == "record" else 2
		replay.seconds = float(a[1]) if what == "record" and a.size() > 1 else 5.0
		stage.add_child(replay)
	var t0 := Time.get_ticks_usec()
	root.add_child(stage)
	var start := (Time.get_ticks_usec() - t0) / 1000.0
	match what:
		"record":
			await _record()
		"check":
			await _check(start)
		"time":
			await _time(a[1], start)
	quit()


func _record() -> void:
	var t0 := Time.get_ticks_usec()
	for k in AT:                               # of a run before this one: glass does not break twice the same way
		if FileAccess.file_exists("res://live_%d.png" % k):
			DirAccess.remove_absolute("res://live_%d.png" % k)
	while replay.recording == null or replay.recording.count < replay.seconds * replay.rate:
		await RenderingServer.frame_post_draw
		if replay.why_not != "":
			print("REPLAY WRONG ", replay.why_not)
			return
		var n: int = replay.recording.count
		if n - 1 in AT and not FileAccess.file_exists("res://live_%d.png" % (n - 1)):
			root.get_texture().get_image().save_png("res://live_%d.png" % (n - 1))
	await process_frame
	var r: Resource = replay.recording
	print("REPLAY record | %d pictures in %.1f s of real time, %d late | in memory %.1f MB, file %.1f MB" % [r.count, (Time.get_ticks_usec() - t0) / 1.0e6,
		replay.late, r.bytes() / 1.0e6, FileAccess.get_file_as_bytes(replay.file).size() / 1.0e6])
	for t in r.tracks:
		var sum := 0
		for d in t.data:
			sum += d.size()
		if t.kind != "body":
			print("REPLAY    %s %s: %.0f kB a picture, %.0f before packing" % [t.kind, t.path, sum / 1000.0 / t.data.size(), t.size / 1000.0])


func _check(start: float) -> void:
	replay.playing = false
	var line := "REPLAY check | start %.0f ms |" % start
	var both := Image.create(SIZE.x, SIZE.y / 3 * 2, false, Image.FORMAT_RGB8)
	for k in AT.size():
		if AT[k] >= replay.recording.count:
			break
		replay.time = AT[k] / replay.recording.rate
		await process_frame
		await RenderingServer.frame_post_draw
		var now := root.get_texture().get_image()
		var was := Image.load_from_file("res://live_%d.png" % AT[k])
		now.convert(Image.FORMAT_RGB8)
		was.convert(Image.FORMAT_RGB8)
		var m: Dictionary = now.compute_image_metrics(was, false)
		line += " %d: %.1f dB" % [AT[k], m.peak_snr]
		if k in [1, 2, 4]:
			for z in 2:
				var i: Image = [was, now][z]
				i.resize(SIZE.x / 3, SIZE.y / 3)
				both.blit_rect(i, Rect2i(0, 0, SIZE.x / 3, SIZE.y / 3), Vector2i([1, 2, 4].find(k) * SIZE.x / 3, z * SIZE.y / 3))
	print(line, " | above: computed, below: played" if replay.why_not == "" else " WRONG " + replay.why_not)
	both.save_png("res://replay.png")


func _time(how: String, start: float) -> void:
	var ms := []
	for t in 280:
		var t0 := Time.get_ticks_usec()
		await process_frame
		if t > 20:
			ms.append((Time.get_ticks_usec() - t0) / 1000.0)
	ms.sort()
	print("REPLAY time %s | median %.2f ms, 19 of 20 under %.2f, worst %.2f | start %.0f" % [how, ms[ms.size() / 2], ms[int(ms.size() * 0.95)], ms[-1], start])


# --------------------------------------------------------------------------------------------------------------------

func _mat(c: Color, both := false) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	if c.a < 1.0:
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	if both:
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m


func _surroundings() -> void:
	var cam := Camera3D.new()
	cam.fov = 50
	root.add_child(cam)
	cam.look_at_from_position(Vector3(0, 2.0, 5.6), Vector3(0, 0.7, 0))
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.16, 0.19, 0.26)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.6, 0.65, 0.75)
	env.environment.ambient_light_energy = 0.4
	root.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-0.9, 0.7, 0)
	sun.shadow_enabled = true
	root.add_child(sun)
	var ground := StaticBody3D.new()
	var c := CollisionShape3D.new()
	c.shape = WorldBoundaryShape3D.new()
	ground.add_child(c)
	var see := MeshInstance3D.new()
	see.mesh = PlaneMesh.new()
	see.mesh.size = Vector2(14, 14)
	see.material_override = _mat(Color(0.45, 0.43, 0.4))
	ground.add_child(see)
	root.add_child(ground)


func _ball(b: PhysicsBody3D, called: String, r: float, at: Vector3, c: Color) -> PhysicsBody3D:
	var shape := CollisionShape3D.new()
	shape.shape = SphereShape3D.new()
	shape.shape.radius = r
	b.add_child(shape)
	var see := MeshInstance3D.new()
	see.name = "Look"
	see.mesh = SphereMesh.new()
	see.mesh.radius = r
	see.mesh.height = 2.0 * r
	see.material_override = _mat(c)
	b.add_child(see)
	b.name = called
	b.position = at
	stage.add_child(b)
	return b


func _put(script: String, called: String, at: Vector3, with: Dictionary, under: Node = stage) -> Node3D:
	var n: Node3D = load(A + script).new()
	n.name = called
	n.position = at
	for k in with:
		n.set(k, with[k])
	under.add_child(n)
	return n


func _things() -> void:
	_ball(StaticBody3D.new(), "Under", 0.35, Vector3(-2.2, 0.6, 0), Color(0.7, 0.7, 0.7))
	var sheet := PlaneMesh.new()
	sheet.size = Vector2.ONE * 1.2
	sheet.subdivide_width = 46
	sheet.subdivide_depth = 46
	_put("soft_body.gd", "Cloth", Vector3(-2.2, 1.3, 0), {"mesh": sheet, "total_mass": 0.3, "material_override": _mat(Color(0.75, 0.2, 0.25), true)})
	var head := _ball(StaticBody3D.new(), "Head", 0.3, Vector3(-1.1, 0.35, 0.6), Color(0.45, 0.3, 0.2))
	_put("strands.gd", "Fur", Vector3.ZERO, {"strands": 10000, "length": 0.08}, head.get_node("Look"))
	_put("fire.gd", "Fire", Vector3(0, 0, -0.4), {})
	_put("water.gd", "Water", Vector3(1.4, 0, 0.3), {"size": Vector3(1.4, 0.8, 1.4), "cells": 32, "fill_to": Vector3(0.45, 0.9, 1)})
	_ball(RigidBody3D.new(), "Cork", 0.12, Vector3(1.6, 0.7, 0.3), Color(0.9, 0.5, 0.15)).mass = 2.5
	var pane := BoxMesh.new()
	pane.size = Vector3(0.9, 1.1, 0.03)
	_put("breakable.gd", "Pane", Vector3(2.9, 0.55, -0.3), {"mesh": pane, "kind": 1, "strength": 150.0, "mass": 70.0, "reach": 0.6, "pieces": 30, "freeze": true,
		"material": _mat(Color(0.6, 0.85, 0.85, 0.45))})
	var shot: RigidBody3D = _ball(RigidBody3D.new(), "Shot", 0.12, Vector3(2.9, 0.7, 4.5), Color(0.8, 0.8, 0.8))
	shot.mass = 4.0
	shot.continuous_cd = true
	shot.linear_velocity = Vector3(0, 2.0, -9)
