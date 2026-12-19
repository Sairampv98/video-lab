# Plays one shot of Episode 4 in the queue hall, so Godot's Movie Maker can record it frame by frame.
#
# Record a shot (from this folder; on Windows use godot.exe and the same options):
#   godot --path . --write-movie ../renders/ring_wrap/frame.png --fixed-fps 24 --resolution 1920x1080 -- --shot ring_wrap
# Or press F5 in the editor (Project Settings > Editor > Run sets "-- --shot ring_wrap"), and tick
# Movie Maker mode (the film-reel button, top right) to record instead of just play.
# Options after "--":  --shot NAME   --still SECONDS --still-out file.png (save one picture and quit)
#                      --no-captions (leave the on-screen text for your editor instead)
#
# Shots built so far: ring_wrap (12 s). The shot list in the script names the others.
extends Node3D

const FPS := 24.0
var hall: Node3D
var ring: Node3D
var chairs := 8
var cam: Camera3D
var caption: Label
var hud: Label
var clock := 0.0
var shot := "ring_wrap"
var length := 12.0
var still_at := -1.0
var tracks := {}        # person name -> Array of [time, Vector3 position, float y_rotation]

func arg(key: String, def := "") -> String:
	var a := OS.get_cmdline_user_args()
	var i := a.find(key)
	return a[i + 1] if i >= 0 and i + 1 < a.size() else def

func _ready() -> void:
	shot = arg("--shot", "ring_wrap")
	still_at = float(arg("--still", "-1"))
	hall = load("res://queue_hall.tscn").instantiate()
	add_child(hall)
	ring = hall.get_node("Ring")
	chairs = hall.get_meta("chairs", 8)
	cam = Camera3D.new(); cam.fov = 48.0; add_child(cam); cam.make_current()
	make_caption()
	match shot:
		"ring_wrap": setup_ring_wrap()
		_: push_error("unknown shot " + shot); get_tree().quit(1)
	print("SHOT ", shot, " length ", length, " s")

# ---------- small tools ----------
func smooth(x: float) -> float:          # smooth start and stop
	x = clampf(x, 0.0, 1.0)
	return x * x * (3.0 - 2.0 * x)

func span(t: float, a: float, b: float) -> float:   # 0 before a, 1 after b, eased between
	return smooth((t - a) / (b - a))

func chair_angle(i: float) -> float:
	return TAU * i / chairs

func chair_pos(i: int) -> Vector3:
	return ring.get_node("Chair_%d" % i).position

func person(nm: String) -> Node3D:
	return ring.get_node("People/Ring_" + nm)

func seat(nm: String, i: int) -> void:
	var p := person(nm)
	var a := chair_angle(i)
	p.position = chair_pos(i) + Vector3(sin(a), 0, cos(a)) * 0.05 + Vector3(0, 0.40, 0)
	p.rotation.y = a

func set_pad(i: int, c: Color, on: bool) -> void:
	var pad: MeshInstance3D = ring.get_node("Chair_%d/Pad" % i)
	pad.visible = on
	if on:
		var m := StandardMaterial3D.new()
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; m.albedo_color = c
		pad.material_override = m

func make_caption() -> void:
	var layer := CanvasLayer.new(); add_child(layer)
	var panel := PanelContainer.new()
	var sb := StyleBoxFlat.new(); sb.bg_color = Color(0.05, 0.07, 0.1, 0.78)
	sb.set_corner_radius_all(18); sb.content_margin_left = 36; sb.content_margin_right = 36
	sb.content_margin_top = 14; sb.content_margin_bottom = 14
	panel.add_theme_stylebox_override("panel", sb)
	panel.anchor_left = 0.5; panel.anchor_right = 0.5; panel.anchor_top = 1.0; panel.anchor_bottom = 1.0
	panel.grow_horizontal = Control.GROW_DIRECTION_BOTH; panel.grow_vertical = Control.GROW_DIRECTION_BEGIN
	panel.offset_bottom = -60
	caption = Label.new()
	caption.add_theme_font_override("font", load("res://fonts/Inter-SemiBold.otf"))
	caption.add_theme_font_size_override("font_size", 46)
	panel.add_child(caption); layer.add_child(panel)
	panel.visible = not ("--no-captions" in OS.get_cmdline_user_args())
	# a small read-out of the numbers, top right
	hud = Label.new()
	hud.add_theme_font_override("font", load("res://fonts/Inter-Bold.otf"))
	hud.add_theme_font_size_override("font_size", 44)
	hud.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	hud.add_theme_constant_override("outline_size", 14)
	hud.anchor_left = 1.0; hud.anchor_right = 1.0
	hud.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	hud.offset_right = -60; hud.offset_top = 44
	layer.add_child(hud)
	hud.visible = panel.visible

# A walk is a list of [time, position, facing]. Between keys the person moves at an eased pace,
# with a small bob while their feet are on the floor (y == 0).
func play_track(nm: String, t: float) -> void:
	var k: Array = tracks[nm]
	var p := person(nm)
	if t <= k[0][0]:
		p.position = k[0][1]; p.rotation.y = k[0][2]; return
	for j in range(k.size() - 1):
		var a: Array = k[j]; var b: Array = k[j + 1]
		if t <= b[0]:
			var s := smooth((t - a[0]) / (b[0] - a[0]))
			p.position = (a[1] as Vector3).lerp(b[1], s)
			p.rotation.y = lerp_angle(a[2], b[2], s)
			var walking: bool = a[1].y == 0.0 and b[1].y == 0.0 and a[1] != b[1]
			if walking: p.position.y = abs(sin((t - a[0]) * 9.0)) * 0.06
			return
	p.position = k[-1][1]; p.rotation.y = k[-1][2]

