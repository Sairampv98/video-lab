@tool
extends Node
## Clicks through the editor and takes pictures of the editor's own window. Only for the README's pictures.
var out := OS.get_environment("SHOOT_OUT")
var marks: Array = []

func root_() -> Window:
	return get_tree().root

func ticks(n: int) -> void:
	for i in n:
		await get_tree().process_frame

func shot(name_: String) -> void:
	await ticks(12)
	RenderingServer.force_draw()
	root_().get_texture().get_image().save_png(out + "/" + name_ + ".png")
	var f := FileAccess.open(out + "/" + name_ + ".json", FileAccess.WRITE)
	f.store_string(JSON.stringify(marks))
	f.close()
	marks = []
	print("SHOT ", name_, " ", root_().size)

func mark(r: Rect2, n: int) -> void:
	marks.append([n, r.position.x, r.position.y, r.size.x, r.size.y])

func all(cls: String, from: Node = null) -> Array:
	return (from if from != null else root_()).find_children("*", cls, true, false)

func shown(c: Node) -> bool:
	return c.is_visible_in_tree() if c is CanvasItem else (c.visible if c is Window else true)

func button(text: String, from: Node = null) -> Button:
	for b in all("Button", from):
		if b.text == text and shown(b):
			return b
	return null

func rect(c: Control) -> Rect2:
	var r := c.get_global_rect()
	var w := c.get_window()
	return Rect2(r.position + (Vector2(w.position) if w != root_() else Vector2.ZERO), r.size)

func click(at: Vector2, double := false, which := MOUSE_BUTTON_LEFT) -> void:
	var m := InputEventMouseMotion.new()
	m.position = at
	m.global_position = at
	root_().push_input(m)
	await ticks(2)
	for down in [true, false]:
		var e := InputEventMouseButton.new()
		e.button_index = which
		e.position = at
		e.global_position = at
		e.pressed = down
		e.double_click = double and down
		e.button_mask = (1 << (which - 1)) if down else 0
		root_().push_input(e)
		await ticks(2)

func press(c: Control, double := false, which := MOUSE_BUTTON_LEFT) -> void:
	await click(rect(c).get_center(), double, which)

func key(k: Key, ctrl := false) -> void:
	for down in [true, false]:
		var e := InputEventKey.new()
		e.keycode = k
		e.physical_keycode = k
		e.ctrl_pressed = ctrl
		e.pressed = down
		root_().push_input(e)
		await ticks(2)

func type(text: String) -> void:
	for ch in text:
		for down in [true, false]:
			var e := InputEventKey.new()
			e.unicode = ch.unicode_at(0)
			e.keycode = OS.find_keycode_from_string(ch.to_upper())
			e.pressed = down
			root_().push_input(e)
		await ticks(1)

func tree_item(t: Tree, text: String, at: TreeItem = null) -> TreeItem:
	if at == null:
		at = t.get_root()
	if at == null:
		return null
	for c in t.columns:
		if at.get_text(c) == text:
			return at
	for k in at.get_children():
		var f := tree_item(t, text, k)
		if f != null:
			return f
	return null

func item_rect(t: Tree, i: TreeItem, col := 0) -> Rect2:
	var r := t.get_item_area_rect(i, col)
	return Rect2(rect(t).position + r.position - t.get_scroll() , r.size)

func menu(name_: String, item: String) -> void:
	for m in all("PopupMenu"):
		for i in m.item_count:
			if m.get_item_text(i) == item:
				m.id_pressed.emit(m.get_item_id(i))
				return
	print("NO ITEM ", item)

func windows() -> void:
	for w in all("Window"):
		if w.visible and w != root_():
			print("WIN ", w.get_class(), " '", w.title, "' ", w.position, w.size, " ", w.name)

func files() -> Tree:
	for t in all("Tree", EditorInterface.get_file_system_dock()):
		if t.is_visible_in_tree():
			return t
	return null

func scene_tree() -> Tree:
	for t in all("Tree"):
		if t.is_visible_in_tree() and "SceneTreeEditor" in str(t.get_path()) and t.get_window() == root_():
			return t
	return null

func inspector_rows(names: Array) -> void:
	var n := 1
	for p in names:
		for e in all("EditorProperty", EditorInterface.get_inspector()):
			if str(e.get_edited_property()) == p and e.is_visible_in_tree():
				mark(rect(e), n)
				n += 1
				break

func wait(s: float) -> void:
	await get_tree().create_timer(s).timeout

func main() -> Node:
	return EditorInterface.get_edited_scene_root()

func select(n: Node) -> void:
	EditorInterface.get_selection().clear()
	EditorInterface.get_selection().add_node(n)
	EditorInterface.edit_node(n)
	await ticks(15)

func node_item(n: Node) -> Rect2:
	var t := scene_tree()
	var i := tree_item(t, n.name)
	t.scroll_to_item(i)
	await ticks(4)
	return item_rect(t, i)

