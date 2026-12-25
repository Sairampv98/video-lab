# What a character needs, and where each part comes from

Started 25 Dec 2026, when SAI sent a list of free character makers and asked to add it to the requirements and to test what we need, so that
we don't build again what others have solved. What the Godot plugin has to do with the parts is in `GODOT_PLUGIN_REQUIREMENTS.md`.

## The parts

| Part (wanted by SAI) | Comes from | State |
|---|---|---|
| Face of a **realistic human**: lids that close, eyeballs of their own, ears, teeth, tongue, speech shapes, smile | **GNM Head**, fitted to the character's pictures | tested 25 Dec, works; to be built in next, instead of our own eyeballs and lids |
| Face of a **cartoon, an animal, a cyclops** | sheet3d's carved head, as now | GNM can't: see the limits |
| Hair | sheet3d, a piece of its own over a skull; then strands in the plugin | done (round 61) |
| Body, skin | sheet3d from the pictures | done |
| Fingers that move | the hand of GNM Body (4 joints for each finger), or sheet3d's built hands | not tried on a character |
| Toes that move | MakeHuman people have a chain for each toe (**works**); GNM Body has one joint for all toes | one bone for all toes of a foot, `toe_l` and `toe_r`, on a person from pictures (25 Dec) |
| Clothes, shoes, belt, accessories | pictures of each piece alone, shells over the body (plugin session, first proof: the cyclops) | works; MakeHuman's CC0 wardrobe (14 suits, 6 pairs of shoes, 2 hats, 10 hair styles) works on MakeHuman bodies |

## The list, checked

| Tool | Licence | Verdict |
|---|---|---|
| **Google GNM** (the list calls it "Google Genome") `google/GNM` `69a73d4`, models `gnm-v4`, `glr-v4`, `gmr-v4` | Apache-2.0, code and models | **Use it.** Runs on the CPU |
| **MakeHuman / MPFB** 2.0.18 | program GPL-3.0-or-later, core assets and the packs we use CC0, no claim on what is exported; some extra asset packs are CC-BY | **In video-lab since 25 Dec** (`studio/tools/makehuman.py`): a dressed person from words in about 11 s. It has no fit to pictures |
| **humanoit** `azakhary/humanoit` `31ebd49` | code MIT, but the characters are Epic's MetaHuman files | An option each person sets up and accepts Epic's terms for (`studio/tools/humanoit.py`). Nothing of its files or models made from them goes into this repo. Its cloth solver works on our bodies: see the test |
| **VRoid Studio** | closed source; what it exports may be sold | Not used: anime only, made by hand in a window. Not installed |
| **TRELLIS** | MIT; DINOv2 Apache-2.0 | An option since 22 Dec, on an NVIDIA card too since 25 Dec. One lump without bones, lids or a mouth, and further from the true shape than sheet3d: see the test |
| Hunyuan3D, Avatar SDK | not checked | Not needed now. Avatar SDK is a web service, so pictures would leave the computer |

## The test of GNM, 25 Dec

Head: 17,821 points; skin, eyeballs, cornea, teeth, gums and tongue are separate groups; 4 joints (neck, head, both eyes). Body: 37,105 points,
64 joints. One head takes 10 ms on the CPU, one body 21 ms. The variant `OPENXR_HEAD` has 68 named shapes: `eyes_closed_l`, `jaw_drop`, `lip_pucker_l`,
`lip_corner_puller_l`, `tongue_out` and so on.

**Fitting to our pictures.** The small landmark model (33 MB) finds 729 points in a picture in 0.7 to 0.9 s, also under a beard and glasses. It says how
sure it is: 2 to 5 on front and front-angle pictures, 9 to 33 on pictures from behind, so those can be left out by rule. Plain least squares over front, two
front angles and left side then finds the head, in 1 to 2 s. Height and scale are known from the picture.

Distance of the face to the true surface, half / 90% of it, in mm (both moved to the best fit, not turned or stretched):

| | GNM, fitted | sheet3d, round 64 |
|---|---|---|
| woman | 1.8 / 5.2 | 2.1 / 8.5 |
| police | 1.6 / 4.1 | 3.1 / 8.9 |
| walker | 1.7 / 4.4 | 3.0 / 7.6 |
| doctor | 2.6 / 6.0 | 3.9 / 9.2 |

