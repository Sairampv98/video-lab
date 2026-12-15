extends Node3D
## Guess the number, 1 to 100: the studio's round-3 test game, built from episode 1 scene e01-06 (NumberLine,
## RangeBar, GuessMarker) in the pilot's style (the sculta desk and dictionary, the studio3d palette, Inter).
## The game answers "higher" or "lower"; the numbers that can no longer hold the secret turn grey and drop, so the
## range you still have to search halves when you guess the middle. Binary search finds any number in 7 guesses.
##
## Test hooks (web only), for automated checks and the measurement scripts:
##   window.__game.state()        -> {low, high, guesses, last, result, finished, history, ready}
##   window.__game.start([secret]) -> starts a new game (a fixed secret makes a test repeatable)
##   window.__game.guess(n)        -> {..., result: "higher" | "lower" | "found" | "invalid"}
##   window.__game.quit()          -> quits the engine (the hooks remove themselves)
##   window.__game.ready, window.__game.t_ready (performance.now() at the first drawn frame)
## The hooks are removed when the game exits (window.__game deleted, callbacks released).

const C := {"bg": "#E9E2D4", "ink": "#1B1F2A", "cell": "#FFFBF2", "low": "#3B82F6", "high": "#EF4444",
	"mid": "#F5B731", "found": "#2EC4B6", "out": "#8C8577"}
const N := 100
const TOP := 0.92                 # desk top height (desk.sculta)
const LINE_W := 0.96              # number line length on the desk (metres)
const CELL_H := 0.016             # height of a cell that can still hold the secret

var low := 1
var high := N
var secret := 0
var guesses := 0
var last := 0
var result := ""
var finished := false
var history: Array = []
var rng := RandomNumberGenerator.new()
var cells: Array[MeshInstance3D] = []
var cell_mats: Array[StandardMaterial3D] = []
var cam: Camera3D
var marker: Node3D
var marker_label: Label3D
var marker_mat: StandardMaterial3D
var status: Label
var sub: Label
var input: LineEdit
var _js := {}
var _font: Font


func _ready() -> void:
	_font = load("res://fonts/Inter-SemiBold.otf")
	_build_world()
	_build_ui()
	_install_hooks()
	start_game(-1)
	await get_tree().process_frame
	await get_tree().process_frame
	if OS.has_feature("web"):
		JavaScriptBridge.eval("window.__game && (window.__game.ready = true, window.__game.t_ready = performance.now());", true)


func _x(n: int) -> float:
	return -LINE_W / 2.0 + LINE_W * (n - 0.5) / N


func _mat(c: String) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(c)
	m.roughness = 0.7
	return m


func _build_world() -> void:
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(C.bg)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.92, 0.94, 1.0)   # e01-06: a cooler key than the cold open
	env.environment.ambient_light_energy = 0.55
	add_child(env)
	var sun := DirectionalLight3D.new()
	sun.light_energy = 1.1
	sun.light_color = Color("#f4f6ff")
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 6.0
	add_child(sun)
	sun.look_at_from_position(Vector3(-1.5, 4.0, 2.5), Vector3(0, TOP, 0), Vector3.UP)
	var floor_mi := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(12, 12)
	floor_mi.mesh = pm
	var fm := _mat(C.bg)
	fm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED     # a flat cream backdrop, like the episode's set
	floor_mi.material_override = fm
	add_child(floor_mi)
	# the pilot's set: the sculta desk, and the dictionary closed at the back corner
	var desk: Node3D = (load("res://models/desk.glb") as PackedScene).instantiate()
	add_child(desk)
	var book: Node3D = (load("res://models/dictionary.glb") as PackedScene).instantiate()
	book.position = Vector3(0.30, TOP, -0.20)
	book.rotation_degrees = Vector3(0, 18, 0)
	add_child(book)
	# NumberLine: one cell per number on the desk top, a tick label every ten
	for n in range(1, N + 1):
		var mi := MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = Vector3(LINE_W / N * 0.82, CELL_H, 0.05)
		mi.mesh = bm
		var m := _mat(C.cell)
		mi.material_override = m
		mi.position = Vector3(_x(n), TOP + CELL_H / 2, 0.08)
		add_child(mi)
		cells.append(mi)
		cell_mats.append(m)
		if n == 1 or n % 10 == 0:
			var l := Label3D.new()
			l.text = str(n)
			l.font = _font
			l.font_size = 48
			l.pixel_size = 0.00028
			l.modulate = Color(C.ink)
			l.outline_size = 0
			l.rotation_degrees = Vector3(-90, 0, 0)
			l.position = Vector3(_x(n), TOP + 0.0005, 0.125)
			add_child(l)
	# GuessMarker: a pin with the guess above it
	marker = Node3D.new()
	var pin := MeshInstance3D.new()
	var cone := CylinderMesh.new()
	cone.top_radius = 0.012
	cone.bottom_radius = 0.0
	cone.height = 0.05
	pin.mesh = cone
	marker_mat = _mat(C.mid)
	pin.material_override = marker_mat
	pin.position = Vector3(0, 0.035, 0)
	marker.add_child(pin)
	marker_label = Label3D.new()
	marker_label.font = _font
	marker_label.font_size = 64
	marker_label.pixel_size = 0.0005
	marker_label.modulate = Color(C.ink)
	marker_label.outline_size = 0
	marker_label.position = Vector3(0, 0.085, 0)
	marker_label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	marker.add_child(marker_label)
	marker.visible = false
	add_child(marker)
	cam = Camera3D.new()
	cam.keep_aspect = Camera3D.KEEP_WIDTH
	cam.fov = 46.0
	add_child(cam)
	cam.look_at_from_position(Vector3(0.0, TOP + 0.78, 1.22), Vector3(0, TOP, 0.0), Vector3.UP)
	cam.current = true


