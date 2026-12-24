extends "res://hard_base.gd"
# -- CLIP SECONDS [precision] : a person in three skirts, two sleeves, a cape and long hair, dancing
# With FLESH=0.025 in the environment the body is soft, its computed points that many metres apart
const Dress := preload("res://dress.gd")
const PATH := [[0.0, 8.0, 0.0, "flying_forward"], [2.0, 8.0, 28.0, "flying_forward"], [4.5, 3.2, 41.0, "glide"], [5.6, 2.0, 42.0, "freefall"], [6.2, -1.9, 42.3, "freefall"], [8.2, -2.2, 42.5, "swim_idle"], [9.4, 0.35, 42.7, "idle_subtle"], [14.0, 0.35, 42.7, "idle_subtle"]]
func way(t: float) -> Array:                  # height, along, clip
	for k in PATH.size() - 1:
		if t <= PATH[k + 1][0]:
			var u: float = (t - PATH[k][0]) / (PATH[k + 1][0] - PATH[k][0]); var h: float = PATH[k + 1][0] - PATH[k][0]; var out := []
			for c in [1, 2]:
				var m0: float = slope(k, c) * h; var m1: float = slope(k + 1, c) * h
				out.append((2*u**3 - 3*u*u + 1) * PATH[k][c] + (u**3 - 2*u*u + u) * m0 + (3*u*u - 2*u**3) * PATH[k + 1][c] + (u**3 - u*u) * m1)
			return out + [PATH[k + 1][3]]
	return [PATH[-1][1], PATH[-1][2], PATH[-1][3]]
func slope(k: int, c: int) -> float:
	if c == 2 and k <= 1: return 14.0
	if k == 0 or k == PATH.size() - 1 or (PATH[k][c] - PATH[k - 1][c]) * (PATH[k + 1][c] - PATH[k][c]) <= 0.0: return 0.0
	return (PATH[k + 1][c] - PATH[k - 1][c]) / (PATH[k + 1][0] - PATH[k - 1][0])
