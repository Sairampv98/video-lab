# Desk-script: say it, join it, frame it in the form

State: **approved** by SAI on 1 January 2027. Index: [../INDEX.md](../INDEX.md). Needs: K1 to K3, K5.

## Why

Of 445 script fields, 95 are in the desk. The three groups below stop a person most often: people cannot talk, a transition stops the film, and half of the camera is out of reach.

## What already exists

The script rules know all of it already (`studio/schemas/video_script.v1.json`: `vo`, `transition`, `camera`). The steps behind it work: `voice.py` with several speakers, `mouth.py`, `join.py`, `camera_keys` in `script3d.py`, `lens.py`. Only the form and some checks are missing. The form is drawn from the schema, so new fields go into `FORM`, `WORDS` and the field drawing, not into a new page.

Since batch 87: the dialogue editor (`desk.html`: `sfVo`, `sfVoMode`; `review_desk.py`: `line_sample`), tested in `studio/tests/test_desk_script.py`. The check now lets a line of "Narrator" speak with the script's voice, as the vo step does.

Since batch 88: `script_check.later_problems` is the one check (S11), called by `script3d.Script`, which both the form and "check" use; `transition_fields`, `transition_for`, `transition_usual` and `LENS_USUAL` there are what the form shows (`desk.html`: `sfShown`, `sfJoin`, `sfUsual`, `sfKeys`). `script3d.join_of` gives a cut without a length 0. `review_desk.transitions_back` writes the editor's changed transitions into `script.json` after the import (S12). Tests: `studio/tests/test_desk_joins.py`.

## Requirements: dialogue

| No. | Requirement | Check |
|---|---|---|
| S1 | A scene has either a narrator text or a list of lines. Each line: speaker, text, voice, speed. Lines can be added, removed and moved. | Build a scene with two speakers in the desk only. The saved `vo` passes the check and both voices are in the film |
| S2 | "Speaker" offers the people of the scene and "narrator". | A person who is not in the scene is not offered |
| S3 | Each line has "Listen". | The sound plays; nothing else is run |
| S4 | Changing between narrator and lines keeps the words. | Text to one line and back: same words |
| S5 | Opening and saving `last_ferry` changes nothing. | The files are the same, as data |

## Requirements: into the next scene

| No. | Requirement | Check |
|---|---|---|
| S6 | Choosing a transition sets a length that works, 0.5 s, and shows the field. | "dissolve", save, run: step "validate" passes (fault 1) |
| S7 | Fields that only some kinds use appear with that kind: direction, colour, amount, push, anchor. | One case for each of the 21 kinds: what the form saves passes `validate_scenes.py` |
| S8 | The check refuses a length that the two scenes cannot hold. | A 5 s dissolve between 3 s scenes gives a sentence, before the run |
| S12 | A transition changed in the video editor comes back into `script.json`, so the form shows it and a run from the start keeps it. Today `editor_import.py` writes it only into the out folder. In Shotcut it is the text of a marker, such as `transition fade 0.6s`. | Change the marker text, save, "Run on": the form shows the new kind and length, and a run from the start makes the same film |

## Requirements: camera

| No. | Requirement | Check |
|---|---|---|
| S9 | The form has: whose shoulder, lens, side, push, focus on, aperture, motion blur. Each has its usual value written beside it. | Every field of `camera` except `keys` can be set in the desk |
| S10 | `over_shoulder` asks for "whose shoulder"; `keys` asks for a list of keys with time, position and target. | The form cannot save either kind without what it needs (fault 22) |

## One check, used everywhere

| No. | Requirement | Check |
|---|---|---|
| S11 | What a later step would refuse, the form and the step "check" refuse first, in the same words. One function, used by both. | A list of bad scripts, one for each known fault (1, 10, 19, 22): each is refused at "check", none passes and stops later |

## What it cannot do

No emotion in the voices. No lips for a plain narrator. No preview of the shot: that is the part direction.

## Done when

S1 to S12 pass, and a person makes a film with two speakers and three kinds of transition without opening a file.

## Questions for SAI

Answered on 1 January 2027: 0.5 s is the usual length; you change it in the form or in the video editor (S12).
