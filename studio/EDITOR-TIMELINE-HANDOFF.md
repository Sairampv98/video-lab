# Handoff: editor timeline translation layer (video-lab / studio)

For an LLM working on other parts of the video-lab pipeline. This layer sits between the **join-and-finish composition**
(`scenes.v1.json` + `clips.json` + rendered scene clips + voice/music/sfx) and the **recommended render pipeline**
(`plan_timeline.py -> join.py -> sfx_cuts.py -> mix.py -> grade.py -> captions.py -> deliver.py`). It does not change
any of those tools; it lets a person (or agent) **see and edit the composition on a real open-source editor timeline**
(Shotcut), save it, and translate it back into a valid composition for the unchanged pipeline.

    scenes.v1.json + clips.json (+ voice/music/sfx)     [video-lab composition]
            | tools/editor_export.py
            v
    NAME.editor.json (editor_timeline.v1) + NAME.mlt (Shotcut 26.11 project) -- opens Shotcut automatically
            | user/agent edits + saves in Shotcut (or via tools/mcp/shotcut_mcp.py)
            v
    tools/editor_import.py  ->  NAME.scenes.v1.json + clips.json + composition.json + import.report.json (+ timeline.json)
            | tools/render_composition.py   (or editor_import.py --run)
            v
    validate_scenes -> plan_timeline -> voice prep -> join -> sfx_cuts -> mix -> grade -> captions -> deliver

There is **no HTML viewer**: Shotcut (GPL-3.0) is the timeline. FilmCraft was evaluated and not wired (see Limits).

## Repo: files added / changed

Paths are relative to `studio/` (worktree currently `C:\Users\user\.cline\worktrees\38507\video-lab\studio`,
normal checkout `C:\Users\user\work\video-lab\studio`).

| File | Role |
|---|---|
| `tools/editor_bridge.py` | Library. Neutral `editor_timeline.v1` model, composition -> timeline (`build_from_join_finish`, `build_from_sample_timeline`), Shotcut/MLT XML writer (`to_mlt`) and reader (`from_mlt`), compose back (`compose_from_editor`), marker text grammar, overlap lanes. |
| `tools/editor_export.py` | CLI: composition -> `NAME.editor.json` + `NAME.mlt`; launches Shotcut (`--no-open` to skip). |
| `tools/editor_import.py` | CLI: Shotcut-saved `.mlt` -> `NAME.scenes.v1.json`, `clips.json`, `composition.json`, `import.report.json`; `--plan`, `--validate`, `--save-edited`, `--run`. |
| `tools/render_composition.py` | CLI: runs the recommended pipeline from `composition.json` (stages: `validate,plan,voice,join,sfx,mix,grade,captions,deliver`). |
| `tools/mcp/shotcut_mcp.py` | MCP server (stdio, JSON-RPC 2.0) controlling the Shotcut window: `shotcut_open/windows/status/capture/activate/click/drag/keys/save/close`. |
| `tests/test_editor_bridge.py` | 11 tests (~17-20 s): builder, MLT round trip, context survival, XML surgery edits, split/reorder, sample timeline, real `melt.exe` parse+render, CLI end-to-end render. |
| `tests/test_shotcut_mcp.py` | 4 tests (~0.3 s) protocol/helpers; `SHOTCUT_MCP_GUI=1` adds a live Shotcut open->capture->save->import->close test. |
| `catalogue/editor-timeline/NOTES.md` (+ `guide/`) | Full guide, indexed in `guides/index.html`. |
| `ENV.md`, `METHODS.md`, `studio.env` | Tool docs; `SHOTCUT` and `MELT` point at Shotcut 26.11.15 portable. |

MCP registration (Cline settings, `C:\Users\user\.cline\data\settings\cline_mcp_settings.json`, backup `.bak-shotcut-mcp`):
server name `shotcut`, command = studio venv python, args `-I -B C:/Users/user/work/video-lab/studio/tools/mcp/shotcut_mcp.py`
(the canonical checkout, `main` since the merge on 2026-12-19); update the path if the repo moves. Tools appear after
the MCP client reconnects.

