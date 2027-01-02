# Learning: video-lab records good work, so that a small model can learn from it

State: **done here**, approved by SAI on 2 January 2027; T1, T2, T5, T6 done in batch 96, T3, T4, T7 in batch 97; T8 on SAI's computer. Index: [../INDEX.md](../INDEX.md)

## Why

SAI: start recording quality data from video-lab now, so that we can train our own LoRA, and a small decision model that picks the right tool, template or asset for a request.

## What already exists

Render times in `timings.jsonl`, scripts and timelines of each film, the asset library (approved, not built), the private repo `video-lab-training`. Since batch 96, `tools/learn.py` writes `decisions.jsonl`: the run adds a film's choices after each step (`pipeline.py`), the desk's saves add their outcome with the reason from the header box, the driver's `set` is a choice of its model, `new_project.py` records the template. The settings are `STUDIO_LEARN` (on or off) and `STUDIO_LEARN_DIR` (default: video-lab-learning in the home folder) in this computer's settings file; a script's optional `written_by` names who wrote its words. Since batch 97 the desk asks good, usable or bad after a render that made the finished film (a bar with a reason and Not now; `learn.py mark`), the verify step is a passed check, and `learn.py export FOLDER` (Export for training on Set up) writes train.jsonl, test.jsonl and counts.json. A film's side comes from a hash of its id: about one film in five, the same side every time.

## Two models, two kinds of data

| Model | Learns | One example is |
|---|---|---|
| Decision model (about 0.8B, LoRA), first | to choose from a list | the request, the choices offered, the right choice |
| Writing model (larger, LoRA), later | to write a good script or scene | the brief, the finished script, SAI's corrections, the verdict |

## Requirements

| No. | Requirement | Check |
|---|---|---|
| T1 | One line per decision in `decisions.jsonl`: time, request, choices offered, choice made, who chose (SAI, a program, which model), version of video-lab | Make one film: every choice of template, voice, asset and tool has its line |
| T2 | The outcome is added later: kept, changed to what, thrown away, and SAI's reason in one line | Change a camera in the desk: the old line gets the new choice |
| T3 | The desk asks "good, usable, bad" after a render, with an optional reason. One click, can be ignored | A film gets its mark in one click |
| T4 | Only lines with a mark from a person or a passed check count as quality data. Failures are kept as well, marked | The export lists how many of each |
| T5 | Recording is on this computer only, can be switched off, and never holds keys, recordings, faces or paths with a user name | A test puts a pretend key and a home path in: neither is in the file |
| T6 | Each line names where its text came from and the licence. Text written by a closed AI model is marked and left out of training until its terms are checked | The export can leave it out |
| T7 | One in five examples is set aside by film before any training, never by line | No film is on both sides |
| T8 | A model is trained only when plain search is worse on the same test, and used only when it beats it, runs on the laptop in time, and video-lab works without it | The numbers are beside the model |

## What it will not do

It does not upload anything. Exports go to the private training repo only after SAI says so.

## Order

T1, T2, T5 and T6 first: every film made before that teaches us nothing. Then T3, T4 and T7. T8 is done on SAI's computer, after the router test of 2 January 2027.

The file lies in a folder outside the repo, a setting of this computer like the output folder. Off after a fresh clone until the person switches it on in the desk (Set up, Learning). The code cannot tell SAI's computer from a fresh clone, so SAI's is switched on there once too.

## Questions for SAI

Answered on 2 January 2027: the recorder may be built and is on from the start on SAI's own computer. The three marks are good, usable and bad.
