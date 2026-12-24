extends Node3D
## A zoom through scales in one move: from a forest down to an atom and back. Each level is its own little world in its own
## units; each lies on top of the one before it, at the zoom's centre, so the next one is already there in the middle of the
## picture. The camera looks straight down and the width it sees follows the spec's keys in log space. So that numbers stay near
## 1, every level is placed and scaled every frame by one over that width, relative to the height in focus, worked out in
## GDScript's 64-bit floats before Godot stores the small result: what is in view is always about one unit across, and levels far
## out of view are hidden. A scale bar in the corner is worked out from the same width, rounded to 1, 2 or 5 of a unit (m, mm,
## um, nm, pm), so it is always right.
##
## Everything depends only on the frame number (Movie Maker with --fixed-fps), and the first frame drawn is a warm-up that the
## render throws away (tools/zoom.py). Run: godot --path PROJECT --write-movie f.png --fixed-fps 24 -- --spec spec.json --from N

var spec := {}
var fps := 24
var frame := 0
var last := 0
var warm := true
var world: Node3D
var cam: Camera3D
var levels: Array = []         # [{node, width, alt (its foot, metres), top (how high its content stands)}]
var bar: ColorRect
var bar_label: Label
var keys: Array = []           # [[t, width_m]]

const UNITS := [[1.0, "m"], [1e-3, "mm"], [1e-6, "µm"], [1e-9, "nm"], [1e-12, "pm"]]
const TOPS := {"forest": 0.13, "leaf": 0.02, "cells": 0.045, "molecules": 0.1, "atom": 0.5, "drop": 0.36, "water": 0.08}   # how high a level's content stands, of its width


func _ready() -> void:
	var a := {}
	var raw := OS.get_cmdline_user_args()
	var i := 0
	while i < raw.size():
		var k := raw[i].trim_prefix("--")
		if i + 1 < raw.size() and not raw[i + 1].begins_with("--"):
			a[k] = raw[i + 1]; i += 2
		else:
			a[k] = "1"; i += 1
	spec = JSON.parse_string(FileAccess.get_file_as_string(a.get("spec", "res://spec.json")))
	fps = int(spec.get("fps", 24))
	keys = spec["keys"]
	frame = int(a.get("from", "0"))
	last = int(a.get("to", str(int(float(keys[-1][0]) * fps))))
	warm = not a.has("no-warm")
	_build()


static func width_at(ks: Array, t: float) -> float:
	## the width in view (metres) at time t: between keys log-linear with a smooth start and stop
	if t <= float(ks[0][0]):
		return float(ks[0][1])
	for i in ks.size() - 1:
		var t0 := float(ks[i][0]); var t1 := float(ks[i + 1][0])
		if t < t1:
			var u := (t - t0) / maxf(t1 - t0, 1e-6)
			u = u * u * (3.0 - 2.0 * u)
			return exp(lerpf(log(float(ks[i][1])), log(float(ks[i + 1][1])), u))
	return float(ks[-1][1])


static func nice_bar(width_m: float) -> Array:
	## [length in metres, the words under it] for a bar about a fifth of the view: 1, 2 or 5 of the largest unit it fits in
	var want := width_m / 5.0
	var e := floorf(log(want) / log(10.0))
	var base := pow(10.0, e)
	var pick := base
	for m in [1.0, 2.0, 5.0]:
		if m * base <= want * 1.0001:
			pick = m * base
	var unit = UNITS[-1]
	for u in UNITS:
		if pick >= float(u[0]) * 0.999:
			unit = u
			break
	var n := pick / float(unit[0])
	var words := ("%d" % roundi(n)) if absf(n - roundf(n)) < 1e-3 else ("%.1f" % n)
	return [pick, words + " " + String(unit[1])]


