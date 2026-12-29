@tool
extends EditorPlugin
## Runs every SoftBody3D of the project on the GPU (fast/takeover.gd, as an autoload), adds the project settings for that, and
## the two tinyNeDO node types. FastSoftBody3D, FastHair3D, FluidArea3D, FastFire3D, FastWater3D and FastBreakable3D are in the "Create New Node" list by their
## class names. Puts shaders and weights into exported games: a game that uses any of it needs the plugin switched on.

const AUTOLOAD := "SoftBodiesOnGpu"
const SETTINGS := {"tinynedo/soft_bodies_on_gpu": true, "tinynedo/found_by_rays": true, "tinynedo/air_density": 1.2, "tinynedo/quality": 1.0, "tinynedo/quality_automatic": false, "tinynedo/hidden_solvers_wait": true}

class Files extends EditorExportPlugin:
	var folder := ""

	func _get_name() -> String:
		return "godot_tinynedo"

	func _export_begin(_features: PackedStringArray, _is_debug: bool, _path: String, _flags: int) -> void:
		for part: String in ["upstream/", "upstream/shaders/", "shaders/", "fast/"]:
			for f in DirAccess.get_files_at(folder + part):
				if f.get_extension() in ["comp", "bin"] or f in ["LICENSE", "NOTICE"]:
					add_file(folder + part + f, FileAccess.get_file_as_bytes(folder + part + f), false)

var _files := Files.new()


func _enter_tree() -> void:
	var here: String = get_script().resource_path.get_base_dir()
	for s in SETTINGS:
		if not ProjectSettings.has_setting(s):
			ProjectSettings.set_setting(s, SETTINGS[s])
		ProjectSettings.set_initial_value(s, SETTINGS[s])
		ProjectSettings.set_as_basic(s, true)
	ProjectSettings.add_property_info({"name": "tinynedo/quality", "type": TYPE_FLOAT, "hint": PROPERTY_HINT_RANGE, "hint_string": "0.1,2,0.05"})
	add_custom_type("TinyNedoCloth", "MeshInstance3D", load(here + "/cloth.gd"), null)
	add_custom_type("TinyNedoHair", "MeshInstance3D", load(here + "/hair.gd"), null)
	_files.folder = here + "/"
	add_export_plugin(_files)


func _exit_tree() -> void:
	remove_custom_type("TinyNedoCloth")
	remove_custom_type("TinyNedoHair")
	remove_export_plugin(_files)


func _enable_plugin() -> void:
	add_autoload_singleton(AUTOLOAD, get_script().resource_path.get_base_dir() + "/fast/takeover.gd")


func _disable_plugin() -> void:
	remove_autoload_singleton(AUTOLOAD)
