# Builds queue_hall.tscn, the railway reservation hall for Episode 4 (queues).
# Every object is a named node you can select and move in the editor afterwards.
#
# Run from this folder (once, or again after changing a value below):
#   godot --headless --path . --import                  # first time only: imports the fonts
#   godot --headless --path . --script build_scene.gd    # writes queue_hall.tscn
#   options after "--":  --chairs 5  (the worked-example ring)   --glb hall.glb  (also export for Blender)
#
# Units are metres, Y is up. The ring of chairs is centred on RING_CENTER; chair i sits at
# angle i * 360 / chairs, counted anticlockwise when seen from above, starting from the +Z side
# (the side nearest the default camera).
extends SceneTree

const RING_CENTER := Vector3(4.0, 0.0, 0.5)
const RING_RADIUS := 2.6
const LINE_START := Vector3(-5.0, 0.0, -2.6)   # first person in the straight line, in front of the window
const LINE_STEP := Vector3(0.0, 0.0, 0.85)       # each next person stands this far behind
const LINE_NAMES := ["Anil", "Bhavna", "Chetan", "Divya", "Elango", "Fatima", "Gopi", "Harini", "Imran", "Jyoti"]
const RING_NAMES := ["Asha", "Ravi", "Meena", "Kiran", "Farah", "Joseph", "Lata", "Suresh"]
const PALETTE := [Color("e4572e"), Color("17bebb"), Color("ffc914"), Color("76b041"), Color("8e6cbf"),
	Color("2e86de"), Color("f08a4b"), Color("e84a8a"), Color("4c9f70"), Color("c2b280")]

var hall_root: Node3D
var font_bold: Font
var font_semi: Font

func arg(key: String, def := "") -> String:
	var a := OS.get_cmdline_user_args()
	var i := a.find(key)
	return a[i + 1] if i >= 0 and i + 1 < a.size() else def

func _init() -> void:
	var chairs := int(arg("--chairs", "8"))
	font_bold = load("res://fonts/Inter-Bold.otf")
	font_semi = load("res://fonts/Inter-SemiBold.otf")
	hall_root = Node3D.new(); hall_root.name = "QueueHall"
	hall_root.set_meta("chairs", chairs)
	build_hall()
	build_counter()
	build_line()
	build_ring(chairs)
	build_lights()
	var packed := PackedScene.new()
	var err := packed.pack(hall_root)
	var out := "res://queue_hall.tscn" if chairs == 8 else "res://queue_hall_%d.tscn" % chairs
	err = ResourceSaver.save(packed, out)
	print("BUILD saved ", out, " err=", err, " chairs=", chairs)
	var glb := arg("--glb")
	if glb != "":
		var doc := GLTFDocument.new(); var state := GLTFState.new()
		doc.append_from_scene(hall_root, state)
		print("BUILD glb ", glb, " err=", doc.write_to_filesystem(state, glb))
	hall_root.free()
	quit()

# ---------- helpers ----------
func add(parent: Node, n: Node, nm: String) -> Node:
	n.name = nm
	parent.add_child(n)
	n.owner = hall_root
	return n

