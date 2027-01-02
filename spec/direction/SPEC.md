# Direction: choose the shot before paying for it

State: D1 to D3 **done** (batch 91, 2 January 2027; approved by SAI on 1 January); D4 to D10 draft. Index: [../INDEX.md](../INDEX.md)

## Why

On 1 January 2027 one fox in one clearing was filmed four ways. Only the camera, the light and the renderer setting changed, and the planned shot looked better to the session that made it. The test also showed that the script can ask for background blur and silently not get it.

## What it achieves

Before the full render you see one still of every scene on one page, with other choices beside it. You pick, and the pick is written into the script.

## What already exists, and is used

| Ability | Where |
|---|---|
| Eight kinds of shot, lens, angle, push, own camera keys | `script3d.py`, `camera_keys` |
| Focus, focus pulls, aperture, motion blur | `lens.py`, `lens_of` |
| Time of day, sun direction, mist, lit props | `scene_light`, `mist.py` |
| Hidden, cut-off and floating subjects | `shot_check.py` |
| The brief, grey build and six stills | `.claude/skills/film/SKILL.md` |
| Side-by-side pictures, a page for choices | `film.py side`, the desk's Choices page |
| Blur gets forward_plus, a forced renderer that cannot blur is named; lens and focus refused; a person inside a solid set piece warned (batch 91) | `script_check.py` `blur_scenes`, `blur_note`, `inside_notes`; `script3d.py` `renderer_of`; the Script page's warnings |

## Requirements

**First: what the script asks for, happens**

| No. | Requirement | Check |
|---|---|---|
| D1 | A scene with focus or aperture gets a renderer that can blur. If the script forces one that cannot, the checker says so. | A test for each case. The fox shot is blurred without naming a renderer |
| D2 | The checker refuses a `focus_on` that is not in the scene, and a lens outside 8 to 300 mm. | `lampp` and 900 mm are refused |
| D3 | The checker warns when a character stands inside a set piece. | The fox placed in the lamp gives a warning |

**Second: see it before you pay**

| No. | Requirement | Check |
|---|---|---|
| D4 | Each scene may have a `brief`: what to notice, the mood, and the reason for the shot. It is optional. | Old scripts run unchanged |
| D5 | A `board` step draws one still of each 3D scene at its most important moment, before `render`. | 8 scenes in under 60 s on the laptop |
| D6 | For one scene, the board draws three choices that differ in **one** thing: framing, lens or light. | Three stills, one named difference |
| D7 | A pick is written into `script.json` and can be undone. The full render shows the same framing. | The still and the render match at that moment |
| D8 | It works on the desk with no LLM, and by command for an LLM. | Both ways give the same script |

**Third: notes on the picture**

| No. | Requirement | Check |
|---|---|---|
| D9 | The board notes in plain words: subject too small or touching the edge, too little contrast with the background, a tree growing out of a head, the same framing twice in a row. | One made-up fault of each kind is found |
| D10 | Notes never stop a run. Taste stays with the person. | A run with notes finishes |

## What it cannot do

It does not improve a model, a texture or a movement. It cannot tell whether a shot is moving or beautiful. A bad model in good light is still a bad model.

## Not in this part

New shaders, new kinds of camera, generated pictures as framing plans, and automatic picking by an LLM.

## Done when

1. D1 to D10 pass, and so do all existing tests and `newpc_check.py`.
2. SAI sees the 12 exam shots as pairs, before and after, unmarked, and picks the directed one at least 9 times.

## Questions for SAI

1. Is 9 of 12 the right mark?
2. Answered on 1 January 2027: scenes with focus or aperture may use the heavier `forward_plus`; all others keep the usual renderer.
3. Should the board stop and wait for you, or only when you ask for it? Proposed: only when you ask.