func facing(from: Vector3, to: Vector3) -> float:
	var d := to - from
	return atan2(d.x, d.z)

# walk from the token machine to chair i, then sit
func walk_to_chair(nm: String, i: int, t0: float, t1: float) -> void:
	var start := person(nm).position
	var a := chair_angle(i)
	var out := Vector3(sin(a), 0, cos(a))
	var front := chair_pos(i) + out * 0.95
	var seated := chair_pos(i) + out * 0.05 + Vector3(0, 0.40, 0)
	tracks[nm] = [[t0, start, facing(start, front)], [t1 - 0.55, front, facing(start, front)],
		[t1 - 0.35, front, a], [t1, seated, a]]

# stand up from chair i and walk to the counter window
func walk_to_counter(nm: String, i: int, t0: float, t1: float) -> void:
	var a := chair_angle(i)
	var out := Vector3(sin(a), 0, cos(a))
	var seated := chair_pos(i) + out * 0.05 + Vector3(0, 0.40, 0)
	var front := chair_pos(i) + out * 0.95
	var window := Vector3(-3.7, 0, -4.0)
	tracks[nm] = [[t0, seated, a], [t0 + 0.35, front, a], [t0 + 0.55, front, facing(front, window)],
		[t1, window, facing(front, window)]]

# ---------- shot: ring_wrap ----------
# Starts with head = 3, count = 4 (Asha, Ravi, Meena, Kiran in chairs 3 to 6), so tail = 7.
# Lata sits in chair 7 and TAIL swings round to 0. Joseph sits in chair 0. Then the counter calls
# Asha from chair 3 and HEAD moves to 4.
var rw_head := 3.0
var rw_count := 4
func setup_ring_wrap() -> void:
	length = 12.0
	var names := ["Asha", "Ravi", "Meena", "Kiran"]
	for j in names.size():
		seat(names[j], 3 + j)
	walk_to_chair("Lata", 7, 1.4, 4.0)
	walk_to_chair("Joseph", 0, 4.9, 7.6)
	walk_to_counter("Asha", 3, 8.3, 11.0)
	for nm in ["Farah", "Suresh"]:
		person(nm).visible = false
	hall.get_node("MovesCounter").visible = false
	hall.get_node("Cutter").visible = false
	hall.get_node("Board/Board_Text").text = "47"

func update_ring_wrap(t: float) -> void:
	for nm in tracks: play_track(nm, t)
	# TAIL: 7 -> 8 (= 0) after Lata sits, then 0 -> 1 after Joseph sits. Shown as head + count.
	var tail := 7.0 + span(t, 4.05, 4.85) + span(t, 7.65, 8.2)
	var head := 3.0 + span(t, 8.5, 9.3)
	ring.get_node("TailArrow").rotation.y = chair_angle(tail)
	ring.get_node("HeadArrow").rotation.y = chair_angle(head)
	var count := 4
	if t >= 4.0: count = 5
	if t >= 7.6: count = 6
	if t >= 8.5: count = 5
	ring.get_node("CountLabel").visible = false
	var head_now := 4 if t >= 8.5 else 3          # the numbers change at once; the arrows swing to catch up
	hud.text = "head %d     count %d     tail %d" % [head_now, count, (head_now + count) % chairs]
	for i in chairs: set_pad(i, Color.WHITE, false)
	set_pad(int(round(head)) % chairs, Color("2dc653"), true)
	set_pad(int(round(tail)) % chairs, Color("ff6d00"), true)
	hall.get_node("Board/Board_Text").text = "47" if t < 8.3 else "48"
	# captions
	if t < 1.4: caption.text = "4 people waiting in chairs 3 to 6  ·  tail = 3 + 4 = 7"
	elif t < 4.05: caption.text = "Lata arrives: she sits in chair 7"
	elif t < 4.9: caption.text = "tail = 3 + 5 = 8,   8 mod 8 = 0"
	elif t < 7.65: caption.text = "Joseph arrives: chair 0, the chair that was emptied earlier"
	elif t < 8.3: caption.text = "tail = 3 + 6 = 9,   9 mod 8 = 1"
	else: caption.text = "counter calls: Asha leaves chair 3  ·  head moves to 4"
	# camera: starts high over the ring, eases down and back to take in the counter
	var c0: Vector3 = ring.get_node("Pillar").position
	var s := span(t, 0.0, length)
	var s2 := span(t, 7.8, 11.5)
	var p_a: Vector3 = c0 + Vector3(0.0, 9.5, 6.8)
	var p_b: Vector3 = c0 + Vector3(-0.6, 7.5, 9.2)
	var p_c: Vector3 = c0 + Vector3(-3.4, 6.4, 8.6)
	cam.position = p_a.lerp(p_b, s).lerp(p_c, s2)
	var look: Vector3 = c0.lerp(Vector3(-1.6, 0.6, -1.4), s2 * 0.6) + Vector3(0, -1.0, 0.6) * (1.0 - s2) + Vector3(0, 0.9, 0) * s2
	cam.look_at(look, Vector3.UP)

func _process(delta: float) -> void:
	var t := clock
	if still_at >= 0.0: t = still_at
	match shot:
		"ring_wrap": update_ring_wrap(t)
	if still_at >= 0.0:
		if Engine.get_process_frames() > 3:
			await RenderingServer.frame_post_draw
			var img := get_viewport().get_texture().get_image()
			var out := arg("--still-out", "res://still.png")
			img.save_png(out); print("STILL ", out); get_tree().quit()
		return
	clock += delta
	if clock > length + 0.5 / FPS:
		get_tree().quit()
