# Round 5 FX bench: Godot 4.8 against Blender 5.3 (EEVEE) for look effects

Date: 19 Dec 2026. Laptop: Ryzen 5 5600H, 15.4 GB RAM, AMD Radeon iGPU, Windows 11. 1920x1080, 24 fps, **12 frames per run**,
each run through `tools/measure.py` (records in `catalogue/timings.jsonl`, labels `fxbench-<engine>-<fx>`).
Harness: `round5/fx_bench/` (README there). Outputs: `D:/video-studio-out/round5/fx_bench/` (`godot_<fx>.avi`,
`blender_<fx>/frame_####.png`, `_compare/*.png` contact tiles and three sheets).

Same scene in both engines: ground plane, orange metal sphere, blue cube, emissive cyan torus, sun, sky, AgX.
Godot: Forward+ + Movie Maker (MJPEG AVI, the `render_shot.py` path), 2x MSAA. Blender: EEVEE (`BLENDER_EEVEE`),
32 TAA samples, lossless PNG frames.

## Measured (seconds per frame, wall time / frames; peak = peak process-tree RAM)

| Effect | Godot s/f | Godot RAM | Blender s/f | Blender RAM | Blender / Godot |
|---|---|---|---|---|---|
| `none` (base) | 0.134 | 653 MB | 2.385 | 3016 MB | 17.8x |
| `clouds` | 0.134 | 672 MB | 2.239 | 3020 MB | 16.7x |
| `fog` (volumetric + shaft) | 0.156 | 726 MB | 4.060 | 3177 MB | 26.0x |
| `water` | 0.156 | 666 MB | 5.655 | 3096 MB | 36.3x |
| `grade` (contrast) | 0.134 | 641 MB | 2.071 | 2940 MB | 15.5x |
| `bloom` | 0.156 | 661 MB | 2.015 | 1981 MB | 12.9x |
| `ssr` | 0.156 | 650 MB | 2.730 | 2919 MB | 17.5x |
| `dof` | 0.157 | 675 MB | 2.344 | 2910 MB | 14.9x |
| `motionblur` | **not built in** | - | 2.050 | 2955 MB | - |

Read the numbers as: 12-frame runs, so startup is inside them. Godot's own log for the base scene at 1080p:
GPU 5.9 ms/frame, CPU 30.8 ms/frame, MJPEG encode 17.5 ms/frame (the wall time is mostly startup + encode; the GPU
cost is tiny). Blender's frame 1 lands about 4 s into the run (startup + shader compile), then ~2 s/frame at 32 samples.
Blender water is the slowest thing measured (5.65 s/frame, 3.1 GB); during Blender fog the lowest free RAM was 1.21 GB.
All runs exited 0; every effect was visible in the rendered frame (checked in `_compare/sheet1_base_sky.png`,
`sheet2_light_post.png`, `sheet3_motionblur_blender.png`).

## What each engine can actually do

| Effect | Godot 4.8 (Forward+) | Blender 5.3 (EEVEE) | Use for the channel |
|---|---|---|---|
| Volumetric clouds | `shader_type sky` with fbm noise, lit by sun direction: **stylised** 2D-projected clouds, no self-shadowing | world Noise->ColorRamp (2D) **or** true Principled Volume cloud (EEVEE) / Cycles | Godot for stylised skies (16.7x faster); Blender/Cycles only if a hero shot needs real 3D cloud volume |
| Fog + light shafts | native `Environment.volumetric_fog` + `light_volumetric_fog_energy` on lights; 96^3 froxel volume; soft shafts and light pools | Principled Volume + spot light, `use_volumetric_shadows`; heavier and hungry for RAM | **Godot** (26x faster, 0.73 GB vs 3.2 GB) |
| Water | custom spatial shader (4 sine waves -> world normal), opaque, low roughness, needs SSR; reflections of objects + sky, no true refraction | Principled BSDF transmission 0.55, IOR 1.33, raytraced refraction, Noise->Bump: noticeably more realistic (real refraction + caustic-like ripples) | **Godot** by default (0.16 s/f); **Blender** for close-up hero water (36x slower but 12 frames = 68 s is fine for one shot) |
| Contrasty colours | AgX (tone mapper 4) + `adjustment_contrast/saturation` + exposure | AgX view + look `AgX - High Contrast` + exposure | **Godot** (same capability, 15x faster) |
| Bloom / glow | native `Environment.glow_*` (screen blend, HDR threshold) | EEVEE Next has **no bloom**; needs compositor Glare node (type Bloom) - works, adds cost | **Godot** (native); polish pass can also do it (Effectcraft Glare) |
| SSR (glossy floor) | native `Environment.ssr_*` (Forward+), 64 steps | `eevee.use_raytracing`, method SCREEN, `ray_tracing_options` | **Godot** (17x faster) |
| Depth of field | `CameraAttributesPractical` near/far blur (no bokeh shape) | `camera.dof` f/1.2 physical lens, bokeh | **Godot** for mild background blur; **Blender** if bokeh look matters |
| Motion blur | **not built in** (would need temporal accumulation of sub-frames) | native `render.use_motion_blur` + `eevee.motion_blur_steps` | **Blender** (or avoid fast camera moves in Godot) |

