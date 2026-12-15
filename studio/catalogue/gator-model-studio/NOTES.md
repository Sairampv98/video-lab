---
title: Gator Model Studio - a modelling workspace inside the Godot editor (stability test)
summary: An MIT Godot editor plugin (v1.0.1, marked unstable by its publisher) that adds a modelling, UV, rigging and animation workspace to the Godot 4.8 editor. We read its code, installed it only into a copy of the pilot project, imported the sculta dictionary, made one edit, exported a GLB, and toggled the plugin repeatedly to test the crash the owner saw on 4.7.
tool: Gator Model Studio 1.0.1 (Blackwater Gator Studios), Godot 4.8 editor
group: 3D modelling (hand edits inside Godot)
licence: MIT (LICENSE.txt in the addon)
verdict: Stable but not usable here yet. No crash on Godot 4.8 in five editor runs and 35 disable/enable cycles, but its workspace tab never appeared, so a person could not open it. Use Blender for hand edits; re-test the next GMS release.
hero: guide/img/gms_imported_annotated.png
repo: https://store.godotengine.org/asset/blackwater-gator-studios/gator-model-studio/ (no source repository)
---

## What it is

Gator Model Studio (GMS) is a Godot editor plugin written in GDScript (57 scripts, about 39,600 lines). Enabling it
adds a **GMS** tab next to 2D, 3D and Script, with mesh editing (extrude, inset, bevel, knife, loop cut), modifiers,
a UV editor, materials, rigging and animation, and export to `.tscn`, `.glb`, `.gltf` and `.obj`. Its documents are
Godot resources (`.tres`). Version 1.0.1 (9 August 2026) is marked **unstable** by its publisher; its only change is
"activation lifecycle made safer to prevent user crashes". One store review reports a crash when enabling it in 4.7.

## Reading the code before enabling it

The download is untrusted, so it went into its own empty folder and was read before it was enabled:

* **No network code.** No HTTPRequest, HTTPClient, sockets or WebSocket anywhere.
* **No programs started.** No `OS.execute` or `OS.create_process`. One `OS.shell_open(url)` opens the documentation
  and donation links, only when the user clicks them.
* **Files it writes:** recovery copies every five minutes inside its own addon folder
  (`res://addons/gator_model_studio/recovery/`), export staging files under `user://gator_model_studio/`, and the
  export the user asks for. It deletes only its own staging and recovery files.
* **Extensions:** it loads `.gd` scripts from its own `extensions/installed/` folder (one example ships: a procedural
  gear). Anything copied there runs inside the editor, so treat extensions like plugins.
* **Editor settings:** it reads the editor settings for theme colours; it does not change project settings.

Nothing in the package addresses an AI agent; its README and docs are ordinary user documentation.

## Install (into a copy only)

```bash
# download from the Godot Asset Store page (version 1.0.1), into an empty folder; check and record the hash
unzip gator-1.0.1.zip -d D:/video-studio-out/round3/dl/gator/src
cp -r round3/pilot/{project.godot,models,fonts} round3/pilot-gator/
cp -r D:/video-studio-out/round3/dl/gator/src/addons/gator_model_studio round3/pilot-gator/addons/
```

Enable it in Project > Project Settings > Plugins, or list it under `[editor_plugins]` in project.godot. The real
pilot project never had it installed.

## Steps

The test ran in the Godot 4.8 editor (Forward+, Vulkan on the AMD iGPU) with our small probe plugin
(`round3/pilot-gator/addons/gator_probe/probe.gd`), which drives GMS through its own functions, logs every step and
captures the editor window. It has a 150-second watchdog so a hang cannot block the laptop.

### 1. First import of the copy

```bash
"$GODOT" --headless --path round3/pilot-gator --import
```

The very first import prints errors: GMS's icons and its example extension are loaded before Godot has imported
their SVG files (`Preload file ... gear_icon.svg has no resource loaders`, `Failed loading resource ... book.svg`).
A second import is clean. This is a first-install ordering issue, not a crash.

### 2. Open the editor with GMS enabled

```bash
GATOR_SHOTS=D:/video-studio-out/round3/gator GATOR_TOGGLES=10 "$GODOT" --path round3/pilot-gator -e
```

GMS loads ("Loaded extension: Procedural Gear Example 1.0.2") and adds its workspace control to the editor's main
screen, but **no GMS tab appears** next to 2D, 3D, Script, Game and Asset Store, and
`EditorInterface.set_main_screen_editor("GMS")` fails with `The editor name 'GMS' was not found.` Disabling and
enabling the plugin at runtime did not bring the tab either. Without the tab a person cannot open the workspace.

![The editor with GMS enabled: no GMS tab](guide/img/gms_imported_annotated.png)

### 3. Import, edit, export through GMS's own code

The probe called GMS's importer on `res://models/dictionary.glb`: 13 objects (the new document's default Cube plus
the 12 named book parts). Exported straight back to GLB, all 12 parts kept their names and pivots (checked with
`check_glb.gd`), with three differences: the default Cube is exported too, the root is called "Untitled Model", and
every part gets its own material (12 instead of 4).

An inset made by calling GMS's `inset_face` directly (the UI was not reachable) changed Book_Cover_Front from 20 to 23
faces, but that part was then missing from the exported GLB. A control run without the edit exported it correctly,
so the loss comes from editing outside GMS's UI and history; it says nothing certain about edits made by hand.

### 4. Stability: disable and enable, ten times

The probe switched the plugin off and on ten times (0.4 s off, 0.8 s on). The editor stayed up every time, the
workspace control came back each time, and the editor quit cleanly.

![The probe run: what worked and what did not](guide/img/term_probe.png)

## Measured here

| Check | Result |
|---|---|
| Download | Godot Asset Store, version 1.0.1, 867 KB zip, SHA-256 `3c9ea662eac11c95e732199aed3b92aa922f9d6a2932cead6528e1f6f9ff5341` |
| Code read | 57 GDScript files, 39,642 lines; no network, no process launch, one `OS.shell_open` for help links |
| Editor start with GMS | no crash in 5 editor runs (Godot 4.8 stable, Windows 11, AMD iGPU); one earlier run hung in our own probe (waiting for a redraw) and was stopped by us |
| Disable and enable | 35 cycles over the runs, no crash; 10 cycles take 15.1 s |
| Main-screen tab | missing in every run (`The editor name 'GMS' was not found.`) |
| Import of the sculta GLB | 12 parts, names and pivots kept |
| Export to GLB (no edit) | names and pivots kept; extra Cube, root "Untitled Model", 12 materials instead of 4 |
| Exit | clean; Godot warns of 2 resources still in use (a small leak) |
| Peak RAM | 1.46 to 1.62 GB for the editor with GMS (4 timed runs), about 45 s per probe run |

The owner's crash on 4.7 did not happen on 4.8 with 1.0.1, whose only change is a safer activation lifecycle.

## Licence

MIT. It is an editor tool: nothing of it ships in a video. If a game ever exported with it enabled, editor plugins
are not exported, so the game would not include it either.

## Verdict

Not ready for the studio pipeline. On Godot 4.8 with version 1.0.1 it did not crash, which answers the owner's
stability worry for this version, but its workspace never got a tab, so nobody could use it without a script. Its
export also adds a default cube and splits materials per object, which a shot would have to clean up. For hand edits,
use Blender (see the Blender GLB guide); keep GMS on the watch list and re-test when a version newer than 1.0.1 is
published. The real pilot project never had it installed.
