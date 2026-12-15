@tool
extends EditorPlugin
## Round-3 probe for Gator Model Studio 1.0.1 (runs only in this COPY of the pilot project).
## Steps, each logged to user://gator_probe.log and the console as "PROBE ...":
##   1. wait for the GMS main screen; open it; screenshot
##   2. import res://models/dictionary.glb with GMS's own importer; screenshot
##   3. one mesh edit through GMS's operations (inset the top face of Book_Cover_Front by 15 percent); screenshot
##   4. export the GMS document to res://models/dictionary_gms.glb (GMS scene exporter)
##   5. disable and re-enable the GMS plugin N times (the activation lifecycle the 1.0.1 changelog fixed)
##   6. quit the editor
## Screenshots go to the folder in the environment variable GATOR_SHOTS (default user://).

var shots := ""
var log_lines: PackedStringArray = []


func _enter_tree() -> void:
	if DisplayServer.get_name() == "headless" or OS.get_environment("GATOR_SHOTS").is_empty():
		return          # only runs in the windowed test, never during a headless import
	shots = OS.get_environment("GATOR_SHOTS")
	if shots.is_empty():
		shots = ProjectSettings.globalize_path("user://")
	_run.call_deferred()


func _log(s: String) -> void:
	print("PROBE ", s)
	log_lines.append("%.2f %s" % [Time.get_ticks_msec() / 1000.0, s])
	var f := FileAccess.open(shots.path_join("gator_probe.log"), FileAccess.WRITE)
	if f:
		f.store_string("\n".join(log_lines) + "\n")


func _wait(sec: float) -> void:
	await get_tree().create_timer(sec).timeout


func _shot(name: String) -> void:
	# the editor only redraws on change (low-processor mode, switched off in _run); wait two frames, then read the window
	await get_tree().process_frame
	get_editor_interface().get_base_control().queue_redraw()
	RenderingServer.force_draw(true, 0.0)      # the editor redraws only on change; draw this frame now
	await get_tree().process_frame
	var img := get_editor_interface().get_base_control().get_viewport().get_texture().get_image()
	img.save_png(shots.path_join(name + ".png"))
	_log("screenshot " + name + " " + str(img.get_size()))


func _gms() -> Node:
	for c in EditorInterface.get_editor_main_screen().get_children():
		if c.get_script() and String(c.get_script().resource_path).ends_with("gms_main_screen.gd"):
			return c
	return null


func _open_gms_tab() -> bool:
	# EditorInterface.set_main_screen_editor("GMS") reports "not found" for this plugin, so press its tab button
	var stack: Array[Node] = [get_editor_interface().get_base_control()]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		if n is Button and ((n as Button).text in ["GMS", "Gator Model Studio"] or (n as Button).tooltip_text in ["GMS", "Gator Model Studio"]):
			(n as Button).emit_signal("pressed")
			return true
		stack.append_array(n.get_children())
	return false


func _main_tabs() -> Array:
	var stack: Array[Node] = [get_editor_interface().get_base_control()]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		if n is Button and (n as Button).text.strip_edges() == "Script":
			var out := []
			for c in n.get_parent().get_children():
				if c is Button:
					out.append((c as Button).text.strip_edges())
			if "2D" in out and "3D" in out:
				return out
		stack.append_array(n.get_children())
	return []


func _watchdog() -> void:
	# never hang: quit with code 3 if the probe has not finished in 150 s
	await _wait(150.0)
	_log("WATCHDOG: probe did not finish in 150 s; quitting")
	get_tree().quit(3)


