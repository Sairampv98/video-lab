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
| [Mixamo character animations](datasets/mixamo-character-animations.md) | datasets | Adobe's Mixamo terms | local reference only, never in this repo |

Commits below are the ones read on 22 December 2026.
