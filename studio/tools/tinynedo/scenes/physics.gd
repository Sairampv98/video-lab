extends "res://hard_base.gd"
# Friction, density, gravity, fluids against what physics says. Everything in one scene, 4 m apart. -- [tag]
const Fluid := preload("res://addons/godot_tinynedo/fluid_area.gd")
var HIGH := 50.0; var x := 0.0; var got := {}; var bad := 0
func place() -> float: x += 4.0; return x
func box(at: Vector3, size: Vector3, density: float, flow := Vector3.ZERO) -> Area3D:
	var f := Fluid.new(); var c := CollisionShape3D.new(); c.shape = BoxShape3D.new(); c.shape.size = size; f.add_child(c); f.density = density; f.flow = flow; f.position = at; stage.add_child(f); return f
func soft(mesh: Mesh, at: Transform3D, set_: Dictionary) -> SoftBody3D:
	var s = load("res://addons/godot_tinynedo/soft_body.gd").new(); s.mesh = mesh; s.transform = at; s.linear_stiffness = 1.0; s.damping_coefficient = 0.0
	for k in set_: s.set(k, set_[k])
	stage.add_child(s); return s
func mid(s: SoftBody3D) -> Vector3:
	var d = load("res://addons/godot_tinynedo/fast/takeover.gd").driver(s); var p: PackedVector3Array = d.world.points_of(d.soft); var m := Vector3.ZERO
	for q in p: m += q / p.size()
	return m
func check(what: String, is_: float, low: float, high: float) -> void:
	var ok := is_ >= low and is_ <= high; bad += int(not ok)
	print("PHYS ", "ok   " if ok else "WRONG", " ", what, ": ", snappedf(is_, 0.001), " (", low, " to ", high, ")")
