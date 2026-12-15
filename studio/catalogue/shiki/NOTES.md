---
title: Morph linear search into binary search with Shiki magic-move
summary: Python code that changes from a for loop into the binary search loop, tokens sliding to their new places.
tool: Shiki + shiki-magic-move 4.6.1 / 1.4.0
group: Code on screen
licence: MIT (Anthony Fu and contributors)
verdict: Editor-exact colours; smooth code edits. Weak spot: layout is ours (monospace grid); long lines need a smaller size.
hero: guide/img/still_annotated.png
clip: shiki.mp4
repo: https://github.com/shikijs/shiki-magic-move
---

## What it is

Shiki colours code with the same TextMate grammars and themes as VS Code. shiki-magic-move matches the tokens of two versions of a file so the kept ones can move instead of being retyped.

## How it works from first principles

1. **Frame clock.** The page exposes `window.studio = {duration, fps, seek(t)}`. `tools/capture.mjs` calls `seek(n / fps)` for every frame `n`, grabs the pixels and pipes them to ffmpeg, so the clip never depends on how fast the browser is.
2. Shiki splits the code into tokens with a grammar and gives each token its theme colour.
3. `syncTokenKeys(from, to)` diffs the two texts and gives matching tokens the same key.
4. Our seek(t) places every token by its column times the character width: kept tokens slide from old to new position, removed ones fade out, new ones fade in. The package's own renderer uses CSS transitions (wall clock), so it is not used.

## Install

```bash
# source read in node_modules/ (or the skill folder) before use; no clone needed
npm install --ignore-scripts shiki shiki-magic-move
```

Installs never run package scripts (`--ignore-scripts`). Chrome is the installed one, driven by puppeteer-core.

## Steps

### 1. Read the code

The parts used were read first: the animation core and anything that touches the clock or the network.

### 2. Write the scene

`catalogue/shiki/scene.src.js` builds the scene and exposes `window.studio.seek(t)`: `def find(words, target)` with a for loop becomes the lo/hi/while version; the word "halving" lights up.

### 3. Render

```bash
python -I tools/make_browser_asset.py shiki --stills 1.0,5.5
```

It bundles the page with esbuild if needed, renders the clip, records time and peak RAM, renders again with the
GPU fully off (SwiftShader) when that comparison is useful, and saves stills.

![The real render transcript](guide/img/term_render.png)

## Result

An 8 s code morph in the Vitesse Light theme with JetBrains Mono, ligatures off.

![Kept tokens slide - new ones fade in](guide/img/still_annotated.png)

![Nine frames across the clip](guide/img/sheet.jpg)

## Measured here

<!-- timings: shiki-nogpu -->
| Run | Frames | Wall time | Seconds per frame | Peak RAM (process tree) | Lowest free RAM |
|---|---|---|---|---|---|
| shiki-nogpu | 240 | 13.8 s | 0.058 | 1021 MB | 3.87 GB |
<!-- /timings -->

## What went wrong

- The first render spread tokens apart: the character width was measured before JetBrains Mono had loaded. `document.fonts.load()` before measuring fixed it.
- Ligatures turned `<=` into one glyph; they are off so beginners see the two characters they type.

## Licence

MIT (Anthony Fu and contributors). Our scene files are ours; fonts are OFL.

## Verdict

- Strengths: editor-exact colours; smooth code edits.
- Weaknesses: layout is ours (monospace grid); long lines need a smaller size.
- Scene types: code reveals, refactors, before and after.
- Stage inputs and outputs: in `catalogue/shiki/scene.src.js` (+ `scene.html`); out the MP4 in `$STUDIO_OUT/shiki/` and
  `catalogue/shiki/shiki.mp4`, stills in `guide/raw/`, timings in `catalogue/timings.jsonl`.
