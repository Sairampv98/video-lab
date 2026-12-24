@tool
class_name FluidArea3D
extends Area3D
## A body of water, or of any other liquid or gas, for soft bodies, clothes, hair and fur on the GPU. Give it CollisionShape3D
## children with a box, sphere, capsule or cylinder. Things in it are lifted by its density, carried by its flow, slowed by
## both, and come out of a liquid wet. The fluid itself does not move: no waves, no splashes. Rigid bodies do not notice it.

## In kg/m³: water 1000, sea water 1025, oil 900, honey 1400, air 1.2, thin air high up 0.4.
@export_range(0.0, 3000.0, 0.1, "or_greater") var density := 1000.0
## Where it flows, in m/s, in the coordinates of this node.
@export var flow := Vector3.ZERO
## How much more it holds back than its density alone does. Honey: 20.
@export_range(0.0, 50.0, 0.01, "or_greater") var drag := 1.0


func _enter_tree() -> void:
	add_to_group("tinynedo_fluids")
