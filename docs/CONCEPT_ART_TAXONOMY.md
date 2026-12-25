# The kinds of characters, props and places we want to be able to build

The user's list ("Concept Art Taxonomy", from a chat of theirs, handed over on 2026-12-24), in our own words. It is the measure for how wide the character
build has to reach: characters first, then props and places. A design can carry several of these marks: a dragon can be aquatic and serpentine, a robot
can be a bird. So they are tags, not folders.

"Built" means that `sheet3d` has a way for it, with its match in `docs/DECISIONS.md`, rows 15b. "Waiting" is row 15b-12. "Not checked" means that nobody
has written down a result for that kind. The sheet3d session keeps this column.

## Characters and creatures (24)

| Kind | Examples | sheet3d | What the Godot plugin adds |
|---|---|---|---|
| Human | fighters, townspeople, adventurers | built | hair, clothes, soft skin, light in the skin |
| Humanoid | elves, dwarves, orcs, giants | not checked | the same |
| Anthropomorphic | animals that walk like people | not checked | fur, clothes |
| Quadrupedal | wolves, bears, four-legged monsters | built | fur, wet fur |
| Avian | birds, harpies | built, 15b-5 | |
| Aquatic | fish, amphibians, merfolk | built, 15b-10 | water |
| Insectoid | beetles, mantises, spiders | built, 15b-11 | |
| Reptilian | lizards, snakes, crocodiles | built, 15b-9 | |
| Draconic | dragons, wyverns, wyrms | built, 15b-5 | fire |
| Tentacled | krakens, octopus-like monsters | built, 15b-11 | |
| Amorphous | slimes, blobs | waiting | soft bodies |
| Elemental | fire, water, earth, wind, ice | waiting | fire, water |
| Undead | skeletons, ghosts, zombies | waiting | torn cloth |
| Botanical | walking plants, fungi | waiting | |
| Eldritch | cosmic horrors | waiting | soft bodies, light in the skin |
| Hybrid | chimeras | waiting | fur |
| Mecha | giant robots | waiting | |
| Android, robotic | artificial people, robots | waiting | |
| Construct | golems, living armour | waiting | |
| Biomechanical | half organism, half machine | waiting | |
| Serpentine | long bodies like snakes | built, 15b-10 | |
| Many-legged | centaurs, six-legged beasts | built, 15b-11 | |
| Floating | beings without legs that hover | waiting | cloth, hair |
| Miniature, swarm | tiny creatures, colonies | waiting | |

### The skeletons, measured on 25 Dec

`sheet3d/devtools/rig_distance.py` compares the automatic rig with the hand-made skeletons of the five CC0 people. Distance of the joints from the
true place in mm, before (round 64) and after the joints were moved (round 65, the same day):

| | walker | doctor | mannequin | police | woman |
|---|---|---|---|---|---|
| shoulder | 66, now 31 | 46, now 15 | 40, now 39 | 33, now 30 | 23, now 7 |
| elbow | 102, now 14 | 92, now 28 | 105, now 14 | 51, now 48 | 87, now 11 |
| wrist | 16, now 17 | 4, now 12 | 17, now 21 | 31, now 26 | 41, now 34 |
| hip | 100, now 25 | 359, now 27 | 88, now 30 | 70, now 42 | 163, now 34 |
| knee | 47, now 17 | 176, now 5 | 70, now 40 | 50, now 34 | 83, now 18 |
| ankle | 31, now 15 | 45, now 23 | 15, now 29 | 28, now 20 | 58, now 43 |