Shotcut install: portable zip v26.11.15 at `D:/video-studio-out/tools/shotcut-26.11.15/Shotcut/` (zip sha256 matched
the published `sha256sums.txt`); `shotcut.exe` + `melt.exe` (MLT 7.43.0).

## Data contracts other pipeline parts may need

### Inputs to `editor_export.py` (unchanged existing formats)
- `scenes.v1.json` (`schemas/scenes.v1.json`): `{format, episode, fps, scenes:[{id, duration_s, transition{type,length_s,...}, continues_into_next?, vo_lead_s?, vo_trail_s?, handles_s?, sfx_on_cut?, ...any passthrough fields}]}`.
  **Semantics:** a scene's `transition` is the join INTO the next scene; on the last scene it is the outro. `plan_timeline`
  puts the blend overlap on the incoming scene and clamps to 80% of the shorter clip.
- `clips.json`: `{scene_id: {path, in_s, dur_s, media_dur_s}}` (or numeric durations).
- Optional: `timeline.json` (plan_timeline output; if omitted, export re-plans in memory), `--voice-dir DIR` with
  `<scene id>.wav` (+ `.timing.json`), `--music FILE` (or `--music-dir` for sample mode), `--sfx-dir DIR` holding
  `sfx_events.json` + `sfx_*.wav` stems, `--look look.json`, `--captions`.
- Sample mode: `--sample-timeline D:/video-studio-out/samples/work/<sid>/timeline.json` (the `samples/run.py` timeline:
  `{sid, slug, fps, duration, frames, scenes[{id, offset, end, src_from, src_to, wav}], music[{cue,from,to}], sfx[{name,t,db}], events{}}`).
  Defaults: video `<timeline dir>/video.mp4`, music `$STUDIO_OUT/samples/audio/music/<cue>.wav`,
  sfx `$STUDIO_OUT/samples/audio/sfx/<name>.wav`, music_db -17, sfx_db -10.

### Outputs of `editor_export.py`
- `NAME.editor.json`: `editor_timeline.v1` `{format, name, fps, profile{width,height,...}, duration_f/s, tracks[V1,V2,A1,A2,A3(+ spill lanes like A3-2)], clips[], markers[], video_lab{...original context...}}`.
  Track roles: `V1=picture`, `V2=overlay` (empty, for assets), `A1=voice`, `A2=music`, `A3=sfx`. Clips carry
  `source{path,in_f,dur_f,media_f}`, `timeline{start_f,dur_f}`, `scene_id`, `role`, `label`, and for picture clips
  `fields` (all original scene fields except id/duration_s/transition) + `transition_out`. Overlapping audio clips spill
  onto lanes (`A3-2`, `A1-2`, ...) because an MLT playlist cannot overlap.
- `NAME.mlt`: Shotcut/MLT XML. `<chain>` per clip (`resource` absolute with `/`), `main_bin` (Playlist panel: one entry per
  distinct media file), `background` black, one `<playlist>` per track (V/A, `shotcut:name`, `hide`), tractor with
  `mix` + `qtblend` transitions, timeline markers (`shotcut:markers` nested properties), and the embedded context.
  Time values are clock strings `HH:MM:SS.mmm`. Frames are integers at project fps (`source.in_f`, `timeline.start_f`).

### Shotcut-specific properties (important when editing the .mlt or parsing it)
- Tractor: `shotcut:markers` (nested `<properties>`: text/start/end/color), `shotcut:projectNote`, `shotcut:videolab_project`
  (zlib+base64 JSON of the original context: scene list, clips, voice/music/sfx paths, original tracks+markers),
  `shotcut:scaleFactor`, `shotcut:trackHeight`.
- **Shotcut keeps only `shotcut:*` tractor properties when it saves** (measured: `shotcut:videolab_project` survived, a
  `videolab:*` tractor property was dropped). Chain-level `videolab:*` properties DO survive.
