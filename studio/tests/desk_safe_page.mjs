// For tests/test_desk_safe.py (spec desk-safe K1, K2, K3, K7, K8): opens the review desk in headless Chrome and does what a
// person does, one case at a time. Prints one JSON line starting with "DESK ".
//
//   node tests/desk_safe_page.mjs DESK_URL CASES_JSON
//
// CASES_JSON: {"script": path of script.json, "cases": [{"name", "script": the script to start from or null}]}. Before each
// case the script is written, the page is loaded again, the case changes one control and presses the real Save button; then
// script.json is read back. The case names are below.
import fs from 'node:fs';
import { createRequire } from 'node:module';
import { P } from '../tools/paths.mjs';

const require = createRequire(import.meta.url);
const puppeteer = require('puppeteer-core');
const [url, casesFile] = process.argv.slice(2);
const spec = JSON.parse(fs.readFileSync(casesFile, 'utf-8'));
const browser = await puppeteer.launch({ executablePath: P('CHROME_PATH'), headless: true,
  args: ['--no-sandbox', '--disable-background-networking', '--disable-component-update', '--no-first-run'] });
const out = { errors: [], cases: {} };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function nav(page, words) {               // press the menu entry whose words contain these
  const bs = await page.$$('#nav button');
  for (const b of bs) if ((await b.evaluate((e) => e.textContent)).includes(words)) { await b.click(); return; }
  throw new Error('no menu entry ' + words);
}
async function set(page, sel, value) {          // type or choose as a person does, then leave the box
  await page.waitForSelector(sel, { timeout: 60000 });
  await page.$eval(sel, (e, v) => { e.value = v; e.dispatchEvent(new Event('input', { bubbles: true })); e.dispatchEvent(new Event('change', { bubbles: true })); }, value);
}
async function save(page, sel, api) {           // press Save and wait until the desk answered
  const answer = page.waitForResponse((r) => r.url().includes(api), { timeout: 120000 });
  await page.click(sel);
  const r = await answer;
  await sleep(300);
  return { status: r.status(), body: await r.json().catch(() => null) };
}
const toasts = (page) => page.$$eval('.toast', (ts) => ts.map((t) => t.textContent));

