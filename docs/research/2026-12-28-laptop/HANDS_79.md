# Batch 79: a hand for every kind of character that has hands (cloud machine, 29 December 2026)

One kit with presets, not 24 meshes. `studio/tools/hand_mesh.py`: the presets are named sets of the 28 sliders on astra's one hand;
`fingers` 3, 4 or 6 takes another mesh made once from it (`studio/assets/hands/make_fingers.py`), and every arm that ends in a hand
bone gets a hand, so four arms get four hands. Fur, scales and skin colour come from the character's material, not from the hand.
A character gets the kit hand only through the `hands` section of its edit file (`docs/CHARACTER_EDIT_FILE.md`), so drawn and
cartoon characters keep sheet3d's hand unless that file asks for the kit.

## The 24 kinds

Answer: **kit** (the kit hand, with the preset named), **sheet3d's own** (what sheet3d makes stays: paws, hooves, wings, fins,
tentacles, or no hands), **missing** (needs a mesh of its own that the kit cannot be bent into; written down, not built).

| Kind | Answer | Preset | Arms, fingers | Notes |
|---|---|---|---|---|
| Human | kit | `man`, `woman`, `child`, `old`, `heavy` | 2 arms, 5 | the kit's own case |
| Humanoid | kit | `elf`, `dwarf`, `orc`, `giant` | 2, 5 (a four-fingered race: fingers 4) | |
| Anthropomorphic | kit | `beast`; a cartoon animal `cartoon_four` | 2, 5 or 4 | claws from the preset, fur from the material; paws on the feet stay sheet3d's own |
| Quadrupedal | sheet3d's own | | 0 | paws and hooves are not hands |
| Avian | sheet3d's own | | 0 | wings; a harpy with arms and hands: kit, `beast` |
| Aquatic | sheet3d's own | | 0, merfolk 2, 5 | fins; merfolk's arms: kit, `man` or `woman`; webbing between the fingers is missing |
| Insectoid | sheet3d's own | | 0 | legs end in claws, a mantis's forelegs are blades |
| Reptilian | kit | `lizard` | lizard people 2, 4 | claws from the preset, scales from the material; lizards, snakes, crocodiles: sheet3d's own |
| Draconic | sheet3d's own | | 0 | claws on wings and feet; a dragon-man with arms: kit, `demon` |
| Tentacled | sheet3d's own | | 0 | tentacles are not hands |
| Amorphous | sheet3d's own | | 0 | slimes and blobs have no hands |
| Elemental | kit | `man` | 2, 5 | the form from the kit, fire, water or ice from the material; an earth elemental's stone hand is missing (see construct) |
| Undead | kit | `zombie` | 2, 5 | ghosts: kit with the material; a skeleton's bone hand is missing: bones without skin, 27 separate parts |
| Botanical | missing | | 2, 3 to 6 twigs | a hand of branches and twigs; the 3 and 6 finger meshes show the way, but bark is not skin |
| Eldritch | kit | `demon`, with fingers 6 | 2 or more, 5 or 6 | where it has hands; tentacles stay sheet3d's own |
| Hybrid | kit | `beast` | as its parts | the human or ape part's hands; paws stay sheet3d's own |
| Mecha | missing | | 2, 3 to 5 | a robot hand is hard parts on hinges, not skin: a mesh of its own, rigid per bone |
| Android, robotic | kit | `android` | 2, 5 | artificial people: smooth, grooves at the joints in the normal map; robots' hands: see mecha |
| Construct | missing | | 2, 4 or 5 | a golem's stone hand and an empty gauntlet (living armour): meshes of their own, rigid per bone |
| Biomechanical | kit | `android`, `demon` | 2, 5 | the organic hand from the kit, the machine parts are missing (see mecha) |
| Serpentine | sheet3d's own | | 0, nagas 2, 5 | a naga's arms: kit, `man` or `woman` |
| Many-legged | kit | `man`, `woman` | a centaur 2, 5; four-armed people 4, 5 | the arms of the human body: one hand on each, four arms four hands; six-legged beasts: sheet3d's own |
| Floating | kit | `man`, `woman` | 2, 5 | spirits and beings that hover with arms; without arms: none |
| Miniature, swarm | sheet3d's own | | 2, 5 or none | too small for the kit's detail; a fairy close to the camera: kit, `child` |

## What was made

- **Presets** (15, on one mesh): man, woman, child, old, heavy; elf, dwarf, orc, giant; zombie; android (grooves round every finger
  joint in the normal map, the new slider `joint_lines`); beast, lizard (fingers 4), demon (claws); cartoon_four. Picture:
  `presets_open_and_fist.png` (video-lab-pictures `track-e/batch79/`), `hand_mesh.py presets` draws it without Godot.
- **Other numbers of fingers**, made once by `make_fingers.py` from the kit (each about 2 MB, with its 4 smaller meshes):
  4 (the ring finger left out, the little finger in its place, the palm narrowed), 3 (ring and little finger left out, the palm
  narrowed to the middle finger), 6 (the hand widened between ring and little finger, a copy of the little finger where it was,
  bones extra_1..3). The left-out finger's hole is closed with a cap and faired: the palm is closed, the only open edge stays the
  cut above the wrist. The bone names stay; the movements skip the fingers that are not there; a sixth finger gets its bones on the
  character (under the hand) and curls as the little one, in astra's movements and in rig_clips' fist, point and grip (hold.py too).
- **Any number of hands**: put() takes every bone hand_* with its arm and fingers; four arms get four hands (test: hand_l2, hand_r2).
- Sixth finger: a cut in the palm and a sewn ring gave two holes, back and front, that did not meet; so its base is closed and set
  4 mm into the widened palm, where the two overlap (no seam shows in the pictures, it is not one closed skin).

## Checked

- Every preset open and as a fist: no joint more out of the skin than astra's own fist, edges stretch within 1.35 times the man's.
- 3, 4, 6 fingers: one open edge (the wrist cut), the left-out fingers have no skin, the fist whole; on the woman in rest, fist,
  point, grip and astra's fist (`woman_six_fingers.png`, `woman_three_four_fingers.png`).
- `tests/test_hand_kinds.py` (presets, the three meshes, four fingers and six on a made-up person, four arms, and this table).

## Open

- The android's grooves are only in the normal map: the desk's picture and the presets picture (no normal map) do not show them.
- Missing meshes: robot and mecha hands, golem and gauntlet, skeleton hand, twig hand, webbed fingers.
- The sixth finger overlaps the palm at its base instead of growing from it.
- sheet3d's own rig has not been seen with four arms; the four-armed test character is made up.
- Three fingers: the palm's little-finger side keeps the narrower crease where the ring and little fingers were; seen from the palm it
  reads as a long fold. Six fingers: in a fist the back of the hand is wide and flat on the side of the sixth finger.