## Opens the window Create New Node for a child of `parent` and types into it, as a person would.
func ask_for(parent: Node, type_: String) -> Window:
	await select(parent)
	var add: Array = all("Button").filter(func(b: Button) -> bool: return b.is_visible_in_tree() and b.tooltip_text.begins_with("Add/Create a New Node"))
	await press(add[0])
	await ticks(20)
	for w in all("Window"):
		if w.visible and w.get_class() == "CreateDialog":
			for l in all("LineEdit", w):
				if l.is_visible_in_tree():
					l.text = type_
					l.text_changed.emit(type_)
					break
			await ticks(20)
			return w
	print("SAY no dialog for ", type_)
	return null

func create(parent: Node, type_: String, name_: String) -> Node:
	var before := parent.get_children()
	var w := await ask_for(parent, type_)
	await press(button("Create", w))
	await ticks(20)
	for c in parent.get_children():
		if not c in before and c.owner != null:
			c.name = name_
			await ticks(5)
			return c
	print("SAY not created: ", type_)
	return null

func section(title: String) -> void:
	for s in all("EditorInspectorSection", EditorInterface.get_inspector()):
		if s.is_visible_in_tree():
			for p in ["label"]:
				if s.get(p) != null:
					print("SAY sec ", s.get(p))

func to_row(name_: String) -> Rect2:
	for e in all("EditorProperty", EditorInterface.get_inspector()):
		if str(e.get_edited_property()) == name_ and e.is_visible_in_tree():
			EditorInterface.get_inspector().ensure_control_visible(e)
			await ticks(5)
			return rect(e)
	print("SAY no row ", name_)
	return Rect2()

func red() -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.7, 0.1, 0.1)
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m

func view() -> SubViewport:
	return EditorInterface.get_editor_viewport_3d(0)

func on_screen(p: Vector3) -> Vector2:
	return rect(view().get_parent()).position + view().get_camera_3d().unproject_position(p)

func wheel(n: int, at: Vector2) -> void:
	for i in absi(n):
		for down in [true, false]:
			var e := InputEventMouseButton.new()
			e.button_index = MOUSE_BUTTON_WHEEL_UP if n > 0 else MOUSE_BUTTON_WHEEL_DOWN
			e.position = at
			e.global_position = at
			e.factor = 1.0
			e.pressed = down
			root_().push_input(e)
		await ticks(2)

func panel(name_: String, open: bool) -> void:
	var b := button(name_)
	if b != null and b.button_pressed != open:
		await press(b)
		await ticks(10)

func rows() -> void:
	for e in all("EditorProperty", EditorInterface.get_inspector()):
		if e.is_visible_in_tree():
			print("SAY row ", e.get_edited_property(), " ", rect(e))

## Opens a section of the Inspector by a click on its title.
func open_section(title: String) -> void:
	for s in all("EditorInspectorSection", EditorInterface.get_inspector()):
		if s.is_visible_in_tree() and s.tooltip_text == title and s.size.y < 40:
			EditorInterface.get_inspector().ensure_control_visible(s)
			await ticks(5)
			await click(rect(s).position + Vector2(60, 14))
			await ticks(10)
			return
	print("SAY no section ", title)

func sections() -> void:
	print("SAY sections ", all("EditorInspectorSection", EditorInterface.get_inspector()).filter(func(c: Control) -> bool: return c.is_visible_in_tree()).map(func(s: Control) -> String: return s.tooltip_text))

func top(name_: String) -> void:
	for e in all("EditorProperty", EditorInterface.get_inspector()):
		if str(e.get_edited_property()) == name_ and e.is_visible_in_tree():
			EditorInterface.get_inspector().scroll_vertical += int(rect(e).position.y - rect(EditorInterface.get_inspector()).position.y) - 40
	await ticks(8)

func mark_rows(names: Array, from := 1) -> void:
	for k in names.size():
		for e in all("EditorProperty", EditorInterface.get_inspector()):
			if str(e.get_edited_property()) == names[k] and e.is_visible_in_tree():
				mark(rect(e), from + k)

func look_at_node(n: Node, zoom: int) -> void:
	await click(Vector2(420, 760))
	await select(n)
	await key(KEY_F)
	await ticks(40)
	await wheel(zoom, Vector2(750, 500))
	await ticks(40)

## More room for the scene tree, less for the files.
func tall_tree(by: int) -> void:
	var n: Node = scene_tree()
	while n != null and not (n is SplitContainer and (n is VSplitContainer or n.vertical)):
		n = n.get_parent()
	if n != null:
		n.split_offset = by
		print("SAY split ", n.get_class(), " ", n.split_offset)
	await ticks(10)

func open_row(name_: String) -> void:
	for e in all("EditorProperty", EditorInterface.get_inspector()):
		if str(e.get_edited_property()) == name_ and e.is_visible_in_tree():
			await click(rect(e).position + Vector2(rect(e).size.x * 0.75, 18))
			await ticks(15)
			return
