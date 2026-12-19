# Builds rail_yard.tscn for Episode 5 (linked lists), styled for Forward+ pretty look.
#
# Run:
#   godot --headless --path . --import
#   godot --headless --path . --script build_scene.gd
#   godot --headless --path . --script build_scene.gd -- --glb ../renders/rail_yard.glb
extends SceneTree

const TRACK_COLS := 4
const TRACK_ROWS := 3
const TRACK_DX := 4.1
const TRACK_DZ := 3.75
const YARD_ORIGIN := Vector3(-6.15, 0.0, -3.0)
const MAINLINE_Z := -6.6

var yard_root: Node3D
var font_bold: Font
var font_semi: Font

func arg(key: String, def := "") -> String:
	var a := OS.get_cmdline_user_args()
	var i := a.find(key)
	return a[i + 1] if i >= 0 and i + 1 < a.size() else def

func _init() -> void:
	font_bold = load("res://fonts/Inter-Bold.otf")
	font_semi = load("res://fonts/Inter-SemiBold.otf")
	yard_root = Node3D.new()
	yard_root.name = "RailYard"
	build_stage()
	build_mainline()
	build_yard_tracks()
	build_coaches()
	build_pointers()

	var packed := PackedScene.new()
	var err := packed.pack(yard_root)
	var out := "res://rail_yard.tscn"
	err = ResourceSaver.save(packed, out)
	print("BUILD saved ", out, " err=", err)

	var glb := arg("--glb")
	if glb != "":
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		doc.append_from_scene(yard_root, state)
		print("BUILD glb ", glb, " err=", doc.write_to_filesystem(state, glb))

	yard_root.free()
	quit()

func add(parent: Node, n: Node, nm: String) -> Node:
	n.name = nm
	parent.add_child(n)
	n.owner = yard_root
	return n

func mat(c: Color, rough := 0.55, metal := 0.05) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	m.metallic = metal
	return m