- The aim was 3 cm for every joint: 21 of 30 are within it (6 before), the worst is 48 mm (359 before). What is left is mostly depth: the hand-made joint is not
  in the middle of the leg as the side picture shows it, or (the woman's ankle) lies outside the outline.
- What was changed, in `sheet3d/src/skel.rs`: the elbow is half way to the wrist, not to the fingertips; the hips of a figure with a person's proportions follow the shoulders'
  height, not the place where the outline of the legs parts (a coat, a skirt and the lion's cloth pulled them down to the hem); hip joints are 0.054 of the height
  from the middle; the shoulder is 0.63 of the way out and as deep as the arm; the neck bends from between the shoulders; the ankle is a quarter from the heel; the toes have a
  bone, `toe_l` and `toe_r`. Cartoons with a large head keep hips by the outline.
- The surface is as good as before: the shaping of the body goes by the outline, not by the joints (`skel::trunk`).
- The clips use the toes: in our own walks they stay flat while the heel comes up, and Mesh2Motion's clips for people turn foot and toes each by its own bone. On the walker their walk slides 0.4 %
  of a stride, 1.8 % before.
- Skin weights: with our joint put in the true place, half of the skin that moves lands exactly right. The largest rest is at the hip (up to 7 cm on the woman's skirt).

### UniRig on the T4, tried on 25 Dec

UniRig (`VAST-AI-Research/UniRig` at `6793c66`, code and weights MIT) guesses a skeleton from the shape alone. On a free Colab T4: 8.9 GB of graphics memory, 7 min 54 s for eleven models. It needs Python 3.11, torch 2.5.1,
`bpy` 4.2, `_attn_implementation: sdpa` and `precision: 32-true` in its settings, and an empty stand-in for `flash_attn`, which its makers don't support on a T4. Only the skeleton was tried, not its skin weights. Results and scripts:
`D:\video-studio-out\anim-tests\unirig_2026-12-25`.

- **People:** ours is better now. Within 3 cm: ours 21 of 30 joints, UniRig 16; mean 25 against 32 mm (its nearest joint counted, whatever it is).
- **Animals:** UniRig is better at the legs. Distance of the true joints to the nearest one, in percent of the body's largest size, ours / UniRig:

| | knee (hind) | elbow | ankle, wrist | foot | spine | head |
|---|---|---|---|---|---|---|
| dog | 7.3 / 2.1 | 1.9 / 5.3 | 4.0 / 1.0 | 4.2 / 1.4 | 3.7 / 5.4 | 11.6 / 6.6 |
| fox | 6.1 / 1.6 | 5.1 / 1.5 | 3.4 / 0.7 | 6.6 / 2.3 | 3.4 / 4.2 | 9.5 / 10.3 |
| horse | 9.0 / 2.6 | 4.7 / 0.8 | 4.9 / 0.9 | 7.5 / 1.6 | 6.1 / 2.3 | 5.4 / 1.9 |

- The measure favours whoever has more joints: ours has 20 on each, UniRig 44 on the dog, 21 on the fox, 33 on the horse. The fox is the fairest of the three.
- Our animal legs had three bones in a straight post, and a hind leg has one more bend (the hock). Mended the same day, see below.
- UniRig's bones have no names (`bone_0`, `bone_1` ...), so clips, garment sheets and the plugin can't use them without a step that names them.
- Birds, insects and the other kinds without a build of ours were not compared. UniRig alone on an eagle, a dragon and a T. rex: half of the true joints within 2.2 to 3.1 %; the dragon's worst tenth is more than 27 % off.

### Legs of four-legged animals, mended on 25 Dec

Each leg has four bones now: `fleg_1..4_l/r` (shoulder, elbow, wrist, paw) and `hleg_1..4_l/r` (hip, knee, hock, paw), as a bird's leg already had. The heights are shares of the back's height, and the outline of the side
picture says how far forward each joint is: the hock is the corner in the leg's rear edge, the knee lies 62 % across the thigh where it meets the belly (`animal_leg` in `skel.rs`). The root of the body sits over the hip joints; it used
to sink into the thigh.

Mean distance of the eight leg joints from the hand-made skeleton, in percent of the body's largest size (`sheet3d/devtools/rig_animals.py`). Before and UniRig: the nearest joint, whatever it is; now: the joint of that name.

| | before | now | worst joint now | UniRig |
|---|---|---|---|---|
| dog | 4.1 | 1.7 | 2.8 | 2.6 |
| fox | 5.1 | 1.0 | 1.9 | 2.4 |
| horse | 6.1 | 1.6 | 2.8 | 1.8 |
| cat | 3.8 | 1.5 | 2.1 | not run |
| pony | 7.7 | 2.3 | 4.3 | not run |
| panda | 6.3 | 4.0 | 7.2 | not run |

- The rule was made on the dog, the fox and the horse. Cat and pony were only measured afterwards. The panda led to one more rule (no hip above the line of the spine), so it is no independent check any more; deep, heavy bodies stay the weakest.
- All but the horse have the same skeleton, stretched to fit. The truth is Mesh2Motion's, not an anatomist's: our wrist is a little higher than theirs on purpose, as a real paw's is.
- Clips: the fox's own walk slides 0.2 % of a stride (2.6 % before), the horse's run 1.0 % (4.3 %), its walk 0.3 % (1.6 %); fox and cat in Mesh2Motion's walk, trot and run as before, within 0.2 %. The fox now sits on its haunches; its tail brushes the floor while it sits down.
- Also looked at, without a true skeleton: a drawn beast, and a horse and a fox caught in mid-stride. The joints lie inside the legs.
- Models built before keep their three bones until they are built again. The forest deer has not been built again: its pictures are not on this computer.

## Props (12)

One was tried so far, a chest (container).

Weapons; tools; things that are used up (potions, food, scrolls); containers; furniture; gadgets; artifacts; vehicles; equipment (armour, helmets, bags);
parts of buildings (doors, windows, stairs); things to collect (coins, gems, keys); machinery.

By what they do: can be operated, decoration, can be broken (`FastBreakable3D`), can be collected, can be used, part of the surroundings.

## Places (22)

There are four landscapes and rooms so far; no underwater, volcano, space or city.

- **Nature:** forest, desert, mountains and snow, jungle, underwater, swamp, volcano, alien planet
- **Built:** village, city, castle, temple, space station, ruins, dungeon, interiors
- **Fantasy:** floating islands, crystal world, world of fungi, cosmic dimension, lost civilisation, dream world

## Surfaces and effects

The list also names surfaces (skin and other organic ones, metal, stone, wood, crystal, glass, fabric, liquid, energy), plants and stones, and effects (fire,
smoke, electricity, magic, explosions, portals).

## Tags for one design

Body plan (two legs, four legs, serpentine, winged, amorphous); model in nature (mammal, reptile, bird, fish, insect); archetype (dragon, demon, undead,
elemental, eldritch); properties (fire, water, ice, flying, mechanical).