func mat(c: Color, rough := 0.8, metal := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c; m.roughness = rough; m.metallic = metal
	return m

func glow(c: Color, energy := 0.35) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED   # flat colour, keeps HEAD green and TAIL orange exact
	m.albedo_color = c; m.emission_enabled = true; m.emission = c; m.emission_energy_multiplier = energy
	return m

func box(parent: Node, nm: String, size: Vector3, pos: Vector3, m: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new(); var b := BoxMesh.new(); b.size = size; b.material = m
	mi.mesh = b; mi.position = pos
	return add(parent, mi, nm)

func cyl(parent: Node, nm: String, r: float, h: float, pos: Vector3, m: Material, top := -1.0) -> MeshInstance3D:
	var mi := MeshInstance3D.new(); var c := CylinderMesh.new()
	c.top_radius = r if top < 0 else top; c.bottom_radius = r; c.height = h; c.radial_segments = 32; c.material = m
	mi.mesh = c; mi.position = pos
	return add(parent, mi, nm)

func label(parent: Node, nm: String, text: String, pos: Vector3, size := 64, c := Color.WHITE,
		billboard := false, flat := false, bold := true) -> Label3D:
	var l := Label3D.new()
	l.text = text; l.font = font_bold if bold else font_semi; l.font_size = size; l.pixel_size = 0.004
	l.modulate = c; l.outline_size = 12; l.outline_modulate = Color(0, 0, 0, 0.55)
	l.position = pos
	if billboard: l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	if flat: l.rotation_degrees = Vector3(-90, 0, 0)
	return add(parent, l, nm)

# ---------- the room ----------
func build_hall() -> void:
	var hall := add(hall_root, Node3D.new(), "Hall")
	# floor: big cream tiles, made with a simple checker shader so it costs nothing to draw
	var fm := ShaderMaterial.new(); var sh := Shader.new()
	sh.code = """shader_type spatial;
varying vec3 wpos;
void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 c = floor(wpos.xz / 1.2);
	float k = mod(c.x + c.y, 2.0);
	ALBEDO = mix(vec3(0.62, 0.57, 0.50), vec3(0.52, 0.47, 0.41), k);
	ROUGHNESS = 0.7;
}"""
	fm.shader = sh
	var fl := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(36, 26); pm.material = fm
	fl.mesh = pm; add(hall, fl, "Floor")
	box(hall, "BackWall", Vector3(36, 6, 0.3), Vector3(0, 3, -6.5), mat(Color("3c6e71")))
	box(hall, "WallStripe", Vector3(36, 0.35, 0.32), Vector3(0, 1.2, -6.5), mat(Color("f4d35e")))
	box(hall, "SideWall", Vector3(0.3, 6, 26), Vector3(-12, 3, 0), mat(Color("35605f")))
	for i in 3:   # three pillars give the hall some depth in wide shots
		cyl(hall, "HallPillar_%d" % i, 0.35, 6.0, Vector3(-9.0 + i * 8.0, 3.0, -4.6), mat(Color("e9e2d0")))
	label(hall, "HallSign", "RESERVATION HALL", Vector3(-1.5, 4.8, -6.33), 150, Color("fff4d6"))
	label(hall, "PlatformSign", "Platform 1 →", Vector3(9.5, 3.6, -6.33), 90, Color("fff4d6"))

func build_counter() -> void:
	var counter := add(hall_root, Node3D.new(), "Counter")
	counter.position = Vector3(-5.0, 0, -5.2)
	box(counter, "Desk", Vector3(4.2, 1.1, 1.0), Vector3(0, 0.55, 0), mat(Color("8c5a3c"), 0.6))
	box(counter, "DeskTop", Vector3(4.4, 0.08, 1.2), Vector3(0, 1.12, 0), mat(Color("5b3a29"), 0.4))
	var glass := StandardMaterial3D.new()
	glass.albedo_color = Color(0.7, 0.9, 1.0, 0.25); glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	glass.roughness = 0.05
	box(counter, "Glass", Vector3(4.2, 1.3, 0.05), Vector3(0, 1.85, 0.35), glass)
	box(counter, "Window_Frame", Vector3(1.1, 0.5, 0.08), Vector3(0, 1.35, 0.38), mat(Color("2b2d42")))
	box(counter, "Window_Light", Vector3(0.9, 0.3, 0.06), Vector3(0, 1.35, 0.42), glow(Color("7ae582"), 0.2))
	# the clerk: same build as a passenger, behind the desk
	passenger(counter, "Clerk", "Clerk", Color("2b2d42"), Vector3(0, 0, -0.7), false)
	# "Now serving" board hangs above the counter
	var board := add(hall_root, Node3D.new(), "Board")
	board.position = Vector3(-5.0, 3.35, -5.0)
	box(board, "Board_Panel", Vector3(3.4, 1.1, 0.12), Vector3.ZERO, mat(Color("101418"), 0.3))
	label(board, "Board_Title", "NOW SERVING", Vector3(0, 0.28, 0.08), 70, Color("ffd166"))
	label(board, "Board_Text", "47", Vector3(0, -0.17, 0.08), 150, Color("ff5a36"))
	# token machine near the entrance
	var tm := add(hall_root, Node3D.new(), "TokenMachine")
	tm.position = Vector3(8.4, 0, 3.6)
	box(tm, "TM_Body", Vector3(0.6, 1.3, 0.45), Vector3(0, 0.65, 0), mat(Color("d62828"), 0.5))
	box(tm, "TM_Screen", Vector3(0.4, 0.25, 0.02), Vector3(0, 1.05, 0.23), glow(Color("90e0ef"), 0.8))
	box(tm, "TM_Slot", Vector3(0.3, 0.04, 0.03), Vector3(0, 0.75, 0.23), mat(Color("111111")))
	label(tm, "TM_Label", "TOKEN", Vector3(0, 1.45, 0), 60, Color("ffffff"), true)

# A passenger: capsule body, round head, a name tag that always faces the camera.
# The node's origin is at the feet, so setting position puts the person on the floor.
func passenger(parent: Node, nm: String, tag: String, c: Color, pos: Vector3, show_tag := true) -> Node3D:
	var p := add(parent, Node3D.new(), nm)
	p.position = pos
	var body := MeshInstance3D.new(); var cm := CapsuleMesh.new()
	cm.radius = 0.24; cm.height = 1.15; cm.material = mat(c, 0.7); body.mesh = cm
	body.position = Vector3(0, 0.62, 0); add(p, body, "Body")
	var head := MeshInstance3D.new(); var sm := SphereMesh.new()
	sm.radius = 0.17; sm.height = 0.34; sm.material = mat(Color("c68b59"), 0.6); head.mesh = sm
	head.position = Vector3(0, 1.38, 0); add(p, head, "Head")
	if show_tag:
		label(p, "Tag", tag, Vector3(0, 1.85, 0), 64, Color.WHITE, true)
	return p

func build_line() -> void:
	var line := add(hall_root, Node3D.new(), "Line")
	for i in LINE_NAMES.size():
		passenger(line, "Passenger_%d" % i, LINE_NAMES[i], PALETTE[i % PALETTE.size()], LINE_START + LINE_STEP * i)
	# the line-cutter waits off to the side for the hook shot
	passenger(hall_root, "Cutter", "Cutter", Color("222222"), Vector3(-2.6, 0, -1.6))
	label(hall_root, "MovesCounter", "moves: 0", Vector3(-2.4, 2.6, 1.2), 110, Color("ffd166"), true)

func chair(parent: Node, i: int, chairs: int) -> Node3D:
	var a := TAU * i / chairs
	var dir := Vector3(sin(a), 0, cos(a))
	var ch := add(parent, Node3D.new(), "Chair_%d" % i)
	ch.position = RING_CENTER + dir * RING_RADIUS
	ch.rotation.y = a                 # seat faces outwards, back towards the pillar
	var wood := mat(Color("e07a5f"), 0.6)
	box(ch, "Seat", Vector3(0.62, 0.08, 0.58), Vector3(0, 0.45, 0), wood)
	box(ch, "Back", Vector3(0.62, 0.6, 0.07), Vector3(0, 0.78, -0.27), wood)
	for lx in [-0.26, 0.26]:
		for lz in [-0.24, 0.24]:
			box(ch, "Leg_%s_%s" % [str(lx), str(lz)], Vector3(0.05, 0.45, 0.05), Vector3(lx, 0.225, lz), mat(Color("3d405b")))
	# big number painted on the floor in front of the chair
	# a glow pad under the chair, switched on by the director for HEAD and TAIL
	var pad := cyl(ch, "Pad", 0.5, 0.02, Vector3(0, 0.011, 0.25), glow(Color("ffffff"), 0.0))
	pad.visible = false
	return ch

func arrow(parent: Node, nm: String, c: Color, text: String, length: float, y: float) -> Node3D:
	# a pivot at the ring centre; rotating it on Y points the arrow at a chair, like a clock hand
	var piv := add(parent, Node3D.new(), nm)
	piv.position = RING_CENTER + Vector3(0, y, 0)
	var m := glow(c, 0.6)
	var shaft := box(piv, "Shaft", Vector3(0.16, 0.04, length), Vector3(0, 0, 0.45 + length / 2), m)
	var tip := MeshInstance3D.new(); var pr := PrismMesh.new()
	pr.size = Vector3(0.5, 0.42, 0.04); pr.material = m; tip.mesh = pr
	tip.rotation_degrees = Vector3(90, 0, 0)
	tip.position = Vector3(0, 0, 0.45 + length + 0.2); add(piv, tip, "Tip")
	var l := label(piv, "Label", text, Vector3(0, 1.15, 0.45 + length + 0.25), 90, c, true)
	l.outline_modulate = Color(0, 0, 0, 0.85)
	return piv

func build_ring(chairs: int) -> void:
	var ring := add(hall_root, Node3D.new(), "Ring")
	cyl(ring, "Rug", RING_RADIUS + 1.4, 0.015, RING_CENTER + Vector3(0, 0.008, 0), mat(Color("264653"), 0.9))
	cyl(ring, "Pillar", 0.42, 0.9, RING_CENTER + Vector3(0, 0.45, 0), mat(Color("f1faee"), 0.5))
	for i in chairs:
		chair(ring, i, chairs)
		# chair number painted on the rug between the chair and the pillar, upright for the camera
		var a := TAU * i / chairs
		var n := label(ring, "Number_%d" % i, str(i), RING_CENTER + Vector3(sin(a), 0, cos(a)) * 1.72 + Vector3(0, 0.03, 0),
			200, Color("f1faee"), false, true)
		n.outline_size = 0
	arrow(ring, "HeadArrow", Color("2dc653"), "HEAD", 0.62, 0.06)
	arrow(ring, "TailArrow", Color("ff6d00"), "TAIL", 0.62, 0.10)
	label(ring, "CountLabel", "count 0", RING_CENTER + Vector3(0, 1.35, 0), 110, Color("ffffff"), true)
	# the people who use the ring; the director seats them. They start by the token machine.
	var people := add(ring, Node3D.new(), "People")
	for i in RING_NAMES.size():
		passenger(people, "Ring_%s" % RING_NAMES[i], RING_NAMES[i], PALETTE[(i + 3) % PALETTE.size()],
			Vector3(9.0 + (i % 4) * 1.1, 0, 4.8 + (i / 4) * 1.2))

func build_lights() -> void:
	var env := WorldEnvironment.new(); var e := Environment.new()
	e.background_mode = Environment.BG_COLOR; e.background_color = Color("1b263b")
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.85, 0.86, 0.95); e.ambient_light_energy = 0.4
	e.tonemap_mode = Environment.TONE_MAPPER_LINEAR; e.tonemap_exposure = 1.0
	env.environment = e; add(hall_root, env, "WorldEnvironment")
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-55, -35, 0); sun.light_energy = 0.95; sun.light_color = Color(1.0, 0.95, 0.86)
	sun.shadow_enabled = true; sun.directional_shadow_max_distance = 40.0
	add(hall_root, sun, "Sun")
	var fill := OmniLight3D.new()
	fill.position = Vector3(-5.0, 3.0, -2.5); fill.omni_range = 7.0; fill.light_energy = 0.8
	fill.light_color = Color(1.0, 0.85, 0.6)
	add(hall_root, fill, "CounterLamp")
