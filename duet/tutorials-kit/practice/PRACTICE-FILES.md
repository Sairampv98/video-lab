# Practice files

| File | What it is | Licence |
|---|---|---|
| `blender/e01-01_anim.blend` | Ready-to-animate Blender 5.3 scene: the rigged reader (66 bones, five three-bone fingers per hand), desk, props, the dictionary with a hinged cover and six hinged pages, the shot camera, 24 fps, frames 0 to 693. Arm IK controls `IK_Hand_R` and `IK_Hand_L` sit at the pinch point between thumb and index tip; `Pole_Elbow_R` and `Pole_Elbow_L` aim the elbows. Pose assets `Hand_relaxed`, `Hand_pinch`, `Hand_point`, `Hand_flat`. Contact empties `Grip_Cover`, `Grip_Page_01` to `Grip_Page_06`, `Entry_*`, `Rest_*`. Timeline markers: 66 `vo:` word markers, `grab_cover`/`release_cover`, `grab_page_01` to `release_page_06`. The action `e01-01_reader` holds only the rest pose. The voice-over was linked by an absolute Windows path, so relink it to `audio/e01-01.wav` (**File > External Data > Find Missing Files**, or the sequencer strip's path). | Ours; the reader's body is CC0 (Quaternius, via Mesh2Motion) |
| `models/dictionary.glb`, `desk.glb`, `props.glb` | High-poly models, with named objects and pivots (for example `Book_Cover`, `Book_Page_01`) | Ours |
| `models/reader_base_m2m.glb` | The reader's body rigged with the Mesh2Motion human skeleton | CC0 (Quaternius body, Mesh2Motion rig) |
| `audio/e01-01.wav`, `e01-01.timing.json` | 25.8 s voice-over (Kokoro, voice `am_michael`) and its per-word timings | Ours |
| `natron/frames/plate_*.png`, `overlay_*.png` | One 1920x1080 frame of the 3D plate and of its transparent 2D overlay, for compositing | Ours |
| `natron/frames/tA.png`, `tB.png` | Two frames for building a dissolve by hand | Ours |
| `natron/natron_graph.py`, `comp.py`, `looks/*.json` | Our scripted Natron comp graph (Read, Grade, bloom, overlay Merge, vignette mask, grain, Write) and its two looks | Ours |
| `friction/clip_a_desk.mp4`, `clip_b_maths.mp4` | Two 6-second 720p clips with sound, for a hand-built transition | Ours |

The fonts in `../fonts/` are Inter and JetBrains Mono, both under the SIL Open Font License (licence files included).
