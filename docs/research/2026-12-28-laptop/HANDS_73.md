# Batch 73: astra-hand on our people (cloud machine, 28 December 2026)

`studio/tools/hand_mesh.py put --model rigged.glb --out hands.glb [--size film|game|2000..full] [--preset woman] [--set name=value]`.
The kit is `studio/assets/hands/` (hand_kit.npz, astra's two skin maps, the MIT licence, make_kit.py that made it). Pictures:
`studio/tools/hand_views.py sheet` (old and new side by side) and `row` (several sizes). They are in video-lab-pictures, `track-e/batch73/`.

## How many triangles

One hand, cut 45 mm above the wrist: the full mesh has 65,349 triangles (the laptop's 66,600 was cut a little lower). gltfpack made
2,000, 4,000, 8,000 and 16,000; their points are points of the full mesh, so the numbers of batch 78 reach every size. Each size gets
a normal map baked from the full mesh after the numbers, plus astra's own skin relief (palm lines, knuckle creases), so the relief
that the smaller mesh loses is in the map. Row: the woman's right hand, back and palm filling the picture, and at arm's length
(`row_rest.png`, `row_rock.png`).

| size | filling the picture | at arm's length | put on the woman | woman's GLB |
|---|---|---|---|---|
| 2,000 | fingertips and the thumb's outline are polygons | same as full | 1.6 s | 24.2 MB |
| 4,000 | outline a little faceted at the fingertips | same as full | 3.1 s | 25.0 MB |
| 8,000 | I cannot tell it from the full one | same | 3.6 s | 25.6 MB |
| 16,000 | same as full | same | 10.7 s | 28.2 MB |
| 65,349 | | | 13.9 s | 33.4 MB |

Chosen: **film 8,000, game 2,000** (`SIZES` in hand_mesh.py), a 1024 normal map for 8,000 and 512 for 2,000. SAI decides by the row.
(Without the step the woman's GLB is 23.2 MB.)

## The six faults of the laptop's trial

1. **Wrist and sleeve:** the hand is cut 8 mm under the place where the arm's skin or sleeve ends (the body's points that follow the
   forearm; where that end is rounded inwards, where it is still full). Above that it goes over 16 mm into the arm's own section,
   centre and bone weights included; below it, it lies inside the arm (at most 0.9 of the arm's radius around it). A sleeve (wider
   than the wrist by 15 % and not of the skin's colour) keeps the hand at its own size inside it. No poke-through in the pictures.
2. **Thumb web:** the weights where thumb_1 meets the hand are smoothed over a few more rings. astra's open hand also holds the thumb
   far out; it is turned 12 degrees towards the fingers and 9 towards the palm at its base (numbers `thumb_in`, `thumb_down`), so
   the clips' fist closes it over the palm. Still to look at: a small bump at the thumb's base on the back of the hand.
3. **Tendons:** the relief on the back of the hand is scaled by `tendons` (woman 0.45), astra's skin relief there by `veins` (woman 0.5).
4. **Colour:** the old hand's skin colour, darker in creases (astra's occlusion), nails 18 % lighter.
5. **grip_l, grip_r** are not moved (a test checks that only finger bones move).
6. **Clips:** rig_clips' fist, point and grip turn each joint about its own curl axis from the bone rests, so they work on the new
   rests unchanged (pictures); hand_rig.gd does the same in Godot. astra's 8 movements are clips `fingers_wave` .. `fingers_walk`
   on the finger bones of both hands; `rock` in the pictures is frame 0 of `fingers_rps`, a fist with the thumb across.

Not done: the hands were not looked at in motion in Godot, only in still poses; the rig_clips fist is still a loose fist (its
curl table, not the hand), astra's own `fingers_rps` is the better fist.

## Fixes, 29 December 2026 (the laptop session's three faults)

- **Ragged wrist at 4,000 and 8,000:** the woman's sleeve was taken for skin at those sizes only, because the kit's wrist ring was
  measured on the small mesh (28.6 mm at 8,000, 27.2 at 16,000) and the sleeve test wanted 15 % more width. So the hand was stretched
  over the sleeve's rim. Now the ring and the hand's length come from the full hand, the same at every size, and a sleeve needs 3 %
  more width plus a colour that is not the skin's. The points of the triangles that reach below the cut are moved onto it, so the
  edge is a clean ring at every size. A test checks both (`test_hand_mesh.py`).
- **The flat fold in the fist and the corner at rest:** astra gives thumb_01 (the thumb's metacarpal) no skin at all, so the ball of
  the thumb stayed with the hand while the thumb turned at its base; and `smooth_web`, meant to soften that seam, looked at that
  empty bone and did nothing. Now the points nearer to the thumb's metacarpal than to the other four follow thumb_01 (fading
  towards the wrist and the index finger), the ball widens with the palm, and the weights between hand, thumb_01 and thumb_02
  are smoothed over about 15 mm. Folds sharper than 45 degrees around the thumb's ball in astra's fist: 246 before, 12 after
  (palm_width 0.8: 221 and 19; 1.25: 305 and 13); the sharpest angle at rest 112 degrees before, 42 after (`test_hand_kit.py`, Thumb).
- **The hand moving:** `hand_views.py clip` renders rest, fist, point and grip (rig_clips) and one of astra's movements, from the back
  and the palm side by side. Seen: the hand stays whole and the thumb's ball moves with the thumb; rig_clips' own fist is still
  loose (the fingers stop short of the palm and the thumb stays out), astra's `fingers_rps` closes it properly.
- **4,000 against 8,000 again**, with the clean edge: filling the picture I cannot tell them apart in rest or in the fist; at 2,000
  the knuckles' outline in the fist is a little spiky. SAI decides; film stays 8,000 until then.
- Pictures and the clips: video-lab-pictures `track-e/batch73-fix/`.
