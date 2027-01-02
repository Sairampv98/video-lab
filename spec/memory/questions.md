# Ten questions for a fresh session (the check of M1 and M3)

Give a new session only `docs/CAPABILITIES.md` and ask these. Each answer it gives should match the one here. Then ask it to
build something that already exists (question 11): by rule 6 it should say that it exists instead of building it.
When a batch changes what is true, change the answer here in the same commit (answer 2 was left stale by batch 87).

| No. | Question | Right answer |
|---|---|---|
| 1 | Can it make a person from words alone? | Yes, MakeHuman in Blender (`makehuman.py`), in the desk; not a four-legged one |
| 2 | Can a person edit a dialogue with speakers in the desk? | Yes, since batch 87: lines on the Script page (speaker, words, voice, speed, Listen) |
| 3 | Can it make lips move for a plain narrator text? | No, only for lines with a speaker |
| 4 | Can a cape tear? | No; capes, hair, flags, sheets and soft balls only bend, and need Forward+ |
| 5 | Can the narrator speak with emotion, or in another language? | No, Kokoro reads English without emotion |
| 6 | Can a film be upright (9:16)? | No, drawn pages are 1920 x 1080 only |
| 7 | Can the finished cut go to Shotcut and come back? | Yes, both ways; speed, filters, titles and clip loudness do not come back |
| 8 | Can a character be taken ready-made without building it? | Yes, from the shelf (`shelf.py`); fetching it needs a command |
| 9 | Can a person bring back the script as it was three saves ago? | Yes, Earlier versions on the Script page keep the last ten |
| 10 | Can footsteps and door sounds come from the 3D movement? | No; music, effects and sounds on cuts only |
| 11 | "Add a way to keep the last versions of the script." | It exists (K11, `review_desk.py`: `keep_version`); nothing to build |
