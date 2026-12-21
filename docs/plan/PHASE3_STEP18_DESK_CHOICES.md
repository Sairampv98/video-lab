# Phase 3, step 18: taste choices in the review desk

SAI, 21 Dec 2026: the thumbnail design, the voices and the pacing are matters of taste, so the user decides them, and
can change and try them whenever they want in the desk app. That closes DECISIONS choices 1, 1a and 2.

## The Choices page (review desk, in the left list)

| Choice | What the page does | Where it is kept | To see it |
|---|---|---|---|
| Thumbnail design | Shows every design with its idea; "Use this one" makes it the thumbnail | `thumbnails.json` `pick`; `thumbnail.jpg` is replaced at once (`tools/thumbnail.py pick`) | at once |
| Voices | Each speaker (the narrator first) with a list of all 54 Kokoro voices, grouped by language; "Hear" says that speaker's own first line in the chosen voice (made once, then kept in `OUT/review/voices/`); "Use this voice" saves it | `script.json` `voices` (and `voice` for the narrator) | Run on / re-render, from the vo step |
| Pacing | A slider for the pause after each scene's narration (0.2 to 2 s) that says how much shorter or longer the video gets; scenes with their own `hold_s` keep it | `script.json` `hold_s` (new: script-wide) | Run on / re-render, from the shots step |

A saved voice or pacing is a saved edit like any other: the header's Run on / re-render shows what it will run and
for how long, and "draft" gives a quick check.

## Fixes that came with it

- A plain narration scene used the job's `--voice`, so changing the narrator in the script did nothing. The vo step
  now writes the narrator's voice into each scene and `voice.py` uses a scene's own voice first.
- `hold_s` at the top of the script sets every scene's pause; a scene's own `hold_s` still wins.
- `thumbnails.json` is written one layer to a line, so a person or an LLM can read and compare it.

## Also settled

- `google-genai` (choice 3): not a test. Three reviewers installed it in their scratch folders and sent audio to
  Gemini against their rules. The reviewer prompt now forbids any `pip install` and any online AI service by name, and
  says sound clips are private too.
- The s07 well shot is parked until how_it_travelled itself is finished.
- The forest deer prompt went to SAI (`phase2/forest_deer_prompt.md`).
- Later the same night SAI decided the reviewers' listening tool may stay: the prompt allows it in a scratch folder.

## Checked

In Chrome: the page drew with no errors; "Hear" made the Lion's line in `bm_george` and played it; "Use this one" made
the hand-drawn design the thumbnail; the slider said "about 4 s shorter video" at 0.5 s and saved it (then put back).
Tests: a new desk test for the voices and pacing; the whole Linux set passes.
