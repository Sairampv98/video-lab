---
title: Editor timeline: vet and edit a video-lab composition in Shotcut, then translate it back and render
summary: A translation layer between the join-and-finish composition (scenes.v1.json + clips.json) and the open-source Shotcut video editor (.mlt project, MLT 7.43 XML), plus a shotcut MCP server to drive the editor. Export puts the scenes on V1, voice/music/sfx on A tracks and every transition on a timeline marker, and opens Shotcut on the project; the user vets, trims, reorders, deletes, adds assets and edits markers in Shotcut, saves, and tools/editor_import.py rebuilds scenes.v1 + clips.json + composition.json for the recommended pipeline (plan_timeline, join, sfx_cuts, mix, grade, captions, deliver).
tool: Shotcut 26.11.15 (portable, GPL-3.0; project format .mlt, melt.exe 7.43.0 used to verify and render frames), ffmpeg 9.0.2, numpy, Python 3.12, ctypes Win32
group: Edit and assembly
licence: scripts are ours; Shotcut/MLT are GPL programs run as separate tools; nothing of them is linked or copied
verdict: Ready to use. A real 22-scene reel (61.6 s) round-trips with zero changes when nothing is edited, including after Shotcut itself saved the project (done through the shotcut MCP server); Shotcut's melt parses the project and renders frames from it, edits made in the XML (trim, lift, delete, add clip, move/delete a voice line, add music, edit a transition marker, split, reorder) all translate back into a valid scenes.v1, and the CLI end-to-end test renders the delivered MP4 through the recommended pipeline in 7 s on the 4-scene test fixture.
hero: guide/img/shotcut_timeline.png
repo: none (our own scripts in studio/tools)
---

## What it is

The join-and-finish layer thinks in scenes: `scenes.v1.json` (id, duration_s, transition into the next scene, plus
voice/beat/camera fields) and `clips.json` (path, in_s, dur_s for each scene). This layer lets a person see that
composition the way a video editor shows a timeline and change it by hand before anything is rendered:

| Script | In | Out |
|---|---|---|
| `tools/editor_export.py` | scenes.v1 + clips.json (+ timeline.json, voice dir, music, sfx dir) or a sample `timeline.json` | `NAME.editor.json`, `NAME.mlt` (Shotcut project); launches Shotcut on the project |
| `tools/editor_import.py` | the edited `NAME.mlt` (or its `.editor.json` sidecar) | `NAME.scenes.v1.json`, `clips.json`, `composition.json`, `import.report.json`, optional `timeline.json` |
| `tools/render_composition.py` | `composition.json` | the recommended pipeline: plan, voice, join, sfx_cuts, mix, grade, captions, deliver |
| `tools/editor_bridge.py` | library: `editor_timeline.v1` model, MLT writer/reader, compose back | |
| `tools/mcp/shotcut_mcp.py` | MCP server (stdio JSON-RPC) that controls the Shotcut window: open, capture, click/drag/keys, save, close | registered as `shotcut` in the Cline MCP settings |

Shotcut is the editor (not an HTML mock): its project format is plain MLT XML (`.mlt`), open source (GPL-3.0), and
the timeline, playlist, markers and players are the real application. The portable build lives at
`D:/video-studio-out/tools/shotcut-26.11.15/Shotcut/` (zip sha256 `d704c12a...900b0d` matched the published
`sha256sums.txt`); `studio.env` points `SHOTCUT` and `MELT` at it.

![The transition reel open in Shotcut: Playlist (45 sources), the Project player, and the Timeline with the transition markers, the V2 overlay track and the V1 scene clips](guide/img/shotcut_timeline.png)

## How it works from first principles

**One neutral timeline in the middle.** Both directions meet in `editor_timeline.v1` (JSON): tracks, clips and
markers. Video-lab -> editor (`build_from_join_finish`) and editor -> video-lab (`compose_from_editor`) never read
each other's files; the Shotcut `.mlt` is just one serialisation of that timeline.

**Track layout.** V1 = picture, one clip per scene at its nominal start (`plan_timeline` starts: scene k occupies
`[c[k], c[k+1])`; the blend overlap is a render-time detail). V2 = overlay, empty, for assets. A1 = voice, one clip
per scene at `voice.start_s` (so a J cut `vo_lead_s` shows as a clip that starts before its scene). A2 = music bed.
A3 = sfx stems from `sfx_cuts.py`. Overlapping audio clips spill onto lanes `A3-2`, `A1-2`, ... because an MLT
playlist cannot overlap.

**Transitions are markers.** A scene's `transition` is the join into the next scene, so each boundary becomes a
Shotcut timeline marker (range = the real blend window, text = the rule):

    transition fade 0.6s
    transition whip 0.4s direction=right
    transition dip 0.5s color=#E9E2D4 anchor=center
    cut
    match cut
    outro fadeblack 1.0s

The text is read first on import (`parse_marker_text`), the marker width is the fallback length, and a boundary
whose nearest marker is missing becomes a `cut`. Markers live in the tractor property `shotcut:markers`, which
Shotcut's Markers panel edits directly (M). The 21 transition types and their parameters are the closed list of
`transitions.py`.