- Per clip `<chain>`: `shotcut:caption` (visible label), `shotcut:detail` (source path), `shotcut:skipConvert=1`,
  `videolab:clip_id`, `videolab:role`, `videolab:scene_id` (how moved/reordered/split clips keep scene identity),
  `videolab:gain_db`.
- Markers = transitions. Text grammar (read on import; a person can edit the text in Shotcut's Markers panel):
  `transition <type> [<n>s] [key=value ...]` (types = closed list in `tools/transitions.py`, 21 types),
  `cut`, `match cut`, `outro <type> <n>s ...`. Range markers span the real blend window; if seconds are omitted the
  marker width is the fallback length. No marker near a boundary → `cut`. Last scene's transition comes from the
  nearest `outro` marker (fallback: original outro).
- Shotcut previews blends as hard cuts + markers; the blended looks (xfade + numpy) are applied later by `join.py`.

### Outputs of `editor_import.py` (what the render side consumes)
- `NAME.scenes.v1.json`: rebuilt scene list (format `scenes.v1`), contiguous (gaps closed), original non-edited fields
  preserved on kept scenes, edits applied. Passes `tools/validate_scenes.py`.
- `clips.json`: `{scene_id: {path, in_s, dur_s, media_dur_s}}` for every scene.
- `composition.json` (`vl_composition.v1`):
  ```json
  {"format":"vl_composition.v1","name":"...","fps":30,"profile":{"width":1920,"height":1080},
   "duration_f":1848,"duration_s":61.6,"scenes_file":"NAME.scenes.v1.json","clips_file":"clips.json",
   "voice":{"files":{"<sid>":"D:/.../voice/<sid>.wav"},
            "trims":{"<sid>":{"in_s":0.0,"dur_s":2.3}},
            "delays":{"<sid>":0.0},
            "present":["<sid>"]},
   "music_clips":[{"track":"A2","role":"music","scene_id":null,"path":"...","start_s":0.0,"in_s":0.0,"dur_s":61.6,"gain_db":-20.0,"label":"..."}],
   "sfx_clips":[{"track":"A3","role":"sfx","path":"...","start_s":10.5,"in_s":10.5,"dur_s":0.8,"gain_db":-9.0,"label":"..."}],
   "overlays":[{"track":"V2","path":"...","start_s":0,"in_s":0,"dur_s":1,"label":"..."}],
   "music_db":-20.0,"sfx_db":-9.0,"look":null,"captions":null,
   "original":{...paths...},"source_project":"...","report":{...}}
  ```
- `import.report.json`: `scenes{kept,trimmed[{id,old_s,new_s}],added,removed,reordered}`,
  `transitions.changed[{from,to,old,new}]`, `voice{moved[{id,field,old,new}],removed,files}`, `audio_clips`,
  `overlays_ignored`, `gaps_closed_s`, `total_f/total_s`, `counts{...}`, `warnings[]`, `missing_clips[]`.
- `timeline.json` with `--plan` (normal plan_timeline output).

## How edits map back (Shotcut -> video-lab)

| In Shotcut | Imported as |
|---|---|
| trim a V1 clip | new `duration_s` + `clips.json` `dur_s`; the in point moves `in_s` |
| move a V1 clip | `in_s` from the entry; clips re-planned in new order (`scenes.reordered`) |
| delete a V1 clip | scene removed (gaps left behind are closed; reported in `gaps_closed_s`) |
| add a clip / drag from Playlist to V1 | new scene: id from clip label/filename slug (`bonus`), `in_s`/`dur_s` from the entry, transition `cut` |
| still image on V1 | converted to a short H.264 clip in `OUT/clips/<slug>.mp4` (join.py reads video files) |
| split a clip (S) | two scenes from the same source: `<id>` and `<id>_2`, second `in_s` advanced |
| edit a marker text | that boundary's transition (`type`, `length_s`, `direction`, `color`, `anchor`, `push`, `amount`, `seed`) |
| delete a marker | boundary becomes `cut` |
| move an A1 voice clip earlier | `vo_lead_s` grows (J cut); later past scene end grows `vo_trail_s` (L cut) |
| trim an A1 clip | `voice.trims[sid] = {in_s, dur_s}` (sliced at render time) |
| start a voice clip after its scene | `voice.delays[sid]` seconds of silence are prepended (since `vo_lead_s >= 0` only) |
| delete an A1 clip | line omitted from `voice.files` (mix skips it) |
| add/drag a clip on A2 or A3 | `music_clips` / `sfx_clips` entry (`start_s, in_s, dur_s, gain_db`) with the track's default gain |
| clip on V2 (overlay) | kept in `composition.json` `overlays`, reported; scene pipeline does NOT composite it |
| speed change (`timewarp`) | warning only, not translated |

Invariants: positions are integer frames at project fps; sub-frame differences are tolerated (e.g. `vo_lead_s 0.35` at
30 fps stays `0.35` when the frame count matches); scene ids follow `videolab:scene_id`, fallback to unused original
scene with the same source path, then slug; kept scenes keep all passthrough fields; `continues_into_next` is dropped
if the join is no longer a hard cut; last scene's transition is the outro; split scene `<id>_2` is new (gets `beat`
from label, no voice).

