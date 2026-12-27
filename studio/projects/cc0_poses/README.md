# The CC0 doctor in other poses (cloud batch 40)

How far sheet3d's build is from the true model when the person is not in the A-pose. The person is the doctor of
Mesh2Motion (psx-26-doctor.glb, CC0; `git clone` as in `../cc0_zoo/README.md`, into `dl/sheet3d_tests/m2m`). No model
is kept here, only the poses, the numbers and a small picture of the poses (`poses.png`, front and left).

Make one pose, its eight pictures, its build and its numbers:

    python -I tools/pose_person.py ../dl/sheet3d_tests/m2m/static/assets/human/variations/psx-26-doctor.glb projects/cc0_poses/poses.json hand_at_head OUT/hand_at_head.glb
    node tools/sheet_views.mjs OUT/hand_at_head.glb --out OUT/pics --id hand_at_head --arms 0
    sheet3d build --character --kind biped --height H --front ... (the eight pictures, as script3d does) --out OUT/built
    true_distance.measure(OUT/hand_at_head.glb, H, OUT/built/model.glb)      # sheet3d/devtools/true_distance.py

H is 1.8 m times the posed model's height over its A-pose height (a raised hand makes the person taller). The poses are in
`poses.json`, the full figures in `numbers.json`. Built with sheet3d of cloud batch 39 (a66e350), 26 December 2026.

Half / 90 % of the surface within ... mm, built to true and true to built ("true to built" counts what is missing):

| pose | all | head | hands | arms | trunk | legs | feet |
|---|---|---|---|---|---|---|---|
| arms away (A-pose) | 4 / 15, 4 / 15 | 3 / 8, 3 / 9 | 5 / 11, 6 / 12 | 4 / 16, 4 / 14 | 5 / 21, 6 / 22 | 4 / 13, 4 / 11 | 3 / 8, 3 / 9 |
| arms crossed, batch 41 | 4 / 18, 4 / 17 | 3 / 9, 3 / 10 | 12 / 33, 16 / 37 | 11 / 31, 10 / 31 | 3 / 16, 4 / 18 | 4 / 12, 4 / 11 | 3 / 8, 3 / 9 |
| arms crossed | 4 / 20, 4 / 18 | 3 / 8, 3 / 8 | 12 / 32, 15 / 36 | 17 / 36, 12 / 31 | 3 / 15, 3 / 17 | 4 / 12, 4 / 10 | 3 / 8, 3 / 9 |
| hand at the head, batch 42 | 5 / 22, 5 / 22 | 11 / 41, 11 / 37 | 6 / 23, 5 / 17 | 9 / 40, 8 / 39 | 6 / 20, 6 / 23 | 4 / 14, 4 / 14 | 3 / 7, 3 / 9 |
| hand at the head | 5 / 25, 5 / 23 | 11 / 42, 11 / 37 | 7 / 24, 6 / 18 | 9 / 38, 8 / 40 | 6 / 21, 6 / 23 | 5 / 19, 4 / 14 | 3 / 7, 3 / 9 |
| hand in the pocket, batch 42 | 4 / 17, 4 / 18 | 3 / 9, 3 / 10 | 6 / 13, 6 / 13 | 6 / 20, 6 / 21 | 6 / 23, 7 / 27 | 4 / 14, 4 / 14 | 3 / 7, 3 / 9 |
| hand in the pocket | 7 / 36, 7 / 44 | 3 / 9, 4 / 10 | 66 / 119, 34 / 84 | 8 / 42, 7 / 35 | 7 / 35, 6 / 30 | 8 / 32, 10 / 58 | 4 / 11, 5 / 27 |
| foot set back, head up | 8 / 158, 6 / 21 | 4 / 13, 5 / 14 | 5 / 12, 6 / 13 | 5 / 20, 5 / 17 | 5 / 18, 6 / 21 | 16 / 188, 6 / 27 | 12 / 220, 5 / 23 |

What it shows:
- Arms crossed: the head, trunk and legs stay as good as in the A-pose; the crossed forearms are off by 1 to 3 cm.
  Batch 41: the elbows were taken for hands and a template hand stuck out of each as a grey fin. Now, with no arm standing
  free in the front outline, the arms stay part of the trunk's shape with no bones: no fins, arms and trunk together
  5 / 25 mm (half / 90 %), the arms alone still 11 and 10 mm at half.
- Hand at the head: the raised arm and the hand on the head spoil the head (4 cm at 90 %), the rest holds.
- Hand in the pocket: the worst hands (the hand against the hip is built 7 to 12 cm wrong) and the arm hanging against the
  body pulls the trunk and legs off too; the model also ends up 1.7 cm too far back.
- Batch 42: one arm held out puts the body to one side of the front picture, so the skeleton was built round the wrong
  middle (in the pocket pose the neck came out at 1.27 m) and the free arm was mirrored onto the other side, where its
  hand hung in the air. Now the skeleton is built round the body's middle, the free arm keeps its bones and the other
  arm stays part of the trunk's shape. Hands in the pocket pose 6 mm at half (was 66). Left: a small flap on top of the
  free shoulder in the pocket pose; the angled pictures are placed by their own middle, which an asymmetric pose moves.
- Foot set back, head up: the build has surface 19 to 22 cm away from any true leg or foot (built to true, 90 %), while
  nearly all of the true legs are there (true to built 2.7 cm): sheet3d adds leg where there is none, between the parted
  legs seen from the side. The report also found no nose in the side outline with the head raised.
