extends "res://side.gd"
## Every switch of the README, on a plain and on a FastSoftBody3D.
func _go() -> void:
	ProjectSettings.set_setting("tinynedo/soft_bodies_on_gpu", OS.get_cmdline_user_args()[0] == "on")
	root.add_child(Take.new())
	var all := {}
	for k in ["plain", "fast", "plain_meta", "fast_meta", "fast_godot"]:
		var b: SoftBody3D = load("res://addons/godot_tinynedo/soft_body.gd").new() if k.begins_with("fast") else SoftBody3D.new()
		b.mesh = PlaneMesh.new()
		if k.ends_with("meta"):
			b.set_meta("godot_physics", true)
		if k == "fast_godot":
			b.set("solver", 1)
		root.add_child(b)
		all[k] = b
	for i in 10:
		await physics_frame
	var said := {}
	for k in all:
		said[k] = Take.driver(all[k]) != null
	print("SWITCHES project ", OS.get_cmdline_user_args()[0], " ", said)
	quit()
