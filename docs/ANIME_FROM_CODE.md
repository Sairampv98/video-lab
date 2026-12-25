# Anime from code: what the seeconever repos do, and the batches that would let video-lab do it

25 Dec 2026, on the cloud machine (4 CPUs, 16 GB, no GPU). SAI asked how video-lab could make films like the eleven repos below.
Each was cloned into its own empty folder outside our repo and read as notes: nothing was run, and no code or picture was copied.
Their films were not rendered here, so the speeds quoted are their own (an RTX 2060), not ours. This page is in my own words.

## The eleven repos, one line each

| Repo | What it is | How it is made | Licence |
|---|---|---|---|
| ame | 50 s anime short: frozen rain in a neon alley, every drop a lens | one three.js r160 page, an "anime look kit" (cel characters, painted background), synthesized sound | MIT |
| todai | 60 s: a lighthouse keeper in a sea of clouds lights a lost airship | the same kit; storm, god rays, a glowing character | MIT |
| hayate | 58 s: a delivery chase through a neon city with hundreds of drones | the same kit plus speed smears, wet-road reflections, brush lettering end card | MIT |
| megaclawd | 82 s: a mecha rises from the sea and bursts a meteor | an earlier version of the pipeline: colour plus a data buffer (normal, depth, material), ink lines, a mirrored sea | MIT |
| ryu | 76 s: an island turns out to be a dragon; storm, flight, cloud sea | the same as megaclawd; a forest that ripples like fur | MIT |
| one-light-bulb | 20 s loop: 272 felt helpers build a tower to screw in a bulb, 253 lamps wake | three.js; a shop modelled and baked in Blender by script; 16 to 36 exposures a frame for blur and focus | MIT |
| still-life | 18 s loop: a portrait's sitter climbs out, crosses a woodblock wave and a mosaic | three.js; oil strokes, woodblock printing and cut-stone mosaic made in code; paintings lit as real canvases | MIT |
| skyfray | a browser battle-royale game, not a film | three.js and Blender | **no licence file for the game** (only three.js and meshoptimizer's), so all rights reserved; also close to a well-known commercial game, so nothing to take |
| byebye | a list of 67 free, open source replacements for paid AI tools | a Python script builds the README from a JSON list | CC0 |
| motion-studio | a Claude Code skill for films made with code, and a wall of 18 libraries | a SKILL.md, a "what gives a computer picture away" table, two helper scripts | MIT |
| anime-studio | a Claude Code skill that picks one of 18 repos for each anime job | a SKILL.md and a table of 18 repos with their GPU needs and licences | MIT; the 18 sample clips are other people's, credited, so not ours to use |

All seven films share a main character, Clawd, which is Anthropic's mascot. Their MIT licence covers the code, but we should make
our own characters (sheet3d) and not reuse that model or design.

## How the films are made (the parts that matter for us)

- **Every frame is a pure function of its time.** No random numbers without a seed, no clock, nothing carried between frames, so frames
  render in any order and a stopped render resumes. video-lab already works this way (`capture.mjs`, `shot_driver.gd`'s `shot_time`).
- **Cel characters on a painted background.** Every material writes a mask: background or clean cel layer. The background goes through
  an anisotropic Kuwahara filter (flat, brushy patches like gouache) with paper and pigment texture; characters get three hard tone
  bands, a broken terminator, a 3 px ink line and a small shaped highlight. A "palette lock" keeps a character's colour under coloured light.
- **On twos.** Characters move at 12 drawings a second while the camera, rain and flicker change every frame.
- **The finishing passes:** god rays from practical lights, bloom only on lights, halation, split tone, vignette, grain.
- **The lens:** one-light-bulb and still-life average 16 to 36 renders a frame for motion blur, depth of field and soft shadows.
- **Effects driven by one clock:** one rain clock moves every streak, splash, ripple and the freeze; one function wakes every lamp.
- **Sound is synthesized, no samples:** a rain bed, piano, bells and foley made in code, each placed from the film's own list of
  events, mastered to -14 LUFS.
- **Checks before every render:** a labelled key-frame sheet with brightness, saturation and the hero's hue; a script that poses every
  second frame and tests that bodies don't pass through each other; a pass over the encoded film for blank, identical and
  near-duplicate frames and jumps at cuts; a loudness and true-peak report.
- **Delivery:** besides the MP4, one self-contained HTML file that plays the film live with the sound inside.

## What video-lab has, and what is missing

| Need | video-lab today | Missing |
|---|---|---|
| Same time, same picture | yes: `capture.mjs` seeks pages; Godot is byte-for-byte the same per frame (`docs/FILMS_FROM_CODE.md`) | nothing |
| 3D scenes, characters, rigs, clips | Godot 4.8 shots from `script3d.py`, sheet3d characters, `rig_clips.py` | nothing for this |
| Cel shading with ink lines | M04 "three.js toon" for diagrams only; Godot looks are plain, pretty, outdoor, ids | a cel look for Godot shots: tone bands, ink, highlight, palette lock |
| Painted background | none | a mask pass and a Kuwahara paint filter on the background only |
| Animation on twos | none | characters held two frames, camera and effects on ones |
| Bloom, grain, vignette, split tone | yes: `grade.py` (CPU, numpy) | halation, god rays |
| Rain, meadow, fog | `rain.gd`, `meadow.gd` in the Godot add-on; volumetric fog | the freeze (one clock that can stop), drops as lenses |
| Many renders a frame (blur, focus) | planned in `docs/FILMS_FROM_CODE.md` (the macro camera) | the averaging step |
| Speed lines, impact frames | none | a post pass for action shots |
| Neon and painted lettering | captions and titles (`captions.py`, M12 kinetic type) | glowing tube signs in an invented script, brush lettering for an end card |
| Synthesized sound | `sfx_cuts.py` makes its own effects; Stable Audio when present; mix at -14 LUFS | a small synth for a score and foley placed from the shot list |
| Checks | `film.py` (same time twice, motion), `script3d.py verify` (black frames, silence, loudness) | identical and near-duplicate frames, jumps at cuts, a key-frame sheet with numbers, body overlap per frame |
| Painting media (oil, woodblock, mosaic) | none | a large piece of work; later |
| Crowds of hundreds | none | instanced characters driven from time alone; later |
| A self-contained HTML player | none | low value for YouTube; leave out |

**The big caveat is the GPU.** Their films render at 0.2 to 1 s a frame on an RTX 2060 and their tools refuse a software renderer.
SAI's laptop and this machine have no graphics card. So the plan keeps the 3D in Godot, which already renders on the CPU here
(about 1.3 s a frame at 540p for a meadow), and does the paint filter in numpy beside `grade.py`. Expect drafts at 540p first.

## The plan: batches in the style of CLOUD_BATCHES.md, by value

Same rules as `docs/CLOUD_BATCHES.md`. None of this is in that table yet: on SAI's yes they become batches 15 onwards. The Godot
plugin (`studio/tools/tinynedo`) stays untouched; a new look goes in its own file beside `shot_look.gd`, which gets only the call.

| No. | Batch | Size | Needs |
|---|---|---|---|
| A1 | A cel look for Godot shots | M | |
| A2 | The mask pass and a painted background | M | A1 |
| A3 | Characters on twos | S | |
| A4 | Checks for a finished film | S | |
| A5 | A small synth for score and foley | M | |
| A6 | Speed lines and impact frames | S | A2 |
| A7 | Neon signs and brush lettering | M | |
| A8 | Rain that stops | S | |
| A9 | The "what looks fake" list in the film skill | S | |
| A10 | A 10 s anime test film at 540p | M | A1 to A4 |

**A1. A cel look for Godot shots.** New `look anime` in a new file beside `previz2godot/godot_addon/shot_look.gd` (which only gets the
call). Character materials get a toon shader: three hard tone bands from the light, a slightly broken edge between them, a small
shaped highlight, and an ink line by an outer shell drawn back-faces-only in dark ink, about 3 px at 1080p. A per-character "keep
this colour" setting limits how far coloured lights shift it. *Done when* a lit sphere renders with at most three tone values plus
ink (counted in the test), an ink ring of the right width, and the other looks give the same pictures as before.

**A2. The mask pass and a painted background.** Render the existing alpha pass (`--pass alpha`) with characters only, then a new
`studio/tools/paint.py` (numpy, CPU) runs an anisotropic Kuwahara filter on the background pixels only, adds a paper texture and
slight pigment variation, and leaves characters sharp. A step in `grade.py`'s order, off by default. *Done when* in the test the
background's small detail drops (fewer edges per area) while the character's pixels are unchanged, and a 540p frame takes under 5 s.

**A3. Characters on twos.** A setting `on_twos: true` in the script: character clips sample time rounded down to 1/12 s, while the
camera, rain and fog keep every frame. Done in our own scene-building code, not in the plugin. *Done when* character bones are the
same in frames 2k and 2k+1 and the camera differs.

**A4. Checks for a finished film.** Add to `film.py`: identical and near-duplicate frames, brightness jumps that are not at a cut,
blank frames, and a key-frame sheet with each key's brightness, saturation and one named character's hue (from the mask). Loudness
and true peak already come from `script3d.py verify`. *Done when* a test video with a repeated frame and a flash is caught, and a clean
one passes.

**A5. A small synth for score and foley.** New `studio/tools/synth.py` (numpy only): a few instruments (soft piano, bell with
inharmonic partials, pad, rain bed, noise hits), notes from a short score in JSON, and foley placed from the shot list's events, then
the existing mix at -14 LUFS. Free of any model or sample library. *Done when* the same score makes the same WAV byte for byte and a
bell lands within 10 ms of its event.

**A6. Speed lines and impact frames.** A post pass in `paint.py`: radial or directional smear on the background from the camera's
motion, and an impact frame (two or three frames of high-contrast ink on a flat colour) at a named event. *Done when* the test shows
smear along the motion and none across it, and the impact frames fall on the event.

**A7. Neon signs and brush lettering.** A set piece "sign" in `script3d.py`: lettering in an invented script drawn to a texture, a
white core, a coloured tube, a glow, and light cast on nearby surfaces; a flicker seeded from time. A brush-lettering end card drawn
stroke by stroke as a page through `capture.mjs`. No real brands and no fonts beyond our own. *Done when* the sign lights its wall and
the end card's strokes appear in order.

**A8. Rain that stops.** Give `rain.gd` a freeze: one time where drops stop in a wave running out from a point, with a small
overshoot, and a time where they fall again. The drops are already worked out from time alone, so this is a change to the clock they
read. *Done when* drops before the wave move and drops behind it stand still, the same at any frame order.

**A9. The "what looks fake" list in the film skill.** Our own short checklist (light first, then contact, scale, material, camera,
effects) in `.claude/skills/film/`, with the habits: shrink the frame, turn it grey, flip it. Written fresh, not copied. *Done when*
the skill names the list and the desk links it.

**A10. A 10 s anime test film at 540p.** One shot of our own characters in an existing place with A1 to A4 on, rain, a synthesized
bed, and the checks. Only after SAI's yes to the look from A1 and A2. *Done when* the film passes A4's checks and SAI has looked at it.

### Not in the plan, and why

- **The 18 repos of anime-studio:** most need an NVIDIA card (RIFE advised, Video2X, See-through, Wan2.2, ComfyUI, AniSora, ControlNet,
  ACE-Step advised). Watch the licences: Video2X is AGPL-3.0; style2paints' app and models are all rights reserved; AI Anime Series is
  partly CC BY-NC 4.0 (no commercial use) and its clips need a paid video service; ComfyUI and MCP for Blender are GPL-3.0 tools.
  RIFE (MIT) and GPT-SoVITS (MIT) could be tried on a free Colab T4 later, like M18. The licences are as that repo's table states them.
- **The 18 libraries of motion-studio:** we already use three.js, Lottie, and our own versions of several; Tone.js (MIT) would only
  matter for a browser score, and A5 does it in numpy.
- **Oil, woodblock and mosaic (still-life), crowds of hundreds (one-light-bulb):** large, and GPU-hungry as they are built there.
  Worth a page of their own after A10.
- **The live HTML player:** a nice extra, but our films go to YouTube as MP4.
- **Copying code:** none is copied. Their code is MIT, so a later batch could reuse a piece with its licence notice, but only on SAI's yes.
