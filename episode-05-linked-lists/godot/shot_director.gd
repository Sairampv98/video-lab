# Pure time-function shot player for Episode 5 (linked lists), 30 fps Forward+ pretty.
#
# Local animation time `t` = (frame - 1) / FPS - head_s, so `t = 0.0` aligns to VO start
# and handles span `[-head_s, dur_s + tail_s)`.
#
# Usage:
#   godot --path . --rendering-method forward_plus -- --shot e05-05 --head 0.4 --dur 67.6 --tail 0.5 --still 29.0 --still-out ../renders/test_e05_05.png
#   godot --path . --rendering-method forward_plus --write-movie ../renders/e05-05/frame.png --fixed-fps 30 --resolution 1920x1080 -- --shot e05-05 --head 0.4 --dur 67.6 --tail 0.5
extends Node3D

const FPS := 30.0
const TRACK_COLS := 4
const TRACK_DX := 4.1
const TRACK_DZ := 3.75
const YARD_ORIGIN := Vector3(-6.15, 0.0, -3.0)
const MAINLINE_Z := -6.6

var yard: Node3D
var cam: Camera3D
var sun: DirectionalLight3D
var cam_attr: CameraAttributesPractical
var shot := "e05-01"
var head_s := 0.0
var length := 51.3
var tail_s := 0.0
var still_at := -1.0
var from_frame := 1
var to_frame := -1
var frame := 1

func arg(key: String, def := "") -> String:
	var a := OS.get_cmdline_user_args()
	var i := a.find(key)
	return a[i + 1] if i >= 0 and i + 1 < a.size() else def

func track_pos(idx: int) -> Vector3:
	var col := idx % TRACK_COLS
	var row := idx / TRACK_COLS
	return YARD_ORIGIN + Vector3(col * TRACK_DX, 0.0, row * TRACK_DZ)

func smooth(x: float) -> float:
	x = clampf(x, 0.0, 1.0)
	return x * x * (3.0 - 2.0 * x)

func span(t: float, a: float, b: float) -> float:
	return smooth((t - a) / maxf(0.001, b - a))

func default_dur(s: String) -> float:
	match s:
		"e05-01": return 51.3
		"e05-02": return 9.0
		"e05-03": return 57.6
		"e05-05": return 67.6
		"e05-06": return 65.4
		"e05-11": return 68.1
		"e05-14": return 53.7
		_: return -1.0

func _ready() -> void:
	shot = arg("--shot", "e05-01")
	length = float(arg("--dur", str(default_dur(shot))))
	head_s = float(arg("--head", "0.0"))
	tail_s = float(arg("--tail", "0.0"))
	still_at = float(arg("--still", "-1"))
	from_frame = int(arg("--from", "1"))
	to_frame = int(arg("--to", "-1"))

	if length <= 0.0:
		push_error("Unknown shot: " + shot)
		get_tree().quit(1)
		return

	yard = load("res://rail_yard.tscn").instantiate()
	add_child(yard)
	setup_pretty_look()

	var total_s := head_s + length + tail_s
	frame = from_frame
	if to_frame < 0:
		to_frame = int(round(total_s * FPS))
	if still_at >= 0.0:
		apply_shot(still_at)
	else:
		apply_shot(float(frame - 1) / FPS - head_s)

func setup_pretty_look() -> void:
	var env_node := WorldEnvironment.new()
	var env: Environment = load("res://looks/pretty/environment.tres").duplicate()
	env_node.environment = env
	add_child(env_node)

	sun = DirectionalLight3D.new()
	sun.light_energy = 1.6
	sun.light_color = Color("#fff4e6")
	sun.shadow_enabled = true
	sun.light_angular_distance = 2.5
	sun.shadow_blur = 1.5
	sun.directional_shadow_max_distance = 60.0
	add_child(sun)
	sun.look_at_from_position(Vector3(-8.0, 16.0, 6.0), Vector3.ZERO, Vector3.UP)

	var floor_mesh := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(400, 400)
	floor_mesh.mesh = pm
	floor_mesh.material_override = load("res://looks/pretty/floor.tres")
	floor_mesh.position = Vector3(0, -0.005, 0)
	floor_mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(floor_mesh)

	cam_attr = load("res://looks/pretty/camera_attributes.tres").duplicate()
	cam = Camera3D.new()
	cam.keep_aspect = Camera3D.KEEP_WIDTH
	cam.near = 0.1
	cam.far = 400.0
	cam.attributes = cam_attr
	add_child(cam)
	cam.make_current()

