// Measure a Godot web export in desktop Chrome (headless, real GPU through ANGLE/D3D11): sizes, cold and warm start,
// WebAssembly memory, frame time, the window.__game test hooks, and a phone ESTIMATE (CPU throttled 4x and 6x with a
// phone viewport; no real phone was available). Every request outside 127.0.0.1 is blocked and logged.
//
//   node round3/game-guess/measure_web.mjs --dir D:/video-studio-out/round3/export/guess-web [--out results.json] [--runs 3]
//
// Start time = performance.now() when the game has drawn its first frames (the game sets window.__game.t_ready),
// measured from navigation start. Cold = fresh browser profile (empty HTTP and code caches). Warm = reload in the same
// browser (HTTP cache and Chrome's compiled-WebAssembly cache both warm).
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { fileURLToPath } from 'node:url';
import puppeteer from 'puppeteer-core';
import { P } from '../../tools/paths.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const STUDIO = path.resolve(HERE, '../..');
const argv = process.argv.slice(2);
const opt = (n, d) => (argv.includes(n) ? argv[argv.indexOf(n) + 1] : d);
const DIR = opt('--dir', 'D:/video-studio-out/round3/export/guess-web');
const OUT = opt('--out', 'D:/video-studio-out/round3/export/web-measure.json');
const RUNS = +opt('--runs', '3');
const TMP = 'D:/video-studio-out/round3/tmp/chrome-measure';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const med = (a) => { const s = [...a].sort((x, y) => x - y); return s[Math.floor(s.length / 2)]; };

// ---- sizes: raw, gzip -9, brotli q11
const sizes = {};
for (const f of fs.readdirSync(DIR)) {
  const b = fs.readFileSync(path.join(DIR, f));
  sizes[f] = { raw: b.length, gzip: zlib.gzipSync(b, { level: 9 }).length,
    br: zlib.brotliCompressSync(b, { params: { [zlib.constants.BROTLI_PARAM_QUALITY]: 11, [zlib.constants.BROTLI_PARAM_SIZE_HINT]: b.length } }).length };
}
const total = (k) => Object.values(sizes).reduce((s, x) => s + x[k], 0);
console.log('sizes', JSON.stringify({ wasm: sizes['index.wasm'], pck: sizes['index.pck'], total_raw: total('raw'), total_gzip: total('gzip'), total_br: total('br') }));

async function serve(compress, port) {
  const p = await new Promise((resolve) => {
    const s = spawn(process.execPath, [path.join(STUDIO, 'tools/serve_static.mjs'), DIR, '--port', String(port), '--compress', compress], { stdio: ['ignore', 'pipe', 'inherit'] });
    s.stdout.on('data', (d) => { if (String(d).includes('READY')) resolve(s); });
  });
  // fetch every file once so the server has its compressed copies ready (a real server would serve precompressed files)
  const enc = compress === 'br' ? 'br, gzip' : compress === 'gzip' ? 'gzip' : 'identity';
  for (const f of fs.readdirSync(DIR)) await fetch(`http://127.0.0.1:${port}/${f}`, { headers: { 'accept-encoding': enc } }).then((r) => r.arrayBuffer());
  return p;
}

const HOOK = `(() => {
  window.__wasmMems = [];
  const grab = (r) => { window.__tInst = window.__tInst || performance.now(); try { const ex = (r.instance || r).exports; for (const k in ex) if (ex[k] instanceof WebAssembly.Memory) window.__wasmMems.push(ex[k]); } catch (e) {} return r; };
  const i0 = WebAssembly.instantiate, i1 = WebAssembly.instantiateStreaming, M = WebAssembly.Memory;
  WebAssembly.instantiate = function (...a) { return i0.apply(this, a).then(grab); };
  if (i1) WebAssembly.instantiateStreaming = function (...a) { return i1.apply(this, a).then(grab); };
  WebAssembly.Memory = function (...a) { const m = new M(...a); window.__wasmMems.push(m); return m; };
  WebAssembly.Memory.prototype = M.prototype;
})();`;

async function browser(extra = []) {
  fs.rmSync(TMP, { recursive: true, force: true });
  return puppeteer.launch({ executablePath: P('CHROME_PATH'), userDataDir: TMP, headless: 'new',
    args: [...extra, '--window-size=1280,720', '--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist', '--no-first-run',
      '--no-default-browser-check', '--mute-audio', '--autoplay-policy=no-user-gesture-required',
      '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1'] });
}