func _build_ui() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var margin := MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	for side in ["left", "right", "top", "bottom"]:
		margin.add_theme_constant_override("margin_" + side, 20)
	margin.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(margin)
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 6)
	col.mouse_filter = Control.MOUSE_FILTER_IGNORE
	margin.add_child(col)
	var title := Label.new()
	title.text = "I am thinking of a number from 1 to 100."
	title.add_theme_font_size_override("font_size", 30)
	title.add_theme_color_override("font_color", Color(C.ink))
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	col.add_child(title)
	status = Label.new()
	status.add_theme_font_size_override("font_size", 40)
	status.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	col.add_child(status)
	sub = Label.new()
	sub.add_theme_font_size_override("font_size", 22)
	sub.add_theme_color_override("font_color", Color("#5B6765"))
	sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	sub.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	col.add_child(sub)
	var spacer := Control.new()
	spacer.size_flags_vertical = Control.SIZE_EXPAND_FILL
	spacer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	col.add_child(spacer)
	var row := HFlowContainer.new()          # wraps onto two lines on a narrow phone screen
	row.alignment = FlowContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("h_separation", 12)
	row.add_theme_constant_override("v_separation", 8)
	col.add_child(row)
	input = LineEdit.new()
	input.placeholder_text = "1-100"
	input.custom_minimum_size = Vector2(150, 56)
	input.max_length = 3
	input.virtual_keyboard_type = LineEdit.KEYBOARD_TYPE_NUMBER
	input.add_theme_font_size_override("font_size", 30)
	input.text_submitted.connect(func(_t): _on_guess_text())
	row.add_child(input)
	for spec in [["Guess", _on_guess_text], ["Try the middle", _on_middle], ["New game", func(): start_game(-1)]]:
		var b := Button.new()
		b.text = spec[0]
		b.custom_minimum_size = Vector2(0, 56)
		b.add_theme_font_size_override("font_size", 26)
		b.pressed.connect(spec[1])
		row.add_child(b)


func start_game(fixed: int) -> void:
	rng.seed = Time.get_ticks_usec() if fixed < 1 else fixed
	secret = fixed if fixed >= 1 and fixed <= N else rng.randi_range(1, N)
	low = 1
	high = N
	guesses = 0
	last = 0
	result = ""
	finished = false
	history.clear()
	marker.visible = false
	for n in range(1, N + 1):
		var mi := cells[n - 1]
		mi.position.y = TOP + CELL_H / 2
		mi.scale = Vector3.ONE
		cell_mats[n - 1].albedo_color = Color(C.cell)
	status.text = "Make a guess."
	status.add_theme_color_override("font_color", Color(C.ink))
	sub.text = "Tip: the middle of what is left halves the search."


func guess(n: int) -> String:
	if finished or n < 1 or n > N:
		return "invalid"
	guesses += 1
	last = n
	history.append(n)
	_move_marker(n)
	var old_low := low
	var old_high := high
	if n == secret:
		result = "found"
		finished = true
		low = n
		high = n
		status.text = "%d is right! Found in %d guess%s." % [n, guesses, "" if guesses == 1 else "es"]
		status.add_theme_color_override("font_color", Color(C.found))
		sub.text = "Binary search never needs more than 7 guesses for 1 to 100."
		marker_mat.albedo_color = Color(C.found)
	elif n < secret:
		result = "higher"
		low = maxi(low, n + 1)
		status.text = "Higher than %d." % n
		status.add_theme_color_override("font_color", Color(C.low))
	else:
		result = "lower"
		high = mini(high, n - 1)
		status.text = "Lower than %d." % n
		status.add_theme_color_override("font_color", Color(C.high))
	if not finished:
		sub.text = "Still possible: %d to %d (%d number%s). Guesses: %d." % [low, high, high - low + 1, "" if high == low else "s", guesses]
	_update_cells(old_low, old_high)
	return result