**Seen:** woman and police with the fitted head on our body, under our hair, painted from the pictures: they blink, open the mouth with teeth and tongue inside,
and smile.

**Limits**
- Realistic humans only. On `sample` (a cartoon that looks 3D) the points are found, but the fit is 5 to 6 mm off and stretches the model to twice its normal range.
  On the flat drawing `person` the points are wrong. The uncertainty on the front picture tells them apart: 2 to 3 for the four
  realistic people, 6.5 for `sample`, 27 for `person`.
- No hair, no clothes, no skin texture: those stay ours.
- GNM Body is a preview of 21 Dec 2026, and has one joint for all toes.

**Open, for building it in**
- The skull comes through the hair at the crown. It has to stay under the hair in space, not only inside the outline of the pictures.
- The seam at the neck; skin weights of the head on our skeleton; the 68 shapes as shape keys in the GLB, for the plugin and `rig_clips.py`.
- The skin as a texture. The test painted points and came out too pale. Skin where hair hid it.
- Eyes looked a little too open and too white; iris colour from the picture.
- The large models (landmarks 1.6 GB, direct guess of the head 1.9 GB) were not tried: the small one was enough.

Where it is: `D:\video-studio-out\tools\gnm-src` (repo, its own Python environment, `cache` with the models, `prototype` with the test scripts and
pictures). Order of the scripts: `marks.py`, `fit.py`, `dist.py`, `join.py`. Set `GNM_CACHE_DIR` to that `cache`, `PYTHONPATH` to the repo, and
`OMP_NUM_THREADS=4`: four fits at once without that limit took over three minutes each.

## The test of MakeHuman, TRELLIS and Humanoit, 25 Dec

SAI asked to try all three, see what we are missing, offer them in video-lab, and test the cloth solver.

**MakeHuman.** From words to a film: "an old heavy man with short hair in a work suit and a hat, blue eyes" becomes a GLB in 11 s, gets our clips (walk, talk, blink, point), and talks in a
Godot shot. Clothes follow the body's size and its poses. Lids, lips, teeth and tongue move by 52 named face shapes. Five toes on each foot.
Set right on the way: every material came as see-through; the eyes were covered by a clear shell; hair came through the hat and socks through the trousers; the forearms were held out in front.
Left: small dark specks on the forehead under the hat, clothes are thin sheets, no likeness to a picture.

**TRELLIS**, eight pictures, Tesla T4, 161 to 166 s each. Distance to the true surface, half / 90% of it, in mm, built to true:

| | TRELLIS, 8 pictures | sheet3d, round 64 |
|---|---|---|
| woman | 5.1 / 16.2 | 3.1 / 11.8 |
| police | 5.8 / 19.2 | 3.1 / 13.7 |
| walker | 7.8 / 18.8 | 4.5 / 14.8 |
| doctor | 6.5 / 19.8 | 4.3 / 16.4 |

From one picture the woman is 7.7 / 28.1. TRELLIS was closer on the hands of the woman (8.7 against 13.8) and of the police officer (8.7 against 14.4), not of the walker (18.8 against 7.5).

**Humanoit.** The editor runs on this computer; a new person, a whole outfit in layers and the sliders were tried in it. The export was not: it asks for Epic's agreement, which is each person's own choice.

**Its cloth solver** (NeDO, with a learned step), on a CC0 MakeHuman body with a skirt of our own of 4,080 points, on the processor: hanging still 47 to 51 s; five seconds of walking 148 s.
No point inside the body in any frame checked, cloth stretched by 6% at most, folds and swing that look right. So it works on any body and needs none of Epic's files. It is about 30 times slower than real time here:
good for a bake, not for a live scene. Not compared yet with the plugin's own cloth.

**What we are missing**, seen beside the three:
- lids, lips, teeth and eyes that move, on characters from pictures (the GNM head is the answer);
- relief on clothes, such as the pouches on the police officer's belt; the full length of the woman's hair; flat heels; hands in the right place and size;
- garments that can go from one body to another, with thickness;
- one window to change all this in: `ASSET_EDITOR_PLAN.md`.