func _initialize() -> void:
	await process_frame
	root.add_child(stage)
	if OS.get_cmdline_user_args().size() > 0: Engine.physics_ticks_per_second = int(OS.get_cmdline_user_args()[0])
	if OS.get_cmdline_user_args().size() > 1: HIGH = float(OS.get_cmdline_user_args()[1])
	var fps := Engine.physics_ticks_per_second
	var pm := PlaneMesh.new(); pm.size = Vector2(0.6, 0.6); pm.subdivide_width = 14; pm.subdivide_depth = 14
	var sm := SphereMesh.new(); sm.radius = 0.3; sm.height = 0.6; sm.radial_segments = 24; sm.rings = 12
	var g := {}
	for k in [1.0, 0.165, 0.0, -1.0]: g[k] = soft(pm, Transform3D(Basis(), Vector3(place(), HIGH, 0)), {"gravity_scale": k})
	var fall := {}                              # 0.108 kg on 0.36 m²: at 1.2 kg/m³ sqrt(2 m g / (rho A)) = 2.21 m/s
	for r in [1.2, 4.8, 0.3]: var X := place(); box(Vector3(X, 50, 0), Vector3(3, 60, 3), r); fall[r] = soft(pm, Transform3D(Basis(), Vector3(X, 60, 0)), {"total_mass": 0.108, "air_drag": 1.0, "bend_give": 0.0})
	var slide := {}
	for m in [0.02, 0.09, 0.2, 1.0]:              # slope 20 degrees, tan 0.364; with the slope's friction 1 it counts as its root
		var X := place(); var b := StaticBody3D.new(); var c := CollisionShape3D.new(); c.shape = BoxShape3D.new(); c.shape.size = Vector3(3, 0.2, 9); b.add_child(c); b.position = Vector3(X, 20, 0); b.rotation.x = deg_to_rad(20); stage.add_child(b)
		slide[m] = soft(pm, Transform3D(Basis(Vector3.RIGHT, deg_to_rad(20)), Vector3(X, 20, 0) + b.basis.y * 0.115), {"friction": m})
	var pool := {}
	for d in [500.0, 1500.0, 1000.0]: var X := place(); box(Vector3(X, 0, 0), Vector3(3, 4, 3), 1000.0); pool[d] = soft(pm, Transform3D(Basis(), Vector3(X, 1.0, 0)), {"density": d, "total_mass": 0.1})
	var balls := {}
	for m in [5.0, 56.5, 160.0]: var X := place(); box(Vector3(X, 0, 0), Vector3(3, 4, 3), 1000.0); balls[m] = soft(sm, Transform3D(Basis(), Vector3(X, 1.9, 0)), {"total_mass": m, "pressure_coefficient": 40.0})
	var strips := {}
	for v in [0.0, 0.5, 2.0]:
		var X := place(); box(Vector3(X, 0, 0), Vector3(3, 4, 3), 1000.0, Vector3(0, 0, v)); var s := soft(pm, Transform3D(Basis(Vector3.RIGHT, PI / 2), Vector3(X, 0, 0)), {"total_mass": 0.2, "density": 1500.0}); strips[v] = s; s.set_meta("at", Vector3(X, 0, 0))
		for i in 16: s.set_point_pinned(i, true)
	var oil := place(); box(Vector3(oil, 0, 0), Vector3(3, 4, 3), 1000.0); var later := soft(pm, Transform3D(Basis(), Vector3(oil, 1, 0)), {"density": 500.0, "total_mass": 0.1})
	var wash := place(); var fast := soft(pm, Transform3D(Basis(), Vector3(wash, 8, 0)), {"total_mass": 0.1}); box(Vector3(wash, 0, 0), Vector3(3, 4, 3), 1000.0)
	for k in 4: await physics_frame
	var y0 := {}; for k in g: y0[k] = mid(g[k]).y
	var y1 := {}
	var z0 := {}; for m in slide: z0[m] = mid(slide[m])
	fast.apply_central_impulse(Vector3(0, -2.0, 0))      # 20 m/s down into the water
	for t in fps / 2: await physics_frame
	for k in g: y1[k] = mid(g[k]).y
	for t in fps / 2: await physics_frame
	for k in g: check("gravity_scale %s, m/s2" % k, (2.0 * y1[k] - y0[k] - mid(g[k]).y) * 4.0, 9.8 * k - 0.1, 9.8 * k + 0.1)
	for t in fps / 2: await physics_frame
	var a := {}; for r in fall: a[r] = mid(fall[r]).y
	for t in fps / 2: await physics_frame
	for r in fall: check("falling flat in %s kg/m3, m/s" % r, (a[r] - mid(fall[r]).y) * 2.0, sqrt(1.2 / r) * 2.21 * 0.9, sqrt(1.2 / r) * 2.21 * 1.1)
	for m in slide: check("friction %s on 20 degrees slides, m" % m, mid(slide[m]).distance_to(z0[m]), 0.0 if m > 0.14 else 0.4, 0.1 if m > 0.14 else 8.0)
	for t in fps: await physics_frame
	for d in pool: y1[d] = mid(pool[d]).y
	for t in fps: await physics_frame
	for d in pool:                              # half density times area times speed squared = weight less lift
		var v: float = signf(1000.0 / d - 1.0) * sqrt(absf(0.1 * 9.8 * (1.0 - 1000.0 / d)) / (500.0 * 0.36))
		check("cloth of %s kg/m3 in water, m/s upwards" % d, mid(pool[d]).y - y1[d], v - 0.012, v + 0.012)
	check("ball 5 kg floats high, y", mid(balls[5.0]).y, 2.15, 2.32)
	check("ball 56.5 kg floats half in, y", mid(balls[56.5]).y, 1.93, 2.05)
	check("ball 160 kg sinks, y", mid(balls[160.0]).y, -900.0, 1.0)
	for v in strips: print("PHYS strip ", v, " ", mid(strips[v]) - strips[v].get_meta("at"))
	for v in strips: check("strip in a flow of %s m/s goes along, m" % v, mid(strips[v]).z, [-0.03, 0.08, 0.2][[0.0, 0.5, 2.0].find(v)], [0.03, 0.31, 0.31][[0.0, 0.5, 2.0].find(v)])
	y1[0] = mid(later).y; later.density = 3000.0
	check("cloth shot in at 20 m/s is stopped, y", mid(fast).y, -2.2, 2.1)
	for t in fps: await physics_frame
	check("cloth of 500 made 3000 while it rises, m in 1 s", mid(later).y - y1[0], -0.09, -0.04)
	print("PHYS fps ", fps, ": ", bad, " wrong"); quit()
