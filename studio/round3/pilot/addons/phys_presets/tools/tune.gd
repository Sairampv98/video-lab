extends SceneTree
## Quick headless check of every preset: a 0.20 x 0.26 m sheet clamped along one short edge, 3 s at 24 fps.
## Prints how far the free edge droops (degrees below horizontal), the cost per frame and a state hash (run twice
## to see determinism).  godot --headless --path PROJECT --script res://addons/phys_presets/tools/tune.gd

func _initialize() -> void:
	for name in PhysPresets.ALL.keys():
		var hashes := []
		var ms := 0.0
		var droop := 0.0
		for run in 2:
			var s := XpbdSheet.new()
			s.build(Vector2(0.20, 0.26), Vector3.ZERO, 12, 10, PhysPresets.get_preset(name))
			s.pin(s.column(0)); s.pin(s.column(1))   # clamped edge (one pinned column would be a hinge)
			var t0 := Time.get_ticks_usec()
			for f in 72:
				s.step(1.0 / 24.0)
			ms = (Time.get_ticks_usec() - t0) / 1000.0 / 72.0
			var tip := Vector3.ZERO
			for k in s.nz:
				tip += s.x[k * s.nx + s.nx - 1]
			tip /= s.nz
			droop = rad_to_deg(atan2(-tip.y, tip.x))
			hashes.append(s.state_hash())
		print("%-7s droop %6.1f deg  %5.2f ms/frame (%d particles x %d substeps)  deterministic %s" % [
			name, droop, ms, 143, int(PhysPresets.get_preset(name)["substeps"]), str(hashes[0] == hashes[1])])
	quit()
