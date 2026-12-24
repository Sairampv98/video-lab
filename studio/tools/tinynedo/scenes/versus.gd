extends SceneTree
## Godot's own way against the plugin, on the same task, in the same light. Godot is on the left, the plugin on the right.
##   -- cloth|hair|fire|water|break  film     both side by side: four pictures in versus_NAME.png, and what can be measured
##   -- cloth|hair|fire|water|break  watch    both, until the window is closed
##   -- cloth|hair|fire|water|break  godot|ours|none    one of them alone, or the empty scene: whole frames by the clock
## Godot's side uses what Godot 4.8 offers for the task and is set up as well as we know: SoftBody3D with Jolt, cards of hair on
## SpringBoneSimulator3D, GPUParticles3D with turbulence and collision, a pane that is swapped for pieces cut beforehand.
const A := "res://addons/godot_tinynedo/"
const APART := 1.05                       # metres from the middle to each side
const FRAMES := 300
const HEAD := 0.22                        # radius
const BOX := Vector3(1.4, 0.8, 1.4)       # of the water
const FILL := Vector3(0.45, 0.9, 1.0)     # part of the box that is full at the start

var what := ""
var how := ""
var tick := 0
var sheets := {}                          # side: [lower, upper]
var movers: Array[Node3D] = []            # they swing from side to side
var hair_godot: SpringBoneSimulator3D
var hair_points := PackedVector3Array()
var hair_ours: Node
var drops: GPUParticles3D
var water: Node3D
var corks := {}
var balls := {}


func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	what = a[0]
	how = a[1]
	root.size = Vector2i(1280, 720)
	await process_frame
	_stage()
	var t0 := Time.get_ticks_usec()
	for side in ["godot", "ours"]:
		if how == side or how in ["film", "watch"]:
			var x := -APART if side == "godot" else APART
			call("_%s_%s" % [what, side], x)
			_label("Godot's own" if side == "godot" else "plugin", x)
	var start := (Time.get_ticks_usec() - t0) / 1000.0
	if how == "watch":
		while true:
			await _step()
	elif how == "film":
		await _film()
	else:
		await _time(start)
	quit()


func _step() -> void:
	tick += 1
	for m in movers:
		m.position.x = m.get_meta("x") + 0.3 * sin(tick * 0.09)
	await process_frame


func _time(start: float) -> void:
	var skip := 10 if what == "break" else 90      # the pane breaks early; the others are to run evenly first
	var ms: Array[float] = []
	for t in FRAMES:
		var t0 := Time.get_ticks_usec()
		await _step()
		if t >= skip:
			ms.append((Time.get_ticks_usec() - t0) / 1000.0)
	ms.sort()
	print("VERSUS %s %s | whole frame median %.2f ms, 19 of 20 under %.2f, worst %.2f | start %.1f ms%s" % [what, how, ms[ms.size() / 2],
			ms[int(ms.size() * 0.95)], ms[-1], start, _wrong()])


func _film() -> void:
	var at: Array = {"break": [14, 22, 34, 120], "water": [14, 32, 70, 298]}.get(what, [40, 75, 110, 200])
	var out := Image.create(1280, 720, false, Image.FORMAT_RGB8)
	for t in FRAMES:
		await _step()
		if t in at:
			await RenderingServer.frame_post_draw
			var i := root.get_texture().get_image()
			i.convert(Image.FORMAT_RGB8)
			i.resize(640, 360, Image.INTERPOLATE_LANCZOS)
			var k := at.find(t)
			out.blit_rect(i, Rect2i(0, 0, 640, 360), Vector2i(640 * (k % 2), 360 * (k / 2)))
	out.save_png("res://versus_%s.png" % what)
	print("VERSUS %s film | %s%s" % [what, call("_say_" + what), _wrong()])


## The plugin falls back to Godot without a word on the screen: then this would compare Godot with itself.
func _wrong() -> String:
	var bad := ""
	if sheets.has("ours") and not (sheets.ours[0].on_gpu() and sheets.ours[1].on_gpu()):
		bad = "cloth not on the GPU"
	if hair_ours != null and not hair_ours.on_gpu():
		bad = "hair not on the GPU"
	for n in root.get_children():
		if n.get("why_not") is String and n.why_not != "":
			bad = n.why_not
	return " | WRONG " + bad if bad != "" else ""


