# LEARN: the ideas under every tool here

Short first-principles notes. Each section ends with where the idea lives in this studio.

## 1. The frame clock

A video is a list of still pictures shown at a fixed rate. At 30 fps, frame `n` is shown at time `t = n / 30` seconds.
An animation is a function `picture(t)`. To render it you evaluate that function at `t = 0, 1/30, 2/30, ...` and save
each picture. Two rules follow:

- The picture must depend only on `t`, never on how long the computer took. Real-time engines advance by wall-clock
  time, so a slow frame makes the animation jump. For video we fix the step: Godot's `--fixed-fps 24` pretends exactly
  1/24 s passed per frame, however long the frame took. Browser pages expose `seek(t)` and our capture tool calls it.
- Libraries that read the clock themselves (`performance.now`, `Date`, `requestAnimationFrame`) are given a fake clock
  that only moves when we say (`tools/vclock.js`). That is what made Ola and Lume deterministic.

Determinism also means seeded randomness: particles and "random" wobbles use a fixed seed so a re-render is identical
and a render can resume in the middle (`--from/--to`).

Studio: `tools/capture.mjs`, `tools/vclock.js`, Godot Movie Maker, `catalogue/godot/render_shot.py --from --to`.

## 2. Easing

Moving from `a` to `b` over a duration is `value = a + (b - a) * e(u)`, where `u` goes from 0 to 1 and `e` is the easing
curve with `e(0) = 0` and `e(1) = 1`.

- Linear `e(u) = u`: constant speed, starts and stops instantly. Looks mechanical; good for scans.
- Smoothstep `e(u) = 3u² - 2u³`: zero speed at both ends (its slope is `6u - 6u²`, which is 0 at 0 and 1).
  The round-2 shot files use this.
- Cubic in-out: `4u³` for the first half, mirrored for the second; a little snappier.
- Back-out: overshoots past 1 and settles, `e(u) = 1 + (s+1)(u-1)³ + s(u-1)²` with `s ≈ 1.7`; reads as "pop".
- Springs (Motion library) solve `x'' = -k(x - target) - c x'`; the look depends on stiffness `k` and damping `c`, not on a duration.

Our ears and eyes read acceleration as weight. Big things ease slowly, small things snap.

Studio: `tools/motion.js` (easings), STYLE.md section 6.

## 3. Splines (paths and camera moves)

A camera that goes through several keyframes needs a smooth path through them. A straight line between keys has
corners: the speed changes direction suddenly. Splines fix this.

- Catmull-Rom: the curve passes through every key; the tangent at a key is half the vector between its neighbours.
  Good for camera positions because you place keys where the camera should be.
- Bezier: each segment has two control points that pull the curve; the curve passes through the end points only.
  Used by Lottie, SVG and After-Effects-style tools.
- Separate *where* from *when*: the spline gives the path; an easing curve on the path parameter gives the timing.
  Re-parameterise by arc length so equal time steps cover equal distance.

Studio: scene `camera` keys in `scripts/*.scenes.json`; Godot interpolates them; three.js uses `CatmullRomCurve3`.

## 4. Shading

Shading decides how bright each pixel is from the light, the surface and the eye.

- Lambert (diffuse): brightness = `max(0, N · L)`, the cosine between the surface normal `N` and the light direction `L`.
- Specular highlights come from the half vector `H` between light and eye; physically based shading (PBR, as in
  Godot and Blender) uses roughness and metalness to shape that highlight and conserves energy.
- Shadows: is the light visible from this point? Shadow maps render the scene from the light and compare depths.
  Soft shadows (PCSS) blur more the further the shadow is from its caster, like real area lights.
- Ambient occlusion (SSAO) darkens creases where little light can reach; it grounds objects.
- Toon shading quantises `N · L` into 2 or 3 bands and adds outlines; it reads like a diagram.
- A shadow catcher is a floor that is invisible except for the shadows on it, so objects sit on any background.

Studio: Godot `looks/<look>/` (swappable), three.js toon ramp, Blender EEVEE for stills.

## 5. Colour

- Light adds up linearly, but screens and PNGs store sRGB, a curve close to a 2.2 power that gives dark tones more codes.
  Do lighting, blurs and blends in linear values, convert to sRGB once at the end. Blending in sRGB makes dark fringes.
- A rendered scene can be far brighter than white. Tone mapping squeezes it into 0..1. AgX (used in the pretty look and in
  Blender) desaturates very bright colours gracefully instead of turning them neon; "linear" just clips.
- Exposure is a multiplier before tone mapping; one stop is a factor of two.
- Contrast for text: WCAG ratio `(L1 + 0.05) / (L2 + 0.05)` of relative luminances; keep 4.5 or more.
- Colour meaning beats colour beauty: one role, one colour, every episode (STYLE.md section 3).

Studio: `environment.tres` (tone map, exposure), `library.json` palettes.

## 6. Compositing

A composite stacks layers. Each layer pixel has colour `C` and coverage alpha `a`.

- The "over" operator with premultiplied colour: `out = C_front + (1 - a_front) * C_back`. Premultiplied means the
  colour is already multiplied by alpha; it avoids dark halos on edges and is what Natron and Godot's alpha pass expect.
- Passes: render the beauty, an alpha (coverage), a depth (distance from the camera) and ID mattes separately, then
  decide in the comp: depth drives fog and depth of field, IDs let you grade one object.
- Grade, glow, vignette and grain are applied after the layers are merged, in linear light; grain goes last.
- Keep every intermediate lossless (PNG, EXR). A lossy file decoded and re-encoded loses detail each time.

Studio: Godot `--pass beauty|alpha|depth`, cpp-motion-guide ID and depth passes, Natron in the flagship method.

## 7. Loudness

- Peak level says how high the waveform goes; loudness says how loud it sounds. They differ a lot.
- LUFS (EBU R128 / ITU-R BS.1770) measures loudness with a filter shaped like hearing and a gate that ignores silence.
  YouTube turns down anything louder than about -14 LUFS, so we master to -14 integrated.
- True peak (dBTP) estimates the peak between samples after conversion; keep it at -1 or lower so encoding does not clip.
- Voice is the anchor. Music sits 18 to 20 LU under it, and a sidechain compressor ducks the music further whenever
  the voice speaks (attack about 30 ms, release about 400 ms).
- Two-pass loudnorm in ffmpeg: measure first, then apply the exact gain, so the result lands on target.

Studio: `tools/mix.py`, the `audio-mix` catalogue entry (-14.0 LUFS, -1.0 dBTP measured).

## 8. Speed: where the time goes

- Time per frame = draw + read back + encode + per-frame overhead. On this laptop Godot draws a pretty frame in 23 ms,
  but the whole frame costs about 100 ms: the rest is copying the image off the GPU and compressing it.
- Chrome screenshots of DOM pages were 20 times slower with the GPU on (1.2 s against 0.06 s) because the screenshot
  waits for the GPU to hand the image back. Canvas pages avoid that path with `toDataURL`.
- Memory: stream frames into ffmpeg instead of keeping them; run one heavy process at a time; check free RAM first
  (`tools/measure.py` records peak RAM and the lowest free RAM seen).

Studio: `catalogue/timings.jsonl`, METHODS.md table.