func coach(nm: String) -> Node3D:
	return yard.get_node("Coaches/Coach_" + nm)

func reset_scene() -> void:
	yard.get_node("Stage/Platform1").visible = false
	yard.get_node("MainLine").visible = false
	yard.get_node("Yard").visible = true
	yard.get_node("Yard/SwitchSpurs").visible = false
	yard.get_node("Pointers/HeadMarker").visible = false
	yard.get_node("Pointers/NullMarker").visible = false
	for nm in ["Mail", "Sleeper", "Guard", "Dining", "Extra", "Post", "Express"]:
		var c := coach(nm)
		c.visible = false
		c.scale = Vector3.ONE
		c.get_node("NextBoard").visible = true
		c.get_node("NextBoard").scale = Vector3.ONE
		c.get_node("HighlightPad").visible = false
	for i in 5:
		yard.get_node("Pointers/Link_%d" % i).visible = false
	yard.get_node("Pointers/Link_New").visible = false
	yard.get_node("Pointers/Link_Bad").visible = false

func set_coach(nm: String, pos: Vector3, next_txt: String, vis := true, pad_col := Color("00000000"), board_vis := true) -> void:
	var c := coach(nm)
	c.visible = vis
	c.position = pos + Vector3(0, 0.12, 0)
	var nb: Node3D = c.get_node("NextBoard")
	nb.visible = board_vis
	var lbl: Label3D = nb.get_node("NextText")
	lbl.text = next_txt
	if next_txt == "NULL":
		lbl.modulate = Color("ef4444")
	elif next_txt == "next -> ?" or next_txt == "...":
		lbl.modulate = Color("fbbf24")
	elif next_txt.begins_with("L:"):
		lbl.modulate = Color("2ec4b6")
	else:
		lbl.modulate = Color("7cc4ff")
	var pad: MeshInstance3D = c.get_node("HighlightPad")
	if pad_col.a > 0.01 and vis:
		pad.visible = true
		var pm := unshaded_color(pad_col, 0.9)
		pad.mesh.material = pm
	else:
		pad.visible = false

func unshaded_color(col: Color, energy := 0.85) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = col
	m.emission_enabled = true
	m.emission = col
	m.emission_energy_multiplier = energy
	return m

func set_beam(beam_name: String, a: Vector3, b: Vector3, progress := 1.0, col := Color("3b82f6"), y_off := 1.35) -> void:
	var piv: Node3D = yard.get_node("Pointers/" + beam_name)
	if progress <= 0.01:
		piv.visible = false
		return
	var dir := (b - a)
	var span_len := dir.length()
	if span_len < 0.8:
		piv.visible = false
		return
	var udir := dir / span_len
	var edge := minf(1.22, span_len * 0.35)
	var p0 := a + udir * edge + Vector3(0, y_off, 0)
	var p1 := b - udir * edge + Vector3(0, y_off, 0)
	var d := (p1 - p0)
	var dist := d.length() * clampf(progress, 0.0, 1.0)
	if dist < 0.35:
		piv.visible = false
		return
	piv.visible = true
	piv.position = p0
	piv.look_at(p1, Vector3.UP)
	var shaft: MeshInstance3D = piv.get_node("Shaft")
	var tip: MeshInstance3D = piv.get_node("Tip")
	var m := unshaded_color(col, 0.85)
	shaft.mesh.material = m
	tip.mesh.material = m
	var shaft_len := maxf(0.05, dist - 0.44)
	shaft.scale = Vector3(1, shaft_len, 1)
	shaft.position = Vector3(0, 0, -shaft_len * 0.5)
	tip.rotation_degrees = Vector3(-90, 0, 0)
	tip.position = Vector3(0, 0, -dist + 0.22)

