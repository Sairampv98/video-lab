---
title: Paper, cloth, rubber and rigid sheets in Godot with phys-presets (XPBD)
summary: Our own GDScript plugin. One XPBD solver with material presets and forces, used two ways - baked into a cache that Movie Maker replays frame-exactly (the page flips in e01-01), or live on the CPU in a game within a stated particle budget. Compared with SoftBody3D, Jolt and GPUParticles3D.
tool: round3/pilot/addons/phys_presets (our GDScript code) in Godot 4.8
group: 3D simulation (prototype)
licence: Our code (written for the studio; the tinyNeDO idea was a reference only, none of its code is used)
verdict: Good for videos (bake mode, deterministic, cheap). For games, keep live sheets under about 1,500 particle-steps a frame (about 4 ms); use Jolt's SoftBody3D for anything bigger.
hero: guide/img/flip_sheet.png
repo: (local) C:/Users/user/work/video-lab/studio/round3/pilot/addons/phys_presets
---

## What it is

phys-presets simulates thin sheets (a page, a cloth, a rubber mat, a card or a rigid plate) as a grid of particles.
Pick a **preset**, add **forces** (gravity, wind with gusts, a push), and either:

* **bake** it: the shot's animation drives the sheet, every frame's particle positions go into a `PhysCache`
  resource, and a `PhysCachePlayer` mesh replays them from `shot_time`. Movie Maker with `--fixed-fps` then gives the
  same frames on every run; or
* run it **live** in a game with `PhysLiveSheet`, which reports its own step time and keeps to a budget.

## How it works from first principles

