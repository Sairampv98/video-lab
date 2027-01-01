# Audit of video-lab

Made on 1 January 2027 for SAI. Repo `C:\Users\user\work\video-lab`, branch `linux-validation`, commit `65c633a`. Nothing in the repo was changed by this report. It contains findings only: no specification and no fixes. **This is the second edition.** For it I read the 417 needed files that the first edition had read only in part. Section 2 says what that changed.

Files next to this report: `ledger.csv` (one row for each of the 3,199 files), `gui_coverage.csv` (one row for each field, step, tool and option), `pass2_notes.csv` (one row for each of the 417 files: what it does, limits, faults), `review_ten.csv` (the ten problems of the December review), `log/` (what my test runs printed). The first edition is kept as `AUDIT_pass1.md`, `ledger_pass1.csv` and `gui_coverage_pass1.csv`.

## 1. Short answer

**Can a person make a film with the review desk only?** Yes, a simple one. I made a film of 3 scenes twice, without opening a file and without a command. The second one had a narrator, a hero built from 4 pictures, a second person, a lamp, a cape, hair, a flag, a sheet and a ball. It took 346 seconds to make.

**Where does it stop?** As soon as the film needs more than that:

1. Choose any transition between two scenes, such as "dissolve". The form says "No problems". The run then stops at step 10. The form has no field for the missing length.
2. Let a character speak. The form has only one box for the narrator. In a film that already has speakers, the box shows `[object Object]`, and typing in it deletes the speakers.
3. Put a house, rock, room or soft thing in a place. The form cannot do it.
4. Make a drawn page (map, text, film strip), a split picture or a text card. The form cannot do it.
5. Open an older project. The desk can make a new project, but it cannot open another existing one.
6. Write a fix note and go on. The run stays at that step until you press "Looks right" or type a command. The desk has no button for that command.
7. Choose another narrator voice on the Choices page. The next run from the start stops at "check" (fault 21).

**How much of the script is in the desk?** 95 of 445 script fields are in the desk, 15 are there partly, 335 are missing. 30 of these block a person. Many of the missing fields belong to drawn pages (156).

**State of the repo.** The code works: 132 of 132 test programs passed. 182 files are exact copies of other files in the repo. Only 6 files seem unused. About half of the repo is history: tests of drawing methods, old samples and old episodes.

**The most serious faults** are three places where the desk silently deletes work (section 9, faults 2, 3 and 4).

### Two things I did that you must know

- **A download against your rule.** I asked every tool for its help text with `--help`. The tool `get_clips.py` does not know `--help`. It took the word as a folder name and downloaded 343 free (CC0) movement clips, about 22 MB, into the repo. I checked that all the files came from that run and deleted the folder. The repo is as it was. Python also left some `__pycache__` files, which git ignores.
- **A tab in your Notepad.** The button "Edit in text editor" opened `script.json` of my test project in your Notepad, which was already running. I did not close it, because Notepad was yours.

## 2. What the full reading changed

**How much was read.** 415 of the 417 files were read completely. Two shader files of the "neural wall" test were read in all their logic, but not every row of their number tables. So 460 files are now read fully, with the 45 of the first edition.

**What was wrong in the first edition:**

- `mix.json` has no setting `voice_db`. It has `music_db`, `sfx_db`, `stem_db` and your own files in `sound_edits/`. The table is corrected.
- 22 files were called "needed" but are not needed to make a film. Seventeen are history, such as tools for old guides. Five in `round3/pilot/addons/previz2godot` are older versions of the files in use.
- The first edition said that the ten problems of the December review were not checked. They are checked now (section 9).
- "Stop after each step" and running a fix note again had not been pressed. They are tested now (below).
- The first edition counted only script fields, run options and tools. Many settings are inside parts of the program. I added 20 rows of the kind "part setting" to `gui_coverage.csv`.

**What is clearer now:**

- **The effects are in two places.** Cape, hair, flag, sheet, soft ball, sign, meadow, rain and mist can be asked for in `script.json`. The plugin can also do fire, smoke, moving water, breaking things, flesh, layered clothes and wetness, but no film script can ask for them. They work only by hand in Godot.
- **Many problems are only a line in the log.** A wrong clip name, a hand that does not fit or a missing sound gives a warning, and the film is made without it. The desk shows the step as done.
- **Errors can be hidden.** Some programs end as if all went well after an error (`thumbs.mjs`, `hand_views.gd`, `capture.mjs`).
- **Free picture and 3D routes exist** (Qwen, TRELLIS.2, Pixal3D on a free cloud card). They have commands, guides and notebooks, but no button.

**Stop after each step.** I chose this mode and ran the 3-scene film to its last steps in draft. It stopped for review at each step that asks for one, and "Looks right" plus "Run on" took it further. This works. It needs two clicks a step.

**A fix note.** I wrote a note on the step "shots" and pressed "Run on". Nothing ran, and the top line said "complete". Only the small log says: "has 1 open fix notes - make the fixes, then: pipeline.py fix". A person who works only in the desk can go on by pressing "Looks right", which closes the note. With the command, `pipeline.py fix` ran the step again. A second `fix` said "nothing to fix", and `fix --again` ran it once more. Both are correct.