func set_head(pos: Vector3, vis := true) -> void:
	var hm: Node3D = yard.get_node("Pointers/HeadMarker")
	hm.visible = vis
	hm.position = pos + Vector3(0, 0.14, 0)

func set_null(pos: Vector3, vis := true) -> void:
	var nm: Node3D = yard.get_node("Pointers/NullMarker")
	nm.visible = vis
	nm.position = pos

func set_camera(pos: Vector3, target: Vector3, lens_mm := 36.0) -> void:
	cam.fov = rad_to_deg(2.0 * atan(18.0 / lens_mm))
	cam.position = pos
	cam.look_at(target, Vector3.UP)
	if cam_attr:
		var use_dof := (shot == "e05-01" or shot == "e05-02")
		cam_attr.dof_blur_far_enabled = use_dof
		cam_attr.dof_blur_near_enabled = false
		var dist := pos.distance_to(target)
		cam_attr.dof_blur_far_distance = dist + 15.0
		cam_attr.dof_blur_amount = 0.015

func apply_shot(t: float) -> void:
	reset_scene()
	match shot:
		"e05-01":
			shot_e05_01(t)
		"e05-02":
			shot_e05_02(t)
		"e05-03":
			shot_e05_03(t)
		"e05-05":
			shot_e05_05(t)
		"e05-06":
			shot_e05_06(t)
		"e05-11":
			shot_e05_11(t)
		"e05-14":
			shot_e05_14(t)
		_:
			set_camera(Vector3(0.0, 9.5, 11.0), Vector3.ZERO, 35.0)

func shot_e05_01(t: float) -> void:
	yard.get_node("Stage/Platform1").visible = true
	yard.get_node("MainLine").visible = true
	var p_eng := Vector3(-6.4, 0, MAINLINE_Z)
	var p_mail := Vector3(-3.3, 0, MAINLINE_Z)
	var p_sleeper := Vector3(-0.3, 0, MAINLINE_Z)
	var p_guard := Vector3(2.7, 0, MAINLINE_Z)
	var p_dining := track_pos(5)

	# 15s: dining highlights behind engine; 29.6s: uncouple Main->Mail, wire Main/Track5->Mail!
	var split := span(t, 29.6, 35.0)
	var bump := sin(clampf((t - 21.8) / 5.0, 0.0, 1.0) * PI) * 0.25 if t > 21.8 and t < 27.0 else 0.0
	var pad_mail := Color("f59e0b") if (t > 16.0 and t < 28.5) else Color("00000000")
	var pad_din := Color("2ec4b6") if t > 14.5 else Color("00000000")

	set_coach("Mail", p_mail + Vector3(bump, 0, 0), "next -> S", true, pad_mail)
	set_coach("Sleeper", p_sleeper + Vector3(bump, 0, 0), "next -> G", true, pad_mail)
	set_coach("Guard", p_guard + Vector3(bump, 0, 0), "NULL", true, pad_mail)
	# Dining rolls cleanly onto Track 0 siding in front of Engine, zero overlap on Mail!
	var din_pos := track_pos(4).lerp(track_pos(0), span(t, 12.0, 16.5))
	set_coach("Dining", din_pos, "next -> Mail" if split > 0.5 else "next -> ?", t >= 9.5, pad_din)

	var head_p := p_mail.lerp(din_pos, split)
	set_head(head_p, true)
	set_null(p_guard + Vector3(bump + 1.55, 0, 0), true)

	# Beams: before split Mail -> Sleeper -> Guard; after split Dining (Track 0) -> Mail -> Sleeper -> Guard
	set_beam("Link_0", p_mail, p_sleeper, 1.0, Color("3b82f6"))
	set_beam("Link_1", p_sleeper, p_guard, 1.0, Color("3b82f6"))
	if split > 0.02:
		set_beam("Link_New", din_pos, p_mail, split, Color("2ec4b6"))

	var s0 := span(t, 0.0, 22.0)
	var s1 := span(t, 22.0, 51.3)
	var cpos := Vector3(-7.0, 4.7, 7.2).lerp(Vector3(-2.4, 5.2, 6.4), s0).lerp(Vector3(0.4, 6.8, 7.6), s1)
	var ctgt := Vector3(-1.6, 1.2, MAINLINE_Z + 0.4).lerp(Vector3(-1.8, 0.9, MAINLINE_Z + 1.6), s0).lerp(Vector3(-1.2, 0.8, MAINLINE_Z + 2.2), s1)
	set_camera(cpos, ctgt, lerpf(30.0, 32.0, s0))