# ------------------------------------------------------------------------------------------------ the stage

func _mat(c: Color, both := false) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = 0.7
	if both:
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
	if c.a < 1.0:
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	return m


func _stage() -> void:
	var dark := what == "fire"
	var cam := Camera3D.new()
	cam.fov = 29
	root.add_child(cam)
	cam.look_at_from_position(Vector3(0, 1.5, 4.3), Vector3(0, 0.85, 0))
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.05, 0.06, 0.09) if dark else Color(0.62, 0.69, 0.77)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.65, 0.7, 0.8)
	env.environment.ambient_light_energy = 0.25 if dark else 0.5
	env.environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	root.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-0.9, 0.7, 0)
	sun.light_energy = 0.3 if dark else 1.0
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


func _label(text: String, x: float) -> void:
	var l := Label3D.new()
	l.text = text
	l.font_size = 64
	l.pixel_size = 0.0016
	l.outline_size = 16
	l.position = Vector3(x, 1.8, 0)
	root.add_child(l)


func _ball(b: PhysicsBody3D, r: float, at: Vector3, c: Color) -> PhysicsBody3D:
	var s := CollisionShape3D.new()
	s.shape = SphereShape3D.new()
	s.shape.radius = r
	b.add_child(s)
	var m := MeshInstance3D.new()
	m.mesh = SphereMesh.new()
	m.mesh.radius = r
	m.mesh.height = 2 * r
	m.material_override = _mat(c)
	b.add_child(m)
	b.position = at
	root.add_child(b)
	return b


func _mover(b: Node3D) -> void:
	b.set_meta("x", b.position.x)
	movers.append(b)


# ------------------------------------------------------------------------------------------------ cloth: two sheets on a ball

func _cloth(side: String, x: float) -> void:
	_ball(StaticBody3D.new(), 0.35, Vector3(x, 0.75, 0), Color(0.6, 0.6, 0.62))
	var two := []
	for k in 2:
		var b: SoftBody3D = SoftBody3D.new() if side == "godot" else load(A + "soft_body.gd").new()
		var p := PlaneMesh.new()
		p.size = Vector2.ONE * [1.2, 1.0][k]
		p.subdivide_width = 46
		p.subdivide_depth = 46
		b.mesh = p
		b.total_mass = 0.3
		b.simulation_precision = 5
		b.position = Vector3(x, 1.2 + 0.15 * k, 0)
		b.set_surface_override_material(0, _mat([Color(0.95, 0.75, 0.2), Color(0.2, 0.4, 0.8)][k], true))
		root.add_child(b)
		two.append(b)
	sheets[side] = two


func _cloth_godot(x: float) -> void:
	_cloth("godot", x)


func _cloth_ours(x: float) -> void:
	_cloth("ours", x)


## How many points of the upper sheet are nearer to the ball than the lower sheet is in the same direction, and what is in the ball.
func _say_cloth() -> String:
	var out := ""
	for side in sheets:
		var middle := Vector3(-APART if side == "godot" else APART, 0.75, 0)
		var at := []
		for b in sheets[side]:
			var p := PackedVector3Array()
			for i in b.mesh.surface_get_arrays(0)[0].size():
				p.append(b.get_point_transform(i) - middle)
			at.append(p)
		var deepest := 0.0
		for p in at:
			for q in p:
				deepest = maxf(deepest, 0.35 - q.length())
		var through := 0
		var asked := 0
		for i in range(0, at[1].size(), 7):
			var q: Vector3 = at[1][i]
			if q.y < 0.0:
				continue                       # below the middle the sheets hang free, and "nearer to the ball" says nothing
			var best := -1.0
			var under := 0.0
			for l in at[0]:
				var same: float = l.normalized().dot(q.normalized())
				if same > best:
					best = same
					under = l.length()
			asked += 1
			through += int(q.length() < under)
		out += "%s: upper sheet under the lower at %d of %d points, deepest in the ball %.0f mm; " % [side, through, asked, deepest * 1000]
	return out


# ------------------------------------------------------------------------------------------------ hair on a head that swings

func _head(x: float) -> PhysicsBody3D:
	var b := AnimatableBody3D.new()
	b.sync_to_physics = false
	_ball(b, HEAD, Vector3(x, 1.2, 0), Color(0.35, 0.22, 0.14))
	_mover(b)
	return b


