# video-lab: the vision, what is solved, what comes next

Draft of 1 January 2027, for SAI to read. Nothing in it is built before SAI says yes.

## The vision

SAI writes a script. video-lab turns it into a finished video, on an ordinary laptop, and the same script gives the same video every time. It should get better at **any** kind of video, not copy one film.

1. **The script is the source.** An LLM or a person writes data files. Plain programs do the rest.
2. **It works without an LLM.** A person can do every step on the review desk.
3. **You can step in anywhere.** Each step can be looked at, changed and run again alone.
4. **It is free to run and free to use.** Open tools, and licences that allow commercial use. The exceptions are labelled.
5. **It works after a git clone** on a new computer.

After films come comic-lab and then game-lab, with the same characters and places.

## What the earlier work solved (16 to 31 December 2026)

| Question | Answer now | Proof |
|---|---|---|
| Can a script become a whole video? | Yes, in about 20 steps | "The Last Ferry", 52 s. A new 21.6 s test film took about two minutes as a draft on 1 January |
| Does only the changed part run again? | Yes | The test film run again unchanged: the steps were skipped as up to date |
| Is the result the same each time? | Yes on one computer | `rebuild_check.py`. Windows against Linux is not proven |
| How are pictures made? | 18 ways were tried. Godot draws the 3D shots, the browser draws pages and maps | `studio/METHODS.md` |
| How are characters made? | `sheet3d` from pictures, GNM for realistic heads, ready animals from the shelf | `docs/CHARACTER_REQUIREMENTS.md` |
| Can they speak and show feelings? | Lips follow the voice, and there are 20 named expressions | `mouth.py`, `expressions.py` |
| Cloth, hair, water, fire, breaking things? | Our Godot plugin does them on the laptop's own graphics chip | `docs/GODOT_PLUGIN_REQUIREMENTS.md` |
| Are faults found? | Flicker, hidden or cut-off subjects, floating feet, loudness, length | `shot_check.py`, `film.py`, `verify` |

**Ruled out, do not try again without a new reason:** AI video on a free T4 (LTX 2B and Wan 5B failed the review), UniRig for people, and models whose licence forbids commercial use. UniMate stays by SAI's choice, and its clips are labelled.

## What is not solved

- **Looks.** The checks prove that a film is correct. Nothing asks whether a shot is good.
- **Choices come too late.** Camera and light are first seen after the costly steps.
- **The world:** no shore, flat clouds, one kind of tree, weak glass, one kind of breaking, poor falling bodies.
- **Close-ups of people:** shoulders, wrists, skin detail. `detail3d` was never tried with a real image model.
- **Voices** have no emotion.
- **The newer tools stand apart.** `chain3d` joins them for one shot, but films from `script3d.py` do not use it.
- **Memory.** New sessions do not know what exists.

- **A person cannot operate all of it.** 95 of 445 script fields are in the desk. Dialogue, set pieces and other projects need a file or a command, and some pages destroy work. The [audit](../docs/research/2027-01-01-audit/README.md) has the list.

## What the new spec plans

1. **First the desk.** It stops destroying work, then it gets dialogue, transitions, camera, control of a run, and a list of projects. This needs no new model and no graphics card.
2. **Then direction:** choosing camera, light and focus before the costly steps. Of the 25 3D scenes in our own scripts, none sets a lens and two set a focus.
3. **Beside both, memory:** two short files that tell a new session what exists and what is going on.
4. **After the tests of January 2027:** outside editors for web and Manim scenes, skin and hair for people, 3D generators, relighting. What we take is decided by results, not by descriptions.

The parts, their state and the rules: [INDEX.md](INDEX.md).

## How we will know that it worked

A fixed exam of 12 shots of different kinds, made before and after. SAI compares them without knowing which is which.
