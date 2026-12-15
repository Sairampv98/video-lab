// Times seek(t) and one screenshot separately for a studio page, to find which one is slow.
//   node tools/bench_page.mjs catalogue/<tool>/scene.html [frames=10]
import puppeteer from 'puppeteer-core';
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
const STUDIO = path.resolve(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Z]:)/, '$1')), '..');
const CHROME = process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.woff2': 'font/woff2', '.json': 'application/json', '.glb': 'model/gltf-binary', '.png': 'image/png' };
const server = http.createServer((q, r) => { const f = path.join(STUDIO, decodeURIComponent(q.url.split('?')[0]));
  fs.readFile(f, (e, b) => { if (e) { r.writeHead(404); r.end(); } else { r.writeHead(200, { 'content-type': MIME[path.extname(f)] || 'application/octet-stream' }); r.end(b); } }); });
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const browser = await puppeteer.launch({ executablePath: CHROME, headless: true, args: [...(process.env.FLAGS ?? '--use-angle=d3d11 --enable-gpu --ignore-gpu-blocklist').split(' ').filter(Boolean), '--hide-scrollbars'] });
const page = await browser.newPage(); await page.setViewport({ width: 1920, height: 1080 });
const cdp = await page.createCDPSession();
await page.goto(`http://127.0.0.1:${server.address().port}/${process.argv[2]}`, { waitUntil: 'load' });
await page.evaluate(() => window.studioReady);
const n = Number(process.argv[3] || 10); let ts = 0, tg = 0;
for (let i = 0; i < n; i++) {
  let t0 = performance.now(); await page.evaluate((s) => window.studio.seek(s), 1 + i / 30); ts += performance.now() - t0;
  t0 = performance.now(); await cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 92, optimizeForSpeed: true }); tg += performance.now() - t0;
}
console.log(`seek ${(ts / n).toFixed(1)} ms, screenshot ${(tg / n).toFixed(1)} ms per frame`);
await browser.close(); server.close();