**The project is self-contained.** The original video-lab context (scene list, clips, voice/music/sfx paths) is
embedded compressed (zlib + base64 JSON) in the tractor property `shotcut:videolab_project`. The `shotcut:` prefix
matters: when Shotcut saves a project it writes back only `shotcut:*` tractor properties (measured: `shotcut:projectNote`,
`shotcut:markers` and a test `shotcut:videolab_ctx` survived; a `videolab:ctx` did not). Each clip's chain also
carries `videolab:scene_id`, `videolab:role` and `videolab:gain_db`, which survive Shotcut's save and let a moved or
reordered clip keep its scene identity (vo, beat, camera, palette ...). `editor_import.py` therefore works on a
project saved by real Shotcut, not only on the exported file.

**How edits map back.**

| In Shotcut | Imported as |
|---|---|
| trim a V1 clip | new `duration_s` and `clips.json` `dur_s`; the in point moves `in_s` |
| move a V1 clip | `in_s` changes; clips are re-planned in their new order (`scenes.reordered`) |
| delete a V1 clip | scene removed (a gap left behind is closed and reported in `gaps_closed_s`) |
| add a clip / drag from Playlist to V1 | new scene, id from the clip name, `in_s`/`dur_s` from the entry |
| still image on V1 | converted to a short H.264 clip under `OUT/clips/` (join.py reads video files) |
| split a clip (S) | two scenes sharing the source: `<id>` and `<id>_2`, second `in_s` advanced |
| edit a marker text | that boundary's transition (`type`, `length_s`, `direction`, `color`, `anchor`, ...) |
| delete a marker | that boundary becomes `cut` |
| move an A1 voice clip earlier | `vo_lead_s` grows (J cut) |
| move it past the scene end | `vo_trail_s` grows (L cut) |
| trim an A1 clip | voice `trims` in `composition.json` (sliced by `render_composition`) |
| start a voice clip after its scene | `voice.delays` (silence prepended, since `vo_lead_s >= 0` only) |
| delete an A1 clip | the line is left out of the mix (`voice.files` only has clips that exist) |
| add/drag a clip on A2 or A3 | music / sfx clip (`start_s`, `in_s`, `dur_s`, `gain_db`) passed to `mix.py` |
| clip on V2 (overlay) | kept in `composition.json` `overlays`, reported; the scene pipeline does not composite it |

**Then the recommended pipeline runs unchanged.** `tools/render_composition.py` is a thin runner over the existing
stage scripts: `validate_scenes.py` -> `plan_timeline.py` -> voice prep -> `join.py` -> `sfx_cuts.py` -> `mix.py`
(voice + ducked music + timed sfx clips + stems, -14 LUFS / -1 dBTP) -> `grade.py` (when a look file exists) ->
`captions.py` (when timing JSON exists) -> `deliver.py` (MP4, 720p copy, sheet, manifest, EDL).

## Step by step

### 1. Export the composition

```bash
python -I tools/editor_export.py --scenes D:/video-studio-out/join/reel.scenes.v1.json \
  --clips D:/video-studio-out/join/clips.json --timeline D:/video-studio-out/join/timeline.json \
  --voice-dir D:/video-studio-out/join/voice --sfx-dir D:/video-studio-out/join/sfx \
  --out D:/video-studio-out/join/editor --name transition_reel
python -I tools/editor_export.py --sample-timeline D:/video-studio-out/samples/work/s07/timeline.json \
  --out D:/video-studio-out/samples/editor --name s07
```

22 scenes, 65 clips, 22 markers, 61.60 s @ 30 fps, tracks V1, V2, A1, A2, A3, A3-2, in 4.6 s (a sample timeline
in 1.4 s). Shotcut opens on the project automatically; `--no-open` only writes the files.

### 2. Vet and edit in Shotcut

Open `NAME.mlt`. The Playlist panel lists every source file, V1 holds the scenes, A1/A2/A3 the audio, and the
Markers panel holds the transitions. Trim, reorder, delete, split, add assets, drag on the audio tracks, edit a
marker text; save the project.

### 3. Translate back

```bash
python -I tools/editor_import.py --project D:/video-studio-out/join/editor/transition_reel.mlt \
  --out D:/video-studio-out/join/editor/transition_reel_vl --plan --validate --save-edited
```

Typical output: `22 scenes (22 kept, 0 trimmed, 0 added, 0 removed), 0 transition(s) changed, 22 voice line(s),
21 audio clip(s), 61.60 s @ 30 fps` plus one line per real change. `import.report.json` has the full diff.

### 4. Render with the recommended pipeline

```bash
python -I tools/render_composition.py --composition D:/video-studio-out/join/editor/transition_reel_vl/composition.json \
  --out D:/video-studio-out/join/editor/transition_reel_vl/render --name transition_reel
```

or in one command: `python -I tools/editor_import.py --project edited.mlt --out DIR --plan --run`.

