@tool
extends "res://.shoot/base.gd"
func _ready() -> void:
	if Engine.is_editor_hint():
		_go.call_deferred()
func _go() -> void:
	OS.low_processor_usage_mode = false
	await wait(5.0)
	menu("Project", "Project Settings...")
	await ticks(20)
	var tabs: TabContainer = null
	for t in all("TabContainer"):
		if t.is_visible_in_tree():
			for i in t.get_tab_count():
				if t.get_tab_title(i) == "Addons":
					tabs = t
	tabs.current_tab = range(tabs.get_tab_count()).filter(func(i: int) -> bool: return tabs.get_tab_title(i) == "Addons")[0]
	await ticks(20)
	var plugs: Tree = all("Tree", tabs).filter(func(t: Tree) -> bool: return t.is_visible_in_tree())[0]
	var box := item_rect(plugs, plugs.get_root().get_first_child(), 0)
	await click(box.position + Vector2(box.size.y, box.size.y) * 0.5)
	await ticks(60)
	print("SAY plugin on ", EditorInterface.is_plugin_enabled("godot_tinynedo"))
	mark(Rect2(rect(tabs.get_tab_bar()).position + tabs.get_tab_bar().get_tab_rect(tabs.current_tab).position, tabs.get_tab_bar().get_tab_rect(tabs.current_tab).size), 1)
	mark(box, 2)
	await shot("01")
	for x in all("Window"):
		if x.visible and x != root_() and x.title.begins_with("Project Settings"):
			x.hide()
	await ticks(10)
	# 2. import
	var fs := files()
	var at := item_rect(fs, tree_item(fs, "animal.glb")).get_center()
	await click(at)
	await ticks(10)
	await click(at, true)
	await wait(2.5)
	var w: Window = all("Window").filter(func(x: Window) -> bool: return x.visible and x.get_class() == "SceneImportSettingsDialog")[0]
	var t: Tree = all("Tree", w).filter(func(x: Control) -> bool: return x.is_visible_in_tree())[0]
	await click(item_rect(t, tree_item(t, "run")).get_center())
	mark(item_rect(t, tree_item(t, "run")), 1)
	await ticks(20)
	var pick: OptionButton = all("OptionButton", w).filter(func(x: Control) -> bool: return x.is_visible_in_tree() and x.text == "None")[0]
	await press(pick)
	await ticks(10)
	for i in pick.item_count:
		if pick.get_item_text(i) == "Linear":
			pick.get_popup().hide()
			pick.select(i)
			pick.item_selected.emit(i)
	await ticks(10)
	mark(rect(pick), 2)
	mark(rect(button("Reimport", w)), 3)
	await shot("02")
	await press(button("Reimport", w))
	await wait(4.0)
	# 3. scene
	await press(button("3D Scene"))
	await ticks(20)
	main().name = "Main"
	var animal: Node = load("res://animal.glb").instantiate(PackedScene.GEN_EDIT_STATE_INSTANCE)
	animal.name = "Animal"
	main().add_child(animal)
	animal.owner = main()
	print("SAY loop ", animal.get_node("AnimationPlayer").get_animation("run").loop_mode)
	await select(animal)
	await click((await node_item(animal)).get_center(), false, MOUSE_BUTTON_RIGHT)
	await ticks(20)
	for m in all("PopupMenu"):
		if m.visible:
			for i in m.item_count:
				if m.get_item_text(i) == "Editable Children":
					print("SAY menu at ", m.position, m.size, " item ", i, " of ", m.item_count, " h ", m.get_item_height() if m.has_method("get_item_height") else "")
	for m in all("PopupMenu"):
		if m.visible:
			m.position = Vector2i(300, 73)
			mark(await node_item(animal), 1)
			mark(Rect2(305, 577, 430, 32), 2)
	await shot("03")
	for m in all("PopupMenu"):
		if m.visible:
			for i in m.item_count:
				if m.get_item_text(i) == "Editable Children":
					m.id_pressed.emit(m.get_item_id(i))
			m.hide()
	await ticks(30)
	print("SAY editable ", main().is_editable_instance(animal))
	await click(Vector2(750, 500))
	await select(animal)
	await click(Vector2(750, 760))
	await select(animal)
	await key(KEY_F)
	await ticks(30)
	var skel: Skeleton3D = animal.get_node("armature/Skeleton3D")
	var body: Node = skel.get_node("body")
	# fur
	var dw := await ask_for(body, "FastHair3D")
	mark(rect(all("LineEdit", dw).filter(func(l: Control) -> bool: return l.is_visible_in_tree())[0]), 1)
	mark(rect(button("Create", dw)), 2)
	await shot("04")
	await press(button("Create", dw))
	await ticks(30)
	var fur: Node = body.get_child(0)
	fur.strands = 15000
	fur.length = 0.035
	fur.comb = Vector3(-1, -0.4, 0)
	fur.dry_seconds = 6.0
	await look_at_node(fur, 0)
	await open_section("Shape")
	await open_section("Movement")
	await top("strands")
	mark(await node_item(fur), 1)
	mark_rows(["strands", "length", "comb", "dry_seconds"], 2)
	await rows()
	await shot("05")
	# collar
	var hook: Node = await create(skel, "BoneAttachment3D", "BoneAttachment3D")
	hook.bone_name = "neck_1"
	await select(hook)
	mark(await node_item(hook), 1)
	mark_rows(["bone_name"], 2)
	await shot("06")
	var collar: Node = await create(hook, "MeshInstance3D", "Collar")
	collar.mesh = TorusMesh.new()
	collar.mesh.inner_radius = 0.18
	collar.mesh.outer_radius = 0.2
	collar.mesh.material = red()
	collar.position = Vector3(-0.01, 0.165, 0)
	collar.rotation_degrees = Vector3(0, 0, -22)
	var knot: Node = await create(hook, "MeshInstance3D", "Knot")
	knot.mesh = SphereMesh.new()
	knot.mesh.radius = 0.022
	knot.mesh.height = 0.04
	knot.mesh.material = collar.mesh.material
	knot.position = Vector3(0.17, 0.09, 0)
	await look_at_node(collar, -3)
	await open_section("Transform")
	await top("position")
	mark(await node_item(collar), 1)
	mark_rows(["position", "rotation"], 2)
	await shot("07")
	await panel("Animation", false)
	EditorInterface.save_scene_as("res://main.tscn")
	await ticks(60)
	print("SAY stage 1 done")
	get_tree().quit()
