# The rest of SAI's toolkit zip: what video-lab could take from each

25 Dec 2026, beside `docs/VIDEO_TOOLKITS.md` (which covers the three main toolkits). Read as notes only: nothing was run,
copied or committed. Licences marked *(check)* are from memory, not read in the repo.

| File | What it is | What video-lab could take | Catch |
|---|---|---|---|
| 14 repos to animate your website (saved page) | A list of animation libraries, each with a prompt | **Manim** (math animation in Python, CPU) and **Motion Canvas** (code explainers in TypeScript with a live preview) for the DSA channel's arrays, trees and pointers; Ola-style rolling counters for pages | Manim, Motion Canvas MIT *(check)*; Remotion skills need Remotion's licence; anime.js and Lottie we have (M11); AffectUI not checked |
| d3motion-pro-skill | A design system for spring-physics UI motion (magnetic buttons, jelly sliders, odometers) | The spring and odometer recipes as an anime.js page method | Exports through the d3motion.pro website; no licence stated |
| video_making (five finn-* skills) | Our own earlier skills, already named in `studio/METHODS.md` | The "20 viral ..." blueprint lists in finn-fern-3d, finn-vox-maps and finn-kurzgesagt as script seeds | finn-happywan needs paid online video models; the `fetch_archival.py` scripts download media whose licences must be checked |
| DeepSeek 3D Design Toolkit (PDF) | Prompts that build three.js walk-throughs from room photos plus measurements, or from a building GLB | A set piece "room from photos and measurements", next to `floor_plan` in `script3d.py` | Needs a model to read the photos; prompts only |
| DeepSeek_Full_Tutorial_Toolkit | How to run DeepSeek in Claude Code and its own app; a scroll-driven film site skill with a sample video; a desktop pet kit | The scroll film idea is our `capture.mjs` time seek; nothing new | Paid API; the sample video is somebody else's |
| DeepSeek V4.1 Flash 1214 Toolkit | Two long prompts for showcase three.js shorts | A test prompt to compare looks | None |
| DeepSeek Harness (two PDFs and a zip), DeepSeek + REA (two), REA + ArtCraft, Craft Anything, Claude Code for FREE, Jev, Gemini Notebook, Gemini Skills | Agent apps and plugins, free model gateways, website and app cloning, a typed-judgement model service, research prompts, a travel planner | Nothing for video-lab | Online and often paid; cloning other sites and apps raises copyright and terms questions |
| CHARACTER SHEET PROMPT.md | Our prompt for character pictures, 18 Dec version | Nothing: `sheet3d/prompts/CHARACTER_SHEET_PROMPT.md` is newer (19 Dec) | None |
| Notes (docx and PDF) | SAI's own notes: the film prompts (glass buoy and others) and the first draft of the film skill | Already in `docs/FILMS_FROM_CODE.md` and `.claude/skills/film/` | None |

**Worth doing, in order:** (1) Manim or Motion Canvas for DSA explainer scenes, rendered on the CPU and joined with
`join.py` (M, one batch to try one, after checking its licence); (2) a set piece built from room photos and measurements
(M); (3) the blueprint lists as ready story seeds for `script3d.py new` (S).
