# References

Projects, models and data that SAI asked us to look at, so they can be credited. One file each, in the folder for where it
lives. These are notes and links: no third-party code, weights or clips are copied here.

"Used" means something in this repo depends on it or was ported from it. "Read" means we looked and took nothing.

| Reference | Folder | Licence | Status |
|---|---|---|---|
| [UniMate (code)](github/unimate.md) | github | MIT | used: ported to the CPU in `studio/tools/unimate_cpu.py` |
| [UniMate WebGPU pack (weights)](huggingface/unimate-webgpu.md) | huggingface | CC BY-NC 4.0, not for commercial use | used: downloaded, not in the repo |
| [Kaminos](github/kaminos.md) | github | npm package MIT; no licence file at the repo's root | used: its published clips check our port |
| [Mesh2Motion](github/mesh2motion.md) | github | code MIT, models, rigs and animations CC0 1.0 | fox, bird, dragon and kaiju clips retargeted, and 30 of the 249 human ones |
| [BoneDry](github/bonedry.md) | github | MIT (its README says MIT or Apache-2.0) | read |
| [AnyWater](github/anywater.md) | github | MIT | its splash method is used in `contacts.py`; the ocean fits, not wired in yet |
| [tinyNeDO](github/tinynedo.md) | github | Apache-2.0 | read: candidate for cloth and soft things |
| [Gait Motion and Gait Motion Lab](github/gait-motion.md) | github | MIT | read: walking and running from formulas, candidate for anim3d and as training data |
| [GNM (Google)](github/gnm.md) | github | Apache-2.0, code and models | used: the head in `studio/tools/gnm_head.py`; body, GMR, mapper tested 28 Dec |
| [Scenario for Blender](github/scenario-blender-plugin.md) | github | GPL-3.0-or-later, paid online service | read: ideas for the scene builder only |
| [Conceptual Smooth Rigging](github/conceptual-smooth-rigging.md) | github | none found | read: ideas for anim3d, copy nothing |
| [Motion Lab](patch/motion-lab.md) | patch | "MIT, LicenseRef-Patch", second part not read | read: candidate for motion from video |
| [Mixamo character animations](datasets/mixamo-character-animations.md) | datasets | Adobe's Mixamo terms | local reference only, never in this repo |
| [face-3d-skill](github/face-3d-skill.md) | github | MIT; fetches ICT-FaceKit (MIT) and MediaPipe models (Apache-2.0) | tested: rebuilt our made-up GNM head to 0.4 / 0.9 mm from two films; nothing wired in |
| [astra-hand](github/astra-hand.md) | github | MIT | tested: hand poses and a skinned GLB on our bone names, by our own export; nothing wired in |

Commits are the ones read on 22 December 2026, and on 28 December for the four rows that name anim3d, the scene builder or motion from video, and for the face and hand rows.
