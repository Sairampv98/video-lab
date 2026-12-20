# Instructions for an AI assistant that makes explainer videos

You are making short explainer videos for a YouTube channel, with code and free tools. The owner will give you a brief
for each video (template at the end). This file is everything you need to know; there are no other files to read.
Everything in it was tested by the owner in four rounds of trials (December 2026). Numbers are from those trials.

## 1. How to work

1. Work in stages. Each stage is one command or script that reads files and writes files: script, scene list, audio,
   pictures, join, mix, captions, deliver.
2. After each stage, show the owner a contact sheet of still frames or a short clip, and wait for notes. Never render a
   whole video to find one mistake: render one test frame or a few key frames first. `pipeline.py run JOB --review stop`
   does this for you: it pauses after each stage with `OUT/review/<stage>/sheet.jpg`. With `--review end` it runs
   through and builds every sheet. The owner's fix notes are in `OUT/review/notes.md`; read them with
   `pipeline.py notes JOB --json`, change the project files each note points to (script, look, Godot edits, `.ecproj`),
   then run `pipeline.py fix JOB`. Never edit generated outputs to fix a note: the next run would overwrite them.
3. Make every animation a pure function of time `t`, so any frame renders the same in any order. Never let wall-clock
   time drive motion.
4. Pass lossless files (PNG, WAV) between stages. Only the final encode is lossy.
5. Run one heavy job at a time, and check free RAM first.
6. Ask before anything costs money: paid GPUs, paid APIs, credits.
7. Log every job: what ran, wall time, peak VRAM and RAM, GPU.
8. When something looks wrong, find out why (usually one line of your own code), not only how to hide it.

## 2. Hard rules

- **Licences.** Use only models and assets whose licence allows commercial use, and follow their conditions:
  - Apache-2.0 or MIT, free to use: Qwen3-TTS, ACE-Step 1.5, MOSS SoundEffect v2, Ming-Image 0.2, FLUX.2 klein 4B,
    Kokoro, Wan 2.2, Sculpta.
  - Tools whose licence covers only their own code, not what you make with them: sculta (GPL-3.0-or-later),
    Blender (GPL), Godot (MIT).
  - Stable Audio 3 Small: only below USD 1M revenue, and credit "Powered by Stability AI".
  - LTX models: free below USD 10M revenue.
  - MiniMax H3 and pi-H3: below USD 20M revenue, "MiniMax H3" credit in the UI. Not to be used in, or shipped to, the
    EU, UK, South Korea or USA. So never run them on a US server, which includes free Colab.
- **Never use or ship:** FLUX.1 dev, DUST (CC BY-NC), Ideogram 4.6 (non-commercial), Qwen-Image 2.1 (research
  licence), YuE (non-commercial). Skip any ComfyUI template with the yellow "API" badge: it calls a paid service.
- **Voices.** Use only built-in voices or voices designed from a text description. Clone only a sample the owner
  records and supplies with consent. Never imitate an identifiable person's voice.
- **Likenesses.** Build a character from a picture only when the owner supplies the picture and has the person's
  consent. Never model an identifiable person without it. Don't publish a reference picture as the owner's own
  work unless it is.