func shot_e05_02(t: float) -> void:
	# Continues smoothly from e05-01 final state under the Opening Title overlay
	yard.get_node("Stage/Platform1").visible = true
	yard.get_node("MainLine").visible = true
	var p_mail := Vector3(-3.3, 0, MAINLINE_Z)
	var p_sleeper := Vector3(-0.3, 0, MAINLINE_Z)
	var p_guard := Vector3(2.7, 0, MAINLINE_Z)
	var din_pos := track_pos(0)

	set_coach("Mail", p_mail, "next -> S", true)
	set_coach("Sleeper", p_sleeper, "next -> G", true)
	set_coach("Guard", p_guard, "NULL", true)
	set_coach("Dining", din_pos, "next -> Mail", true, Color("2ec4b6"))
	set_head(din_pos, true)
	set_null(p_guard + Vector3(1.55, 0, 0), true)
	set_beam("Link_0", p_mail, p_sleeper, 1.0, Color("3b82f6"))
	set_beam("Link_1", p_sleeper, p_guard, 1.0, Color("3b82f6"))
	set_beam("Link_New", din_pos, p_mail, 1.0, Color("2ec4b6"))

	var s := clampf((t + 0.5) / 10.1, 0.0, 1.0)
	set_camera(Vector3(0.4, 6.8, 7.6).lerp(Vector3(2.2, 9.8, 9.8), s), Vector3(-1.2, 0.8, MAINLINE_Z + 2.2).lerp(Vector3(-1.0, 0.5, -1.6), s), 32.0)

func shot_e05_03(t: float) -> void:
	# Fixed contiguous block (Row 1: Tracks 4, 5, 6, 7) struggling with middle edit,
	# leaving clean upper sky/band free for the 3 real-world overlay cards (18.8s, 24.2s, 29.0s),
	# then revealing all 12 empty yard sidings from t=35..57.6s.
	var p0 := track_pos(4)
	var p1 := track_pos(5)
	var p2 := track_pos(6)
	var p3 := track_pos(7)
	var jam := span(t, 15.0, 18.2) * (1.0 - span(t, 36.0, 41.0))
	var spread := span(t, 35.5, 48.0)

	set_coach("Mail", p0, "slot[0]", true, Color("3b82f6") if jam < 0.2 else Color("00000000"))
	set_coach("Sleeper", p1.lerp(p2, jam * 0.45), "slot[1]", true, Color("ef4444") if jam > 0.2 else Color("00000000"))
	set_coach("Guard", p2.lerp(p3, jam * 0.45), "slot[2]", true, Color("f59e0b") if jam > 0.2 else Color("00000000"))
	set_coach("Extra", p3, "slot[3]", true, Color("f59e0b") if jam > 0.2 else Color("00000000"))
	# Dining arrives at Track 9 spur below trying to wedge into slot[1]
	if t >= 11.0 and t < 44.0:
		var din_p := track_pos(9).lerp(p1 + Vector3(0, 0, 1.55), span(t, 12.0, 16.0))
		set_coach("Dining", din_p, "insert ?", true, Color("2ec4b6"))

	set_beam("Link_0", p0, p1, 1.0 - spread, Color("3b82f6"))
	set_beam("Link_1", p1, p2, 1.0 - spread, Color("3b82f6"))
	set_beam("Link_2", p2, p3, 1.0 - spread, Color("3b82f6"))

	var s1 := span(t, 13.0, 19.0)
	var s2 := span(t, 34.5, 46.0)
	var pos := Vector3(-1.5, 8.8, 10.6).lerp(Vector3(0.5, 11.6, 12.8), s1).lerp(Vector3(0.0, 14.5, 13.8), s2)
	var tgt := Vector3(-1.0, 0.5, 0.4).lerp(Vector3(0.4, 1.4, -0.4), s1).lerp(Vector3(0.0, 0.2, 0.7), s2)
	set_camera(pos, tgt, lerpf(32.0, 28.0, s2))

