# Stress test results (Dec 18, 2026)

Every model was built by `sheet3d build` from the sheet alone, with no hand edits.
Times are on my cloud computer's CPU (no GPU); expect your laptop to be similar or up to 2x slower.
Side-by-side pictures are in `stress_test/compare_*.png`; each folder has the GLB, the engine script,
the report and the pictures. `before_after/` shows the first version next to the second for both foxes
and the human.

## Eighth version (Dec 19, round 8)

- **Hand close-ups are read.** From a picture of the back of the hand (and one from the thumb side),
  sheet3d measures the palm length, each finger's length and width, and the thickness. On a test
  hand modelled with known sizes it read the finger lengths within about 1 mm and the thickness
  within 5 mm. The built hands then take those proportions (`hand_test/`).
- **Attached props.** `sheet3d attach` puts a separately built prop into a character's model as
  its own object on a bone. A bowler hat built by sculta sits on the schoolgirl's head bone
  (`hat_test/`). Two-legged characters now have `grip_l` and `grip_r` bones by each palm for held props.
- **BoneDry tried** (`bonedry_test/`). It loads our models, re-skins them and can hang a cloth cape
  on them. But its arm movements (IK and joint turns) didn't move our skeleton's joints, our picture
  texture was dropped on export, and the cape only animates once the body moves. Its own example
  character walks with a swinging cape, so the engine works; joining it to our models needs more work.

## Seventh version (Dec 19, round 7)

- **Face relief.** sheet3d finds the eyes and chin in the front picture and presses in the eye
  sockets and adds a nose ridge. The nose now shows in profile and at 45 degrees
  (`girl_test/head_views.png`). It needs the finer mesh to show, so two-legged characters now get
  `--detail 2` unless you choose otherwise. The monkey's face and the plain test human weren't
  recognised as faces, so they're left as before.
- **Holes in props.** `--keep-holes` keeps a hole the background shows through. The mug with its
  handle's hole kept comes within 2.1% of its size, against 8.1% with it filled.
- **Measuring fixed.** My prop measuring tool didn't line up off-centre props; the numbers in
  `props_test/RESULTS.txt` are re-measured. The vase is now 0.5% and the sword 0.9%.
- **Bug found and fixed.** The face strokes hid the body's outline from the texture step, which brought
  back skin-coloured streaks on the skirt. Sculpta now looks through sculpt strokes for it.
- **Retried and dropped.** In round 5 I rejected giving the skirt's sides blended colour instead of
  the stretched front picture. My render tool had been drawing blended areas white, so I tried it
  again with the tool fixed: it still puts skin-coloured smudges on the skirt, so it stays out.
- **Human test, measured again** at the finer mesh: built-to-true 4.5 / 10.9 mm, true-to-built
  5.0 / 21.2 mm (round 5: 4.3 / 10.6 and 6.1 / 21.8).

## Sixth version (Dec 19, round 6)

- **Props, measured.** Five test props were modelled, drawn as five pictures each and rebuilt from
  the pictures alone (`props_test/`, numbers in `props_test/RESULTS.txt`). Four of the five now come
  within about 1.5% of their size; at the start of the round only the sword did, and the table failed.
  Round props (vase, lamp) are built by Sculpta with smooth sections and a picture texture; boxy ones
  (table) by sculta. Gaps open to the outside are kept now, so the lamp isn't a solid cone any more.
- **Same model every run.** Outlines are now traced from the same starting point every time. Before,
  a prop could build on one run and fail on the next.
- **Finer detail works.** `--detail 2` made holes in the schoolgirl's body; the mesher now checks
  for holes and redoes that part more carefully.
- **Fingers.** Fingers now join each other with a small fillet and only the palm with a wide one, so
  they're separate along their length and fan out a little. The wrist piece is wider, which hides
  the rim where the arm meets the built hand.
- **Head.** I measured the head against all eight pictures: its outline matches them closely. It looks flat because
  the face has no nose or brow ridge; outlines can't show shapes that face the camera.
- The mug shows the limits: its inside and the hole in its handle come out filled.

## Fifth version (after "Fix them")

Built again from your 11 schoolgirl pictures with the same one command; results in `girl_test/`
(`compare_all_views.png`: your eight views beside the model; `compare_grid.png`: face and hand close-ups).

