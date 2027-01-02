// For tests/test_library.py (spec library A2, A4, A8): opens the review desk in headless Chrome on film 1, presses "Keep in
// library" on the fox of the models step, corrects the card and presses Keep (timed), presses it again (the one kept is
// shown), then searches the Library page for "foks". Prints one JSON line starting with "DESK ".
//   node tests/desk_library_page.mjs DESK_URL PICTURES_FOLDER
import { createRequire } from 'node:module';
import { P } from '../tools/paths.mjs';

const require = createRequire(import.meta.url);
const puppeteer = require('puppeteer-core');
const [url, pics] = process.argv.slice(2);
const browser = await puppeteer.launch({ executablePath: P('CHROME_PATH'), headless: true,
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox', '--disable-background-networking', '--disable-component-update', '--no-first-run'] });
const out = { errors: [] };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const clear = (page) => page.$$eval('.toast', (ts) => ts.forEach((t) => t.remove()));
async function nav(page, words) {
  for (const b of await page.$$('#nav button')) if ((await b.evaluate((e) => e.textContent)).includes(words)) { await b.click(); return; }
  throw new Error('no menu entry ' + words);
}
async function keepButton(page) {             // the Keep in library button of fox.glb
  await page.waitForSelector('.asset .keeplib', { timeout: 60000 });
  for (const a of await page.$$('.asset')) if ((await a.$eval('.name', (e) => e.textContent)) === 'fox.glb') return a.$('.keeplib');
  throw new Error('no fox.glb');
}
try {
  const page = await browser.newPage();
  await page.setViewport({ width: 1400, height: 900 });
  page.on('pageerror', (e) => out.errors.push(String(e)));
  await page.goto(url);
  await page.waitForSelector('#nav button');
  const t0 = Date.now();
  await nav(page, 'models');
  await (await keepButton(page)).click();
  await page.waitForSelector('#libbox #libname', { timeout: 60000 });
  out.card_filled = { name: await page.$eval('#libname', (e) => e.value), words: await page.$eval('#libwords', (e) => e.value) };
  const set = (sel, v) => page.$eval(sel, (e, x) => { e.value = x; }, v);
  await set('#libname', 'character/fox-winter-coat'); await set('#libtitle', 'Fox in a winter coat'); await set('#libwords', 'fox red winter coat animal');
  await page.screenshot({ path: `${pics}/library_keep_card.png` });
  await clear(page);
  await page.click('#libkeep');
  await page.waitForFunction(() => [...document.querySelectorAll('.toast')].some((t) => t.textContent.includes('Kept as')), { timeout: 60000 });
  out.keep_seconds = (Date.now() - t0) / 1000;
  out.kept_toast = await page.$$eval('.toast', (ts) => ts.map((t) => t.textContent).join(' | '));
  // A8: the same file again
  await clear(page);
  await (await keepButton(page)).click();
  await page.waitForSelector('#libbox #libopen', { timeout: 60000 });
  out.again = await page.$eval('#libbox', (e) => e.textContent.replace(/\s+/g, ' ').trim());
  await page.screenshot({ path: `${pics}/library_already_kept.png` });
  await page.click('#libopen');
  // A4, A5: the Library page, "foks"
  await page.waitForSelector('#libq', { timeout: 60000 });
  await page.$eval('#libq', (e) => { e.value = 'foks'; e.dispatchEvent(new Event('input', { bubbles: true })); });
  await page.waitForFunction(() => document.querySelector('#libres .libname')?.textContent === 'character/fox-winter-coat', { timeout: 60000 });
  await sleep(300);
  out.first_found = await page.$eval('#libres .libname', (e) => e.textContent);
  out.found_picture = await page.$eval('#libres tr', (r) => !!r.querySelector('img'));
  out.took_ms = await page.$eval('#libtook', (e) => parseFloat(e.textContent.split('·')[1]));
  await page.screenshot({ path: `${pics}/library_search_foks.png` });
} catch (e) { out.errors.push(String(e)); } finally { await browser.close(); }
console.log('DESK ' + JSON.stringify(out));
