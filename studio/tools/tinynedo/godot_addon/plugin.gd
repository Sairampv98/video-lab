@tool
extends EditorPlugin
## Adds the two node types to the editor's "Create New Node" list, and puts the shaders and the weights into exported games.
## In the editor a scene does not need the plugin switched on: a node that has cloth.gd or hair.gd as its script works by
## itself. An exported game does need it.

class Files extends EditorExportPlugin:
	var folder := ""

	func _get_name() -> String:
		return "godot_tinynedo"

	func _export_begin(_features: PackedStringArray, _is_debug: bool, _path: String, _flags: int) -> void:
		for part: String in ["upstream/", "upstream/shaders/", "shaders/"]:
			for f in DirAccess.get_files_at(folder + part):
				if f.get_extension() in ["comp", "bin"] or f in ["LICENSE", "NOTICE"]:
					add_file(folder + part + f, FileAccess.get_file_as_bytes(folder + part + f), false)

var _files := Files.new()


func _enter_tree() -> void:
	var here: String = get_script().resource_path.get_base_dir()
	add_custom_type("TinyNedoCloth", "MeshInstance3D", load(here + "/cloth.gd"), null)
	add_custom_type("TinyNedoHair", "MeshInstance3D", load(here + "/hair.gd"), null)
	_files.folder = here + "/"
	add_export_plugin(_files)


func _exit_tree() -> void:
	remove_custom_type("TinyNedoCloth")
	remove_custom_type("TinyNedoHair")
	remove_export_plugin(_files)