- **Real hands with finger bones.** For slim arms, sheet3d now builds each hand itself: a palm,
  four fingers of three bones each and a thumb, sized from the forearm's width in the front picture
  and coloured from the skin there. The hull's blobby hand is carved away first. Each hand has
  a hand bone and 15 finger bones, so the fingers can curl in Blender. Chunky cartoon arms (thicker than 2% of
  the height, like the monkey and the plain test human) keep the old hull hand.
- **Clean wrists.** A smooth wrist piece joins the arm and the built hand, so there's no ragged rim.
- **No skirt specks.** The sides of the skirt beside the hands take their colour from a little
  inside the front and back pictures' outline, so they stay navy.
- **Face from the front picture only.** Above the neck, wherever the face looks forward, the face is
  taken from the front picture alone, so the 3/4 seam across the cheek is gone.
- **Sheets with only four straight views use blended colour.** Without 45-degree pictures, a sharp
  texture stretched the outline (and any pale cut-out glow) into bands down the body's sides. The
  monkey (`monkey_test/compare_views.png`) now looks clean on every side; add 45-degree views to
  get the sharp texture.
- **Human test, measured again** (half of the surface / 90%): built-to-true 4.3 / 10.6 mm,
  true-to-built 6.1 / 21.8 mm. Fourth version: 4.6 / 10.5 and 6.3 / 21.6. About the same.
- The schoolgirl is 1 closed piece (no holes), each hand 1 closed piece, 48 bones in all.