## 200 cards with a drawn picture of strands, each on a chain of 7 bones: how hair is made in Godot today.
func _hair_godot(x: float) -> void:
	const CARDS := 200
	const JOINTS := 7
	const LONG := 0.4
	var head := _head(x)
	var sk := Skeleton3D.new()
	head.add_child(sk)
	sk.add_bone("head")
	var p := PackedVector3Array()
	var n := PackedVector3Array()
	var uv := PackedVector2Array()
	var bones := PackedInt32Array()
	var weights := PackedFloat32Array()
	var index := PackedInt32Array()
	for c in CARDS:
		var y := 1.0 - 1.1 * (c + 0.5) / CARDS                     # the upper half and a little more
		var turn := c * 2.39996
		var out := Vector3(cos(turn) * sqrt(1 - y * y), y, sin(turn) * sqrt(1 - y * y))
		var at := out * HEAD
		var parent := 0
		var from := Vector3.ZERO
		var across := out.cross(Vector3.UP).normalized() if absf(y) < 0.99 else Vector3.RIGHT
		for j in JOINTS:
			var b := sk.add_bone("h%d_%d" % [c, j])
			sk.set_bone_parent(b, parent)
			sk.set_bone_rest(b, Transform3D(Basis(), at - from))
			sk.reset_bone_pose(b)
			for s in 2:
				p.append(at + across * (0.035 if s else -0.035))
				n.append(at.normalized())
				uv.append(Vector2(s, j / float(JOINTS - 1)))
				bones.append_array([b, 0, 0, 0])
				weights.append_array([1.0, 0.0, 0.0, 0.0])
			if j < JOINTS - 1:
				var v := p.size() - 2
				index.append_array([v, v + 1, v + 2, v + 1, v + 3, v + 2])
			parent = b
			from = at
			at += (out.lerp(Vector3.DOWN, minf(1.0, 0.35 + 0.3 * j))).normalized() * LONG / (JOINTS - 1)
			if at.length() < HEAD + 0.012:
				at = at.normalized() * (HEAD + 0.012)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = p
	arrays[Mesh.ARRAY_NORMAL] = n
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_BONES] = bones
	arrays[Mesh.ARRAY_WEIGHTS] = weights
	arrays[Mesh.ARRAY_INDEX] = index
	var m := MeshInstance3D.new()
	m.mesh = ArrayMesh.new()
	m.mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var look := _mat(Color.WHITE, true)
	look.albedo_texture = _strand_picture()
	look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	look.alpha_scissor_threshold = 0.3
	look.alpha_antialiasing_mode = BaseMaterial3D.ALPHA_ANTIALIASING_ALPHA_TO_COVERAGE
	m.material_override = look
	sk.add_child(m)
	m.skin = sk.create_skin_from_rest_transforms()
	m.skeleton = NodePath("..")
	var sim := SpringBoneSimulator3D.new()
	sk.add_child(sim)
	var skull := SpringBoneCollisionSphere3D.new()
	skull.radius = HEAD
	sim.add_child(skull)
	skull.bone_name = "head"
	sim.setting_count = CARDS
	for c in CARDS:
		sim.set_root_bone_name(c, "h%d_0" % c)
		sim.set_end_bone_name(c, "h%d_%d" % [c, JOINTS - 1])
		sim.set_enable_all_child_collisions(c, true)
		sim.set_radius(c, 0.01)
		sim.set_stiffness(c, 0.6)
		sim.set_drag(c, 0.25)
		sim.set_gravity(c, 1.0)
	hair_godot = sim
	# The skeleton takes the bones back after drawing, so they are read at the moment they are done.
	sim.modification_processed.connect(func() -> void:
		hair_points.clear()
		for b in range(1, sk.get_bone_count()):
			hair_points.append(sk.get_bone_global_pose(b).origin))


func _strand_picture() -> ImageTexture:
	var dice := RandomNumberGenerator.new()
	dice.seed = 1
	var i := Image.create(64, 128, true, Image.FORMAT_RGBA8)
	i.fill(Color(0.4, 0.25, 0.15, 0))
	for s in 34:
		var x := dice.randi_range(1, 61)
		var shade := dice.randf_range(0.6, 1.15)
		for y in dice.randi_range(100, 128):
			for w in 2:
				i.set_pixel(x + w, y, Color(0.42 * shade, 0.27 * shade, 0.16 * shade, 1))
	i.generate_mipmaps()
	return ImageTexture.create_from_image(i)


