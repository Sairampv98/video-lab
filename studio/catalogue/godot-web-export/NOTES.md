---
title: Export a small Godot 4.8 game for the web, test it from JavaScript, and measure it
summary: The round-3 test game (guess the number, from scene e01-06) exported with the official, hash-checked 4.8 web templates - Compatibility renderer, no threads, no PWA, no CDN - with window.__game test hooks, then measured in desktop Chrome and under 4x and 6x CPU throttling with a phone viewport. The numbers feed the D-96 and D-97 proposals.
tool: Godot 4.8 web export (web_nothreads templates), JavaScriptBridge, Chrome + puppeteer-core, tools/serve_static.mjs
group: Delivery (web games)
licence: Godot and its templates MIT; the game, hooks and measuring scripts are ours
verdict: Works, with a cost. The export, the test hooks and the cleanup all pass, but the engine is 6.8 MB with brotli and a cold start takes about 10.5 s on desktop (under 1 s warm); a phone estimate is 13 to 23 s.
hero: guide/img/game_annotated.png
repo: https://github.com/godotengine/godot
---

## What it is

A minimal but real 3D web game in the studio's style, used to measure what a Godot web build costs before the
owner sets budgets: the sculta desk and dictionary, a number line of 100 cells, a pin for the guess, and the dead
half of the range turning grey and dropping as the player closes in. It stays in the studio and does not ship.

## How it works from first principles

A Godot web export is three things a browser downloads: the engine compiled to WebAssembly (`index.wasm`, the same
for every game made with that template), a small JavaScript loader (`index.js`) and the game's own data (`index.pck`).
The browser compiles the WebAssembly, starts the engine, creates a WebGL 2 context (the **Compatibility** renderer is
the one that runs in browsers and on phones) and loads the scene. **No threads** means the build does not need
SharedArrayBuffer, so it works on any static host without special cross-origin headers. **No PWA** means no service
worker that caches files behind the player's back. **No CDN**: every file comes from our own server.

`JavaScriptBridge` lets the game publish a small JavaScript object, `window.__game`, so a test script (or a person
in the browser console) can read the state and play: `state()`, `start(secret)`, `guess(n)`, `quit()`. The game
removes the object when it exits.

## Install

1. Download `Godot_v4.8-stable_export_templates.tpz` and `SHA512-SUMS.txt` from the official 4.8 release. Compare:
   SHA-512 `1a9f118018565249d83751c9278940b08c1c00bf5c02951a55741a122cefed497fe7178832ec3818b3887f7adab03b0e4f07b0526080325292d2a08679f7e307`
   matched the official list.
2. Take `web_nothreads_release.zip` and `web_nothreads_debug.zip` out of the .tpz (it is a zip) into
   `D:/video-studio-out/round3/tools/godot-web-templates/`, and point the export preset at them
   (`custom_template/release`, `custom_template/debug`). Nothing is installed into the user's Godot folder.

## Steps

### 1. The project settings that matter

`round3/game-guess/project.godot`: `renderer/rendering_method="gl_compatibility"` (and `.mobile`), stretch mode
`canvas_items` with aspect `expand` on a square 720x720 base (so the interface keeps its size in landscape and in
portrait), touch emulates mouse, the Inter font (OFL), boot splash off.

`export_presets.cfg`: `variant/thread_support=false`, `progressive_web_app/enabled=false`,
`variant/extensions_support=false`, the two custom templates, export path `D:/video-studio-out/round3/export/guess-web/`.

### 2. The test hooks

```gdscript
JavaScriptBridge.eval("""window.__game = { _cb: {}, _out: 'null', ready: false,
    state() { this._cb.state(); return JSON.parse(this._out); },
    start(secret) { this._cb.start(secret === undefined ? -1 : secret); return JSON.parse(this._out); },
    guess(n) { this._cb.guess(n); return JSON.parse(this._out); },
    quit() { this._cb.quit(); return true; } };""", true)
var cb: JavaScriptObject = JavaScriptBridge.get_interface("__game")._cb
_js["guess"] = JavaScriptBridge.create_callback(_cb_guess)   # keep a reference, or the callback is freed
cb.guess = _js["guess"]
```

A Godot callback cannot return a value to JavaScript reliably, so each callback writes its answer as JSON into
`__game._out` and the JavaScript wrapper returns it. On `_exit_tree` the game runs `delete window.__game`.

