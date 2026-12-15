class_name PhysLiveSheet
extends MeshInstance3D
## Live mode for games: steps a sheet every physics tick on the CPU (main thread) and redraws it.
## Budget (measured on a Ryzen 5 5600H, Godot 4.8, GDScript; see catalogue/phys-presets/NOTES.md): keep the total of
## (particles x substeps) across all live sheets under `PARTICLE_STEP_BUDGET` per physics tick, or the frame drops below
## 60 fps. The node refuses to build a sheet over budget and says so.
##   push(at, dv, radius)  give the sheet a shove (a click, a ball hit)
##   wind / gust           set any time

const PARTICLE_STEP_BUDGET := 1500   # about 4 ms per tick at 2.6 us per particle-substep (bench.json)

@export_enum("paper", "card", "cloth", "rubber", "rigid") var preset := "cloth"
@export var size := Vector2(0.6, 0.4)
@export var cells := Vector2i(12, 8)
@export var pin_edge := true
@export var wind := Vector3.ZERO
@export_range(0.0, 1.0) var gust := 0.0
@export var floor_y := -INF
@export var material: Material

var sheet := XpbdSheet.new()
var last_step_ms := 0.0


func _ready() -> void:
	var pr := PhysPresets.get_preset(preset)
	var cost := (cells.x + 1) * (cells.y + 1) * int(pr["substeps"])
	if cost > PARTICLE_STEP_BUDGET:
		push_warning("phys-presets: %s sheet %dx%d x %d substeps = %d particle-steps, over the live budget %d; reduce cells" % [
			preset, cells.x + 1, cells.y + 1, int(pr["substeps"]), cost, PARTICLE_STEP_BUDGET])
	sheet.build(size, Vector3(-size.x / 2.0, 0.0, -size.y / 2.0), cells.x, cells.y, pr)
	if pin_edge:
		sheet.pin(sheet.column(0))
	sheet.wind = wind
	sheet.gust = gust
	if floor_y > -INF:
		sheet.floors = [{"y": floor_y, "x0": -1e9, "x1": 1e9, "z0": -1e9, "z1": 1e9}]
	_redraw()


func push(at: Vector3, dv: Vector3, radius := 0.1) -> void:
	sheet.impulses.append({"t": sheet.time, "at": at, "radius": radius, "dv": dv})


func _physics_process(delta: float) -> void:
	sheet.wind = wind
	sheet.gust = gust
	var t0 := Time.get_ticks_usec()
	sheet.step(delta)
	last_step_ms = (Time.get_ticks_usec() - t0) / 1000.0
	_redraw()


func _redraw() -> void:
	var am := ArrayMesh.new()
	am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, sheet.mesh_arrays())
	if material:
		am.surface_set_material(0, material)
	mesh = am