- **Assets.** Use CC0 or public-domain assets where possible (Poly Haven, Natural Earth, Mesh2Motion's CC0 rigs).
  Credit CC BY assets in the description. Use no logos or real brands.
- **Disclosure.** Mark the upload "AI use: yes" when realistic people or scenes are AI-generated.

## 3. Hardware: what runs where

| Place | What it has | Use it for |
|---|---|---|
| Owner's laptop | Ryzen 5 5600H, AMD Radeon iGPU (Vulkan), about 5 GB free RAM, Windows | Everything except AI generation: all picture methods, Kokoro voice, Stable Audio, finishing |
| Free Google Colab T4 | NVIDIA T4 15 GB VRAM, 12.7 GB RAM, 2 vCPUs, US region, a few hours a day | AI narration, music, sound effects, images |
| Paid Google Cloud L4 (24 GB) in Mumbai, `asia-south1` | only with the owner's go-ahead, about US$1.5 an hour (estimate) | AI video tests |

The explainer videos need no GPU. A free T4 adds AI audio and images. AI video is not usable on a T4 (both models
tested failed the owner's review), so video stays with Godot and Blender until a paid-GPU test proves a model.

## 4. The pipeline

### 4a. Script and scene list

Write the script as short sentences, one idea each. Then write a scene list in JSON. Each scene has:
- `id`;
- `vo`: the voice-over text;
- `method`: the picture method, from section 5;
- `params`: the content (values, labels, colours), kept as data, never hard-coded in a renderer;
- `transition`: into the next scene;
- `handles_s`: extra seconds rendered before and after, for blends.

### 4b. Audio

| Job | No GPU (laptop) | Free T4 (better) |
|---|---|---|
| Narration | Kokoro 82M ONNX (`kokoro-onnx`), voice `am_michael`: 3.2 × real time on the CPU, 0.66 GB. No emotion control | Qwen3-TTS 1.7B CustomVoice, voice `ryan`, with emotion in `instruct`: 0.45 × real time. Or Qwen3-TTS 1.7B VoiceDesign, with the voice described in text: 0.39 × real time |
| Music | Stable Audio 3 Small Music, ONNX fp16 on the CPU: 20 s in 21 s, 2.5 to 3.8 GB peak; run alone | ACE-Step 1.5 turbo: 60 s bed in 19 s, 30 s song in 11 s |
| Sound effects | Stable Audio 3 Small SFX | MOSS SoundEffect v2 (the only clear one, about 150 s each at 100 steps). Stable Audio 3 Small SFX (about 1 s) for drafts |

Write word timings for the narration, and key on-screen events to words.

Mix:
- voice at -14 LUFS integrated, true peak -1 dBTP, in two passes of ffmpeg `loudnorm`;
- music 18 to 20 LU under the voice, with sidechain ducking.

### 4c. Pictures

Render at 1920x1080. Use 24 fps for 3D and 30 fps for 2D (or one rate for the whole video).

- **Godot 4.8 (MIT)** for all 3D beats. Use Movie Maker mode with a fixed clock:
  `godot --path project --rendering-method forward_plus --write-movie out/frame.png --fixed-fps 24 --resolution 1920x1080 -- <shot args>`.
  - It takes about 0.1 s a frame on the Radeon.
  - Put the shot list (camera keys, object moves) in JSON.
  - Text in 3D must be meshes or Label3D.
  - Render beauty, alpha and depth passes when compositing.
- **Browser pages** for 2D beats:
  - Each page exposes `window.studio.seek(t)`, and headless Chrome (puppeteer-core) seeks and screenshots every frame.
    Libraries: Motion Canvas, anime.js, Konva, Two.js, Rough.js, Shiki magic-move, d3, KaTeX, Lottie.
  - Turn the GPU off for DOM and SVG pages: they are 20 times faster that way. Leave it on for canvas pages and read
    frames with `canvas.toDataURL`.
  - Libraries that read the clock themselves need a fake clock that moves only on seek.
  - Speed is 0.03 to 0.09 s a frame.
- **Manim Community (Cairo)** for equations and proofs: 0.04 to 0.06 s a frame warm. Register only the fonts you use,
  or the first run takes minutes.
- **Blender 5.x** (`blender -b --python script.py`) for thumbnails, the end card and stills: EEVEE takes about 20 s a
  still. Build models by script.
- **Maps:** d3-geo with Natural Earth (public domain), or a three.js globe.
- **Models:**
  - Props, furniture and rooms with sculta (section 4d).
  - People and other soft, round characters, already rigged, with Sculpta (section 4e).
  - Or rigged humans from Mesh2Motion's CC0 rigs (Quaternius "base" human).
  - High-poly versions for videos only, built in Blender by script.
  - Web-game models must stay under 5,000 triangles and 256 KB each.

### 4d. Low-poly models with sculta

sculta (`github.com/wrong-nebula/sculta`, GPL-3.0-or-later) is a small headless 3D modeller written in Rust. You write a
model as text in its pipe language. It builds a watertight mesh, checks it, renders a preview picture with no GPU, and
exports a GLB with one node per named part. Run it as a tool only: the models it makes are the owner's own.

**Install** (any one):
- Download the release archive for the platform from the GitHub releases page (`sculta-windows-x86_64.zip`,
  `sculta-linux-x86_64-musl.tar.gz` and others), and check its SHA-256.
- Or run `npx -y sculta-3d ...`, a WebAssembly build from npm.
- Or build it with `cargo build --release`.

Do not pipe an install script straight into a shell. An MCP server (`sculta-mcp`) also exists, but the CLI is enough.

**Learn the language from the tool, before writing a model.**
- `sculta spec` prints the core reference, about 485 tokens.
- `sculta spec --topic scene` covers parent groups, pivots and instances.
- Other topics: `deform`, `curves`, `uv`, `remesh`.

The essentials:
- Lines read `name = expr | op | op`, and a chain may run over several lines.
- Units are metres by default, with Z up. Primitives are centred on the origin unless placed with `at=(x, y, z)`
  (or a list of positions) or `z0=` (the bottom height). `rot=(rx, ry, rz)` is in degrees.
- Every named top-level assignment becomes one part, a separate node in the GLB, so a renderer can animate it by name.
  Names starting with `_` (`_cutter = ...`) stay local and are not exported. `del("name")` removes a part.
- You can use scalar variables, `def name(p1, p2=default) = expr` macros, and `[expr for i in range(n)]` lists. Math
  includes `sin`, `cos`, `atan2`, `pi`, `floor`, `clamp`, `pow` and `rand(i, seed)` (repeatable).
- Primitives: `box`, `cyl` (`axis=x|y|z`), `cone`, `sphere`, `icosphere`, `torus`, `pipe` (a hollow cylinder),
  `tube` (a round tube along a list of points), `arc_tube`, `revolve` (a lathe profile), `extrude2d` (with holes),
  `loft`, `sheet`, `thread`, `gear`, `text3d`, and `load("file.glb")` for an existing mesh.
- Booleans:
  - `add(b)`, `cut(b)`, `intersect(b)`, each with `at=[...]` for many copies in one pass.
  - `union([a, b, c])`.
- Features:
  - `bevel(edges, w, segs=1)`, with edge selectors `vertical`, `top_rim`, `bottom_rim`, `outer_rim`, `sharp`, `all`.
  - `inset(faces, amount, depth=0)` and `extrude(faces, d)`, with face selectors `top`, `bottom`, `sides`, `all`.
  - `shell(t, open_top=true)`, `subsurf(levels, crease=true)`, `mirror(x)`, `pattern_linear` and `pattern_radial`.
  - `decimate(ratio)`, which cuts the triangle count and keeps the mesh watertight.
- Placement:
  - Transforms: `move`, `rot` (degrees), `scale`.
  - Relative placement: `on(base)`, `align(z, min, 0)`, `align_z0(z)`.
- Materials: `mat("name", color=(r, g, b), metallic=, roughness=, alpha=, transmission=, ior=, emissive=, emissive_strength=)`.
  Colours are display sRGB (0 to 1), converted to linear in the GLB. Give each colour its own material name.
- Checks:
  - `clearance(a, b)` gives the exact distance between two parts.
  - `section(part, z)` gives a cross-section.

**Build, check and preview in one command:**
`sculta eval --strict --critique --scene --out model.glb --render preview.png --view iso model.sculta`.
- Always pass `--scene`: without it, only the last-modified part is exported.
- `--strict` rolls back anything that is not watertight. Deliver only parts that report `WT=ok NM=0`.
- `--critique`, or `sculta lint --json model.sculta`, lists floating pieces, paper-thin walls and parts that pass
  through each other. Overlapping parts flicker and cast bad shadows in close-ups, so give them a small clearance.
- Look at `preview.png` before using the model. Use `--view quad` for front, right, top and iso views together.
- A build takes milliseconds. Rebuilding the same file gives a byte-identical GLB.
- The trial classroom was built with `--no-strict`. Prefer `--strict`. If a model passes only without it, read the
  warnings and tell the owner.

**Keeping it low-poly:**
- Use few segments: `cyl(r, h, segs=8)`, `torus(R, r, segs=6, rings=4)`, `icosphere(r, subdiv=1)`. Add `decimate(ratio)`
  when a shape is still too dense.
- Model with boxes, cylinders and bevels. Skip `subsurf` unless a smooth shape is needed.
- The round-3 set came in at 220 to 2,186 triangles and 15 to 75 KB per model, under 165 KB for the whole set. Web-game
  models must stay under 5,000 triangles and 256 KB each.
- Hard limits measured on sculta 0.4.8: 200,000 faces per part, 128 sides on a round shape, 512 items in a list,
  a loop of 8,192 steps, and smoothing 4 levels deep. Past a few hundred boolean cuts it slows down (1,600 holes in a
  plate took 4.9 s).

**Modelling tips:**
- Make cutters taller than the solid they cut through, so the faces don't graze.
- When joining two solids with `add`, overlap them slightly (about 0.02 of the model's units); don't let them only touch.
- Apply `bevel` before `shell`.
- Cut many holes in one `cut(..., at=[...])` call, not in a chain of cuts.
- For things that repeat (chairs, desks), build one prototype in `_` variables and place copies with
  `inst(_seat, at=[...], rot=[...], name="student_seat")`. The prototype must be a mesh variable, not a name in quotes,
  or sculta says `inst` expects a mesh.
- Give each copy of a colour its own part when it needs its own colour (`book_0` to `book_7`, each with its own
  material name).

**Rules that worked in the trials:**
- Name every part the shot will animate (`Book_Page_01`, `Book_Cover_Front`), and put its pivot on its hinge with
  `| pivot((x, y, z))`. The shot then rotates the part about its origin.
- Start the file with a comment that says how each part moves.
- Parts that move together share one pivot. The trial door's panel, inset and handle all had
  `| pivot((2.07, 3.04, 0))`, the hinge edge, so Godot swings the three parts by the same angle.
- Keep lettering out of the model. sculta's `text3d` has capital letters, digits and a few signs only, in one fixed
  font, so "O(log n)" is impossible. Add text in
  Godot with `Label3D` as a child of the part, so it moves with it. With the Inter font, capital height = 0.727 × font
  size × `pixel_size`. Use shaded labels for printed covers and unshaded ones for page ink.
- sculta suits hard-surface props: books, desks, lamps, machines, dispensers, rooms. It is weak at organic shapes.
  - For a person, use Sculpta (section 4e). The other route is a Mesh2Motion CC0 rig with its CC0 animation clips.
  - For a detailed hero version, rebuild the part in Blender by script, and swap it in under the same node name, so
    the shot does not change.

Example from the episode 1 dictionary. Every moving part has its pivot on the spine:

```
# Units metres, Z up. The spine (hinge) runs along Y at x = 0.
W = 0.20
D = 0.27
T = 0.072
c = 0.004
def leather(m) = m | mat("leather", color=(0.50, 0.13, 0.13), roughness=0.62)
Book_Cover_Back = leather(box(W, D, c, z0=0) | move(W / 2, 0, 0) | bevel(all, 0.0012))
Book_Cover_Front = leather(box(W, D, c, z0=T - c) | move(W / 2, 0, 0) | inset(top, 0.014, depth=0.0006)) | pivot((0, 0, T / 2))
```

**Match a reference picture of a room.** Block out the room first: floor, ceiling and walls as boxes, with the door
and window cut out. Then add the big props you see first, then the small ones. Save the picture's camera as JSON:
`{"eye": [0.12, -0.6, 1.25], "target": [0.12, 3.0, 1.42], "up": [0, 0, 1], "width": 1280, "height": 720, "fov_y_degrees": 56}`.
Render the room from that camera with `sculta render --scene room.sculta --camera cam.json -o view.png`. Put the
render and the picture side by side, nudge a prop, and render again. The trial classroom had 46 parts and 9 copies.
It built in 0.02 s, and its GLB was 218 KB.

**Into Godot:** the GLB is standard glTF (Y up), so Godot imports it directly. A sculta point `(x, y, z)` is
`(x, z, -y)` in Godot. Find each part by its node name (`room.find_child("door", true, false)`). For a quick
turntable, use a three.js page with the camera angle as a function of `t`.

### 4e. People and characters with Sculpta

Sculpta (`github.com/klmz/sculpta`, MIT or Apache-2.0, still "v0") is a different tool from sculta, made for living
and soft things: people, animals, plants. A short script of bone chains, soft shapes that blend like clay, and sculpt
strokes becomes closed, watertight meshes with a skeleton and skin weights, so the character comes out rigged. Use
sculta for hard props and rooms, and Sculpta for characters. The same script always gives the same mesh.

**Install:** build from source, `cargo build --release` in a clone of the repo (the binary is
`target/release/sculpta`), or `cargo install --git https://github.com/klmz/sculpta sculpta-cli`. Both need Rust. An
MCP server (`sculpta-mcp`) and a 360 KB WebAssembly build also exist; the CLI is enough.

**Learn the language from the tool:** `sculpta spec` prints the whole reference. It is short; read it before writing
a model. The essentials:
- Frame: Z up, ground at z = 0. The model looks toward +X, and its left is +Y. Units are metres; `units("mm")` changes
  only the export scale. The GLB is converted to Y up. Model at real size (a person about 1.75 m).
- Syntax: `name = expr`, pipes with `|`, `_name` helpers (never a part), `def f(a, b=1) = expr` macros,
  `[e for i in range(n) if c]` lists, `if c then a else b`, tuples as vectors, `#` comments. Every named shape that is
  not used to build another shape becomes a part.
- Curves (for chains and strokes): `line(a, b, segs=8)`, `smooth_path(points, segs=8)` (through the points),
  `bezier(points, segs=24)`, `arc(center, r, start=0, end=180, axis=y, segs=24)`.
- Shapes, all soft: `sphere(r, at=)`, `ellipsoid(rx, ry, rz, at=, rot=)` (or `blob`), `capsule(a, b, r0, r1=r0)`
  (a round cone), `box(sx, sy, sz, r=0, at=, rot=)` (rounded), `torus(R, r, at=, rot=)`. `rot` is in degrees.
- `loft(path, [(t, w, h, n=2, dz=0), ...], up=(0, 0, 1), cap=1)`: sections swept along a path, for heads, jaws,
  torsos and shoes. `t` is the place along the path (0 to 1), `w` and `h` the half-width and half-height, `n` the
  shape (2 an ellipse, 3 to 4 a soft box, 8+ a box) and `dz` a shift along `up`.
- `chain([(x, y, z, radius), ...], name="arm_l", parent="clavicle_l", k=0)`: round cones through joints. With a
  name, every segment becomes a bone (`arm_1_l`, `arm_2_l`, ...). The radius is the flesh thickness at that joint.
  `bone(name, head, tail, parent=, r=)` adds a bone without flesh.
- Combining: `blend(k, a, b, ...)` melts shapes together with a fillet of size `k` (0 = hard). `add(b, k=)`,
  `carve(b, k=)` (subtract) and `keep(b, k=)` (intersect).
- Symmetry: build one side on +Y and end with `| fold(y)`. It copies the + side onto the - side, with bones and
  strokes renamed `_l` to `_r`; anything on the - side before the fold is ignored. `mirror(y)` instead joins a shape
  with its reflection.
- Transforms: `move`, `rot(rx, ry, rz, about=)`, `scale(s, about=)` (uniform only; squash with ellipsoids),
  `offset(d)` (grow or shrink).
- Sculpt strokes, applied in order: `inflate` and `deflate(at, r, amt)` (muscle, hollows), `crease(path, r, depth)` and
  `ridge(path, r, height)` (grooves, crests), `flatten(at, r, normal)`, `pinch(path, r)`, `grab(at, r, delta)`, and
  `smooth(at, r)`. Each takes `falloff="smooth"|"sharp"|"flat"`.
- Look: `mat("name", color=(r, g, b), metallic=0, roughness=0.5)`. It also paints vertex colours, and colours blend
  where shapes blend.
- Rig: chains get automatic "heat" weights, at most 4 bones per vertex, which follow the skin and never jump across a
  gap. Other parts (shirt, hair) copy weights from the nearest point of the biggest skinned part. `attach("bone")` makes
  a part follow one bone rigidly (eyes, shoes, a buckle).
- `pose("present", arm_1_r=(0, -15, 25), ...)`: a test pose in degrees per bone.
- `reference("front", "ref.png", 1.75, ground=0)`: draws the reference picture behind a view (`side`, `front`, `back`,
  `top`), with `1.75` model units spanning the picture's height. The CLI then reports how well the silhouette matches.
  Use it whenever you build from a picture.
- `quadruped(height=1.6, ...)`: a ready rigged four-legged body to build animals on.

**Mesh size (the low-poly control):** `mesh(voxel=, smooth=2, tris=)` on a part sets its voxel size, smoothing rounds
and target triangle count (default: a third of the raw count). `resolution(voxel)` sets the scene default (otherwise
the scene size / 250). Set `tris=` to the budget you need instead of cutting the mesh later. Strokes and parts smaller
than about 2 voxels vanish ("has no surface"): give that part a finer `mesh(voxel=)`.

**Build and check:**
`sculpta eval presenter.sculpta --render views.png --poses poses.png --out presenter.glb`.
- `--render` writes the side, front, top and iso views (`--views side,front,top,iso` picks them, `--size 800` sets the
  picture size). `--poses` renders the rest pose and every `pose`. `--out` writes `.glb` (skinned, with bones),
  `.obj` or `.stl`. Every flag takes a file name: in the trial, `--render --views --poses --pose-view` with no names
  wrote two stray pictures named `--views` and `--pose-view`.
- Block out with `--coarse 2` (twice the voxel size, much faster), then build at full size.
- Strict mode is the default: it fails unless every part is a closed, manifold solid. Read the message and fix the
  script; don't turn strict off. The trial used `--no-strict` because the hands and arms came out as two pieces:
  blending the hands into the arms is the fix.
- Check the stats: every part watertight, `pieces=1`, sizes in the bounding box as intended, no unexplained `WARN:`
  lines. An error names its line (`line 7: ...`).
- Look at the views, then the poses: joints should bend without collapsing or tearing off flesh. Fix the biggest
  problem first (proportions and silhouette, then masses, then strokes), and rebuild.

**Habits (from Sculpta's guide and the trial):**
- Skeleton first: chains for the spine, neck, head, arms and legs with honest radii, and a slight bend at knees and
  elbows (straight chains pose badly). Then bone-less ellipsoids for big masses, then strokes for detail.
- Make non-round masses (a wedge-shaped head, a torso, a shoe) one `loft`, not a pile of ellipsoids. Put a thin chain
  inside a loft to rig it.
- Use one blend `k` of about 5 to 10 % of the body width for the main body, and a smaller `k` for small features.
- Keep separate things separate parts, each with its own material name: eyes, hair, each piece of clothing.
- Don't guess colours. Read them off the reference picture with Pillow at a mid-tone pixel (not a highlight or a
  shadow), and divide by 255.
- Measure the head against the height. The trial presenter's head was 1/6.4 of his height, cartoon proportions (real
  adults are about 1/7.5). Set the height, then work out every size from it.
- Keep the body chains thinner than the clothes, or skin pokes through.
- Make a mouth a thin dark loft sitting on the skin. A `crease` cut into the skin tore at the corners.
- "attached to unknown bone leg_3_r" means the body is missing `| fold(y)`.
- Expect a stylised look-alike: the clothes, colours and pose matched the picture well, the face was a simpler cartoon.
  There is no face rig, so no blinking and no lip sync. Most of the time goes into the model.

The trial presenter (1.75 m, shirt, tie, trousers, belt, shoes, hair, eyes, brows, mouth) built in 1.7 s, with a
165,010-face body and 19 bones: `spine_1` to `spine_3`, `neck`, `head`, and on each side `clavicle`, `arm_1` to
`arm_3` and `leg_1` to `leg_3`.

**Animate it in Blender** with a script: `blender -b -P anim.py -- presenter.glb room.glb outdir/`. The trial took 14 s.
- Import the GLB. Set the armature object's rotation mode to XYZ Euler. The glTF import leaves it on quaternion, and
  then Euler keys do nothing, so the character never turns.
- The trial cut the clothes in Blender with a Decimate modifier (shirt 12,000 faces, trousers 8,000, hair 8,000) and
  left the body whole for the face. `mesh(tris=)` in Sculpta can do this at the source.
- Smooth the face before export. The trial averaged each vertex with its neighbours 15 times above the neck, fading in
  over 5 cm so there is no seam. Without this, the face looked blotchy in Godot. (Sculpta's `smooth(at, r)` stroke is
  worth trying first.)
- Key a walk from sine waves of a phase `q` that grows with the distance walked:
  - thigh `24 × sin(q)` degrees;
  - knee `6 + 42 × max(0, cos(q))^1.6`;
  - arms `-18 × sin(q)`, against the legs.

  Run the right side half a cycle behind the left. One cycle (two steps) covers 1.10 m at 1.05 m/s, so the feet
  don't slide.
- Move the armature along a path, facing the way it walks, with a small bob. Turn it to the camera over 16 frames,
  then blend into the pose over about a second. Small sine waves on the arms and head keep it alive while it holds
  the pose.
- Export a GLB with the animation (the trial action was named `Present`). It was 8.2 MB.

**Into Godot:**
- A Sculpta point `(x, y, z)` is `(x, z, -y)` in Godot, the same as sculta.
- In the character GLB's import settings, turn off Generate LODs and turn on Force Disable Compression.
- The vertex colours imported far too dark (trousers `(9, 8, 11)` instead of `(70, 68, 79)`). Give each surface a new
  `StandardMaterial3D` with a plain albedo colour, chosen by its material name.
- Play the animation with the character's `AnimationPlayer`. Drive the door and the camera from the frame number, and
  record with Movie Maker at 24 fps. The trial rendered 300 frames at 1280x720 in 46 s on a CPU, with the
  Compatibility renderer.

The whole trial, from two pictures to a 12.5 s video, took about 70 s of computer time on 4 CPU cores with no GPU.

**Adding bones or joints (tools/bones.py).** A character's bone edits live in `projects/<id>/bones/<character>.json`
(`"format": "bones.v1"`) and are applied after every build. The first build writes one from what it finds in the face:
the head joint moved down to the chin (sheet3d puts it half way up the head, so the face used to move with the neck),
a `jaw` and `eye_l`/`eye_r` (or `eye`). To add your own: `python -I tools/bones.py list MODEL.glb` gives every bone,
its position and how much mesh it moves; `bones.py picture MODEL.glb --out face.png --bones` draws the head with a 5 cm
grid so positions can be read off it; then add an op and run `bones.py check MODEL.glb SPEC.json` before
`--from models`. Ops: `add` (name, parent, at, region, soft, take_from, mirror, face), `move`, `reweight`, `remove`,
`rename`, and `mouth` (y, half_width: parts the lips and puts a dark mouth inside). Regions: sphere, ellipsoid, box, capsule, with `above`/`below` a height and `side` l or r. Positions are
metres in the GLB (Y up, the character faces +X, its left is -Z) or `{"bone": "head", "offset": [x, y, z]}`. If the
mouth line is wrong on the picture, run `bones.py face MODEL.glb --spec SPEC.json --mouth Y` with the height read off it.
To animate a bone the owner added (by hand in Blender with `tools/model_edit.py`, or with an `add` op), write
`"moves": [{"bone", "clips": "all" or ["idle", ...], "axis": [x, y, z], "deg", "cycles", "phase", "hold"}]` in the same
spec; the clips swing it (axis in the character's space, cycles per clip loop).

### 4f. Finish

- **Grade:** a numpy pass (multiply, gamma, bloom, vignette, matched grain) costs about 0.4 s a frame. Natron
  (`NatronRenderer`, headless) also works, at about 1.7 to 2.4 s a frame in low-RAM mode.
- **Join** with ffmpeg `xfade`. Use these transitions: cut, fade, dissolve, slide, wipe, fadeblack, fadewhite, hblur,
  plus whip, zoomblur, glitch, luma, flash and dip in numpy.
  - The overlap belongs to the incoming scene, and is at most 80 % of the shorter clip.
  - Methods that render any frame range (Godot, browser pages, Manim) can render true handles.
  - Fixed takes (Blender, Lottie) get a cut or a short fade.
- **Captions:** SRT from the word timings, plus chapters.
- **Deliver:** 1080p and 720p MP4, H.264, AAC. Keep a manifest of every source.

## 5. Which method for which beat

| Beat | First choice | Second choice |
|---|---|---|
| 3D object reveal, hero, camera move | Godot | three.js toon |
| Presenter or character walking and gesturing | Sculpta character, animated in Blender, played in Godot | Mesh2Motion rig |
| Step-by-step algorithm walk | Motion Canvas | Godot with dimming cells |
| Naive attempt, crossed-out sketch | Rough.js | anime.js |
| Numbers that grow | anime.js or Ola counters | Motion Canvas |
| Proof, equation | Manim | KaTeX on a page |
| Code walkthrough | Shiki magic-move or a code trace page | Motion Canvas code node |
| Origin story, place | d3-geo map or globe | kinetic type over a 3D plate |
| Many flying objects | Konva | Godot |
| Growth chart | d3 | Manim |
| Titles, quotes, end card | kinetic type page | anime.js |
| Thumbnail | Blender still | Ming-Image edit of a render (T4) |

## 6. AI on a free Colab T4

Colab rules (free tier):
- Work only inside notebook cells. Never open SSH, tunnels (ngrok, cloudflared), remote desktops or any web UI,
  including the ComfyUI page: the free tier forbids them. Drive tools over HTTP on 127.0.0.1 from cells.
- Run `nvidia-smi` first. If there is no GPU, ask the owner to switch: Runtime > Change runtime type > T4 GPU > Save.
- Download each result as soon as it exists. Runtimes can be reclaimed without warning.
- At the end, tell the owner the GPU and time used, and remind them: Runtime > Disconnect and delete runtime.

### 6a. Audio with audio.cpp (Apache-2.0)

1. Don't build it: that takes over 2 hours on 2 vCPUs. Download the prebuilt
   `audio-v0.9.8-mr3-acemusic-bin-ubuntu-x64-cuda12.8-colab.tar.gz` from the `0xShug0/audio.cpp` GitHub releases, and
   check its SHA-256.
2. Add CUDA 12 libraries, because Colab ships CUDA 13:
   `pip install --target /content/cuda12-libs nvidia-cublas-cu12 nvidia-cuda-runtime-cu12 nvidia-cufft-cu12 nvidia-curand-cu12 nvidia-cuda-nvrtc-cu12`.
   Put their `lib` folders on `LD_LIBRARY_PATH`.
3. Download the weights from Hugging Face `audio-cpp/audio.cpp-gguf`, in q8_0:
   - `Qwen3-TTS-12Hz-1.7B-CustomVoice-GGUF/`
   - `Qwen3-TTS-12Hz-1.7B-VoiceDesign-GGUF/`
   - `ACE-Step1.5-GGUF/turbo/ace-step-1.5-turbo-q8_0.gguf`
   - `MOSS-SoundEffect-v2-GGUF/moss-soundeffect-v2-q8_0.gguf`
4. Start one server per model, wait for `GET /health`, and send one short warm-up request first:
   `audiocpp_server --no-ui --host 127.0.0.1 --port 8090 --backend cuda --model-id <id> --log --task <task> --family <family> --model <file.gguf>`.

   | Model | `--task` | `--family` |
   |---|---|---|
   | Qwen3-TTS CustomVoice | `tts` | `qwen3_tts` |
   | Qwen3-TTS VoiceDesign | `vdes` | `qwen3_tts` |
   | ACE-Step 1.5 | `gen` | `ace_step` |
   | MOSS SoundEffect v2 | `gen` | `moss_soundeffect` |

5. Speech requests: `POST /v1/audio/speech` with JSON. The reply is WAV bytes.
   - CustomVoice: `{"model": id, "input": text, "seed": 123, "options": {"voice_id": "ryan"}, "instruct": "Very excited and delighted, fast and bright."}`.
     Other `instruct` lines that worked: "Quiet, sad, almost whispering." and "Amused, with a light laugh in the voice."
     Leave `instruct` out for plain narration.
   - VoiceDesign: `instruct` describes the voice, plus the emotion if wanted. Keep the voice part identical on every
     line, for example "A warm adult male narrator in his thirties, American accent, clear and calm, explainer-video
     pacing."
6. Music and SFX requests: `POST /v1/tasks/run` with `{"model": id, "request": {"text": ..., "seed": 123, "options": {...}}}`.
   The reply is JSON with the WAV in Base64 under `audio`.
   - ACE-Step options: `{"duration_sec": 60, "route": "text2music", "lyrics": "[Instrumental]", "bpm": 80}`. For a
     song, put lyrics with `[verse]` and `[chorus]` tags; use only lyrics written for the project.
   - MOSS options: `{"duration_sec": 3}`, one sound per request. `num_steps` defaults to 100; 25 to 50 is untested.

### 6b. Images with ComfyUI, headless

1. Install: `git clone --depth 1 https://github.com/comfyanonymous/ComfyUI`, then `pip install -r requirements.txt`.
2. Start it from Python with `subprocess.Popen([... "main.py", "--listen", "127.0.0.1", "--port", "8188"], start_new_session=True)`.
   Its own session means a cell interrupt cannot kill it.
3. Send graphs to `POST /prompt`, poll `GET /history/<id>`, and fetch images with `GET /view`. Run long jobs in a
   background thread and poll them with short cells.
4. Ming-Image 0.2 Design (MIT): from `Comfy-Org/Ming-Image`, download:
   - `diffusion_models/ming_image_0.2_design_int8_convrot.safetensors` (6.2 GB)
   - `text_encoders/ming_image_0.2_ling_mini_2.0_int8_convrot.safetensors` (19.5 GB; ComfyUI streams it)
   - `vae/ming_image_vae_bf16.safetensors`
5. Ming graph: UNETLoader, CLIPLoader (type `qwen_image`), VAELoader, `TextEncodeMingImageEdit` (prompt, clip, vae),
   `ModelSamplingFlux` (max_shift 1.15, base_shift 0.5), `BasicScheduler` (simple, 12 steps), `SamplerLCM`
   (s_noise 1.02, s_noise_end 1, noise_clip_std 0), `RandomNoise`, `BasicGuider`, `EmptyLatentImage`,
   `SamplerCustomAdvanced`, `VAEDecode`, `SaveImage`.
   - For an edit, feed the input picture (scaled to the output size) into `images.image_1` of the text encoder.
   - Timings: text to image at 1024x1024 takes 152 s; an edit at 1344x768 takes 170 s.
   - Backup: FLUX.2 klein 4B Base (Apache-2.0).

## 7. AI video on a paid GPU (only with the owner's go-ahead)

Not usable yet. The first test planned is pi-H3 1.5, a 2-step or 4-step adapter for MiniMax H3 that makes video with
sound:
- Machine: Google Cloud `g2-standard-16` (16 vCPUs, 64 GB RAM, one L4) in `asia-south1` (Mumbai), never a US region.
  Use a Deep Learning VM image, a 200 GB disk and `--max-run-duration 3h`, and delete the machine when done.
- Software: ComfyUI 0.45 or newer, `custom_nodes/ComfyUI-piFlow`, and Spark-H3 for SM89. Use workflow
  `pi-H3-1_5-DWD-Spark-SM89.json`, and set `steps` on the pi-H3 Adapter node.
- Files:
  - `Comfy-Org/MiniMax-H3`: `minimax_h3_fl2va_pruned_int8_convrot` (21 GB), `qwen3vl_32b_minimax_h3_nvfp4_awq` (15.7 GB)
    and `minimax_h3_video_vae_int8_convrot` (2.8 GB)
  - `Lakonik/pi-H3`: `pi_h3_1_5_2step_dwd_adapter_int8_convrot` (2.2 GB)
- Prompts must use the official MiniMax H3 format (`integrated_multimodal_description`, `overall_soundscape`,
  `non_diegetic_music`). Short prompts do worse.
- An outside test on a 16 GB card measured about 47 s per 5 s clip, against 3:16 for plain H3. Colour can drift.

Other video models, from an outside test on a 16 GB card with 64 GB RAM:

| Model | Strength | Time per 5 s clip | Licence |
|---|---|---|---|
| MiniMax H3 | best with people in action | about 3 min | see H3 above |
| LTX-2.5 22B (int8) | fastest; best at faces and camera flight | about 1.5 min | below USD 10M |
| Wan 2.2 I2V A14B (fp8) | physics and machines | about 10 min | Apache-2.0, the cleanest |

When a model fits in VRAM, fp8 runs faster than GGUF. The T4 has no fp8; the L4 does.

## 8. Lessons from the trials

- A free Colab runtime can disappear mid-session and its files go with it, so download as you go.
- Free Colab GPU time runs out after a few hours. Plan batches: generate all of an episode's audio and images in one
  session.
- If ComfyUI runs in the kernel's process group, a cell interrupt stops it too. Start it in its own session.
- Fish Drama 3 TTS is CPU-bound on a T4 (13.5 × real time), and DramaBox runs out of memory: don't use them.
- MiniMax Music 3 ignored the requested length (34 s for 60 s).
- Godot's GPU time is tiny; most of the time goes to encoding and start-up. Render PNG for lossless handoff.
- Natron's stable 2.5.0 crashed here; the RB-2.6 build works headless. Friction cannot render without its window.
- On Windows, ffmpeg 9 removed `-filter_script`: use `-/vf file`.
- Blender 5 changed some APIs (`parent_recursive` is gone; layered actions): check versions before reusing old scripts.

## 9. The brief the owner gives for each video

```
Video: <topic>, <length>, for <audience>.
Story: <3 to 5 beats, or a draft script>.
Look: <for example a clean 3D look with soft light, or a reference picture>.
Voice: <Kokoro am_michael | Qwen3-TTS ryan with emotion | designed voice: description>.
Music: <mood, BPM, vocals yes or no>.
Hardware today: <laptop only | free T4 available | L4 approved, budget US$X>.
Deliver: <1080p and 720p, captions, thumbnail> to <folder>.
```

Start by restating the brief as a plan of stages, with the method for each scene and an estimate of the time each
stage takes. Then wait for the owner's yes.