func _run() -> void:
	OS.low_processor_usage_mode = false      # runtime only, not saved to the editor settings
	_watchdog()
	await _wait(4.0)
	var gms := _gms()
	_log("gms main screen found: %s" % str(gms != null))
	if gms == null:
		get_tree().quit(1)
		return
	_log("main screen tabs at start: %s" % str(_main_tabs()))
	# one disable/enable first: does the GMS tab appear after the plugin is enabled at runtime?
	EditorInterface.set_plugin_enabled("gator_model_studio", false)
	await _wait(0.5)
	EditorInterface.set_plugin_enabled("gator_model_studio", true)
	await _wait(2.0)
	_log("main screen tabs after re-enable: %s" % str(_main_tabs()))
	gms = _gms()
	EditorInterface.set_main_screen_editor("GMS")
	await _wait(1.0)
	var pressed := _open_gms_tab()
	_log("GMS tab button pressed: %s" % str(pressed))
	if not pressed:
		# no tab: show the GMS workspace the way its _make_visible(true) would (hide the other main screens)
		for c in EditorInterface.get_editor_main_screen().get_children():
			if c is Control:
				(c as Control).visible = (c == gms)
		_log("GMS workspace shown directly (no main-screen tab)")
	if not pressed:
		var texts := []
		var stack: Array[Node] = [get_editor_interface().get_base_control()]
		while not stack.is_empty() and texts.size() < 400:
			var n: Node = stack.pop_back()
			if n is Button and (n as Button).toggle_mode and (n as Button).text != "":
				texts.append((n as Button).text)
			stack.append_array(n.get_children())
		_log("toggle buttons: " + ", ".join(texts.slice(0, 60)))
	await _wait(1.5)
	await _shot("01_gms_workspace")
	gms.call("_on_import_file_selected", "res://models/dictionary.glb")
	await _wait(6.0)
	gms = _gms()
	var doc = gms.get("_document")
	var names := []
	for o in doc.objects:
		names.append(o.display_name)
	_log("imported %d objects: %s" % [doc.objects.size(), ", ".join(names)])
	await _shot("02_dictionary_imported")
	# one edit: inset the top face of the front cover (skipped when GATOR_NO_EDIT is set: export the import unchanged)
	var no_edit := OS.get_environment("GATOR_NO_EDIT") != ""
	for o in ([] if no_edit else doc.objects):
		if String(o.display_name) == "Book_Cover_Front":
			var md = o.mesh_data
			var best := -1
			var best_y := -INF
			for fi in md.faces.size():
				var c: Vector3 = md.get_face_center(fi)
				if c.y > best_y:
					best_y = c.y
					best = fi
			var before: int = md.faces.size()
			var ops = load("res://addons/gator_model_studio/core/gms_mesh_operations.gd")
			o.mesh_data = ops.inset_face(md, best, 0.15)
			o.invalidate_all_caches()
			_log("inset face %d of Book_Cover_Front: faces %d -> %d" % [best, before, o.mesh_data.faces.size()])
	if gms.has_method("_refresh_viewport"):
		gms.call("_refresh_viewport")
	await _wait(1.5)
	await _shot("03_after_inset")
	var out_glb := "res://models/dictionary_gms_noedit.glb" if no_edit else "res://models/dictionary_gms.glb"
	gms.call("_on_export_file_selected", out_glb)
	await _wait(6.0)
	_log("export %s exists: %s" % [out_glb, str(FileAccess.file_exists(out_glb))])
	var n := int(OS.get_environment("GATOR_TOGGLES") if OS.get_environment("GATOR_TOGGLES") != "" else "10")
	var t0 := Time.get_ticks_msec()
	for k in n:
		EditorInterface.set_plugin_enabled("gator_model_studio", false)
		await _wait(0.4)
		EditorInterface.set_plugin_enabled("gator_model_studio", true)
		await _wait(0.8)
		_log("toggle %d/%d: enabled=%s screen=%s" % [k + 1, n, str(EditorInterface.is_plugin_enabled("gator_model_studio")), str(_gms() != null)])
	_log("toggles done in %.1f s; quitting" % ((Time.get_ticks_msec() - t0) / 1000.0))
	await _wait(1.0)
	get_tree().quit(0)
