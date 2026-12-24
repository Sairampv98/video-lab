extends "res://physics.gd"
# Harder cases, each with what must come out. 4 m apart in one scene.
const Take := preload("res://addons/godot_tinynedo/fast/takeover.gd")
func pts(s) -> PackedVector3Array:
	var d = Take.driver(s); return d.world.points_of(d.soft)
func quick(s) -> float:
	var d = Take.driver(s); var v: PackedFloat32Array = RenderingServer.get_rendering_device().buffer_get_data(d.world._buf.vel, d.soft.first * 16, d.soft.points.size() * 16).to_float32_array(); var m := 0.0
	for i in v.size() / 4: m = maxf(m, Vector3(v[i * 4], v[i * 4 + 1], v[i * 4 + 2]).length())
	return m
func wet(s) -> float:
	var d = Take.driver(s); var v: PackedFloat32Array = RenderingServer.get_rendering_device().buffer_get_data(d.world._buf.wet, d.soft.first * 4, d.soft.points.size() * 4).to_float32_array(); var m := 0.0
	for q in v: m += q / v.size()
	return m
func long(s, n: int) -> float:                       # longest edge against its length at rest
	var p := pts(s); var d = Take.driver(s); var m := 0.0
	for i in p.size():
		if (i + 1) % n: m = maxf(m, p[i].distance_to(p[i + 1]) / d.soft.topo.points[i].distance_to(d.soft.topo.points[i + 1]))
	return m
func solid(shape: Shape3D, at: Vector3, moving := false) -> PhysicsBody3D:
	var b: PhysicsBody3D = AnimatableBody3D.new() if moving else StaticBody3D.new(); var c := CollisionShape3D.new(); c.shape = shape; b.add_child(c); b.position = at
	if moving: b.sync_to_physics = false
	stage.add_child(b); return b
func ball(r: float) -> SphereShape3D:
	var s := SphereShape3D.new(); s.radius = r; return s
func plane(w: float, n: int) -> PlaneMesh:
	var m := PlaneMesh.new(); m.size = Vector2(w, w); m.subdivide_width = n - 2; m.subdivide_depth = n - 2; return m
