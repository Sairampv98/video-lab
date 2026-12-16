# ASSETS: third-party files used in renders

Rule: third-party art only if CC0 (Poly Haven, ambientCG, Kenney); fonts only OFL; every item logged here with URL and licence.

## Art (images, textures, 3D models, sounds)

No third-party art (images, textures, 3D models, sounds). Every 3D model comes from the owner's GLB files (ep01..ep03)
or is built by our own scripts (sculta source, three.js and Godot scenes); every sound is generated locally (Kokoro,
Stable Audio).

## Data

| File | Used in | Source URL | Licence | Date |
|---|---|---|---|---|
| assets/third_party/natural-earth/ne_110m_admin_0_countries.json (renamed from .geojson) | catalogue/finn-vox-maps | https://github.com/nvkelso/natural-earth-vector/tree/v5.1.2/geojson | Public domain (Natural Earth terms of use; README.md saved next to the files) | 2026-12-15 |
| assets/third_party/natural-earth/ne_110m_land.json (renamed from .geojson) | catalogue/finn-maps | same | Public domain | 2026-12-15 |

Natural Earth is public domain, which is not the same label as CC0. The owner should confirm it is acceptable (open
question). The finn map skills also pull Esri World Imagery tiles and Wikimedia photos; neither is used.

## Fonts

| Font | Files | Source | Licence |
|---|---|---|---|
| Inter | fonts/Inter-*.otf, @fontsource/inter | https://github.com/rsms/inter | SIL OFL 1.1 (fonts/LICENSE-Inter.txt) |
| JetBrains Mono | fonts/JetBrainsMono-*.ttf (converted from @fontsource WOFF), @fontsource/jetbrains-mono | https://github.com/JetBrains/JetBrainsMono | SIL OFL 1.1 (fonts/LICENSE-JetBrainsMono.txt) |
| Fraunces | @fontsource/fraunces | https://github.com/undercasetype/Fraunces | SIL OFL 1.1 |
| Caveat | @fontsource/caveat | https://github.com/googlefonts/caveat | SIL OFL 1.1 |

Removed: DejaVu Sans Mono (Bitstream Vera licence, not OFL), used earlier in guide terminal images and the first Manim
render; all of those were re-made with JetBrains Mono on 15 Dec 2026.

## Models (generate assets, not shipped)

| Model | Licence | Output credit |
|---|---|---|
| Kokoro 82M (ONNX) | Apache-2.0 | none required |
| Stable Audio 3 small music / SFX (ONNX fp16) | Stability AI Community License (free under US$1M yearly revenue; commercial use needs the free registration) | "Powered by Stability AI" in the description and end card |
| Wan 2.2 TI2V-5B (planned, Colab T4 only) | Apache-2.0 | label clips "AI-generated b-roll" in the edit notes |
| FLUX.1 Schnell (optional, Colab T4 only) | Apache-2.0 | none required; FLUX.1 dev is never used |

## Round 3 (2026-12-15): pilot e01-01 and the guess-the-number test game

### Third-party art

| Asset | Used in | Source | Licence | Checked how |
|---|---|---|---|---|
| Mesh2Motion human skeleton (human/skeleton.glb, manifest hash 1784d9aa20e24dee) | reader_sculta_rigged.glb (e01-01 reader) | https://github.com/Mesh2Motion/mesh2motion-app, commit 342da149 (2026-11-29), static/assets/ | CC0 1.0 | README ("art assets (3d models, rigs, animations) are all licensed under CC0") and LICENSE-CC0.MD in the repo |
| Mesh2Motion animation Interact (interact.glb, 9091ffa013fccc28; source rigs/human/activities/animation-human-interact.blend) | e01-01 reader (reach for the book) | same | CC0 1.0 | same; animations carry no per-file licence field, the repo-wide CC0 applies |
| Mesh2Motion animation PickUp_Table (pickup-table.glb, e766b343577a3f6f) | e01-01 reader (lift and flip) | same | CC0 1.0 | same |
| Mesh2Motion animation Head_Nod (head-nod.glb, 8a44b309edc5c937) | e01-01 reader (look, nod) | same | CC0 1.0 | same |
| Mesh2Motion animation Idle_Listening (idle-listening.glb, baf99e376c145322) | e01-01 reader (idle) | same | CC0 1.0 | same |
| Mesh2Motion animation Idle_Subtle (idle-subtle.glb, 847e794048950496) | e01-01 reader (idle) | same | CC0 1.0 | same |
| Mesh2Motion human variation "base" (display name "Male", by Quaternius; static/assets/human/variations/base.glb, sha256 0f4d69ed8c9a8b7f...) | reader_base_m2m.glb (e01-01 high-poly reader, part I; exported from the Explore page with the full 66-bone human skeleton and the five clips above; export sha256 a0573de73fbc42bc...) | same | CC0 1.0 | dist/api/rigs/human/variations.json: "license": "CC0", "attribution": "Quaternius"; RigConfig.ts gives no other licence for it (default CC0); LICENSE-CC0.MD covers all models, rigs and animations. Attribution is not required; we credit Quaternius anyway |