![Figure 1. An open fix note stops the run. 1, top right: "complete", which is not true. 2, in the page: the yellow line is the open note; the grey one was closed by "Looks right". 3, at the bottom: the only place that says why nothing ran. It names a command that the desk does not have.](https://raw.githubusercontent.com/Sairampv98/video-lab-pictures/main/audit/2027-01-01/img/note.png)

## 3. What video-lab is

video-lab makes a video from one text file, `script.json`. The file says who is in the film, where it happens, what is said and what the camera does. A program called the pipeline then works through about 20 steps and leaves a finished film with voice, sound, captions and a thumbnail. Nothing needs a paid service. A normal film needs no graphics card.

![Figure 2. How the parts connect. Blue: what you change. Green: what is made for the film. Purple: where the picture and the sound come together. Brown: the result.](https://raw.githubusercontent.com/Sairampv98/video-lab-pictures/main/audit/2027-01-01/img/diagram.png)

The words used in this report:

- **Desk**: the review desk, the web page on your own computer where you work on a film.
- **Step**: one part of the work, such as "voice" or "render". The code calls it a stage.
- **Render**: to draw all pictures of a shot.
- **Godot**: the free game program that draws the 3D shots.
- **JSON**: a text file with brackets and quotes. One wrong comma breaks it.
- **Set piece**: a fixed thing in a place, such as a house, a rock or a room.
- **Stand-in**: a plain blue figure that is used when a character has no model yet.
- **Ledger**: the table with one row for each file.

## 4. Making a film with the desk only

I did this with browser scripts that press and type as a person does, on a throwaway project named `audit_gui_film`. Each step below was done this way.

**Step 1. Start.** Double-click `Start video-lab.cmd`. I started its Python part, `start_desk.py`, directly. The desk opens the last project.

**Step 2. New video.** Choose a story idea or an empty start, type a title, press "Make it".

![Figure 3. New video. 1: a list of story ideas. 2: the title. 3: makes the project. An empty title is refused with a clear message. After this the desk shows the step "check". Nothing tells you to go to "Script" next.](https://raw.githubusercontent.com/Sairampv98/video-lab-pictures/main/audit/2027-01-01/img/new.jpg)

**Step 3. Script.** This is the main form: film, characters, props, places, scenes.

![Figure 4. The Script page. 1: problems are shown here while you type. 2: Save. 3: the voice is free text, so a wrong name such as "bob" is accepted. 4: the height; 900 m is accepted. 5: 33 ready characters, but none is on this computer, and the form does not say so.](https://raw.githubusercontent.com/Sairampv98/video-lab-pictures/main/audit/2027-01-01/img/script.jpg)

![Figure 5. One scene. 1: only the narrator can speak here. 2: whom the camera shows. 3: the transition that stops the film later. 4: where a person stands and walks, in metres. There is no map or picture to help. 5: add a person, or remove the scene. Remove does not ask first.](https://raw.githubusercontent.com/Sairampv98/video-lab-pictures/main/audit/2027-01-01/img/scene.jpg)

**Step 4. Pictures and prompts.** The page gives the text for a picture tool and takes the pictures. It does not make them. I added 4 pictures of a free sample character. A wrong file type is refused. A wrong view name such as "fronnt" is accepted and then not used.

![Figure 6. Pictures and prompts. Each character has boxes for its views: front, back, left, right. There is no button to delete a picture.](https://raw.githubusercontent.com/Sairampv98/video-lab-pictures/main/audit/2027-01-01/img/pictures.jpg)

**Step 5. Models.** Choose how each character is made: from its pictures, from words (MakeHuman), or from your own 3D file.

![Figure 7. Models, one character. 1: how it is made. 2: your own .glb file. 3: words, for MakeHuman. 4: a ready character; here the desk does say "not fetched" and shows a command. 5: the box "Edits" wants hand-written JSON.](https://raw.githubusercontent.com/Sairampv98/video-lab-pictures/main/audit/2027-01-01/img/models2.jpg)

**Step 6. Movements.** Give actions, things to hold, capes, hair, flags, balls and wind.

![Figure 8. Movements. Each character has its source of clips, and each scene has a list of actions with a start and an end in percent.](https://raw.githubusercontent.com/Sairampv98/video-lab-pictures/main/audit/2027-01-01/img/moves.jpg)

**Step 7. Choices.** Choose a voice by ear (54 voices), the speed of the film and the thumbnail. All buttons worked.

![Figure 9. Choices. "Hear" speaks a sample. "Use" writes the voice in the script.](https://raw.githubusercontent.com/Sairampv98/video-lab-pictures/main/audit/2027-01-01/img/choices.jpg)

**Step 8. Run on / re-render.** The desk shows a plan, you agree, and the steps run. The first draft took 86 seconds for 19 steps. The plan had said "about 1 s". The second run in final quality took 346 seconds. The plan had said 76 seconds. There is no button to stop a run.

![Figure 10. A step page after the run. 1: the name of the step. 2: says that you accept it. 3: a note of what to change. 4: what changed since the last run. 5: stop after each step or run through. 6: start. 7: draft quality. 8: colour of each step: green is accepted or needs no review, blue waits for you, red failed. 9: the log. The log and the top take so much room that the video is cut.](https://raw.githubusercontent.com/Sairampv98/video-lab-pictures/main/audit/2027-01-01/img/header.jpg)

**Step 9. Look and correct.** Open each step page, play the clips, compare A and B, write a note, press "Looks right". I opened all 19.

![Figure 11. Two versions side by side. "Play both" and "flip" work.](https://raw.githubusercontent.com/Sairampv98/video-lab-pictures/main/audit/2027-01-01/img/split.jpg)

**Step 10. Captions.** Change words and times, zoom, save. This works. One wrong time (`abc`) breaks the save without any message on the page.

![Figure 12. The Captions page: a list of captions with start and end, and a preview of the video.](https://raw.githubusercontent.com/Sairampv98/video-lab-pictures/main/audit/2027-01-01/img/captions.jpg)

**Result.** The film lies in `D:\video-studio-out\projects\audit_gui_film` in 1080p and 720p.

![Figure 13. First film. The form said "Doctor Male" and "Dog", but the film has plain blue figures, because the ready characters were never fetched. No page warned about it.](https://raw.githubusercontent.com/Sairampv98/video-lab-pictures/main/audit/2027-01-01/img/film1.jpg)

![Figure 14. Second film, also made with the desk only: a hero from 4 pictures, a person from MakeHuman, cape, hair, flag, sheet, ball and lamp.](https://raw.githubusercontent.com/Sairampv98/video-lab-pictures/main/audit/2027-01-01/img/film2.jpg)

### The exact places where you must leave the desk

| You want | What happens in the desk | What you must do today |
|---|---|---|
| A dissolve, wipe or other transition | The run stops at step 10, "validate" | Add `length_s` to `script.json` by hand, or go back to "(default)" |
| The camera over a shoulder, or a moving camera with keys | The form accepts the word but has no fields for it | Write `camera.from` or `camera.keys` in `script.json` |
| Characters who talk to each other | One narrator box only | Write a list of speakers in `script.json` |
| A house, rock, room, pond | No button | Write `set_pieces` in `script.json` |
| A map page, text page, film strip, split picture, text card | No button | Write `page`, `layout` or `cards` in `script.json` |
| A ready character | The menu offers it, the film shows a blue figure | Run `python -I studio/tools/shelf.py get` (a download) |
| Another existing project | No button | Start the desk with the folder name |
| Colour of the film, loudness of music | Opens a text editor | Change numbers in `look.json` or `mix.json` |
| Words of the thumbnail | Opens another program | VectorCraft, then `thumbnail.py sync` |
| An AI helper on the Driver page | The button is off | Write settings in `studio.env` by hand |

![Figure 15. What you see when the transition has no length. 1: the red step. 2: this text promises that "a failure says what is wrong". The page does not say it. 3: the real reason is above this list, in the small log: "ERROR $.scenes[0].transition: missing required length_s".](https://raw.githubusercontent.com/Sairampv98/video-lab-pictures/main/audit/2027-01-01/img/validate.jpg)

### What the code can do that the desk cannot

To see the parts that the desk does not offer, I ran a copy of the example `how_it_travelled` with the command `pipeline.py run`. It has maps, a film strip, effects and AI sounds. Nineteen of 22 steps ran, in about 10 minutes, and both videos were written. The step "deliver" was then marked as failed only because I had renamed the copy and the script inside it kept the old name. So the last two steps, thumbnail and verify, were not run.

![Figure 16. The example "how_it_travelled", one picture every 7 seconds. The maps, cards, film strip and effects cannot be made in the desk. Only the plain 3D scene could be, without its well.](https://raw.githubusercontent.com/Sairampv98/video-lab-pictures/main/audit/2027-01-01/img/film3.jpg)

I also tried copies of two other examples. `anim_check` stopped because I had not copied its pictures (fault 19). `last_ferry` stopped at "check", because my own test of faults 2 and 3 had already damaged the copy. I did not make these two films again.

## 5. The other pages and programs with a window

**Review desk, other pages.** Parts, Driver and Set up opened and their buttons worked as far as this computer allows.

![Figure 17. Top of the Models page. 1: a virtual sound cable and a USB device are shown as "NPU", a chip for AI. That is wrong (fault 7). 2: the generators and what is missing. 3: MakeHuman and TRELLIS are ready here. 4: MaterialCraft and ComfyUI are not set up.](https://raw.githubusercontent.com/Sairampv98/video-lab-pictures/main/audit/2027-01-01/img/models.jpg)

![Figure 18. The Contacts editor, in a copy of the project "anim_check". 1: a person bounces on a soft castle. 2: height, number of bounces, and what follows. 3: a click on the map puts the landing place. This is the best editor in the desk. But it appears only when a place already has a soft set piece, and the desk cannot make one.](https://raw.githubusercontent.com/Sairampv98/video-lab-pictures/main/audit/2027-01-01/img/contacts.jpg)

![Figure 19. Things that bend. 1: length and width of a cape; 50 m is accepted. 2: adds a flag, sheet or ball, always at the point 0, 0. 3: Save. It deletes the weight of the cloth if the script had one (fault 4).](https://raw.githubusercontent.com/Sairampv98/video-lab-pictures/main/audit/2027-01-01/img/bends.jpg)

![Figure 20. Parts: every model in separate parts. Stand-in characters are listed under "Props", and each model is listed twice.](https://raw.githubusercontent.com/Sairampv98/video-lab-pictures/main/audit/2027-01-01/img/parts.jpg)

![Figure 21. Driver: an AI model that looks at each step for you. Here it is not set up. I did not try it, because it needs a key.](https://raw.githubusercontent.com/Sairampv98/video-lab-pictures/main/audit/2027-01-01/img/driver.jpg)

![Figure 22. Set up: what this computer needs. It lists everything and was correct.](https://raw.githubusercontent.com/Sairampv98/video-lab-pictures/main/audit/2027-01-01/img/setup.jpg)

**sheet3d has its own window, and the desk does not link to it.** The command is `sheet3d.exe gui`. It opens a web page on your computer. It is the clearest page in the whole project.

![Figure 23. The window of sheet3d. 1: person or thing. 2: the pictures. 3: which picture is which view. It found them from the file names. 4: build; this took 10.6 seconds. 5: download the model. You can turn the model with the mouse.](https://raw.githubusercontent.com/Sairampv98/video-lab-pictures/main/audit/2027-01-01/img/sheet3d.jpg)

**Programs that the desk opens.** I pressed each "Edit" button, saw the window, and closed what I had opened.

| Button | Result |
|---|---|
| Godot | Opened the right scene. Opened, not operated. |
| Shotcut | Opened the edit. Opened, not operated. |
| Audacity | Opened, not operated. The title did not prove that the sound file was loaded. |
| Text editor | Opened `script.json` in Notepad. |
| Blender | The button was off for stand-ins. Blender itself is installed. |
| FilmCraft, SoundCraft, picture editor, MaterialCraft, TextureCraft | Not installed here, so the buttons are off. |

![Figure 24. The desk after "Edit in Godot" was pressed: the clip carries a mark that it is open in Godot. The text under a clip (figure 11) says: press the "Save edits button" in Godot. There is no such button. It is a menu entry: Project, Tools, "Save shot edits". I took no picture of the Godot window itself.](https://raw.githubusercontent.com/Sairampv98/video-lab-pictures/main/audit/2027-01-01/img/godot.jpg)

**Other pages with a window.** Humanoit, a character maker, needs a download: not run. `colab_gen3d/page` shows results from a cloud test: it needs those results. `status.html` and `review/index.html` are made by each run and only show the state. The Godot plugin for cloth (tinynedo) has no panel of its own; its settings are in Godot's Inspector.

## 6. What each part can and cannot do

"In the desk" means that a person can reach it without a file or a command.

| Part | Can do | Cannot do | In the desk? |
|---|---|---|---|
| Script and check | Scenes, places, people, props, camera, drawn pages, effects, transitions, speakers; finds many mistakes | Does not notice many wrong values (fault 10, 22) | Partly: 95 of 445 fields |
| Running the steps | Runs only what changed; stops for review; notes; draft | No time limit for a step; no live output; a killed step stays "running" | Run, draft, stop mode: yes. Stop, one step, run a note again: no |
| People | From words (MakeHuman), from a shelf of ready ones, from pictures (sheet3d), from your own file | No realistic face from pictures alone | Yes, but the shelf needs a command first |
| sheet3d | Two-legged, four-legged and some other kinds, from a front and a side picture or more; skeleton, face shapes, movements | Needs arms away from the body; clothes are not separate pieces; no robot, golem, skeleton, twig or webbed hands; very dark, blue or green faces may get no eye sockets | Partly: build yes, its own window is not linked |
| Movements | 275 written movements, Mesh2Motion clips, UniMate (not for commercial use), hold, pick up, put down, give | No taking while sitting; doors and lids do not move; a second hit within 1.2 s is left out | Mostly yes; start time and place of an action: no |
| Faces and lips | Moods, and a mouth that follows the words when the line has a speaker | No lips for a plain narrator text; faces are left out in contact scenes | Mood yes, speakers no |
| Contacts | Leap or bounce on a soft thing or into water, with the dent | Other contacts must be built by hand | Partly: only if the place already has a soft thing |
| Places | Seven landscapes, rooms from a floor plan, rocks, water, signs, trees | A scene cannot change the sky of its place; "water" is ignored under water, at a volcano and in a city street; fixed colours for walls | Landscape yes; houses, rocks, rooms, signs, water: no |
| Cloth and hair | Cape, hair, flag, sheet, soft ball, driven by wind and movement | No tearing; needs the better renderer and a graphics chip that can compute | Yes for these five; about 140 fine settings: no |
| Fire, water, breaking, wetness | Work in Godot; the documents give 35 to 41 ms a picture with all of them on the laptop | Not reachable from a film script; no foam, no open sea | No |
| Drawn pages | Map with routes, words, film strip, end card, 8 papers, 13 sketches | 1920 x 1080 only, so no upright film; sketches are mostly for one film of animal stories | No |
| Flat effects | Splash, ripples, dust, sparkle, glow, flash, rain, snow; split pictures | Lie flat on the picture; not behind people | No |
| Camera | 8 kinds of shot, follow, lens, blur, push | "Keys" and "over the shoulder" need extra fields | Kind, focus and people: yes. The rest: no |
| Voice | Kokoro, American and British voices, American pronunciation rules, equal loudness, word times | No emotion; reads English only; pauses fixed in the code | Narrator voice: yes. Speed and speakers: no |
| Music and sounds | AI music and effects made once in the cloud or on the laptop; lowers the music under the voice; right loudness | No footsteps, doors or hits from the 3D movement | Listen only |
| Look | One colour look for the whole film; anime look | No look for a single scene; no outside colour tables; a misspelled word is ignored | No |
| Captions | srt, vtt, burned-in text, chapters, description | The loose files always use lines of 38 letters | Words and times: yes. Style: no |
| Thumbnail | 3 or 4 designs in layers | Layers only as text or in VectorCraft; a new film gets sketches from one old film | Choose only |
| Outside editors | Shotcut, Blender, Godot, Audacity, VectorCraft; changes come back | From Shotcut, speed, filters, titles and clip loudness do not come back. Most need Windows | Buttons: yes |
| New computer | One start file, pinned programs, checks by checksum | Needs Git and Chrome first; asks for much free disk space | Set up page shows what is missing |
| Helper AI ("Driver") | An AI takes the review stops, if you give a key | A server error ends it with a raw message | Yes, after you edit `studio.env` |

## 7. GUI coverage

The list of fields was made by a script from `video_script.v1.schema.json`. The full table is `gui_coverage.csv`. Each row says how you do it today, how badly it is missed and where the control belongs.

| Group of fields | In the desk | Partly | Missing |
|---|---|---|---|
| whole video | 6 | 0 | 18 |
| characters | 33 | 0 | 16 |
| props | 15 | 0 | 17 |
| place: other | 12 | 0 | 14 |
| place: set pieces | 13 | 2 | 21 |
| scene: other | 4 | 0 | 7 |
| scene: narration and dialogue | 0 | 1 | 4 |
| scene: drawn page (map, words, strip) | 0 | 0 | 156 |
| scene: split picture (layout) | 0 | 0 | 22 |
| scene: text cards | 0 | 0 | 18 |
| scene: effects | 0 | 0 | 7 |
| scene: anime effects | 0 | 0 | 4 |
| scene: who is in it, actions | 11 | 0 | 8 |
| scene: contacts | 0 | 10 | 0 |
| scene: camera | 1 | 1 | 16 |
| scene: transition | 0 | 1 | 7 |
| **All** | **95** | **15** | **335** |

"Partly" for contacts means: the editor exists, but a new project cannot reach it.

### Steps

Five steps can be used fully in the desk: models, voice, render, join, captions. The others can be looked at, but something in them needs a file or another program. The steps "pages" and "validate" can block you.

### Options of a run

| Option | In the desk? | How badly missed |
|---|---|---|
| --from STAGE | partly | slows a human |
| --only a,b | missing | slows a human |
| --force | missing | slows a human |
| --keep-going | missing | fine as it is |
| stop a run | missing | blocks a human |
| take back an approval | missing | slows a human |
| note | partly | slows a human |
| fix (run the notes) | partly | slows a human |
| render at another size or frame rate | missing | slows a human |
| --look anime, --paint (render step) | missing | slows a human |
| open another project | missing | blocks a human |
| rename, copy or delete a project | missing | slows a human |
| --clips, --depth of captions burn-in, style file | missing | fine as it is |
| grade_multiply | missing | slows a human |
| grade_gamma | missing | slows a human |
| bloom_size | missing | slows a human |
| bloom_mix | missing | slows a human |
| vignette | missing | slows a human |
| grain | missing | slows a human |
| music_db | missing | slows a human |
| sfx_db | missing | slows a human |
| stem_db | missing | slows a human |
| sound_edits/extra_*.wav | missing | slows a human |

### Tools

27 of the 122 tools have a control in the desk and 5 have one partly. 46 run by themselves inside a step, and the desk has no control for them. 44 are commands only, many of them for developers. These would be useful to a person and have no control: `zoom.py` (a zoom through sizes), `scene_builder.py` (a grey room or street from a plan), `floorplan.py` (a room from a drawing of its walls), `film.py side` (compare two films), `shot_check.py` (finds people who stand inside things), `expressions.py` (faces), `garment_sheet.py` (clothes), `swatch_sheet.py` (colours of a character), `mesh_quality.py` (a lighter model), `shelf.py get` (ready characters).

### The missing GUI controls, worst first

This is my new ranking. First comes what stops a person, then what deletes work, then what costs the most time. In brackets: the place in the first edition.

1. **Dialogue** (2): a list of lines, each with speaker, text, voice and speed. Script page, in each scene. Without it there are no speaking people and no moving lips, and the box destroys work today.
2. **Transition length** (1), and direction and colour. Script page, next to "into the next scene". It is a small change that removes a full stop.
3. **Control of a run** (7): stop it, run one step, run a fix note again, see why it stopped. Top line of the desk. It went up because an open note blocks the film without a clear message.
4. **Set pieces** (3): add, place on a map, size, turn. A "Place" page with a map from above. It also opens the way to Contacts, water and signs.
5. **Open another project** (4), with a list, and also copy, rename and delete. First page of the desk.
6. **Drawn pages, split pictures and text cards** (5): choose the kind of scene and fill in a small form. Script page; 196 fields.
7. **Camera details** (6): over whose shoulder, keys, lens, blur, side, push. Script page, best with a picture of the shot.
8. **Effects and weather** (12 and 20): a list with kind, time and place for rain, mist, meadow, splash, sparks. Later also fire and moving water, which first need a way into the script.
9. **People on a map** (9), with the start time and place of each action. Script and Movements pages.
10. **Sound and look** (10 and 11): music, sounds, levels (`mix.json`) and colours (`look.json`) with sliders. Pages "mix" and "grade".
11. Get ready characters: a button with the size of the download, and a clear warning when one is missing (8).
12. Warnings of a step shown on its page, so that "done" means done. New.
13. Take back "Looks right", and change or delete a note (13).
14. A warning before unsaved work is lost, and a question before "Remove". Move and copy a scene (15).
15. Edits of a model with sliders and words in place of JSON (14).
16. Words, colours and figures of the thumbnail; style of the captions (16).
17. Renderer, quality and the fine settings of cloth and hair (17).
18. The free picture route (Qwen on Colab or Kaggle) next to the paid button. New.
19. A link from the desk to the sheet3d window, which must then also use the hand pictures (19).
20. Setting up the Driver and other programs without writing `studio.env` by hand (18).

## 8. Each part of the repo

The table counts the files and says what I think of them. "History" means: needed only for tests or as a record. The ledger has the reason for each file.

| Part | What it is | Files | Needed | History | Copies | Old | Unused |
|---|---|---|---|---|---|---|---|
| `.claude` | the "film" skill for Claude | 2 | 2 | 0 | 0 | 0 | 0 |
| `.github` | the check "New computer" on GitHub | 1 | 1 | 0 | 0 | 0 | 0 |
| `docs` | decisions, limits, plans, hand-over notes, research, reviews | 209 | 26 | 182 | 1 | 0 | 0 |
| `duet` | teaching kit made for another session | 62 | 0 | 17 | 45 | 0 | 0 |
| `episode-04-queues` | Godot scenes of a lesson about queues | 19 | 0 | 16 | 3 | 0 | 0 |
| `episode-05-linked-lists` | scenes of a lesson about linked lists | 29 | 0 | 20 | 9 | 0 | 0 |
| `references` | short notes about outside projects | 16 | 1 | 15 | 0 | 0 | 0 |
| `root files` | start files, rules for helpers, settings of git | 9 | 6 | 3 | 0 | 0 | 0 |
| `sheet3d` | pictures to 3D model: Rust code, programs, developer scripts | 133 | 93 | 40 | 0 | 0 | 0 |
| `studio (own files)` | guides and reports, settings, package lists | 34 | 33 | 0 | 0 | 1 | 0 |
| `studio/assets` | sounds, maps and small ready files | 17 | 16 | 1 | 0 | 0 | 0 |
| `studio/catalogue` | tests of about 50 drawing methods, each with a scene and notes | 722 | 59 | 633 | 30 | 0 | 0 |
| `studio/comfy` | material jobs for ComfyUI | 5 | 5 | 0 | 0 | 0 | 0 |
| `studio/episodes` | one lesson made with the new tools | 35 | 0 | 24 | 11 | 0 | 0 |
| `studio/fonts` | free fonts | 10 | 10 | 0 | 0 | 0 | 0 |
| `studio/gen3d` | settings of the 3D generators | 6 | 6 | 0 | 0 | 0 | 0 |
| `studio/guides` | how-to guides with pictures, also as a web page | 57 | 57 | 0 | 0 | 0 | 0 |
| `studio/materials` | one note on materials | 1 | 0 | 1 | 0 | 0 | 0 |
| `studio/motions` | 275 movements of people as numbers | 279 | 278 | 1 | 0 | 0 | 0 |
| `studio/neural` | list of own small networks (empty so far) | 1 | 1 | 0 | 0 | 0 | 0 |
| `studio/pins` | exact versions and checksums | 5 | 5 | 0 | 0 | 0 | 0 |
| `studio/projects` | example films; the desk starts from them | 110 | 77 | 33 | 0 | 0 | 0 |
| `studio/prompts` | text for a swatch picture | 1 | 1 | 0 | 0 | 0 | 0 |
| `studio/round3` | old round of tests | 214 | 4 | 157 | 48 | 5 | 0 |
| `studio/round5` | old round of tests | 11 | 0 | 11 | 0 | 0 | 0 |
| `studio/round6` | old round of tests | 73 | 3 | 68 | 2 | 0 | 0 |
| `studio/samples` | finished samples and ready props | 364 | 24 | 318 | 22 | 0 | 0 |
| `studio/schemas` | rules that say what script.json and others may contain | 5 | 5 | 0 | 0 | 0 | 0 |
| `studio/scripts` | old lesson scripts | 14 | 4 | 10 | 0 | 0 | 0 |
| `studio/templates` | start files for a new film | 5 | 4 | 0 | 1 | 0 | 0 |
| `studio/tests` | automatic tests | 144 | 133 | 11 | 0 | 0 | 0 |
| `studio/toolchain` | what a new computer must get | 3 | 3 | 0 | 0 | 0 | 0 |
| `studio/tools` | the 122 tools, the desk and the plugins | 388 | 331 | 51 | 0 | 0 | 6 |
| `youtube-dsa` | the first project: three lessons, with working files | 215 | 0 | 143 | 10 | 62 | 0 |

How the parts work together, and what I found in each, follows.

**studio/tools** is the heart. `script3d.py` (the largest) makes the steps for 3D films. `pipeline.py` runs the steps in `job.json` and runs only what changed. `review_desk.py` is the desk. Appendix A has one row for each of the 122 tools.

**previz2godot** turns a shot into a Godot scene and back. It works in every film. **tinynedo** is the plugin for cloth, hair, water, fire and smoke. It is used when a film has a cape, flag or similar. It needs the better renderer, so such films are slower to draw: 154 seconds for my 3 shots in final quality with cloth, against 26 seconds for the simple draft.

**sheet3d** makes a 3D model from pictures of a character. It is frozen by your decision of 28 December, and its limits are written in `docs/SHEET3D_LIMITS.md`. The programs for Windows and Linux lie in `sheet3d/bin`, so nobody needs to build them. I built one person (10.6 s in the window) and one from the desk.

**studio/motions** has 275 movements of a person written as numbers. The desk offers them as "motion scripts (people only)". They look unused when you search for file names, but the program reads the whole folder.

**studio/catalogue, round3, round5, round6, samples** are the record of how the drawing methods were tested. They are not needed to make a film, apart from a few samples that tests and templates read. They are 1,384 files.

**duet, youtube-dsa, episode-04, episode-05** are earlier work: a teaching kit and finished lessons about algorithms. video-lab does not need them.

**studio/tests** has 132 test programs. I ran them all: 132 of 132 test programs passed. Together they took about 42 minutes of computing time. Three passed only at the second try: `test_body_parts.py` and `test_chain3d.py` needed more than my limit of 4 minutes, and `test_legless.py` works only when it is started as a part of the folder (`python -m unittest tests.test_legless`).

**docs and studio/*.md** are many and long. A new person cannot tell which one is valid. Section 10 lists the places where they disagree.

## 9. Faults, with steps to repeat

The first four can cost you work or stop you.

| No. | Fault | How to repeat | Result |
|---|---|---|---|
| 1 | A transition stops the film | Script page, scene 1, "into the next scene": dissolve. Save. Run. | The form says "No problems". The run stops at "validate". The page does not show the reason. |
| 2 | Dialogue is shown as `[object Object]` and is destroyed | Open a film with speakers (I used a copy of `last_ferry`: all 8 scenes). Type one letter in the narrator box. Save. | The list of speakers becomes plain text. Names, voices and speed are gone. |
| 3 | The camera forgets things | In such a film, tick one person in "camera frames". Save. | A prop or set piece that the camera also showed is dropped. |
| 4 | Cloth loses its weight | Give a cape `"weight": 2.5` in the script. Movements, "Things that bend", Save. | The weight is gone. The same for a sheet. |
| 5 | Ready characters become blue figures | Script page, "ready character": Doctor Male. Run. | No warning on the Script page. The film has stand-ins. |
| 6 | A wrong time breaks the Captions save | Captions, type `abc` as a start. Save. | The program ends the connection. The page shows nothing. |
| 7 | Sound cable shown as an AI chip | Open Models on a PC with an "Input" device. | `accel.py` looks for the letters "npu" and finds them in "I**npu**t". |
| 8 | The wrong page appears | Press Models, then at once Set up. | Models is slow and is drawn over Set up. |
| 9 | Unsaved work is lost | Change the script, then press another page or reload. | No question, no warning. |
| 10 | Many wrong values are accepted | Voice "bob", fps -5, height 900 m, lens 900, focus on an unknown name, an unknown action, a person inside a rock. | The checker says it is fine. |
| 11 | The plan shows wrong times | First run of a new project. | "19 steps, about 1 s in all". It took 86 s. |
| 12 | Notes are closed in silence | Write a note, press "Looks right". | The open note is ticked as done. You cannot take it back. |
| 13 | MakeHuman saved without words, and for an animal | Models, choose MakeHuman for a four-legged character, no words, Save. | Saved without a warning. |
| 14 | `get_clips.py --help` downloads | Run it. | 343 files in a folder called `--help`. `html2txt.py`, `sa_batch.py`, `woff2sfnt.py` and `cc0_zoo_pictures.py` also read `--help` as a file name. |
| 15 | `film.py seam` stops with an error | `film.py seam` on one clip of my film. | `'NoneType' object has no attribute 'size'` |
| 16 | `material3d.py layout` stops with an error | On the model `mara.glb` of `last_ferry`. | `KeyError: 'bufferView'` |
| 17 | `shot_check.py film` stops with an error | On a film with a drawn page (`how_it_travelled`). | It looks for a shot file that drawn pages do not have. |
| 18 | `hand_views.py` stops with an error | With my hero's model. | `[WinError 2]`. It looks for a program called `godot` and does not use `paths.py`, which knows where Godot is. Setting `GODOT_BIN` by hand is the way round it. |
| 19 | A cape on a character without a 3D model stops the film | Copy `anim_check` without its pictures and run it. Sam wears a cape and has no pictures, so he is a stand-in. | Step "shots" stops: `sam.glb has no skeleton`. The step "check" had passed. I found this with a command, not in the desk. |
| 20 | The text for Godot is wrong | See figure 24. | The desk names a button that does not exist. |

### New faults from the second reading

**Confirmed** means that I made it happen in a small test. **Seen in code** means that I only read it.

| No. | Fault | Checked how | Result |
|---|---|---|---|
| 21 | A new narrator voice stops the next full run | Confirmed in the desk: Choices, other voice, later "Run on" | "check" fails: `job.json` still has the old voice. Saving the Script page once repairs it. |
| 22 | The check accepts camera shots that cannot work | Confirmed: `over_shoulder` without `from`, and `keys` without keys | "SCRIPT ok". The first becomes an ordinary shot. The second then stops at "shots" (seen in code, `script3d.py:1856`). |
| 23 | An open fix note blocks the film | Confirmed in the desk | Nothing runs, the top line says "complete". |
| 24 | A material on a whole model removes its face shapes | Confirmed: 122 shapes before, 0 after (`materials.py:223`) | The mouth and eyelids stop moving. |
| 25 | Misspelled words in `look.json` are ignored | Confirmed: same picture, no message | You believe that the look has changed. |
| 26 | sheet3d ignores misspelled options | Confirmed with an unknown option | It works on without a word. |
| 27 | sheet3d writes the wrong picture text for a fish | Confirmed: kind "fish" | The text asks for "two legs". Only "quadruped" is treated differently. |
| 28 | `pipeline.py run --only` reports failure | Confirmed: the step worked, exit code 1 | A program that calls it believes that it failed. |
| 29 | A camera straight above its target stops the shot file tool | Confirmed on the function in `shotspec.py`; also when camera and target are the same point | Division by zero. |
| 30 | The sheet3d window ignores hand pictures | Seen in code, `gui.rs:356` | The window offers two hand views, the program leaves them out. |
| 31 | A killed step stays "running" | Seen in code, `pipeline.py:170` | The board is wrong until the next run. |
| 32 | No live output and no time limit of a step | Seen in code, `pipeline.py:447` | A step that hangs looks like a slow one. |
| 33 | Caption files ignore a longer line in the style | Seen in code, `captions.py:134`; a shorter line worked in my test | srt and vtt are cut at 38 letters. |
| 34 | Old pictures of a shot can be mixed with new ones | Seen in code, `render.py` | After a change of length, old frames in the same folder can stay. |
| 35 | All trees take the wind of the first tree | Seen in code, `build_scene.gd:474` | Different winds in one place are not possible. |
| 36 | Godot says "the spec is unchanged" after a failed rebuild | Seen in code, `editor_plugin.gd:46` | It may have been written already. |
| 37 | Programs end with "no error" after an error | Seen in code: `thumbs.mjs`, `hand_views.gd`, `capture.mjs` | The step looks right. |
| 38 | Paths of one computer in the code (rule 3) | Seen in code: `editor_export.py:42`, `check_pins.py:105`, `bench_grade.py:23`, `build_toolchain_bundle.py`, `mcp/shotcut_mcp.py:153` | Against `AGENTS.md`. Most are fall-back values or developer tools. |
| 39 | `watch.py` for Colab no longer fits `runner.py` | Seen in code, lines 24 and 60 | It reads files that the runner does not write. |
| 40 | The maker's default music is for one film | Seen in code, `sa_library.py:36` | A film without a music text gets "Indian folk tale" music. |

**Two suspicions were wrong.** A script with drawn pages only does not stop the step "pictures". A new loudness for the music in `script.json` is used.

![Figure 25. Fault 8. "Set up" was pressed last, but the page shows Models.](https://raw.githubusercontent.com/Sairampv98/video-lab-pictures/main/audit/2027-01-01/img/race.jpg)

### The ten worst problems of the review of 21 December

The review is `docs/review/reports/2026-12-21/merged.md`. I compared each problem with the code of today. I did not listen to the voices or judge the pictures again.

| No. | Problem then | Now | What is left |
|---|---|---|---|
| 1 | Two steps made each other run again for ever | Fixed | - |
| 2 | A longer text left a black end in a scene | Fixed (`vfx.py:494`) | Black under 1.2 s is not noticed |
| 3 | `mix.json` crashed or did nothing | Fixed (`script3d.py:2384`) | Text file only |
| 4 | The desk could not show what was made | Mostly fixed (`review_desk.py:538`) | New projects name only two effect clips, so others may be missing on the sheet |
| 5 | Huge files and long waiting | Fixed (`deliver.py:82`, draft mode) | Full quality still takes minutes |
| 6 | Dead silence, few sounds | Mostly fixed (`mix.py:153`) | Silence is only a warning; no footsteps |
| 7 | Loudness wrong, and "verify" passed everything | Mostly fixed (`script3d.py:2436`) | Wrong loudness is only a warning |
| 8 | Labels and split pictures cut at the edge | Fixed (`page.html:237`, `vfx.py:357`) | No control to move a panel |
| 9 | Voices and word times | Mostly fixed (`voice.py:178`) | No emotion; needs a human ear |
| 10 | Traps when editing in other programs | Mostly fixed (`review_desk.py:736`, `1646`) | The Audacity folder trap is only explained in words |

So five are fixed, five are mostly fixed and none is fully open.

## 10. Documents that contradict each other or the code

| Where | It says | But |
|---|---|---|
| `studio/templates/VIDEO_SCRIPT.md`, end | "There is no mouth movement" | The same file says, above, that the jaw moves on the words. |
| the same file | Effects, cast and camera stand under "Contacts" | The lines are indented wrongly. They belong to the scene. |
| `docs/REQUIREMENTS.md` | R3 is missing; R6 to R8 are to be built | The start file, `setup_check.py` and the Set up page exist. |
| `studio/tools/tinynedo/README.md` | `script.json` cannot ask for cloth or hair yet | It can (`bends.py`), and the desk has a page for it. |
| `references/github/tinynedo.md` | "not run and not wired in" | It is used for every cape, flag and water surface. |
| `studio/ROUND4-PLAN.md` | "NOT started" | `COLAB-PLAN.md` and `REPORT.md` say it ran and was closed on 17 December. |
| `sheet3d/README.md` | `bin\bin\windows\sheet3d.exe` | The path is `bin\windows\sheet3d.exe`. |
| The desk, step "validate" | "a failure says what is wrong" | The page does not show it. |
| The desk, Godot | "Save edits button" | It is a menu entry. |
| `studio/VIDEO-LLM-INSTRUCTIONS.md` | No face rig, no lip sync | Both exist. The file knows nothing of `script3d.py`, effects or sheet3d. |
| `docs/GET_EVERYTHING.md` | UniMate waits for a yes | It was approved on 22 December. |
| `studio/ASSETS.md` | "No third-party art" | Later parts use free clips and models from others. |
| `sheet3d/prompts/CHARACTER_SHEET_PROMPT.md` | Hand pictures are not needed (early part) | A later part uses them. |
| `studio/guides/index.html` | "50 guides" | It does not know the desk, sheet3d or `script3d.py`. |
| `studio/tools/neural_material/train.py` | - | A training that lies here, against rule 4 of `AGENTS.md`. |
| `AGENTS.md`, rule 4 | Trainings live in the private repo | `studio/tools/training_record/check_record.py` is a tool for training runs and lies here. |

I found no licence file for the repo itself. Without one, other people have no permission to use the code. That is your decision; I only note it.

## 11. Duplicate, outdated, seems unused

**Duplicate.** 182 files have a full copy elsewhere, in 142 groups (61.8 MB in all, counting also the fonts and the copies that are meant to be there). The largest groups:

- Fonts are repeated in `duet`, `episode-04-queues`, `episode-05-linked-lists`, `round3`, `youtube-dsa` and `studio/fonts`.
- `duet/tutorials-kit/exemplar` repeats 20 files of `catalogue/hand-animation`, and `duet/.../tools` repeats 8 of `studio/tools/guide`. The kit was made to be sent alone, so this has a reason.
- `round3/phys-bench` repeats 13 files of `round3/pilot`; `pilot-gator` repeats 11.
- `youtube-dsa/work` keeps old and new shots that are the same.

**Outdated.** 68 files: the folders ending in `.orig` in `youtube-dsa`, `studio/ROUND4-PLAN.md`, and five older versions of Godot files in `studio/round3/pilot/addons/previz2godot`.

**Seems unused.** No program, test, document or workflow names these files:

- `studio/tools/bench_page.mjs`: Times seek(t) and one screenshot separately for a studio page, to find which one is slow. node tools/bench_page.mjs catalogue/<too
- `studio/tools/colab_gen3d/make_notebook.py`: Writes gen3d_on_colab.ipynb: python make_notebook.py. The scripts and pictures come with the zip that pack.py makes, so the notebo
- `studio/tools/colab_gen3d/sheet.py`: One picture of all results, to look at: every model filmed from the front, 45 degrees, the left side and the back. python sheet.py
- `studio/tools/html2txt.py`: Turn a saved HTML page into plain text (keeps code/pre blocks and list breaks). Usage: html2txt.py in.html out.txt
- `studio/tools/tinynedo/scenes/walkthrough.gd`: A furry animal in a cape walks through a pool. Fur and cape float in it, come out heavy, and dry. 1. fur, on the skin that the ske
- `studio/tools/training_record/check_record.py`: The record of one training run. Standard library only. python check_record.py new DIR writes DIR/record.json with every question,

I recommend that you look at these lists and decide. I deleted nothing.

## 12. What earlier research decided, and why

| Question | Decision | Reason given |
|---|---|---|
| Does a film need a graphics card? | No | All normal steps were timed on the laptop. |
| Where do AI sounds and pictures come from? | A free cloud card (Colab T4), then kept as files | The laptop is too slow. |
| AI-made video clips? | Not used | They failed the review on the T4. |
| People | MakeHuman (from words), GNM head (faces), astra-hand (hands) | Solved and free; better than building them again. |
| Animals and drawn characters | sheet3d from pictures | It works for arms away from the body. It is frozen now; its limits are listed. |
| Cloth, hair, water | tinyNeDO with a plain solver | Your choice of 23 and 24 December. The documents say: better for cloth in layers, contact and fur. Godot's own cloth is faster for one single sheet. |
| Contacts | Written in the script; only the soft part is computed | A full physics simulation is too slow. |
| UniMate clips | Kept, but labelled | Its weights are not for commercial use. |
| Gator Model Studio | Not used; tested in a copy only | Its maker marks it as unstable, and its window did not appear in Godot 4.8. |
| Friction | Used by hand only | It cannot be driven by a script. |
| Voice | Kokoro | KittenTTS won a blind test on 31 December; the change is not approved yet. |
| Updates of tools | Locked until the release | One change at a time. |

Six "expert reviews" were written on 21 December (`docs/review`). They name the ten worst problems of that day. Section 9 shows their state today.

## 13. What is solved and what is not

**Solved and proved by my runs:** a film from a script on a normal laptop; voice, mix to the right loudness, captions, two sizes, thumbnail; people from words; a character from 4 pictures; cloth and hair; running only what changed; checking a new computer (`newpc_check.py` ended without an error).

**Solved in the code but not for a person:** dialogue, set pieces, transitions, drawn pages, camera moves, effects, weather, sounds. All of these work from `script.json`. The desk does not offer them, or offers them partly.

**Not solved:** opening and managing projects; a checker that finds wrong values early; finding the valid document among many; pictures of characters without an outside picture tool; sharp realistic faces from pictures alone; emotion in the voice.

## 14. What I examined and how, in numbers

These numbers are counted from `ledger.csv`.

| How examined | Files |
|---|---|
| read partly | 866 |
| opened as picture or media | 757 |
| data sampled | 723 |
| read fully | 460 |
| generated, checked by pattern | 393 |
| **All** | **3,199** |

| Verdict | Files |
|---|---|
| needed only for tests or history | 1,755 |
| needed | 1,188 |
| duplicate | 182 |
| outdated | 68 |
| seems unused | 6 |

**Tools in `studio/tools`** (122): 88 ran with real input or inside a film, 4 were started with real input but stopped or were refused, 26 were started for their help text only, 4 were not run. Many of the help-only tools are parts that other tools load, such as rain or contacts; the automatic tests use them. Stopped or refused: pose_person.py, render_composition.py, script_build.py, spine_clips.py. `pose_person.py` stopped with `KeyError: 'upperarm_l'` on both people of my film. `render_composition.py` was not ready after 5 minutes on an old example. `spine_clips.py` is for animals with a tail and said so. `script_build.py` was started without its input file.

**Honest limits of this audit:**

- 460 files were read fully. 864 text files were not: 646 are history, 133 are test programs for parts in use, 80 are copies or old versions, 5 seem unused. Of these I read the head and parts. All 132 test programs were run. The table above says 866 read partly: these 864 and the two shader files.
- My screen tool sometimes cut long results. I read the cut places again when I saw them. Four times I had written notes too early; I compared them with the files and corrected three sets. I cannot prove that I noticed every cut line.
- Some line numbers in `pass2_notes.csv` come from counting and can be wrong by many lines. The line numbers in this report were looked up again.
- Most faults in `pass2_notes.csv` are "seen in code" and not tested.
- All 734 pictures were seen, but small, on sheets of many pictures.
- "Seems unused" and "needed by" come from a search for names. A file whose name is built by a program can be missed. I checked the unused list by hand.
- The films made in the desk have 3 short scenes. I did not test a long film there.
- The state of the ten review problems comes from reading the code, not from a new review of a film.
- I tested one window size well (1400 x 900) and a small one briefly.

**Not run, and why:**

| What | Why |
|---|---|
| `studio/tools/colab_*`, `kaggle_gpu`, notebooks | Need a cloud graphics card |
| `shelf.py get`, `makehuman.py setup`, `humanoit.py setup`, `gnm_*` setup, TripoSR, Stable Fast 3D, TRELLIS from text | Need a download |
| `driver.py auto`, `sheet_pictures.py` | Need a key or a service |
| `linux/*` scripts and Linux programs | Need Linux |
| `setup_windows.ps1` | Changes the computer and downloads |
| ComfyUI, MaterialCraft, FilmCraft, SoundCraft | Not installed |
| Old programs in catalogue, rounds, episodes | Kept as a record; their results were looked at |

## Appendix A. Every tool in studio/tools

"Result" is what happened in my run. "in films" means that the tool worked inside the films I made. In the last column, "by itself" means that it can run inside a step, but has no control in the desk. Exit 0 means that the program ended without an error. Paths are shown without `studio/tools/`.

| Tool | Purpose | What to give it | Result | In the desk |
|---|---|---|---|---|
| `accel.py` | Which accelerators this computer has, for the model generators (tools/gen3d.py) and anything else that can use one. | - | exit 0 1.8 s; in films | yes |
| `anim3d.py` | Checks the bones and weights of any GLB in plain words, mends the safe faults, adds the built-in clips, and holds standing feet still in recorded motion. | `check MODEL.glb [--fix --out FIXED.glb]` | exit 0 1.6 s; exit 0 1.5 s | no |
| `anim_preview.py` | One command from an old Blender hand animation (round 3, book scene) to a preview film. | `[--blend round3/anim/e01-01_anim.blend] [--res 960x540] [--look plain]` | help text only | no |
| `asset_parts.py` | Lists parts, face shapes, clips, bones and size of every GLB in a folder; feeds the desk's Parts page. | `list FOLDER [FOLDER ...] [--json]` | exit 0 0.1 s; exit 0 0.1 s; in films | yes |
| `bench_grade.py` | Old measurement of the numpy colour grade against Natron. | `--out D:/video-studio-out/join/bench [--sheet sheet.jpg]` | help text only | no |
| `bench_page.mjs` | Times seek(t) and one screenshot separately for a studio page, to find which one is slow. node tools/bench_page.mjs catalogue/<tool>/scene.html [frames=10] | `catalogue/<tool>/scene.html [frames=10]` | not run | no |
| `bends.py` | Capes, strand hair, flags, sheets, soft balls and wind: checks the settings and measures the body as at most 32 capsules for the Godot cloth plugin. | - | in films | yes |
| `bones.py` | Bone editor by text file: add, move, remove, rename, reweight joints, part the lips; finds eyes and mouth in the front view of a model. | `list MODEL.glb [--json]` | exit 0 0.4 s; exit 0 0.4 s; in films | by itself |
| `browser.mjs` | A persistent headless Chrome that later commands attach to, for step-by-step work in a web app and for guide screenshots at 1920x1080. | `launch [--port 9333] [--gpu/--cpu]` | in films | no |
| `build_toolchain_bundle.py` | Packs the pinned programs and models into zip files with checksums for a new computer. | - | help text only | no |
| `captions.py` | Makes subtitle files (srt, vtt, ass), chapters, the description text with credits, and can burn captions in. | `--timeline timeline.json --timing-dir DIR --out OUT [--scenes scenes.v1.json] [--titles ti` | exit 0 0.1 s; in films | yes |
| `capture.mjs` | Films a web page frame by frame: video, stills, contact sheet, see-through PNG frames, probe points, seek check. | `--page catalogue/x/scene.html --out <STUDIO_OUT>/x/x.mp4` | exit 2 0.6 s; in films | by itself |
| `cc0_zoo_pictures.py` | Makes the picture sheets of 11 free test models from a Mesh2Motion copy. | `MESH2MOTION_DIR OUT_DIR` | help text only | no |
| `chain3d.py` | One character through the whole chain of tools, as one shot (batch 81; docs/TOOL_CHAIN.md). | `shot PERSON.glb --layout LAYOUT.json --out DIR [--as THING] [--seconds 10] [--walk-m 4]` | exit 0 59.6 s | no |
| `char_edit.py` | The one writer of a character's edit file: bones, moves, face, grips, clips, hands, log; each change is checked before it is written. | `new` | exit 0 0.1 s; exit 0 0.1 s; in films | partly |
| `check_pins.py` | Compares programs, Python packages, node packages, Chrome and models with the locked versions. | - | exit 1 9.7 s | no |
| `clip_check.py` | Measures clips of a character: foot slide, sinking, floating, loop jump, limbs inside the body; can write a strip of frames. | `MODEL_ANIM.glb [--clips walk,idle] [--json out.json] [--no-inside]` | exit 0 90.1 s; exit 0 9.3 s | by itself |
| `clip_source.py` | Chooses where movements come from: our presets, Mesh2Motion clips, motion scripts, UniMate; adds them to the model and puts "actions" on a shot's time line. | - | exit 1 0.1 s; exit 1 0.1 s; in films | yes |
| `comfy.py` | Talks to a ComfyUI program that the user started: status, run a workflow, fetch the picture maps. | `status` | exit 0 2.3 s; in films | yes |
| `contacts.py` | Works out and bakes two kinds of contact: a leap out of and into water, and bounces on a soft piece, with splash, foam, dent, walk to the piece, hands. | - | help text only | partly |
| `deflate64.py` | Unpacks one old zip kind needed for the scanned body set-up. | - | help text only | no |
| `deliver.py` | Last encode: 1080p and 720p mp4, contact sheet, checksum list, cut list (EDL). | `--video graded.mkv --audio mix.wav --timeline timeline.json --out-dir DIR --name NAME` | in films | by itself |
| `detail3d.py` | Close-up pictures of face, hands, shirt, trousers, shoes for an outside image model; refuses a returned picture that moved; puts fine detail into the model's maps. | `views MODEL.glb --out DIR [--parts face,hands,shirt,trousers,shoes] [--size 768]` | exit 0 11.7 s; exit 2 0.2 s | no |
| `driver.py` | Lets a language model (or a person at the command line) steer a job: brief, run, approve, note, fix, set a script value, ask, done; "auto" uses the model set in studio.env. | `brief JOB.json [--json]` | exit 0 0.2 s; exit 0 0.2 s; in films | yes |
| `editor_bridge.py` | The translator between a video-lab scene list and Shotcut (.mlt), OpenTimelineIO (.otio) and FilmCraft (.fcproj), both ways. | - | in films | by itself |
| `editor_export.py` | Writes a finished scene list as a Shotcut project (.mlt) or FilmCraft project (.otio, .fcproj) and opens the editor. | `--scenes D:/video-studio-out/join/reel.scenes.v1.json --clips D:/video-studio-out/join/cli` | exit 0 0.6 s; in films | yes |
| `editor_import.py` | Reads the edited Shotcut, FilmCraft or OTIO project back: new scene list, clips, sound list, report; can plan and render it. | `--project OUT/NAME.mlt --out DIR [--name NAME] [--editor sidecar.editor.json]` | exit 0 0.5 s | yes |
| `expressions.py` | Named faces (20 plus neutral) as 52 face weights; writes a face animation into a model. | `names` | exit 0 0.2 s; exit 0 0.2 s | by itself |
| `face_cues.py` | Joins spoken lips and face cues for a shot; the lips own the mouth while speaking. | `curves --phonemes SCENE.phonemes.json [--face "happy; surprised, 0.6 @1.5"] [--seconds 10]` | exit 0 0.2 s; exit 2 0.2 s; in films | by itself |
| `fbx_clip.py` | Reads one baked animation from a binary FBX (Mixamo) for other tools. | - | help text only | by itself |
| `film.py` | Checks for a finished shot or film: stills, before/after, same picture twice, motion jumps, sliding feet, loop seam, loudness, frame by frame check. | `stills VIDEO [--n 6] [--width 480] --out sheet.png` | exit 0 0.7 s; exit 0 1.7 s | no |
| `flinch.py` | Makes five short "hit" clips for a person and plays one when a soft ball or a thrown prop touches the body. | - | help text only | by itself |
| `floorplan.py` | A floor plan picture (dark lines on white) becomes walls and a floor of a room. | `plan.png --width 8 --height 2.8 --out room.glb [--thickness 0.15] [--no-floor]` | exit 0 0.2 s; exit 1 0.2 s | by itself |
| `garment_sheet.py` | Makes a light sheet of cloth from painted clothes, for the moving cloth in Godot. | `LAYERED.glb --out WITH_SHEETS.glb [--edge 0.03] [--report sheets.json] [--views views.png]` | exit 0 8.3 s | no |
| `gen3d.py` | Finds and runs outside 3D generators (TripoSR, SF3D, TRELLIS, MakeHuman) from one list. | `list` | exit 0 3.3 s; exit 2 0.1 s; in films | yes |
| `get_clips.py` | Mesh2Motion's ready-made clips (CC0), from its own repo on GitHub into dl/anim/cc0_clips, where git doesn't look. python tools/get_clips.py [FOLDER] FOLDER: MESH2MOTION_CLIPS, or ... | `[FOLDER]` | help text only | no |
| `glb_preview.py` | Render a quick 3/4 preview PNG of every GLB in a folder (Blender, no window). | `-- IN_DIR OUT_DIR [SIZE]` | help text only | no |
| `glbinfo.py` | Print what is inside a GLB: size, triangles, nodes, meshes, materials, skins, animations and bounds. | `model.glb [more.glb ...] [--json] [--nodes]` | exit 0 0.1 s | no |
| `gnm_body.py` | Fits Google's GNM body inside a built person; gives a second, rigged body with twist bones. | `fit --model person.glb --out body.glb [--picture fit.png] [--report fit.json]` | help text only | no |
| `gnm_head.py` | Replaces the carved head of a built realistic person by Google's GNM head fitted to the pictures: skin picture, teeth, tongue, eyes, 52 face shapes. | `put --build BUILD_DIR --out person.glb [--model rigged.glb]` | help text only | yes |
| `grade.py` | Colours the whole film: tone curve, multiply, gamma, saturation, split tone, glow, bloom, vignette, grain, lens bend, colour fringe, shake, fade. | `in.mkv look.json out.mkv [--crf 12 / --lossless] [--first 0 --last N] [--jobs N] [--draft]` | exit 0 4.3 s; in films | by itself |
| `hand_mesh.py` | Real hands with sliders on a person (astra hand, MIT): 15 presets, 3 to 6 fingers, size, tendons, nails, colours; keeps a hand sculpted in Blender as a difference. | `put --model rigged.glb --out hands.glb [--size film/game/N] [--preset woman] [--set tendon` | exit 0 0.7 s; exit 0 5.7 s; in films | yes |
| `hand_views.py` | Test pictures and a small clip of a model's hands in fixed poses. | `sheet --old model.glb --new hands.glb --out sheet.png [--size 256]` | exit 0 5.9 s; exit 1 0.8 s | no |
| `handles.py` | Works out spare frames before and after a clip; repeats the first or last frame when there are none. | `extend in.mp4 out.mp4 --head 0.5 --tail 0.5 [--fps 30] [--crf 14]` | in films | by itself |
| `handling.py` | Plans who picks up, puts down, gives or throws a prop, when, and where the people must stand; makes the clips and the flight of a thrown prop. | - | in films | yes |
| `hold.py` | Puts a prop in a character's hands: bends the arms of every clip to the prop, makes pick up, put down, take, give and throw, and gives the prop a bone. | `PERSON.glb PROP.glb --out OUT.glb --id box [--grip '{"at": "sides"}'] [--clips idle,walk]` | in films | by itself |
| `html2txt.py` | Turn a saved HTML page into plain text (keeps code/pre blocks and list breaks). | - | exit 0 0.1 s; exit 1 0.1 s | no |
| `humanoit.py` | Humanoit, a free character editor that runs in the browser on this computer: sliders for body and face, hair, layered clothes with real sewing patterns, a cloth bake, and a game model with ... | `terms` | exit 0 0.1 s | partly |
| `image_source.py` | Image source stage: where the pictures of a video come from. | `supplied FILE --source "where it came from" --licence CC0 [--attribution TEXT] [--url URL]` | exit 0 0.1 s; exit 2 0.1 s | no |
| `join.py` | Joins the scene clips to one lossless picture track; blends only the overlap frames. | `timeline.json --out joined.mkv [--size 1920x1080] [--workdir DIR] [--keep]` | in films | by itself |
| `joints.py` | Writes notes on a prop's moving parts (hinge, slide, ball, fixed) into the model and checks them. | `add MODEL.glb --part lid --pivot X,Y,Z --kind hinge --axis=-1,0,0 --limits 0,110` | exit 0 0.2 s; exit 0 0.3 s | no |
| `json_patch.py` | Changes single keys in a JSON file and keeps the rest of its layout (the desk's saves); falls back to writing the whole file again. | - | in films | by itself |
| `kit_fist.py` | The film fist on astra's kit hands (batch 80). rig_clips.py closes a hand by turning each finger joint a number of degrees about its own curl axis (its table FIST). | - | help text only | by itself |
| `layers.py` | Splits a model into body, clothes and hair on one skeleton; makes a scalp for hair strands. | `split CLOTHED.glb --base BASE.glb --out LAYERED.glb [--report layers.json]` | exit 0 0.3 s; exit 0 0.2 s; in films | yes |
| `lens.py` | A real lens, for the depth of field of a shot: thin-lens sums on a 36 mm wide sensor. near, far = limits(lens_mm, f_stop, focus_m) what is sharp, in metres (far is inf at and past the ... | - | exit 0 0.0 s | no |
| `loverocks_export.mjs` | Exports one rock model from the loverocks web page without a window. | `--site DIR --out rock.glb [--form 0..3] [--seed TEXT] [--weather snow] [--png still.png]` | not run | by itself |
| `make_browser_asset.py` | Renders a browser catalogue piece, its stills, contact sheet and timing. | `<tool> [--stills 1.5,4.0] [--cpu] [--grab screenshot/canvas] [--name clip]` | help text only | no |
| `makehuman.py` | Makes a dressed person with skeleton and 52 face shapes from words, through MakeHuman in Blender, about 15 s by its own text. | `make --words "an old heavy man with short hair in a work suit and a hat" --out man.glb` | exit 0 0.3 s; exit 0 12.1 s; in films | yes |
| `many_legs_clips.py` | Step order for six and eight legs. | - | exit 0 0.1 s | by itself |
| `match_views.py` | Scores a model against its pictures: outline and colour for every view. | `MODEL.glb --pictures DIR [--id forest_deer] [--sheet OUT.png] [--json OUT.json]` | exit 0 4.6 s | no |
| `material3d.py` | Gives every part of a model a real texture layout, moves its painted colours into a picture, and lays a flat material swatch on one named part at a size in centimetres. | `layout MODEL.glb --out OUT.glb [--density 1024] [--report REPORT.json] [--pictures DIR]` | exit 0 9.4 s; exit 0 1.7 s | no |
| `materials.py` | Puts colour, normal, roughness, metal and occlusion maps on a piece of a model with box projection. | `maps SOURCE.json --out DIR` | exit 0 2.4 s; exit 2 0.2 s; in films | yes |
| `meadow.py` | A meadow in a place of a video script: thick grass and flowers that move in the wind and let the light through. an environment "meadow": {"size_m": 24, "blades_per_m2": 300, "height_m": ... | - | help text only | by itself |
| `measure.py` | Run one command, time it and record the peak memory of its whole process tree. | `--label threejs-toon --frames 240 [--min-free-gb 3] -- node capture.mjs ...` | exit 0 0.4 s; in films | no |
| `mesh_quality.py` | Lighter copies of a model: fewer triangles, the same skeleton, clips, colours and parts. | `model.glb --quality medium --out lighter.glb` | exit 0 0.4 s | by itself |
| `migrate_scenes.py` | Migrate the free-text 'transition' of old scene files to scene format v1 (closed list). | `scripts/ep01.scenes.json [scripts/ep02.scenes.json ...]` | help text only | no |
| `mist.py` | Mist in a place of a video script, with shafts of sunlight through it (Godot's volumetric fog, so Forward+ only). an environment (or one scene) "mist": {"density": 0.04, "height_m": 3, ... | - | help text only | by itself |
| `mix.py` | Mixes voice, music and effects to -14 LUFS, true peak at most -1.5 dB, with the music going down under the voice; exact video length, 0.25 s fade-out. | `--voice v.wav [--music m.wav] [--sfx 1.20:whoosh.wav,3.4:chime.wav@-6] [--stems a.wav,b.wa` | exit 0 0.5 s; in films | by itself |
| `model_edit.py` | Hand edits of a character in Blender that stay: open, export, status, drop (put aside, not deleted). | `open` | exit 0 0.1 s | yes |
| `model_views.mjs` | Pictures of a model from four sides in colour and grey, also head, hand, one movement and face shapes. | `MODEL.glb --out OUT.png [--facing x/z] [--head] [--clip talk --at 0.5] [--shapes jawOpen=0` | not run | by itself |
| `motion_script.py` | Body movements kept as readable text: read a clip, change it, put it on any person. | `read --mesh2motion FOLDER [--jobs 4]` | exit 0 0.2 s; exit 0 0.2 s; in films | by itself |
| `mouth.py` | Mouth movement from the list of sounds the voice step writes: ARKit face shapes, or only the jaw when the head has no more. | `curves SCENE.phonemes.json --out SCENE.mouth.json [--fps 60]` | exit 0 0.3 s; exit 2 0.2 s; in films | by itself |
| `new_project.py` | Makes a project folder that runs: script.json, look.json and job.json. | - | in films | yes |
| `newpc_check.py` | Checks that nothing in git needs something a new computer does not get: paths, packages, settings, Node packages, network weights. | - | exit 0 12.7 s | no |
| `pages.py` | Draws page scenes (map, words, strip, end_card, own html page), paper backgrounds for layouts, and text cards; also lists the sound cues. | `SCRIPT.json --out OUT [--only s02,s03] [--force] [--still 0.5]` | in films | by itself |
| `paint.py` | Paints the background of anime frames like gouache and keeps the characters clean; smear and impact frames. | `--beauty DIR --mask DIR --out DIR [--radius 8] [--paper 0.06] [--pigment 0.05] [--seed 7]` | help text only | by itself |
| `paths.mjs` | Finds folders and programs for the Node tools. | - | in films | by itself |
| `paths.py` | Finds folders and programs: environment, then studio.local.env, then studio.env, then a default. | - | in films | by itself |
| `pipeline.py` | The job runner: runs each step as its own program, checks inputs and outputs, skips what is up to date, keeps records, makes the status page, review stops, notes, fix. | `run JOB.json [--from STAGE] [--only a,b] [--force] [--keep-going] [--draft]` | exit 0 0.1 s; exit 0 0.1 s; in films | yes |
| `plan_timeline.py` | Places the scenes and blends in time, in whole frames. | `scenes.v1.json --out timeline.json [--clips clips.json] [--fps 30] [--anchor before]` | in films | by itself |
| `pose_person.py` | Poses a person by joint angles from a list and saves the model. | `MODEL.glb POSES.json POSE OUT.glb` | exit 2 0.2 s; exit 1 0.5 s | no |
| `rain.py` | Rain in a place of a video script, or in one scene: streaks, splash crowns, rings on water, and drops lying on things. an environment (or one scene) "rain": {"rate": 60, "speed_mps": 7, ... | - | help text only | by itself |
| `rebuild_check.py` | Rebuild check (plan step 11): compare two runs of the same job, file by file, by what each file holds. | `OUT_A OUT_B [--job JOB.json] [--here DIR_A DIR_B] [--report report.json]` | exit 0 23.5 s | no |
| `render_composition.py` | Makes the finished film from a cut that came back from Shotcut or another editor. | `--composition DIR/composition.json --out DIR/render --name NAME` | exit timeout 300.0 s | by itself |
| `retarget_clips.py` | Puts movements made for other skeletons on our characters, keeps the feet on the floor, measures walking speed. | `MODEL_ANIM.glb --from CLIPS_DIR --body fox --out MODEL_ANIM.glb [--clips run,jump,sit]` | in films | by itself |
| `review.py` | Makes the contact sheet of each step, the plain review page and the fix notes file. | `sheet STAGE_ID OUT_DIR FILE [FILE ...]` | in films | yes |
| `review_desk.py` | Review desk: a desktop window for the pipeline's review stops, with Edit buttons that open the right program. | `JOB.json [--port 8770] [--no-window] [--page setup]` | in films | yes |
| `rig_clips.py` | Makes idle, walk (3 speeds), turn, talk, point and blink movements from the skeleton's shape, with feet kept on the floor; 2, 4, 6, 8 legs. | `MODEL.glb --out MODEL_ANIM.glb [--clips idle,walk,talk] [--report clips.json]` | in films | by itself |
| `room.py` | Builds a room from measurements: walls, floor, ceiling, doors, windows, furniture as boxes or props. | `ROOM.json --out room.glb` | exit 0 0.3 s; exit 1 0.3 s | by itself |
| `sa_audio.py` | Makes one piece of music or one sound effect with Stable Audio 3 Small on the processor. | `music "<prompt>" SECONDS out.wav [--seed 11]` | exit 0 15.2 s | by itself |
| `sa_batch.py` | Makes many cues from one load of the model. | `jobs.json` | help text only | no |
| `sa_library.py` | Makes the film's music and a set of ten sound kinds plus an ambience from the script. | `SCRIPT.json --out OUT [--force] [--only music/sfx]` | exit 1 0.2 s; exit timeout 110.0 s; in films | by itself |
| `scene_builder.py` | A place as a checked layout file, then a grey Godot scene, a dressed scene with our models and light, and back from Godot what a person moved. | `format` | exit 0 0.9 s; exit 0 3.4 s; in films | no |
| `script3d.py` | Makes 10 of the pipeline steps for 3D films: check, pictures, models, env, vo, shots, godot, render, mix, verify (pages and vfx are passed on). | `new` | exit 0 0.3 s; exit 0 0.3 s; in films | yes |
| `script_build.py` | The old route: an episode written as a Python file becomes scenes.json and a readable script. | `scripts/src/ep01.py [--out scripts] [--wpm 150] [--min 480] [--max 600]` | exit 2 0.1 s | no |
| `script_check.py` | Checks a script against its format and says in plain sentences where the mistake is, with "did you mean". | - | in films | yes |
| `serve_static.mjs` | Serve one folder over HTTP on 127.0.0.1 only (never on other interfaces). node tools/serve_static.mjs <dir> [--port 8770] [--compress none/gzip/br] [--no-cache] [--log] Used for: the ... | `<dir> [--port 8770] [--compress none/gzip/br] [--no-cache] [--log]` | not run | no |
| `setup_check.py` | Says in plain sentences which programs and models are here, what each is for and the next step; also disk, memory, graphics card. | - | exit 0 1.1 s; in films | yes |
| `sfx_cuts.py` | Makes and places sounds on the cuts and on things that appear, plus a quiet room tone; no model needed, or with Stable Audio samples. | `timeline.json --out DIR [--seed 8] [--master_db 0] [--cues OUT/work/cues.json] [--bed_db -` | in films | by itself |
| `sheet_pictures.py` | Nine pictures of a subject on one sheet, cut into one file per view; also repaints a rough model's views so that they agree. | `make --kind four_legs --about "a red fox ..." --tail "bushy" --out DIR [--size 4K]` | help text only | no |
| `sheet_views.mjs` | Makes character-sheet pictures of any 3D model with a skeleton: eight views, top, any angle, looking down, a step. | `MODEL.glb --out DIR --id NAME [--arms 50] [--views front,back,left,right,a45,a-45,a135,a-1` | not run | no |
| `shelf.py` | Ready characters with bones and movements (CC0) from Mesh2Motion, fetched by checksum. | `list` | exit 0 0.1 s; in films | partly |
| `shot_check.py` | Checks every shot of a finished film: subject not in the picture, cut off, too small, hidden; floats, sinks, goes through; blank, flicker, jump, stutter; report page with pictures. | `film RUN [--video FILM.mp4] [--script SCRIPT.json] [--out DIR] [--only s01,s02]` | exit 1 4.8 s; exit 1 5.2 s | no |
| `spine_clips.py` | Swimming and slithering for fish and snakes, plus idle. | `MODEL.glb --out MODEL_ANIM.glb [--clips idle,swim] [--report clips.json]` | exit 1 0.2 s | by itself |
| `start_desk.py` | Start video-lab without a command line (R3): what 'Start video-lab.cmd' (Windows) and 'start-video-lab.sh' (Linux, macOS) in the main folder run when they are double-clicked. | `[PROJECT_FOLDER] [--no-window]` | in films | yes |
| `swatch_sheet.py` | Lays four flat material pictures (shirt, trousers, shoes, hair) on a sheet3d model's regions; makes normal and roughness by guess. | `split SHEET.png --out DIR` | help text only | no |
| `swing.py` | The list of bone chains that may swing: tails, ears, wing tips and tentacles, which a spring can move after the clip. | `MODEL.glb [--out NEW.glb]` | exit 0 0.2 s | no |
| `synth.py` | Makes music and sounds from a written score by maths: piano, bell, pad, pluck, hit, tick, rain, room. | `SCORE.json --out music.wav [--events EVENTS.json]` | exit 0 6.8 s; exit 1 3.6 s | no |
| `texture_paint.py` | Paints a built model in TextureCraft and brings the colours back into every later build. | `open SCRIPT CHARACTER --out OUT` | exit 0 0.1 s | yes |
| `thumb_designs.py` | Thumbnail designs made of layers (paper, frame, map, character, sketch, text, shape), editable in VectorCraft and read back into the project. | - | in films | by itself |
| `thumbnail.py` | Makes the thumbnail: up to 4 designs, picks one, reads hand edits back; or the older way, best frame plus title. | `SCRIPT.json --video OUT/graded.mkv --timeline OUT/timeline.json --out OUT` | exit 0 5.3 s; in films | partly |
| `thumbs.mjs` | Opens the thumbnail page without a window and saves SVG and PNG of each design. | `--spec <render_spec.json> --out-dir DIR [--out-root OUT]` | in films | by itself |
| `transitions.py` | The 21 kinds of scene change and the maths for six of them. | `--dump ../transitions.json` | in films | by itself |
| `unimate_cpu.py` | Makes a 2-second movement for any skeleton from a line of words, on the processor. | `build` | help text only | by itself |
| `validate_scenes.py` | Checks the scene list against its format and the rules between fields. | `scripts/ep01.scenes.v1.json [more.json ...] [--schema PATH] [--strict]` | exit 0 0.1 s; in films | by itself |
| `vector_bridge.py` | Drawings edited by hand in VectorCraft (still) or AniCraft (moving) and brought back for the web pages. | `new DIR --kind static/animated --editor vectorcraft/anicraft [--svg SRC]` | exit 0 0.1 s | by itself |
| `vfx.py` | Puts effects, cards, split pictures and on-screen words over a finished shot, as an EffectCraft project that a person can change. | `SCRIPT.json --out OUT [--only s07] [--no-render] [--frame 0.9] [--reset auto_splash_1/all]` | exit 1 0.1 s; in films | by itself |
| `voice.py` | Speaks the narration with Kokoro on this computer and writes the time of every word and sound. | `text "Find the word quokka." out.wav [--voice am_michael] [--speed 1.0]` | in films | yes |
| `waitfree.py` | Wait until at least N GB of RAM is free (checks every 2 s), up to a time limit. | `3.2 --max 240 && <heavy command>` | exit 0 0.1 s | no |
| `wear.py` | A garment of one character put on another (step S3: one coat on four characters). | `put WITH_SHEETS.glb --node sheet_clothes --on MODEL.glb --out OUT.glb [--name clothes_coat` | help text only | no |
| `woff2sfnt.py` | Convert a WOFF 1.0 font into a plain TTF/OTF (sfnt) file, standard library only. | - | help text only | no |
| `zoom.py` | A zoom from a forest to an atom in one move, with a right scale bar. | `check SPEC.json` | exit 0 0.1 s; exit 0 2.4 s | no |
