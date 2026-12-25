extends Node3D
## Plays a shot built by previz2godot deterministically. On every drawn frame it:
##   1. seeks ShotAnimation to frame / fps (objects, camera, clip requests),
##   2. advances every AnimationTree below it by exactly 1 / fps (their process mode is manual),
##   3. sets `shot_time` on every node in the group "shot_time" (baked simulations, phys-presets players),
##   4. emits shot_event(name, t) for spec events that fall inside the step.
## So under Movie Maker (--write-movie with --fixed-fps) movie frame n is shot frame (from + n), on any machine.
## User arguments (after --): --from N  start at frame N (characters and simulations are pre-rolled up to it)
##                            --to N    quit after frame N (Movie Maker's --quit-after is the exact guard)
##                            --hold    keep running after the last frame (editor previews)
##                            --warm    draw one frame more first, which render.py throws away: the first frame a renderer
##                                      draws can lack what later frames build on (volumetric fog is not yet lit by the sun's
##                                      shadows), so without it a frame drawn first looks different from the same frame drawn
##                                      later. It is the frame before --from (frame 0 drawn twice when --from is 0).
##                            --sub N   draw N sub-frames for every frame, for motion blur (render.py averages them): sub-frame
##                                      k of frame f shows f / fps + shutter * ((k + 0.5) / N - 0.5) / fps, so the N are spread
##                                      over --shutter (default 0.5) of a frame, centred on the frame's own time
##                            --twos    characters on twos (also the shot's meta `on_twos`, from the script): the clips
##                                      (AnimationTrees) and posed skeletons step by two frames at a time and hold in between,
##                                      as drawn animation does at 12 drawings a second; the camera, the objects' paths,
##                                      faces, rain and effects still move on every frame

signal shot_event(name: String, t: float)

@export var fps := 24
@export var frames := 0
@export var shot_name := ""

var frame := 0
var _player: AnimationPlayer
var _trees: Array[Node] = []
var _skeletons: Array = []
var _events: Array = []
var _last_t := -1.0
var _to := -1
var _hold := false
var _sub := 1
var _shutter := 0.5
var _warm := false
var _twos := false


func _ready() -> void:
	var a := {}
	var raw := OS.get_cmdline_user_args()
	var i := 0
	while i < raw.size():
		var k := raw[i].trim_prefix("--")
		if i + 1 < raw.size() and not raw[i + 1].begins_with("--"):
			a[k] = raw[i + 1]
			i += 2
		else:
			a[k] = "1"
			i += 1
	_hold = a.has("hold") or Engine.is_editor_hint()
	_player = get_node("ShotAnimation")
	_player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	_player.play(shot_name)
	_player.pause()
	_trees = find_children("*", "AnimationTree", true, false)
	for t in _trees:
		(t as AnimationTree).callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	# skeletons with modifiers (IK, hand rigs, look-at) are advanced by hand, right after their pose is set
	for sk in find_children("*", "Skeleton3D", true, false):
		if not sk.find_children("*", "SkeletonModifier3D", false, false).is_empty():
			sk.modifier_callback_mode_process = Skeleton3D.MODIFIER_CALLBACK_MODE_PROCESS_MANUAL
			_skeletons.append(sk)
	_events = get_meta("events", [])
	var look := get_node_or_null("/root/ShotLook")
	if look != null:
		look.apply(self)
	var colours := "res://addons/previz2godot/vertex_colour.gd"
	if ResourceLoader.exists(colours):
		load(colours).fix(self)
	_sub = maxi(1, int(a.get("sub", "1")))
	_shutter = clampf(float(a.get("shutter", "0.5")), 0.0, 1.0)
	_twos = a.has("twos") or bool(get_meta("on_twos", false))
	var start := int(a.get("from", "0")) * _sub
	_to = (int(a.get("to", str(frames - 1))) + 1) * _sub - 1
	if a.has("warm"):
		if start > 0:
			start -= 1            # the frame before is drawn first and thrown away
		else:
			_warm = true          # frame 0 is drawn twice; applying it again moves nothing (its step is 0)
	frame = 0
	while frame < start:          # pre-roll: characters and simulations carry state from frame to frame
		apply_frame(frame, false)
		frame += 1


func _process(_delta: float) -> void:
	if frame > _to and _hold:
		return
	if _warm:
		_warm = false
		apply_frame(0, false)
		return
	apply_frame(mini(frame, frames * _sub - 1), true)
	if frame >= _to and not _hold:
		get_tree().quit()          # takes effect after this frame is drawn and written
	frame += 1


## the time the characters' clips show at time t: on twos, the start of the pair of frames t falls in
func clip_time(t: float) -> float:
	if not _twos:
		return t
	return floorf(t * float(fps) / 2.0 + 1e-6) * 2.0 / float(fps)


## the time that drawn frame (or sub-frame) j shows
func time_of(j: int) -> float:
	if _sub == 1:
		return float(j) / float(fps)
	var f := j / _sub
	var k := j % _sub
	return maxf(0.0, (float(f) + _shutter * ((float(k) + 0.5) / float(_sub) - 0.5)) / float(fps))


func apply_frame(f: int, emit := true) -> void:
	var t := time_of(f)
	_player.seek(t, true)
	var dt := 0.0 if f == 0 else maxf(0.0, clip_time(t) - clip_time(time_of(f - 1)))
	for tr in _trees:
		(tr as AnimationTree).advance(dt)
	for n in get_tree().get_nodes_in_group("shot_follow"):
		n.update_now()
	for sk in _skeletons:
		(sk as Skeleton3D).advance(dt)
	for n in get_tree().get_nodes_in_group("shot_time"):
		n.set("shot_time", t)
	if emit:
		for e in _events:
			if float(e["t"]) > _last_t and float(e["t"]) <= t:
				shot_event.emit(String(e["name"]), float(e["t"]))
	_last_t = t
