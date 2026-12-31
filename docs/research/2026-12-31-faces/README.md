# Batch 82: lips and faces in the shots (cloud machine, 31 December 2026)

`studio/tools/face_cues.py` joins `mouth.py` (batch 74) and `expressions.py` (batch 76) to the films:
- a cast entry's `"face"` in a video script is a face cue: `"surprised, 0.6"`, or several with the second each starts in the scene,
  `"happy; surprised, 0.6 @1.5; neutral @4"` (the schema knows the field);
- the models step writes how many of ARKit's 52 shapes each speaking or cued character's head has (`face_shapes` in models.json),
  and a head without them gets one plain sentence and stays as it was (a jaw joint still opens at the words);
- the shots put `"curves"` into the character's face in the shot spec: the face cue, with the lips of the character's own lines
  (its sentences in `<scene>.timing.json`, their sounds in `<scene>.phonemes.json`) on top. While it speaks, the cue's jaw and lip
  shapes give way to the lips, or a surprised face would hold the jaw open through every m, b and p; smiles, frowns, brows and
  eyes stay. The keys are the lips' own (one in the middle of every m, b, p, f, v), so no frame rate skips a shut lip;
- `face_player.gd` sets the named shapes from the curves on every frame, also on a head with no skeleton (`build_scene.gd` gives it
  a face player without clips), and a blink shuts the lids over what the curves give them.

## On GNM's average head (`talking_head.py` here)

GNM's average head (`gnm_openxr_head.npz`, read with numpy; no GNM package, `gnm_head.py setup` not run) with ARKit's 52 made from
its 68 shapes, says "Maybe the bear will bring my mother some plums." (Kokoro am_michael, 2.9 s) with the cue
`neutral; surprised, 0.6 @1.0; happy @2.6`, drawn by Godot through the shot spec and `face_player.gd`, the voice added by ffmpeg.
Measured on the mesh the curves make, at the rendered frames' own times (24 a second): the lips 0.52 mm apart at rest, at most
0.93 mm at the middle of all 9 m, b, p (shut is under 1.5), also the 7 that come after the surprised face begins to come in (0.7 s); 9.3 mm at the one a (open is over 5).
Before the lips owned the mouth, the 7 m, b, p under the surprised face stood 6.3 to 8.3 mm open.

Pictures and the film: video-lab-pictures `track-f/batch82/`.

## Not done

- Not on a built character with a GNM head: that needs `gnm_head.py setup` (GNM's packages), which waits for SAI's word.
- The surprised face moves the brows only a little (batch 76's note); seen from the front it reads mostly in the mouth, which the lips
  take over while the character speaks.