Mesh2Motion's ready-made character meshes ("variations"): only "base" is used (high-poly reader, part I). Most are CC0,
but some are not and the app labels them per variation in src/lib/RigConfig.ts: Sophia (CC-SA 4.0), Jay, Sintel, Bunny
(CC-BY, Blender Studio) and Carrot (CC-BY, David Revoy); those are not used. The low-poly reader mesh is our own sculta
human, so only the CC0 skeleton and animations are in that GLB. Before using any other variation, check its licence in
variations.json and RigConfig.ts.

Our own (no third-party content): the high-poly dictionary, desk and props (part I, round3/e01-01/hipoly/build_hipoly.py,
built in Blender by script; their textures - leather grain, paper, page lines, oak grain - are drawn by the same script with
numpy, nothing downloaded; the embossed titles use Inter, OFL), every sculta model (round3/e01-01/models/*.sculta: dictionary, desk, props, human),
the phys-presets page simulation, the guess-the-number scene, the Kokoro voice (am_michael), and the Stable Audio
music cue C1 and four SFX (book_thud, page_riffle, tick_soft, page_turn).

### Fonts (round 3)

Inter Regular / SemiBold / Bold (SIL OFL 1.1) copied into round3/pilot/fonts and round3/game-guess/fonts with
LICENSE-Inter.txt; Caveat (SIL OFL 1.1, @fontsource) for the handwritten "quokka?" overlay.

### Tools used in round 3 (run as tools; nothing of theirs ships in a video or the game except the Godot engine)

| Tool | Version | Licence | How used |
|---|---|---|---|
| Godot | 4.8 stable | MIT | engine, Movie Maker renders, web export (engine ships inside the web build; MIT notice needed in the game credits) |
| Godot web export templates | 4.8 stable (web_nothreads) | MIT | SHA512 of the .tpz matches the official SHA512-SUMS.txt |
| cpp-motion-guide (cmg) | studio copy | MIT | previz film (tools/previz2godot/cmg_film) |
| sculta | studio copy | GPL-3.0-or-later | tool only: we run it to write GLB files; its code is not in our output |
| Mesh2Motion | commit 342da149 | MIT (code), CC0 (art) | run locally (static build, 127.0.0.1 only) to rig and export |
| Gator Model Studio | 1.0.1 (marked unstable by its publisher) | MIT | tested in a copy of the pilot project only |
| Blender | 5.3 | GPL-2.0-or-later | tool only (GLB hand edit; part I high-poly models built by script and exported as GLB) |
| Natron | studio copy | GPL-2.0 (with OpenFX plug-ins, GPL-2.0) | tool only (finish: grade, bloom, vignette, grain) |
| Kokoro 82M (ONNX) | as in ENV.md | Apache-2.0 | voice |
| Stable Audio small (ONNX fp16) | as in ENV.md | Stability AI Community License | music and SFX; credit "Powered by Stability AI" |
| Chrome + puppeteer-core | as in ENV.md | BSD-3 / Apache-2.0 | overlay rendering, Mesh2Motion driving, web measurements |

## Join and finish (2026-12-16)

No third-party art was added. The cut sounds (`tools/sfx_cuts.py`) are synthesised from maths, so they need no credit.
Credit lines for the models used in a video (Kokoro, Stable Audio and others) come from `credits.json` through
`tools/captions.py`, which writes them into the video description. Pictures that a person supplies, or that a tool
makes, are listed with `tools/image_source.py` (interface for `supplied`, `owner` and `comfyui`; only `supplied` is
implemented). To print the table lines for this file from an image manifest:

```bash
python -I tools/image_source.py --assets-lines --manifest D:/video-studio-out/images/image_manifest.json
```