## Commands (from `studio/`, venv python = `C:\Users\user\work\video-lab\.venv\Scripts\python.exe`)

```bash
# 1. Export a join-and-finish composition and open it in Shotcut (--no-open only writes files)
python -I tools/editor_export.py --scenes D:/video-studio-out/join/reel.scenes.v1.json \
  --clips D:/video-studio-out/join/clips.json --timeline D:/video-studio-out/join/timeline.json \
  --voice-dir D:/video-studio-out/join/voice --sfx-dir D:/video-studio-out/join/sfx \
  --out D:/video-studio-out/join/editor --name transition_reel
# sample timeline (samples/run.py) instead of scenes.v1:
python -I tools/editor_export.py --sample-timeline D:/video-studio-out/samples/work/s07/timeline.json \
  --out D:/video-studio-out/samples/editor --name s07

# 2. Edit + save in Shotcut (or drive it with the shotcut MCP tools)

# 3. Translate the saved project back and optionally validate/plan/run the pipeline
python -I tools/editor_import.py --project D:/video-studio-out/join/editor/transition_reel.mlt \
  --out D:/video-studio-out/join/editor/transition_reel_vl --plan --validate --save-edited
python -I tools/editor_import.py --project edited.mlt --out DIR --plan --run \
  [--render-out DIR/render] [--stages plan,voice,join,sfx,mix,grade,captions,deliver] \
  [--size 1920x1080] [--no-720] [--crf 16]

# 4. Run the recommended pipeline alone from composition.json (each stage is the real studio tool, subprocess)
python -I tools/render_composition.py --composition DIR/composition.json --out DIR/render --name NAME \
  [--stages validate,plan,voice,join,sfx,mix,grade,captions,deliver] [--size WxH] [--no-720] [--crf 16]
```

What `render_composition.py` does per stage (all outputs under `--out`, logs in `render.report.json`):
- `validate`: `validate_scenes.py <scenes>`; `plan`: `plan_timeline.py scenes --clips clips.json --out timeline.json --fps`.
- `voice`: writes `work/voice/<sid>.wav` from `composition.voice.files` (copy, or ffmpeg trim from `trims`, or prepend
  silence from `delays`), copies `<sid>.timing.json`; if there are no voice files it passes a silent wav to mix.
- `join`: `join.py timeline.json --out joined.mkv --size WxH --workdir work/join`.
- `sfx`: `sfx_cuts.py timeline.json --out sfx` (stems used by mix via `--stems`).
- `mix`: `mix.py --timeline ... --voice-dir work/voice [--music path --music_db gain] [--sfx t:path@dB,... --sfx_db 0]
  [--stems ...] --out mix.wav --report mix.report.json`. A single music clip that starts at 0 and covers the timeline
  becomes `--music` (ducked/looped, gain = clip `gain_db`); all other music/sfx clips are sliced to
  `work/audio/clipNNN_*.wav` and passed as timed `--sfx` items with absolute gain.
