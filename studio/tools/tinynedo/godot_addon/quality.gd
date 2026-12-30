class_name FastQuality
extends RefCounted
## How much the plugin computes and draws, for all its nodes at once: 1 is what the nodes say, 0.25 is for a weak GPU or none, 2
## for a strong one. Project Settings > Tinynedo > Quality sets it; a game's own options menu sets `FastQuality.value`. A node
## whose own `quality` is not 0 goes by that instead.
##
## Cloth, skin and hair follow at once (hair grows anew), fire and water when they start the next time.

const SETTING := "tinynedo/quality"
const AUTOMATIC := "tinynedo/quality_automatic"
const LOWEST := 0.1
const HIGHEST := 2.0
const STEP := 1.4142                           # automatic goes up and down by this

## 0.1 to 2. 0: what the project settings say, which may differ for each platform.
static var value := 0.0
## True: up and down by itself, between the lowest and `value`, or what the project settings say. Never while a film is written.
static var automatic := false

## Above 0: automatic stays where it is. A recording holds it, because hair would grow anew in the middle.
static var held := 0

static var _found := 1.0                       # by automatic: a part of the one that is set
static var _busy := 0.0                        # seconds that it was too slow, or below 0 that there was room
static var _wait := 0.0
static var _roof := 1.0                        # what was too much a while ago
static var _roof_for := 0.0
static var _frame := -1
static var _sum := 0.0                         # ms of all solvers in this frame


## FSR from half size (cloud batch 63), for games and previews: Godot draws the 3D picture at half the width and the height and
## scales it up with FSR 1, about a third of the work. Fire then marches every pixel on its own (FastFire3D.shares). A film is
## always written at full size, so with --write-movie this does nothing. Off: full size, as before.
static func half_size(where: Viewport, on := true) -> void:
	on = on and not OS.has_feature("movie")
	where.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR if on else Viewport.SCALING_3D_MODE_BILINEAR
	where.scaling_3d_scale = 0.5 if on else 1.0


## What a node goes by. `own` is its own `quality`.
static func now(own := 0.0) -> float:
	if own > 0.0:
		return clampf(own, LOWEST, HIGHEST)
	var set_ := value if value > 0.0 else float(ProjectSettings.get_setting_with_override(SETTING) if ProjectSettings.has_setting(SETTING) else 1.0)
	return clampf(set_ * (_found if is_automatic() else 1.0), LOWEST, HIGHEST)


static func is_automatic() -> bool:
	return (automatic or ProjectSettings.has_setting(AUTOMATIC) and ProjectSettings.get_setting_with_override(AUTOMATIC)) and not OS.has_feature("movie")


## Small steps in a tick: in proportion, but not fewer than hold together, unless the node asks for fewer.
static func steps(set_: int, q: float, least: int, most: int) -> int:
	return clampi(roundi(set_ * q), mini(set_, least), maxi(set_, most))


## Cells along an edge of a box of gas or water. The work goes with a little more than their cube.
static func cells(set_: int, q: float) -> int:
	return maxi(roundi(set_ * pow(q, 0.3)), mini(set_, 16))


## Steps of a ray that is drawn through gas or water.
static func rays(set_: int, q: float) -> int:
	return maxi(roundi(set_ * sqrt(q)), mini(set_, 12))


## Whoever computes says so once a frame: how long the GPU took for it, in ms. What is drawn is added here.
static func report(node: Node, ms: float) -> void:
	var frame := Engine.get_process_frames()
	if frame != _frame and node.is_inside_tree():
		var seen := node.get_viewport().get_viewport_rid()
		RenderingServer.viewport_set_measure_render_time(seen, true)
		watch(_sum + RenderingServer.viewport_get_measured_render_time_gpu(seen), node.get_process_delta_time())
		_frame = frame
		_sum = 0.0
	_sum += ms


## Goes up or down, given what the GPU did for one frame, in ms. True: it has changed.
static func watch(used_ms: float, dt: float) -> bool:
	if not is_automatic():
		var had := _found
		_found = 1.0
		return had != 1.0
	if held > 0:
		_busy = 0.0
		return false
	var fps := float(Engine.max_fps) if Engine.max_fps > 0 else DisplayServer.screen_get_refresh_rate()
	var share := used_ms * (fps if fps > 0.0 else 60.0) / 1000.0
	_roof_for -= dt
	_wait -= dt
	if _wait > 0.0:                            # what has just been made anew says nothing
		_busy = 0.0
	elif share > 0.9:
		_busy = maxf(_busy, 0.0) + dt
	elif share < 0.45:
		_busy = minf(_busy, 0.0) - dt
	else:
		_busy = 0.0
	var to := _found
	if _busy > 1.0:
		_roof = _found
		_roof_for = 60.0
		to = _found / STEP
	elif _busy < -4.0 and _found < 1.0 and (_roof_for <= 0.0 or _found * STEP < _roof * 0.99):
		to = minf(_found * STEP, 1.0)
	to = maxf(to, LOWEST)
	if is_equal_approx(to, _found):
		return false
	_found = to
	_busy = 0.0
	_wait = 1.0
	return true