Godot already has more look pieces in `catalogue/godot/project/main.gd` (dust and spark GPUParticles3D, grid floor
with SSR, SSIL, lens post shader: chromatic fringe / vignette / grain, hand-held camera drift, HUD text) and the
beauty/alpha/depth passes (0.10-0.12 s/f). Nothing there needs Blender.

## Verdict

- **Default: Godot.** All 3D plates, camera moves, looks, fog/shafts, stylised clouds, glow, SSR, mild DOF and the
  alpha/depth passes stay in Godot: 13-36x faster than EEVEE, 3-5x less RAM, deterministic Movie Maker, already wired
  (`render_shot.py`, `shots_*.json`, `looks/<name>/`).
- **Blender only for the gap list**: realistic refracting water close-ups, true volumetric clouds/volumes, physical
  bokeh DOF, motion blur, simulations and Cycles reference stills/thumbnails. Those are the cases where Godot either
  has no built-in or looks stylised. Cost is known now: ~2-6 s/frame at 1080p, ~3 GB.
- **Out of the render stage**: `join.py`'s transitions, `grade.py` (numpy, matched to Natron to SSIM 0.9992),
  `mix.py`, `captions.py`, `deliver.py` all stay as measured. Polish (text, motion graphics, extra effects) goes to the
  Effectcraft/AE-like surface; assembly goes to Shotcut (`EDITOR-TIMELINE-HANDOFF.md`: `editor_timeline.v1`,
  `editor_export.py`, `editor_import.py`, `render_composition.py` - already verified on the 22-scene reel).
- **Natron**: with the grade in `grade.py`, transitions in ffmpeg/numpy and polish moving to Effectcraft, Natron's only
  job left in the studio is the M02 flagship comp (Roto, heavy graphs). It can be dropped from the default pipeline
  and kept as an optional hand tool until the Effectcraft adapter is proven.
- **FilmCraft**: deferred (per the handoff; 0.21.1 portable unpacked at `D:/video-studio-out/tools/filmcraft-0.21.1/`).
  Assembly stays Shotcut for now; Effectcraft remains the AE-like polish target.
- **SVG by hand (ArtCraft)**: VectorCraft 0.26.0 has a CLI + MCP server and exports SVG; AniCraft 0.3.0 imports SVG
  and exports PNG sequences / Lottie / GIF / MP4 (through your FFmpeg). Either one can feed the overlay stage; the
  browser-page methods (M07/M11/M12/M15) remain the automated path.

## Reproduce

```bash
<venv python> -I round5/fx_bench/run_bench.py --frames 12                 # both engines, all effects (~10 min)
<venv python> -I round5/fx_bench/run_bench.py --only godot --fx clouds,fog  # seconds
<venv python> -I round5/fx_bench/run_bench.py --only blender --fx water --engine cycles
<venv python> -I round5/fx_bench/make_sheets.py                           # _compare tiles + sheets
```

Files added: `studio/round5/fx_bench/{README.md,run_bench.py,blender_fx.py,make_sheets.py,results.json}`,
`studio/round5/fx_bench/godot/{project.godot,main.tscn,main.gd,clouds.gdshader,water.gdshader}`.
`catalogue/timings.jsonl` gained the 17 `fxbench-*` records (do not prune them).

## Notes for whoever repeats or extends this

- Godot Movie Maker records the project viewport size (1920x1080 in `project.godot`); the `--resolution` flag does not
  shrink it. Godot output here is MJPEG AVI; Blender writes lossless PNG - swap to PNG in Godot (`--write-movie x.png`)
  when comparing pixels rather than speed.
- Blender 5.3: one EEVEE engine id (`BLENDER_EEVEE`), compositor is a node group on
  `scene.compositing_node_group`, Glare type is a menu socket (`inputs['Type'].default_value = 'Bloom'`), AgX looks are
  named `AgX - High Contrast` etc. `world.use_nodes` / `material.use_nodes` print deprecation warnings (Blender 6.0).
- Godot 4.8: `StandardMaterial3D` has no `specular` (use `metallic_specular`); AgX tone mapper is `tonemap_mode = 4`.
- Next useful additions to this bench: Godot volumetric cloud with a real 3D noise (froxel) look, water with
  screen-texture refraction, Blender true-volume cloud, and a Godot temporal-accumulation motion blur; then a hero
  shot (the e01-01 plate) re-rendered with the stage look's fog/glow/post switched on to confirm the numbers hold on
  real geometry.