- `grade`: only if `composition.look` exists (`grade.py joined.mkv look.json graded.mkv --lossless`); else joined is master.
- `captions`: only if `work/voice/*.timing.json` exists (`captions.py --timeline ... --timing-dir work/voice --out ...`).
- `deliver`: `deliver.py --video <graded|joined> --audio mix.wav --timeline timeline.json --out-dir ... --name NAME
  [--ass captions.ass] [--scenes ...] [--crf ...] [--no-720]` -> `NAME_1080p.mp4`, `NAME_720p.mp4`, `NAME_sheet.jpg`,
  `NAME.manifest.json`, `NAME.edl`, `NAME.timeline.json`.

## Tests

- `python -I tests/test_editor_bridge.py` — 11 tests, 17-20 s: builder (tracks, J-cut position, marker windows, sfx lane
  spill, marker grammar for all 21 types), MLT write->read->compose identity, sidecar fallback, `shotcut:*` context
  survival, XML surgery edits (trim, lift+gap, add clip, move/delete voice, add music, edit marker), split, reorder,
  sample timeline, real `melt.exe` parse + 5-frame render + marker round trip, CLI end-to-end render (delivered MP4 7.5 s,
  mix at target).
- `python -I tests/test_shotcut_mcp.py` — 4 tests, 0.3 s (handshake/tools/list/call shapes/helpers). With
  `SHOTCUT_MCP_GUI=1` one live test opens a tiny project in Shotcut through the MCP, captures the window, saves,
  translates the Shotcut-saved file back and closes (~5 s).
- Existing suites unchanged: `test_plan_timeline.py`, `test_scenes_and_handles.py`, `test_stages.py` all pass.

## Verification already run (evidence)

- Real reel (`D:/video-studio-out/join/`, 22 scenes, 61.60 s @ 30 fps, 65 clips, 22 markers): export 4.6 s; Shotcut
  26.11.15 opened it (Playlist 45 sources with captions, player, timeline V2 + V1 scenes + markers — guide hero image);
  through the MCP: `shotcut_open` -> `shotcut_save` (Shotcut rewrote the .mlt itself: 79 KB -> 175 KB) -> `shotcut_close`;
  `editor_import.py` on the Shotcut-saved file: `22 scenes (22 kept, 0 trimmed, 0 added, 0 removed), 0 transition(s)
  changed, 22 voice line(s), 21 audio clip(s), 61.60 s`, validate 0 errors; transitions and clip in/dur identical to the
  original; `import.report.json` counts all zero changes.
- `melt.exe` (MLT 7.43) parses the generated project and rendered 24 frames at 1080p with audio (in=312..335).
- Sample mode: s07 exported in 1.4 s, imported back to 1 scene (25.43 s), voice `delays {e01-04: 0.6}`, music 1, sfx 17.
- Artifacts on disk: `D:/video-studio-out/join/editor/transition_reel.{editor.json,mlt}`,
  `D:/video-studio-out/join/editor/shotcut_saved_vl/` (import result of the Shotcut-saved project),
  `D:/video-studio-out/samples/editor/s07.{editor.json,mlt}` + `s07_vl/`.

## Shotcut MCP server (`tools/mcp/shotcut_mcp.py`)

