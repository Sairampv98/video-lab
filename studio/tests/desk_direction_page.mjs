// For tests/test_direction.py (spec direction D1, D3): opens the review desk's Script page in headless Chrome, as a person would,
// reads the problems and the warnings under the form, and keeps a picture. Prints one JSON line starting with "DESK ".
//
//   node tests/desk_direction_page.mjs DESK_URL PICTURE_FOLDER
import { createRequire } from 'node:module';
import path from 'node:path';
import { P } from '../tools/paths.mjs';

const require = createRequire(import.meta.url);
const puppeteer = require('puppeteer-core');
const [url, pics] = process.argv.slice(2);
const browser = await puppeteer.launch({ executablePath: P('CHROME_PATH'), headless: true, defaultViewport: { width: 1280, height: 800 },
  args: ['--no-sandbox', '--disable-background-networking', '--disable-component-update', '--no-first-run'] });
const out = { errors: [] };
try {
  const page = await browser.newPage();
  page.on('pageerror', (e) => out.errors.push(String(e)));
  await page.goto(url);
  await page.waitForSelector('#nav button');
  for (const b of await page.$$('#nav button')) if ((await b.evaluate((e) => e.textContent)).includes('Script:')) { await b.click(); break; }
  await page.waitForSelector('#sfnotes', { timeout: 60000 });
  out.problems = await page.$eval('#sfproblems', (e) => e.textContent.replace(/\s+/g, ' ').trim());
  out.notes = await page.$eval('#sfnotes', (e) => e.textContent.replace(/\s+/g, ' ').trim());
  await page.$eval('#sfproblems', (e) => e.scrollIntoView({ block: 'center' }));
  await page.screenshot({ path: path.join(pics, 'script_page_warnings.png') });
} catch (e) {
  out.errors.push(String(e));
} finally {
  await browser.close();
}
console.log('DESK ' + JSON.stringify(out));
