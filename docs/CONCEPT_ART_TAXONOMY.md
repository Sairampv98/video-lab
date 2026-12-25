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

`sheet3d/devtools/rig_distance.py` compares the automatic rig with the hand-made skeletons of the five CC0 people (round 64). Distance of the joints from the true place, in mm:

| | walker | doctor | mannequin | police | woman |
|---|---|---|---|---|---|
| shoulder | 66 | 46 | 40 | 33 | 23 |
| elbow | 102 | 92 | 105 | 51 | 87 |
| wrist | 16 | 4 | 17 | 31 | 41 |
| hip | 100 | 359 | 88 | 70 | 163 |
| knee | 47 | 176 | 70 | 50 | 83 |
| ankle | 31 | 45 | 15 | 28 | 58 |

- The elbow sits at about two thirds of the arm instead of half. The hips are too low, and on the doctor the legs begin at the hem of the coat. There is no joint for the toes.
- The joints are the fault, not the skin weights: with our joint put in the true place, half of the skin that moves lands exactly right, and what is left is close to the joint.
  So the place to mend is `sheet3d/src/skel.rs`; Sculpta, which makes the weights, comes second.
- Only people were measured. No free animal, bird or insect with a skeleton of its own is on this computer yet, so for the other kinds nobody knows the figure.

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
