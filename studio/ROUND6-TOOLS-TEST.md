# ROUND 6: the separate tools, tested both ways — Shotcut, Effectcraft, AniCraft, browser plugins

Date: 19 Dec 2026. Everything under `D:/video-studio-out/round6/`; proof screenshots in `round6/proofs/`.
Subject: the character reel from round 5 (`D:/video-studio-out/round5/char_reel/`, 60 s, 10 scenes) plus a fresh
vector asset pair for the animation/browser test. Each tool was exercised with **automated edits** (scripts, CLI
commands, XML surgery) and **simulated manual edits** (real GUI keyboard/mouse input via `gui.py` or the Shotcut MCP
server, screenshots saved as proof), then re-rendered.

## 1. Shotcut editor bridge (`editor_timeline.v1`, worktree 38507 tools)

Automated:
- Bridge suites (run in `worktree 38507/video-lab/studio`): `tests/test_editor_bridge.py` **11/11 OK (19.6 s)**,
  `tests/test_shotcut_mcp.py` **4/4 OK (0.3 s, 1 GUI case skipped)**.
- Export the character reel: `editor_export.py … --out round6/shotcut --name char_reel --no-open` →
  `char_reel.editor.json` (25,666 B) + `char_reel.mlt` (42,410 B): **10 clips on V1, 10 transition markers, 30 clips
  total, 60.00 s @ 30 fps**.
- Automated edit (`round6/shotcut/automated_edit.py`, XML surgery like the bridge tests): trim clip #2
  (`c03_girl_orbit` 180→150 f), split clip #4 (`c05_monkey_orbit` into two 90-frame halves), delete clip #6
  (`c07_girl_close`), rewrite the whip marker to `transition dissolve 0.6s` → `editor_import.py --plan --validate
  --save-edited`: `kept 9, trimmed [c03 6.0→5.0 s, c05 6.0→3.0 s], added [c05_monkey_orbit_2], removed
  [c07_girl_close], total 53.0 s`, validate 0 errors; `transitions_changed 4`, 6 voice-delay warnings (see §4).

Simulated manual edit in the real Shotcut window (MCP `shotcut_*` tools, copy `round6/shotcut/manual/char_reel.mlt`):
- `shotcut_open` → window `char_reel.mlt - 1920x1080 30.00fps 2ch - Shotcut`; proofs `shotcut_01_opened.png`,
  `shotcut_02_full.png`.
- **First attempt failed** (import: kept 10, 0 changes): guessed keys (`0`, `Ctrl+T`+digits, `Up`×8/`Down`,
  `Ctrl+Space`, `S`) changed nothing; only Shotcut's re-save happened (42,410 → 84,567 B).
  Proofs `shotcut_03_selected.png`, `shotcut_04_split.png`.
- **Second attempt worked** with official shortcuts: at frame 0 `Ctrl+Space` (select clip under playhead) then `X`
  (ripple delete) — title gained `*` (proof `shotcut_05_manual_edit.png`); `Ctrl+S` saved (84,496 B, new mtime);
  `shotcut_close`.
- `editor_import.py` on the Shotcut-saved file: `kept 9, removed [c01_girl_front], total 54.0 s`, 9 scenes / 8 blends
  @ 30 fps, validate **0 errors**; `transitions_changed 8`, 9 `voice.delays` (shifted boundaries). Re-render: §5.

## 2. Effectcraft 0.26.0 (AE-like polish; installed + pinned this round)

- `effectcraft-0.26.0-windows-x64-portable.zip` (105,762,067 B), sha256 `f644a1b6…5bea20d` **matched the release
  SHA256SUMS.txt**; unzipped to `D:/video-studio-out/tools/effectcraft-0.26.0/…`; pinned (`check_pins.py --update`:
  **22 tools, PIN OK**).
- **Automated build** (`round6/effectcraft/auto_commands.json`, `effectcraft-cli --empty run --commands … --save-as
  auto.ecproj`): `comp.new char_polish` 1920×1080 @30, 6 s; `file.import` the Godot clip
  `girl_front_pretty_forward_plus_beauty.mp4` into the comp; `layer.newText "One studio, one minute"` (`Title`,
  Segoe UI Bold 110, `#ffffff`, [170, 930]); `effect.apply Glow` (`ec.stylize.glow`). Saved `auto.ecproj` 63,664 B;
  `render-frame --time 1.0` → **1920×1080 in 270.2 ms** → `proofs/effectcraft_auto.png`.
