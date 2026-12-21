# Materials on models (MaterialCraft, ComfyUI, folders of maps)

sheet3d paints its models with the colours of the pictures. A **material** adds the surface on top: a colour map, a
normal map (the bumps of a weave or of leather), roughness, metal, height and ambient occlusion, tiled over a piece of the
model. With clothes and hair split off (`studio/LAYERS.md`), the shirt can be woven cloth and the belt leather while
the skin stays painted.

Choose it on the review desk's **Models** page (a row of Materials under each character and prop), or in the script:

```json
{"id": "cyclops", "kind": "biped", "height_m": 2.4,
 "materials": {"clothes": {"from": "materialcraft", "file": "materials/woven_cloth.sbs", "tile": 0.12},
               "hair":    {"from": "comfyui", "workflow": "stable_materials_text", "prompt": "coarse black hair, matted"},
               "body":    {"from": "maps", "folder": "materials/green_skin"}}}
```

The pieces are `body`, `clothes` and `hair` for a split character, `model` for the whole of anything else. `tile` is
how many metres one copy of the material covers (default 0.3); `"tint": false` drops the painted colours from under the
map (by default they tint it, so a grey cloth map takes the shirt's own brown). The models step makes the maps, puts
them on, and keeps them by setting in `work/materials/`, so they are made again only when the setting or its file
changes. A material that can't be made is left off with a warning; the model stays painted.

sheet3d models have no texture coordinates, so the piece gets box-projected ones: each triangle takes the plane it faces
most. That tiles cloth, leather, stone and wood well; a printed pattern will show seams where the planes meet.

## MaterialCraft (MIT or Apache-2.0, runs on a CPU)

A node-based material designer (getartcraft.com/apps/materialcraft). Make a material in it, save the `.sbs` (or publish a
`.mcmat`) in the video's `materials/` folder, and choose it. The desk's **Edit in MaterialCraft** button on the model
opens that file; save it, press Run on / re-render, and the models step exports the new maps. `studio/materials/starter_pbr.sbs`
is an empty PBR graph to start from (`materialcraft-cli new pbr x.sbs` makes the same).

Settings: `MATERIALCRAFT_CLI` (the command line, `materialcraft-cli`) and `MATERIALCRAFT` (the app) in `studio.env`.
Windows: the release's `materialcraft-cli.exe` and `materialcraft.exe`. Linux here: built from source,
`cargo build --release -p materialcraft-cli` (about 7 minutes).

## Folders of maps

Any folder in `materials/` with pictures whose names say what they are: basecolor (or albedo, diffuse, color), normal,
roughness, metallic (metalness), height (displacement), ao (ambient occlusion). CC0 materials from ambientCG or Poly
Haven work as they are downloaded. Use OpenGL-style normal maps (ambientCG's `_NormalGL`).

## ComfyUI (on your computer, your GPU)

The studio sends ComfyUI the job and brings back the maps (`tools/comfy.py`); it never installs or starts ComfyUI. Start
ComfyUI yourself (it listens at http://127.0.0.1:8188; set `COMFYUI_URL` otherwise). ComfyUI uses whatever accelerator its
own PyTorch was installed for (NVIDIA, AMD, Intel, Apple), and the desk shows which device it reports.

Five workflows are described in `studio/comfy/workflows/`:

| id | what | needs | licence |
|---|---|---|---|
| `tatami_text`, `tatami_image` | Comfy Tatami: words or a photo to basecolor, normal, height, roughness, ao | ComfyUI 0.49+, its templates "Comfy Tatami: Text to Material" / "Image to Material", the `comfy_tatami_*` LoRAs (models/loras) and Qwen-Image-Edit-2509 (models/diffusion_models) | Qwen-Image-Edit-2509 Apache-2.0; check the LoRAs' page |
| `chord` | Ubisoft La Forge's CHORD: a picture (made from your words with SDXL) to basecolor, normal, height, roughness, metalness | ComfyUI-Chord nodes, `chord_v1.safetensors` in models/checkpoints | research only: not for published videos |
| `stable_materials_text`, `stable_materials_image` | StableMaterials: tileable maps from words or a picture, in 4 steps | comfyui-stable-materials nodes and its model | nodes MIT, model OpenRAIL |

To make one ready:

1. Install its nodes and models in ComfyUI (ComfyUI Manager, or the steps on each project's page).
2. Open the workflow in ComfyUI (the template, or the project's example) and check it runs.
3. Type `{{prompt}}` in its prompt box. For a picture workflow, set the Load Image box's file to `{{image}}`
   (type it in the box). Seeds are set for you.
4. Name the Save Image nodes by their map: file name prefixes `basecolor`, `normal`, `roughness`, `metallic`, `height`,
   `ao` (or put the word in each node's title). A Split PBR Maps node into five Save Image nodes is the usual end.
5. Save it with **Workflow > Export (API)** as `studio/comfy/workflows/<id>.api.json` (the id from the table).

The desk's Models page then shows it as ready and offers it. `python -I tools/comfy.py status` says what is still missing.
A picture workflow takes a picture of the surface: give `"image": "pictures/cyclops/front.jpg"` (a crop of the shirt is
better).

## Tested here

MaterialCraft 0.5.1 built from source exports all six maps of a PBR graph; a folder of maps on the cyclops's clothes
renders as textured cloth over its painted brown; the ComfyUI client is tested against a stand-in ComfyUI (queueing,
filling `{{prompt}}`, `{{image}}` and seeds, downloading and naming the maps). No real ComfyUI model could be downloaded
here, so the first real Tatami, CHORD or StableMaterials run is yours.