### 5. Or let the agent drive Shotcut (MCP)

`tools/mcp/shotcut_mcp.py` is a dependency-free MCP server (stdio, newline-delimited JSON-RPC 2.0) that controls the
real Shotcut window. It is registered as `shotcut` in `C:/Users/user/.cline/data/settings/cline_mcp_settings.json`
(command: the studio venv python, args `-I -B studio/tools/mcp/shotcut_mcp.py`), so `shotcut_*` tools appear in the
agent's tool list after the client reconnects. Tools:

| Tool | What it does |
|---|---|
| `shotcut_open(project)` | launch Shotcut on a `.mlt` (or focus the window if that project is already open) |
| `shotcut_windows()` / `shotcut_status()` | list Shotcut windows; active project path, profile, file size/mtime |
| `shotcut_capture(path, size, max_width)` | PNG of the Shotcut window back as an MCP image (optional temporary window size for a taller timeline) |
| `shotcut_activate()` | bring Shotcut to the foreground (ALT-key trick; works from a background process) |
| `shotcut_click(x, y)` / `shotcut_drag(...)` | real pointer input at capture-pixel coordinates |
| `shotcut_keys(keys)` | key chords: `ctrl+s`, `space`, `s` (split), `m` (marker), `ctrl+z` |
| `shotcut_save()` | Ctrl+S and report whether the project file changed (mtime, bytes) |
| `shotcut_close(force)` | WM_CLOSE, wait for exit, optionally kill leftovers |

The process sets per-monitor DPI awareness first, so `GetWindowRect`, the captured bitmap and `SetCursorPos` share one
pixel space. The real-reel proof used it end to end: `shotcut_open` on `transition_reel.mlt`, `shotcut_save` (Shotcut
rewrote the project: 79 KB -> 175 KB in its own format, markers and `shotcut:videolab_project` intact), `shotcut_close`,
then `editor_import.py` on the Shotcut-saved file: 22 scenes kept, 0 trimmed, 0 transition changes, 22 voice lines,
21 audio clips, validate 0 errors.

## Tests

`python -I tests/test_editor_bridge.py` runs 11 tests in 17 s on this laptop:

- the builder (track layout, J-cut position, marker windows, sfx lane spill, marker text for all 21 types);
- MLT write -> read -> compose identity on a 4-scene fixture, the sidecar-only path, and a test that the context lives
  in a `shotcut:*` tractor property (survives Shotcut's own save);
- XML surgery the way Shotcut saves edits (trim, lift with a 2 s gap, add clip, move voice, delete voice, add music,
  edit a marker), split, and reorder;
- `melt.exe` parses a generated project, renders 5 frames and keeps the `shotcut:markers` text through its own XML
  round trip;
- a CLI end-to-end run: export -> trim in the saved `.mlt` -> import -> plan/voice/join/sfx/mix/captions/deliver,
  asserting the delivered MP4 is 7.5 s and the mix is at target.

`python -I tests/test_shotcut_mcp.py` runs 4 tests in 0.3 s (handshake, tools/list, call shapes, title/key helpers);
with `SHOTCUT_MCP_GUI=1` it also opens a tiny project in Shotcut through the MCP, captures the window, saves it,
translates the Shotcut-saved file back and closes (5 s).

Measured on the real reel: export 4.6 s, round-trip import 0.4 s, `melt` renders 24 frames of the 1080p project
(in=312..335), and an untouched Shotcut save imports with 0 changes.

## What it does not do

- Shotcut plays the cut points and the audio only: the blended transition looks (xfade and the six numpy blends)
  are applied by `join.py` after import, so a whip or glitch is previewed in Shotcut as a hard cut with a marker.
- Clips on V2 (overlays) are recorded and reported, not composited by the scene pipeline; put new scenes on V1.
- Speed changes (`timewarp`) are reported in warnings and not translated.
- Captions are not put into the editor timeline; `captions.py` regenerates SRT/VTT/ASS after import.

## Common problems

- **Shotcut asks to convert a clip**: the exported chains set `shotcut:skipConvert=1`; if you add your own
  variable-frame-rate file, let it convert or make a constant-rate copy.
- **A transition was lost after moving clips**: markers are matched by time (within 1 s or half the shorter clip);
  move the marker with the cut or re-add its text.
- **A gap was reported closed**: a scene list is contiguous; a gap on V1 between two clips is removed on import
  and its length is in `gaps_closed_s`.
- **A voice line is out of step**: `vo_lead_s` is limited to 0..5 s; later starts become `voice.delays`.

## Licence

The scripts are ours. Shotcut and MLT are GPL-3.0, run as separate programs; nothing of them is linked or copied.
ffmpeg is GPL and run as a program. The MCP server uses only the Python standard library, ctypes and Pillow.

## Verdict

Use it to vet and edit a timeline by hand without giving up the scenes.v1 contract or the join-and-finish pipeline.
The round trip is exact when nothing is edited, every kind of edit the editor allows lands in a valid scene list,
and the delivery path is the unchanged recommended pipeline.

