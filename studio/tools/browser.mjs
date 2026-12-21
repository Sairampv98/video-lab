// A persistent headless Chrome that later commands attach to, for step-by-step work in a web app and for guide
// screenshots at 1920x1080. Every request that does not go to 127.0.0.1 or localhost is blocked and logged, so a
// local web app cannot reach the internet (Mesh2Motion's survey form, CDN links and so on).
//
//   node tools/browser.mjs launch [--port 9333] [--gpu|--cpu]        start Chrome (stays running; prints its pid)
//   node tools/browser.mjs run <steps.mjs> [args...]                  attach, run steps.mjs's default export(page, ctx)
//   node tools/browser.mjs shot <out.png> [url]                        screenshot the current tab (after opening url)
//   node tools/browser.mjs close                                       close the Chrome started by 'launch'
//
// steps.mjs: `export default async (page, ctx) => { ... }`; ctx = { shot(path), sleep(ms), args, log }.
// The Chrome profile lives in $STUDIO_OUT/round3/chrome-profile (downloads land in $STUDIO_OUT/round3/downloads).
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import puppeteer from 'puppeteer-core';
import { P } from './paths.mjs';

const [cmd, ...rest] = process.argv.slice(2);
const opt = (k, d) => { const i = rest.indexOf(k); return i >= 0 ? rest[i + 1] : d; };
const OUT = P('STUDIO_OUT');
const STATE = path.join(OUT, 'round3', 'chrome-state.json');
const PROFILE = path.join(OUT, 'round3', 'chrome-profile');
const DOWNLOADS = path.join(OUT, 'round3', 'downloads');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const local = (u) => /^(https?|wss?):\/\/(127\.0\.0\.1|localhost)(:\d+)?\//.test(u) || /^(data|blob|about|chrome|devtools):/.test(u);

async function attach() {
  const st = JSON.parse(fs.readFileSync(STATE, 'utf8'));
  const browser = await puppeteer.connect({ browserURL: `http://127.0.0.1:${st.port}`, defaultViewport: { width: 1920, height: 1080 } });
  let [page] = (await browser.pages()).filter((p) => !p.url().startsWith('devtools'));
  if (!page) page = await browser.newPage();
  await page.setViewport({ width: 1920, height: 1080 });
  await page.setRequestInterception(true);
  page.removeAllListeners('request');
  page.on('request', (r) => {
    if (local(r.url())) return r.continue();
    fs.appendFileSync(path.join(OUT, 'round3', 'blocked-requests.log'), `${new Date().toISOString()} ${r.url()}\n`);
    return r.abort();
  });
  page.on('console', (m) => { if (['error', 'warn'].includes(m.type())) console.log(`[page ${m.type()}] ${m.text().slice(0, 300)}`); });
  page.on('pageerror', (e) => console.log('[page exception]', String(e).slice(0, 300)));
  const cdp = await page.createCDPSession();
  fs.mkdirSync(DOWNLOADS, { recursive: true });
  await cdp.send('Browser.setDownloadBehavior', { behavior: 'allow', downloadPath: DOWNLOADS }).catch(() =>
    cdp.send('Page.setDownloadBehavior', { behavior: 'allow', downloadPath: DOWNLOADS }));
  return { browser, page };
}

if (cmd === 'launch') {
  const port = Number(opt('--port', 9333));
  const gl = rest.includes('--cpu') ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] : ['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'];
  fs.mkdirSync(PROFILE, { recursive: true });
  const child = spawn(P('CHROME_PATH'), [`--remote-debugging-port=${port}`, '--remote-debugging-address=127.0.0.1', `--user-data-dir=${PROFILE}`,
    '--headless=new', '--window-size=1920,1080', '--hide-scrollbars', '--no-first-run', '--no-default-browser-check', '--mute-audio',
    '--disable-background-networking', '--disable-component-update', '--disable-sync', ...gl, 'about:blank'],
    { detached: true, stdio: 'ignore' });
  child.unref();
  fs.writeFileSync(STATE, JSON.stringify({ port, pid: child.pid }));
  for (let i = 0; i < 40; i++) { try { await fetch(`http://127.0.0.1:${port}/json/version`); break; } catch { await sleep(250); } }
  console.log('LAUNCHED chrome pid', child.pid, 'port', port);
} else if (cmd === 'run') {
  const { browser, page } = await attach();
  const mod = await import('file:///' + path.resolve(rest[0]).replace(/\\/g, '/') + '?t=' + Date.now());
  const ctx = { args: rest.slice(1), sleep, log: console.log,
    shot: async (p) => { fs.mkdirSync(path.dirname(p), { recursive: true }); await page.screenshot({ path: p }); console.log('SHOT', p); } };
  try { await mod.default(page, ctx); } finally { browser.disconnect(); }
} else if (cmd === 'shot') {
  const { browser, page } = await attach();
  if (rest[1]) { await page.goto(rest[1], { waitUntil: 'networkidle2', timeout: 60000 }); await sleep(1500); }
  await page.screenshot({ path: rest[0] }); console.log('SHOT', rest[0]);
  browser.disconnect();
} else if (cmd === 'close') {
  const st = JSON.parse(fs.readFileSync(STATE, 'utf8'));
  try { const b = await puppeteer.connect({ browserURL: `http://127.0.0.1:${st.port}` }); await b.close(); console.log('CLOSED'); }
  catch (e) { console.log('not running', String(e).slice(0, 100)); }
} else {
  console.log('usage: launch | run <steps.mjs> | shot <out.png> [url] | close');
}
