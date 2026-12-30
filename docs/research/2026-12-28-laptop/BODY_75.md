# Batch 75: GNM Body under the clothes

29 December 2026, on the cloud machine. `studio/tools/gnm_body.py fit --model person.glb --out body.glb [--picture P.png] [--report R.json]`.
A step after the build, like `gnm_head.py`; nothing calls it, so every model stays as it was, byte for byte. Numpy and scipy only.

## Getting the model without GNM's packages

`gnm_body.py setup` takes `gnm_body.npz` alone out of SAI's `GNNmodels.zip.004` (release `part2` of video-lab-pictures): it reads the
78 MB of that one entry by byte range, not the 3.4 GB, and unpacks it with `tools/deflate64.py`, Deflate64 in plain Python (9 s;
Windows Explorer packed the zip with Deflate64, which Python's zlib does not read). The sha256 is checked. Hugging Face is not
needed, and `gnm_head.py setup` (GNM's packages from PyPI) is not run. The file can also come from `GNM_BODY` or the research folder.

## How it fits

1. Joints first: GNM's 64 joints are turned, parent before child, so that each bone points where the person's does (hips to chest,
   shoulder to elbow, knuckle to knuckle; the hand by its middle finger and the line across its knuckles). The shoulders are never
   lifted above GNM's own line. Each foot is turned so that its sole lies on the person's sole: the shoe's lowest points 15 % from
   its back and from its front, so flat shoes give a flat foot and heels a foot from the heel's height down to the ball.
2. Then the build: 61 skeleton numbers and 108 body and hand numbers are solved for linearly (for fixed turns the posed body is
   linear in them), with GNM's own spread as the measure of what is likely. The joints pull towards the person's; a body point
   outside the person's surface costs 200 times what one inside costs; the soles sit on the person's floor. Five rounds, 10 s.
3. The GLB: the fitted pose is the rest, bones without turns as sheet3d's, 64 joints under our names (spine_1 .. toe_r; spine_1b,
   spine_1c and the fingertips `index_4_l` keep GNM's place), and GNM's 24 twist helpers (`arm_1_twist_1_l` .. `leg_2_twist_3_r`)
   under the bone they follow, 8 bones a point. `gnm_body.py twist` keys the helpers for every clip in the file by GNM's rule
   (a quarter, half and three quarters of the driver's turn about the bone's own line).

## Figures (woman, doctor, police, walker; sheet3d builds of 29 December)

| | woman | doctor | police | walker |
|---|---|---|---|---|
| time | 9.6 s | 9.8 s | 11.8 s | 9.8 s |
| height, body / person | 1.690 / 1.694 m | 1.780 / 1.795 | 1.734 / 1.745 | 1.765 / 1.781 |
| joints off, mean / most | 46 / 141 mm (1) | 20 / 49 | 28 / 63 | 20 / 44 |
| skin outside the clothes by 5 mm, below the head | 6.5 % | 2.8 % | 5.0 % | 2.4 % |
| by 15 mm, all | 0.9 % | 0.2 % | 0.5 % | 0.1 % |
| skin inside, median depth | 11 mm | 13 | 13 | 12 |
| soles off the person's sole | 3 and 1 mm | 1 and 1 | 3 and 3 | 3 and 2 |
| shoulder ball above the person's | 3 mm | 3 | -5 | -1 |
| forearm turned 120°: thinnest section, with helpers / without | 93 % / 58 % | 93 / 58 | 93 / 59 | 93 / 58 |

(1) sheet3d put the woman's neck and head bones 14 cm low, inside her hair; the body's head is where her head is.
The laptop's first try: 8.4 mm half of the points, clothes taken for body, shoulders lifted, feet tilted by the heels.

Test: `tests/test_gnm_body.py` (a stand-in body with GNM's joint names and helpers, dressed 1 cm larger and fitted back; Deflate64
streams with what only Deflate64 has; twist keys; the GLB's rest is the fit). With the model present it also finds GNM's own
average body again in a person dressed from it: joints 5 mm, nothing out by 15 mm, soles 1 mm.

## Still wrong

- **Build and sex are one number in GNM:** clothes alone push every body slim, and GNM's slim bodies have a woman's chest and hips.
  Right for the woman and the police officer (a woman), not for the walker; the doctor is in between. A hint from the script
  ("a man", "a woman") would need a direction in GNM's body numbers that we do not have; GNM's sampler gives one for heads only.
- The face stands up to 5 mm out of sheet3d's carved face (head 0.4 to 4.5 % of points); the head is meant to stay hidden.
- Shins and calves come out a little at the back where trousers are tight (police, woman).
- Not yet in Godot or the shots: the body is its own GLB; clips made for the person play on it by the same bone names
  (only the extra spine joints and fingertips stay at rest), then `twist` keys the helpers.
