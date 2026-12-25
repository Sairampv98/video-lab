class_name FastRecording
extends Resource
## What FastReplay3D has recorded. A `.res` file; it goes into an exported game like any other resource that a scene uses.

@export var rate := 30.0                       # pictures in a second
@export var count := 0                         # pictures
@export var tracks: Array[Dictionary] = []     # one for each thing: see replay.gd


func seconds() -> float:
	return count / rate


## What it takes in memory and, about, in the file.
func bytes() -> int:
	var sum := 0
	for t in tracks:
		for d: PackedByteArray in t.data:
			sum += d.size()
		sum += t.at.size() * 4 + t.get("fine", PackedByteArray()).size()
	return sum
