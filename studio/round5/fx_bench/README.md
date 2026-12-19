# Round 5 FX bench: Godot 4.8 against Blender 5.3 (EEVEE) at 1920x1080

Which look effect belongs to which engine, measured on this laptop (Radeon iGPU, 15.4 GB RAM, CPU-only is not used).
One base scene in each engine (ground, sphere, box, emissive torus, sun, sky, AgX) with the same layout, plus one
effect switch per run. Every run goes through `tools/measure.py`, so wall time, seconds per frame, peak tree RAM and
lowest free RAM land in `catalogue/timings.jsonl` under `fxbench-<engine>-<fx>`.

| Effect | Godot switch | Blender switch |
|---|---|---|
| `none` | base scene (AgX, SSAO, sky gradient) | base scene (AgX, gradient sky) |
| `clouds` | `clouds.gdshader` sky shader (fbm clouds + sun glow) | world nodes: Noise Texture -> ColorRamp |
| `fog` | `Environment` volumetric fog + SpotLight shaft | Principled Volume cube + spot light, volumetric shadows |
| `water` | `water.gdshader` plane (4 sine waves -> normal, low roughness, SSR) | Principled plane, IOR 1.33, transmission 0.55, raytraced refraction, Noise->Bump |
| `grade` | `adjustment_contrast 1.22`, `adjustment_saturation 1.28`, exposure 1.15 | view look `AgX - High Contrast`, exposure +0.25 |
| `bloom` | `Environment.glow_enabled` (screen blend, threshold 0.85) | compositor Glare node, type Bloom (threshold 0.9) |
| `ssr` | `Environment.ssr_enabled` + glossy floor | `eevee.use_raytracing`, method SCREEN + glossy floor |
| `dof` | `CameraAttributesPractical` near/far blur | `camera.dof` f/1.2, focus 7.8 m |
| `motionblur` | **not built in** | `render.use_motion_blur`, EEVEE steps 8, shutter 1.0 |

Run:

```bash
<venv python> -I round5/fx_bench/run_bench.py --frames 12          # all effects, both engines
<venv python> -I round5/fx_bench/run_bench.py --only godot --fx clouds,fog
<venv python> -I round5/fx_bench/run_bench.py --only blender --fx water --engine cycles
```

Files: `godot/` (project.godot, main.tscn, main.gd, clouds.gdshader, water.gdshader), `blender_fx.py`,
`run_bench.py`, `results.json` (written by the driver). Outputs: `$STUDIO_OUT/round5/fx_bench/godot_<fx>.avi` and
`$STUDIO_OUT/round5/fx_bench/blender_<fx>/frame_####.png`.

Notes that bit during the build:

- Godot Movie Maker records the project viewport size (1920x1080 in `project.godot`); `--resolution` does not shrink it.
  Output is MJPEG AVI (what `catalogue/godot/render_shot.py` produces); Blender writes lossless PNG frames.
- Blender 5.3 has one EEVEE engine id (`BLENDER_EEVEE`) and the compositor is a node group assigned to
  `scene.compositing_node_group`; the Glare node's type is a menu socket (`gl.inputs['Type'].default_value = 'Bloom'`).
  The AgX looks are named `AgX - High Contrast` etc. (not `High Contrast`).
- Godot `StandardMaterial3D` uses `metallic_specular` (there is no `specular` property; setting it prints a remap warning).
- `catalogue/timings.jsonl` also gains one record per run (that is the point of measure.py); do not delete them.