func _initialize() -> void:
	await process_frame
	root.add_child(stage)
	var up := Basis(Vector3.RIGHT, PI / 2); var pm := plane(0.6, 16)
	var sink := {}
	for k in {"water": 1, "honey": 1}:
		var X := place(); var f := box(Vector3(X, 0, 0), Vector3(3, 12, 3), 1000.0 if k == "water" else 1400.0); f.drag = 1.0 if k == "water" else 20.0
		sink[k] = soft(pm, Transform3D(Basis(), Vector3(X, 5, 0)), {"density": 3000.0, "total_mass": 0.2, "air_drag": 1.0, "soak": 0.0})
	var X := place(); box(Vector3(X, 50, 0), Vector3(3, 20, 3), 0.3); box(Vector3(X, 30, 0), Vector3(3, 20, 3), 4.8)
	var thin := soft(pm, Transform3D(Basis(), Vector3(X, 50, 0)), {"total_mass": 0.108, "air_drag": 1.0, "bend_give": 0.0})
	X = place(); var tide := box(Vector3(X, -5, 0), Vector3(3, 4, 3), 1000.0); var hung := soft(pm, Transform3D(up, Vector3(X, 0, 0)), {"total_mass": 0.2, "dry_seconds": 1.0})
	for i in 16: hung.set_point_pinned(i, true)
	var coarse := {}
	for r in [0.1, 0.3]: X = place(); solid(ball(r), Vector3(X, 0, 0)); coarse[r] = soft(plane(1.2, 4), Transform3D(Basis(), Vector3(X, r + 0.1, 0)), {"friction": 0.9})
	var hit := {}
	for v in [3.0, 10.0]:
		X = place(); var s := soft(plane(1.2, 32), Transform3D(up, Vector3(X, 0, 0)), {"total_mass": 0.3}); var ps := pts(s) if false else PackedVector3Array()
		for i in 32: s.set_point_pinned(i, true)
		hit[v] = [s, solid(ball(0.2), Vector3(X, 0, -1.5), true), 0.0, X]
	X = place(); solid(BoxShape3D.new(), Vector3(X, -0.5, 0)); var lid := solid(BoxShape3D.new(), Vector3(X, 1.0, 0), true); var pressed := soft(plane(0.8, 20), Transform3D(Basis(), Vector3(X, 0.05, 0)), {})
	X = place(); var big := soft(pm, Transform3D(Basis().scaled(Vector3.ONE * 2.0), Vector3(X, 0, 0)), {"gravity_scale": 0.0})
	var far := soft(pm, Transform3D(up, Vector3(5000, 0, 0)), {})
	for i in 16: far.set_point_pinned(i, true)
	for t in 3: await physics_frame
	var y := {}
	for t in 240:
		tide.position.y = clampf(-5.0 + t * 0.1, -5.0, 0.0) if t < 120 else maxf(-5.0, -0.1 * (t - 120))
		lid.position.y = maxf(0.53, 1.0 - t * 0.01)
		for v in hit: if hit[v][1].position.z < 0.35: hit[v][1].position.z += v / 60.0
		await physics_frame
		if t == 118: y["wet"] = wet(hung)
		if t in [60, 90]: for k in sink: y[k + str(t)] = mid(sink[k]).y
		if t in [90, 120]: y["thin%d" % t] = mid(thin).y
		if t % 3 == 0: for v in hit: hit[v][2] = maxf(hit[v][2], long(hit[v][0], 32))
	check("honey against water, sinking speed", (y.honey60 - y.honey90) / (y.water60 - y.water90), 0.12, 0.25)
	check("in thin air, m/s", (y.thin90 - y.thin120) * 2.0, 3.6, 5.0)
	var b0 := mid(thin).y
	check("wet while the tide is up", y.wet, 0.9, 1.01)
	check("wet 1.5 s after it fell, dry_seconds 1", wet(hung), 0.0, 0.5)
	for r in coarse: check("coarse sheet lies on a ball of %s m, height" % r, mid(coarse[r]).y, -0.6, 0.6)
	for v in hit:
		check("ball at %s m/s into a curtain, longest edge" % v, hit[v][2], 0.9, 1.3)
		var deep := 0.0; for p in pts(hit[v][0]): deep = maxf(deep, 0.2 - p.distance_to(hit[v][1].position))
		check("  in the ball mm", deep * 1000, -1, 5)
		var behind := 0; for p in pts(hit[v][0]): behind += int(p.z < hit[v][1].position.z - 0.1 and Vector2(p.x - hit[v][3], p.y).length() < 0.15)
		check("  points it went through", behind, 0, 0)
	check("pressed between two boxes 30 mm apart, fastest point m/s", quick(pressed), 0, 1); check("  its longest edge", long(pressed, 20), 0.9, 1.1)
	var w := 0.0; for p in pts(big): for q in pts(big): w = maxf(w, absf(p.x - q.x))
	check("node with scale 2, width m", w, 1.17, 1.23)
	check("5 km out, longest edge", long(far, 16), 0.9, 1.1); check("  fastest point m/s", quick(far), 0, 1.0)
	paused = true; var p0 := mid(big); var s0 := mid(thin); for t in 20: await process_frame
	check("paused, moved m", mid(thin).distance_to(s0), 0, 0.001); paused = false
	Engine.time_scale = 0.5; var half := soft(pm, Transform3D(Basis(), Vector3(place(), 0, 0)), {}); for t in 3: await physics_frame
	var h0 := mid(half).y; for t in 30: await physics_frame
	var h1 := mid(half).y; for t in 30: await physics_frame
	check("time_scale 0.5, m/s2 seen", (2.0 * h1 - h0 - mid(half).y) * 4.0, 2.3, 2.6); Engine.time_scale = 1.0
	await get_root().get_tree().create_timer(1.5).timeout
	var b1 := mid(thin).y; for t in 30: await physics_frame
	check("the same sheet later in dense air, m/s", (b1 - mid(thin).y) * 2.0, 0.95, 1.25)
	print("PHYS ", bad, " wrong"); quit()
