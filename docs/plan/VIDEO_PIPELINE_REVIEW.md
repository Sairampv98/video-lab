# Review: video-lab plus nine projects, with sheet3d as the starting point

Date: 2026-12-19. I read the READMEs, licences and some source of each repo. I did not build or run any of them.

## 1. Where sheet3d plugs into video-lab

video-lab already has the right spine: `pipeline.py` runs stages from a `job.json`, checks each stage's inputs and
outputs, and Godot 4.8 Forward+ renders 3D at about 0.1 s a frame on the laptop. The `character_reel` job already
loads sheet3d's girl and monkey GLBs.

The chain I suggest:

1. Scenario text -> cast JSON (SCENARIO_TO_SHEETS.md) -> `sheet3d prompts` -> picture prompts.
2. Image model -> sheets -> `sheet3d build` -> rigged GLB + `_tint.glb` (recolourable parts).
3. Props: `sheet3d` prop mode (sculta) -> GLB, `attach` to a bone.
4. Environment: rootcause (outdoors) and loverocks (rocks) -> GLB, plus rootcause's Godot 4 sky kit.
5. Animation: Godot AnimationPlayer or Blender by hand today; BoneDry later, once it drives our joints.
6. Render: Godot (anything that moves). jolteon optional for stills, thumbnails and static turntables.
7. 2D overlays and diagrams: clipen (SVG) next to the browser methods video-lab already has.
8. Finish: video-lab's existing grade, mix, captions and deliver stages.

A new pipeline stage, `sheet3d`, with inputs (the sheet folder) and outputs (`*.glb`) is all video-lab needs to
call us. It fits the existing handoff checks as is.

## 2. Per project

| Project | Licence | CPU-only Windows? | Verdict |
|---|---|---|---|
| rootcause | MIT | Yes, pure Rust, CI on Windows | **Adopt** for outdoor scenes: trees, terrain, water, sky, 15 biomes. Exports GLB and a Godot 4 kit (`init-kit godot4`). CC0 textures |
| loverocks | MIT | Runs in a browser (WebGL 2); also has a CLI and MCP | **Adopt** for hero rocks and cliffs, GLB with LODs. Overlaps rootcause's rock fracture, so use it only for close-ups |
| jolteon | MIT | Yes, about 1 MB CPU build | **Optional.** Fast stills and path-traced thumbnails. I found no skinning code, so it can't render our rigged characters moving. Godot stays the main renderer |
| clipen | MIT or Apache | Yes, pure Rust, CLI | **Adopt** for diagrams, titles, lower thirds and CAD-style illustrations as SVG/PDF. Helps the "text and fonts" gap you raised on day one |
| nen-icons | MIT | n/a (SVG files) | **Adopt** for the wrapper app's buttons. 256 icons for 3D, video and editor apps |
| bonedry | (assessed in round 8) | Yes | **Later.** It loaded our GLB and added a cape, but its IK didn't move our ball joints and its export dropped the texture. Needs joint mapping work first |
| tinyNeDO | Apache-2.0 | No: WebGPU, needs a GPU | **Skip for now.** Cloth and hair physics in a browser. Revisit with a GPU or Colab |
| coevolution | Apache-2.0 | No: heavy Python, GPU models (SAM 3, MapAnything, MoGe) | **Skip for now.** It does what sheet3d does (pictures to geometry) with AI depth. Worth a Colab test to compare quality, not a laptop tool |
| potemkin3D | Apache-2.0 code | Needs paid image-model APIs and a WebGL viewer | **Skip.** Generation is paid, and the output is painted backdrops, not engine scenes. 423 MB |

## 3. What video-lab has and is still missing (corrected 2026-12-19, 21:15 IST)

My first version of this section came from an older review file in the repo and was wrong. The repo now has
`join.py`, `transitions.py`, `plan_timeline.py`, `captions.py`, `mix.py`, `grade.py` and `deliver.py`, plus three
two-way bridges:
- Shotcut timeline: `editor_export.py` / `editor_import.py` (edits in Shotcut flow back into the scene list).
- Vector art: `vector_bridge.py` with VectorCraft and AniCraft (edited drawings sync back by anchor ids).
- Shot spec to Godot: `previz2godot` (one way only: spec -> .tscn; edits made in Godot do not flow back).

Still missing for a script-to-video run with editable project files:
1. Godot animation and camera edits flowing back into the shot spec (today one way).
2. A VFX layer with its own project file.
3. A step that builds characters and props from pictures (sheet3d) and environments (rootcause).
4. Environments from pictures (nothing does this yet; rootcause is procedural).
5. One script template that also lists every character, prop and environment with its picture prompt.
6. Emotional narration with no GPU is untested (audio.cpp + Qwen3-TTS on CPU).

## 4. Suggested order

1. Add a `sheet3d` stage to pipeline.py and a Godot scene template that loads a character, a prop and a rootcause world.
2. Add rootcause (outdoors) and clipen (titles, diagrams).
3. Build video-lab's join/transition stage and captions stage.
4. jolteon for thumbnails; nen-icons when the wrapper app gets its UI.
5. BoneDry once its joints drive our rig; tinyNeDO and coevolution only on Colab or a GPU.
