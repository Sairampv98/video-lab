// For tests/test_desk_projects.py (spec desk-projects P1 to P3): opens the review desk in headless Chrome on project A, with
// a run going in it, and does what a person does: reads the Projects list, opens B (the desk asks about A's run: Keep it
// going), saves a new title on B's Script page, and stops A's run from the list. Prints one JSON line starting with "DESK ".
//
//   node tests/desk_projects_page.mjs DESK_URL PICTURES_FOLDER TITLE_B TITLE_A
import { createRequire } from 'node:module';
import { P } from '../tools/paths.mjs';

const require = createRequire(import.meta.url);
const puppeteer = require('puppeteer-core');
const [url, pics, titleB, titleA] = process.argv.slice(2);
const browser = await puppeteer.launch({ executablePath: P('CHROME_PATH'), headless: true,
  args: ['--no-sandbox', '--disable-background-networking', '--disable-component-update', '--no-first-run', '--window-size=1400,900'] });
const out = { errors: [] };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function first(page) {                  // the first entry of the menu: Projects and New video
  await page.waitForSelector('#nav button');
  await page.click('#nav button');
  await page.waitForSelector('#projects table', { timeout: 120000 });
}
const list = (page) => page.$$eval('#projects tr', (rows) => ({
  titles: rows.map((r) => r.querySelector('.ptitle')?.textContent),
  pictures: rows.filter((r) => r.querySelector('img')).length,
  broken: rows.map((r) => r.querySelector('.pbroken')?.textContent).filter(Boolean),
  running: rows.filter((r) => r.querySelector('.prun')).map((r) => r.querySelector('.ptitle').textContent),
  open: rows.filter((r) => r.classList.contains('now')).map((r) => r.querySelector('.ptitle').textContent),
  stop_button: rows.some((r) => r.querySelector('.pstop')),
}));
async function press(page, title, cls) {      // a button on the row of this project
  const rows = await page.$$('#projects tr');
  for (const r of rows) {
    if ((await r.$eval('.ptitle', (e) => e.textContent)) === title) { const b = await r.$(cls); if (!b) throw new Error(`no ${cls} for ${title}`); await b.click(); return; }
  }
  throw new Error('no row ' + title);
}

try {
  const page = await browser.newPage();
  await page.setViewport({ width: 1400, height: 900 });
  page.on('pageerror', (e) => out.errors.push(String(e)));
  await page.goto(url);
  await page.waitForSelector('#nav button');
  out.first_entry = await page.$eval('#nav button', (e) => e.textContent.trim());
  // P1: the list
  await first(page);
  out.list = await list(page);
  await page.screenshot({ path: `${pics}/projects_list.png` });
  // P3: Open B while a run goes in A: the page asks
  await press(page, titleB, '.popen');
  await page.waitForSelector('#openask .help', { timeout: 60000 });
  out.asked = await page.$eval('#openask .help', (e) => e.textContent.trim());
  await page.screenshot({ path: `${pics}/projects_open_asks.png` });
  await Promise.all([page.waitForNavigation({ timeout: 120000 }), page.click('#runkeep')]);
  await page.waitForFunction((t) => document.querySelector('#title')?.textContent === 'Review: ' + t, { timeout: 60000 }, titleB);
  out.title_after = await page.$eval('#title', (e) => e.textContent);
  await page.waitForFunction((a) => document.querySelector('#headline').textContent.includes('also running: ' + a), { timeout: 30000 }, titleA)
    .catch(() => {});
  out.headline_after = await page.$eval('#headline', (e) => e.textContent);
  await first(page);
  out.after_open = await list(page);
  await page.screenshot({ path: `${pics}/projects_after_open.png` });
  // P2: the Script page shows B, and its Save goes into B
  const bs = await page.$$('#nav button');
  for (const b of bs) if ((await b.evaluate((e) => e.textContent)).includes('Script:')) { await b.click(); break; }
  await page.waitForSelector('#sfsave', { timeout: 60000 });
  const field = '[data-sf="top"][data-path="title"]';
  out.script_title_shown = await page.$eval(field, (e) => e.value);
  await page.$eval(field, (e) => { e.value = 'Saved on the page of B'; e.dispatchEvent(new Event('input', { bubbles: true })); e.dispatchEvent(new Event('change', { bubbles: true })); });
  const answer = page.waitForResponse((r) => r.url().includes('/api/script_save'), { timeout: 120000 });
  await page.click('#sfsave');
  out.save_status = (await answer).status();
  await sleep(300);
  // P3: Stop from the list; the row no longer says running
  await first(page);
  await press(page, titleA, '.pstop');
  await page.waitForFunction((a) => ![...document.querySelectorAll('#projects tr')].some((r) => r.querySelector('.prun') && r.querySelector('.ptitle').textContent === a),
    { timeout: 60000 }, titleA).catch(() => {});
  out.after_stop = await list(page);
  await page.screenshot({ path: `${pics}/projects_after_stop.png` });
} catch (e) { out.errors.push(String(e)); } finally { await browser.close(); }
console.log('DESK ' + JSON.stringify(out));
