# Kaminos

- Code: https://github.com/lyonsno/kaminos, commit `902b168473c639b311616779795448e6f70ced93` (14 December 2026)
- What it is: a WebGPU workbench for generative 3D in the browser. `models/unimate` is its port of UniMate.
- Licence: the npm package `@kaminos/unimate-webgpu` is MIT. The repo has no licence file at its root, only
  `LICENSES/` for third parties, so ask before copying code from outside that package.
- Used for: reading how the packed weights are laid out, and checking our CPU port against a clip it published. The noise
  function `browser_noise` in `studio/tools/unimate_cpu.py` follows its seeded generator, so the same seed can be compared.

Credit line: UniMate WebGPU port: Kaminos (lyonsno).
