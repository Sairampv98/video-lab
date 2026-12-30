# Batch 78: the hand kit, editable after the hand is on (cloud machine, 28 December 2026)

SAI, 28 December: after a hand is fitted to a character, its size, its tendons and its mesh must still be editable.

- **Where the numbers live:** the `hands` section of the character's edit file (`docs/CHARACTER_EDIT_FILE.md`), written only by
  `tools/char_edit.py` (the desk and `hand_mesh.py sculpt` go through it). `python tools/hand_mesh.py info` lists the 27 sliders
  with their ranges; `picture` draws the right hand from the kit alone (no Godot, about 2 s), as the desk shows it.
- **When:** `script3d.py models` calls `real_hands()` after the head, bones and layers, when the section is there; the model before
  the hands is kept as `work/models/<id>/before_hands.glb`. The section is part of the build's key, so a change builds the
  character again. Without the section nothing changes.
- **How:** the kit hand is never changed. Relief = the smooth hand plus astra's relief split per point into back (tendons),
  knuckles (within 9 mm of a finger's first joint, 7 mm of the others) and front (creases); veins scale the normal map.
  Proportions are a blend of each kit bone's own scaling (along it: length, across it: thickness) by the points' weights, and
  the joints move with the bone before them, so they stay inside the knuckles. The palm widens and thickens from the wrist to
  the knuckles. Fingertips, grown nails (up to 12 mm, a claw narrows and bends to the palm) and the wrist come after.
- **Sculpt:** the sculpted model is matched to hands made with the numbers it was sculpted on, point by point by UV (Blender may
  write the points in another order), lined up on the hand, and the difference is kept in the hand's own frame, so it follows
  later sliders and a rebuild. Other points: refused in one sentence; the hands are then made without it, with a WARN line.

## Checked

- The woman (cc0_zoo), built from her pictures: hands on with `{"preset": "woman"}` (3.8 s), then bigger, slimmer and smoother on
  the desk's numbers (`size 1.2, palm_width 0.85, finger_thickness 0.85, tendons 0.2, knuckles 0.3, creases 0.3, plump 0.5`),
  survived a rebuild, and dropping those entries gave the first model again byte for byte; dropping the section gave the model
  without the step byte for byte.
- Fist and point at both ends of every slider (`tests/test_hand_kit.py`): no joint leaves the skin that was inside at the
  default, and the 99th percentile of edge stretch stays within 1.3 times the default's. `thumb_down` above 18 degrees pushed
  the thumb's middle joint out of the skin at rest, so its range ends at 18.
- Pictures in video-lab-pictures `track-e/batch78/`.

## Open

- In astra's own fist (frame 0 of `fingers_rps`) the thumb's middle joint lies just outside the skin already at the default.
- The woman's left arm is taken for a sleeve at the default size (not the right, not at size 1.2), so that hand keeps its own
  wrist width there; not looked into (batch 73's sleeve test, colour and width at the arm's end).
- The desk shows the kit hand alone; the hand on the model shows after Run on / re-render.
