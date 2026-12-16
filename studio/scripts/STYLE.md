# STYLE: DSA from first principles

One look for the whole channel, so any episode, method or machine produces shots that cut together.
Every rule here is something a stage script can check or a scene field can name.

## 1. Story shape (every episode)

1. Cold open (20 to 30 s): a real-world puzzle the viewer has already solved with their hands.
2. Title (5 to 7 s).
3. The problem, stated plainly, with real sizes (a thousand pages, a billion entries).
4. Naive attempts, each one failing for a reason the viewer can say in one sentence.
5. The first principle, argued, not asserted (halving bound, pigeonhole, nesting). This is the heart of the episode.
6. The reveal: the name of the technique, on the flagship look.
7. Origin story: real people, real dates, honest about what is not known.
8. Worked example by hand, then a second example that fails or is absent.
9. Code: three details where people go wrong.
10. Cost in plain words (what it needs, what it gives up).
11. Closing: where else it appears, then the next episode's problem as a cliffhanger.

Words: 8 to 10 minutes at 150 words a minute, about 1,100 to 1,300 words of voice plus holds.
`tools/script_build.py` refuses a script outside 480 to 600 s.

## 2. Voice

- Kokoro 82M (Apache-2.0), local. Channel voice: `am_michael` at speed 1.0 for narration (tested; `af_heart` is the alternative). The owner picks one; keep it for every episode.
- Write for the ear: short sentences, numbers spelled the way they are said ("twenty-nine"), no symbols in the VO text.
- Pauses: one sentence break is about 0.35 s in Kokoro. Add holds in the scene, not commas.
- Pronunciation fixes go in `scripts/src/lexicon.json` (phase 2), never in the on-screen text.

## 3. Colour

Palettes live in `scripts/src/library.json`. Meanings never change between scenes:

| Role | Colour | Used for |
|---|---|---|
| paper | #F7F3EA | 2D background |
| ink | #1B1F2A | text, outlines (4 px at 1080p) |
| low | #3B82F6 | low pointer, push, "set aside" |
| high | #EF4444 | high pointer, errors, collisions, crossed-out attempts |
| mid | #F5B731 | the item being checked, highlights |
| found | #2EC4B6 | success, the answer, surviving options |
| out | #C9C1B1 (2D), #8C8577 (3D) | ruled-out items, always at reduced contrast |
| accent | #8B5CF6 | operators, keywords, the "aha" underline |

Scene palettes: `paper` (2D teaching), `studio3d` (Godot pretty), `night` (history, maps), `clay` (ancient objects),
`code`, plus one per episode for its world (`wedding`, `canteen`). Contrast of text against its background is at least 4.5:1.

## 4. Type

All fonts OFL, files in `fonts/` and `node_modules/@fontsource/*`:

| Use | Font | Size at 1080p |
|---|---|---|
| Titles | Inter ExtraBold | 96 to 120 px, tracking -2 percent |
| Labels, numbers on cells | Inter Bold | 44 to 64 px |
| Body callouts | Inter SemiBold | 36 to 44 px |
| Indexes, code | JetBrains Mono | 28 to 40 px; ligatures off |
| History headings | Fraunces SemiBold | 64 to 88 px |
| Handwritten notes | Caveat Bold | 44 to 56 px |

Nothing smaller than 28 px. Numbers in tables use tabular figures so they do not jitter when they change.

## 5. Layout

- Frame 1920x1080 at 30 fps for 2D methods and 24 fps for Godot plates (conformed to 30 in the edit by frame blending only
  where a plate is slowed; otherwise render Godot at 30 for the final).
- Title-safe margin 96 px left and right, 54 px top and bottom. Keep the bottom 160 px free of key text for captions.
- One idea per frame: at most three text items on screen; the newest is the brightest.
- Thirds: the subject sits on a third line; text sits on the opposite third.

## 6. Motion grammar

| Move | Easing | Length |
|---|---|---|
| Object moves from A to B | in_out_cubic | 0.4 to 0.8 s |
| Things appearing | out_back (overshoot 1.2) | 0.3 s |
| Things leaving | in_cubic | 0.25 s |
| Pointer step | in_out_cubic, then 2-frame settle | 0.35 s |
| Scan at constant speed | linear | as needed |
| Camera moves | in_out_sine | at least 3 s |