async function preparePage(b, { throttle = 1, mobile = false, net = null } = {}) {
  const page = await b.newPage();
  const cdp = await page.createCDPSession();
  // Request interception would turn Chrome's HTTP cache off (no warm start), so non-local hosts are blocked by the
  // --host-resolver-rules flag instead; any attempt is still logged here.
  page.on('request', (r) => {
    const u = r.url();
    if (!(/^https?:\/\/(127\.0\.0\.1|localhost)[:/]/.test(u) || u.startsWith('data:') || u.startsWith('blob:')))
      fs.appendFileSync('D:/video-studio-out/round3/blocked-requests.log', `${new Date().toISOString()} measure_web ${u}\n`);
  });
  if (mobile) {
    await page.emulate({ viewport: { width: 412, height: 915, deviceScaleFactor: 2.625, isMobile: true, hasTouch: true, isLandscape: false },
      userAgent: 'Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36' });
  } else {
    await page.setViewport({ width: 1280, height: 720 });
  }
  if (throttle > 1) await cdp.send('Emulation.setCPUThrottlingRate', { rate: throttle });
  if (net) { await cdp.send('Network.enable'); await cdp.send('Network.emulateNetworkConditions', { offline: false, ...net }); }
  await page.evaluateOnNewDocument(HOOK);
  let bytes = 0;
  cdp.on('Network.loadingFinished', (e) => { bytes += e.encodedDataLength || 0; });
  await cdp.send('Network.enable');
  return { page, cdp, bytes: () => bytes };
}

async function waitReady(page, timeout = 180000) {
  await page.waitForFunction('window.__game && window.__game.ready === true', { timeout, polling: 50 });
  return page.evaluate(() => ({
    t_ready: window.__game.t_ready,
    wasm_mb: (window.__wasmMems || []).reduce((s, m) => s + m.buffer.byteLength, 0) / 1048576,
    js_heap_mb: performance.memory ? performance.memory.usedJSHeapSize / 1048576 : null,
    t_wasm_instantiated: window.__tInst || null,
    resources: Object.fromEntries(performance.getEntriesByType('resource').filter((e) => /index\.(wasm|pck|js)$/.test(e.name))
      .map((e) => [e.name.split('/').pop(), { start: Math.round(e.startTime), end: Math.round(e.responseEnd), bytes: e.encodedBodySize }])),
  }));
}

async function frameStats(page, seconds = 4) {
  return page.evaluate((sec) => new Promise((res) => {
    const t = []; const end = performance.now() + sec * 1000;
    // play during the window, so tweens and redraws are in the sample
    try { window.__game.start(37); [50, 25, 37].forEach((n, i) => setTimeout(() => window.__game.guess(n), 300 + i * 900)); } catch (e) {}
    const f = (now) => { t.push(now); if (now < end) requestAnimationFrame(f); else {
      const d = t.slice(1).map((x, i) => x - t[i]).sort((a, b) => a - b);
      res({ frames: d.length, mean_ms: d.reduce((s, x) => s + x, 0) / d.length, p95_ms: d[Math.floor(d.length * 0.95)], max_ms: d[d.length - 1] }); } };
    requestAnimationFrame(f);
  }), seconds);
}

async function hooksTest(page) {
  return page.evaluate(async () => {
    const g = window.__game; const log = [];
    let s = g.start(73); log.push(['start(73)', s.low, s.high, s.guesses]);
    let lo = 1, hi = 100, r, n = 0;
    do { const m = Math.floor((lo + hi) / 2); r = g.guess(m); n++; log.push([`guess(${m})`, r.result]);
      if (r.result === 'higher') lo = m + 1; else if (r.result === 'lower') hi = m - 1; } while (r.result !== 'found' && n < 10);
    const st = g.state();
    const bad = g.guess(500);
    g.quit();
    await new Promise((x) => setTimeout(x, 1500));
    return { found: r.result === 'found', guesses: n, state_finished: st.finished, after_finish_guess: bad.result,
      hooks_removed_after_quit: typeof window.__game === 'undefined', log };
  });
}

if (argv.includes('--shots')) {        // screenshots for the guide: desktop 1920x1080 and a phone-size view, mid-game
  const dir = opt('--shots'); fs.mkdirSync(dir, { recursive: true });
  const srv = await serve('br', 8798);
  for (const mobile of [false, true]) {
    const b = await browser();
    const { page } = await preparePage(b, { mobile });
    if (!mobile) await page.setViewport({ width: 1920, height: 1080 });
    await page.goto('http://127.0.0.1:8798/index.html', { waitUntil: 'load' });
    await waitReady(page);
    await page.evaluate(() => { window.__game.start(37); window.__game.guess(50); });
    await sleep(900);
    await page.evaluate(() => window.__game.guess(25));
    await sleep(1200);
    await page.screenshot({ path: path.join(dir, mobile ? 'game_phone.png' : 'game_desktop.png') });
    console.log('SHOT', mobile ? 'phone' : 'desktop', JSON.stringify(await page.evaluate(() => window.__game.state())));
    await b.close();
  }
  srv.kill(); fs.rmSync(TMP, { recursive: true, force: true }); process.exit(0);
}

