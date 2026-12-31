# What sheet3d can't do (31 December 2026)

sheet3d is frozen at this state: from here on only faults are mended. What is missing below belongs to another tool of `docs/TOOL_CHAIN.md`,
or to a decision SAI has not made yet. It was written after the last three checks: arms held against the body, the swatch picture, one coat on four characters.

## The sheet it needs

A person standing straight in the A pose: feet a little apart, arms 45 degrees down and clear of the body, front, back and side, better with the four 45 degree views.

| It can't | What happens | What to use |
|---|---|---|
| build separate arms that are crossed, in a pocket or at the head | the shape is right as one block, but there are no arm bones and no hands; the report warns in one sentence | a sheet in the A pose, or a generator from four true pictures |
| see what no picture shows: armpits, between the legs, eye sockets, under hair | it closes such places smoothly; cheeks and neck can keep patches of hair colour | texture paint, or `detail3d` |
| correct views that disagree with each other | the 45 degree views are turned or moved to fit, or left out, and the report says so | new pictures |

## Shape

| It can't | What to use |
|---|---|
| make folds, seams, pouches, soles or pores as shape: they are only painted | `detail3d` |
| build a realistic face with eyeballs, lids, ears and teeth | GNM Head (`docs/CHARACTER_REQUIREMENTS.md`); for cartoons and animals, own eyes and lids, not in the studio yet |
| read close-up pictures of the face | open: waits for SAI (25 December) |
| build real hands: its own are simple | `hand_mesh.py` and the hand kit, for realistic people |

## Clothes

| It can't | What to use |
|---|---|
| build clothes as pieces of their own: they are one surface with the body | `layers.py` splits them, `garment_sheet.py` makes the light sheet that swings |
| build the body under the clothes: below an open coat the coat's own paint shows on the body | a second sheet of the person without the coat, as was done for the doctor; or the GNM body (`gnm_body.py`) |
| dress a character | `wear.py` puts a garment of one character on another |

## Colour and material

| It can't | What to use |
|---|---|
| take light and shadow out of the colours | `material3d` |
| know a material: it only knows a colour | the swatch picture (`prompts/swatch_sheet.md`), laid on by `swatch_sheet.py` |
| name parts with certainty: the regions come from colours, so black shoes under black trousers are one part, and hair can be called `top` | `swatch_sheet.py --map`, which overrides the names |

## Known small faults, not mended

- The mannequin's thumb is built beside its real place.
- Skin-coloured specks on the thigh beside the wrist (police, woman).
- The upper arm goes up to 3 cm into the chest in the walk.
- The police officer's waist is 10 to 22 mm too wide between the straight views, just above the belt; cause not looked for.
- The doctor's hair has a flat patch above the ear.

## What `wear.py` and `swatch_sheet.py` leave open

- **Coat, seen from 26 sides on woman, police, walker and mannequin:** nothing of the body shows at rest or in a stride. With both arms forward 36 points show on the
  walker and 10 on the mannequin, at the neck and shoulder. Not yet run with the cloth solver in Godot.
- The coat was made for the doctor. `wear.py` wants a sheet from `garment_sheet.py` and a two-legged sheet3d body with the same bone names.
- **Swatches were tested with a drawn picture only.** No picture generator has made one yet.