func shot_e05_05(t: float) -> void:
	# Scattered rail yard reveal: Track 0 (Mail) -> Track 7 (Sleeper) -> Track 2 (Guard) -> NULL
	var p_mail := track_pos(0)
	var p_sleeper := track_pos(7)
	var p_guard := track_pos(2)

	var board_scale := span(t, 24.4, 27.6)
	var b_mail := "next -> Track 7" if t >= 28.0 else "..."
	var b_sleep := "next -> Track 2" if t >= 32.3 else "..."
	var b_guard := "NULL" if t >= 35.8 else "..."

	set_coach("Mail", p_mail, b_mail, t >= 9.6, Color("d97706") if (t >= 10.0 and t < 12.2) or (t >= 28.0 and t < 31.5) else Color("00000000"), board_scale > 0.15)
	set_coach("Sleeper", p_sleeper, b_sleep, t >= 11.8, Color("3b82f6") if (t >= 12.2 and t < 14.5) or (t >= 32.3 and t < 35.5) else Color("00000000"), board_scale > 0.15)
	set_coach("Guard", p_guard, b_guard, t >= 14.2, Color("ef4444") if (t >= 35.8 and t < 40.5) else Color("00000000"), board_scale > 0.15)
	for nm in ["Mail", "Sleeper", "Guard"]:
		coach(nm).get_node("NextBoard").scale = Vector3.ONE * clampf(board_scale, 0.01, 1.0)

	set_head(p_mail, t >= 41.8)
	set_null(p_guard + Vector3(1.55, 0, 0), t >= 36.0)

	set_beam("Link_0", p_mail, p_sleeper, span(t, 28.5, 31.5), Color("3b82f6"))
	set_beam("Link_1", p_sleeper, p_guard, span(t, 32.8, 35.5), Color("3b82f6"))

	var s0 := span(t, 0.0, 23.0)
	var s1 := span(t, 23.0, 46.0)
	var s2 := span(t, 46.0, 67.6)
	var pos := Vector3(0.0, 15.2, 14.2).lerp(Vector3(-0.8, 12.2, 12.4), s0).lerp(Vector3(0.2, 12.4, 12.2), s1).lerp(Vector3(1.4, 13.4, 13.0), s2)
	var tgt := Vector3(0.0, 0.2, 0.7).lerp(Vector3(0.2, 0.3, 0.4), s1)
	set_camera(pos, tgt, lerpf(28.0, 31.0, s0))

