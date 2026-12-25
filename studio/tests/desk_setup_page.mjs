// For tests/test_desk_setup.py: opens the review desk's Set up page in headless Chrome, as a person would, and prints
// one JSON line starting with "DESK ".
//
//   node tests/desk_setup_page.mjs DESK_URL MAKE_FILE
//
// It reads every row (its item, its state, the colour of its state word, its next step), then makes MAKE_FILE (as if
// the person had just installed that program), presses "Check again" and reads the rows once more.
import fs from 'node:fs';
import { createRequire } from 'node:module';
import { P } from '../tools/paths.mjs';

const require = createRequire(import.meta.url);
const puppeteer = require('puppeteer-core');
const [url, makeFile] = process.argv.slice(2);
const browser = await puppeteer.launch({ executablePath: P('CHROME_PATH'), headless: true,
  args: ['--no-sandbox', '--disable-background-networking', '--disable-component-update', '--no-first-run'] });
const out = { errors: [] };
const rows = (page) => page.evaluate(() => [...document.querySelectorAll('.setup-row')].map((r) => ({
  id: r.dataset.item, state: r.className.replace('setup-row', '').trim(),
  colour: getComputedStyle(r.querySelector('.setup-state')).color,
  next: (r.querySelector('.setup-next') || { textContent: '' }).textContent })));
try {
  const page = await browser.newPage();
  page.on('pageerror', (e) => out.errors.push(String(e)));
  await page.goto(url);
  await page.waitForSelector('#nav button');
  const buttons = await page.$$('#nav button');
  for (const b of buttons) if ((await b.evaluate((e) => e.textContent)).includes('Set up')) { await b.click(); break; }
  await page.waitForSelector('.setup-row', { timeout: 120000 });
  out.head = await page.$eval('.setup-head', (e) => e.textContent);
  out.before = await rows(page);
  fs.writeFileSync(makeFile, '#!/bin/sh\necho 4.8\n'); fs.chmodSync(makeFile, 0o755);
  await page.click('#setupagain');
  await page.waitForFunction(() => document.querySelector('[data-item="godot"]')?.classList.contains('found'), { timeout: 120000 })
    .catch((e) => out.errors.push('Check again did not show Godot as found: ' + e));
  out.after = await rows(page);
} catch (e) {
  out.errors.push(String(e));
} finally {
  await browser.close();
}
console.log('DESK ' + JSON.stringify(out));
