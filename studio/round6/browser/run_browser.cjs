// Round 6 browser plugin test: load the VectorCraft SVG asset and the AniCraft Lottie in headless Chrome, measure,
// and save proof screenshots. Usage: node run_browser.cjs before|after
const http = require('http');
const fs = require('fs');
const path = require('path');
const puppeteer = require('puppeteer-core');

const ROOT = 'D:/video-studio-out/round6';
const PROOFS = path.join(ROOT, 'proofs');
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png' };
const tag = process.argv[2] || 'before';

const server = http.createServer((req, res) => {
  const p = path.normalize(path.join(ROOT, decodeURIComponent(req.url.split('?')[0])));
  if (!p.startsWith(path.normalize(ROOT)) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) {
    res.writeHead(404); return res.end('not found');
  }
  res.writeHead(200, { 'content-type': TYPES[path.extname(p)] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
});

(async () => {
  await new Promise((r) => server.listen(8798, '127.0.0.1', r));
  const browser = await puppeteer.launch({ executablePath: CHROME, headless: 'new', args: ['--no-sandbox', '--hide-scrollbars'] });
  const out = {};
  for (const [name, url] of [['card', 'http://127.0.0.1:8798/browser/page_card.html'],
                             ['anim', 'http://127.0.0.1:8798/browser/page_anim.html']]) {
    const page = await browser.newPage();
    await page.setViewport({ width: 960, height: 540 });
    page.on('pageerror', (e) => console.log(`[${name} error]`, String(e).slice(0, 200)));
    await page.goto(url, { waitUntil: 'networkidle0', timeout: 30000 });
    await page.waitForFunction('window.result !== undefined', { timeout: 15000 });
    out[name] = await page.evaluate(() => window.result);
    if (name === 'card') {
      await page.screenshot({ path: path.join(PROOFS, `browser_${tag}_card.png`) });
    } else {
      for (const f of [0, 15, 29]) {
        await page.evaluate((ff) => window.seekFrame(ff), f);
        await new Promise((r) => setTimeout(r, 60));
        await page.screenshot({ path: path.join(PROOFS, `browser_${tag}_anim_f${f}.png`) });
      }
    }
    await page.close();
  }
  await browser.close();
  server.close();
  fs.writeFileSync(path.join(ROOT, 'anim', `browser_${tag}.json`), JSON.stringify(out, null, 1));
  console.log(JSON.stringify(out, null, 1));
})().catch((e) => { console.error('FAIL', e); process.exit(1); });