func shot_e05_06(t: float) -> void:
	# O(1) Insert Dining @ Track 5, bug warning (38..49s), O(1) Delete Sleeper @ Track 7 (50..65.4s)
	var p_mail := track_pos(0)
	var p_dining := track_pos(5)
	var p_sleeper := track_pos(7)
	var p_guard := track_pos(2)

	var park := span(t, 6.8, 10.6)
	var step1 := span(t, 18.5, 22.0)      # Dining.next -> Track 7
	var step2 := span(t, 25.1, 28.6)      # Mail.next -> Track 5
	var in_bug := (t >= 37.8 and t < 49.3)
	var bug_p := span(t, 39.2, 43.0) * (1.0 - span(t, 47.2, 49.2))
	var del_rewire := span(t, 54.0, 58.2) # Dining.next -> Track 2
	var del_drop := span(t, 59.4, 63.8)   # Sleeper uncouples & leaves

	# Walkthrough pulse at 50..54s
	var walk_pad_mail := Color("2dc653") if (t >= 50.0 and t < 51.8) else (Color("2ec4b6") if step2 > 0.1 and step2 < 0.95 else Color("00000000"))
	var walk_pad_din := Color("2dc653") if (t >= 51.8 and t < 54.5) else (Color("2ec4b6") if (t >= 5.5 and t < 11.0) or (step1 > 0.05 and step1 < 0.95) else Color("00000000"))
	var orphan_pad := Color("ef4444") if bug_p > 0.2 else Color("00000000")

	var mail_txt := "next -> Track 5" if (step2 > 0.5 or del_rewire > 0.1) else "next -> Track 7"
	var din_txt := "next -> Track 2" if del_rewire > 0.5 else ("LOST!" if in_bug and bug_p > 0.35 else ("next -> Track 7" if step1 > 0.5 else "next -> ?"))

	set_coach("Mail", p_mail, mail_txt, true, walk_pad_mail)
	if park > 0.01:
		var dp := (p_dining + Vector3(-2.6, 0, 2.2)).lerp(p_dining, park)
		set_coach("Dining", dp, din_txt, true, walk_pad_din)
	var slp_pos := p_sleeper + Vector3(2.8 * del_drop, 0, 2.5 * del_drop)
	if del_drop < 0.98:
		set_coach("Sleeper", slp_pos, "LOST!" if bug_p > 0.2 else "next -> Track 2", true, orphan_pad)
		coach("Sleeper").scale = Vector3.ONE * lerpf(1.0, 0.25, del_drop)
	var grd_pos := p_guard
	set_coach("Guard", grd_pos, "NULL", true, orphan_pad)

	set_head(p_mail, true)
	set_null(grd_pos + Vector3(1.55, 0, 0), true)

	if in_bug and bug_p > 0.15:
		# Broken state: Mail overwrote Track 7 early -> bad red link Mail->Dining; Sleeper/Guard stranded!
		set_beam("Link_Bad", p_mail, p_dining, 1.0, Color("ef4444"))
		set_beam("Link_1", slp_pos, grd_pos, 1.0, Color("9ca3af"))
	else:
		# Normal safe wiring across all phases
		var mail_target := p_sleeper.lerp(p_dining, step2)
		set_beam("Link_0", p_mail, mail_target, 1.0, Color("3b82f6"))
		var din_target := p_sleeper.lerp(p_guard, del_rewire)
		var din_prog := step1 if t < 49.3 else 1.0
		if del_rewire > 0.01:
			din_prog = 1.0
		set_beam("Link_New", p_dining, din_target, din_prog, Color("2ec4b6"))
		if del_drop < 0.9:
			set_beam("Link_1", p_sleeper, p_guard, 1.0 - del_drop, Color("3b82f6"))

	var s0 := span(t, 0.0, 34.0)
	var s1 := span(t, 34.0, 65.4)
	set_camera(Vector3(1.4, 13.4, 13.0).lerp(Vector3(-0.2, 12.6, 12.6), s0).lerp(Vector3(-1.0, 12.8, 12.2), s1), Vector3(0.1, 0.3, 0.6), 31.0)

