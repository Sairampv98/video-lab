# Episode 4 (queues): Godot 4 scene

Tested with Godot 4.8-stable (official Linux build) on a 4-core cloud computer with no graphics card,
Compatibility renderer through Mesa llvmpipe (software OpenGL). The 12-second test shot at 1920x1080,
24 fps took 77 to 83 seconds to record (about 0.3 s a frame). Your laptop's integrated graphics should be faster.

## Files
- `project.godot`: uses the Compatibility renderer, so it runs on integrated graphics.
- `build_scene.gd`: builds `queue_hall.tscn` (and `queue_hall_5.tscn` with `--chairs 5`). Change a value at the top
  (names, ring size, line position) and run it again.
- `queue_hall.tscn`: the hall. Open it to see every object by name: `Counter`, `Board/Board_Text`, `Line/Passenger_0..9`,
  `Cutter`, `MovesCounter`, `TokenMachine`, `Ring/Chair_0..7`, `Ring/Number_0..7`, `Ring/HeadArrow`, `Ring/TailArrow`,
  `Ring/People/Ring_Asha` and the others.
- `queue_hall_5.tscn`: the same hall with a 5-chair ring for the worked example.
- `main.tscn` + `shot_director.gd`: plays a shot (moves people, swings the arrows, sets the captions and the camera).
- `fonts/`: Inter (SIL Open Font License, see LICENSE-Inter.txt).
- `queue_hall.glb`: the hall exported for Blender (meshes and names; the 3D text labels and the floor's checker
  shader don't come across).

## Record the test shot
1. Open Godot, Import, pick this folder's `project.godot`.
2. Press F5. The run options are already set to `-- --shot ring_wrap`.
3. To record, click the film-reel (Movie Maker) button at the top right, then F5. Frames go to `../renders/`.

Or from a terminal in this folder:

    godot --path . --write-movie ../renders/ring_wrap/frame.png --fixed-fps 24 --resolution 1920x1080 -- --shot ring_wrap
    ffmpeg -framerate 24 -i ../renders/ring_wrap/frame%08d.png -c:v libx264 -pix_fmt yuv420p -crf 18 ring_wrap_1080p.mp4

Options after `--`: `--shot ring_wrap`, `--still 4.5 --still-out still.png` (one picture at 4.5 s), `--no-captions`
(drops the caption box and the head/count/tail read-out, if you'd rather add text in your editor).

## How the pieces move
- Chair `i` sits at angle `i × 360 / chairs` around the ring, anticlockwise seen from above, chair 0 nearest the camera.
- `HeadArrow` and `TailArrow` are pivots at the ring's centre: set `rotation.y` to `TAU * i / chairs` to point at chair `i`.
  Swinging tail from 7 to 8 (not back to 0) makes it go the short way round.
- A passenger's origin is at their feet. Seated means: chair position, 0.05 outwards, 0.40 up, facing outwards.
- `Chair_i/Pad` is a coloured disc under a chair; the director lights HEAD green and TAIL orange.

## Rebuild the hall after editing build_scene.gd
    godot --headless --path . --import                      # first time only (fonts)
    godot --headless --path . --script build_scene.gd        # queue_hall.tscn
    godot --headless --path . --script build_scene.gd -- --chairs 5
    godot --headless --path . --script build_scene.gd -- --glb queue_hall.glb
