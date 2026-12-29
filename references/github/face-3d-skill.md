# face-3d-skill (face-3d)

- Code: https://github.com/f/face-3d-skill, commit `f2d8aeb45880bd6db8da3d07c8a6f8607aa48f6a` (28 December 2026)
- What it is: a Claude Code skill (SKILL.md, references, Python scripts) that builds a moving 3D head of a real person from two or more phone videos:
  once around the calm face, then faces into the lens. Face points (MediaPipe) and thousands of skin features give the cameras; ICT's generic head
  (ICT-FaceKit, 26,719 points, 100 identity and 53 expression shapes) is bent onto them, then freely wrapped. Skin is unlit from the frames, eyes,
  moods, hair strand by strand, shirt and glasses follow. Result: a web page (three.js) with moods and sliders, optionally a Blender file with
  ARKit-named shape keys; all data as numpy files in `work/`. No GLB of its own.
- Licence: the skill MIT (Fatih Kadir Akin). Fetched by its setup, never in the repo: ICT-FaceKit light model MIT (USC ICT), MediaPipe Face
  Landmarker and selfie segmenter models Apache-2.0 (Google), Python packages BSD/MIT/Apache, pillow-heif with LGPL/GPL codec libraries inside.
  A finished page carries three.js (MIT) and the ICT head (MIT): keep both licence lines. Selling films, comics and games made with it is allowed
  by these licences; the skill's own rules allow only the user's own face or an adult who agreed, never public figures or pictures from the web.
- Limits, by its own words: tested on one person, a Mac; Linux "written for it, not tested"; no lip sync; long hair, beards and head coverings
  rough; a likeness for the screen, not a measurement. Real faces only: it fits MediaPipe's face points.
- For us: tested on our GNM head as a made-up person, 28 December 2026: the face came back within 0.40 mm (half) / 0.93 mm (90 %), the moods at
  about 0.6 strength, 101 minutes on 4 CPUs. `docs/research/2026-12-28-face-hand/REPORT.md`.
- Status: run and tested, nothing wired in. Verdict USE PARTS: camera solve and wrap, held-out checks, mood picking, iris measure, strand hair;
  our own `face_glb.py` makes a GLB of its head.

Credit line: Face method: face-3d-skill (Fatih Kadir Akin, MIT); generic head: ICT-FaceKit (USC ICT, MIT).
