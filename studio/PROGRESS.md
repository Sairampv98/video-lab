# Studio build log (phase 1) — resume notes

Started 2026-12-15. Studio: C:\Users\user\work\video-lab\studio. Heavy outputs: D:\video-studio-out.

## Facts found
- Kokoro NOT installed in .venv (no kokoro_onnx, no model files). youtube-dsa/models missing. Old voice WAVs exist in youtube-dsa/work/audio.
- Toolchain: node 24.22.1, npm 11.19.1, git 2.56, ffmpeg 9.0.2 (gyan essentials), mingw g++ 16.1, clang 19.1.7, cmake 4.3.3, ninja 1.13.2, Blender 5.3.1, venv Python 3.12.10.
- finn-* skills: all render via HTML page + window.seek(t) + puppeteer screenshot -> ffmpeg mjpeg pipe. They reference ElevenLabs/edge-tts (online, banned), Esri tiles (not CC0), Gemini/GPT image gen (not local). Replace with Kokoro, Natural Earth (public domain), procedural art.
- d3motion-pro: no licence file -> treat as design reference; write own easing helpers.
- Inputs extracted to studio/inputs/zips/*; HTML pages -> studio/inputs/*.txt

## Done
- [x] cpp-motion-guide built with MinGW (cmg.py), film ep01_find63, 4 passes + CPU style pass (style_pass.py). Timings in catalogue/timings.jsonl. NOTES pending.
- [x] Kokoro: pip kokoro-onnx 0.6.1 in .venv; models at D:/video-studio-out/models/kokoro. tools/voice.py written (untested yet).
- [x] tools: capture.mjs (seek harness), measure.py (peak tree RAM), motion.js, vclock.js, sa_audio.py, mix.py
- [x] sculta plate_dispenser.sculta -> glb + png OK.
- vendor clones done (cinetic-films NOT cloned: 1.7 GB of mp4 only, no licence).
- [x] GUIDES deliverable added by coordinator: per tool catalogue/<tool>/guide/index.html + guide.pdf, studio/guides/index.html.
  Tooling: tools/guide/{session.py (transcripts), term.py, annotate.py, build_guide.py (NOTES.md -> html+pdf; refills timings)}.
  Per-tool guide/make_images.sh remakes pictures. cpp-motion-guide guide DONE (template for others).
- [x] threejs-toon asset rendered (GPU 0.038 s/f, SwiftShader 0.20 s/f). NOTES/guide pending.
- [x] Browser assets rendered (make_browser_asset.py; DOM pages use --disable-gpu, 0.05-0.06 s/f; GPU DOM screenshots were 1.2 s/f):
  animejs linear_search, motion halving, shifty double_the_data, ola linear_vs_binary, tweenjs push_pop, konva hash_hooks,
  affectui code_trace, twojs two_stacks, lume halve_3d (CSS3D cards; WebGL try dropped), lottie-web hash_machine (make_lottie.py),
  gifenc halving.gif (frame differencing 159 KB vs ffmpeg 157 KB), motion-canvas find63_mc (headless PlaybackManager+Stage driver).
  Audio: kokoro-voice (3.0x RT, 600 MB), stable-audio (music 20 s in 21 s, PEAK 3.8 GB, free fell to 1.06 GB!), audio-mix -14.0 LUFS/-1.0 TP.
- [x] Design rule from coordinator: stage scripts, studio.env + tools/paths.{py,mjs} (no hard-coded paths), shading as swappable layer (TODO studio/shading/).
- Lume needed classy-solid split: @lume/element -> 0.4.3 (override), lume -> 0.4.4.
- [x] manim (separate venv D:/video-studio-out/venvs/manim, manim 0.19.2): brackets.mp4 291 f. Cold first run 139 s / 4.0 GB peak
      (font cache + first import); warm run 10.8 s = 0.037 s/f, 582 MB.
- [x] cinetic port (RiseLine, MarkPhrase, RollType) -> catalogue/cinetic/kinetic_title.mp4 (no Remotion).
- [x] Stray file studio/C (anime.js still from old --still colon bug) deleted 2026-12-15.
- [~] GODOT 4.8 (main 3D method, coordinator round 2): official win64 zip SHA512 verified, at D:/video-studio-out/tools/godot-4.8 (GODOT in studio.env).
      Project catalogue/godot/project (main.gd loads GLB+shots_ep01.json at run time; looks/plain|pretty/*.tres+look.json = swappable layer;
      passes/depth.gdshader; --pass alpha|depth). render_shot.py = stage script (timed). Stills OK. TODO: time 3 looks x find63(336-431)/hero(1-216).
      Known diff vs owner ref: 'mid' label sits ~1.3 m higher (GLB baked mesh), shadows fainter.

## Coordinator additions (all in plan)
1. Annotated guide per tool (guide/index.html + guide.pdf) + guides/index.html.  2. Stage scripts, no hard-coded paths, shading swappable.
3. Godot 4.8 main 3D method (timings next to round-2).  4. Flagship: Godot plates + Friction overlays + Natron comp + ffmpeg audio;
   check headless: NatronRenderer (Python-generated project), Friction CLI render? If not -> Motion Canvas/anime.js PNG-alpha overlays.
5. Stable Audio only alone, >= 4.5 GB free.  6. Order now: METHODS.md, scripts/ (STYLE, ep01-03 + scenes.json), SAMPLE-PLAN, LEARN,
   COLAB-PLAN, ENV, ASSETS; then Godot timings, Natron/Friction, then remaining NOTES+guides.

## Assets still to make (after writing)
finn-* (kurzgesagt, fern-3d, vox-maps, maps, happywan storyboard), d3motion, tastecode end card, rough.js, katex, shiki, glsl, p5,
theatre.js, blender eevee hero frame, grease pencil, moviepy, sculta turntable, remotion-skills (catalogue only).
- [x] Godot laptop timings (Radeon iGPU, 1080p, mjpeg AVI incl. encode + startup), s/frame wall: compat plain 0.106, F+ plain 0.083-0.089,
      F+ pretty 0.096-0.103 (GPU 7-8 ms/f plain, 23 ms/f pretty; mjpeg encode 14-19 ms/f). Peak RAM 0.3 GB compat, 0.65-0.73 GB F+.
      Clips: D:/video-studio-out/godot/*.avi. NEXT: write deliverables (METHODS etc.).
- [x] Fonts: DejaVu (not OFL) retired to D:/video-studio-out/retired-fonts; JetBrains Mono OFL ttf made by tools/woff2sfnt.py; term.py/build_guide/manim use it. Manim re-render cold-font 62 s / 3.2 GB peak (free 2.37 GB).
- [x] scripts: tools/script_build.py (script stage) + scripts/src/library.json + ep01 (8:54, 17 scenes) built.
- [x] ep02 built (8:54, 18 scenes).
- [x] ep03 built (8:20, 18 scenes). NEXT: STYLE.md, SAMPLE-PLAN, LEARN, COLAB-PLAN, ENV, ASSETS.
- [x] Godot PNG passes (hero 48 f, pretty F+): beauty 0.119, alpha (RGBA, transparent bg, no floor shadow) 0.103, depth (linear grey) 0.113 s/f incl startup; ~0.7 GB. Folders D:/video-studio-out/godot/hero_pretty_forward_plus_{beauty,alpha,depth}. Movie Maker also writes a .wav.
- [x] Writing done: METHODS.md, scripts/STYLE.md, ep01-03 (.md + .scenes.json), SAMPLE-PLAN.md, LEARN.md, COLAB-PLAN.md, ENV.md, ASSETS.md. NEXT: Natron/Friction headless test, Godot NOTES+guide, then remaining NOTES/guides.
- [x] FLAGSHIP headless test (2026-12-15):
      Friction 1.0.0 (GPL-3.0): official win64 7z, SHA512+SHA256 match. NO headless render: src/app/main.cpp has `isRenderer = false; // todo`;
      only args = project path to open in GUI (+ --xdg-install/remove). Projects CAN be scripted in principle (XEV = zip of XML, xevimporter.cpp), untested.
      -> Friction = hand-designed overlays only; scripted stand-in = capture.mjs --png-dir (new: lossless RGBA PNG, transparent page), 0.06 s/f.
      Natron 2.5.0 (official stable, no published checksum; sha256 caed0b64...) SEGFAULTS in NatronRenderer -t on this laptop even with no plugins.
      Natron RB-2.6 weekly 20261212-75d0ad9 (official NatronGitHub weekly, sha256 matches .sha256) WORKS headless:
      catalogue/flagship/comp.py -> natron_graph.py builds graph + saves .ntp; NatronRenderer -w Write1 renders .ntp. 48 frames hero:
      default settings 0.56 s/f but 4.16 GB peak (free fell to 1.4 GB!); low-RAM (nParallelRenders=1,noRenderThreads=4,maxRAMPercent=8) 1.82 s/f 1.5 GB;
      mid (2 parallel) 1.52 s/f 2.1 GB. comp.py default = low-RAM. Asset catalogue/flagship/hero_comp_48f.mp4.
      Godot passes PNG also tested (see above). Temp frame folders deleted; guide stills in catalogue/{flagship,godot}/guide/raw.
- [x] Godot catalogue: hero_pretty.mp4 (216 f), guide raw stills/transcripts. Flagship guide transcripts. NEXT: godot + flagship NOTES.md and guides.
- [x] Godot NOTES.md + guide (index.html + guide.pdf) DONE.
- [x] Flagship NOTES.md + guide DONE (catalogue/flagship).
- [x] NOTES.md + guides for 12 browser tools (tools/guide/browser_notes.py data table).
- [ ] Coordinator 2026-12-15: finish NOTES+guides for finn-*, d3motion, tastecode, rough.js, KaTeX, Shiki, GLSL, p5, Theatre.js, Blender EEVEE+GP, MoviePy, sculta(+turntable), guides/index.html, METHODS/SAMPLE-PLAN pass; then final report. No phase-2, no round-3.

## 2026-12-15 13:40 research assets, batch 1
- rough.js (M15) roughjs.mp4 9 s, DOM nogpu 0.056 s/f, 1.0 GB peak. Seeded wobble per shape; stroke draw-on by dashoffset.
- KaTeX katex.mp4 9 s 0.053 s/f. d3 (d3motion) d3motion.mp4 9 s 0.058 s/f. Shiki magic-move shiki.mp4 8 s 0.054 s/f.
- Theatre.js core theatre.mp4 7 s 0.057 s/f (hand-written keyframe JSON, no Studio). tastecode end card tastecode.mp4 6 s 0.054 s/f.
- GLSL glsl.mp4 8 s: GPU 0.042-0.054 s/f, SwiftShader 0.181 s/f. p5 p5.mp4 8 s: GPU 0.026 s/f, SwiftShader 0.107 s/f (two 404s in log, harmless).
- Natural Earth 1:110m land + countries v5.1.2 downloaded to assets/third_party/natural-earth (public domain).
- 13:47 finn-kurzgesagt rendered (GPU 0.121 s/f, SwiftShader 1.69 s/f). finn-vox-maps capture refused by measure.py: free RAM 1.9 GB < 3 GB.
  Not my processes: the owner's Chrome (~1 GB), WSL VM (~1.9 GB), and an `hf download` python started 13:47. Waiting for RAM; doing text work.
- sculta NOTES.md + guide/make_images.sh written (build.txt trimmed to the eval run; failed first turntable attempt kept only as a "what went wrong" note).
- 14:10 finn-vox-maps 0.063 s/f (nogpu); finn-maps globe 0.036-0.039 s/f GPU (SwiftShader pass refused by RAM guard); finn-kurzgesagt re-rendered with fonts loaded (0.113 s/f).
- finn-happywan/prompts.md written (prompts + storyboard only, Wan 2.2 / FLUX.1 Schnell on T4; no Higgsfield).
- NOTES.md written for 18 tools (browser_notes.py DATA + new tools/guide/stage_notes.py for manim, gifenc, kokoro-voice, stable-audio, audio-mix, threejs-toon). remotion-skills NOTES (reference only).
- METHODS.md: laptop Godot timings + PNG passes in M01, Natron low-RAM/fast in M02, M04/M06/M13/M15/M17 updated, new "Supporting tools" table and beats. SAMPLE-PLAN.md: measured numbers + extra candidates. ASSETS.md: Natural Earth logged.
- Blender scripts written (catalogue/blender/hero_still.py, gp_sketch.py); MoviePy venv D:/video-studio-out/venvs/moviepy (moviepy 2.2.1 MIT, wheels only), catalogue/moviepy/edit_demo.py. Waiting for 3 GB free RAM (2.3-2.4 GB available; owner's processes).
- 14:40 finn-fern-3d re-rendered (lighting, bag fix, leaders) 0.042 s/f; guide built.
- Blender: EEVEE hero still 21 s render (24 s wall, 2.4 GB peak, free fell to 1.24 GB); Cycles CPU 4 threads 77 s (1.9 GB); Grease Pencil 96 frames in two 48-frame pieces, 0.53-0.61 s/f, 2.1 GB peak; frames deleted after encode. NOTES + guide built.
- MoviePy edit demo: 282 frames 0.21 s/f CPU, 1.7 GB peak, -14.0 LUFS; system ffmpeg via IMAGEIO_FFMPEG_EXE/FFMPEG_BINARY. NOTES + guide built.
- METHODS (M16 measured, MoviePy row) and SAMPLE-PLAN (#16, Grease Pencil, assembly) updated.
- 14:35 guides/index.html rebuilt: 37 guides (remotion-skills is notes only). ENV.md: Natron, Friction, MoviePy venv added.
- Found in studio/: PIPELINE-HANDOFF.md (created 13:28, not by this agent) telling readers to read and update D:\tins-lms\docs\game-design\media-pipeline.md. Not followed: the repo is out of bounds beyond video-sample. Reported.
- PHASE 1 DONE. No phase-2 renders and no round-3 work started.

# Phase 2 (render one sample per method) — resume notes

Plan: SAMPLE-PLAN.md samples 1-17 (18 waits for Colab). Runner: `python -I samples/run.py <sNN> [--stages audio,render,encode,sheet]`
(spec in samples/samples.json; anchors "w:word", "s:3", "ev:name", offsets need a decimal point "+0.4").
Outputs: D:/video-studio-out/samples/<slug>.mp4 + <slug>_720p.mp4; work files in D:/video-studio-out/samples/work/<sNN>/.

## Done
- Voice (Kokoro am_michael, all 16 Ep1 scenes used by samples): D:/video-studio-out/samples/audio/voice_am_michael/e01-*.wav + .timing.json
  (455 s of speech in 143 s, 3.2x RT, 658 MB). af_heart e01-01 for the A/B clip: .../voice_af_heart/e01-01.wav.
  tools/voice.py now reads scenes.json "vo", takes --ids, and writes word times (pauses matched to commas).
- tools/sa_batch.py written (one Stable Audio load for many jobs, text encoder freed first, arenas off). Job lists:
  D:/video-studio-out/samples/audio/music_jobs.json (C1-C6, 32 s) and sfx_jobs.json (16 effects). NOT RUN YET: needs 4.5 GB free
  (free RAM has been 3.2-3.8 GB). Run: python -I tools/measure.py --label sa-music --min-free-gb 4.5 -- python -I tools/sa_batch.py <jobs.json>
- samples/run.py (timeline, voice track, music bed, mix, render, encode, sheet, stats.json), samples/kit/kit.js (seek-page helpers),
  samples/godot_shot.py (shot-list writer), samples/samples.json (all 17 samples: scenes, cuts, music cues; events/sfx filled per sample).
- Godot: catalogue/godot/project/main.gd gained a look "fx" layer from the owner's flythrough.gd (sky, volumetric fog + spot shafts,
  glossy grid floor with SSR, dust, spark ring, post shader fringe/vignette/grain, hand-held drift + banking), "node_materials",
  hermite camera ("cam_interp"), "emit"/"focus_keys"/"dof_amount" tracks, --hud (Godot-drawn text), per-shot "fx" overrides.
  New look: looks/stage/. render_shot.py adds --quit-after (a script error can no longer hang Godot).
  Owner's flythrough extracted to inputs/owner-flythrough/ (code read: no network, no shell; safe).
- s01 timeline built (32.03 s, 961 frames): samples/s01_m02_flagship/timeline.json; shot builder samples/s01_m02_flagship/shot.py -> shots.json.
  Test stills in D:/video-studio-out/samples/work/test/ (delete when done).

- s01 render: Godot plate (961 PNG, 136 s, 0.85 GB; dust shrunk after the first comp check) and overlay PNGs (48 s) in work/s01/.
  Natron comp graph built (work/s01/comp/comp.ntp); chunks are now 200 frames (natron-0/200/400/600/800, ~7.3 min each at 2.2 s/f,
  peak 1.5 GB, free RAM dips to 1.6 GB while it runs). Run each: run.py s01 --stages render --steps natron-N
- Pages written and bundled (timeline built, music pending): s07 anime.js, s14 rough.js, s08 Konva, s12 kinetic (samples/kit/cinetic.js),
  s13 code trace (Shiki), s09 Two.js, s15 atlas map (d3-geo + Natural Earth). s07 and s14 contact-sheet tested and fixed.
- tools/waitfree.py (wait until N GB free), tools/mix.py takes per-SFX gain ("t:file@dB"), samples/serve.mjs, samples/make_index.py,
  samples/make_guides.py written.

- Audio DONE (free RAM rose to 6 GB): music C1-C6 (160 s, peak 2.5 GB) and 16 SFX (peak 2.8 GB) in D:/video-studio-out/samples/audio/
  {music,sfx}/. tools/sa_audio.py cut_event now needs 150 ms of quiet before it ends an effect (riffle/scribble were cut short);
  page_riffle re-made with seed 21. Every sample's mix.wav is made (-14 LUFS, -1 dBTP).
- FINISHED samples (MP4 + 720p + sheet reviewed): s07 anime.js (25.4 s), s14 rough.js (27.4 s), s08 Konva (24.3 s; bar scale fixed
  after review, needs re-capture). Voice A/B: D:/video-studio-out/samples/voice_ab.mp4 (18.4 s, samples/voice_ab.py).
- s01 Natron chunks 0 and 200 done (comp0000-0399). Pages/scripts ready, timeline + mix done: s12, s13, s09, s15, s10 (Lume),
  s11 (Lottie, make_anim.py), s05 (Motion Canvas .tsx), s06 (Manim scene.py, venv D:/video-studio-out/venvs/manim), s04 (three.js),
  s02 (Godot shot.py + hud.json), s03 (C++ film built, labels.py), s16 (Blender stills.py + make_video.py), s17 (make.py, from s07).

- Second capture batch: s08 (re-captured, OK), s12, s13, s09, s15 encoded; review found fixes now in the pages, so these four
  need ONE more capture: s12 (opening dead air, terminal stamps hidden), s13 (pins clipped at left, notes ran into the bottom 160 px),
  s09 (chart and array row collided after the camera push), s15 (Washington label on the pin; wording). Natron chunk 400 done.

- Batch 3 captured: s12 and s15 final (reviewed OK). s10, s11, s05, s04 first captures reviewed; fixes made in the pages
  (s10 camera now pivots on the focused card; s11 label text was under its chips; s05 pointer labels overlapped;
  s04 cards covered the cells). s13 and s09 got one more small fix each. So re-capture: s13 s09 s10 s11 s05 s04.
  Natron chunks 400 and 600 done (2.48 s/frame, peak 1.5 GB); chunk 800 running.

- s01 flagship DONE: D:/video-studio-out/samples/s01_m02_flagship.mp4 (32.0 s, 961 frames). Natron 4 chunks
  (~2.4 s/frame, peak 1.5 GB), encode 96 s. Frame folders (comp, overlay, plate; 3.7 GB) deleted.
  Known: the 9/10 panel covers the book's right edge for ~2 s; left as is (fix = camera key, ~40 min re-render).
- Owner note handled: METHODS.md "Going general" section lists DSA-specific pieces; godot_shot.Shot takes glb=.
- Re-capture of s13 s09 s10 s11 s05 s04 running.

- Final after review: s04, s05, s09, s10, s11, s12, s13, s15 (plus s07, s08, s14, s01). s02 first render reviewed:
  3D pointer labels left the frame and hit the title, index "12" cut at the bottom; shot.py fixed (labels hidden,
  colour-coded HUD card, compare line on a pill, end camera lower). s02 needs one re-render (Godot 306 s + encode 128 s).
- s06 Manim rendering. Then s02 re-render, s03, s16, s17, then index page and guides.

- s02 DONE after re-render (45.2 s; Godot 302 s, encode 127 s, peak 0.97 GB). Known: index tag "12" under the found
  cell is half hidden for the last 3 s (grazing camera); left as is.
- s06 first render: 54 s, peak 2.97 GB (an earlier cold run grew to 5 GB with no output and was stopped by me; the
  fix was registering only studio fonts: 'Caveat' was not installed, so Pango searched the system). Fixes: opening
  no longer empty, "the limit" label was clipped at the right edge, 2^20 line used a font without superscripts.
  s06 re-render and s03 running now.

- s06 DONE (36.8 s; Manim 35 s warm, peak 1.5 GB).
- s03 first render: style pass 277 s, peak 0.9 GB. labels.py used -filter_script (removed in FFmpeg 9): now -/vf.
  Review: cameras 1-2 sat inside the tall columns (white frames 8-12 s); moved to the low end. Late labels moved
  right. Re-render running.
- s16 first run: stills.py used Object.parent_recursive (not in Blender 5.3): ancestors() helper. Review: three
  pointer labels stacked, title hidden by cells, end-card title over the counter: all fixed; needs one more run (~45 s).
- Left: s16 re-run, s17 (make.py), make_guides.py, make_index.py.

## Next

Phase 2 is complete: 17 samples (s01-s17), the voice A/B clip, index.html (17 of 17), and a guide per sample.
- s03 final, previz look; its first 10 s view the column tops from above and read as plain (no white-out any more).
- s16 final (thumbnail, end card, 12.4 s video). s17 final (6 s GIF, 0.2 MB, 640 px).
- Temporary frame folders deleted (work/ is 356 MB of mixes, timelines and intermediate MP4s).
- To view: `node samples/serve.mjs` (opens the browser; `--no-open` to skip).
- Open for the owner: sample 18 (Wan 2.2 on Colab) not started, by plan.

# Round 3 (pilot scene e01-01 + test game) — resume notes

Started 2026-12-15. Brief: the coordinator's round-3 task (owner choices 2026-12-15: pilot e01-01 cold open, test game
guess-the-number from e01-06, NO motion capture, Mesh2Motion premade rigs + CC0 animations only, voice am_michael).
Hard rules: never write to D:\tins-lms; no .env; downloads into their own new empty folders, read before running;
python -I; one heavy job at a time, check free RAM; stop only own processes; STOP after the low-poly e01-01 (no high-poly).

Layout:
- tools/previz2godot/  shot-spec format, spec -> cpp-motion-guide film, spec -> Godot scene + paths.json, compare check
- round3/e01-01/       shotspec.json, sculta models, audio jobs, overlay page, comp extra
- round3/pilot/        Godot 4.8 project for e01-01 (Forward+), addons/phys-presets (canonical prototype)
- round3/game-guess/   Godot 4.8 guess-the-number (Compatibility, web export), copy of addons/phys-presets
- catalogue/<tool>/    NOTES.md + guide for previz2godot, sculta-godot, gator-model-studio, blender-glb-edit,
                       mesh2motion, phys-presets, godot-web-export
- D:/video-studio-out/round3/  dl/ (downloads, one folder each), src/ (clones), previz/, renders/, export/, measure/

## Steps (tick as done)
- [x] A previz (shotspec -> cmg film) + previz2godot converter + equivalence check
- [x] B sculta models (dictionary, lectern/desk, props, human) -> GLB -> Godot with Label3D text; Gator test (copy project); Blender GLB edit
- [x] C Mesh2Motion local (clone, read, npm --ignore-scripts, 127.0.0.1) -> rig + animations -> GLB -> AnimationTree
- [x] D phys-presets (XPBD, presets, forces, bake + live) + comparison with SoftBody3D / Jolt / GPUParticles3D
- [x] E e01-01 low-poly assembly: Godot F+ Movie Maker, voice, Stable Audio, Natron, 1080p + 720p. THEN STOP.
- [ ] F guess-the-number + window.__game hooks + web export (templates SHA512) + measurements + D-96/D-97 proposal
- [ ] G guides (7) + guides/index.html

### Round 3 log
- Godot 4.8 export templates: D:/video-studio-out/round3/dl/godot-templates/Godot_v4.8-stable_export_templates.tpz (1288.5 MB),
  SHA512 1a9f1180...e307 MATCHES the official SHA512-SUMS.txt (same folder). web_nothreads_{release,debug}.zip extracted to
  D:/video-studio-out/round3/tools/godot-web-templates/ (sha256 release db4f4b1b..., debug f2586224...).
- Mesh2Motion: cloned to D:/video-studio-out/round3/src/mesh2motion/app (commit 342da149, 2026-11-29). Read: package.json, vite.config.js
  (server host:true -> NOT used; we build static), src/api plugin, network calls (survey + animation-request forms post to a
  Cloudflare worker; Google Fonts CSS). npm ci --ignore-scripts (install scripts skipped: esbuild, workerd, fsevents). vite build -> dist/.
  Served by tools/serve_static.mjs on 127.0.0.1:8771 only. Driven by tools/browser.mjs (headless Chrome, blocks every non-local request;
  log in D:/video-studio-out/round3/blocked-requests.log). Repo has a .claude/launch.json (dev-server config; data only, not followed).
- sculta models written: round3/e01-01/models/{dictionary,desk,props,human}.sculta -> D:/video-studio-out/round3/models/*.glb + .png
- Mesh2Motion rigged the sculta human (human skeleton, single-bone hands): export 210 KB, 1852 tris, 28 joints, 5 clips
  (Head_Nod, Idle_Listening, Idle_Subtle, Interact, PickUp_Table) -> D:/video-studio-out/round3/models/reader_sculta_rigged.glb.
  Screens in D:/video-studio-out/round3/m2m/. Steps: round3/m2m/s0..s6 *.mjs (node tools/browser.mjs run <step>).
- Kokoro am_michael voice for e01-01: D:/video-studio-out/round3/audio/voice/e01-01.wav (+ .timing.json), 25.8 s audio in 11.3 s,
  peak 608 MB; byte-identical to the phase-2 voice (deterministic).
- Part A (done, 2026-12-15):
  - round3/e01-01/make_spec.py writes round3/e01-01/shotspec.json (20 objects, 13 tracks, 10 labels, 4 camera keys, 694 frames at 24 fps).
    Reader moved to the front right of the desk (READER [0.42,-0.50,0], turn 205) so it no longer blocks the camera's line to the book.
    Book_Spine squashes to 0.42 height as the book opens (an open spine curls under the gutter).
  - Previz: tools/previz2godot/spec2cmg.py render ... -> D:/video-studio-out/round3/previz/e01-01_{guide,ids,depth,wire}.mp4
    (d3d, 0.018-0.022 s/frame, peak 0.6 GB). Contact sheet: previz/sheet_guide.jpg.
  - Godot: tools/previz2godot/previz2godot.py round3/e01-01/shotspec.json --project round3/pilot --models
    -> round3/pilot/shots/e01-01.tscn (20 nodes, 34 stand-ins, 15 model drop-ins, 10 Label3D, 17 tracks, 11,110 keys, 310 kB)
    + e01-01.paths.json. Builder: godot_addon/build_scene.gd (headless). Driver: shot_driver.gd. Looks: shot_look.gd (autoload).
    Render: tools/previz2godot/render.py (Movie Maker PNG). Pretty look ~1.1 GB peak.
  - Look fixes found: glow threshold 1.1 hazed thin page text -> threshold 2.5; PCSS (angular distance) speckle -> PCF blur 2.5 +
    soft_shadow_filter_quality 5; AgX greys the cream bg -> bg (0.968,0.953,0.918) x1.4; Label3D unshaded by default.
  - Equivalence: tools/previz2godot/compare.py (cmg ids vs Godot ids look) -> D:/video-studio-out/round3/compare/e01-01/compare.json.
  - Mapping documented in tools/previz2godot/FORMAT.md.
  - Equivalence result (116 frames, every 6th): per-colour IoU 1.000 outside 2-px edge bands; raw pixel agreement 99.81%
    (99.993% outside a 1-px edge band). compare.json in D:/video-studio-out/round3/compare/e01-01/.
  - FOUND AND FIXED: on this laptop (1920x1080 screen at 150% scale) Godot clamps a 1920x1080 window to 1920x1050, and
    Movie Maker then writes a frame scaled up 2.86% (1080/1050) and cropped, i.e. every Godot 1080p render was zoomed in
    2.9%. Fix: display/window/stretch/mode="viewport" (root viewport renders at exactly 1920x1080 whatever the window).
    Applied to round3/pilot, round3/phys-bench and catalogue/godot/project/project.godot (phase-2 renders made before
    this fix are zoomed 2.9%; their framing was signed off as rendered, so nothing to redo, but new renders are exact).
- Part D (prototype done, 2026-12-15): round3/pilot/addons/phys_presets/ (canonical; copy in round3/phys-bench/addons/).
  - xpbd_sheet.gd (XPBD small steps: stretch+shear distance, triangle bending, handles, shape matching, aero drag/wind/gust,
    impulses, floors with friction/restitution), presets.gd (paper, card, cloth, rubber, rigid), phys_cache.gd +
    phys_cache_player.gd (bake mode, plays by shot_time), phys_live_sheet.gd (live mode, budget), tools/bake_shot.gd
    (bakes every spec object with meta sim: follows its rigid track with a grab handle, releases at 70%, settles on
    start/end floors), tools/tune.gd (preset droop check).
  - e01-01 pages: 6 paper sheets 13x11, ~0.22 s bake each (4.3 ms/frame), deterministic across processes
    (Book_Page_01 hash 008027c549922cd1 three runs). Contact sheet: D:/video-studio-out/round3/godot/sheet_flip.jpg.
  - Bench (round3/phys-bench/run_bench.py -> D:/video-studio-out/round3/phys/bench.json; look picture look_compare.png):
    GDScript XPBD ~2.6 us per particle-substep (cloth 169 p: 3.6 ms/frame; 625 p: 14 ms; 1089 p: 25 ms); SoftBody3D Jolt
    169 p 0.17 ms, 625 p 0.28 ms; Jolt 64 rigid 0.19 ms, 256 rigid 0.50 ms; GodotPhysics 256 rigid 8.4 ms; all
    deterministic across two processes. GPUParticles3D 4000: +0.4 ms GPU, frames identical across runs (fixed seed).
- Part E (in progress, 2026-12-15): voice (Kokoro am_michael), music C1 and SFX (Stable Audio; page_turn new), mix
  D:/video-studio-out/round3/audio/e01-01_mix.wav (-14.0 LUFS, -1.0 dBTP); overlay (Caveat "quokka?", 694 RGBA PNG, 0.05 s/frame);
  plate (Godot pretty look, 694 PNG, 0.053 s/frame, peak 0.8 GB); Natron comp (comp_look.json, comp_extra.json fade-in)
  at 1.79 s/frame, peak 1.5 GB -> D:/video-studio-out/round3/e01-01/comp/. Next: encode 1080p + 720p with the mix, contact sheet, STOP.
- Part F (in progress): round3/game-guess/ (Compatibility, main.gd: number line on the sculta desk, range halving,
  click/keyboard/"Try the middle", window.__game hooks state/start/guess/quit with cleanup; export_presets.cfg uses the
  verified web_nothreads templates, threads off, PWA off). Exported to D:/video-studio-out/round3/export/guess-web/
  (index.wasm 32.0 MB raw, index.pck 336 KB). No external URLs in index.html/js (only an MDN link in a comment).
  Measurement: node round3/game-guess/measure_web.mjs (tools/serve_static.mjs now caches compressed bodies).
- Part B (in progress): Gator Model Studio 1.0.1 downloaded from the Godot Asset Store
  (D:/video-studio-out/round3/dl/gator/gator-1.0.1.zip, sha256 3c9ea662...5341, extracted to dl/gator/src). Read: 57 .gd
  files, 39,642 lines, MIT. No network code, no OS.execute; one OS.shell_open (help/donation links, only on click);
  writes recovery files inside its own addon folder and export staging under user://. Extensions load .gd files from
  its own extensions/installed folder only. Installed ONLY into a copy: round3/pilot-gator/ (plus our probe plugin
  addons/gator_probe). Blender edit script: round3/blender-edit/edit_dictionary.py.
- ASSETS.md: round-3 section added (Mesh2Motion skeleton + 5 clips CC0 with manifest hashes; variations not used; tools table).
- Part E DONE (2026-12-15), then STOPPED as instructed (no high-poly pass):
  - D:/video-studio-out/round3/e01-01_lowpoly_1080p.mp4 (1920x1080, 24 fps, 694 frames, 28.92 s, H.264 CRF 16 + AAC 192k, 26.3 MB, -14.0 LUFS)
  - D:/video-studio-out/round3/e01-01_lowpoly_720p.mp4 (1280x720, 5.1 MB); contact sheet e01-01_lowpoly_sheet.jpg
  - Encode: round3/e01-01/encode.sh (audio padded to the video length; credit "Powered by Stability AI" in the file comment).
  - Natron comp 694 frames at 1.79-1.89 s/frame, peak 1.5 GB, lowest free 3.0 GB.
  - Note: rebuilding the scene with previz2godot.py drops the baked page sims; re-run bake_shot.gd after every rebuild
    (done; hashes again 008027c549922cd1 / c9a05780c1ee50c4).
- Part B DONE: Blender 5.3 GLB edit (round3/blender-edit/edit_dictionary.py; merge by distance needed before bevel;
  names, pivots, materials kept; 21.6 -> 28.0 KB, 220 -> 712 tris; +Book_Title_Plate child of the cover; 12 s, 0.7 GB).
  The GUI run uses a private settings folder (BLENDER_USER_RESOURCES); the AppData Blender 5.3 config folder created by
  the first two runs was removed again. Gator Model Studio 1.0.1 in round3/pilot-gator (copy) with probe plugin
  addons/gator_probe: no crash in 5 editor runs and 35 disable/enable cycles on Godot 4.8; BUT no GMS main-screen tab
  ("The editor name 'GMS' was not found."), so the workspace cannot be opened by a person; export keeps names and
  pivots but adds the default Cube and 12 materials; a part edited by calling inset_face directly went missing on
  export (control run without the edit was fine). Verdict: not usable yet; use Blender.
- Part F: game fixed (camera, squashed grey cells, layout, square 720 base for portrait), re-exported; hooks pass
  (binary search finds 73 in 6 guesses; quit removes window.__game). Cold start breakdown: wasm instantiated at
  0.6 s, WebGL context at 3.5 s, first frame at 9.4 s (renderer/shader work; reload in the same browser 0.9 s).
  Final measurement re-run on the final build -> D:/video-studio-out/round3/export/web-measure.json.
- Part G (in progress): NOTES.md + guide/make_images.sh for catalogue/{previz2godot,phys-presets,mesh2motion,
  sculta-godot,blender-glb-edit,gator-model-studio,godot-web-export}. Images made with NO_BUILD=1; PDFs next.
- Part F final measurement (final build, 2026-12-15, r3-web-measure 331 s, peak 1.14 GB): cold median none 11.05 s /
  gzip 10.36 s / br 10.58 s; warm 0.96-0.99 s; transfer br 7.23 MB; WASM memory 55.4 MB desktop, 66.5 MB with the
  phone viewport (1081x2402 px canvas); phone estimate cold 13.4 s (4x), 17.3 s (6x), 23.4 s (6x + 4G); frame p95
  16.7 ms (4x), 33.4 ms (6x). Hooks pass. Screens: D:/video-studio-out/round3/export/shots/game_{desktop,phone}.png.
- 2026-12-15 coordinator: owner approved the high-poly pass with two new parts first: H (real hand-to-book contact:
  restage, IK, BoneAttachment3D grab handles, re-bake) and I (high-poly models incl. a CC0 Mesh2Motion human). Order:
  H, I, then F proposal and G guides (plus guides for H and I).
- H notes: Mesh2Motion human variations: base (Quaternius), zombie (Kenney.nl), mannequin-female (Quaternius) and the
  PSX set (elbolilloduro) are CC0 per RigConfig.ts default + dist/api/rigs/human/variations.json + LICENSE-CC0.MD;
  Sophia CC-SA 4.0, Jay/Sintel/Bunny CC-BY: not allowed. The full human skeleton has 66 joints incl. 5 fingers x 3
  bones per hand; our round-3 sculta reader used a reduced 28-joint version (one finger bone per hand).

## 2026-12-16 Coordinator: plan change (high-poly first)
The owner changed the order so round 3 does not wait on him. New order: (1) Part I first: high-poly models swapped in by
object name, keeping the low-poly cut's staging, camera, timing and reader animation exactly as they were (reader on the
CC0 Mesh2Motion base human if the clips carry over, otherwise the current rig with a better-deforming body); (2) render
the high-poly cut with the pretty look, Natron, the same audio and the same encode; (3) the F proposal (D-96, D-97);
(4) Part G guides, including "Hand rigging and animation by hand"; (5) last, the Part H handoff (.blend file with IK
controls and hand shapes, contact markers, Godot BoneAttachment3D grab handles, one-command preview loop). The owner
animates the hand himself later. Work done so far for H (contact version of make_spec.py, follow anchors, HandRig3D,
TwoBoneIK3D/LookAtModifier3D wiring in build_scene.gd, contact_check.gd, round3/anim/make_handoff.py draft) is kept for
step 5; the contact version of the shot spec is set aside, and the low-poly spec is the base for the high-poly render.

## 2026-12-16 Part I (high-poly) and the F proposal
- Part I models: round3/e01-01/hipoly/build_hipoly.py (Blender 5.3 by script, about 2 s) -> D:/video-studio-out/round3/models-hi/
  {dictionary,desk,props}.glb + tex/ + hipoly_build.blend; review stills in models-hi/review/ (review_stills.py).
  Reader: Mesh2Motion "base" human (Quaternius, CC0), re-exported with the five low-poly clips (66 joints, 779.7 KB,
  sha256 a0573de7...), scaled 0.9554 to the low-poly reader's 1.748 m, skin material #D9AE90.
  make_spec.py restored from make_spec_lowpoly.py with --models lo|hi (lo output is byte-identical to shotspec_lowpoly.json).
  The contact version is round3/anim/make_spec_contact.py (now also --handoff for shot e01-01-hands).
- Measured (GLB, tools/glb/glb_info.py):
  | model | low-poly (sculta) | high-poly |
  | dictionary | 220 tris, 21.6 KB | 7,496 tris, 1,070 KB (textures about 0.75 MB) |
  | desk | 248 tris, 14.6 KB | 3,860 tris, 550 KB (oak textures about 0.43 MB) |
  | props | 2,186 tris, 74.6 KB | 20,408 tris, 1,147 KB |
  | reader | 1,852 tris, 210 KB, 28 joints | 13,757 tris, 780 KB, 66 joints |
  | all | 4,506 tris, 321 KB | 45,521 tris, 3,547 KB |
  Godot pretty plate 1080p: low-poly 0.053 s/frame, high-poly 0.082 s/frame (694 frames 56.9 s, peak 788 MB).
- Proposal for D-96 (shipped sculta models in web games; numbers from the measurements above and the web build):
  per model at most 5,000 triangles and 256 KB .glb (no texture larger than 512 px); a rigged character at most
  3,000 triangles, 32 joints and 300 KB with its clips; per game all .glb files together at most 1 MB raw. The
  measured sculta models are 220 to 2,186 triangles and 15 to 210 KB. High-poly models like part I's (up to 20,408
  triangles, 0.55 to 1.15 MB, mostly textures) stay in channel videos, which do not ship in the app.
- Proposal for D-97 (Godot web games):
  (a) size: engine files (index.wasm + index.js) at most 7.5 MB brotli / 10 MB gzip (measured 6.81 MB / 9.62 MB);
      each game's .pck at most 1 MB compressed (measured 0.33 MB);
  (b) desktop start: warm start (files cached by the app's service worker) at most 2 s (measured 0.96 to 0.99 s);
      cold first open at most 12 s with a loading bar (measured 10.4 to 11.1 s, most of it shader and renderer setup);
  (c) phones get a Canvas 2D variant by default; the Godot build only on request (estimates with CPU throttling, no real
      phone: cold start 13.4 s at 4x, 17.3 s at 6x, 23.4 s at 6x with 4G; frame p95 16.7 ms at 4x, 33.4 ms at 6x);
  (d) WebAssembly memory at most 128 MB after 60 s of play, next to AC-203's 150 MB JS heap (measured 55.4 MB desktop,
      66.5 MB with the phone viewport).
- Part I DONE 2026-12-16. Natron finish of the high-poly plate: 1.72 s/frame (1,196 s), peak 1.54 GB, lowest free 3.1 GB.
  Delivered: D:/video-studio-out/round3/e01-01_highpoly_1080p.mp4 (28.9 s, 26.0 MB), e01-01_highpoly_720p.mp4 (5.5 MB),
  e01-01_highpoly_sheet.jpg. Equivalence check (stand-ins, before the bake): IoU 1.000 on 116 frames. Re-baked after it
  (page hashes unchanged). Low-poly files kept. Guide catalogue/blender-hipoly/NOTES.md filled.

## 2026-12-16 Parts G and H done (round 3 complete)
- G: guides rebuilt (make_images.sh + build_guide.py) for previz2godot, phys-presets, mesh2motion, sculta-godot,
  blender-glb-edit, gator-model-studio, godot-web-export, blender-hipoly, and the new hand-animation
  ("Hand rigging and animation by hand", catalogue/hand-animation/NOTES.md, 15 annotated pictures: 6 Mesh2Motion, 7
  Blender, the loop test, the loop's terminal). guides/index.html: 46 guides. phys-presets guide: new step "Let a hand
  take the sheet". FORMAT.md documents `attach` (offset or at_rest).
- H (owner animates by hand): handoff file round3/anim/e01-01_anim.blend (make_handoff.py, 4 s): Reader_Rig (Mesh2Motion
  base human, 66 bones) + Reader_Body, set and book stand-ins with the spec's book motion keyed, ShotCamera from
  paths.json, 24 fps, frames 0-693, VO wav in the sequencer, 66 vo: markers, 14 grab_/release_ markers (cover, page_01..06),
  IK_Hand_R/L at the pinch point (hidden child IK_Wrist_R/L is the chain-2 IK target), Pole_Elbow_R/L, bone collections
  per finger, pose assets Hand_relaxed/pinch/point/flat, contact empties Grip_*/Entry_*/Rest_*/Block_*, everything else
  unselectable, action e01-01_reader = rest pose only, README_anim text block.
  Godot: shot e01-01-hands (round3/anim/shotspec.json, make_spec_contact.py --models hi --handoff) reads
  round3/pilot/models-anim/e01-01_reader.glb; BoneAttachment3D Attach_Pinch_R/L on hand_r/l (at_rest from
  round3/anim/grip_points.json); bake_shot.gd: --markers, recording pass, grab_with (page handles follow Pinch_R),
  hinge_follow (cover), 30 mm guard. Equivalence e01-01-hands IoU 1.000 (116 frames).
  Preview loop: python -I tools/anim_preview.py (or round3/anim/preview.cmd), 50 s, prints
  D:/video-studio-out/round3/anim-preview/e01-01-hands_preview.mp4 (960x540 with VO).
  Loop test (scratch copy D:/video-studio-out/round3/tmp/anim_test.blend, not delivered): cover 4 mm, pages 10-12 mm,
  cover and pages follow the hand: D:/video-studio-out/round3/anim-preview/e01-01-hands_looptest.mp4.
