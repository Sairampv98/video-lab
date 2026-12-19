# round6: evidence bundle for `../ROUND6-TOOLS-TEST.md`

A committed copy of the small round-6 files from `D:/video-studio-out/round6/` (2026-12-19), so the record travels
with the code. The writeup is `../ROUND6-TOOLS-TEST.md`; the full renders, audio, logs and the third-party
`lottie.min.js` stay on D:.

| Folder | What it holds |
|---|---|
| `proofs/` | the 20 proof screenshots: Shotcut, Effectcraft (auto/manual/GUI/Lottie), VectorCraft and AniCraft GUIs, browser before/after (card + anim frames 0/15/29) |
| `shotcut/` | exported `char_reel.editor.json` + `char_reel.mlt`; the automated XML-surgery edit (`automated_edit.py`, `automated_edit.result.json`, `auto_edit.mlt`); the Shotcut-saved manual project (`manual/char_reel.mlt`, 84,496 B); both `editor_import.py` results (`auto_vl/`, `manual_vl/`: scenes, clips, composition, timeline, `import.report.json`) |
| `effectcraft/` | `auto.ecproj`, `manual.ecproj`, `lottie.ecproj` with the `--commands` JSON files, `lottie_render.py`, `gui_proof.py` |
| `anim/` | the round-6 vector assets: `card/` (VectorCraft static, 7 anchors) and `title_anim/` (AniCraft motion tween -> `art.lottie.json`), `browser_before.json`, `browser_after.json`, `tween_auto.json` |
| `browser/` | `page_card.html`, `page_anim.html`, `run_browser.cjs`, `kit/vector.js` (headless Chrome + lottie-web measurement) |
| `gui_key_edit.py` | the keyboard nudge (Ctrl+A, Right x5, Ctrl+S) through the real VectorCraft / AniCraft windows |

Not copied here: the media renders (`manual_vl/render/*.mkv|mp4|wav`, `graded.mkv` 1.0 GB), logs, and
`browser/lottie.min.js` (lottie-web; copy it next to `page_*.html` in `D:/video-studio-out/round6/browser/` before
re-running `run_browser.cjs`).