func _mat(c: Color, glow := 0.0, alpha := 1.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(c.r, c.g, c.b, alpha)
	m.roughness = 0.6
	if glow > 0.0:
		m.emission_enabled = true
		m.emission = c
		m.emission_energy_multiplier = glow
	if alpha < 1.0:
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	return m


func _scatter(parent: Node3D, mesh: Mesh, mat: Material, n: int, spread: float, size: float, rng: RandomNumberGenerator, flat := true, jitter := 0.4) -> void:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = n
	var side := int(ceil(sqrt(float(n))))
	for k in n:
		var gx := (float(k % side) + 0.5) / side - 0.5
		var gz := (float(k / side) + 0.5) / side - 0.5
		var p := Vector3(gx + (rng.randf() - 0.5) * jitter / side, 0.0, gz + (rng.randf() - 0.5) * jitter / side) * spread
		if not flat:
			p.y = rng.randf() * spread * 0.015
		var edge := clampf((0.5 - Vector2(p.x, p.z).length() / spread) / 0.2, 0.0, 1.0)   # a round patch whose things shrink to nothing at its rim
		var s := size * (0.7 + 0.6 * rng.randf()) * edge * edge * (3.0 - 2.0 * edge) + 1e-6
		mm.set_instance_transform(k, Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(s, s * (0.35 if flat else 1.0), s)), p))
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.material_override = mat
	parent.add_child(mi)


