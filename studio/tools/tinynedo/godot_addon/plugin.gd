@tool
extends EditorPlugin
## Adds the two node types to the editor's "Create New Node" list. A shot does not need the plugin switched on:
## a node that has cloth.gd or hair.gd as its script works by itself.

func _enter_tree() -> void:
	var here: String = get_script().resource_path.get_base_dir()
	add_custom_type("TinyNedoCloth", "MeshInstance3D", load(here + "/cloth.gd"), null)
	add_custom_type("TinyNedoHair", "MeshInstance3D", load(here + "/hair.gd"), null)


func _exit_tree() -> void:
	remove_custom_type("TinyNedoCloth")
	remove_custom_type("TinyNedoHair")
