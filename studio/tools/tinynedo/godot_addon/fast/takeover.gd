extends Node
## Every SoftBody3D of the project runs on the GPU, without a change to any scene. Added as an autoload when the plugin is
## switched on. Where the GPU cannot do it, nothing happens and Godot's own physics goes on.
##
## Project Settings > TinyNedo > soft_bodies_on_gpu turns it off for all, the metadata `godot_physics` for a single node.

const Driver := preload("driver.gd")
const World := preload("world.gd")
const SETTING := "tinynedo/soft_bodies_on_gpu"

var why := ""                                  # why Godot's own physics is used, or ""


func _enter_tree() -> void:
	why = "it is switched off in the project settings" if not ProjectSettings.get_setting(SETTING, true) else World.why_not()
	if why != "":
		print("SoftBody3D: Godot's own physics, because ", why)
		return
	get_tree().node_added.connect(_added)
	_look.call_deferred(get_tree().root)


func _look(node: Node) -> void:
	_added(node)
	for c in node.get_children():
		_look(c)


func _added(node: Node) -> void:
	if node is SoftBody3D:
		_take.call_deferred(node)


func _take(node: SoftBody3D) -> void:
	if is_instance_valid(node) and node.is_inside_tree() and wanted(node):
		take(node)


static func wanted(node: SoftBody3D) -> bool:
	return ProjectSettings.get_setting(SETTING, true) and not node.has_meta("godot_physics") and not node.has_meta("replayed") and node.get("solver") != 1


static func take(node: SoftBody3D) -> Node:
	var d := driver(node)
	if d == null:
		if node.get_script() == null:          # so that apply_impulse() and the like reach the GPU too
			node.set_script(load((Driver as Script).resource_path.get_base_dir().path_join("../soft_body.gd").simplify_path()))
		d = Driver.new(node)
		node.add_child(d, false, Node.INTERNAL_MODE_BACK)
		if d.error != "":
			push_warning("%s: Godot's own physics, because %s" % [node.name, d.error])
			return null
	return d


static func driver(node: SoftBody3D) -> Node:
	for c in node.get_children(true):
		if c.get_script() == Driver and not c.is_queued_for_deletion():
			return c
	return null