XPBD (extended position-based dynamics) moves each particle by its velocity, then pulls the particles back until the
constraints hold: edges keep their length (stretch and shear), neighbouring triangles resist folding (bending), held
points follow their handles. Each constraint has a **compliance** (0 = stiff as paper's fibres, larger = stretchy).
"Small steps" (Macklin 2019) means many short substeps with one pass each, which is stiffer and more stable than
few long steps with many passes.

Presets are numbers for: stretch, shear and bend compliance, density, air drag (normal and tangential), damping,
friction, restitution, shape matching (pull toward the rest shape, for card and rigid) and substeps:

| Preset | Bend | Density kg/m² | Air drag | Shape match | Substeps | Droop at 25 cm (clamped edge) |
|---|---|---|---|---|---|---|
| paper | 0.08 | 0.045 | 0.45 | 0 | 10 | 69° |
| card | 0.0005 | 0.35 | 0.4 | 0.008 | 12 | 25° |
| cloth | 20 | 0.15 | 0.3 | 0 | 8 | 82° |
| rubber | 0.05 | 1.2 | 0.3 | 0 | 10 | 61° (bounces, restitution 0.55) |
| rigid | 0 | 2.0 | 0.3 | 1.0 | 6 | 0° |

No threads and no random numbers are used, so a run is a pure function of its inputs: the same scene gives the same
final hash (`state_hash`, SHA-256 of all positions) in any process.

## Install

Copy `addons/phys_presets/` into a Godot 4.8 project and run `godot --headless --import` once so the class names
(`XpbdSheet`, `PhysPresets`, `PhysCache`, `PhysCachePlayer`, `PhysLiveSheet`) are known. No plugin needs enabling.

## Steps

### 1. Mark what should simulate

In the shot spec, give the object a meta: `"meta": {"sim": "paper"}`. previz2godot stores it on the node.

### 2. Bake

```bash
"$GODOT" --headless --path round3/pilot --script res://addons/phys_presets/tools/bake_shot.gd -- --scene res://shots/e01-01.tscn          # default --cells 12x10 = 13x11 particles
```

For each marked node the baker finds the frames where its animation moves it, builds a sheet the size of its model,
pins the column at the pivot (the spine), drags the far corner along the animated path with a soft handle, lets go
at 70% of the move so the page settles by itself on the floors at the start and end poses, and saves
`shots/sim/<id>__<node>.res`. Extra meta on the node can add `wind`, `gust`, timed `impulses` and `cells`. It adds a `<node>_Sim` player beside the node and hides the rigid page.

![Six pages flipping: curl, flutter, landing flat](guide/img/flip_sheet.png)

### 3. Render as usual

`render.py` (previz2godot) renders the scene; the driver sets `shot_time` on every player each frame.

### 4. Let a hand take the sheet (optional)

A page can follow a character's hand instead of its own track. Give the page the meta `"grab_with": "Pinch_R"` (a
node that moves with the hand, such as a `BoneAttachment3D` point made by the shot spec's `attach`), `"grab_t":
[grab, release]` in seconds, and `"grab_marker": "page_01"`. Bake with the markers file exported from Blender:

```
godot --headless --path round3/pilot --script res://addons/phys_presets/tools/bake_shot.gd -- \
    --scene res://shots/e01-01-hands.tscn --markers res://shots/e01-01-hands.markers.json
```

The bake first plays the shot once to record the hand, then pulls the page's far edge with the hand between
`grab_page_01` and `release_page_01`. If the hand is more than 30 mm from the edge at the grab, the page keeps its own
track and the bake says so. A rigid part such as a cover takes `"hinge_follow": "Pinch_R"` instead: between its grab
and release it turns about its hinge so that its edge stays at the hand, then eases back onto its track in 0.25 s.
Rebuild the scene before baking again (the hinge follow rewrites the cover's keys). The guide "Hand rigging and
animation by hand" shows the whole loop.

### 5. Live mode in a game

```gdscript
var sheet := PhysLiveSheet.new()
sheet.preset = "cloth"; sheet.size = Vector2(0.6, 0.4); sheet.cells = Vector2i(12, 8)
sheet.wind = Vector3(1.5, 0, 0); sheet.gust = 0.5
add_child(sheet)
sheet.push(Vector3(0.3, 0, 0), Vector3(0, 2, 0), 0.1)   # an impulse: where, velocity change, radius
print(sheet.last_step_ms)
```

`PARTICLE_STEP_BUDGET = 1500` (particles x substeps per physics tick, about 4 ms in GDScript on this laptop). A
sheet over the budget is refused with a warning that names its cost; lower `cells` to fit.

## Result

![Our XPBD sheet beside Jolt SoftBody3D, rigid bodies and GPU particles](guide/img/look_compare.png)

![Cost per frame on this laptop](guide/img/term_bench.png)

## Measured here

Laptop: Ryzen 5 5600H, AMD iGPU, Godot 4.8, 60 physics ticks a second for the engines; cost = wall time per frame
minus an empty scene. All rows were deterministic across two separate processes (same final hash).

| Case | Points | ms per frame |
|---|---|---|
| XPBD cloth (GDScript) | 81 / 169 / 289 / 625 / 1,089 | 1.7 / 3.6 / 6.5 / 14.1 / 24.6 |
| XPBD paper (GDScript) | 169 / 289 / 625 / 1,089 | 4.6 / 8.2 / 17.3 / 31.2 |
| XPBD rubber / rigid / card (GDScript) | 169 | 4.8 / 3.1 / 6.5 |
| SoftBody3D, Jolt | 169 / 625 | 0.17 / 0.28 |
| SoftBody3D, Godot Physics | 169 / 625 | 0.08 / 0.35 |
| RigidBody3D boxes, Jolt | 64 / 256 | 0.19 / 0.50 |
| RigidBody3D boxes, Godot Physics | 64 / 256 | 1.8 / 8.4 |
| GPUParticles3D (4,000) | 4,000 | +0.4 GPU (frames identical across runs with a fixed seed) |

GDScript XPBD costs about 2.6 microseconds per particle-substep. e01-01's bake: 6 pages of 13x11 particles, about
0.22 s a page (4.3 ms a frame); `Book_Page_01` final hash `008027c549922cd1` in three separate runs.

## What went wrong

* Skipping-one-particle bending was too weak for paper; triangle bending (Kelager 2010) fixed it.
* A droop test with one pinned column measures a hinge, not stiffness: clamp two columns.
* Rigid plates drooped 45° until pinned points got 10,000x weight in shape matching.
* Pages rendered grey: the triangles were wound the wrong way for Godot's front faces.
* `bake_shot.gd` hung after an error (a headless script that errors never quits): collect targets before changing
  the tree, and use `take_over_path` when saving a cache over an old one.

## Comparison: which to use

| Need | Use | Why |
|---|---|---|
| A page or cloth in a video | phys-presets bake | art-directable (handles follow the animation), exact replay, material presets |
| A cloth in a game, more than ~1,500 particle-steps | SoftBody3D (Jolt) | native code, 20 to 50x cheaper per particle |
| Many falling objects | RigidBody3D (Jolt) | 256 boxes in 0.5 ms; Godot Physics was 17x slower |
| Sparks, dust, paper bits | GPUParticles3D | almost free on the GPU; no collisions with the sheet |

## Licence

Our code. The tinyNeDO project was read as an idea reference only; none of its code is copied.

## Verdict

Keep the bake mode for videos: it gave the e01-01 page flips a real curl and settle at 4 ms a frame, identical on
every run. The live mode is a convenience for small sheets in games; past the budget, use Jolt. The prototype moves
into the repo later through a kit session.