func _hair_ours(x: float) -> void:
	var head := _head(x)
	var h: Node = load(A + "strands.gd").new()
	h.strands = 8000
	h.points_each = 16
	h.length = 0.4
	h.uneven = 0.2
	h.lie = 0.75
	h.stiffness = Vector2(12, 0)              # what the property's own help says for long hair
	var above: Array[AABB] = [AABB(Vector3(-1, -0.1 * HEAD, -1), Vector3(2, 2, 2))]
	h.only_boxes = above
	h.root_tint = Color(0.8, 0.8, 0.8)
	h.tip_tint = Color(1.5, 1.35, 1.2)
	head.get_child(1).add_child(h)
	hair_ours = h


func _say_hair() -> String:
	var worst := [0.0, 0.0]
	var n := [0, 0]
	for q in hair_points:
		worst[0] = maxf(worst[0], HEAD - q.length())
		n[0] += int(q.length() < HEAD - 0.002)
	var p := RenderingServer.get_rendering_device().buffer_get_data(hair_ours._hair._buf.pos).to_float32_array()
	for i in range(0, p.size() - 3, 4):
		var l := (Vector3(p[i], p[i + 1], p[i + 2]) - movers[1].global_position).length()
		worst[1] = maxf(worst[1], HEAD - l)
		n[1] += int(l < HEAD - 0.002)
	return "godot: 200 cards, %d of %d points in the head, deepest %.0f mm; ours: 8000 strands, %d of %d in it, deepest %.0f mm" % [
			n[0], hair_points.size(), worst[0] * 1000, n[1], p.size() / 4, worst[1] * 1000]


# ------------------------------------------------------------------------------------------------ a fire with a ball that moves in it

func _in_fire(x: float) -> PhysicsBody3D:
	var b := AnimatableBody3D.new()
	b.sync_to_physics = false
	_ball(b, 0.2, Vector3(x, 0.8, 0), Color(0.6, 0.6, 0.62))
	_mover(b)
	return b


## A torn puff: noise that fades to the edge.
func _puff() -> ImageTexture:
	var noise := FastNoiseLite.new()
	noise.frequency = 0.022
	noise.fractal_octaves = 4
	var i := Image.create(128, 128, true, Image.FORMAT_RGBA8)
	for y in 128:
		for x in 128:
			var r := Vector2(x - 63.5, y - 63.5).length() / 63.5
			var full := clampf(1.15 - r + 0.9 * noise.get_noise_2d(x, y) - 0.35, 0.0, 1.0) * clampf(4.0 * (1.0 - r), 0.0, 1.0)
			i.set_pixel(x, y, Color(1, 1, 1, full))
	i.generate_mipmaps()
	return ImageTexture.create_from_image(i)


func _particles(n: int, life: float, size: float, colours: Array, add: bool, x: float) -> GPUParticles3D:
	var g := GPUParticles3D.new()
	g.amount = n
	g.lifetime = life
	g.preprocess = life
	g.fixed_fps = 60
	var q := QuadMesh.new()
	q.size = Vector2.ONE * size
	var look := StandardMaterial3D.new()
	look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	look.blend_mode = BaseMaterial3D.BLEND_MODE_ADD if add else BaseMaterial3D.BLEND_MODE_MIX
	look.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	look.vertex_color_use_as_albedo = true
	look.albedo_texture = _puff()
	look.proximity_fade_enabled = true
	look.proximity_fade_distance = 0.15
	q.material = look
	g.draw_pass_1 = q
	var m := ParticleProcessMaterial.new()
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	m.emission_sphere_radius = 0.18
	m.direction = Vector3.UP
	m.spread = 12.0
	m.initial_velocity_min = 0.5
	m.initial_velocity_max = 1.1
	m.gravity = Vector3(0, 1.6, 0)
	m.angle_min = 0
	m.angle_max = 360
	m.turbulence_enabled = true
	m.turbulence_noise_strength = 1.2
	m.turbulence_noise_scale = 2.0
	m.turbulence_influence_min = 0.05
	m.turbulence_influence_max = 0.15
	m.collision_mode = ParticleProcessMaterial.COLLISION_RIGID
	m.collision_friction = 0.0
	m.collision_bounce = 0.0
	var ramp := GradientTexture1D.new()
	ramp.gradient = Gradient.new()
	ramp.gradient.offsets = PackedFloat32Array([0.0, 0.25, 0.6, 1.0])
	ramp.gradient.colors = PackedColorArray(colours)
	m.color_ramp = ramp
	g.process_material = m
	g.position = Vector3(x, 0.12, 0)
	root.add_child(g)
	return g