if (argv.includes('--breakdown')) {
  const srv = await serve('br', 8799);
  for (const [name, rate] of [['desktop', 1], ['cpu4x', 4]]) {
    const b = await browser();
    const { page } = await preparePage(b, { throttle: rate, mobile: rate > 1 });
    const t0 = Date.now();
    if (rate === 1) page.on('console', (m) => console.log(`  console +${Date.now() - t0} ms: ${m.text().slice(0, 160)}`));
    await page.goto('http://127.0.0.1:8799/index.html', { waitUntil: 'load', timeout: 300000 });
    const r = await waitReady(page, 300000);
    console.log('BREAKDOWN', name, JSON.stringify({ resources: r.resources, wasm_instantiated_ms: Math.round(r.t_wasm_instantiated), ready_ms: Math.round(r.t_ready) }));
    await b.close();
  }
  // is the cold-start gap the GPU shader cache? reload with the shader disk cache turned off
  const b = await browser(['--disable-gpu-shader-disk-cache']);
  const { page } = await preparePage(b);
  await page.goto('http://127.0.0.1:8799/index.html', { waitUntil: 'load' });
  const c = await waitReady(page);
  await page.reload({ waitUntil: 'load' });
  const w = await waitReady(page);
  console.log('BREAKDOWN no-shader-cache', JSON.stringify({ cold_ready_ms: Math.round(c.t_ready), reload_ready_ms: Math.round(w.t_ready), reload_wasm_instantiated_ms: Math.round(w.t_wasm_instantiated) }));
  await b.close();
  srv.kill(); fs.rmSync(TMP, { recursive: true, force: true }); process.exit(0);
}

const results = { dir: DIR, when: new Date().toISOString(), sizes, desktop: {}, phone_estimate: {}, note:
  'Desktop: Chrome headless on Ryzen 5 5600H + AMD Radeon iGPU (ANGLE D3D11), local server on 127.0.0.1 (no network delay). ' +
  'Phone figures are ESTIMATES: the same laptop with Chrome DevTools CPU throttling and a Pixel-7-size viewport; no real phone was available.' };

const servers = {};
let port = 8790;
for (const compress of ['none', 'gzip', 'br']) { servers[compress] = { port: ++port, proc: await serve(compress, port) }; console.log('server ready', compress); }
for (const compress of ['none', 'gzip', 'br']) {
  const url = `http://127.0.0.1:${servers[compress].port}/index.html`;
  const cold = [], warm = [];
  let mem = null, xfer = null, frames = null;
  for (let i = 0; i < RUNS; i++) {
    const b = await browser();
    const { page, bytes } = await preparePage(b);
    await page.goto(url, { waitUntil: 'load', timeout: 180000 });
    const r = await waitReady(page);
    cold.push(r.t_ready); mem = r; xfer = bytes();
    await sleep(500);
    await page.reload({ waitUntil: 'load' });
    const w = await waitReady(page);
    warm.push(w.t_ready);
    if (i === 0 && compress === 'br') frames = await frameStats(page);
    await b.close();
  }
  results.desktop[compress] = { cold_ms: cold.map(Math.round), cold_median_ms: Math.round(med(cold)), warm_ms: warm.map(Math.round),
    warm_median_ms: Math.round(med(warm)), transfer_bytes_cold: xfer, wasm_memory_mb_at_start: +mem.wasm_mb.toFixed(1), js_heap_mb: mem.js_heap_mb && +mem.js_heap_mb.toFixed(1) };
  if (frames) results.desktop.frame_time = frames;
  console.log(compress, JSON.stringify(results.desktop[compress]));
}

// hooks + memory after play (brotli server)
{
  const b = await browser();
  const { page } = await preparePage(b);
  await page.goto(`http://127.0.0.1:${servers.br.port}/index.html`, { waitUntil: 'load' });
  await waitReady(page);
  results.hooks = await hooksTest(page);
  results.hooks.wasm_memory_mb_after_play = await page.evaluate(() => (window.__wasmMems || []).reduce((s, m) => s + m.buffer.byteLength, 0) / 1048576);
  console.log('hooks', JSON.stringify(results.hooks));
  await b.close();
}

// phone estimate: CPU throttled 4x and 6x, phone viewport; brotli; also with a 4G-like network (10 Mbit/s, 40 ms)
for (const [name, rate, net] of [['cpu4x', 4, null], ['cpu6x', 6, null],
  ['cpu6x_4g', 6, { latency: 40, downloadThroughput: 10e6 / 8, uploadThroughput: 3e6 / 8 }]]) {
  const b = await browser();
  const { page } = await preparePage(b, { throttle: rate, mobile: true, net });
  await page.goto(`http://127.0.0.1:${servers.br.port}/index.html`, { waitUntil: 'load', timeout: 300000 });
  const r = await waitReady(page, 300000);
  const fr = await frameStats(page);
  results.phone_estimate[name] = { cold_ms: Math.round(r.t_ready), wasm_memory_mb: +r.wasm_mb.toFixed(1), frame_time: fr };
  console.log(name, JSON.stringify(results.phone_estimate[name]));
  await b.close();
}
for (const s of Object.values(servers)) s.proc.kill();
fs.mkdirSync(path.dirname(OUT), { recursive: true });
fs.writeFileSync(OUT, JSON.stringify(results, null, 1));
fs.rmSync(TMP, { recursive: true, force: true });
console.log('wrote', OUT);