- Hold 1.5 s after any reveal, 2.5 s after the first principle, 12 s on the end card.
- Stagger groups by 2 frames per item.
- Dimming a ruled-out item: 8 frames, to the `out` colour and 60 percent scale of contrast.
- Never animate two ideas at once; the VO names what moves.

## 7. Camera grammar (3D)

- Lens 32 to 50 mm (Godot fov = 2 atan(18 / lens), horizontal). Hero shots 32 mm, details 45 to 65 mm.
- Speed: dolly at most 4 percent of subject distance per second; orbits at most 20 degrees per 10 s.
- Cut only when the camera is still, or match-cut between a 3D row and the same 2D row (same left/right order and spacing).
- Depth of field on the camera target in the pretty look; never so strong that labels blur.
- New camera keys in the scripts are first drafts. Refine them in the Godot editor with the free camera (pause the
  animation, fly, copy the transform) and save them back to `shots_epNN.json`.

## 8. Shading (swappable layer)

- 3D shading is chosen by name, never written into the scene: `catalogue/godot/project/looks/<look>/`
  (`look.json` + `environment.tres` + `camera_attributes.tres` + material overrides).
- Channel looks: `pretty` (AgX, soft shadows, SSAO, glow, shadow-catcher floor, DOF), `plain` (drafts), `night` (history, to build).
- The owner's shading test plugs in as a new folder under `looks/` and is selected with `--look`.
- 2D shading: flat fills, 4 px ink outlines, one soft drop shadow (0 6 px, 15 percent ink), no gradients except backgrounds.

## 9. Transitions

In scene format v1 (`schemas/scenes.v1.json`) a scene's `transition` is `{type, length_s}` with `type` from the closed list in `transitions.json`
(cut, match, fade, dissolve, slide-left/right/up/down, wipe-left/right/up/down, fadeblack, fadewhite, hblur, whip, zoomblur, glitch, luma, flash, dip).
It is the join INTO THE NEXT scene; on the last scene it is the outro. `continues_into_next` means a match cut: a hard join, the camera move carries over.

| Type | v1 type | When | Length |
|---|---|---|---|
| Cut | `cut` | default, on a sentence boundary | 0 |
| Match cut 3D to 2D | `match` | same object in both | 0 (a hard join; the old 0 to 0.4 s blend is dropped) |
| Whip pan | `whip` + `direction` | between attempts | 0.4 s |
| Dissolve | `dissolve` (grainy) or `fade` (smooth) | time jumps (history) | 0.5 to 0.8 s |
| Dip through paper | `dip` + `color` | after titles | 0.5 s |
| Push in to white | `flash` + `color` #FFFFFF | before a reveal | 0.5 s |
| Fade to black | `fadeblack` | end card only | 1.0 s |

## 10. Sound

- Loudness: final mix -14 LUFS integrated, true peak at most -1 dBTP (`tools/mix.py`).
- Music 18 to 20 LU under the voice, sidechain ducked by the voice (attack 30 ms, release 400 ms). The numbers live in one place, `DUCK` in `tools/mix.py`; this line follows it. (Settled 2026-12-16: the code said 40/600 and this file 30/400. On the e01-01 voice and music bed, `D:/video-studio-out/join/tmp/duck_test.py`, the four combinations differed little: 30/400 gave the smallest climb of the music inside short pauses (4.2 dB, against 5.4 dB for 40/600) and the smallest onset lag (4.15 dB, against 4.65 dB), so the code changed to 30/400.)
- Each episode has 5 to 7 music cues (`MUSIC` in the source); cues change on chapter boundaries, crossfade 1.5 s.
- SFX at -26 to -20 LUFS short-term, never over a VO word that carries a number.
- Credit "Music: Powered by Stability AI" on the end card and in the description.

## 11. Honesty

- Every date and name in an origin beat has a source line in the episode's `sources`.
- Reconstructions are labelled "reconstruction" on screen.
- When nobody knows, the VO says so.
- No photographs of real people unless their licence is CC0 or public domain and logged in `ASSETS.md`.