func _fire_godot(x: float) -> void:
	_particles(260, 1.0, 0.36, [Color(1, 0.6, 0.2, 0.0), Color(1, 0.45, 0.1, 0.3), Color(0.9, 0.2, 0.03, 0.22), Color(0.3, 0.03, 0, 0)], true, x)
	var smoke := _particles(90, 2.2, 0.7, [Color(0.1, 0.1, 0.1, 0), Color(0.1, 0.1, 0.1, 0), Color(0.16, 0.16, 0.17, 0.3), Color(0.25, 0.25, 0.26, 0)], false, x)
	smoke.sorting_offset = -1
	var round_ := GPUParticlesCollisionSphere3D.new()
	round_.radius = 0.2
	_in_fire(x).add_child(round_)
	var lamp := OmniLight3D.new()
	lamp.light_color = Color(1, 0.55, 0.2)
	lamp.light_energy = 2.0
	lamp.omni_range = 4
	lamp.position = Vector3(x, 0.6, 0)
	root.add_child(lamp)


func _fire_ours(x: float) -> void:
	var f: Node3D = load(A + "fire.gd").new()
	f.position = Vector3(x, 0, 0)
	root.add_child(f)
	_in_fire(x)


func _say_fire() -> String:
	return "compare the pictures: does the flame go round the ball, and does it look like one flame"


# ------------------------------------------------------------------------------------------------ water let go in a box, with a cork

func _cork(side: String, x: float) -> RigidBody3D:
	var b: RigidBody3D = _ball(RigidBody3D.new(), 0.12, Vector3(x + 0.3, 1.0, 0), Color(0.9, 0.5, 0.15))
	b.mass = 2.0                              # about a quarter of the water it can push away
	corks[side] = b
	for k in 4:                               # sides for the cork
		var wall := StaticBody3D.new()
		var c := CollisionShape3D.new()
		c.shape = BoxShape3D.new()
		c.shape.size = Vector3(0.2, 3, 1.8)
		wall.add_child(c)
		wall.rotation.y = k * PI / 2
		wall.position = Vector3(x, 1.5, 0) + Vector3(0.8, 0, 0).rotated(Vector3.UP, k * PI / 2)
		root.add_child(wall)
	return b


## Drops that fall and hit the box, the cork too. Godot's particles do not know each other.
func _water_godot(x: float) -> void:
	const R := 0.022
	var full := BOX * FILL
	drops = GPUParticles3D.new()
	drops.amount = 8000
	drops.lifetime = 60.0
	drops.one_shot = true
	drops.explosiveness = 1.0
	drops.fixed_fps = 60
	drops.collision_base_size = R
	var s := SphereMesh.new()
	s.radius = R
	s.height = 2 * R
	s.radial_segments = 8
	s.rings = 4
	var look := _mat(Color(0.12, 0.4, 0.55, 0.75))
	look.roughness = 0.05
	s.material = look
	drops.draw_pass_1 = s
	var m := ParticleProcessMaterial.new()
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	m.emission_box_extents = full / 2
	m.gravity = Vector3(0, -9.8, 0)
	m.initial_velocity_max = 0.1
	m.spread = 180.0
	m.collision_mode = ParticleProcessMaterial.COLLISION_RIGID
	m.collision_friction = 0.02
	m.collision_bounce = 0.15
	drops.process_material = m
	drops.position = Vector3(x - (BOX.x - full.x) / 2, full.y / 2, 0)
	drops.visibility_aabb = AABB(Vector3(-2, -2, -2), Vector3(4, 4, 4))
	root.add_child(drops)
	for k in 5:
		var w := GPUParticlesCollisionBox3D.new()
		w.size = Vector3(0.4, 3, 2.2) if k < 4 else Vector3(2.2, 0.4, 2.2)
		if k < 4:
			w.rotation.y = k * PI / 2
			w.position = Vector3(x, 1.4, 0) + Vector3(BOX.x / 2 + 0.2, 0, 0).rotated(Vector3.UP, k * PI / 2)
		else:
			w.position = Vector3(x, -0.2, 0)
		root.add_child(w)
	var round_ := GPUParticlesCollisionSphere3D.new()
	round_.radius = 0.12
	_cork("godot", x).add_child(round_)