func shot_e05_11(t: float) -> void:
	# Worked trace synced to exact steps:
	# 11.13 prepend('Guard')@9 | 17.75 prepend('Sleeper')@2 | 24.52 prepend('Mail')@0
	# 34.22 insert_after(Mail,'Dining')@5 | 47.99 delete('Sleeper')@2
	# Keep left 64% framing because right 36% holds the live Memory Address Table overlay!
	var p0 := track_pos(0)
	var p2 := track_pos(2)
	var p5 := track_pos(5)
	var p9 := track_pos(9)

	var vis_g := t >= 11.3
	var vis_s := t >= 17.9 and t < 64.5
	var vis_m := t >= 24.7
	var vis_d := t >= 34.4

	var drop_g := span(t, 11.3, 12.5)
	var drop_s := span(t, 17.9, 19.1)
	var drop_m := span(t, 24.7, 25.9)
	var drop_d := span(t, 34.4, 35.6)

	var w_d_s := span(t, 38.6, 41.2)
	var w_m_d := span(t, 42.1, 44.5)
	var w_d_g := span(t, 56.6, 59.5)
	var rem_s := span(t, 60.2, 64.2)

	var mail_txt := "next -> Track 5" if w_m_d > 0.5 else ("next -> Track 2" if t >= 27.1 else "next -> ?")
	var din_txt := "next -> Track 9" if w_d_g > 0.5 else ("next -> Track 2" if w_d_s > 0.5 else "next -> ?")
	var sleep_txt := "next -> Track 9" if t >= 20.2 else "next -> ?"

	if vis_g:
		set_coach("Guard", p9 + Vector3(0, (1.0 - drop_g) * 1.4, 0), "NULL" if t >= 13.5 else "next -> ?", true, Color("2ec4b6") if (t >= 11.3 and t < 14.5) else Color("00000000"))
		set_null(p9 + Vector3(1.55, 0, 0), t >= 13.5)
	if vis_s:
		var spos := p2 + Vector3(0, (1.0 - drop_s) * 1.4, 0) + Vector3(0, 0, -2.5 * rem_s)
		set_coach("Sleeper", spos, sleep_txt, true, Color("ef4444") if (t >= 54.0 and t < 61.5) else Color("00000000"))
		coach("Sleeper").scale = Vector3.ONE * lerpf(1.0, 0.15, rem_s)
	if vis_m:
		var m_pad := Color("2dc653") if (t >= 49.8 and t < 51.8) else Color("00000000")
		set_coach("Mail", p0 + Vector3(0, (1.0 - drop_m) * 1.4, 0), mail_txt, true, m_pad)
	if vis_d:
		var d_pad := Color("2dc653") if (t >= 51.8 and t < 54.2) else (Color("2ec4b6") if (t >= 34.4 and t < 38.0) else Color("00000000"))
		set_coach("Dining", p5 + Vector3(0, (1.0 - drop_d) * 1.4, 0), din_txt, true, d_pad)

	# Head marker moves from 9 -> 2 -> 0
	if t >= 14.5:
		var hp := p9.lerp(p2, span(t, 21.5, 23.8)).lerp(p0, span(t, 28.5, 30.8))
		set_head(hp, true)

	if vis_s and rem_s < 0.9:
		set_beam("Link_0", p2, p9, span(t, 20.2, 22.8) * (1.0 - rem_s), Color("3b82f6"))
	if vis_m:
		var m_tgt := p2.lerp(p5, w_m_d)
		set_beam("Link_1", p0, m_tgt, span(t, 27.1, 29.5) if w_m_d <= 0.01 else 1.0, Color("3b82f6"))
	if vis_d:
		var d_tgt := p2.lerp(p9, w_d_g)
		set_beam("Link_New", p5, d_tgt, w_d_s if w_d_g <= 0.01 else 1.0, Color("2ec4b6"))

	# Shift target strongly RIGHT (+4.8) so 3D yard lands cleanly inside LEFT 62% (no overlap with right table!)
	var pan := span(t, 10.0, 58.0)
	set_camera(Vector3(4.8, 14.6, 13.8).lerp(Vector3(4.0, 14.0, 13.2), pan), Vector3(4.6, 0.2, 0.9), 26.5)

