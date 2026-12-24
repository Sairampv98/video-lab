extends SceneTree
## The same plain SoftBody3D nodes with the plugin off and on.  -- off|on film   or   -- off|on time POINTS_PER_SIDE SHEETS
const Take := preload("res://addons/godot_tinynedo/fast/takeover.gd")
var on := false

func _initialize() -> void:
	_go.call_deferred()

func _mat(c: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.roughness = 0.8
	return m

func _solid(s: Shape3D, mesh: Mesh, at: Vector3) -> void:
	var b := StaticBody3D.new()
	var c := CollisionShape3D.new()
	c.shape = s
	b.add_child(c)
	var m := MeshInstance3D.new()
	m.mesh = mesh
	m.material_override = _mat(Color(0.55, 0.57, 0.6))
	b.add_child(m)
	b.position = at
	root.add_child(b)

func _sheet(n: int, size: float, at: Vector3, c: Color, up := false) -> SoftBody3D:
	var p := PlaneMesh.new()
	p.size = Vector2(size, size)
	p.subdivide_width = n - 2
	p.subdivide_depth = n - 2
	if up:
		p.orientation = PlaneMesh.FACE_Z
	var b := SoftBody3D.new()
	b.mesh = p
	b.total_mass = 0.3
	b.simulation_precision = 5
	b.position = at
	b.set_surface_override_material(0, _mat(c))
	root.add_child(b)
	return b

func _points(b: SoftBody3D) -> PackedVector3Array:
	var d: Variant = Take.driver(b)
	if d != null and d.soft != null:
		return d.world.points_of(d.soft)
	var p := PackedVector3Array()
	for i in b.get_point_count():
		p.append(b.get_point_transform(i))
	return p

func _go() -> void:
	var a := OS.get_cmdline_user_args()
	on = a[0] == "on"
	if on:
		root.add_child(Take.new())
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.86, 0.89, 0.93)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color.WHITE
	env.environment.ambient_light_energy = 0.45
	root.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, -35, 0)
	sun.shadow_enabled = true
	root.add_child(sun)
	var cam := Camera3D.new()
	root.add_child(cam)
	var ball := SphereShape3D.new()
	ball.radius = 0.4
	var round_ := SphereMesh.new()
	round_.radius = 0.4
	round_.height = 0.8
	var who := "%s %s" % [ProjectSettings.get_setting("physics/3d/physics_engine"), a[0]]
	if a[1] == "time":
		cam.look_at_from_position(Vector3(0, 1.5, 3), Vector3.ZERO)
		_solid(ball, round_, Vector3.ZERO)
		for k in int(a[3]):
			_sheet(int(a[2]), 1.2, Vector3(0, 0.5 + 0.05 * k, 0), Color(0.8, 0.25, 0.2))
		var t: Array = []
		var was := 0
		for i in 150:
			await process_frame
			var now := Time.get_ticks_usec()
			if i > 50:
				t.append((now - was) / 1000.0)
			was = now
		t.sort()
		print("SIDE ", who, " ", a.slice(2), " whole frame ms median ", snappedf(t[t.size() / 2], 0.01), " p95 ", snappedf(t[int(t.size() * 0.95)], 0.01))
		quit()
		return
	cam.fov = 40
	cam.look_at_from_position(Vector3(0, 1.7, 5.6), Vector3(0, 0.35, 0))
	var floor_ := BoxShape3D.new()
	floor_.size = Vector3(12, 1, 12)
	var slab := BoxMesh.new()
	slab.size = floor_.size
	_solid(floor_, slab, Vector3(0, -0.9, 0))
	_solid(ball, round_, Vector3(-1.5, 0, 0))
	_solid(ball, round_, Vector3(0.1, 0, 0))
	var one := _sheet(48, 1.2, Vector3(-1.5, 0.6, 0), Color(0.8, 0.25, 0.2))
	var low := _sheet(40, 1.2, Vector3(0.1, 0.6, 0), Color(0.95, 0.75, 0.2))
	var top := _sheet(40, 1.0, Vector3(0.1, 0.8, 0), Color(0.2, 0.45, 0.8))
	var flag := _sheet(36, 1.0, Vector3(1.75, 0.75, 0), Color(0.25, 0.6, 0.35), true)
	for r in 36:
		flag.set_point_pinned(r * 36, true)
	var wind := Area3D.new()
	var c := CollisionShape3D.new()
	c.shape = BoxShape3D.new()
	c.shape.size = Vector3(1.8, 2, 3)
	wind.add_child(c)
	wind.position = Vector3(1.9, 0.75, 0)
	wind.wind_force_magnitude = 4.0
	var from := Node3D.new()
	wind.add_child(from)
	from.rotation_degrees.y = -70
	wind.wind_source_path = wind.get_path_to(from)
	root.add_child(wind)
	for i in 180:
		await physics_frame
	var said := ""
	for w in [["one", one], ["low", low], ["top", top]]:
		var p := _points(w[1])
		var mid := Vector3(-1.5 if w[0] == "one" else 0.1, 0, 0)
		var inside := 0
		var gap := 9.0
		var y := 0.0
		for q in p:
			var l := q.distance_to(mid) - 0.4
			gap = minf(gap, l)
			inside += 1 if l < -0.002 else 0
			y = maxf(y, q.y)
		var n := int(sqrt(p.size()))
		var long := 0.0
		for i in p.size():
			if i % n < n - 1:
				long = maxf(long, p[i].distance_to(p[i + 1]) / ((1.0 if w[0] == "top" else 1.2) / (n - 1)))
		said += " | %s top %.3f deepest %.0f mm inside %d of %d longest edge %.2f" % [w[0], y, minf(gap, 0.0) * -1000, inside, p.size(), long]
	print("SIDE ", who, " film", said)
	quit()