func _move_marker(n: int) -> void:
	marker.visible = true
	marker_mat.albedo_color = Color(C.mid)
	marker_label.text = str(n)
	var tw := create_tween()
	tw.set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	var target := Vector3(_x(n), TOP + CELL_H + 0.002, 0.08)
	if marker.position == Vector3.ZERO:
		marker.position = target + Vector3(0, 0.08, 0)
	tw.tween_property(marker, "position", target, 0.35)


func _update_cells(old_low: int, old_high: int) -> void:
	# the half that can no longer hold the secret desaturates and drops (e01-06: out colour, out_back)
	for n in range(1, N + 1):
		var inside := n >= low and n <= high
		var was_inside := n >= old_low and n <= old_high
		var m := cell_mats[n - 1]
		if finished and n == secret:
			m.albedo_color = Color(C.found)
		elif inside:
			m.albedo_color = Color(C.cell).lerp(Color(C.mid), 0.25) if high - low < N - 1 else Color(C.cell)
		elif was_inside:
			var tw := create_tween()
			tw.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
			tw.tween_property(m, "albedo_color", Color(C.out), 0.3)
			# squash to a quarter height, resting on the desk
			tw.parallel().tween_property(cells[n - 1], "scale:y", 0.25, 0.45).set_delay(0.004 * absi(n - last))
			tw.parallel().tween_property(cells[n - 1], "position:y", TOP + CELL_H * 0.125, 0.45).set_delay(0.004 * absi(n - last))


func _on_guess_text() -> void:
	if input.text.is_valid_int():
		guess(int(input.text))
	input.text = ""


func _on_middle() -> void:
	if not finished:
		input.text = str((low + high) / 2)


func _unhandled_input(event: InputEvent) -> void:
	# click or tap a cell to guess it
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		var best := -1
		var best_d := 1e9
		for n in range(1, N + 1):
			var p := cam.unproject_position(cells[n - 1].global_position)
			var d := p.distance_to(event.position)
			if d < best_d:
				best_d = d
				best = n
		if best > 0 and best_d < 24.0:
			guess(best)


func state() -> Dictionary:
	return {"low": low, "high": high, "guesses": guesses, "last": last, "result": result, "finished": finished,
		"history": history.duplicate()}


# ------------------------------------------------------------------ web test hooks (JavaScriptBridge)
func _install_hooks() -> void:
	if not OS.has_feature("web"):
		return
	JavaScriptBridge.eval("""window.__game = {
		_cb: {}, _out: 'null', ready: false, t_ready: null,
		state() { this._cb.state(); return JSON.parse(this._out); },
		start(secret) { this._cb.start(secret === undefined ? -1 : secret); return JSON.parse(this._out); },
		guess(n) { this._cb.guess(n); return JSON.parse(this._out); },
		quit() { this._cb.quit(); return true; }
	};""", true)
	var cb: JavaScriptObject = JavaScriptBridge.get_interface("__game")._cb
	_js["state"] = JavaScriptBridge.create_callback(_cb_state)
	_js["start"] = JavaScriptBridge.create_callback(_cb_start)
	_js["guess"] = JavaScriptBridge.create_callback(_cb_guess)
	_js["quit"] = JavaScriptBridge.create_callback(_cb_quit)
	cb.state = _js["state"]
	cb.start = _js["start"]
	cb.guess = _js["guess"]
	cb.quit = _js["quit"]


func _cb_state(_args: Array) -> void:
	_publish(state())


func _cb_start(args: Array) -> void:
	start_game(int(args[0]) if args.size() > 0 and args[0] != null else -1)
	_publish(state())


func _cb_guess(args: Array) -> void:
	var r := guess(int(args[0]) if args.size() > 0 and args[0] != null else 0)
	var s := state()
	s["result"] = r
	_publish(s)


func _cb_quit(_args: Array) -> void:
	get_tree().quit()          # _exit_tree removes window.__game


func _publish(d: Dictionary) -> void:
	var g: JavaScriptObject = JavaScriptBridge.get_interface("__game")
	if g:
		g._out = JSON.stringify(d)


func _remove_hooks() -> void:
	if OS.has_feature("web") and not _js.is_empty():
		JavaScriptBridge.eval("delete window.__game;", true)
		_js.clear()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST or what == NOTIFICATION_PREDELETE:
		_remove_hooks()


func _exit_tree() -> void:
	_remove_hooks()