### 3. Export

```bash
"$GODOT" --headless --path round3/game-guess --export-release "Web" D:/video-studio-out/round3/export/guess-web/index.html
```

### 4. Serve it and play

```bash
node tools/serve_static.mjs D:/video-studio-out/round3/export/guess-web --port 8770 --compress br
# open http://127.0.0.1:8770/  (the server listens on 127.0.0.1 only)
```

![The game in desktop Chrome after two guesses](guide/img/game_annotated.png)

### 5. Measure

```bash
node round3/game-guess/measure_web.mjs --runs 3            # writes D:/video-studio-out/round3/export/web-measure.json
node round3/game-guess/measure_web.mjs --breakdown         # where the cold start goes
```

The script compresses every file (gzip -9, brotli 11), serves the build three ways (plain, gzip, brotli) with
compressed copies prepared in advance, and for each: three cold starts (new browser profile) and three warm starts
(reload in the same browser). "Ready" is the moment the game has drawn its first frames. Then it plays a full game
through the hooks, quits, and checks the hooks are gone. Phone **estimates** use Chrome DevTools CPU throttling (4x
and 6x) with a Pixel-7-size viewport, and once more with a 4G-like network (10 Mbit/s, 40 ms). No real phone was
available.

![What the measurement prints](guide/img/term_measure.png)

## Measured here

| What | Measured |
|---|---|
| Engine `index.wasm` | 32.0 MB raw, 9.6 MB gzip, 6.8 MB brotli |
| Game `index.pck` (scene, scripts, sculta desk, Inter fonts) | 337,548 bytes raw, 333,825 brotli (already compressed inside) |
| Transfer on a cold start | 32.7 MB plain, 10.1 MB gzip, 7.2 MB brotli |
| Desktop cold start (median of 3, new profile) | 11.05 s plain, 10.36 s gzip, 10.58 s brotli |
| Desktop warm start (median of 3, reload) | 0.99 s, 0.97 s, 0.96 s |
| Where a cold start goes | WebAssembly ready at about 0.6 s, the WebGL renderer at about 3.5 s, first frames at about 9.4 s: shader and renderer setup, not the download |
| WebAssembly memory | 55.4 MB at start (desktop), 66.5 MB with the phone viewport; JS heap 11 to 13 MB |
| Phone estimate, 4x CPU | cold 13.4 s; frames mean 14.3 ms, p95 16.7 ms, max 391 ms |
| Phone estimate, 6x CPU | cold 17.3 s; frames mean 27.1 ms, p95 33.4 ms, max 549 ms |
| Phone estimate, 6x CPU and 4G | cold 23.4 s; p95 41.5 ms |
| Hooks | a full game in 6 guesses through `window.__game`; hooks gone after quit |
| The measurement itself | 331 s, peak 1.14 GB RAM |

## What went wrong

* Puppeteer's request interception turns Chrome's HTTP cache off, so "warm" starts were not warm. Non-local hosts
  are blocked with `--host-resolver-rules` instead.
* Compressing the 32 MB engine with brotli on every request made the first load measure the server, not the
  browser. `serve_static.mjs` now keeps compressed copies in memory (like precompressed `.br` files on a real host).
* First layout: the camera cropped the ends of the number line, the dead cells sank into the desk, and the buttons
  fell off the bottom edge. Fixed with a wider camera, squashed grey cells and a full-screen margin layout; portrait
  phones needed a square base size so the controls are not tiny.

## Licence

Godot engine and templates: MIT. A shipped game must include Godot's licence text (and the third-party notices in
its COPYRIGHT file). Inter font: SIL OFL 1.1. The game is ours and does not ship.

## Verdict

The pipeline is sound: hash-checked templates, Compatibility renderer, no threads, no PWA, no CDN, JavaScript test
hooks that play a whole game and remove themselves, and a cleanup that leaves nothing behind. Size and start time are
the price. The engine alone is 6.8 MB with brotli for a game whose own data is 0.33 MB, and a cold start spends most
of its 10 s setting up shaders and the renderer, so a faster server would not help much. A warm start (files cached)
is under 1 s. On phones the CPU-throttled estimates suggest 13 to 23 s to start and frames that hold 30 fps only at 4x
slowdown, which is why the D-97 proposal gives phones a Canvas 2D variant. A real phone was not tested.
