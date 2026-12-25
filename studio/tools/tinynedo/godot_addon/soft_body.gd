@tool
class_name FastSoftBody3D
extends SoftBody3D
## A SoftBody3D with everything it has, simulated on the GPU, and a few options more. Change the type of a SoftBody3D to this
## and back as you like. Without a GPU that can do it, it is an ordinary SoftBody3D.
##
## You need this node only for the options below, or to call apply_impulse() and the like: the plugin already runs plain
## SoftBody3D nodes on the GPU.

const Takeover := preload("fast/takeover.gd")

## Auto: the GPU, or Godot's physics where that is not possible.
@export_enum("Auto", "Godot") var solver := 0:
	set(v):
		solver = v
		if is_inside_tree() and not Engine.is_editor_hint():
			_choose()
@export_group("GPU only")
## 0: as FastQuality and the project settings say. Otherwise this node's own, 0.1 to 2, see FastQuality.
@export_range(0.0, 2.0, 0.05) var quality := 0.0
## The cloth cannot go through itself. Costs more.
@export var self_collision := false
## Half the distance two layers keep, in metres. 0 chooses it by the mesh.
@export_range(0.0, 0.1, 0.001, "or_greater") var thickness := 0.0
@export_range(0.0, 1.0, 0.01) var friction := 0.5
@export var gravity_scale := 1.0
## Of what it is made of, in kg/m³: what is lighter than the liquid it is in floats. Cotton 1500, wool 1300, cork 200. How heavy
## it is, `total_mass` says. A hollow body with `pressure_coefficient` floats by its volume instead.
@export_range(1.0, 10000.0, 1.0, "or_greater") var density := 1500.0
## Pieces of different weight in one mesh: where the green of the vertex colour is 1, the cloth is this many times as heavy as
## where it is 0, for the same area. `total_mass` stays the weight of all of it together.
@export_range(1.0, 7.0, 0.1, "or_greater") var heaviest := 1.0
## How much water it takes up, in parts of its own weight. It hangs heavier until it is dry.
@export_range(0.0, 5.0, 0.01, "or_greater") var soak := 1.5
@export_range(0.1, 120.0, 0.1, "or_greater") var dry_seconds := 20.0
## How much more it rubs on the body when it is soaked: 0 is as dry, 1 twice as much.
@export_range(0.0, 5.0, 0.01, "or_greater") var wet_cling := 1.0
## How much darker it is where it is wet. It turns light again as it dries, from the top down. 0: it does not show.
@export_range(0.0, 1.0, 0.01) var wet_darker := 0.45
## How easily it folds: 0 is cardboard, 0.02 cotton, 1 silk.
@export_range(0.0, 1.0, 0.001, "or_greater") var bend_give := 0.02
## Clothes on a skeleton: how far a point may go from where the skin takes it, times the red of its vertex colour. 0: anywhere.
@export_range(0.0, 2.0, 0.01, "or_greater") var max_distance := 0.0
## Clothes on a skeleton: seconds the body takes, unseen, from its rest pose into the pose it starts in. 0 starts in that pose,
## which costs less but may leave a hand stuck in a skirt.
@export_range(0.0, 2.0, 0.05) var settle := 0.4
## Clothes on a skeleton: the hardest their pinned points may pull at them, in m/s² (gravity is 9.8). Whatever the body speeds up beyond
## that, the whole garment gets too. For animations that drop or throw a body faster than cloth can fall: a cape then does not flip
## over the head. 0: no limit.
@export_range(0.0, 50.0, 0.1, "or_greater") var pull_limit := 0.0
## Meshes it lies on, with or without a skeleton. Empty: for clothes, all other meshes of their skeleton.
@export_node_path("MeshInstance3D") var body_meshes: Array[NodePath] = []
## How fast the air goes, in m/s, besides the wind of Area3D nodes.
@export var wind := Vector3.ZERO
## How uneven that wind is: 0 blows always the same, 1 comes in hard gusts.
@export_range(0.0, 1.0, 0.01) var gusts := 0.0
## How much the air holds it back.
@export_range(0.0, 5.0, 0.01, "or_greater") var air_drag := 0.0


func _enter_tree() -> void:                    # also when it comes back
	if not Engine.is_editor_hint():
		_choose.call_deferred()


func _choose() -> void:
	if not is_inside_tree():
		return
	var d := Takeover.driver(self)
	if d == null and Takeover.wanted(self):
		Takeover.take(self)
	elif solver == 1 and d != null:
		d.give_back()


## True while the GPU does it.
func on_gpu() -> bool:
	return Takeover.driver(self) != null


func _soft() -> RefCounted:
	var d := Takeover.driver(self)
	return d.soft if d != null else null


# With names of their own: a call from in here to apply_impulse() would go to Godot's own method, not to the one below.
func _hit(s: RefCounted, point_index: int, impulse: Vector3) -> void:
	var i: int = s.topo.of[point_index]
	s.kicks[i] = s.kicks.get(i, Vector3.ZERO) + impulse


func _hit_all(s: RefCounted, impulse: Vector3) -> void:
	s.kick += impulse / total_mass


@warning_ignore_start("native_method_override")

func get_point_transform(point_index: int) -> Vector3:
	var s := _soft()
	if s == null:
		return PhysicsServer3D.soft_body_get_point_global_position(get_physics_rid(), point_index)
	s.watch = true
	var i: int = s.topo.of[point_index]
	return s.now[i] if i < s.now.size() else s.points[i]


func apply_impulse(point_index: int, impulse: Vector3) -> void:
	var s := _soft()
	if s == null:
		PhysicsServer3D.soft_body_apply_point_impulse(get_physics_rid(), point_index, impulse)
		return
	_hit(s, point_index, impulse)


func apply_force(point_index: int, force: Vector3) -> void:
	if _soft() == null:
		PhysicsServer3D.soft_body_apply_point_force(get_physics_rid(), point_index, force)
	else:
		_hit(_soft(), point_index, force * get_physics_process_delta_time())


func apply_central_impulse(impulse: Vector3) -> void:
	var s := _soft()
	if s == null:
		PhysicsServer3D.soft_body_apply_central_impulse(get_physics_rid(), impulse)
	else:
		_hit_all(s, impulse)


func apply_central_force(force: Vector3) -> void:
	if _soft() == null:
		PhysicsServer3D.soft_body_apply_central_force(get_physics_rid(), force)
	else:
		_hit_all(_soft(), force * get_physics_process_delta_time())
