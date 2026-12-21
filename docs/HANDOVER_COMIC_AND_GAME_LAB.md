# Hand-over: what comic-lab and game-lab can take from video-lab (decisions 8 and 9)

comic-lab and game-lab are built in their own repos. They start from this repo instead of finding everything again,
and this page is the text to pass to the LLM that builds them: what exists here, where it is, and how well it works.
That LLM decides what to copy, adapt or leave. Nothing here asks for a particular design.

Read these first, in this order: `docs/DECISIONS.md` (what SAI has decided and why), `docs/GET_EVERYTHING.md` (every
tool with its source, licence and setup), `studio/VIDEO-LLM-INSTRUCTIONS.md` (how an LLM drives this repo) and
`studio/DRIVING.md` (the same steps for an LLM inside the app or in a clone).

## Shared by both

| Piece | Where | What it does | How well it works (21 Dec) |
|---|---|---|---|
| Character pictures to a rigged 3D model | `sheet3d/` (Rust), `sheet3d/prompts/CHARACTER_SHEET_PROMPT.md`, `studio/tools/script3d.py` (`models` step) | An image model draws a character sheet from the prompt (front, sides, back, 45-degree views, optional hands and base body); sheet3d builds a watertight model with a skeleton, a texture from the pictures and finger bones | Two-legged characters build in about 30 s on a CPU. Four-legged ones keep legs and antlers since 21 Dec; their bodies are still boxy from above. Faces are painted, not sculpted |
| The prompt for character pictures | `sheet3d/prompts/CHARACTER_SHEET_PROMPT.md` | The words to give an image model, with the fixes for its usual mistakes | Rounds of SAI's own pictures went into it; it names each view's file |
| Face, jaw, eyes and bone edits | `studio/tools/bones.py`, `projects/*/bones/*.json` | Finds the eyes and mouth, adds a jaw and eye bones, reweights the head; a JSON spec a person can edit | Works on people, a cyclops, a lion and a deer |
| Animation clips | `studio/tools/rig_clips.py` | Idle, three walks, turn on the spot, talk, point, blink, made from the skeleton alone | Heel-to-toe walks with knee give; four legs walk too |
| Clothes and hair as separate pieces | `studio/tools/layers.py`, `studio/LAYERS.md` | Splits body, clothes and hair on the same skeleton, from a base-body picture set or the model's colour parts | Textured models keep their colours since 21 Dec. Cloth simulation (BoneDry) is not joined yet |
| Materials | `studio/tools/materials.py`, `studio/MATERIALS.md`, `studio/comfy/workflows/` | Tileable PBR maps from MaterialCraft, or from ComfyUI (Tatami PBR, CHORD, StableMaterials) | MaterialCraft tested here; the ComfyUI paths are plumbing only, untested without a GPU |
| Picture-to-3D and text-to-3D generators | `studio/tools/gen3d.py`, `studio/gen3d/backends.json`, `studio/GEN3D.md` | TripoSR, Stable Fast 3D and others, found when their weights are pasted in a folder; picks CUDA, ROCm, XPU, MPS, NPU or CPU | Wiring tested with stand-ins; no real weights here |
| Hand edits in Blender, both ways | `studio/tools/model_edit.py` | Opens the built model in Blender; every save writes the GLB back; works without a window through `bpy` | Round trip tested with `bpy` 5.3.1 (bones, colours and face joints survive) |
| Places | `studio/tools/script3d.py` (`env` step), rootcause, loverocks (`studio/tools/loverocks_export.mjs`) | Terrain, trees, rocks and sky from a few words in the script | Forest clearing and an old well built here |
| Voices | `studio/tools/voice.py` (Kokoro) | Narration and character lines, timed per scene | Used in both sample videos |
| Music and sound effects | `studio/tools/sa_audio.py`, `sa_library.py` (Stable Audio 3 Small) | A music bed and effects from words | SAI kept both; the licence asks for Stability AI registration before earning |
| A CC0 sample character | `studio/projects/cc0_sample/` | Eight sheet pictures of a CC0 model, to try every step without anyone's own pictures | Builds in about 30 s |
| Review desk | `studio/tools/review_desk.py`, `studio/tools/review_desk/desk.html` | A page that shows each step's output, opens it in the right editor (Blender, Godot, Audacity, SoundCraft, FilmCraft, VectorCraft, MaterialCraft) and reruns from there | Used by SAI on Windows |
| An LLM driving every step | `studio/tools/driver.py`, `studio/DRIVING.md` | Optional: an LLM inside the app, or any command-line LLM in a clone, runs, approves and fixes steps the same way | Tested with a stand-in LLM |
| Pipeline runner | `studio/tools/pipeline.py`, `projects/*/job.json` | Steps with inputs and outputs, reruns only what changed, a status board | Every sample runs on it |

## Mostly for comic-lab

| Piece | Where | Why it may help |
|---|---|---|
| Layered SVG pictures, editable in VectorCraft and synced back to code | `studio/tools/thumbnail.py`, `studio/tools/vector_bridge.py`, `studio/THUMBNAILS.md`, `studio/VECTOR-SYNC.md` | A comic panel is a layered picture with words: the same two-way path between an LLM's code and a person's edits in VectorCraft |
| Poses from the rig | `studio/tools/rig_clips.py`, `studio/tools/previz2godot/` | A character posed from its clips and rendered from any camera gives a consistent panel figure |
| Captions and lettering | `studio/tools/captions.py`, `studio/fonts/` | Word timing and font handling, a start for speech balloons |
| Shot types and cameras | `studio/tools/script3d.py` (`SHOTS`: establishing, wide, two-shot, medium, close, over the shoulder, orbit) | The same framing words a comic script uses for panels |

## Mostly for game-lab

| Piece | Where | Why it may help |
|---|---|---|
| Godot scenes, both ways | `studio/tools/previz2godot/` (`previz2godot.py`, `godot2spec.py`, `EDITING.md`), `studio/tests/test_godot_twoway.py` | Scenes written from a script and read back after a person edits them in the Godot editor |
| Rigged GLB characters with named clips | the `models` step output | Ready to drop into Godot with an AnimationTree |
| Turn on the spot, walk speeds | `rig_clips.py` | The clips a playable or non-playable character needs first |
| Places as GLB | `env` step, rootcause, loverocks | Level blocking from words |
| Mesh2Motion notes | `studio/catalogue/mesh2motion/` | CC0 rigs and about 250 CC0 animations, run locally |

## Things that did not work, so neither repo spends time on them again

* Angled pictures that disagree with the front and side ones carve thin parts away: four-legged builds use them for
  colour only (`sheet3d/src/build.rs`, the `AGREE` check).
* Generated 45-degree views rarely agree on where the feet stand: two-legged builds let them shape only the part above
  the knees.
* The humanoit tool needs Epic MetaHuman files; only its MIT eye-motion and retarget code is reusable.
* GPU-only steps are plumbing here; this repo is tested on a CPU.

## Rules this repo keeps that the sister repos may want too

* Open-source tools only; CPU first.
* A person's own pictures never go into git (`projects/*/pictures/` is ignored; the CC0 sample is the exception).
* Every fix on a branch, never straight on main.
* Each tool's licence and source are listed in `docs/GET_EVERYTHING.md` before it is used.
