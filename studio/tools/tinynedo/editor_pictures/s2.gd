@tool
extends "res://.shoot/base.gd"
func _ready() -> void:
	if Engine.is_editor_hint():
		_go.call_deferred()
func again() -> void:
	EditorInterface.save_scene()
	await ticks(30)
	EditorInterface.reload_scene_from_path("res://main.tscn")
	await ticks(90)
func _go() -> void:
	OS.low_processor_usage_mode = false
	await wait(4.0)
	EditorInterface.open_scene_from_path("res://main.tscn")
	await ticks(90)
	await tall_tree(170)
	var red_: Material = main().get_node("Animal/armature/Skeleton3D/BoneAttachment3D/Collar").mesh.material
	var cape: Node = await create(main(), "FastSoftBody3D", "Cape")
	cape.mesh = load("res://addons/godot_tinynedo/garment_mesh.gd").new()
	cape.mesh.top_radius = 0.2
	cape.mesh.bottom_radius = 0.6
	cape.mesh.height = 0.0
	cape.mesh.arc = 160.0
	cape.mesh.material = red_
	cape.total_mass = 0.15
	cape.dry_seconds = 6.0
	cape.position = Vector3(0.33, 0.62, 0)
	cape.rotation_degrees = Vector3(-22, -90, 0)
	await look_at_node(cape, -3)
	await open_section("Collision")
	await top("mesh")
	for e in all("EditorProperty", EditorInterface.get_inspector()):
		if str(e.get_edited_property()) == "mesh" and e.is_visible_in_tree():
			await click(rect(e).position + Vector2(rect(e).size.x * 0.6, 40))
			break
	await ticks(20)
	await top("mesh")
	mark(await node_item(cape), 1)
	mark_rows(["mesh", "top_radius", "bottom_radius", "height", "arc"], 2)
	await shot("08")
	await again()
	cape = main().get_node("Cape")
	var hook: Node = main().get_node("Animal/armature/Skeleton3D/BoneAttachment3D")
	cape.set("pinned_points", PackedInt32Array([0, 6, 12, 18, 24]))
	await ticks(5)
	for k in 5:
		cape.set("attachments/%d/spatial_attachment_path" % k, cape.get_path_to(hook))
	await ticks(20)
	cape.notify_property_list_changed()
	for k in 5:
		print("SAY offset ", k, " ", cape.get("attachments/%d/offset" % k))
	var on: Array[NodePath] = [cape.get_path_to(main().get_node("Animal/armature/Skeleton3D/body"))]
	cape.body_meshes = on
	await look_at_node(cape, -2)
	await sections()
	await open_section("Attachments")
	await ticks(20)
	await sections()
	await open_section("0")
	await top("pinned_points")
	await open_row("pinned_points")
	await top("pinned_points")
	await rows()
	mark(await node_item(cape), 1)
	mark_rows(["pinned_points", "attachments/0/spatial_attachment_path"], 2)
	await shot("09")
	await open_row("pinned_points")
	await open_section("GPU only")
	await top("dry_seconds")
	await open_row("body_meshes")
	mark(await node_item(cape), 1)
	mark_rows(["dry_seconds", "body_meshes"], 2)
	await shot("10")
	await again()
	print("SAY stage 2 done")
	get_tree().quit()
