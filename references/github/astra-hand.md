# astra-hand (3D Hand Modelling $10 - $500)

- Code: https://github.com/petergpt/astra-hand, commit `7be9becab8ea78a50ce5594f9100606ff50e9790` (27 December 2026)
- What it is: one human right hand with forearm, written by an AI model in C++20 and refined five times (versions 1 to 6). Each version is a
  distance field of capsules and ellipsoids in millimetres, ray traced on the CPU, with its own skin, nails, tendons, veins, light and props
  (foam ball, coin, two steel balls, pen). Eight movements of 96 frames at 24 fps: finger wave, rock-paper-scissors, snap, squeeze a foam ball,
  flip a coin, roll two balls, spin a pen, walk a coin over the knuckles. A WebGL viewer turns the same field into a mesh with 17 bones.
- Licence: MIT ("Copyright (c) 2026", no name). No models, weights or data: everything is code. The viewer's release zip (assets, films) was not
  fetched. May we sell films, comics and games made with it? The MIT licence allows it; keep the licence text with any code we port.
- Limits: one hand, one size, one skin; right hand only; the poses are written as code for these eight movements, not a pose library; contacts
  (pads, foam) are solved per frame in the field and are lost in a mesh.
- For us: the poses of 15 finger links per frame map one to one onto our Mesh2Motion finger bones; the viewer's way (field -> rest mesh ->
  17 bones) gives a skinned GLB that plays in Godot. Tested 28 December 2026: `docs/research/2026-12-28-face-hand/REPORT.md`.
- Status: run and tested, nothing wired in. Verdict USE PARTS: the joint poses of the eight movements and the rest mesh, ported or exported
  by our own tool; the skin shading as a Godot shader is an idea, not tried.

Credit line: Hand poses and hand shape: astra-hand (petergpt, MIT).