func _level(l: Dictionary, rng: RandomNumberGenerator) -> Node3D:
	## one level's own world in its own units (its width is 1, so no mesh is ever tiny): about 4 widths across, centred on
	## the zoom's axis; pose() scales it to metres over the width in view
	var w := 1.0
	var n := Node3D.new()
	var c := Color(String(l.get("colour", "#5d8a3a")))
	if String(l.get("kind", "cells")) not in ["leaf", "atom"]:      # a drop sits on a piece of leaf, molecules in water
		var floor_ := MeshInstance3D.new()
		var pm := PlaneMesh.new(); pm.size = Vector2(w * 40.0, w * 40.0)     # wider than the view all the while it fades in
		floor_.mesh = pm
		floor_.material_override = _mat(c if String(l.get("kind")) == "drop" else c.darkened(0.35), 0.0, 0.999)
		floor_.name = "Floor"
		n.add_child(floor_)
	match String(l.get("kind", "cells")):
		"forest":
			var cone := CylinderMesh.new(); cone.top_radius = 0.0; cone.bottom_radius = 0.5; cone.height = 1.6
			_scatter(n, cone, _mat(c), 900, w * 4.0, w * 0.05, rng, false, 0.9)
		"leaf":
			var leaf := MeshInstance3D.new(); var sm := SphereMesh.new(); sm.radius = 0.5; sm.height = 0.03
			leaf.mesh = sm; leaf.scale = Vector3(w * 2.2, w, w * 1.3); leaf.position.y = w * 0.004; leaf.material_override = _mat(c)
			n.add_child(leaf)
			var vein := BoxMesh.new(); vein.size = Vector3(1.0, 0.02, 0.012)
			for k in 9:
				var v := MeshInstance3D.new(); v.mesh = vein; v.material_override = _mat(c.lightened(0.3))
				v.scale = Vector3(w * 0.9, w * 0.8, w); v.position = Vector3(w * (k - 4) * 0.12, w * 0.01, 0)   # below the leaf's top in the middle
				v.rotation.y = 0.6 if k % 2 == 0 else -0.6
				n.add_child(v)
		"cells":
			var cell := SphereMesh.new(); cell.radius = 0.5; cell.height = 1.0
			_scatter(n, cell, _mat(c), 1600, w * 4.0, w * 0.09, rng)
			var dot := SphereMesh.new(); dot.radius = 0.5; dot.height = 1.0
			_scatter(n, dot, _mat(c.darkened(0.3).lerp(Color(0.1, 0.5, 0.1), 0.5), 0.2), 4000, w * 4.0, w * 0.018, rng, false, 1.0)
		"molecules":
			var ball := SphereMesh.new(); ball.radius = 0.5; ball.height = 1.0
			_scatter(n, ball, _mat(c, 0.3), 2500, w * 4.0, w * 0.035, rng, false, 1.0)
			_scatter(n, ball, _mat(Color(0.9, 0.9, 0.95), 0.3), 2500, w * 4.0, w * 0.02, rng, false, 1.0)
		"drop":
			var water := StandardMaterial3D.new()          # clear water that bends what is behind it
			water.albedo_color = Color(0.85, 0.93, 1.0, 0.25); water.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			water.roughness = 0.03; water.metallic_specular = 0.9
			water.refraction_enabled = true; water.refraction_scale = 0.08
			water.rim_enabled = true; water.rim = 0.6; water.rim_tint = 0.2
			var drop := SphereMesh.new(); drop.radius = 0.5; drop.height = 1.0
			var big := MeshInstance3D.new(); big.mesh = drop; big.material_override = water
			big.scale = Vector3(0.5, 0.36, 0.5); big.position.y = 0.18
			n.add_child(big)
			var vein := BoxMesh.new(); vein.size = Vector3(2.4, 0.01, 0.015)
			for k in 3:
				var v := MeshInstance3D.new(); v.mesh = vein; v.material_override = _mat(c.lightened(0.25))
				v.position = Vector3(0.0, 0.002, (k - 1) * 0.45); v.rotation.y = 0.35
				n.add_child(v)
			for k in 7:
				var sm := MeshInstance3D.new(); sm.mesh = drop; sm.material_override = water
				var r := 0.04 + 0.05 * rng.randf(); var a := rng.randf() * TAU; var d := 0.55 + 0.9 * rng.randf()
				sm.scale = Vector3(r, r * 0.7, r); sm.position = Vector3(cos(a) * d, r * 0.35, sin(a) * d)
				n.add_child(sm)
		"water":
			var ball := SphereMesh.new(); ball.radius = 0.5; ball.height = 1.0; ball.radial_segments = 16; ball.rings = 8
			var count := 1800
			var o := MultiMesh.new(); o.transform_format = MultiMesh.TRANSFORM_3D; o.mesh = ball; o.instance_count = count
			var h := MultiMesh.new(); h.transform_format = MultiMesh.TRANSFORM_3D; h.mesh = ball; h.instance_count = count * 2
			var half := deg_to_rad(104.5) / 2.0
			for k in count:                            # one water molecule: an oxygen and two hydrogens 104.5 degrees apart
				var p := Vector3((rng.randf() - 0.5) * 4.0, rng.randf() * 0.06, (rng.randf() - 0.5) * 4.0)
				var b := Basis.from_euler(Vector3(rng.randf() * TAU, rng.randf() * TAU, rng.randf() * TAU))
				var edge := clampf((2.0 - Vector2(p.x, p.z).length()) / 0.8, 0.0, 1.0)   # a round patch, as in _scatter
				var e := edge * edge * (3.0 - 2.0 * edge) + 1e-6
				b = b.scaled(Vector3.ONE * e)
				o.set_instance_transform(k, Transform3D(b.scaled(Vector3.ONE * 0.05), p))
				for j in 2:
					var side := -1.0 if j == 0 else 1.0
					var at := p + b * (Vector3(sin(half) * side, cos(half), 0.0) * 0.032)
					h.set_instance_transform(k * 2 + j, Transform3D(Basis().scaled(Vector3.ONE * 0.03 * e), at))
			var oi := MultiMeshInstance3D.new(); oi.multimesh = o; oi.material_override = _mat(Color(0.85, 0.2, 0.18), 0.3); n.add_child(oi)
			var hi := MultiMeshInstance3D.new(); hi.multimesh = h; hi.material_override = _mat(Color(0.95, 0.95, 0.97), 0.3); n.add_child(hi)
		"atom":
			var core := MeshInstance3D.new(); var cs := SphereMesh.new(); cs.radius = w * 0.03; cs.height = w * 0.06
			core.mesh = cs; core.material_override = _mat(Color(1.0, 0.6, 0.3), 3.0); core.position.y = w * 0.1; n.add_child(core)
			for k in 3:
				var sh := MeshInstance3D.new(); var ss := SphereMesh.new(); ss.radius = w * (0.12 + 0.12 * k); ss.height = ss.radius * 2.0
				sh.mesh = ss; sh.material_override = _mat(c.lightened(0.2 * k), 1.5, 0.14 - 0.03 * k); sh.position.y = w * 0.1
				n.add_child(sh)
	return n


