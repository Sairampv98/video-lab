// capture.mjs — turn any web page that can "seek" into a video, frame by frame.
//
// First principle: a browser animation normally runs on the wall clock (requestAnimationFrame
// fires about 60 times a second and each library reads performance.now()). A video needs the
// opposite: for frame n we *set* the time to n / fps, draw, grab the pixels, and only then move on.
// If drawing a frame takes 3 s, the video still plays smoothly, because time is ours, not the clock's.
//
// Page contract (see tools/README.md):
//   window.studio = { duration, fps?, seek(t) -> void|Promise, canvas? }
//   window.studioReady = Promise that resolves true (or a string error)
//
// Usage:
//   node tools/capture.mjs --page catalogue/x/scene.html --out <STUDIO_OUT>/x/x.mp4
//        [--fps 30] [--dur 6] [--res 1920x1080] [--from 0] [--to 180] [--cpu|--gpu]
//        [--grab screenshot|canvas] [--sheet sheet.jpg] [--still 2.5:poster.png] [--audio a.wav]
//        [--crf 18] [--x264threads 4] [--query "a=1&b=2"]
//        [--out-root DIR]  the folder served at /out/ (default STUDIO_OUT)
//        [--png-dir DIR]  lossless RGBA PNG frames with a transparent background (for compositing); skips frames already on disk
//        [--probes p.json]  where the page's probe points are on every frame from --from to --to (tools/film.py motion reads it):
//                           the page gives window.studio.probes(t) -> {name: [x, y] or [x, y, z]}, and may give
//                           studio.still = {name: [[t0, t1], ...]} (times a point must not move) and studio.loop = true
//        [--same 2.5:dir]   the same time twice: dir/seek.png seeks straight to 2.5 s on a fresh page, dir/play.png gets there
//                           frame by frame from 1 s before; tools/film.py same compares them
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import puppeteer from 'puppeteer-core';
import { P } from './paths.mjs';

const STUDIO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const argv = process.argv.slice(2);
const opt = (n, d) => (argv.includes(n) ? argv[argv.indexOf(n) + 1] : d);
const flag = (n) => argv.includes(n);
const page_ = opt('--page');
if (!page_) { console.log('need --page'); process.exit(1); }
const [W, H] = opt('--res', '1920x1080').split('x').map(Number);
const out = opt('--out');
const sheet = opt('--sheet');
const still = opt('--still');
const grab = opt('--grab', 'screenshot');
const crf = opt('--crf', '18');
const query = opt('--query', '');
const pngDir = opt('--png-dir');
const probesOut = opt('--probes');
const same = opt('--same');
const fmt = pngDir ? 'png' : 'jpeg';
const CHROME = P('CHROME_PATH');
// --out-root serves another folder at /out/ (a project whose output lives outside STUDIO_OUT)
const OUT = opt('--out-root', P('STUDIO_OUT')).replace(/\\/g, '/').replace(/\/?$/, '/');

// ---- tiny static server: studio root at /, the output folder (STUDIO_OUT) at /out/ ----
const roots = [['/out/', OUT], ['/', STUDIO + '/']];
const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json',
  '.css': 'text/css', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.glb': 'model/gltf-binary',
  '.wasm': 'application/wasm', '.woff2': 'font/woff2', '.woff': 'font/woff', '.ttf': 'font/ttf', '.otf': 'font/otf', '.wav': 'audio/wav', '.txt': 'text/plain' };
