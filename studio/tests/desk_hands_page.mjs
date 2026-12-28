// For tests/test_hand_kit.py: opens the review desk's Models page in headless Chrome and uses the hand sliders as a person
// would (batch 78), then prints one JSON line starting with "DESK ".
//
//   node tests/desk_hands_page.mjs DESK_URL [SHOT.png]
//
// It presses "Use real hands", moves the size slider to 1.2 and palm_width to 0.85, presses "Show the hand", and reports how
// many sliders the row has, the edits the page lists afterwards and the size of the picture it shows.
import { createRequire } from 'node:module';
import { P } from '../tools/paths.mjs';

const require = createRequire(import.meta.url);
const puppeteer = require('puppeteer-core');
const [url, shot] = process.argv.slice(2);
const browser = await puppeteer.launch({ executablePath: P('CHROME_PATH'), headless: true,
  args: ['--no-sandbox', '--disable-background-networking', '--disable-component-update', '--no-first-run'] });
const out = { errors: [] };
const slide = (page, k, v) => page.evaluate((k, v) => { const r = document.querySelector(`[data-hs][data-k="${k}"]`);
  r.value = v; r.dispatchEvent(new Event('change')); }, k, v);
try {
  const page = await browser.newPage();
  await page.setViewport({ width: 1500, height: 1000 });
  page.on('pageerror', (e) => out.errors.push(String(e)));
  await page.goto(url + (url.includes('?') ? '&' : '?') + 'page=models');
  await page.waitForSelector('[data-hon]', { timeout: 120000 });
  await page.click('[data-hon]');
  await page.waitForSelector('[data-hs][data-k="size"]', { timeout: 60000 });
  out.sliders = await page.$$eval('[data-hs]', (x) => x.length);
  await slide(page, 'size', 1.2);
  await page.waitForFunction(() => /hands: size 1\.2/.test(document.body.textContent), { timeout: 60000 });
  await slide(page, 'palm_width', 0.85);
  await page.waitForFunction(() => /palm_width 0\.85/.test(document.body.textContent), { timeout: 60000 });
  await page.click('[data-hpic]');
  await page.waitForFunction(() => { const i = document.querySelector('[id^=hp]'); return i && i.complete && i.naturalWidth > 0; }, { timeout: 120000 });
  out.picture = await page.$eval('[id^=hp]', (i) => [i.naturalWidth, i.naturalHeight]);
  out.edits = await page.evaluate(() => [...document.querySelectorAll('[data-edrop]')].map((b) => b.parentElement.textContent.replace('Remove', '').trim()));
  if (shot) await page.screenshot({ path: shot, fullPage: true });
} catch (e) {
  out.errors.push(String(e));
} finally {
  await browser.close();
}
console.log('DESK ' + JSON.stringify(out));
