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
process.on('unhandledRejection', (e) => out.errors.push('unhandled: ' + String(e)));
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
    c.vo_box = await page.$eval('[data-voscene="scenes.0"]', (e) => ({ mode: e.querySelector('[data-vomode]:checked')?.value,
      lines: e.querySelectorAll('[data-f="text"]').length, text: e.textContent + [...e.querySelectorAll('input,textarea')].map((x) => x.value).join(' ') }));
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
  // K4: the weight of a cape has its own box, and a flag's weight is kept
  async bends_weight(page, c) {
    await nav(page, 'Movements'); await page.waitForSelector('[data-bcsave="hero"]', { timeout: 60000 });
    c.boxes = await page.$$eval('[data-bf="cape.weight"], [data-g="weight"], [data-g="stiffness"]', (es) => es.map((e) => e.dataset.bf || e.dataset.g));
    await set(page, '[data-bf="cape.weight"]', '2.5');
    c.answer = await save(page, '[data-bcsave="hero"]', '/api/bends_save');
  },
  // K5: leaving a changed page asks inside the page: Stay keeps the change, Throw away leaves without saving
  async leave_asks(page, c) {
    c.dialogs = []; page.on('dialog', (d) => { c.dialogs.push(d.message()); d.dismiss(); });
    await nav(page, 'Script:'); await page.waitForSelector('#sfsave');
    await set(page, '[data-sf="top"][data-path="title"]', 'Typed, not saved');
    await nav(page, 'Choices'); await sleep(500);
    c.bar = await page.$$eval('#leavebar button', (bs) => bs.map((b) => b.textContent.trim()));
    await page.click('#leavestay'); await sleep(300);
    c.after_stay = { script: !!(await page.$('#scriptform')), title: await page.$eval('[data-sf="top"][data-path="title"]', (e) => e.value) };
    await nav(page, 'Choices'); await page.waitForSelector('#leavedrop'); await page.click('#leavedrop');
    await page.waitForSelector('#choices', { timeout: 60000 }); c.after_drop = 'choices';
    await nav(page, 'Captions'); await sleep(800); c.no_bar_when_clean = !(await page.$('#leavebar'));
    await nav(page, 'Script:'); await page.waitForSelector('#sfsave');
    await set(page, '[data-sf="top"][data-path="title"]', 'Saved from the bar');
    await nav(page, 'Choices'); await page.waitForSelector('#leavesave');
    const answer = page.waitForResponse((r) => r.url().includes('/api/script_save'), { timeout: 60000 });
    await page.click('#leavesave'); c.answer = { status: (await answer).status() };
    await page.waitForSelector('#choices', { timeout: 60000 }); c.after_save = 'choices';
  },
  // K6: remove a scene, press Undo, save: the script is as before
  async undo_remove(page, c) {
    await nav(page, 'Script:'); await page.waitForSelector('#sfsave');
    await page.click('[data-sfdel="scenes.0"]'); await sleep(200);
    c.scenes_after_remove = await page.$$eval('[data-sfdel^="scenes."]:not([data-sfdel*="cast"])', (bs) => bs.length);
    c.undo = await page.$eval('#sfundo', (b) => ({ text: b.textContent, disabled: b.disabled }));
    await page.click('#sfundo'); await sleep(200);
    c.answer = await save(page, '#sfsave', '/api/script_save');
    c.undo_after_save = await page.$eval('#sfundo', (b) => b.disabled);
  },
  // K10: a ready character whose file is not here is marked in the Script form
  async shelf_missing(page, c) {
    await nav(page, 'Script:'); await page.waitForSelector('#sfsave');
    c.mark = await page.$eval('.shelf-missing', (e) => e.textContent).catch(() => null);
  },
  // K11: three saves, then the first script comes back from the Script page
  async versions_restore(page, c) {
    await nav(page, 'Script:');
    for (const t of ['One', 'Two', 'Three']) {
      await page.waitForSelector('#sfsave'); await set(page, '[data-sf="top"][data-path="title"]', t);
      await save(page, '#sfsave', '/api/script_save'); await sleep(500);
    }
    await page.waitForSelector('[data-restore]', { timeout: 30000 });
    c.versions = await page.$$eval('[data-restore]', (bs) => bs.map((b) => b.closest('li, tr').textContent.replace(/\s+/g, ' ').trim()));
    await page.click('#sfversions summary');                    // open "Earlier versions", as a person does
    const last = (await page.$$('[data-restore]')).pop();
    const answer = page.waitForResponse((r) => r.url().includes('/api/script_restore'), { timeout: 60000 });
    await last.click(); c.answer = { status: (await answer).status() }; await sleep(800);
    c.title_shown = await page.$eval('[data-sf="top"][data-path="title"]', (e) => e.value).catch(() => null);
  },
  // S1, S2: a scene with two speakers, built in the desk only; the second line moved up
  async dialogue_build(page, c) {
    await nav(page, 'Script:'); await page.waitForSelector('#sfsave');
    await page.click('[data-vomode="scenes.0"][value="lines"]'); await sleep(200);
    await page.click('[data-voadd="scenes.0"]'); await sleep(200);
    const L = '[data-vo="scenes.0.vo.1"]';
    c.speakers = await page.$$eval(`${L}[data-f="who"] option`, (os) => os.map((o) => o.value));
    await set(page, `${L}[data-f="who"]`, 'hero'); await set(page, `${L}[data-f="text"]`, 'I am here.');
    await set(page, `${L}[data-f="voice"]`, 'af_heart'); await set(page, `${L}[data-f="speed"]`, '1.1');
    await page.click('[data-voup="scenes.0.vo.1"]'); await sleep(200);
    c.answer = await save(page, '#sfsave', '/api/script_save');
  },
  // S4: text to lines and back keeps the words
  async dialogue_switch(page, c) {
    await nav(page, 'Script:'); await page.waitForSelector('#sfsave');
    await page.click('[data-vomode="scenes.0"][value="lines"]'); await sleep(200);
    c.as_lines = await page.$$eval('[data-vo^="scenes.0.vo."][data-f="text"]', (es) => es.map((e) => e.value));
    await page.click('[data-vomode="scenes.0"][value="text"]'); await sleep(200);
    c.answer = await save(page, '#sfsave', '/api/script_save');
  },
  // S3: Listen asks for that one line, and nothing else runs
  async dialogue_listen(page, c) {
    await nav(page, 'Script:'); await page.waitForSelector('#sfsave'); await sleep(800);
    const asked = []; const seen = (r) => { if (r.url().includes('/api/') && !r.url().includes('/api/state')) asked.push([new URL(r.url()).pathname, r.postData()]); };
    page.on('request', seen);
    const answer = page.waitForResponse((r) => r.url().includes('/api/line_sample'), { timeout: 60000 });
    await page.click('[data-volisten="scenes.0.vo.1"]');
    c.answer = { status: (await answer).status() }; await sleep(1500);
    page.off('request', seen); c.asked = asked;
  },
  // S6, S7: choose a kind in "into the next scene": which fields show, what the length box says, then Save (c.kind, tests/test_desk_joins.py)
  async join_kind(page, c, spec) {
    await nav(page, 'Script:'); await page.waitForSelector('#sfsave');
    await set(page, '[data-sf="scenes.0"][data-path="transition.type"]', spec.kind); await sleep(300);
    c.shown = await page.$$eval('[data-sf="scenes.0"][data-path^="transition."]', (es) => [...new Set(es.map((e) => e.dataset.path.slice(11)))].filter((k) => k !== 'type'));
    c.length_box = await page.$eval('[data-sf="scenes.0"][data-path="transition.length_s"][type="number"]', (e) => e.value).catch(() => null);
    c.usual = await page.$eval('[data-sf="scenes.0"][data-path="transition.length_s"]', (e) => e.closest('td').querySelector('[data-usual]')?.textContent || '').catch(() => '');
    c.answer = await save(page, '#sfsave', '/api/script_save'); c.problems = c.answer.body?.problems;
  },
  // S9: every camera field but keys, set in the desk; the usual value beside each is read first
  async camera_fields(page, c) {
    await nav(page, 'Script:'); await page.waitForSelector('#sfsave');
    const F = (k) => `[data-sf="scenes.0"][data-path="camera.${k}"]`;
    await set(page, F('shot'), 'close'); await sleep(300);
    c.usual = await page.$$eval('[data-sf="scenes.0"][data-path^="camera."]', (es) => Object.fromEntries(es.map((e) => [e.dataset.path, e.closest('td').querySelector('[data-usual]')?.textContent || ''])));
    await set(page, `${F('lens')}[type="number"]`, '85'); await set(page, `${F('side_deg')}[type="number"]`, '30');
    await set(page, `${F('push')}[type="number"]`, '-0.2'); await set(page, F('focus_on'), 'hero');
    await set(page, `${F('f_stop')}[type="number"]`, '2'); await set(page, `${F('motion_blur')}[type="number"]`, '4');
    c.answer = await save(page, '#sfsave', '/api/script_save'); c.problems = c.answer.body?.problems;
  },
  // S10: an over-the-shoulder shot asks whose shoulder; the problem shows until it is chosen
  async camera_over_shoulder(page, c) {
    await nav(page, 'Script:'); await page.waitForSelector('#sfsave');
    await set(page, '[data-sf="scenes.0"][data-path="camera.shot"]', 'over_shoulder'); await sleep(300);
    c.first_problems = (await save(page, '#sfsave', '/api/script_save')).body?.problems;
    await set(page, '[data-sf="scenes.0"][data-path="camera.from"]', 'hero');
    c.answer = await save(page, '#sfsave', '/api/script_save'); c.problems = c.answer.body?.problems;
  },
  // S10: a keys shot asks for keys: two added, the second moved and given a lens
  async camera_keys(page, c) {
    await nav(page, 'Script:'); await page.waitForSelector('#sfsave');
    await set(page, '[data-sf="scenes.0"][data-path="camera.shot"]', 'keys'); await sleep(300);
    c.first_problems = (await save(page, '#sfsave', '/api/script_save')).body?.problems;
    await page.click('[data-keyadd="scenes.0"]'); await sleep(200); await page.click('[data-keyadd="scenes.0"]'); await sleep(200);
    await set(page, '[data-key="scenes.0"][data-i="1"][data-f="t"]', '2.5');
    await set(page, '[data-key="scenes.0"][data-i="1"][data-f="position"][data-n="0"]', '1.5');
    await set(page, '[data-key="scenes.0"][data-i="1"][data-f="lens"]', '50');
    c.answer = await save(page, '#sfsave', '/api/script_save'); c.problems = c.answer.body?.problems;
  },
  // R6 to R10 (tests/test_desk_run.py): Run on with its plan, the live top line twice, 2.2 s apart, then the buttons of a step
  async run_live(page, c) {
    page.on('dialog', async (d) => { c.plan = d.message(); await d.accept(); });
    const head = () => page.$eval('#headline', (e) => e.textContent);
    await page.click('#rerender');
    const t = Date.now() + 60000;
    while (Date.now() < t && !/^running 'render' for .*frame/.test(await head())) await sleep(200);
    c.lines = [await head()]; await sleep(2200); c.lines.push(await head());
    while (Date.now() < t + 60000 && (await head()).startsWith('running')) await sleep(500);
    for (const b of await page.$$('#nav button')) if ((await b.evaluate((e) => e.textContent)).endsWith('render')) { await b.click(); break; }
    await page.waitForSelector('#note'); await set(page, '#note', 'more light'); await page.click('#addnote'); await sleep(1500);
    await page.waitForSelector('[data-fixnote]', { timeout: 20000 });
    c.buttons = await page.$$eval('#main h2 button, #main .notes button', (bs) => bs.map((b) => b.textContent.trim()).filter((x) => x !== 'Looks right'));
    await page.click('#approve'); await page.waitForSelector('#takeback', { timeout: 20000 });
    c.buttons.push(await page.$eval('#takeback', (b) => b.textContent.trim()));
    c.answer = { status: 200 };
  },
  // R4 (tests/test_desk_run.py): a failed step's page shows the reason first, then the last lines of its log
  async failed_step(page, c) {
    await page.waitForSelector('#nav button');
    const bs = await page.$$('#nav button');
    for (const b of bs) if ((await b.evaluate((e) => e.textContent)).endsWith('check')) { await b.click(); break; }
    await page.waitForSelector('#why', { timeout: 30000 });
    c.why = await page.$eval('#why', (e) => e.textContent.replace(/\s+/g, ' ').trim());
    c.why_first = await page.$eval('#why', (e) => e.previousElementSibling?.tagName === 'H2');
    c.headline = await page.$eval('#headline', (e) => e.textContent);
    c.answer = { status: 200 };
  },
  // S5: open and save a real film's script: nothing changes
  async open_and_save(page, c) {
    await nav(page, 'Script:'); await page.waitForSelector('#sfsave'); await sleep(500);
    c.answer = await save(page, '#sfsave', '/api/script_save');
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
      await CASES[c.do || c.name](page, res, c);
    } catch (e) { res.error = String(e); }
    res.after = fs.existsSync(spec.script) ? JSON.parse(fs.readFileSync(spec.script, 'utf-8')) : null;
    out.cases[c.name] = res;
  }
} catch (e) { out.errors.push(String(e)); } finally { await browser.close(); }
console.log('DESK ' + JSON.stringify(out));
