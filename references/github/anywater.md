# AnyWater

- Code: https://github.com/apekshik/anywater, commit `071bc0677d5ba1b7ea256d70b07f2433492bf678` (21 December 2026)
- What it is: one ocean drawn by Three.js, Blender and Unreal Engine, with a beach, an underwater dive and splashes.
- Licence: MIT, copyright (c) 2026 Apekshik Panigrahi. Its `web/vendor/sea.js` has parts from Ultra Water (MIT, copyright
  (c) 2026 Humpalumps) and Hash without Sine (MIT, copyright (c) 2014 David Hoskins). Keep all three notices.
- Used: its way of making a splash, written again in numpy for `studio/tools/contacts.py`: a sheet of water whose triangles
  go where neighbours part, drops with drag drawn out along their speed, foam that fades where drops land
  (`interactions/physics.mjs`, `interactions/demo.js`, `shoreline/impact/`). None of its files are in this repo.
- The ocean itself: read, not wired in. It suits the Three.js page method: `?capture` steps the sea by exactly 1/24 s a frame.
  To solve first: frames only run forwards, the spray uses `Math.random()`, and it was written for Three.js r180.

Credit line for a splash: Splash after AnyWater (Apekshik Panigrahi, MIT).
Credit line for the ocean: Ocean: AnyWater (Apekshik Panigrahi, MIT), with parts of Ultra Water (Humpalumps, MIT).