const server = http.createServer((req, res) => {
  const u = decodeURIComponent((req.url || '/').split('?')[0]);
  if (u === '/favicon.ico') { res.writeHead(204); return res.end(); }
  for (const [prefix, dir] of roots) {
    if (!u.startsWith(prefix)) continue;
    const full = path.resolve(dir, u.slice(prefix.length));
    if (!full.startsWith(path.resolve(dir)) || !fs.existsSync(full) || fs.statSync(full).isDirectory()) break;
    res.writeHead(200, { 'Content-Type': types[path.extname(full).toLowerCase()] || 'application/octet-stream' });
    return fs.createReadStream(full).pipe(res);
  }
  res.writeHead(404); res.end('not found ' + u);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const port = server.address().port;

// ---- browser: GPU (ANGLE on Direct3D 11) or CPU only (SwiftShader, a software GPU) ----
// Measured here: a DOM screenshot costs 1.2 s a frame on the GPU path (read-back stall) but 0.07 s with
// --disable-gpu, so DOM/SVG pages default to 'nogpu'; WebGL pages grab their canvas and default to 'gpu'.
const mode = flag('--cpu') ? 'swiftshader' : opt('--mode', grab === 'canvas' ? 'gpu' : 'nogpu');
const gl = { swiftshader: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--disable-gpu-rasterization'],
  nogpu: ['--disable-gpu', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
  gpu: ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'] }[mode];
const browser = await puppeteer.launch({ executablePath: CHROME, headless: true,
  args: [...gl, '--no-sandbox', '--hide-scrollbars', '--mute-audio', '--font-render-hinting=none', `--window-size=${W},${H}`,
    '--disable-background-networking', '--disable-component-update', '--no-first-run', '--disable-sync'] });   // no calls home while filming
const page = await browser.newPage();
let jsErrors = 0;
page.on('console', (m) => { if (m.type() === 'error') { jsErrors++; console.log('console.error:', m.text().slice(0, 300)); } });
page.on('pageerror', (e) => { jsErrors++; console.log('pageerror:', String(e).slice(0, 300)); });
await page.setViewport({ width: W, height: H, deviceScaleFactor: 1 });
const cdp = await page.createCDPSession();
if (pngDir) await cdp.send('Emulation.setDefaultBackgroundColorOverride', { color: { r: 0, g: 0, b: 0, a: 0 } });
const rel = path.relative(STUDIO, path.resolve(page_)).split(path.sep).join('/');
await page.goto(`http://127.0.0.1:${port}/${rel}?w=${W}&h=${H}&${query}`, { waitUntil: 'load', timeout: 60000 });
const ok = await page.evaluate(() => Promise.resolve(window.studioReady).then((v) => v, (e) => String(e && e.stack || e)));
if (ok !== true) { console.log('page not ready:', ok); await browser.close(); server.close(); process.exit(2); }
const info = await page.evaluate(() => {
  const c = document.createElement('canvas').getContext('webgl');
  const d = c && c.getExtension('WEBGL_debug_renderer_info');
  return { duration: window.studio.duration, fps: window.studio.fps, gpu: d ? c.getParameter(d.UNMASKED_RENDERER_WEBGL) : 'no webgl' };
});
const fps = Number(opt('--fps', info.fps || 30));
const dur = Number(opt('--dur', info.duration));
const total = Math.round(dur * fps);
const from = Number(opt('--from', 0)), to = Math.min(total, Number(opt('--to', total)));
console.log(JSON.stringify({ page: rel, res: `${W}x${H}`, fps, frames: `${from}-${to}`, mode, gpu: info.gpu }));

// Pages driven by a virtual clock (tools/vclock.js) can only move forward: reload to go back.
let lastT = -1;
async function seekTo(t) {
  if (t < lastT && (await page.evaluate(() => !!window.studio.forwardOnly))) {
    await page.reload({ waitUntil: 'load' });
    await page.evaluate(() => Promise.resolve(window.studioReady));
  }
  lastT = t;
  await page.evaluate((s) => window.studio.seek(s), t);
}
async function frameAt(t) {
  await seekTo(t);
  if (grab === 'canvas') {
    const url = await page.evaluate((f) => window.studio.canvas.toDataURL(f === 'png' ? 'image/png' : 'image/jpeg', 0.92), fmt);
    return Buffer.from(url.split(',')[1], 'base64');
  }
  // Ask the DevTools protocol directly: page.screenshot() adds layout checks that cost about 1 s a frame here.
  const r = await cdp.send('Page.captureScreenshot', { format: fmt, ...(fmt === 'jpeg' ? { quality: 92 } : {}), optimizeForSpeed: true, captureBeyondViewport: false, fromSurface: true });
  return Buffer.from(r.data, 'base64');
}
function ffmpeg(args) {
  const ff = spawn('ffmpeg', args, { stdio: ['pipe', 'ignore', 'inherit'] });
  const done = new Promise((ok, bad) => ff.on('close', (c) => (c === 0 ? ok() : bad(new Error('ffmpeg ' + c)))));
  return { ff, done };
}
async function feed(ff, buf) { if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r)); }

if (still) {                                   // --still 2.5:poster.png[,4:b.png]
  for (const item of still.split(',')) {
    const i = item.indexOf(':'); const t = item.slice(0, i), file = item.slice(i + 1);   // first colon only: C:/ paths
    await seekTo(Number(t));
    await page.screenshot({ path: file, type: 'png' });
    console.log('still', t, file);
  }
}
if (same) {                                    // --same 2.5:dir: straight there on a fresh page, then frame by frame from 1 s before
  const i = same.indexOf(':'); const t = Number(same.slice(0, i)), dir = same.slice(i + 1);
  fs.mkdirSync(dir, { recursive: true });
  await page.reload({ waitUntil: 'load' }); await page.evaluate(() => Promise.resolve(window.studioReady)); lastT = -1;
  fs.writeFileSync(path.join(dir, 'seek.png'), await frameAt(t));
  await page.reload({ waitUntil: 'load' }); await page.evaluate(() => Promise.resolve(window.studioReady)); lastT = -1;
  const f1 = Math.round(t * fps);
  for (let f = Math.max(0, f1 - fps); f < f1; f++) await seekTo(f / fps);
  fs.writeFileSync(path.join(dir, 'play.png'), await frameAt(t));
  console.log('same', t, dir);
}
if (probesOut) {                               // the page's probe points on every frame, for tools/film.py motion
  const has = await page.evaluate(() => typeof window.studio.probes === 'function');
  if (!has) { console.log('this page has no studio.probes(t)'); process.exitCode = 1; } else {
    const probes = {};
    for (let f = from; f < to; f++) {
      await seekTo(f / fps);
      const at = await page.evaluate((s) => window.studio.probes(s), f / fps);
      for (const [k, v] of Object.entries(at || {})) (probes[k] = probes[k] || { points: [] }).points.push(v);
    }
    const meta = await page.evaluate(() => ({ still: window.studio.still || {}, loop: !!window.studio.loop }));
    for (const [k, v] of Object.entries(meta.still)) if (probes[k]) probes[k].still = v;
    fs.writeFileSync(probesOut, JSON.stringify({ format: 'probes.v1', fps, from, loop: meta.loop, probes }));
    console.log('probes', probesOut, Object.keys(probes).length);
  }
}
if (sheet) {                                   // 9 evenly spaced frames tiled 3x3, for a quick look
  const { ff, done } = ffmpeg(['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-i', 'pipe:0', '-vf', 'scale=640:-1,tile=3x3', '-frames:v', '1', '-q:v', '3', sheet]);
  for (let k = 0; k < 9; k++) await feed(ff, await frameAt((dur * (k + 0.5)) / 9));
  ff.stdin.end(); await done; console.log('sheet', sheet);
}
if (pngDir) {                                  // lossless frames for Natron; resumable
  fs.mkdirSync(pngDir, { recursive: true });
  const t0 = Date.now(); let n = 0;
  for (let f = from; f < to; f++) {
    const file = path.join(pngDir, `frame${String(f).padStart(5, '0')}.png`);
    if (fs.existsSync(file)) continue;
    fs.writeFileSync(file, await frameAt(f / fps)); n++;
    if (n % 60 === 0) console.log(`png ${f}/${to} ${((Date.now() - t0) / 1000).toFixed(1)}s`);
  }
  const secs = (Date.now() - t0) / 1000;
  console.log('RESULT ' + JSON.stringify({ pngDir, frames: n, seconds: +secs.toFixed(1), perFrame: n ? +(secs / n).toFixed(3) : 0, mode, gpu: info.gpu, jsErrors }));
}
if (out) {
  const audio = opt('--audio');
  const args = ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', String(fps), '-i', 'pipe:0'];
  if (audio) args.push('-ss', String(from / fps), '-i', audio, '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '192k', '-shortest');
  args.push('-c:v', 'libx264', '-preset', 'medium', '-crf', crf, '-threads', opt('--x264threads', '4'), '-pix_fmt', 'yuv420p',
    '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-movflags', '+faststart', out);
  const { ff, done } = ffmpeg(args);
  const t0 = Date.now(); let seekMs = 0;
  for (let f = from; f < to; f++) {
    const a = Date.now();
    await feed(ff, await frameAt(f / fps));
    seekMs += Date.now() - a;
    if ((f - from) % 60 === 0) console.log(`frame ${f}/${to} ${((Date.now() - t0) / 1000).toFixed(1)}s`);
  }
  ff.stdin.end(); await done;
  const secs = (Date.now() - t0) / 1000;
  console.log('RESULT ' + JSON.stringify({ out, frames: to - from, seconds: +secs.toFixed(1), perFrame: +(secs / (to - from)).toFixed(3), mode, gpu: info.gpu, jsErrors }));
}
await browser.close();
server.close();