func _build() -> void:
	var env := WorldEnvironment.new(); env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(String(spec.get("background", "#0d1117")))
	env.environment.glow_enabled = true
	env.environment.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.5, 0.55, 0.6)
	add_child(env)
	var sun := DirectionalLight3D.new(); sun.rotation_degrees = Vector3(-60, 30, 0); add_child(sun)
	world = Node3D.new(); world.name = "World"; add_child(world)
	var rng := RandomNumberGenerator.new(); rng.seed = int(spec.get("seed", 5))
	var alt := 0.0
	for l in spec["levels"]:
		var n := _level(l, rng)
		world.add_child(n)
		var top := float(l["width_m"]) * float(TOPS.get(String(l.get("kind", "cells")), 0.05))
		levels.append({"node": n, "width": float(l["width_m"]), "alt": alt, "top": top})
		alt += top
	cam = Camera3D.new(); cam.fov = float(spec.get("fov", 50.0)); cam.keep_aspect = Camera3D.KEEP_WIDTH
	cam.near = 0.0005; cam.far = 50.0
	cam.position = Vector3(0, 1.0 / (2.0 * tan(deg_to_rad(cam.fov) / 2.0)), 0)       # sees exactly one unit across at y = 0
	cam.rotation_degrees = Vector3(-90, 0, 0)
	add_child(cam)
	var layer := CanvasLayer.new(); add_child(layer)
	bar = ColorRect.new(); bar.color = Color.WHITE; layer.add_child(bar)
	bar_label = Label.new(); bar_label.add_theme_font_size_override("font_size", 22); layer.add_child(bar_label)
	pose(frame)


func focus_at(w: float) -> float:
	## the height in focus (metres) for the width w: the top of the level whose width it is, between two levels in log space
	if w >= float(levels[0]["width"]):
		return float(levels[0]["alt"]) + float(levels[0]["top"])
	for i in levels.size() - 1:
		var a: Dictionary = levels[i]; var b: Dictionary = levels[i + 1]
		if w >= float(b["width"]):
			var u := log(float(a["width"]) / w) / log(float(a["width"]) / float(b["width"]))
			u = u * u * (3.0 - 2.0 * u)
			return lerpf(float(a["alt"]) + float(a["top"]), float(b["alt"]) + float(b["top"]), u)
	return float(levels[-1]["alt"]) + float(levels[-1]["top"])


static func floor_alpha(width: float, w: float) -> float:
	## 0 while the view is 20 level widths or more, 1 once it is 2 or less, smooth in log space between
	var u := clampf(log(20.0 * width / w) / log(10.0), 0.0, 1.0)
	return u * u * (3.0 - 2.0 * u)


static func shown(ws: Array, i: int, w: float) -> bool:
	## a level shows until the next one fills the view (so there is never a gap between two), and from when it is no smaller
	## than a thousandth of the view (smaller than a pixel)
	var inner_full := i + 1 < ws.size() and w < float(ws[i + 1])
	return not inner_full and w < float(ws[i]) * 1000.0


func pose(f: int) -> void:
	var t := float(f) / float(fps)
	var w := width_at(keys, t)                 # metres in view
	var a := focus_at(w)
	var widths := levels.map(func(l): return l["width"])
	for l in levels:                            # one unit of the render is the width in view; the height in focus is at 0
		var node: Node3D = l["node"]
		node.visible = shown(widths, levels.find(l), w)
		var fl := node.get_node_or_null("Floor") as MeshInstance3D
		if fl:                                   # a level's square floor fades in as it comes to fill the view, so no edge shows
			var m := fl.material_override as StandardMaterial3D
			m.albedo_color.a = floor_alpha(float(l["width"]), w)
			m.transparency = BaseMaterial3D.TRANSPARENCY_DISABLED if m.albedo_color.a >= 0.999 else BaseMaterial3D.TRANSPARENCY_ALPHA
		node.scale = Vector3.ONE * (float(l["width"]) / w)
		node.position = Vector3(0.0, (float(l["alt"]) - a) / w, 0.0)
	var size := get_viewport().get_visible_rect().size
	var b := nice_bar(w)
	var px := float(b[0]) / w * size.x
	var u := size.y / 540.0                     # the bar and its words keep their size against the picture at any resolution
	bar.position = Vector2(size.x - px - 60.0 * u, size.y - 60.0 * u)
	bar.size = Vector2(px, maxf(2.0, 5.0 * u))
	bar_label.text = String(b[1])
	bar_label.add_theme_font_size_override("font_size", maxi(10, roundi(26.0 * u)))
	bar_label.position = Vector2(size.x - px - 60.0 * u, size.y - 100.0 * u)


func _process(_delta: float) -> void:
	if warm:
		warm = false                             # the first frame drawn is a warm-up (tools/zoom.py throws it away)
		pose(frame)
		return
	pose(frame)
	if frame >= last:
		get_tree().quit()
	frame += 1
