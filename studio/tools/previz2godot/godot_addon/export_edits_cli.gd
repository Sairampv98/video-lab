extends SceneTree
## godot --headless --path PROJECT --script res://addons/previz2godot/export_edits_cli.gd -- --scene res://shots/X.tscn --out X.edited.json
## Writes the editable layer of a saved shot scene as JSON (see export_edits.gd). godot2spec.py runs this for you.


func _init() -> void:
	var a := {}
	var raw := OS.get_cmdline_user_args()
	var i := 0
	while i < raw.size():
		a[raw[i].trim_prefix("--")] = raw[i + 1] if i + 1 < raw.size() else ""
		i += 2
	var ps: PackedScene = load(String(a.get("scene", "")))
	if ps == null:
		push_error("EXPORT cannot load " + String(a.get("scene", "")))
		quit(1)
		return
	var root := ps.instantiate()
	var d: Dictionary = load("res://addons/previz2godot/export_edits.gd").collect(root)
	var f := FileAccess.open(String(a["out"]), FileAccess.WRITE)
	f.store_string(JSON.stringify(d, " "))
	f.close()
	print("EXPORT OK %s: %d camera keys, %d objects, %d animated objects" % [a["scene"], d["camera"].size(), d["objects"].size(), d["tracks"].size()])
	root.free()
	quit(0)
