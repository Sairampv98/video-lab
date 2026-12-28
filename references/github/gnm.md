# GNM (Generative aNthropometric Model), Google

- Code: https://github.com/google/GNM, commit `69a73d4e70c0daacdb2af9e71cc8e52260868781` (21 December 2026). Models: Hugging Face
  `google/gnm-v4` (`v4_0/gnm_head.npz`, `gnm_openxr_head.npz`, `gnm_body.npz`), `google/glr-v4` (`v4_0/tflite/glr_head_small`,
  `glr_head_large`), `google/gmr-v4` (`v4_0/tflite/gmr_head`), `google/gnm-expression-mapper-v4` (`v4_0/tflite/gnm_head_pca_to_openxr`).
- What it is: statistical 3D human models and the tools that read faces from pictures. GNM Head: 17,821 points, eyeballs, teeth, tongue,
  253 shape numbers and 383 expression numbers; an OpenXR version with 68 named expressions. GNM Body (preview of 21 December 2026): body,
  head and hands in one mesh of 37,105 points, 64 joints (4 per finger) and a rig of 88 joints that keeps twisted wrists and elbows round.
  GLR finds 729 points of a face with how sure it is of each; GMR guesses a whole GNM head from one picture; the mapper turns GNM's 383
  expression numbers into the 68 OpenXR ones. Two small samplers inside the code make 20 named expressions and new faces.
- Licence: Apache-2.0, code and models. Selling films, comics and games made with them is allowed; keep the licence and the notice with anything
  we pass on. The model cards rule out biometric identification, surveillance and medical use.
- Limits, by their own words: bare geometry, no hair, clothes or skin pictures; trained mostly on adults from North America and Europe; the body
  has no pose correctives yet; GLR and GMR want one cropped human face; the mapper always gives 0 for gaze.
- For us: realistic faces for characters from pictures (in use since 25 December, `studio/tools/gnm_head.py`), face tracking from video to
  drive the 52 ARKit shapes our characters carry, emotions by name, made-up people of any build. Tested 28 December 2026:
  `docs/research/2026-12-28-gnm/REPORT.md`.
- Status: head, OpenXR head and the small landmark finder used; the rest run and tested here, nothing new wired in.
  Verdicts: head, OpenXR head, small landmark finder, mapper, expression sampler **USE**; body, large landmark finder, GMR **USE PARTS**;
  the fitter **IDEAS ONLY**.

Credit line: 3D human models and face tracking: GNM (Google, Apache-2.0).
