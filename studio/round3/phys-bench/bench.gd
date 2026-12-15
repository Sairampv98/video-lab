extends Node3D
## phys-presets comparison bench. One scene, one test per run (or all side by side for the look picture).
##   godot --headless --path . res://bench.tscn --fixed-fps 60 -- --test xpbd|soft|rigid|base --grid 12 --frames 240
##   godot --path . res://bench.tscn --write-movie D:/x/frame.png --fixed-fps 60 --quit-after 100 -- --test all
##   godot --path . res://bench.tscn --write-movie ... -- --test particles --frames 90
## Each run prints one line: BENCH {"test", "engine", "points", "ms_tick", "ms_tick_max", "hash", ...}.
## The physics engine (Jolt or GodotPhysics3D) comes from project.godot or override.cfg.
## Cost = wall time per frame (headless, --fixed-fps: one physics tick per frame, frames back to back), averaged over
## all ticks after the first 10, minus the 'base' test (an empty scene). The xpbd sheet steps inside _physics_process.

var args := {}
var test := "all"
var grid := 12
var frames := 240
var tick := 0
var t_sum := 0.0
var t_max := 0.0
var sheet: PhysLiveSheet
var soft: SoftBody3D
var bodies: Array[RigidBody3D] = []
var parts: GPUParticles3D
var _counted := 0
var _soft_mesh: PlaneMesh
var _last_us := 0


func _ready() -> void:
	var raw := OS.get_cmdline_user_args()
	var i := 0
	while i < raw.size():
		args[raw[i].trim_prefix("--")] = raw[i + 1] if i + 1 < raw.size() else ""
		i += 2
	test = args.get("test", "all")
	grid = int(args.get("grid", "12"))
	frames = int(args.get("frames", "240"))
	_stage()
	var x := -1.8 if test == "all" else 0.0
	if test in ["xpbd", "all"]:
		_add_xpbd(Vector3(x, 1.2, 0)); _caption("phys-presets cloth\n(GDScript XPBD, wind)", x); x += 1.2
	if test in ["soft", "all"]:
		_add_soft(Vector3(x, 1.2, 0)); _caption("SoftBody3D\n(Jolt)", x); x += 1.2
	if test in ["rigid", "all"]:
		_add_rigid(Vector3(x, 0, 0)); _caption("RigidBody3D x64\n(Jolt)", x); x += 1.2
	if test in ["particles", "all"]:
		_add_particles(Vector3(x, 1.2, 0)); _caption("GPUParticles3D\n(fixed seed)", x)


func _caption(text: String, x: float) -> void:
	if test != "all":
		return
	var l := Label3D.new()
	l.text = text
	l.font_size = 64
	l.pixel_size = 0.0011
	l.modulate = Color("#1B1F2A")
	l.outline_size = 0
	l.position = Vector3(x, 0.12, 0.9)
	l.rotation_degrees = Vector3(-20, 0, 0)
	add_child(l)


func _stage() -> void:
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color("#E9E2D4")
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(1, 0.98, 0.95)
	env.environment.ambient_light_energy = 0.6
	env.environment.tonemap_mode = Environment.TONE_MAPPER_AGX
	add_child(env)
	var sun := DirectionalLight3D.new()
	sun.shadow_enabled = true
	sun.light_energy = 1.8
	add_child(sun)
	sun.look_at_from_position(Vector3(-2, 4, 3), Vector3.ZERO, Vector3.UP)
	var cam := Camera3D.new()
	cam.keep_aspect = Camera3D.KEEP_WIDTH
	cam.fov = 60.0
	add_child(cam)
	cam.look_at_from_position(Vector3(0, 1.5, 5.2) if test == "all" else Vector3(0, 1.0, 2.2), Vector3(0, 0.75, 0), Vector3.UP)
	cam.current = true
	# floor: static body + visible plane
	var fl := StaticBody3D.new()
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(20, 0.2, 20)
	cs.shape = bs
	cs.position = Vector3(0, -0.1, 0)
	fl.add_child(cs)
	add_child(fl)
	var mi := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(20, 20)
	mi.mesh = pm
	var m := StandardMaterial3D.new()
	m.albedo_color = Color("#d9cfbd")
	mi.material_override = m
	add_child(mi)


func _mat(c: String) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(c)
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.roughness = 0.8
	return m


func _add_xpbd(at: Vector3) -> void:
	sheet = PhysLiveSheet.new()
	sheet.preset = String(args.get("preset", "cloth"))
	sheet.size = Vector2(0.6, 0.6)
	sheet.cells = Vector2i(grid, grid)
	sheet.wind = Vector3(0, 0, float(args.get("wind", "1.5")))
	sheet.gust = 0.5
	sheet.material = _mat("#3B82F6")
	sheet.position = at
	sheet.rotation_degrees = Vector3(0, 0, 0)
	add_child(sheet)


