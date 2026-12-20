# The ArtCraft apps: which fit video-lab, comic-lab and game-lab

From getartcraft.com (read on 2026-12-20). Only EffectCraft and FilmCraft have been built and tested here; the rest is
judged from each app's own one-line description and needs a test before it is wired in.

| App | What it is | Fit | Next step |
|---|---|---|---|
| FilmCraft | video editor | **video-lab: in use** for the timeline (OTIO round trip, `filmcraft-cli`) | read its transitions back, not only markers |
| EffectCraft | motion graphics and VFX | **video-lab: in use** (vfx step, `.ecproj` per scene) | |
| SoundCraft | audio workstation | video-lab: could replace Audacity for sound edits and a hand mix | test whether it opens and saves WAV with no project step; SAI chose Audacity for now |
| PhotoCraft | image editor | video-lab pictures, comic-lab panels | set as `IMAGE_EDITOR` once tested |
| AniCraft | 2D vector animation | comic-lab (motion comics), video-lab 2.5D cards | test its file format and a command line |
| VectorCraft | vector illustration | comic-lab lettering, balloons, map pages | test SVG round trip |
| TextureCraft | 3D texture painting | video-lab and game-lab: paint over a sheet3d model's colours | test glTF in and out |
| MaterialCraft | node-based procedural materials | game-lab ground and rock materials, video-lab places | test what it exports for Godot |
| DesignCraft | page layout and publishing | comic-lab page layout and print | later |
| FigCraft | interface design and prototyping | game-lab menus; the review desk's own design | later |
| LightCraft | photo library and raw developer | sorting reference photos | low |
| PdfCraft, WordCraft, DeckCraft, GridCraft, CADCraft | office and drafting apps | not part of the pipelines | none |
| ArtCraft Studio | their AI image and video app | check which models it calls before use: the banned models list still holds | review only |
