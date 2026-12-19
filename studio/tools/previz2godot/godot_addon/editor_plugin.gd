@tool
extends EditorPlugin
## Project > Tools > "Save shot edits": writes what you changed in the open shot back to its shot spec and the project's
## edit file (godot2spec.py), rebuilds the shot from the spec and reloads it, so the animation matches your edits.
## Move objects that stand still by moving them; move animated things and the camera with the markers under EditKeys
## (each marker's "key" meta holds t in seconds, easing and, for the camera, lens and roll). Duplicate a marker to add a
## key (then set its t), delete one to remove a key. Changes made directly to ShotAnimation's tracks are not read back.

const TOOLS := "res://addons/previz2godot/tools.json"


func _enter_tree() -> void:
	add_tool_menu_item("Save shot edits (and rebuild)", _save.bind(true))
	add_tool_menu_item("Save shot edits (no rebuild)", _save.bind(false))


func _exit_tree() -> void:
	remove_tool_menu_item("Save shot edits (and rebuild)")
	remove_tool_menu_item("Save shot edits (no rebuild)")


func _save(rebuild: bool) -> void:
	var root := EditorInterface.get_edited_scene_root()
	if root == null or not root.has_meta("edit_spec_path"):
		push_warning("Open a shot built by previz2godot first (it has an EditKeys layer).")
		return
	var scene_path := root.scene_file_path
	EditorInterface.save_scene()
	var d: Dictionary = load("res://addons/previz2godot/export_edits.gd").collect(root)
	var out := ProjectSettings.globalize_path("res://shots/%s.edited.json" % String(root.get("shot_name")))
	var f := FileAccess.open(out, FileAccess.WRITE)
	f.store_string(JSON.stringify(d, " "))
	f.close()
	var cfg = JSON.parse_string(FileAccess.get_file_as_string(TOOLS)) if FileAccess.file_exists(TOOLS) else null
	if cfg == null:
		push_warning("Wrote %s. Run godot2spec.py on it to update the shot spec (tools.json is missing)." % out)
		return
	var args := PackedStringArray(["-I", String(cfg["godot2spec"]), out, "--project", ProjectSettings.globalize_path("res://")])
	if rebuild:
		args.append("--rebuild")
	var log := []
	var code := OS.execute(String(cfg["python"]), args, log, true)
	for l in log:
		print(l)
	if code != 0:
		push_error("godot2spec.py failed (exit %d); the scene is saved, the spec is unchanged" % code)
		return
	if rebuild:
		EditorInterface.reload_scene_from_path(scene_path)