- **Simulated manual edits** (`manual_commands.json`): `prop.set text/sourceText` → "One studio, one minute —
  polished"; `transform/position` [170,930]→[260,880]; Glow `intensity 1.0→2.4`, `radius 10→26`, `threshold 60→45`;
  new layer `Sub` "polished in Effectcraft 0.26.0" (46 px, `#f97316`, [260,1010]) → `manual.ecproj`, rendered in
  249.8 ms. Frame diff auto vs manual: **95,016 of 2,073,600 px differ** (max 248) → `proofs/effectcraft_manual.png`.
- **GUI proof**: `effectcraft.exe manual.ecproj` → window `EffectCraft - …manual.ecproj` → `proofs/effectcraft_gui.png`.
- **Cross-tool**: `file.importLottie {path: round5/vector_bridge/demo_tween/art.lottie.json}` → comp `art.lottie`
  (1920×1080, 1 s, 30 fps, Shape layer `coin`); render frames 0.1 s vs 0.85 s: lit-pixel centroid x **85.1 → 426.5**
  → the AniCraft tween plays in Effectcraft (`proofs/effectcraft_lottie_0_1.png`, `_0_85.png`).

## 3. AniCraft animation + browser plugins (round-6 assets)

`round6/anim/`: `card` (VectorCraft static, 7 anchors) and `title_anim` (AniCraft motion tween: `badge` 200×200 rect,
x 40→1500, rotation 0→180°, 30 frames / 1.0 s) created with `vector_bridge.py new/sync/check`.
Automated build + browser "before" (`round6/browser/run_browser.cjs`: headless Chrome + lottie-web + `kit/vector.js`):
- card page: 7 anchors, `coinCx 1300`, `coinFill #f97316`, `book` found, 9 SVG children → `browser_before_card.png`;
- anim page: duration 1.0, 30 frames; bbox x at 0/15/29 = **−60 / 690 / 1400** (centre 40 → 1500) →
  `browser_before_anim_f{0,15,29}.png`; metrics in `anim/browser_before.json`.

Simulated manual edits through the real GUIs (launchers `open_in_vectorcraft.cmd` / `open_in_anicraft.cmd`; keyboard
Ctrl+A, Right×5, Ctrl+S; proofs `gui_round6_vectorcraft.png`, `gui_round6_anicraft.png`):
- masters changed: `master.vectorcraft` 17685a…→8441db…, `master.anicraft` 7ad94d…→e536c2…;
- `sync`: card `changed ['arrow','bg','coin','cover','title']`; title_anim structural diff empty (AniCraft anchors
  are structural — the geometry change lives in the Lottie);
- browser "after": card `coinCx 1300 → 1305` (screenshot diff 6,451 px); anim bbox x **−60→−41 (f0), 690→699 (f15),
  1400→1400 (f29)** — start key nudged, end key untouched (px diffs 1,220 / 1,652 / 0)
  → `proofs/browser_after_*.png`, `anim/browser_after.json`.

## 4. Problems met and fixed in this round

| Problem | Fix / outcome |
|---|---|
| Shotcut blind-keyboard edit #1 changed nothing (import 0 changes) | switched to documented shortcuts: `Ctrl+Space` (select clip under playhead) + `X` (ripple delete) + save — worked (title `*` → saved 84,496 B) |
| `shotcut_save` returned `saved_changed:false` | race: it checked mtime before Shotcut finished writing; `shotcut_status` a second later showed the new mtime/size and the title without `*` |
| Moving cuts made transitions re-match (8 manual, 4 automated) and voice lines get `delays` | documented bridge behaviour (markers match boundaries by time; negative `vo_lead_s` becomes prepended silence); `import.report.json` lists every change — move markers with clips to keep a transition |
| Effectcraft `file.import` of `art.lottie.json` failed: "data files can't be layers…" | use the dedicated **`file.importLottie {path}`** command (creates a comp from the Lottie; verified with the AniCraft tween) |
| PowerShell `effectcraft-cli exec id '{"k":"v"}'` → "params are not valid JSON" | PowerShell strips inner quotes; all round-6 scripts use `--commands FILE` JSON instead |
| Effectcraft CLI writes progress to stderr; PowerShell marks the call as failed (exit 1 noise) while the render succeeds | calls run through Python `subprocess` (`lottie_render.py`); rc 0, outputs correct |

## Proofs (`D:/video-studio-out/round6/proofs/`)

