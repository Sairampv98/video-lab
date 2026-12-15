@tool
class_name PhysCache
extends Resource
## A baked simulation: the sheet's vertex positions for every frame from `start_frame`, plus its fixed topology.
## Saved as a binary .res next to the shot. Frame f of the shot shows positions[f - start_frame], clamped at both ends,
## so playback is exact under Movie Maker (no simulation at render time).

@export var preset := ""
@export var fps := 24
@export var start_frame := 0
@export var uv := PackedVector2Array()
@export var indices := PackedInt32Array()
@export var frames: Array[PackedVector3Array] = []
@export var nx := 0
@export var nz := 0
@export var bake_ms := 0.0
@export var final_hash := ""


func frame_positions(f: int) -> PackedVector3Array:
	if frames.is_empty():
		return PackedVector3Array()
	return frames[clampi(f - start_frame, 0, frames.size() - 1)]
