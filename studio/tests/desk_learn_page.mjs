// For tests/test_learn.py (spec/learning T2, T5): opens the review desk in headless Chrome, as a person would, and prints one
// JSON line starting with "DESK ".
//
//   node tests/desk_learn_page.mjs DESK_URL PICTURE_FOLDER
//
// Set up: reads the Learning box, presses "Record my choices", reads it again (and whether the header shows the reason box).
// Choices: picks another narrator voice, types a reason in the header and presses "Use this voice"; reads the box after.
import { createRequire } from 'node:module';
import path from 'node:path';
import { P } from '../tools/paths.mjs';

const require = createRequire(import.meta.url);
const puppeteer = require('puppeteer-core');
const [url, pics] = process.argv.slice(2);
const browser = await puppeteer.launch({ executablePath: P('CHROME_PATH'), headless: true, defaultViewport: { width: 1280, height: 800 },
  args: ['--no-sandbox', '--disable-background-networking', '--disable-component-update', '--no-first-run'] });
const out = { errors: [] };
const visible = (page) => page.$eval('#learnwhy', (e) => getComputedStyle(e).display !== 'none');
async function open(page, word) {
  for (const b of await page.$$('#nav button')) if ((await b.evaluate((e) => e.textContent)).includes(word)) { await b.click(); return; }
  throw new Error('no menu entry ' + word);
}
try {
  const page = await browser.newPage();
  page.on('pageerror', (e) => out.errors.push(String(e)));
  await page.goto(url);
  await page.waitForSelector('#nav button');
  await open(page, 'Set up');
  await page.waitForSelector('#learnbox', { timeout: 120000 });
  out.before = await page.$eval('#learnbox', (e) => e.textContent);
  out.why_before = await visible(page);
  await page.click('#learnswitch');
  await page.waitForFunction(() => document.querySelector('#learnbox')?.textContent.includes('are recorded'), { timeout: 30000 });
  out.after = await page.$eval('#learnbox', (e) => e.textContent);
  await page.waitForFunction(() => getComputedStyle(document.querySelector('#learnwhy')).display !== 'none', { timeout: 15000 })
    .catch(() => {});
  out.why_after = await visible(page);
  await page.screenshot({ path: path.join(pics, 'learning_switch_on.png') });
  await open(page, 'Choices');
  await page.waitForSelector('#v0', { timeout: 60000 });
  out.voice = await page.$eval('#v0', (s) => { const o = [...s.options].find((x) => x.value !== s.value && /^bf_/.test(x.value))
    || [...s.options].find((x) => x.value !== s.value); s.value = o.value; return o.value; });
  await page.type('#learnwhy', "warmer for a children's story");
  await page.screenshot({ path: path.join(pics, 'learning_reason_box.png') });
  await page.click('[data-save="0"]');
  await page.waitForFunction(() => document.querySelector('#learnwhy').value === '', { timeout: 30000 })
    .catch((e) => out.errors.push('the reason box was not emptied: ' + e));
  out.why_left = await page.$eval('#learnwhy', (e) => e.value);
} catch (e) {
  out.errors.push(String(e));
} finally {
  await browser.close();
}
console.log('DESK ' + JSON.stringify(out));