func _water_ours(x: float) -> void:
	water = load(A + "water.gd").new()
	water.size = BOX
	water.cells = 32
	water.fill_to = FILL
	water.position = Vector3(x, 0, 0)
	root.add_child(water)
	_cork("ours", x)


func _say_water() -> String:
	var p: PackedVector3Array = water._liquid.drops()
	var mean := 0.0
	for q in p:
		mean += q.y * water.cell() / p.size()
	var box := drops.capture_aabb()
	return "%.2f m of water expected at rest | godot: drops lie up to %.2f m high, cork at %.2f; ours: level %.2f, cork at %.2f" % [
			BOX.y * FILL.x * FILL.y, box.end.y + drops.position.y, corks.godot.position.y, 2 * mean, corks.ours.position.y]


# ------------------------------------------------------------------------------------------------ a pane that a ball flies through

const PANE := Vector3(1.0, 1.2, 0.008)
const GLASS := 24.0                       # kg: 2,500 for a cubic metre

func _glass() -> StandardMaterial3D:
	var m := _mat(Color(0.6, 0.85, 0.85, 0.45))
	m.roughness = 0.1
	return m


func _shot(side: String, x: float) -> void:
	var b: RigidBody3D = _ball(RigidBody3D.new(), 0.1, Vector3(x, 0.75, 3.0), Color(0.85, 0.3, 0.2))
	b.mass = 2.0
	b.continuous_cd = true
	b.linear_velocity = Vector3(0, 1.0, -10)
	balls[side] = b


## The pane is swapped for 30 boxes as soon as the ball is at it, and they are pushed by their distance from it.
func _break_godot(x: float) -> void:
	var middle := Vector3(x, PANE.y / 2, 0)
	var pane := MeshInstance3D.new()
	pane.mesh = BoxMesh.new()
	pane.mesh.size = PANE
	pane.material_override = _glass()
	pane.position = middle
	root.add_child(pane)
	var near := Area3D.new()
	var c := CollisionShape3D.new()
	c.shape = BoxShape3D.new()
	c.shape.size = PANE + Vector3(0, 0, 0.1)
	near.add_child(c)
	near.position = middle
	root.add_child(near)
	var part := Vector3(PANE.x / 5, PANE.y / 6, PANE.z)
	near.body_entered.connect(func(ball: Node3D) -> void:
		if not pane.visible or not ball is RigidBody3D:
			return
		pane.visible = false
		for i in 30:
			var r := RigidBody3D.new()
			var s := CollisionShape3D.new()
			s.shape = BoxShape3D.new()
			s.shape.size = part * 0.98
			r.add_child(s)
			var see := MeshInstance3D.new()
			see.mesh = BoxMesh.new()
			see.mesh.size = part
			see.material_override = pane.material_override
			r.add_child(see)
			r.mass = GLASS / 30
			r.position = middle - PANE / 2 + part * Vector3(i % 5 + 0.5, i / 5 + 0.5, 0.5)
			root.add_child(r)
			var far: float = r.position.distance_to(ball.position)
			r.linear_velocity = ball.linear_velocity * 0.4 * maxf(0.0, 1.0 - far / 0.6))
	_shot("godot", x)


func _break_ours(x: float) -> void:
	var g: Node3D = load(A + "breakable.gd").new()
	g.mesh = BoxMesh.new()
	g.mesh.size = PANE
	g.kind = g.Kind.GLASS
	g.strength = 150.0
	g.mass = GLASS
	g.reach = 0.6
	g.pieces = 30
	g.freeze = true
	g.material = _glass()
	g.position = Vector3(x, PANE.y / 2, 0)
	root.add_child(g)
	_shot("ours", x)


func _say_break() -> String:
	return "the ball at the end: godot %s, ours %s" % [balls.godot.position.snappedf(0.01), balls.ours.position.snappedf(0.01)]
