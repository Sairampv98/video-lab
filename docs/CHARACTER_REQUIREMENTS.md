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
| Toes that move | GNM Body has one joint for all toes; the MakeHuman skeleton has a chain for each toe | bones counted, not tried on a character |
| Clothes, shoes, belt, accessories | pictures of each piece alone, shells over the body (plugin session, first proof: the cyclops) | works; MakeHuman's CC0 wardrobe is the reserve |

## The list, checked

| Tool | Licence | Verdict |
|---|---|---|
| **Google GNM** (the list calls it "Google Genome") `google/GNM` `69a73d4`, models `gnm-v4`, `glr-v4`, `gmr-v4` | Apache-2.0, code and models | **Use it.** Runs on the CPU |
| **MakeHuman / MPFB** 2.0.18 | program GPL-3.0-or-later, core assets CC0, no claim on what is exported; some extra asset packs are CC-BY | Reserve. Runs in Blender 5.3 without a window: a person in 1.8 s, 1,477 shape files, a skeleton of 163 bones with each toe and a jaw. It has no fit to pictures. The clothes pack (281 MB) was not tried |
| **humanoit** `azakhary/humanoit` | MIT, but the characters are Epic's MetaHuman files | Not used, as decided on 20 Dec; the reason still holds. Its eye-motion code (MIT) stays useful for glances and blinks |
| **VRoid Studio** | closed source; what it exports may be sold | Not used: anime only, made by hand in a window. Not installed |
| **TRELLIS** | see `DECISIONS.md` | Stays on the later list as a second opinion on shape. Such models give one lump without lids or a mouth |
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