Registered as `shotcut` in `C:\Users\user\.cline\data\settings\cline_mcp_settings.json` (stdio, venv python
`-I -B studio/tools/mcp/shotcut_mcp.py`). The process sets per-monitor DPI awareness so capture pixels = click
coordinates. Tools: `shotcut_open(project)`, `shotcut_windows()`, `shotcut_status()` (title -> project path, profile,
file mtime/bytes), `shotcut_capture(path, size, max_width)` (PrintWindow PNG returned as MCP image; optional temporary
window size), `shotcut_activate()` (ALT-down + SetForegroundWindow + ALT-up, needed because a background process cannot
normally foreground a window), `shotcut_click(x, y)`, `shotcut_drag(x1, y1, x2, y2)`, `shotcut_keys("ctrl+s, space")`,
`shotcut_save()` (Ctrl+S + reports whether mtime changed), `shotcut_close(force)`. Uses ctypes Win32 + Pillow; no
third-party deps beyond the venv's Pillow/psutil.

## Limits / not done (keep in mind when extending)

- Shotcut shows cut points + audio only; blended transition looks (ffmpeg xfade + numpy tiers) are applied by `join.py`.
  So a `whip`/`glitch` previews in Shotcut as a hard cut with a transition marker.
- Clips on V2 (overlay) are recorded in `composition.json.overlays` and reported, not composited by the scene pipeline.
- Speed changes (`timewarp`) are reported in warnings, not translated.
- Shotcut filters/effects are ignored on import; captions are regenerated by `captions.py` from voice timing json.
- A scene list is contiguous: gaps on V1 are removed on import (reported in `gaps_closed_s`).
- Markers are matched to boundaries by time (nearest, tolerance max(1 s, half the shorter clip)); if clips move far,
  re-position the marker or edit its text.
- The MCP settings point at the canonical checkout (`C:/Users/user/work/video-lab/studio/tools/mcp/shotcut_mcp.py`);
  the bridge was developed in worktree 38507 and merged into `main` on 2026-12-19.
- FilmCraft (`getartcraft.com/apps/filmcraft`) was evaluated as a possible editor: MIT/Apache, pure Rust, `.fcproj`
  JSON (schema v19-v22, moving fast), built-in CLI/MCP, interchange (FCP7 XML/FCPXML/OTIO/EDL/AAF/OMF). Portable 0.21.1
  is unpacked at `D:/video-studio-out/tools/filmcraft-0.21.1/` (not wired). Decision: stay on Shotcut for now (mature,
  proven round trip on the reel, FFmpeg-backed codecs); revisit FilmCraft later via an adapter behind the same
  `editor_timeline.v1` core if wanted.

## Python API quick reference (`tools/editor_bridge.py`)

```python
import editor_bridge as B
# constants: FORMAT='editor_timeline.v1', CONTEXT_FORMAT='vl_context.v1', COMPOSITION_FORMAT='vl_composition.v1',
#            TRACK_LAYOUT=[('V1','video','picture'),('V2','video','overlay'),('A1','audio','voice'),('A2','audio','music'),('A3','audio','sfx')]
ed = B.build_from_join_finish(name='reel', scenes_doc=doc, clips=clips, timeline=tl, fps=30,
                              voice_dir='.../voice', music=None, sfx_dir='.../sfx',
                              look=None, captions=None, width=1920, height=1080, music_db=-20.0, sfx_db=-9.0)
ed = B.build_from_sample_timeline(name='s07', tl=tl_json, video_path='.../video.mp4',
                                  voice_over_dir=..., music_dir=..., sfx_dir=..., music_db=-17.0, sfx_db=-10.0)
xml = B.to_mlt(ed)                     # Shotcut/MLT XML (str)
parsed = B.from_mlt(xml, base_dir=None) # -> tracks/clips/markers/context parsed from a saved .mlt
res = B.compose_from_editor(parsed)     # -> {'scenes_doc','clips','composition','report'} (uses embedded context or explicit context=)
```
Marker helpers: `B.transition_marker_text('transition', tr)`, `B.parse_marker_text(text)`,
`B.transition_from_marker(marker, fps)`. Time helpers: `B.time_clock(frames, fps)`, `B.parse_time(text, fps)`.

Related docs: `catalogue/editor-timeline/NOTES.md` (full guide, value proposition, edit mapping, common problems),
`ENV.md` "Editor timeline tools" + Shotcut install, `METHODS.md` "Editor timeline (2026-12-19)" section.




