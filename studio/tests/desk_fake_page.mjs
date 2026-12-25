// For tests/test_looks_fake.py: opens the review desk on its first stage page in headless Chrome and prints "DESK {json}" with
// the headings of the "made by a computer" list shown there.
//   node tests/desk_fake_page.mjs DESK_URL
import { createRequire } from 'node:module';
import { P } from '../tools/paths.mjs';

const require = createRequire(import.meta.url);
const puppeteer = require('puppeteer-core');
const browser = await puppeteer.launch({ executablePath: P('CHROME_PATH'), headless: true, args: ['--no-sandbox', '--no-first-run'] });
const out = { errors: [] };
try {
  const page = await browser.newPage();
  page.on('pageerror', (e) => out.errors.push(String(e)));
  await page.goto(process.argv[2]);
  await page.waitForSelector('#fakelist .fake-body', { timeout: 60000 });
  out.summary = await page.$eval('#fakelist summary', (e) => e.textContent);
  out.headings = await page.$$eval('#fakelist h4', (es) => es.map((e) => e.textContent));
} catch (e) { out.errors.push(String(e)); } finally { await browser.close(); }
console.log('DESK ' + JSON.stringify(out));
