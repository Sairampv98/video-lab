# Batch 76: expressions by name (cloud machine, 29 December 2026)

`studio/tools/expressions.py`: "happy", "surprised, 0.6" or "happy#3" in a script becomes ARKit's 52 face weights; `put` plays
several on a head (`--say "happy; surprise 0.6 @1.5; neutral @3"`), each held, with an eased passage of 0.3 s between them.
The numbers are `studio/assets/faces/expressions.json` (51 KB): GNM's expression sampler (gnm 69a73d4, Apache-2.0), 20 named
expressions, 5 of each, made once with `make_expressions.py` here. video-lab needs neither GNM nor a new package for them.

## How they were made

The sampler's decoder (a small network, run with numpy as GNM runs it) gives 383 numbers of GNM's head for a random latent and a
class; `gnm_head.npz` turns them into how far each point moves; the 52 shapes are made from `gnm_openxr_head.npz`'s 68 by the table
of `gen3d/adapters/gnm_fit.py`, as gnm_head.py puts them on a head; bounded least squares (0 to 1) finds the 44 weights that move
the points closest (the 8 eyeLook weights stay 0: where the eyes look is not an expression, and GNM's mapper leaves gaze at 0 too;
a small pull to 0 keeps two shapes from cancelling each other). On the skin, lips, eyes, teeth and tongue the fit is 0.66 mm off
in the mean, for expressions that move those points 1.49 mm in the mean. GNM's own mapper (0.95 mm in the GNM research, against
1.08 for least squares) needs TensorFlow Lite, a new package, so it was not used. 100 expressions in 26 s.

## Seen

`twenty_expressions.png` (video-lab-pictures `track-e/batch76/`): the 20 names on GNM's average head, made from the 52 numbers as
any head with those shapes would show them; `happy_to_surprised.png`: happy, then "surprised, 0.6" from 1.5 s, the passage in 10 pictures.
Read rightly: surprise opens the mouth, happy and smile_wide smile, wink_left and wink_right shut one eye, pucker and funneler round
the lips, snarl lifts the upper lip, tongue_center puts the tongue out.

## Not done

- Not on the woman's own head: her GNM head needs `gnm_head.py setup`, which installs GNM's packages (from PyPI), and that waits for
  SAI's word. Any head made by gnm_head.py takes the numbers as they are.
- The models step and the shots do not call it yet; a script's `face` cue would be the next step.
- surprise does not raise the brows much: the sampler's surprise moves the mouth more than the brows, and the 52 shapes take it so.
