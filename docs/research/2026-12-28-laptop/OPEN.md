# Track E: what is still open (29 December 2026)

Written down at SAI's word before batch 79. Each line: what is wrong or missing, where it was seen, and what would close it.

## Hands (batches 73, 78)

- ~~**The film fist is loose.**~~ Closed by cloud batch 80 (`tools/kit_fist.py`): on kit hands the fist of rig_clips' clips and of
  hand_views.py is astra's fist (`fingers_rps` frame 0) with 10, 30 and 20 degrees more curl on the fingers' three joints. Fingertips
  3 to 5 mm from the palm on woman, walker, doctor and police (before 16 to 37), the thumb's last bone on the index and middle fingers
  (before 17 mm off). Pictures and films in `track-f/batch80`. hold.py's own fist round a prop's handle is not changed.
- **astra's own fist:** the thumb's middle joint lies just outside the skin, already at the default (HANDS_78.md).
- **4,000 or 8,000 for films:** they look the same now (`row_rest_after.png`, `row_rock_after.png`); SAI decides. Film stays 8,000.
- **The wrist from the back:** a small uneven line where the sleeve's own rim crosses the hand (all sizes); it is the sleeve's edge, not
  the cut.
- **At 2,000 the knuckles' outline in the fist is a little spiky** (the game size).
- **Seen moving only in still frames of one clip on the woman:** walker, doctor and police were looked at in poses, not in motion,
  and nothing in a whole film shot yet.
- **The desk shows the kit hand alone**; the hand on the model only after Run on / re-render (HANDS_78.md).

## Lips (batch 74)

- **Not in the shots yet:** the models step and the shots do not call mouth.py; a scene has `<scene>.phonemes.json`, and a head
  gets the animation `lips` only by hand (`mouth.py put`).
- **Not compared** with Rhubarb or Gemini's `t7_pca16` here; the network stays out unless it beats this.
- **Measured on the numbers and on GNM's average head only**, not on a built character with a GNM head, and not by a person
  watching a whole film.

## Expressions (batch 76)

- **Not on the woman's own head:** her GNM head needs `gnm_head.py setup`, which installs GNM's packages from PyPI; that waits for
  SAI's word. Shown on GNM's average head (`track-e/batch76/twenty_expressions.png`).
- **Surprise raises the brows only a little:** the sampler's surprise moves the mouth more than the brows.
- **The fit is 0.66 mm off** in the mean for expressions of 1.49 mm (bounded least squares on the 52 shapes); GNM's own mapper
  would be a little closer but needs TensorFlow Lite.
- **Not in the shots yet:** a script's face cue is the next step.

## Body under the clothes (batch 75)

- **Slim bodies look female:** GNM's first body number holds build and sex together, and clothes push every fit slim
  (`track-e/batch75/four_people.png`: the walker has a woman's chest). Close: a man/woman hint needs a direction in GNM's body numbers.
- **The face** stands up to 5 mm out of sheet3d's carved face; **shins and calves** a little out at the back of tight trousers.
- **Not in the shots yet:** the body is a GLB of its own; nothing loads it beside the person, and a clip needs `gnm_body.py twist`.

## Not started, waiting for SAI

- The webcam trial with SAI's own face, the face scanner.