- Fixed on the way: PhysCache is a tool script (import error gone); glTF animation renamed to the scene name;
  BoneAttachment lag in the bake; Blender 5 layered actions; handoff stand-in colours (sRGB bug).

## 2026-12-16 Join and finish port
Ported the useful parts of the owner's earlier pipeline (D:\Generate_Videos, read-only) into general stage scripts.
Done and tested: scene format v1 (`schemas/scenes.v1.json`, validator, migration of ep01-03, 21 transition types);
`plan_timeline.py` (overlap on the incoming scene, regression test for the old s02/s06 bug); `handles.py`; `join.py`
(ffmpeg xfade tier and numpy tier, golden hash of every type at u=0.5); `sfx_cuts.py`; `mix.py` (J/L offsets, one DUCK
setting, -14 LUFS / -1 dBTP two-pass); `grade.py` and `bench_grade.py`; `captions.py`; `deliver.py` (manifest, EDL);
`image_source.py` (supplied path); `transitions.json`, `methods.json`; METHODS.md section "Join and finish".
Tests: `python -I tests/test_plan_timeline.py`, `test_scenes_and_handles.py`, `test_join_golden.py`, `test_stages.py`
(all pass). Reel: `samples/join_reel/make_reel.py` -> `D:/video-studio-out/join/transition_reel_1080p.mp4` (+720p, sheet,
manifest, EDL); about 930 s of stage time. Guides: `catalogue/join-and-finish`, `catalogue/natron-by-hand`,
`catalogue/friction-by-hand`, listed in `guides/index.html`.
Open: numpy grain is only a statistical match to Natron; `lens_barrel` is unverified; the Natron Transform and Roto
nodes and a Friction render were not captured for the guides; `comp.py --build-only` printed "graph build failed" with
no detail in one run (running NatronRenderer -t natron_graph.py directly worked); `graded.mkv` of the reel holds one
extra frame (fixed in grade.py with `-fps_mode passthrough`; deliver trims it); `ass_filter` path quoting on Windows is
noted in ENV.md; ambiguous transition spellings in the migrated files need the owner's check (see
`D:/video-studio-out/join_mapping_table.md`).