Shotcut: `shotcut_01_opened.png`, `shotcut_02_full.png`, `shotcut_03_selected.png`, `shotcut_04_split.png`,
`shotcut_05_manual_edit.png`. Effectcraft: `effectcraft_auto.png`, `effectcraft_manual.png`, `effectcraft_gui.png`,
`effectcraft_lottie_0_1.png`, `effectcraft_lottie_0_85.png`. GUIs: `gui_round6_vectorcraft.png`,
`gui_round6_anicraft.png`. Browser (before/after): `browser_{before,after}_card.png`,
`browser_{before,after}_anim_f{0,15,29}.png`. Reports/data: `import.report.json` (auto_vl, manual_vl),
`automated_edit.result.json`, `anim/browser_{before,after}.json`, `effectcraft/{auto,manual,lottie}.ecproj`.

A copy of these proofs and of the small round-6 project/report files is committed under `studio/round6/` (same
layout, without media renders, logs or the third-party `lottie.min.js`); the full outputs stay in
`D:/video-studio-out/round6/`.

## 5. Re-render of the manually edited Shotcut composition (`render_composition.py`)

`python -I tools/render_composition.py --composition manual_vl/composition.json --out manual_vl/render --name
char_reel_manual` (run from worktree 38507, detached, 851.1 s total, every stage exit 0):

| stage | wall | result |
|---|---|---|
| validate | 0.1 s | 0 errors (8 handle warnings) |
| plan | 0.2 s | 9 scenes, 8 blends, **54.00 s @ 30 fps** (1620 frames) |
| voice | 0.8 s | 9 voice files (c01 removed; c02…c10 with delays for shifted boundaries) |
| join | 36.2 s | 1503 solo frames lossless + 117 blended (joined.mkv 193 MB) |
| sfx | 0.4 s | 9 sounds on 8 cuts |
| mix | 10.1 s | **−14.0 LUFS, −1.0 dBTP, ok** (2 loudnorm passes) |
| grade | 728.4 s | 1620 frames, 0.449 s/frame (graded.mkv, lossless) |
| captions | 0.2 s | 15 cues, 5 chapters (regenerated from the remaining 9 voice timings) |
| deliver | 74.7 s | `char_reel_manual_1080p.mp4` **54.0 s, 65.0 MB**, `_720p.mp4` 14.9 MB, sheet, manifest, EDL |

ffprobe of the delivered file: duration **54.000 s**, video 1920×1080, audio stream present. So the round trip
held end to end: exported Shotcut project → real GUI edit (ripple delete of the first scene) → Shotcut save →
`editor_import.py` → valid scene list → recommended pipeline re-render → delivered MP4 with the edit applied and
the original timing removed (60 s → 54 s).

## Verdict

| Tool | Automated test | Simulated manual test | Rendered proof |
|---|---|---|---|
| Shotcut bridge | 11/11 + 4/4 suite; export char_reel; XML-surgery edit (trim/split/delete/marker) → import report exact | real Shotcut window via MCP: Ctrl+Space + X ripple delete → saved → import `removed [c01_girl_front]`, 54 s | `manual_vl/render/char_reel_manual_1080p.mp4` (54 s, mix ok) |
| Effectcraft 0.26.0 | CLI `run --commands` builds comp + clip + text + Glow; render frame 270 ms; `importLottie` plays AniCraft tween | `prop.set` edits (text, position, glow×3) + new subtitle layer; frame diff 95,016 px; GUI window proof | `effectcraft_auto.png`, `effectcraft_manual.png`, `effectcraft_gui.png`, `effectcraft_lottie_*.png` |
| AniCraft + browser | `vector_bridge new/sync/check`, tween → Lottie → lottie-web bbox −60/690/1400 | GUI launcher Ctrl+A/Right×5/Ctrl+S → sync → browser bbox −41/699/1400 | `browser_{before,after}_anim_f*.png` |
| VectorCraft + browser | static asset 7 anchors → browser `coinCx 1300` | GUI nudge → sync `changed [...]` → browser `coinCx 1305` | `browser_{before,after}_card.png`, `gui_round6_vectorcraft.png` |

All four surfaces are scriptable enough to sit behind the pipeline's pivot/bridge pattern; the manual-edit paths
are proven with real window input and screenshots. Remaining known limits: Shotcut previews blends as cuts+markers
and matches markers by time (moving clips far re-assigns transitions unless markers move too); Effectcraft has no
reverse translator to video-lab (its still-frame polish is CLI/GUI-driven, and a video `render` was not exercised);
AniCraft anchor diffs are structural (geometry changes appear only in the Lottie).