var costs := []
var film := OS.get_environment("FILM")         # "on" or "off": only for a picture of it with --write-movie, without measuring
func _initialize() -> void:
	await process_frame
	var a := OS.get_cmdline_user_args(); var clip := ""
	if film == "off": ProjectSettings.set_setting("tinynedo/soft_bodies_on_gpu", false)
	set_stage()
	var who := load_glb("res://person.glb"); who.scale = Vector3.ONE * 1.7; stage.add_child(who)
	var ap: AnimationPlayer = who.find_children("*", "AnimationPlayer", true, false)[0]
	for n in ap.get_animation_list(): if a[0] in n: clip = n
	var dive := a[0] == "dive"
	if dive:
		clip = "flying_forward"; who.position = Vector3(0, 8, 0)
		for n in stage.get_children():
			if n is StaticBody3D: n.position.y = -4
			if n is MeshInstance3D: n.position = Vector3(42, -4, 0); n.scale = Vector3.ONE * 4
		var f = load("res://addons/godot_tinynedo/fluid_area.gd").new(); var c := CollisionShape3D.new(); c.shape = BoxShape3D.new(); c.shape.size = Vector3(20, 4, 20); f.add_child(c); f.position = Vector3(42, -2, 0); stage.add_child(f)
		var see := MeshInstance3D.new(); see.mesh = BoxMesh.new(); see.mesh.size = Vector3(20, 4, 20); see.position = f.position; var wm := StandardMaterial3D.new(); wm.albedo_color = Color(0.2, 0.45, 0.6, 0.35); wm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; see.material_override = wm; stage.add_child(see)
	var skel: Skeleton3D = who.find_children("*", "Skeleton3D", true, false)[0]
	var body: MeshInstance3D = who.find_children("body", "MeshInstance3D", true, false)[0]
	print("TIME loaded ", Time.get_ticks_msec())
	var d := Dress.new(body); var clothes := {}
	print("TIME skin read ", Time.get_ticks_msec(), " points ", d.topo.points.size(), " tris ", d.topo.tris.size() / 3)
	var hip := skel.get_bone_global_rest(skel.find_bone("leg_1_l")).origin; var shoulder := skel.get_bone_global_rest(skel.find_bone("arm_1_l")).origin
	var elbow := skel.get_bone_global_rest(skel.find_bone("arm_2_l")).origin; var hand := skel.get_bone_global_rest(skel.find_bone("hand_l_2")).origin; var neck := skel.get_bone_global_rest(skel.find_bone("neck")).origin
	var waist := hip.y + 0.055; var torso := func(p: Vector3) -> bool: return absf(p.z) < absf(shoulder.z) * 0.95
	var wide := 72
	for layer in 3:
		var g: PackedFloat32Array = d.girth(waist, wide, torso); var pts := PackedVector3Array(); var rows := 18; var drop: float = [0.30, 0.25, 0.19][layer]
		for r in rows:
			for c in wide:
				var u := r / float(rows - 1); var ang := TAU * c / wide
				var rad: float = g[c] + 0.006 + 0.005 * layer + u * (0.10 + 0.035 * layer) + 0.02 * minf(1.0, u * 5.0)
				pts.append(Vector3(cos(ang) * rad, waist - u * drop * 0.9, sin(ang) * rad))
		clothes["skirt%d" % layer] = d.garment(pts, wide, true, [Color(0.95, 0.92, 0.85), Color(0.75, 0.2, 0.25), Color(0.2, 0.25, 0.5)][layer], who, func(i: int) -> bool: return i < 72)
	for side in [1, -1]:
		var s := Vector3(1, 1, side * signf(shoulder.z) * signf(shoulder.z)); var A := shoulder * s; var B := hand * s; var ax := (B - A).normalized(); var e1 := ax.cross(Vector3.RIGHT).normalized(); var e2 := ax.cross(e1); var pts := PackedVector3Array(); var mid := PackedVector3Array()
		var fits := PackedFloat32Array()       # cut to the arm: along every direction out from its middle until 6 mm outside the skin
		for r in 20:
			var at := A.lerp(B, 0.24 + 0.68 * r / 19.0); var tries := PackedVector3Array()
			for c in 28:
				for k in 16: tries.append(at + (e1 * cos(TAU * c / 28) + e2 * sin(TAU * c / 28)) * (0.004 + 0.004 * k))
			var far := Dress.signed(tries, d.topo.points, d.topo.tris, 0.04)
			var ring := PackedFloat32Array()
			for c in 28:
				var out := 0.064
				for k in 16:
					if far[c * 16 + k] > 0.006: out = 0.004 + 0.004 * k; break
				ring.append(out)
			for c in 28: fits.append((ring[(c + 27) % 28] + 2.0 * ring[c] + ring[(c + 1) % 28]) / 4.0 + 0.002)
			if r % 6 == 0: print("SLEEVE ", side, " row ", r, " fitted radius mm, least ", snappedf(1700 * Array(ring).min(), 1), " most ", snappedf(1700 * Array(ring).max(), 1), ", was ", snappedf((0.036 + 0.03 * (r / 19.0) ** 2) * 1700, 1))
		for r in 20:
			for c in 28:
				var u := r / 19.0; var at := A.lerp(B, 0.24 + 0.68 * u); var ang := TAU * c / 28
				pts.append(at + (e1 * cos(ang) + e2 * sin(ang)) * (fits[r * 28 + c] + 0.03 * u * u)); mid.append(at)
		clothes["sleeve%d" % (1 if side > 0 else 0)] = d.garment(pts, 28, true, Color(0.9, 0.75, 0.3), who, func(i: int) -> bool: return i < 28, mid)
	var pts := PackedVector3Array()
	for r in 26:
		for c in 30:
			var u := r / 25.0; var z := lerpf(-1.0, 1.0, c / 29.0) * absf(shoulder.z) * (0.95 + 0.5 * u)
			pts.append(Vector3(-0.075 - 0.05 * u - 0.01 * cos(z * 20.0), neck.y - 0.03 - 0.42 * u, z))
	clothes["cape"] = d.garment(pts, 30, false, Color(0.35, 0.1, 0.45), who, func(i: int) -> bool: return i < 30)
	print("TIME clothes made ", Time.get_ticks_msec())
	for k in clothes:
		clothes[k].total_mass = 0.25; clothes[k].linear_stiffness = 1.0; clothes[k].simulation_precision = int(a[2]) if a.size() > 2 else 8; clothes[k].bend_give = 5.0; clothes[k].air_drag = 0.6; clothes[k].damping_coefficient = 0.5
		clothes[k].self_collision = k == "cape"
	if dive:                                    # inner heavy, middle light, outer: +z half six times as heavy as the other
		clothes["skirt0"].total_mass = 0.8; clothes["skirt1"].total_mass = 0.1; clothes["skirt2"].total_mass = 0.35; clothes["skirt2"].heaviest = 6.0
		var sm: ArrayMesh = clothes["skirt2"].mesh; var arr := sm.surface_get_arrays(0); var col := PackedColorArray()
		for i in arr[Mesh.ARRAY_VERTEX].size(): col.append(Color(1, 1 if i % 72 < 36 else 0, 1))
		arr[Mesh.ARRAY_COLOR] = col; sm.clear_surfaces(); sm.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	var hair = load("res://addons/godot_tinynedo/strands.gd").new()
	hair.strands = 3500; hair.points_each = 16; hair.length = 0.42; hair.uneven = 0.15; hair.comb = Vector3(-1, -0.6, 0); hair.lie = 0.75; hair.touch_body = true; hair.stiffness = Vector2(12, 0); hair.root_tint = Color(0.14, 0.07, 0.04); hair.tip_tint = Color(0.3, 0.16, 0.08); hair.half_width = 0.0016
	hair.only_bones = PackedStringArray(["head"]); hair.only_boxes = [AABB(Vector3(-0.2, 0.93, -0.2), Vector3(0.22, 0.2, 0.4))] as Array[AABB]
	body.add_child(hair)
	var fur = load("res://addons/godot_tinynedo/strands.gd").new(); var angles := []
	if dive:
		for k in clothes: clothes[k].dry_seconds = 2.0; clothes[k].air_drag = 1.0
		hair.dry_seconds = 2.0
		fur.strands = 9000; fur.length = 0.05; fur.density = 900.0; fur.dry_seconds = 2.0; fur.comb = Vector3(0, -1, 0); fur.root_tint = Color(0.5, 0.35, 0.2); fur.tip_tint = Color(1.0, 0.85, 0.6); fur.only_bones = PackedStringArray(["arm_", "leg_"]); body.add_child(fur)
	var flesh: Node = null
	if OS.get_environment("FLESH") != "":
		flesh = load("res://addons/godot_tinynedo/flesh.gd").new(); flesh.cell = float(OS.get_environment("FLESH")); body.add_child(flesh)
	ap.get_animation(clip).loop_mode = Animation.LOOP_LINEAR; ap.play(clip)
	cam.position = Vector3(2.3, 1.15, 1.3); cam.look_at(Vector3(0, 0.88, 0)); cam.fov = 56
	for k in 4:
		await process_frame
		print("TIME frame ", k, " ", Time.get_ticks_msec())
	var on := {}; for k in clothes: on[k] = clothes[k].on_gpu()
	print("DANCER ", clip, " on gpu ", on, " hair ", hair.on_gpu(), " ", hair.error, " flesh ", flesh != null and flesh.on_gpu())
	var SHOTS := 14 if dive else 8; var pics := []; var frames := int(float(a[1]) * 60); var dump := PackedByteArray(); var rest := PackedByteArray(); var info := {"garments": {}, "bone": []}
	var from := Dress.Pose.new(body); var world: Node = null
	for t in frames:
		await process_frame
		if dive:
			var w := way(t / 60.0); var old := who.position; who.position = Vector3(w[1], w[0], 0)
			if ap.current_animation != w[2]: ap.get_animation(w[2]).loop_mode = Animation.LOOP_LINEAR; ap.play(w[2], 0.35)
			cam.position = who.position + Vector3(0.6, 1.1, 3.6); cam.look_at(who.position + Vector3(0, 0.95, 0))
			if t % 30 == 29 and film == "":
				var hems := []
				for k in ["skirt0", "skirt1", "skirt2"]:
					var sd = load("res://addons/godot_tinynedo/fast/takeover.gd").driver(clothes[k]); var sp: PackedVector3Array = sd.world.points_of(sd.soft); var half := [0.0, 0.0]; var ring := 0.0
					for c in 72: ring += sp[c].y / 72.0
					for c in 72: half[0 if c < 36 else 1] += (sp[sp.size() - 72 + c].y - ring) / 36.0
					hems.append_array([(half[0] + half[1]) * 50.0] if k != "skirt2" else [half[0] * 100.0, half[1] * 100.0])
				print("HEM %4.1f s height %5.2f | hem against waist in cm: heavy skirt %4.0f, light skirt %4.0f, outer heavy half %4.0f, light half %4.0f" % [(t + 1) / 60.0, who.position.y, hems[0], hems[1], hems[2], hems[3]])
				var dr = load("res://addons/godot_tinynedo/fast/takeover.gd").driver(clothes["cape"]); var q: PackedVector3Array = dr.world.points_of(dr.soft); var top := Vector3.ZERO; var low := Vector3.ZERO
				for c in 30: top += q[c] / 30.0; low += q[q.size() - 1 - c] / 30.0
				var down := (low - top).normalized(); var rd := RenderingServer.get_rendering_device(); var mean := []
				var wet := rd.buffer_get_data(dr.world._buf.wet, dr.soft.first * 4, q.size() * 4).to_float32_array(); var sum := 0.0
				for x in wet: sum += x / wet.size()
				mean.append(sum)
				for h in [hair, fur]:
					var vl := rd.buffer_get_data(h._hair._buf.vel).to_float32_array(); sum = 0.0; var fastest := 0.0
					for x in range(h.points_each * 4 - 1, vl.size(), h.points_each * 4): sum += vl[x] / (vl.size() / (h.points_each * 4)); fastest = maxf(fastest, Vector3(vl[x-3], vl[x-2], vl[x-1]).length())
					mean.append(sum); mean.append(fastest)
				print("DIVE %4.1f s  speed %5.1f m/s  height %5.2f  cape %4.0f deg from down, %4.0f%% of its length | wet: cape %.2f hair %.2f fur %.2f | fastest hair %.1f fur %.1f m/s" % [(t + 1) / 60.0, who.position.distance_to(old) * 60, who.position.y, rad_to_deg(down.angle_to(Vector3.DOWN)), 100 * low.distance_to(top) / (0.42 * 1.7), mean[0], mean[1], mean[3], mean[2], mean[4]])
		if t in [1, 10, 20, 40, 59]: print("TIME t", t, " ", Time.get_ticks_msec(), " cpu ms ", "", hair._world.cost)
		if t == 0: hair._world.profile = true
		if t > 60 and hair._world.cost.has("steps"): costs.append(hair._world.cost.duplicate())
		if film != "": continue
		if t % (frames / SHOTS) == frames / SHOTS - 1:
			await RenderingServer.frame_post_draw
			pics.append(root.get_texture().get_image())
			var skin: PackedFloat32Array = d.rows.duplicate()
			if flesh != null:                      # the skin as the GPU has bent it
				var bent := RenderingServer.get_rendering_device().buffer_get_data(RenderingServer.mesh_surface_get_vertex_buffer_rd_rid(flesh._own.get_rid(), 0)).to_float32_array(); var far := 0.0
				for v in d.topo.of.size():
					var i: int = d.topo.of[v]
					far = maxf(far, Vector3(bent[v * 3], bent[v * 3 + 1], bent[v * 3 + 2]).distance_to(d.topo.points[i]))
					for c in 3: skin[i * 20 + c] = bent[v * 3 + c]
				print("FLESH bent %.1f mm at most" % (1700.0 * far))
			dump.append_array(from.points(skin).to_byte_array())
			for k in clothes:
				var dr = load("res://addons/godot_tinynedo/fast/takeover.gd").driver(clothes[k])
				dump.append_array(dr.world.points_of(dr.soft).to_byte_array())
				if not info.garments.has(k):
					var topo: Dictionary = dr.soft.topo; var links := []
					for c in topo.colours + [topo.serial]:
						for e in c[1].size(): if c[1][e] < 0.5: links.append(c[0][e * 2]); links.append(c[0][e * 2 + 1])
					info.garments[k] = {"n": topo.points.size(), "tris": Array(topo.tris), "links": links, "thick": dr.soft.thick, "substeps": dr.soft.substeps, "held": Array(dr.soft.on_skin)}
					rest.append_array(dr.soft.rest.to_byte_array())
	if film != "":
		quit()
		return
	for i in d.topo.points.size():
		var m := 0
		for x in 8: if d.rows[i * 20 + 12 + x] > d.rows[i * 20 + 12 + m]: m = x
		info.bone.append(skel.get_bone_name(from._of[int(d.rows[i * 20 + 4 + m])]))
	info.order = clothes.keys()
	info.samples = pics.size(); info.skin = d.topo.points.size(); info.tris = Array(d.topo.tris)
	print("TIME dumped ", Time.get_ticks_msec())
	var out := FileAccess.open("res://dump_%s.json" % a[0], FileAccess.WRITE); out.store_string(JSON.stringify(info, "", false)); out.close()
	out = FileAccess.open("res://dump_%s.bin" % a[0], FileAccess.WRITE); out.store_buffer(rest); out.store_buffer(dump); out.close()
	sheet(pics, 7 if dive else 4, "res://dancer_%s.png" % a[0])
	var said := "COSTS median ms"
	for k in ["cpu shapes", "cpu tick", "move and hash", "find", "hair", "steps"]:
		var l := costs.map(func(c): return c.get(k, 0.0)); l.sort(); said += " | %s %.2f" % [k, l[l.size() / 2] if l.size() else -1.0]
	print(said, " | points ", costs[-1].get("points") if costs.size() else -1)
	quit()