const CASES = {
  // K1, K2: the Script page, one field changed (the script has dialogue in its scene)
  async script_title(page, c) {
    await nav(page, 'Script:'); await page.waitForSelector('#sfsave');
    c.vo_box = await page.$eval('[data-path="vo"]', (e) => ({ tag: e.tagName, disabled: !!(e.disabled || e.readOnly), text: e.value ?? e.textContent,
      why: (e.closest('td') || e).textContent }));
    await set(page, '[data-sf="top"][data-path="title"]', 'A new title');
    c.answer = await save(page, '#sfsave', '/api/script_save');
  },
  // K3: tick a person in "camera frames"; the prop and the set piece stay. What the boxes offer is read first
  async script_camera(page, c) {
    await nav(page, 'Script:'); await page.waitForSelector('#sfsave');
    c.offered = await page.$$eval('[data-path="camera.on"][data-multi]', (es) => es.map((e) => e.dataset.multi));
    await page.click('[data-path="camera.on"][data-multi="hero"]');
    c.answer = await save(page, '#sfsave', '/api/script_save');
  },
  async choices_pacing(page, c) {
    await nav(page, 'Choices'); await page.waitForSelector('#savehold');
    await set(page, '#hold', '1.5');
    c.answer = await save(page, '#savehold', '/api/choice');
  },
  async choices_voice(page, c) {
    await nav(page, 'Choices'); await page.waitForSelector('#choices');
    if (!(await page.$('[data-save="0"]'))) { c.skipped = 'no Kokoro voices here'; return; }
    const other = await page.$eval('#v0', (e) => [...e.options].map((o) => o.value).find((v) => v !== e.value));
    await set(page, '#v0', other); c.voice = other;
    c.answer = await save(page, '[data-save="0"]', '/api/choice');
  },
  async models_words(page, c) {
    await nav(page, 'Models'); await page.waitForSelector('[data-msave="0"]', { timeout: 120000 });
    await set(page, '#mp0', 'other words');
    c.answer = await save(page, '[data-msave="0"]', '/api/models_save');
  },
  async moves_source(page, c) {
    await nav(page, 'Movements'); await page.waitForSelector('[data-csave="hero"]', { timeout: 60000 });
    const other = await page.$eval('[data-body="hero"]', (e) => [...e.options].map((o) => o.value).find((v) => v && v !== e.value));
    await set(page, '[data-body="hero"]', other); c.body = other;
    c.answer = await save(page, '[data-csave="hero"]', '/api/moves_save');
  },
  async moves_actions(page, c) {
    await nav(page, 'Movements'); await page.waitForSelector('[data-asave="s01|hero"]', { timeout: 60000 });
    await set(page, '[data-row="s01|hero"][data-i="0"] [data-f="a"]', '30');
    c.answer = await save(page, '[data-asave="s01|hero"]', '/api/moves_save');
  },
  async moves_contacts(page, c) {
    await nav(page, 'Movements'); await page.waitForSelector('[data-consave="s01"]', { timeout: 60000 });
    await set(page, '[data-crow="s01"][data-i="0"] [data-f="times"]', '3');
    c.answer = await save(page, '[data-consave="s01"]', '/api/moves_save');
  },
  async bends_character(page, c) {
    await nav(page, 'Movements'); await page.waitForSelector('[data-bcsave="hero"]', { timeout: 60000 });
    await set(page, '[data-bf="cape.length_m"]', '1.2');
    c.answer = await save(page, '[data-bcsave="hero"]', '/api/bends_save');
  },
  async bends_place(page, c) {
    await nav(page, 'Movements'); await page.waitForSelector('[data-bpsave="shore"]', { timeout: 60000 });
    await set(page, '[data-w="mps"]', '3');
    c.answer = await save(page, '[data-bpsave="shore"]', '/api/bends_save');
  },
  // K7: a wrong caption time gives words, and the next save works
  async captions_wrong_time(page, c) {
    await nav(page, 'Captions'); await page.waitForSelector('#cues input.s', { timeout: 60000 });
    await set(page, '#cues tr:first-child input.s', 'abc');
    c.first = await save(page, '#savecap', '/api/captions_save').catch((e) => ({ failed: String(e) }));
    await sleep(300); c.toasts_first = await toasts(page);
    await set(page, '#cues tr:first-child input.s', '0:00.10');
    c.second = await save(page, '#savecap', '/api/captions_save');
    await sleep(300); c.toasts_second = await toasts(page);
  },
  // K8: press one page, then at once another: the second stays, for every page in the menu
  async pages_in_a_hurry(page, c) {
    const names = await page.$$eval('#nav button', (bs) => bs.map((b) => b.textContent.trim()));
    c.wrong = [];
    for (const first of names) for (const second of ['Set up', 'Script:']) {
      if (first.includes(second)) continue;
      await page.evaluate((a, b) => { const find = (w) => [...document.querySelectorAll('#nav button')].find((x) => x.textContent.trim().includes(w));
        find(a).click(); find(b).click(); }, first, second);
      await sleep(second === 'Set up' ? 2500 : 1500);
      const shown = await page.evaluate(() => (document.querySelector('#setup') ? 'Set up' : document.querySelector('#scriptform') ? 'Script:' : document.querySelector('#main h2')?.textContent || ''));
      if (shown !== second) c.wrong.push(`${first} then ${second}: ${shown} is shown`);
    }
    c.tried = names.length;
  },
};

try {
  const page = await browser.newPage();
  page.on('pageerror', (e) => out.errors.push(String(e)));
  for (const c of spec.cases) {
    const res = { name: c.name };
    try {
      if (c.script) fs.writeFileSync(spec.script, JSON.stringify(c.script, null, 1) + '\n');
      await page.goto(url); await page.waitForSelector('#nav button');
      await CASES[c.name](page, res);
    } catch (e) { res.error = String(e); }
    res.after = fs.existsSync(spec.script) ? JSON.parse(fs.readFileSync(spec.script, 'utf-8')) : null;
    out.cases[c.name] = res;
  }
} catch (e) { out.errors.push(String(e)); } finally { await browser.close(); }
console.log('DESK ' + JSON.stringify(out));