func shot_e05_14(t: float) -> void:
	# 0..24s: LRU promote-to-head + apps (right overlay cards)
	# 24..32s: straight chain on Track 1 -> 5 -> 9
	# 32.4..53.7s: binary tree split! Root Track 1 -> Track 4 & Track 6 -> Track 8, 9, 10, 11
	var straight_fade := span(t, 23.0, 27.0)
	var split := span(t, 32.4, 37.5)
	var leaf_split := span(t, 36.5, 41.0)
	yard.get_node("Yard/SwitchSpurs").visible = (split > 0.08)

	if split < 0.08:
		# Part 1: Straight linked train on left 60% + LRU promote swap at 14..21s
		var lru := span(t, 14.5, 19.5)
		var p_m := track_pos(0).lerp(track_pos(1), straight_fade)
		var p_d := track_pos(5)
		var p_g := track_pos(2).lerp(track_pos(9), straight_fade)
		if straight_fade < 0.1 and lru > 0.01:
			p_m = track_pos(0).lerp(track_pos(5), lru)
			p_d = track_pos(5).lerp(track_pos(0), lru)
		set_coach("Mail", p_m, "next -> Track 5", true)
		set_coach("Dining", p_d, "next -> Track 9" if straight_fade > 0.4 else "next -> Track 2", true, Color("2ec4b6") if lru > 0.05 and lru < 0.95 else Color("00000000"))
		set_coach("Guard", p_g, "NULL", true)
		set_head(p_m.lerp(p_d, lru * (1.0 - straight_fade)), true)
		set_beam("Link_0", p_m, p_d, 1.0, Color("3b82f6"))
		set_beam("Link_1", p_d, p_g, 1.0, Color("3b82f6"))
	else:
		# Part 2: Complete 7-node binary tree switch fanning across Tracks 1 -> (4, 6) -> (8, 9, 10, 11)
		set_coach("Mail", track_pos(1), "L:4  R:6", true, Color("f59e0b"))
		set_coach("Sleeper", track_pos(4), "L:8  R:9", true, Color("3b82f6"))
		set_coach("Dining", track_pos(6), "L:10 R:11", true, Color("2ec4b6"))
		if leaf_split > 0.05:
			set_coach("Guard", track_pos(8), "NULL", true)
			set_coach("Extra", track_pos(9), "NULL", true)
			set_coach("Express", track_pos(10), "NULL", true)
			set_coach("Post", track_pos(11), "NULL", true)
		set_head(track_pos(1), true)
		set_beam("Link_0", track_pos(1), track_pos(4), split, Color("3b82f6"))
		set_beam("Link_New", track_pos(1), track_pos(6), split, Color("2ec4b6"))
		if leaf_split > 0.05:
			set_beam("Link_1", track_pos(4), track_pos(8), leaf_split, Color("3b82f6"))
			set_beam("Link_2", track_pos(4), track_pos(9), leaf_split, Color("2ec4b6"))
			set_beam("Link_3", track_pos(6), track_pos(10), leaf_split, Color("3b82f6"))
			set_beam("Link_4", track_pos(6), track_pos(11), leaf_split, Color("2ec4b6"))

	var s1 := span(t, 22.5, 32.0)
	var s2 := span(t, 32.5, 48.0)
	var cpos := Vector3(4.6, 13.8, 13.2).lerp(Vector3(-0.2, 13.0, 12.6), s1).lerp(Vector3(0.0, 15.8, 13.8), s2)
	var ctgt := Vector3(4.4, 0.3, 0.8).lerp(Vector3(0.0, 0.3, 0.8), s1).lerp(Vector3(0.0, 0.6, 1.0), s2)
	set_camera(cpos, ctgt, lerpf(27.0, 27.0, s2))

func _process(_delta: float) -> void:
	if still_at >= 0.0:
		if Engine.get_process_frames() > 4:
			await RenderingServer.frame_post_draw
			var img := get_viewport().get_texture().get_image()
			var out := arg("--still-out", "../renders/still.png")
			img.save_png(out)
			print("STILL ", out)
			get_tree().quit()
		return
	frame += 1
	if frame > to_frame:
		get_tree().quit()
		return
	apply_shot(float(frame - 1) / FPS - head_s)