func unshaded(c: Color, energy := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = c
	if energy > 0.0:
		m.emission_enabled = true
		m.emission = c
		m.emission_energy_multiplier = energy
	return m

func box(parent: Node, nm: String, size: Vector3, pos: Vector3, m: Material, rot_deg := Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var b := BoxMesh.new()
	b.size = size
	b.material = m
	mi.mesh = b
	mi.position = pos
	if rot_deg != Vector3.ZERO:
		mi.rotation_degrees = rot_deg
	return add(parent, mi, nm)

func cyl(parent: Node, nm: String, r: float, h: float, pos: Vector3, m: Material, rot_deg := Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var c := CylinderMesh.new()
	c.top_radius = r
	c.bottom_radius = r
	c.height = h
	c.radial_segments = 24
	c.material = m
	mi.mesh = c
	mi.position = pos
	mi.rotation_degrees = rot_deg
	return add(parent, mi, nm)

func label(parent: Node, nm: String, text: String, pos: Vector3, size := 64, c := Color.WHITE,
		billboard := false, rot_deg := Vector3.ZERO, bold := true, px := 0.004) -> Label3D:
	var l := Label3D.new()
	l.text = text
	l.font = font_bold if bold else font_semi
	l.font_size = size
	l.pixel_size = px
	l.modulate = c
	l.outline_size = 10
	l.outline_modulate = Color("1b1f2a")
	l.position = pos
	if billboard:
		l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	if rot_deg != Vector3.ZERO:
		l.rotation_degrees = rot_deg
	return add(parent, l, nm)

func track_pos(idx: int) -> Vector3:
	var col := idx % TRACK_COLS
	var row := idx / TRACK_COLS
	return YARD_ORIGIN + Vector3(col * TRACK_DX, 0.0, row * TRACK_DZ)

func build_track_strip(parent: Node, nm: String, center: Vector3, len_x: float, track_num: String) -> Node3D:
	var tr := add(parent, Node3D.new(), nm)
	tr.position = center
	var ballast := mat(Color("dfd7c8"), 0.92, 0.0)
	var sleeper_m := mat(Color("6c4f3d"), 0.85, 0.0)
	var rail_m := mat(Color("4a5262"), 0.35, 0.65)
	box(tr, "Ballast", Vector3(len_x, 0.04, 1.35), Vector3(0, 0.02, 0), ballast)
	var count := int(len_x / 0.48)
	for i in count:
		var sx := -len_x * 0.5 + 0.24 + i * 0.48
		box(tr, "Tie_%d" % i, Vector3(0.14, 0.05, 1.05), Vector3(sx, 0.06, 0), sleeper_m)
	box(tr, "Rail_N", Vector3(len_x, 0.05, 0.06), Vector3(0, 0.10, -0.34), rail_m)
	box(tr, "Rail_S", Vector3(len_x, 0.05, 0.06), Vector3(0, 0.10, 0.34), rail_m)
	if track_num != "":
		box(tr, "NumBadge", Vector3(1.52, 0.03, 0.50), Vector3(0, 0.025, 0.98), mat(Color("1b1f2a"), 0.7))
		var lbl := label(tr, "NumLabel", track_num, Vector3(0, 0.055, 0.98), 54, Color("fffbf2"), false, Vector3(-90, 0, 0), true, 0.0042)
		lbl.outline_size = 0
	return tr

func build_spur_segment(parent: Node, nm: String, a: Vector3, b: Vector3) -> Node3D:
	var seg := add(parent, Node3D.new(), nm)
	var raw_d := b - a
	var u := raw_d.normalized()
	# Trim ends so spurs join track edges without cutting through NumBadge or ties
	var p0 := a + u * 0.95
	var p1 := b - u * 0.95
	var d := p1 - p0
	var length := maxf(0.2, d.length())
	var mid := (p0 + p1) * 0.5
	var yaw := rad_to_deg(atan2(-d.z, d.x))
	seg.position = mid
	seg.rotation_degrees = Vector3(0, yaw, 0)
	var ballast := mat(Color("d6cebe"), 0.92, 0.0)
	var rail_m := mat(Color("4a5262"), 0.35, 0.65)
	box(seg, "SpurBallast", Vector3(length, 0.025, 0.88), Vector3(0, 0.012, 0), ballast)
	box(seg, "SpurRail_N", Vector3(length, 0.035, 0.045), Vector3(0, 0.052, -0.26), rail_m)
	box(seg, "SpurRail_S", Vector3(length, 0.035, 0.045), Vector3(0, 0.052, 0.26), rail_m)
	return seg

func build_stage() -> void:
	var env_node := add(yard_root, Node3D.new(), "Stage")
	# Platform 1 station edge along the back for the cold open
	var plat := add(env_node, Node3D.new(), "Platform1")
	plat.position = Vector3(0, 0, MAINLINE_Z - 1.55)
	box(plat, "Deck", Vector3(24.0, 0.42, 1.9), Vector3(0, 0.21, 0), mat(Color("dcd3c2"), 0.85))
	box(plat, "YellowEdge", Vector3(24.0, 0.43, 0.12), Vector3(0, 0.215, 0.90), mat(Color("f5b731"), 0.6))
	for px in [-7.5, -2.5, 2.5, 7.5]:
		cyl(plat, "Post_%s" % str(px), 0.08, 2.6, Vector3(px, 1.72, -0.55), mat(Color("2b303c"), 0.5, 0.3))
	box(plat, "Canopy", Vector3(22.0, 0.12, 2.2), Vector3(0, 3.05, -0.2), mat(Color("2b4c57"), 0.7, 0.1))
	# Mounted as a high station canopy fascia sign so it never touches coach roofs or HEAD pointers
	box(plat, "SignBoard", Vector3(3.8, 0.62, 0.12), Vector3(-1.2, 3.42, 0.92), mat(Color("1b1f2a"), 0.4))
	var plbl := label(plat, "SignText", "PLATFORM 1", Vector3(-1.2, 3.42, 1.00), 82, Color("ffd166"), false, Vector3.ZERO, true, 0.0042)
	plbl.outline_size = 0

func build_mainline() -> void:
	var ml := add(yard_root, Node3D.new(), "MainLine")
	build_track_strip(ml, "MainTrack", Vector3(0.0, 0.0, MAINLINE_Z), 24.0, "")
	# Locomotive Engine at left end of Platform 1
	var eng := add(ml, Node3D.new(), "Engine")
	eng.position = Vector3(-6.4, 0.12, MAINLINE_Z)
	var body_m := mat(Color("222938"), 0.42, 0.35)
	var trim_m := mat(Color("f5b731"), 0.35, 0.45)
	var wheel_m := mat(Color("1a1d24"), 0.4, 0.6)
	box(eng, "Chassis", Vector3(2.8, 0.22, 1.05), Vector3(0, 0.22, 0), body_m)
	cyl(eng, "Boiler", 0.42, 1.85, Vector3(-0.3, 0.72, 0), body_m, Vector3(0, 0, 90))
	box(eng, "Cab", Vector3(0.95, 1.08, 1.02), Vector3(0.85, 0.85, 0), mat(Color("2d6a4f"), 0.45, 0.2))
	box(eng, "CabRoof", Vector3(1.12, 0.09, 1.14), Vector3(0.85, 1.42, 0), trim_m)
	cyl(eng, "Stack", 0.14, 0.45, Vector3(-0.85, 1.24, 0), body_m)
	cyl(eng, "Headlight", 0.13, 0.08, Vector3(-1.26, 0.74, 0), unshaded(Color("fff4d6"), 1.8), Vector3(0, 0, 90))
	for wx in [-0.95, -0.30, 0.45, 1.05]:
		cyl(eng, "WheelL_%s" % str(wx), 0.18, 0.08, Vector3(wx, 0.14, 0.46), wheel_m, Vector3(90, 0, 0))
		cyl(eng, "WheelR_%s" % str(wx), 0.18, 0.08, Vector3(wx, 0.14, -0.46), wheel_m, Vector3(90, 0, 0))
	label(eng, "Tag", "ENGINE", Vector3(0.1, 1.82, 0), 70, Color("ffd166"), true, Vector3.ZERO, true, 0.0042)

func build_yard_tracks() -> void:
	var yard := add(yard_root, Node3D.new(), "Yard")
	for i in TRACK_COLS * TRACK_ROWS:
		build_track_strip(yard, "Track_%d" % i, track_pos(i), 3.1, "Track %d" % i)
	# Branching switch spurs for e05-14 finale (binary tree rail switches)
	var spurs := add(yard, Node3D.new(), "SwitchSpurs")
	build_spur_segment(spurs, "Spur_1_4", track_pos(1), track_pos(4))
	build_spur_segment(spurs, "Spur_1_6", track_pos(1), track_pos(6))
	build_spur_segment(spurs, "Spur_4_8", track_pos(4), track_pos(8))
	build_spur_segment(spurs, "Spur_4_9", track_pos(4), track_pos(9))
	build_spur_segment(spurs, "Spur_6_10", track_pos(6), track_pos(10))
	build_spur_segment(spurs, "Spur_6_11", track_pos(6), track_pos(11))
	spurs.visible = false

func make_coach(parent: Node, nm: String, title: String, c: Color, pos: Vector3) -> Node3D:
	var ch := add(parent, Node3D.new(), nm)
	ch.position = pos + Vector3(0, 0.12, 0)
	var hull_m := mat(c, 0.42, 0.12)
	var roof_m := mat(Color("f7f3ea"), 0.55, 0.05)
	var dark_m := mat(Color("1b1f2a"), 0.45, 0.4)
	var win_m := unshaded(Color("fff7e0"), 0.55)
	box(ch, "Chassis", Vector3(2.35, 0.16, 1.04), Vector3(0, 0.22, 0), dark_m)
	box(ch, "Body", Vector3(2.22, 0.78, 0.98), Vector3(0, 0.69, 0), hull_m)
	box(ch, "Roof", Vector3(2.30, 0.12, 1.06), Vector3(0, 1.13, 0), roof_m)
	box(ch, "Stripe", Vector3(2.24, 0.10, 1.00), Vector3(0, 0.48, 0), mat(Color("fffbf2"), 0.5))
	for wx in [-0.82, 0.82]:
		box(ch, "WinF_%s" % str(wx), Vector3(0.28, 0.26, 1.005), Vector3(wx, 0.82, 0), win_m)
	box(ch, "NamePlate", Vector3(1.18, 0.36, 0.04), Vector3(0, 0.82, 0.505), mat(Color("101418"), 0.4))
	var tag := label(ch, "NameTag", title, Vector3(0, 0.82, 0.535), 56, Color("fffbf2"), false, Vector3.ZERO, true, 0.0038)
	tag.outline_size = 0
	var nb := box(ch, "NextBoard", Vector3(1.92, 0.38, 0.08), Vector3(0, 1.36, 0.50), mat(Color("101418"), 0.4))
	var nlbl := label(nb, "NextText", "next -> ?", Vector3(0, 0, 0.055), 50, Color("7cc4ff"), false, Vector3.ZERO, true, 0.0038)
	nlbl.outline_size = 0
	for wx in [-0.78, -0.44, 0.44, 0.78]:
		cyl(ch, "WheelF_%s" % str(wx), 0.14, 0.07, Vector3(wx, 0.12, 0.44), dark_m, Vector3(90, 0, 0))
		cyl(ch, "WheelB_%s" % str(wx), 0.14, 0.07, Vector3(wx, 0.12, -0.44), dark_m, Vector3(90, 0, 0))
	box(ch, "CouplerL", Vector3(0.18, 0.08, 0.16), Vector3(-1.24, 0.24, 0), dark_m)
	box(ch, "CouplerR", Vector3(0.18, 0.08, 0.16), Vector3(1.24, 0.24, 0), dark_m)
	# Glowing track bay perimeter pad (clear above ground and framing the track strip)
	var pad := box(ch, "HighlightPad", Vector3(3.34, 0.02, 1.56), Vector3(0, -0.102, 0), unshaded(Color("2ec4b6"), 0.9))
	pad.visible = false
	return ch

func build_coaches() -> void:
	var coaches := add(yard_root, Node3D.new(), "Coaches")
	make_coach(coaches, "Coach_Mail", "Mail", Color("d97706"), track_pos(0))
	make_coach(coaches, "Coach_Sleeper", "Sleeper", Color("3b82f6"), track_pos(7))
	make_coach(coaches, "Coach_Guard", "Guard", Color("8b5cf6"), track_pos(2))
	make_coach(coaches, "Coach_Dining", "Dining", Color("2ec4b6"), track_pos(5))
	make_coach(coaches, "Coach_Extra", "Parcel", Color("e4572e"), track_pos(9))
	make_coach(coaches, "Coach_Post", "Baggage", Color("10b981"), track_pos(11))
	make_coach(coaches, "Coach_Express", "Express", Color("ec4899"), track_pos(10))

func build_link_beam(parent: Node, nm: String, col: Color) -> Node3D:
	var piv := add(parent, Node3D.new(), nm)
	var m := unshaded(col, 0.85)
	var sh := cyl(piv, "Shaft", 0.05, 1.0, Vector3(0, 0, -0.5), m, Vector3(90, 0, 0))
	sh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var tip := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 0.01
	cm.bottom_radius = 0.20
	cm.height = 0.42
	cm.radial_segments = 16
	cm.material = m
	tip.mesh = cm
	tip.rotation_degrees = Vector3(-90, 0, 0)
	tip.position = Vector3(0, 0, -1.0)
	tip.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add(piv, tip, "Tip")
	return piv

func build_pointers() -> void:
	var ptrs := add(yard_root, Node3D.new(), "Pointers")
	var head := add(ptrs, Node3D.new(), "HeadMarker")
	var hm := unshaded(Color("2dc653"), 0.8)
	var pole := cyl(head, "Pole", 0.05, 0.44, Vector3(0, 2.22, 0), hm)
	pole.name = "Pole"
	pole.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var cone := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 0.22; cm.bottom_radius = 0.01; cm.height = 0.30; cm.material = hm
	cone.mesh = cm
	cone.position = Vector3(0, 1.90, 0)
	cone.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add(head, cone, "HeadTip")
	label(head, "HeadLabel", "HEAD", Vector3(0, 2.66, 0), 82, Color("2dc653"), true, Vector3.ZERO, true, 0.0044)

	var nb := add(ptrs, Node3D.new(), "NullMarker")
	var nm := unshaded(Color("ef4444"), 0.65)
	box(nb, "BumperBeam", Vector3(0.16, 0.52, 0.92), Vector3(0, 0.36, 0), nm)
	box(nb, "BumperPostL", Vector3(0.28, 0.22, 0.12), Vector3(-0.14, 0.16, 0.34), mat(Color("1b1f2a"), 0.6))
	box(nb, "BumperPostR", Vector3(0.28, 0.22, 0.12), Vector3(-0.14, 0.16, -0.34), mat(Color("1b1f2a"), 0.6))

	for i in 5:
		var beam := build_link_beam(ptrs, "Link_%d" % i, Color("3b82f6"))
		beam.visible = false
	var extra_beam := build_link_beam(ptrs, "Link_New", Color("2ec4b6"))
	extra_beam.visible = false
	var bad_beam := build_link_beam(ptrs, "Link_Bad", Color("ef4444"))
	bad_beam.visible = false