Left for a touch-up: the fingers read as a soft mitten from some angles, a faint colour ring at
the wrist, and the head is a little flat and wide (it follows the hair's outline).

## Fourth version (night, after your schoolgirl pictures)

Your 11 pictures were enough. Built with one command from front, back, left, right and the four
45-degree pictures; the result is in `girl_test/` (`compare_grid.png` shows each of your views next
to the model from the same angle).

- **JPG pictures work.** Pictures can now be PNG or JPG, in the command line and the browser page.
- **Round arms.** The builder tells sculpta where the arm bones are (`hull(limbs=...)`), and each arm
  is built as a round tube along its bone instead of being cut out of the front outline. Arms no
  longer have flat sides.
- **Sharp picture texture.** `paint_views(texture=1)` packs your pictures into one texture and maps
  each triangle to the picture that sees it best. Faces, collars and pleats are as sharp as your
  pictures, instead of being blurred into vertex colours. Remove `, texture=1` for the old look.
- **No more stripes or skin streaks.** The stripes between pictures came from small ridges hiding
  themselves from the camera; that check is now looser. The skin-coloured streaks on the body beside
  the arms came from the side picture's arm; those spots now take their colour from the front and back.
- **No stray toe.** The toe tip sat just outside the shoe and came out as a separate piece; it is now
  inside, so the girl is one closed piece.
- **Human test, measured again** (1.75 m figure, half of the surface / 90% of the surface):
  built-to-true 4.6 mm / 10.5 mm, true-to-built 6.3 mm / 21.6 mm. The third version was
  4.7 / 12.0 and 6.1 / 22.2, so it is the same or better.
- **Monkey with the new texture:** sharper face, no stripes; one soft seam where the 45-degree and
  front pictures disagree.

What still needs a touch-up on the girl: blobby hands with dark lines between the fingers, a few
small specks at the sides of the skirt and shirt, a stretched dark band on the skirt's side, and a
soft seam on the face in the 3/4 view. The arms are in an A-pose because your front picture shows
them that way; the angled pictures show them closer to the body. The "top" picture is taken from
front and above, not straight down, so it was not used; the face close-ups are not used yet.

## Third version (evening, after the monkey sheet)

- **Oval cross-sections for two-legged characters.** `hull(section=2)` fits an oval between the front
  and side outlines at every height, so a belly is round instead of a box with rounded corners.
- **Skeleton stays inside the body.** The neck is now found below the head (not at a hat or the
  shoulders), shoulders stay inside the torso, and bone thickness is cut to fit the outlines. The
  monkey's "frame of rods" round its head is gone.
- **No colour streaks next to arms.** A view that something blocks still counts a little (`hidden=0.25`),
  so a body part beside an arm is no longer painted from an edge-on view only.
- **45-degree pictures.** `--angled FILE:DEGREES` on the command line, a45 / a-45 / a135 / a-135 in the
  page. Each carves the body closer and adds colour.
- **Separate pictures in the page.** Drop several pictures at once; views are guessed from file names.

Human round trip (surface distance on a 1.75 m figure, median / 90th percentile):

| Version | Built surface to true surface | True surface to built surface |
|---|---|---|
| First | 5.4 / 13.5 mm | 7.4 / 23 mm |
| Second | 6.4 / 19.6 mm | 9.2 / 27.7 mm |
| Third, 5 straight views | 4.7 / 12.0 mm | 6.1 / 22.2 mm |
| Third, plus four 45-degree views | 4.4 / 9.1 mm | 5.8 / 21.4 mm |

The monkey test from your sheet (front, right side and back only) is in `monkey_test/`, with
`monkey_before_after.png`. Its face stays blurred: front and side outlines can't shape eyes, so the
face needs the 45-degree pictures or a touch-up.

## Second version (same day)

- **Rounder bodies.** Sculpta's `hull` takes `oval=`: each part's corners are rounded in proportion to
  how thick it is there, so legs and bodies come out round instead of box-shaped. Still watertight.
- **No pixel ridges.** `soften=` blurs the outlines by about one pixel of the original sheet before
  building, so the steps of an enlarged sheet no longer show as stripes across the body.
- **Cleaner colour.** `paint_views` now skips a view that can't see a point (something is in the way)
  and trusts a view less near its own outline, where it only sees the surface edge-on. The fox's chest
  and legs now take their colour from the front picture instead of streaks from the side.
- **Fairer preview.** The preview pictures use smooth shading, as Blender and Godot do.

| Test | Engine | Time | Result |
|---|---|---|---|
| Low-poly fox | Sculpta, quadruped, 20 bones | 2.4 s | Round body and legs, clean colours; rigged; walk pose works |
| Furry fox | Sculpta, quadruped | 2.6 s | Clearly the fox; fur reads as a smooth body; chest and legs coloured cleanly |
| Simple capsule | sculta, prop | 0.3 s | Correct size and octagonal shape; textured from the sheet |
| Detailed capsule | sculta, prop | 0.4 s | Glass, crystal and lid texture in the right places; chamfers stretched |
| Human (A-pose test sheet) | Sculpta, biped, 16 bones | 1.0 s | Correct pose and clothing colours; rigged; walk pose works |

## What works well

- The whole chain is automatic: panels are found, the RIGHT copy on the fox sheets is spotted and
  replaced by a mirrored LEFT, the top and bottom views are turned to line up, shadows are removed,
  and the model is built, textured or coloured, rigged (characters) and previewed.
- Models are watertight, one piece, at the height you give, and load in Godot and Blender as GLB.
- Characters come with a skeleton and named poses (rest, walk, look or arms_down) you can test.

## Honest limits

- **Bodies are built from outlines.** The model is the shape that fits every outline at once, with
  sections rounded. Any bump in an outline (a tuft of fur) runs straight across the body as a ridge.
  On the human I measured the distance from the built surface to the true one, after lining the two up:
  half of the surface is within about 6 mm and 90% within about 20 mm on a 1.75 m body (the first
  version measured 5 mm and 14 mm, because that test human is made of straight tubes, which boxy
  sections fit well). That is "blocked out and ready for touch-up", not final sculpt quality.
- **Hidden hollows cannot be seen.** Armpits, the space between a hand and the hip, and the inside of
  ears are filled in, because no outline shows them. On the human there are small skin-coloured lumps
  at the hips where the arms overlap the body in the side view. The A-pose rule in the prompt reduces this.
- **Colour seams.** Colour is projected from the views. Where two views meet you can still see a soft
  seam, for example behind the fox's cheeks. Fine at video distance, worth a quick paint-over in Blender
  for close-ups.
- **Boxy props are straight extrusions.** sculta cuts the front, side and top outlines through each
  other, so bevels and chamfers come out as flat cuts. Round props now go to Sculpta instead (round 6).
- **Close-up and jump-pose panels are not used** by the builder. Separate 45-degree pictures are
  used (`--angled file:45`); 3/4 panels inside a single sheet are not.
- **Faces are painted, not sculpted.** Eyes, nose and mouth come from the texture; the head shape is
  a smooth hull. Touch up in Blender (sculpt mode) if a close-up needs real facial form.

## What I could not test here

- The browser page was tested through its web interface and its 3D viewer's file reading, but not
  in a real browser window (none could be installed on my cloud computer).
- The Windows .exe files were built and checked to use only standard Windows system files, but I had
  no Windows machine to run them on. Please run `sheet3d.exe` once and tell me if anything fails.
- The human test sheet was made by me from a hand-built reference model, because no human sheet was
  supplied. A sheet from an image model (perspective, soft light) will score a little worse.
