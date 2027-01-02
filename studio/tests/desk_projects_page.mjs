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
// a toast (bottom right, gone after 5 s) can sit over a button; a person waits for it, the test takes it away
const clear = (page) => page.$$eval('.toast', (ts) => ts.forEach((t) => t.remove()));
async function press(page, title, cls) {      // a button on the row of this project
  await clear(page);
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
  await clear(page);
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
  await clear(page); await page.click('#sfsave');
  out.save_status = (await answer).status();
  await sleep(300);
  // P3: Stop from the list; the row no longer says running
  await first(page);
  await press(page, titleA, '.pstop');
  await page.waitForFunction((a) => ![...document.querySelectorAll('#projects tr')].some((r) => r.querySelector('.prun') && r.querySelector('.ptitle').textContent === a),
    { timeout: 60000 }, titleA).catch(() => {});
  out.after_stop = await list(page);
  await page.screenshot({ path: `${pics}/projects_after_stop.png` });
  // batch 93. P4: Copy; P5: Rename inside the page; P7: Free space asks first; P6: Put away and Bring back
  const row = (t) => page.waitForFunction((x) => [...document.querySelectorAll('#projects .ptitle')].some((e) => e.textContent === x), { timeout: 60000 }, t);
  const gone = (t) => page.waitForFunction((x) => ![...document.querySelectorAll('#projects .ptitle')].some((e) => e.textContent === x), { timeout: 60000 }, t);
  await press(page, 'Fox film', '.pcopy'); await row('Fox film (copy)');
  out.copied = (await list(page)).titles;
  await press(page, 'Fox film (copy)', '.prename');
  await page.waitForSelector('#pnewname');
  await page.$eval('#pnewname', (e) => { e.value = 'Fox again'; });
  await page.screenshot({ path: `${pics}/projects_rename.png` });
  await clear(page); await page.click('#paskgo'); await row('Fox again');
  out.renamed = (await list(page)).titles;
  const psize = (t) => page.$$eval('#projects tr', (rows, x) => rows.find((r) => r.querySelector('.ptitle').textContent === x)?.querySelector('.psize')?.textContent, t);
  out.size_before = await psize('Fox film');
  await press(page, 'Fox film', '.pfree');
  await page.waitForSelector('#paskgo');
  out.free_asks = await page.$eval('#openask', (e) => e.textContent.replace(/\s+/g, ' ').trim());
  await page.screenshot({ path: `${pics}/projects_free_space_asks.png` });
  await clear(page); await page.click('#paskgo');
  await page.waitForFunction(() => !document.querySelector('#openask .help'), { timeout: 60000 });
  await sleep(500);
  out.size_after = await psize('Fox film');
  await press(page, 'Fox again', '.pputaway');
  await page.waitForSelector('#putaway .pback', { timeout: 60000 }); await gone('Fox again');
  out.put_away = await page.$eval('#putaway', (e) => e.textContent.replace(/\s+/g, ' ').trim());
  await page.$eval('#putaway', (e) => e.scrollIntoView({ block: 'end' }));
  await page.screenshot({ path: `${pics}/projects_put_away.png` });
  await clear(page); await page.click('#putaway .pback'); await row('Fox again');
  out.back = (await list(page)).titles;
  out.put_away_after = await page.$eval('#putaway', (e) => e.textContent.trim());
  // P8: an example opens as a copy
  await Promise.all([page.waitForNavigation({ timeout: 120000 }), press(page, 'The Last Ferry', '.popen')]);
  await page.waitForFunction(() => document.querySelector('#title')?.textContent.startsWith('Review: '), { timeout: 60000 });
  out.example_title = await page.$eval('#title', (e) => e.textContent);
  await first(page);
  out.example_after = await list(page);
  out.example_rows = await page.$$eval('#projects tr', (rows) => rows.map((r) => [r.querySelector('.ptitle').textContent, r.textContent.includes('example'), r.classList.contains('now'), r.querySelector('.popen')?.textContent || '']));
  await page.screenshot({ path: `${pics}/projects_example_copy.png` });
} catch (e) { out.errors.push(String(e)); } finally { await browser.close(); }
console.log('DESK ' + JSON.stringify(out));