func _add_soft(at: Vector3) -> void:
	soft = SoftBody3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(0.6, 0.6)
	pm.subdivide_width = grid - 1
	pm.subdivide_depth = grid - 1
	soft.mesh = pm
	_soft_mesh = pm
	soft.material_override = _mat("#EF4444")
	soft.simulation_precision = 5
	soft.total_mass = 0.15 * 0.36
	soft.linear_stiffness = 0.6
	soft.damping_coefficient = 0.02
	soft.drag_coefficient = 0.02
	soft.position = at
	add_child(soft)
	# pin the -X edge
	await get_tree().physics_frame
	var arrays := pm.get_mesh_arrays()
	var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	for vi in verts.size():
		if verts[vi].x < -0.299:
			soft.set_point_pinned(vi, true)


func _add_rigid(at: Vector3) -> void:
	# 64 thin "cards" dropped in a slightly rotated grid: they land, slide and stack
	var n := int(args.get("bodies", "64"))
	var side := int(ceil(sqrt(float(n))))
	for k in n:
		var b := RigidBody3D.new()
		var cs := CollisionShape3D.new()
		var bs := BoxShape3D.new()
		bs.size = Vector3(0.09, 0.012, 0.13)
		cs.shape = bs
		b.add_child(cs)
		var mi := MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = bs.size
		mi.mesh = bm
		mi.material_override = _mat("#F5B731" if k % 2 == 0 else "#2EC4B6")
		b.add_child(mi)
		b.mass = 0.02
		b.position = at + Vector3((k % side) * 0.07 - side * 0.035, 0.6 + (k / side) * 0.05 + (k % 3) * 0.02, ((k * 7) % side) * 0.03 - side * 0.015)
		b.rotation = Vector3(0.3 * sin(k * 1.7), 0.5 * k, 0.3 * cos(k * 2.3))
		add_child(b)
		bodies.append(b)


func _add_particles(at: Vector3) -> void:
	parts = GPUParticles3D.new()
	parts.amount = int(args.get("amount", "2000"))
	parts.lifetime = 3.0
	parts.preprocess = 0.0
	parts.fixed_fps = 60
	parts.interpolate = false
	parts.use_fixed_seed = true
	parts.seed = 1234
	parts.explosiveness = 0.0
	var pm := ParticleProcessMaterial.new()
	pm.direction = Vector3(0, 1, 0)
	pm.spread = 35.0
	pm.initial_velocity_min = 0.5
	pm.initial_velocity_max = 1.4
	pm.gravity = Vector3(0, -1.2, 0)
	pm.damping_min = 0.6
	pm.damping_max = 1.0
	pm.angular_velocity_min = -360.0
	pm.angular_velocity_max = 360.0
	pm.turbulence_enabled = true
	pm.turbulence_noise_strength = 1.2
	pm.collision_mode = ParticleProcessMaterial.COLLISION_RIGID
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents = Vector3(0.2, 0.05, 0.2)
	parts.process_material = pm
	var q := QuadMesh.new()
	q.size = Vector2(0.03, 0.04)
	q.material = _mat("#FFFBF2")
	parts.draw_pass_1 = q
	parts.visibility_aabb = AABB(Vector3(-3, -2, -3), Vector3(6, 6, 6))
	parts.position = at
	var col := GPUParticlesCollisionBox3D.new()
	col.size = Vector3(4, 0.1, 4)
	col.position = Vector3(0, -at.y - 0.05, 0)
	parts.add_child(col)
	add_child(parts)


func _physics_process(_delta: float) -> void:
	# cost = wall time of one whole frame (headless + --fixed-fps: frames run back to back, one physics tick each);
	# subtract the 'base' test's figure to get the physics cost alone
	tick += 1
	var now := Time.get_ticks_usec()
	if tick > 10:
		var tp := (now - _last_us) / 1000.0
		t_sum += tp
		t_max = maxf(t_max, tp)
		_counted += 1
	_last_us = now
	if tick >= frames:
		_finish()


func _finish() -> void:
	var h := HashingContext.new()
	h.start(HashingContext.HASH_SHA256)
	var points := 0
	if sheet:
		h.update(sheet.sheet.x.to_byte_array())
		points += sheet.sheet.n
	if soft:
		var pv := PackedVector3Array()
		var cnt: int = _soft_mesh.get_mesh_arrays()[Mesh.ARRAY_VERTEX].size()
		for vi in cnt:
			pv.append(soft.get_point_transform(vi))
		h.update(pv.to_byte_array())
		points += cnt
	for b in bodies:
		var pv := PackedVector3Array([b.global_position, b.global_basis.x, b.global_basis.y])
		h.update(pv.to_byte_array())
		points += 1
	var line := {"test": test, "engine": String(ProjectSettings.get_setting("physics/3d/physics_engine")), "points": points,
		"grid": grid, "ticks": tick, "ms_tick": snappedf(t_sum / maxi(1, _counted), 0.001), "ms_tick_max": snappedf(t_max, 0.001),
		"hash": h.finish().hex_encode().substr(0, 16)}
	if sheet:
		line["xpbd_last_step_ms"] = snappedf(sheet.last_step_ms, 0.001)
		line["preset"] = sheet.preset
	print("BENCH ", JSON.stringify(line))
	if not args.has("hold"):
		get_tree().quit()
